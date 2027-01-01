#!/usr/bin/env node
"use strict";
// Direct, local offline CLI over immutable Mira Val event_qa.js; no n8n.
const fs = require("node:fs");
const path = require("node:path");
const crypto = require("node:crypto");
const vm = require("node:vm");
const ROOT = __dirname;
const CORE_BLOB = "3a4368bb41153999b7e9d9a65cee31cdc3873016";
const MAX_BYTES = 1024 * 1024;
const MAX_EVENTS = 10000;
function fail(message) { throw new Error(message); }
function same(a, b) {
  return ["dev", "ino", "size", "mtimeNs", "ctimeNs"].every(k => a[k] === b[k]);
}
function readLocal(name, cap) {
  if (typeof name !== "string" || !/^[A-Za-z0-9][A-Za-z0-9._-]{0,80}$/.test(name))
    fail("INVALID_LOCAL_BASENAME");
  const file = path.join(ROOT, name);
  const fd = fs.openSync(file, fs.constants.O_RDONLY | fs.constants.O_NOFOLLOW | fs.constants.O_NONBLOCK);
  try {
    const before = fs.fstatSync(fd, {bigint:true});
    if (!before.isFile() || before.uid !== BigInt(process.getuid()) || before.size <= 0n ||
        before.size > BigInt(cap)) fail("INPUT_SIZE_OR_TYPE");
    const buffer = Buffer.alloc(Number(before.size) + 1);
    let used = 0;
    while (used < buffer.length) {
      const n = fs.readSync(fd, buffer, used, buffer.length - used, null);
      if (!n) break;
      used += n;
    }
    const after = fs.fstatSync(fd, {bigint:true});
    const named = fs.lstatSync(file, {bigint:true});
    if (BigInt(used) !== before.size || !same(before, after) ||
        !named.isFile() || !same(after, named)) fail("INPUT_CHANGED");
    return buffer.subarray(0, used);
  } finally { fs.closeSync(fd); }
}
function gitBlob(bytes) {
  return crypto.createHash("sha1").update("blob " + bytes.length + "\0", "utf8")
    .update(bytes).digest("hex");
}
// Built-in JSON.parse has already validated syntax. Inspect property-name tokens
// on that same bounded text; decoded aliases such as "\u0061" and "a" are equal.
// This intentionally rejects duplicates anywhere, including unrecognized fields.
function rejectDuplicateFields(text) {
  const stack = [];
  const ws = c => c === " " || c === "\n" || c === "\r" || c === "\t";
  let i = 0;
  while (i < text.length) {
    const c = text[i];
    if (c === '"') {
      const start = i++;
      while (i < text.length) {
        const part = text[i++];
        if (part === "\\") { i++; continue; }
        if (part === '"') break;
      }
      let next = i;
      while (next < text.length && ws(text[next])) next++;
      if (text[next] === ":") {
        const keys = stack[stack.length - 1];
        if (!(keys instanceof Set)) fail("INVALID_UTF8_JSON");
        const key = JSON.parse(text.slice(start,i));
        if (keys.has(key)) fail("DUPLICATE_JSON_FIELD");
        keys.add(key);
      }
      continue;
    }
    if (c === "{") stack.push(new Set());
    else if (c === "[") stack.push(null);
    else if (c === "}" || c === "]") stack.pop();
    i++;
  }
}
function main() {
  const args=process.argv.slice(2);
  if (args.length!==2 || args[0]!=="--input" || !args[1].endsWith(".json"))
    fail("USAGE: direct_event_reconcile.cjs --input local-events.json");
  const coreBefore = readLocal("event_qa.js", MAX_BYTES);
  if (gitBlob(coreBefore)!==CORE_BLOB) fail("CORE_BLOB_PIN_MISMATCH");
  const input = readLocal(args[1], MAX_BYTES);
  let inputText, events;
  try {
    inputText = new TextDecoder("utf-8",{fatal:true}).decode(input);
    events = JSON.parse(inputText);
  } catch (_) { fail("INVALID_UTF8_JSON"); }
  rejectDuplicateFields(inputText);
  if (!Array.isArray(events) || events.length > MAX_EVENTS) fail("EVENT_ARRAY_REQUIRED_OR_LIMIT");
  // Execute only the already verified bytes, never reopen a pathname to load code.
  // vm.compileFunction is used for pinned-source loading, not as a security sandbox.
  const coreModule = {exports:{}};
  const loadPinnedCore = vm.compileFunction(new TextDecoder("utf-8",{fatal:true}).decode(coreBefore),
    ["module"], {filename:"event_qa.js"});
  loadPinnedCore(coreModule);
  const {reconcile} = coreModule.exports;
  if (typeof reconcile !== "function") fail("CORE_ENTRYPOINT_MISSING");
  const result = reconcile(events);
  if (!readLocal("event_qa.js", MAX_BYTES).equals(coreBefore)) fail("CORE_CHANGED");
  process.stdout.write(JSON.stringify(result, null, 2) + "\n");
}
try { main(); } catch (error) {
  const msg = String(error && error.message || "");
  const safe = /^(?:INVALID_LOCAL_BASENAME|INPUT_SIZE_OR_TYPE|INPUT_CHANGED|CORE_BLOB_PIN_MISMATCH|INVALID_UTF8_JSON|DUPLICATE_JSON_FIELD|EVENT_ARRAY_REQUIRED_OR_LIMIT|CORE_ENTRYPOINT_MISSING|CORE_CHANGED|USAGE: direct_event_reconcile\.cjs --input local-events\.json)$/.test(msg);
  process.stderr.write("HOLD " + (safe ? msg : "INPUT_OR_CORE_ERROR") + "\n");
  process.exitCode = 2;
}
