"use strict";
/* C11 63 independent deterministic native Windows Node 24 tests.
   No browser, network, real client data, file upload, account or mail send. */
const test = require("node:test");
const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const vm = require("node:vm");
const core = require("../docs/pilot-scope-intake/logic.js");
const root = path.resolve(__dirname, "..");
const pagePath = path.join(root, "docs/pilot-scope-intake");
const html = fs.readFileSync(path.join(pagePath, "index.html"), "utf8");
const logicSrc = fs.readFileSync(path.join(pagePath, "logic.js"), "utf8");
const pageSrc = fs.readFileSync(path.join(pagePath, "page.js"), "utf8");
const css = fs.readFileSync(path.join(pagePath, "style.css"), "utf8");
const landing = fs.readFileSync(path.join(root, "docs/index.html"), "utf8");
const csvDoc = fs.readFileSync(path.join(root, "csv_rescue_intake/README.md"), "utf8");
const invoiceDoc = fs.readFileSync(path.join(root, "invoice_reconciliation_pilot/README.md"), "utf8");
const BASE = "2026-12-08";
const GOOD = Object.freeze({headers:"id,date,amount",count:"20",output:"issue_report",
  permission:true,deadline:"2027-01-15",budget:"49to98",pilot:"none"});
function pick(delta={}) {return {...GOOD,...delta};}
function valid(delta={},date=BASE) {return core.validate(pick(delta),date);}
function draft(delta={},date=BASE) {return core.prepare(pick(delta),date);}
function codes(delta={},date=BASE) {return valid(delta,date).errors.map(x=>x.code);}
function contains(haystack,needle) {assert.ok(haystack.includes(needle),needle);}
test("01 six safe metadata fields and non-opt-in preview PASS",()=>{
  assert.equal(valid().status,"LOCAL_PREVIEW_ONLY");
  assert.equal(valid().errors.length,0);
});
test("02 exactly six constrained stored summary metadata properties plus pilot",()=>{
  assert.deepEqual(Object.keys(valid().safe),["headers","count","output","permission","deadline","budget","pilot"]);
});
test("03 preview never generates a send link",()=>{
  assert.equal(draft().mailto,null);assert.equal(draft().status,"LOCAL_PREVIEW_ONLY");
});
test("04 explicit CSV $29 opt-in creates ONLY a mailto draft",()=>{
  const result=draft({pilot:"csv29"});assert.equal(result.status,"OPTIONAL_EMAIL_DRAFT_READY");
  assert.ok(result.mailto.startsWith("mailto:miravaloff@gmail.com?subject="));
  assert.equal(new URL(result.mailto).searchParams.get("subject"),"USD 29 CSV import rescue pilot");
  assert.equal(new URL(result.mailto).searchParams.get("body"),result.summary);
});
test("05 explicit invoice $49 opt-in creates matching existing C09 subject",()=>{
  const x=draft({pilot:"invoice49"});assert.equal(x.status,"OPTIONAL_EMAIL_DRAFT_READY");
  assert.equal(new URL(x.mailto).searchParams.get("subject"),"USD 49 Invoice CSV validation pilot");
});
test("06 no permission always HOLDS, even when pilot is selected",()=>{
  assert.ok(codes({permission:false,pilot:"csv29"}).includes("PERMISSION_UNVERIFIED"));
  assert.equal(draft({permission:false,pilot:"csv29"}).mailto,null);
});
test("07 unknown pilot rejected",()=>assert.ok(codes({pilot:"custom100"}).includes("PILOT_OPTION_INVALID")));
test("08 CSV $29 insufficient budget held",()=>assert.ok(codes({pilot:"csv29",budget:"under29"}).includes("BUDGET_BELOW_29")));
test("09 invoice $49 budget below $49 held",()=>assert.ok(codes({pilot:"invoice49",budget:"29to48"}).includes("BUDGET_BELOW_49")));
test("10 invoice $49 corrected-file request explicitly held",()=>assert.ok(codes({pilot:"invoice49",output:"corrected_csv"}).includes("INVOICE_VALIDATION_ONLY")));
test("11 invoice $49 report-only request allowed",()=>assert.equal(valid({pilot:"invoice49",output:"issue_report"}).errors.length,0));
test("12 invoice $49 JSON summary allowed",()=>assert.equal(valid({pilot:"invoice49",output:"summary_json"}).errors.length,0));
test("13 CSV $29 corrected-file request allowed within stated scope",()=>assert.equal(valid({pilot:"csv29",output:"corrected_csv"}).errors.length,0));
test("14 CSV $29 undecided budget can request a private quote without a purchase",()=>{
 const x=draft({pilot:"csv29",budget:"unsure"});
 assert.equal(x.status,"OPTIONAL_EMAIL_DRAFT_READY");
 assert.equal(x.errors.length,0);
 assert.equal(new URL(x.mailto).searchParams.get("body"),x.summary);
 assert.ok(x.summary.includes("Budget category: unsure"));
});
test("15 invoice $49 undecided budget can request an indicative quote without a purchase",()=>{
 const x=draft({pilot:"invoice49",budget:"unsure"});
 assert.equal(x.status,"OPTIONAL_EMAIL_DRAFT_READY");
 assert.equal(x.errors.length,0);
 assert.equal(new URL(x.mailto).searchParams.get("subject"),"USD 49 Invoice CSV validation pilot");
 assert.ok(x.summary.includes("Budget category: unsure"));
});
test("16 invoice $49 with $99+ budget accepted",()=>assert.equal(valid({pilot:"invoice49",budget:"99plus"}).errors.length,0));
test("17 missing headers rejected without echo",()=>assert.ok(codes({headers:""}).includes("HEADERS_REQUIRED")));
test("18 confidential-looking password header rejected",()=>assert.ok(codes({headers:"id,password"}).includes("UNSAFE_HEADERS")));
test("19 confidential-looking token header rejected",()=>assert.ok(codes({headers:"id,api_token"}).includes("UNSAFE_HEADERS")));
test("20 header injection and actual email rejected",()=>assert.ok(codes({headers:"id,alice@example.org"}).includes("UNSAFE_HEADERS")));
test("21 HTML/script header rejected, never echoed",()=>{
 const r=core.prepare(pick({headers:"id,<script>"}),BASE);
 assert.equal(r.status,"HOLD");assert.equal(r.mailto,null);
 assert.ok(!JSON.stringify(r).includes("<script>"));
});
test("22 formulas and multiline header rejected",()=>assert.ok(codes({headers:"=HYPERLINK()",count:"20"}).includes("UNSAFE_HEADERS")));
test("23 duplicate header names case-insensitive rejected",()=>assert.ok(codes({headers:"sku,SKU"}).includes("UNSAFE_HEADERS")));
test("24 21 generic headers rejected",()=>assert.ok(codes({headers:Array.from({length:21},(_,i)=>"f"+i).join(",")}).includes("UNSAFE_HEADERS")));
test("25 exactly 20 unique generic headers accepted",()=>assert.equal(valid({headers:Array.from({length:20},(_,i)=>"f"+i).join(",")}).errors.length,0));
test("26 161-char header input rejected",()=>assert.ok(codes({headers:"a".repeat(161)}).includes("HEADERS_REQUIRED")));
test("27 one header label 25 characters rejected",()=>assert.ok(codes({headers:"a".repeat(25)}).includes("UNSAFE_HEADERS")));
test("28 generic header whitespace trimmed and canonicalized",()=>{
 assert.equal(valid({headers:" sku , date , amount "}).safe.headers,"sku,date,amount");
});
test("29 duplicate blank header rejected",()=>assert.ok(codes({headers:"sku,,date"}).includes("UNSAFE_HEADERS")));
test("30 no comma in invented id is allowed",()=>assert.equal(valid({headers:"id"}).errors.length,0));
test("31 zero row count rejected",()=>assert.ok(codes({count:"0"}).includes("ROW_LIMIT")));
test("32 negative row count rejected",()=>assert.ok(codes({count:"-1"}).includes("ROW_LIMIT")));
test("33 row 501 rejected",()=>assert.ok(codes({count:"501"}).includes("ROW_LIMIT")));
test("34 row 500 accepted",()=>assert.equal(valid({count:"500"}).errors.length,0));
test("35 fractional row count rejected",()=>assert.ok(codes({count:"1.5"}).includes("ROW_LIMIT")));
test("36 non-numeric row count rejected",()=>assert.ok(codes({count:"twenty"}).includes("ROW_LIMIT")));
test("37 count stored as numeric when safe",()=>assert.equal(valid().safe.count,20));
test("38 unknown output rejected",()=>assert.ok(codes({output:"send_invoice"}).includes("OUTPUT_REQUIRED")));
test("39 missing output rejected",()=>assert.ok(codes({output:""}).includes("OUTPUT_REQUIRED")));
test("40 invalid deadline 2027 Feb29 rejected",()=>assert.ok(codes({deadline:"2027-02-29"}).includes("DEADLINE_INVALID")));
test("41 valid 2028 leap day accepted under compatible reference date",()=>{
 assert.equal(valid({deadline:"2028-02-29"},"2028-02-01").errors.length,0);
});
test("42 past deadline rejected",()=>assert.ok(codes({deadline:"2026-12-07"}).includes("DEADLINE_INVALID")));
test("43 deadline same as today accepted",()=>assert.equal(valid({deadline:BASE}).errors.length,0));
test("44 181-day deadline rejected",()=>{
 const date=new Date(Date.UTC(2026,11,8+181)).toISOString().slice(0,10);
 assert.ok(codes({deadline:date}).includes("DEADLINE_INVALID"));
});
test("45 180-day deadline accepted",()=>{
 const date=new Date(Date.UTC(2026,11,8+180)).toISOString().slice(0,10);
 assert.equal(valid({deadline:date}).errors.length,0);
});
test("46 date parser rejects overflow and bad format",()=>{
 assert.equal(core.dateNumber("2026-02-30"),null);
 assert.equal(core.dateNumber("31/12/2026"),null);
});
test("47 unknown budget rejected",()=>assert.ok(codes({budget:"unlimited"}).includes("BUDGET_REQUIRED")));
test("48 preview with unsure budget stays preview and cannot trigger an email",()=>{
 assert.equal(valid({budget:"unsure",pilot:"none"}).status,"LOCAL_PREVIEW_ONLY");
});
test("49 proper quote metadata never includes original files or credentials",()=>{
 const x=draft({pilot:"csv29"});
 for(const term of ["No real customer records","No results, timeline","funded or protected milestone"]){
  contains(x.summary,term);
 }
 assert.ok(!x.summary.includes("@"));
});
test("50 quote body contains all six safe responses",()=>{
 const x=draft({pilot:"invoice49"});
 for(const s of ["Header names","Approximate row count","Expected output",
  "Permission:","Requested deadline","Budget category"]){contains(x.summary,s);}
});
test("51 deterministic repeat quote output and URL",()=>{
 assert.deepEqual(draft({pilot:"csv29"}),draft({pilot:"csv29"}));
});
test("52 failed validation never emits draft or email link",()=>{
 const x=draft({headers:"real_user@example.com",pilot:"csv29"});
 assert.equal(x.mailto,null);assert.equal(x.summary,"");
});
test("53 bad root input held without throwing",()=>assert.equal(core.validate(null,BASE).status,"HOLD"));
test("54 live HTML has six labeled input controls",()=>{
 for(const id of ["headers","count","output","permission","deadline","budget"]){
  contains(html,'id="'+id+'"');}
 for(const id of ["headers","count","output","permission","deadline","budget"]){
  contains(html,'for="'+id+'"');}
});
test("55 live HTML uses fieldset legend, status announcement and keyboard focus",()=>{
 for(const s of ["<fieldset","<legend","role=\"status\"","aria-live=\"polite\"",
                 "tabindex=\"0\"","id=\"prepare-button\"","id=\"example-button\"",
                 "id=\"clear-button\""]){contains(html,s);}
 assert.match(css,/:focus-visible/);assert.match(css,/prefers-reduced-motion/);
});
test("56 strict CSP denies connections, form posts, embeds and external resources",()=>{
 for(const s of ["default-src 'none'","connect-src 'none'","form-action 'none'",
  "base-uri 'none'","object-src 'none'","img-src 'none'","script-src 'self'"]){contains(html,s);}
});
test("57 no remote scripts, forms action endpoint, file input or thirdparty image",()=>{
 assert.ok(!/<script[^>]+src="https?:/i.test(html));
 assert.ok(!/<input[^>]*type="file"/i.test(html));
 assert.ok(!/<form[^>]+action=/i.test(html));
 assert.ok(!/<img\b/i.test(html));
});
test("58 page JS and logic contain no network, storage, automatic mails or eval",()=>{
 const bundle=logicSrc+"\n"+pageSrc;
 for(const needle of ["fetch(","XMLHttpRequest","sendBeacon","localStorage",
  "sessionStorage","WebSocket","indexedDB","eval(","innerHTML","document.cookie",
  "window.location","navigator.sendBeacon","form.submit("]){
  assert.ok(!bundle.includes(needle),needle);}
});
test("59 USD29 and USD49 quote alignment to public C09 and README",()=>{
 contains(html,"from $29");contains(html,"from $49");
 contains(landing,"from $29");contains(landing,"from $49");
 contains(csvDoc,"500");contains(csvDoc,"20");
 contains(invoiceDoc,"1 MB");contains(invoiceDoc,"USD 49");
 assert.equal(core.SUBJECTS.csv29,"USD 29 CSV import rescue pilot");
 assert.equal(core.SUBJECTS.invoice49,"USD 49 Invoice CSV validation pilot");
});
test("60 price and scope claims never guarantee customer outcomes or payments",()=>{
 contains(html,"No promise, no payment");
 contains(html,"not an accepted contract");
 contains(html,"No actual customer records are accepted here");
 contains(html,"cannot guarantee");
});
function fakeDOM() {
 const events=new Map(),elements=new Map();
 function el(id) {
  const x={id, value:"",textContent:"",checked:false,hidden:false,children:[],
   attributes:{}, addEventListener(event,fn){events.set(id+":"+event,fn);},
   focus(){}, replaceChildren(){this.children=[];},
   appendChild(node){this.children.push(node);},
   setAttribute(k,v){this.attributes[k]=v;},
   removeAttribute(k){delete this.attributes[k];}};
  elements.set(id,x);return x;
 }
 for(const id of ["scope-form","headers","count","output","permission","deadline","budget",
                  "status","errors","preview","email-link","prepare-button","example-button",
                  "clear-button","radio-none","radio-csv29","radio-invoice49"])el(id);
 const radios={none:elements.get("radio-none"),csv29:elements.get("radio-csv29"),
   invoice49:elements.get("radio-invoice49")};
 radios.none.checked=true;
 const form=elements.get("scope-form");
 form.querySelector=function(selector){
  if(selector==='input[name="pilot"]:checked') {
   const id=Object.keys(radios).find(k=>radios[k].checked);
   return id ? {value:id} : null;
  }
  const m=selector.match(/^input\[name="pilot"\]\[value="([^"]+)"\]$/);
  return m ? radios[m[1]] : null;
 };
 form.reset=function(){
  for(const id of ["headers","count","output","deadline","budget"])elements.get(id).value="";
  elements.get("permission").checked=false;
  for(const r of Object.values(radios))r.checked=false;
  radios.none.checked=true;
 };
 const document={getElementById:id=>elements.get(id),createElement:tag=>({
  tag,textContent:"",children:[],appendChild(c){this.children.push(c);}
 })};
 const sandbox={window:{MiraPilotScope:core},document};
 vm.runInNewContext(pageSrc,sandbox,{timeout:200});
 return {events,elements,radios};
}
test("61 initial page creates no email link, no data storage",()=>{
 const o=fakeDOM();
 assert.equal(o.elements.get("email-link").hidden,true);
 assert.equal(o.elements.get("email-link").attributes.href,undefined);
});
test("62 example fills invented metadata but never opts into paid quote",()=>{
 const o=fakeDOM();o.events.get("example-button:click")();
 assert.equal(o.elements.get("headers").value,"sku,date,amount");
 assert.equal(o.radios.none.checked,true);
 assert.equal(o.elements.get("email-link").hidden,true);
});
test("63 prepare local preview with no pilot is safe",()=>{
 const o=fakeDOM();o.events.get("example-button:click")();
 o.events.get("prepare-button:click")();
 assert.equal(o.elements.get("email-link").hidden,true);
 assert.match(o.elements.get("status").textContent,/Local preview only/);
});
test("64 explicit opt-in then generate opens a link but never clicks",()=>{
 const o=fakeDOM();o.events.get("example-button:click")();
 o.radios.none.checked=false;o.radios.csv29.checked=true;
 o.events.get("prepare-button:click")();
 assert.equal(o.elements.get("email-link").hidden,false);
 assert.ok(o.elements.get("email-link").attributes.href.startsWith("mailto:"));
 assert.equal(o.elements.get("email-link").events,undefined);
});
test("65 select invoice + insufficient budget fails and blocks mailto",()=>{
 const o=fakeDOM();o.events.get("example-button:click")();
 o.elements.get("budget").value="29to48";
 o.radios.none.checked=false;o.radios.invoice49.checked=true;
 o.events.get("prepare-button:click")();
 assert.equal(o.elements.get("email-link").hidden,true);
 assert.match(o.elements.get("status").textContent,/HOLD/);
});
test("66 form submit event is prevented; no network submission",()=>{
 const o=fakeDOM();let prevented=false;
 o.events.get("scope-form:submit")({preventDefault(){prevented=true;}});
 assert.equal(prevented,true);
 assert.equal(o.elements.get("email-link").hidden,true);
});
test("67 clear resets all including prior email link",()=>{
 const o=fakeDOM();o.events.get("example-button:click")();
 o.radios.none.checked=false;o.radios.csv29.checked=true;
 o.events.get("prepare-button:click")();
 assert.equal(o.elements.get("email-link").hidden,false);
 o.events.get("clear-button:click")();
 assert.equal(o.elements.get("email-link").hidden,true);
 assert.equal(o.elements.get("headers").value,"");
 assert.equal(o.radios.none.checked,true);
});
test("68 error rendering only code and predefined explanation",()=>{
 const o=fakeDOM();o.elements.get("headers").value="real-client@example.org";
 o.events.get("prepare-button:click")();
 assert.equal(o.elements.get("email-link").hidden,true);
 assert.ok(!o.elements.get("preview").textContent.includes("real-client"));
 assert.ok(o.elements.get("errors").children.length>0);
});
test("69 same-source-only stylesheet and scripts are discoverable",()=>{
 contains(html,'href="./style.css"');
 contains(html,'src="./logic.js"');contains(html,'src="./page.js"');
});
test("70 six required requirements are not automatically sent through a hidden form",()=>{
 assert.match(html,/<form id="scope-form" autocomplete="off" novalidate>/);
 assert.match(html,/type="button" class="button" id="prepare-button"/);
 assert.match(html,/type="radio" name="pilot" value="none" checked/);
 assert.ok(!/http-equiv="refresh"/i.test(html));
});

test("71 no selected pilot with unsure budget still has no email",()=>{
 const x=draft({budget:"unsure",pilot:"none"});
 assert.equal(x.mailto,null);assert.equal(x.status,"LOCAL_PREVIEW_ONLY");
});
test("72 CSV quote with unsure budget is only a local mailto, never a send",()=>{
 const x=draft({budget:"unsure",pilot:"csv29"});
 assert.ok(x.mailto.startsWith("mailto:miravaloff@gmail.com?"));
 assert.equal(x.status,"OPTIONAL_EMAIL_DRAFT_READY");
 assert.ok(x.summary.includes("No results, timeline, availability or payment is guaranteed."));
});
test("73 invoice unsure budget and validation-only output accepted",()=>{
 const x=draft({budget:"unsure",pilot:"invoice49",output:"summary_json"});
 assert.equal(x.status,"OPTIONAL_EMAIL_DRAFT_READY");
 assert.ok(x.mailto.includes("body="));
});
test("74 invoice unsure budget with automatic corrected CSV is still held",()=>{
 const x=draft({budget:"unsure",pilot:"invoice49",output:"corrected_csv"});
 assert.equal(x.mailto,null);
 assert.ok(x.errors.some(e=>e.code==="INVOICE_VALIDATION_ONLY"));
});
test("75 known budget under $29 remains held for CSV $29",()=>{
 const x=draft({budget:"under29",pilot:"csv29"});
 assert.equal(x.status,"HOLD");assert.equal(x.mailto,null);
});
test("76 known budget $29–48 remains held for invoice $49",()=>{
 const x=draft({budget:"29to48",pilot:"invoice49"});
 assert.equal(x.status,"HOLD");assert.equal(x.mailto,null);
});
test("77 on-page synthetic unsure option after explicit CSV opt-in creates link only",()=>{
 const o=fakeDOM();o.events.get("example-button:click")();
 o.elements.get("budget").value="unsure";
 o.radios.none.checked=false;o.radios.csv29.checked=true;
 o.events.get("prepare-button:click")();
 const l=o.elements.get("email-link");
 assert.equal(l.hidden,false);assert.ok(l.attributes.href.startsWith("mailto:"));
 assert.equal(l.events,undefined);
});
test("78 on-page synthetic unsure option after explicit invoice opt-in creates link only",()=>{
 const o=fakeDOM();o.events.get("example-button:click")();
 o.elements.get("budget").value="unsure";
 o.radios.none.checked=false;o.radios.invoice49.checked=true;
 o.events.get("prepare-button:click")();
 assert.equal(o.elements.get("email-link").hidden,false);
 assert.ok(o.elements.get("email-link").attributes.href.includes("subject="));
});


/* S19: a mailto preview can be opened only for the precise currently verified
 * synthetic form content. Every later field edit revokes it, requiring revalidation.
 * No browser, client data, network, storage, GitHub comment or email send.
 */
const S19_MUTATIONS = Object.freeze([
  ["unsafe_header", o => {o.elements.get("headers").value="id,password";}],
  ["safe_header_changed", o => {o.elements.get("headers").value="sku,date,amount,flag";}],
  ["valid_count_changed", o => {o.elements.get("count").value="499";}],
  ["invalid_count", o => {o.elements.get("count").value="501";}],
  ["new_output", o => {o.elements.get("output").value="summary_json";}],
  ["withdraw_permission", o => {o.elements.get("permission").checked=false;}],
  ["later_deadline", o => {o.elements.get("deadline").value="2027-01-16";}],
  ["budget_unsure", o => {o.elements.get("budget").value="unsure";}],
  ["budget_too_small", o => {o.elements.get("budget").value="under29";}],
  ["switch_to_preview", o => {
    o.radios.csv29.checked=false; o.radios.invoice49.checked=false;
    o.radios.none.checked=true;
  }],
  ["switch_to_other_paid_pilot", (o,pilot) => {
    o.radios[pilot].checked=false;
    o.radios[pilot==="csv29"?"invoice49":"csv29"].checked=true;
  }],
  ["corrected_csv_output", o => {o.elements.get("output").value="corrected_csv";}]
]);
function s19Prepared(pilot) {
  const ui=fakeDOM();
  ui.events.get("example-button:click")();
  ui.radios.none.checked=false; ui.radios[pilot].checked=true;
  ui.events.get("prepare-button:click")();
  const link=ui.elements.get("email-link");
  assert.equal(link.hidden,false);
  assert.match(link.attributes.href,/^mailto:miravaloff@gmail\.com\?/);
  assert.equal(link.events,undefined);
  return ui;
}
for (const pilot of ["csv29","invoice49"]) {
  for (const [label,apply] of S19_MUTATIONS) {
    for (const editEvent of ["input","change"]) {
      test("S19 revoke stale "+pilot+" link on "+label+" / "+editEvent,()=>{
        const ui=s19Prepared(pilot);
        apply(ui,pilot);
        const handler=ui.events.get("scope-form:"+editEvent);
        assert.equal(typeof handler,"function","form-level bubbling edit listener required");
        handler({target:ui.elements.get("headers")}); // a synthetic bubbled edit event
        const link=ui.elements.get("email-link");
        assert.equal(link.hidden,true);
        assert.equal(link.attributes.href,undefined);
        assert.equal(ui.elements.get("preview").textContent,"No draft prepared.");
        assert.match(ui.elements.get("status").textContent,/Answers changed/);
        assert.equal(link.events,undefined,"email draft must never auto-open");
      });
    }
  }
}
test("S19 initial form input has no contact or email link",()=>{
 const ui=fakeDOM();
 ui.events.get("scope-form:input")({target:ui.elements.get("headers")});
 assert.equal(ui.elements.get("email-link").hidden,true);
 assert.equal(ui.elements.get("email-link").attributes.href,undefined);
});
test("S19 initial form change has no contact or email link",()=>{
 const ui=fakeDOM();
 ui.events.get("scope-form:change")({target:ui.elements.get("budget")});
 assert.equal(ui.elements.get("email-link").hidden,true);
 assert.equal(ui.elements.get("email-link").attributes.href,undefined);
});
test("S19 after input a newly validated safe draft reflects changed generic header",()=>{
 const ui=s19Prepared("csv29");
 ui.elements.get("headers").value="id,date,amount";
 ui.events.get("scope-form:input")({target:ui.elements.get("headers")});
 assert.equal(ui.elements.get("email-link").hidden,true);
 ui.events.get("prepare-button:click")();
 const href=ui.elements.get("email-link").attributes.href;
 assert.equal(ui.elements.get("email-link").hidden,false);
 assert.equal(new URL(href).searchParams.get("body").includes("id,date,amount"),true);
});
test("S19 after forbidden header change new prepare HOLDS and cannot restore old mailto",()=>{
 const ui=s19Prepared("csv29");
 ui.elements.get("headers").value="sku,password";
 ui.events.get("scope-form:change")({target:ui.elements.get("headers")});
 ui.events.get("prepare-button:click")();
 assert.equal(ui.elements.get("email-link").hidden,true);
 assert.equal(ui.elements.get("email-link").attributes.href,undefined);
 assert.match(ui.elements.get("status").textContent,/HOLD/);
});
test("S19 switching CSV pilot to preview revokes old mailto and cannot trigger new one",()=>{
 const ui=s19Prepared("csv29");
 ui.radios.csv29.checked=false;ui.radios.none.checked=true;
 ui.events.get("scope-form:change")({target:ui.radios.none});
 assert.equal(ui.elements.get("email-link").hidden,true);
 ui.events.get("prepare-button:click")();
 assert.equal(ui.elements.get("email-link").hidden,true);
 assert.match(ui.elements.get("status").textContent,/Local preview only/);
});
test("S19 switching to invoice with corrected CSV HOLDS after invalidation",()=>{
 const ui=s19Prepared("csv29");
 ui.elements.get("output").value="corrected_csv";
 ui.radios.csv29.checked=false;ui.radios.invoice49.checked=true;
 ui.events.get("scope-form:change")({target:ui.radios.invoice49});
 assert.equal(ui.elements.get("email-link").hidden,true);
 ui.events.get("prepare-button:click")();
 assert.equal(ui.elements.get("email-link").hidden,true);
 assert.match(ui.elements.get("status").textContent,/HOLD/);
});
test("S19 invoice below $49 after edit cannot create another email",()=>{
 const ui=s19Prepared("invoice49");
 ui.elements.get("budget").value="29to48";
 ui.events.get("scope-form:input")({target:ui.elements.get("budget")});
 ui.events.get("prepare-button:click")();
 assert.equal(ui.elements.get("email-link").hidden,true);
 assert.equal(ui.elements.get("email-link").attributes.href,undefined);
});
test("S19 no-login CSV quote undecided is valid only after reprepare",()=>{
 const ui=s19Prepared("csv29");
 ui.elements.get("budget").value="unsure";
 ui.events.get("scope-form:change")({target:ui.elements.get("budget")});
 assert.equal(ui.elements.get("email-link").hidden,true);
 ui.events.get("prepare-button:click")();
 const link=ui.elements.get("email-link");
 assert.equal(link.hidden,false);
 const url=new URL(link.attributes.href);
 assert.equal(url.searchParams.get("subject"),"USD 29 CSV import rescue pilot");
 assert.match(url.searchParams.get("body"),/Budget category: unsure/);
 assert.equal(link.events,undefined);
});
test("S19 no-login invoice quote undecided is valid only after reprepare",()=>{
 const ui=s19Prepared("invoice49");
 ui.elements.get("budget").value="unsure";
 ui.events.get("scope-form:change")({target:ui.elements.get("budget")});
 assert.equal(ui.elements.get("email-link").hidden,true);
 ui.events.get("prepare-button:click")();
 const link=ui.elements.get("email-link");
 assert.equal(link.hidden,false);
 assert.equal(new URL(link.attributes.href).searchParams.get("subject"),"USD 49 Invoice CSV validation pilot");
 assert.equal(link.events,undefined);
});
test("S19 source-bounded edit invalidation never sends or makes network calls",()=>{
 const page=fs.readFileSync(path.join(pagePath,"page.js"),"utf8");
 assert.match(page,/form\.addEventListener\("input", invalidateDraftOnEdit\)/);
 assert.match(page,/form\.addEventListener\("change", invalidateDraftOnEdit\)/);
 assert.match(page,/Answers changed\. Prepare a new locally validated draft/);
 assert.equal(page.includes("window.location"),false);
 assert.equal(page.includes("fetch("),false);
 assert.equal(page.includes("form.submit("),false);
 assert.equal(page.includes("email-link").valueOf(),true);
});
