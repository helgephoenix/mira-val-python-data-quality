"use strict";
/* C10 real native Windows Node.js regression tests; never use network. */
const test = require("node:test");
const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const vm = require("node:vm");
const core = require("../docs/csv-quick-audit/quick_audit.js");
const folder = path.resolve(__dirname, "../docs/csv-quick-audit");
const html = fs.readFileSync(path.join(folder, "index.html"), "utf8");
const css = fs.readFileSync(path.join(folder, "style.css"), "utf8");
const js = fs.readFileSync(path.join(folder, "page.js"), "utf8");
const src = fs.readFileSync(path.join(folder, "quick_audit.js"), "utf8");
const fixture = fs.readFileSync(path.join(folder, "synthetic_example.csv"), "utf8");

function audit(s) { return core.analyze(s); }
const header = "sku,date,amount\n";
const one = header + "SYN-001,2026-02-28,10.00";
const twenty = header + Array.from({length: 20}, (_,i) =>
  "SYN-" + String(i+1).padStart(3,"0") + ",2026-02-28,10.00").join("\n");

test("01 fictional fixture equals hardcoded demo across Windows Git CRLF",() =>
  assert.equal(core.EXAMPLE, fixture.replace(/\r\n/g,"\n").trimEnd()));
test("02 original sample has six data rows",() => assert.equal(audit(fixture).rows,6));
test("03 original sample has exactly five findings",() => assert.equal(audit(fixture).findings.length,5));
test("04 original sample two duplicate lines",() =>
  assert.deepEqual(audit(fixture).findings.filter(x=>x.code==="DUPLICATE_SKU").map(x=>x.line),[2,6]));
test("05 original sample flags invalid nonleap date",() =>
  assert.ok(audit(fixture).findings.some(x=>x.code==="INVALID_DATE" && x.line===3)));
test("06 original sample flags invalid letters as amount",() =>
  assert.ok(audit(fixture).findings.some(x=>x.code==="INVALID_AMOUNT" && x.line===4)));
test("07 original sample flags missing amount",() =>
  assert.ok(audit(fixture).findings.some(x=>x.code==="MISSING_AMOUNT" && x.line===7)));
test("08 simplest synthetic row passes",() =>
  assert.equal(audit(one).status,"SYNTHETIC_CHECKS_PASS"));
test("09 exactly twenty rows pass",() =>
  assert.equal(audit(twenty).rows,20));
test("10 more than twenty rows fail closed",() => {
  const x = twenty + "\nSYN-099,2026-01-01,1.00";
  assert.equal(audit(x).status,"HOLD");
});
test("11 oversized input fails closed",() =>
  assert.equal(audit("a".repeat(4097)).findings[0].code,"MAX_4096_CHARACTERS"));
test("12 nonstring input fails closed",() =>
  assert.equal(audit(null).findings[0].code,"TEXT_REQUIRED"));
test("13 empty input fails closed",() =>
  assert.equal(audit("").findings[0].code,"EMPTY_CSV"));
test("14 missing date header is named",() =>
  assert.ok(audit("sku,amount\nSYN-001,2.50").findings.some(x=>x.code==="MISSING_HEADER")));
test("15 duplicate header is held",() =>
  assert.ok(audit("sku,sku,amount\nSYN-001,2026-01-01,10.00").findings.some(x=>x.code==="DUPLICATE_HEADER")));
test("16 extra header is held",() =>
  assert.ok(audit("sku,date,amount,note\nSYN-001,2026-01-01,1.00,hi").findings.some(x=>x.code==="UNEXPECTED_HEADER")));
test("17 headers case insensitive and trim whitespace",() =>
  assert.equal(audit(" SKU , DATE , AMOUNT \nSYN-001,2026-02-28,3.00").status,"SYNTHETIC_CHECKS_PASS"));
test("18 header column reordering is supported",() =>
  assert.equal(audit("amount,sku,date\n3.00,SYN-001,2026-02-28").status,"SYNTHETIC_CHECKS_PASS"));
test("19 duplicate SKU both lines held",() =>
  assert.deepEqual(audit(one+"\nSYN-001,2026-02-28,3.00").findings.filter(x=>x.code==="DUPLICATE_SKU").map(x=>x.line),[2,3]));
test("20 three duplicate SKUs all three lines held",() =>
  assert.equal(audit(one+"\nSYN-001,2026-02-28,1\nSYN-001,2026-02-28,2").findings.filter(x=>x.code==="DUPLICATE_SKU").length,3));
test("21 invalid customer identifier causes global HOLD without echo",() => {
 const report=audit(header+"BUYER-777,2026-02-28,10.00");
 assert.equal(report.status,"HOLD");assert.equal(report.findings[0].code,"FICTIONAL_ROWS_ONLY");
 assert.ok(!JSON.stringify(report).includes("BUYER-777"));
});
test("22 malicious cell not echoed",() => {
 const report=audit(header+"SYN-001,2026-02-28,<img onerror=alert(1)>");
 assert.ok(!JSON.stringify(report).includes("<img"));
});
test("23 missing number is distinct",() =>
  assert.equal(audit(header+"SYN-001,2026-02-28,").findings[0].code,"MISSING_AMOUNT"));
test("24 missing date is distinct",() =>
  assert.equal(audit(header+"SYN-001,,10.00").findings[0].code,"MISSING_DATE"));
test("25 2024 leap day accepted",() =>
  assert.equal(audit(header+"SYN-001,2024-02-29,10.00").status,"SYNTHETIC_CHECKS_PASS"));
test("26 2025 nonleap day rejected",() =>
  assert.equal(audit(header+"SYN-001,2025-02-29,10.00").findings[0].code,"INVALID_DATE"));
test("27 impossible February 30 rejected",() =>
  assert.equal(core.validISODate("2024-02-30"),false));
test("28 impossible April 31 rejected",() =>
  assert.equal(core.validISODate("2026-04-31"),false));
test("29 last day of December accepted",() =>
  assert.equal(core.validISODate("2026-12-31"),true));
test("30 local date not ISO accepted? no",() =>
  assert.equal(core.validISODate("12/31/2026"),false));
test("31 out of demo year bounds held",() =>
  assert.equal(core.validISODate("1999-12-31"),false));
test("32 date parser deterministic",() =>
  assert.equal(core.validISODate("2026-03-01"),core.validISODate("2026-03-01")));
test("33 amount two cent digits accepted",() =>
  assert.equal(core.validAmount("19.99"),true));
test("34 amount integer accepted",() =>
  assert.equal(core.validAmount("19"),true));
test("35 zero amount held",() =>
  assert.equal(core.validAmount("0"),false));
test("36 negative amount held",() =>
  assert.equal(core.validAmount("-1.00"),false));
test("37 ambiguous comma amount held",() =>
  assert.equal(core.validAmount("1,000.00"),false));
test("38 more than two decimals held",() =>
  assert.equal(core.validAmount("1.999"),false));
test("39 exponent number held",() =>
  assert.equal(core.validAmount("1e4"),false));
test("40 excessive money held",() =>
  assert.equal(core.validAmount("10000"),false));
test("41 valid quoted synthetic row",() =>
  assert.equal(audit('sku,date,amount\n"SYN-001","2026-02-28","19.99"').status,"SYNTHETIC_CHECKS_PASS"));
test("42 comma in quoted SKU still rejected as nonfictional",() =>
  assert.equal(audit(header+'"SYN,001",2026-02-28,10.00').status,"HOLD"));
test("43 unclosed quote held",() =>
  assert.equal(audit(header+'"SYN-001,2026-02-28,10.00').findings[0].code,"UNCLOSED_QUOTE"));
test("44 malformed quote held",() =>
  assert.equal(audit(header+'SYN-"001,2026-02-28,10.00').findings[0].code,"MISPLACED_QUOTE"));
test("45 text after closing quote held",() =>
  assert.equal(audit(header+'"SYN-001"x,2026-02-28,10.00').findings[0].code,"TEXT_AFTER_QUOTED_CELL"));
test("46 multiline quoted field held",() =>
  assert.equal(audit(header+'"SYN-\n001",2026-02-28,10.00').findings[0].code,"MULTILINE_FIELD_NOT_SUPPORTED"));
test("47 explicit too many columns held",() =>
  assert.equal(audit(header+"SYN-001,2026-02-28,1.00,unexpected").status,"HOLD"));
test("48 NUL and control chars held",() =>
  assert.equal(audit(one+"\0").findings[0].code,"UNSAFE_CONTROL_CHARACTER"));
test("49 UTF8 BOM header supported",() =>
  assert.equal(audit("\uFEFF"+one).status,"SYNTHETIC_CHECKS_PASS"));
test("50 CRLF and trailing newline supported",() =>
  assert.equal(audit(one.replace(/\n/g,"\r\n")+"\r\n").status,"SYNTHETIC_CHECKS_PASS"));
test("51 all output fields declare no network, upload or buyer",() => {
 const report=audit(one);
 for(const key of ["networkRequests","uploadPerformed","buyerVerified","workMayStart"]){
  assert.ok(report[key]===0||report[key]===false,key);
 }
});
test("52 stable repeated audits byte identical",() =>
  assert.equal(JSON.stringify(audit(fixture)),JSON.stringify(audit(fixture))));
test("53 live demo HTML CSP blocks network",() => {
 assert.match(html,/connect-src 'none'/);
 assert.match(html,/default-src 'none'/);
 assert.match(html,/form-action 'none'/);
 assert.match(html,/script-src 'self'/);
 assert.match(html,/img-src 'none'/);
});
test("54 live demo no external script or image sources",() => {
 assert.ok(!/<script[^>]+src="https?:/i.test(html));
 assert.ok(!/<img\b/i.test(html));
 assert.ok(!/<form\b/i.test(html));
});
test("55 live demo exact email optional from USD29",() => {
 assert.match(html,/\$29 fixed scope/);
 assert.match(html,/mailto:miravaloff@gmail\.com\?subject=USD%2029%20CSV%20import%20rescue%20pilot/);
 assert.match(html,/funded milestone/);
 assert.match(html,/No paid client outcome is implied/);
});
test("56 live demo privacy and accessible controls",() => {
 for(const text of ['label for="csv-input"','role="status"','aria-live="polite"',
                   'id="sample-button"','id="audit-button"','id="clear-button"',
                   'type="button"','never paste','fictional data only']){
  assert.ok(html.toLowerCase().includes(text.toLowerCase()),text);
 }
});
test("57 demo no third-party tracking or browser storage",() => {
 const text=src+"\n"+js;
 for(const needle of ["fetch(","XMLHttpRequest","sendBeacon","localStorage","sessionStorage",
                      "WebSocket","indexedDB","eval(","innerHTML","document.cookie"]){
  assert.ok(!text.includes(needle),needle);
 }
});
test("58 valid CSS keyboard focus and reduced motion",() => {
 assert.match(css,/:focus-visible/);
 assert.match(css,/prefers-reduced-motion/);
 assert.match(css,/@media\(max-width:/);
});
test("59 direct actual user click path runs demo and clears",() => {
 const listeners={};
 const elements={};
 function makeEl(id){
  const element={id,children:[],textContent:"",value:"",colSpan:0,
    addEventListener:(name,fn)=>{listeners[id+":"+name]=fn;},
    replaceChildren:function(){this.children=[];},
    appendChild:function(child){this.children.push(child);},
    focus:function(){}};
  return element;
 }
 for(const id of ["csv-input","sample-button","audit-button","clear-button",
                  "status","counts","issue-rows"]) elements[id]=makeEl(id);
 const document={getElementById:id=>elements[id],createElement:tag=>makeEl(tag)};
 vm.runInNewContext(js,{window:{MiraCsvQuickAudit:core},document:document},{timeout:200});
 listeners["sample-button:click"]();
 assert.equal(elements["csv-input"].value,core.EXAMPLE);
 listeners["audit-button:click"]();
 assert.match(elements["status"].textContent,/5 finding/);
 assert.equal(elements["issue-rows"].children.length,5);
 listeners["clear-button:click"]();
 assert.equal(elements["csv-input"].value,"");
 assert.equal(elements["issue-rows"].children.length,1);
});
test("60 UI never interpolates original sensitive row values",() => {
 assert.ok(js.includes("cell.textContent = String(value)"));
 assert.ok(!js.includes("input.value.split"));
 assert.ok(!js.includes("innerHTML"));
});

test("61 public landing has the direct hero entry to no-upload demo",() => {
 const main=fs.readFileSync(path.resolve(__dirname,"../docs/index.html"),"utf8");
 assert.match(main,/href="https:\/\/helgephoenix\.github\.io\/mira-val-python-data-quality\/csv-quick-audit\/"/);
 assert.match(main,/Try free fictional CSV audit/);
});
test("62 public landing links the sample from $29 service",() => {
 const main=fs.readFileSync(path.resolve(__dirname,"../docs/index.html"),"utf8");
 assert.match(main,/Try the free 20-row fictional-only browser CSV check/);
 assert.match(main,/from \$29/);
 assert.match(main,/one import issue or apply up to two agreed cleanup rules/);
});
test("63 homepage proof card is source honest",() => {
 const main=fs.readFileSync(path.resolve(__dirname,"../docs/index.html"),"utf8");
 assert.match(main,/Free fictional CSV quick audit — 63 tests/);
 assert.match(main,/No uploads, browser storage, remote calls or paid claims/);
 assert.match(main,/Optional human-reviewed CSV import rescue from \$29/);
});
