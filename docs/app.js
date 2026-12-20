/* SiteLeader web · HTML5 εφαρμογή (PWA)
   Nikolaos K. Paridis (aka nikkpap) · ALU DEV TEAM
   Δεδομένα: σε αυτή τη συσκευή (localStorage) ή σε SiteLeader server (/api/data · /api/sync),
   συμβατά με το siteleader_data.json του προγράμματος PC (σφραγίδες _u / _deleted). */
"use strict";
const APP_VER = "1.66.0";
/** Η σελίδα ανοίχτηκε από τον ίδιο τον SiteLeader server (http://IP:8766/app/) → αυτόματη σύνδεση εκεί. */
const ON_SERVER = /\/app(\/|$)/.test(location.pathname) && !/github\.io$/i.test(location.hostname) && /^https?:$/.test(location.protocol);
const LS = { data: "sl.data", snap: "sl.snap", cfg: "sl.cfg", prev: "sl.prev" };
const DAY_MODES = ["Ημερολογιακές ημέρες", "Χωρίς Κυριακές (Δευ–Σαβ)", "Μόνο εργάσιμες (Δευ–Παρ)"];
const TRADES = ["Σιδεράδες", "Καλουπατζήδες", "Μπετατζήδες", "Χειριστές μηχανημάτων", "Οδηγοί φορτηγών", "Εργάτες",
  "Ηλεκτρολόγοι", "Υδραυλικοί", "Ηλεκτροσυγκολλητές", "Μηχανουργοί / συναρμολογητές", "Τοπογράφοι", "Μηχανικοί", "Εργοδηγοί"];
const MACHINE_TYPES = [["Mini εκσκαφέας (1–3 t)", 3], ["Mini φορτωτής (Bobcat)", 5], ["Σκαπτικοφορτωτής (JCB 3CX)", 8],
  ["Τηλεσκοπικός φορτωτής (Manitou)", 7], ["Περονοφόρο (κλαρκ)", 4], ["Εκσκαφέας λαστιχοφόρος", 12],
  ["Εκσκαφέας ερπυστριοφόρος ~20 t", 17], ["Εκσκαφέας ερπυστριοφόρος 30 t+", 24], ["Φορτωτής λαστιχοφόρος", 14],
  ["Προωθητήρας (μπουλντόζα)", 22], ["Ισοπεδωτής (γκρέιντερ)", 15], ["Οδοστρωτήρας μικρός (διπλός κύλινδρος)", 4],
  ["Οδοστρωτήρας 10–12 t", 9], ["Γερανός παπαγάλος (γερανοφόρο φορτηγό)", 9], ["Γερανός αυτοκινούμενος", 15],
  ["Φορτηγό 2αξονικό", 10], ["Φορτηγό 3αξονικό (ανατρεπόμενο)", 14], ["Φορτηγό 4αξονικό", 16], ["Επικαθήμενο (τράκτορας)", 18],
  ["Μπετονιέρα (βαρέλα)", 10], ["Αντλία σκυροδέματος", 14], ["Πασσαλομηχανή / γεωτρύπανο", 20], ["Γεννήτρια ~20 kVA", 4],
  ["Γεννήτρια ~100 kVA", 15], ["Αεροσυμπιεστής", 6], ["Δονητική πλάκα", 1]];
const HS_DEFAULT_TPL = {
  sub: [{ name: "Αναγγελία Τεχνικού Ασφαλείας (sepenet.gr)", exp: true }, { name: "Βιβλίο Υποδείξεων Τεχνικού Ασφαλείας" },
    { name: "Επίσημη λίστα / συμφωνητικά προσωπικού (Έντυπο 4 ή αντίστοιχο)" }, { name: "Πιστοποιητικά και έγγραφα εξοπλισμού" },
    { name: "Μελέτη Εκτίμησης Επαγγελματικού Κινδύνου (Risk Assessment)" }, { name: "Βιβλίο ατυχημάτων (αθεώρητο)" },
    { name: "Ορισμός Υπεύθυνου Ασφαλείας (όχι ο Τεχνικός Ασφαλείας)" }, { name: "Έντυπο υπογραφής ΣΑΥ (υπογεγραμμένο & σφραγισμένο)" },
    { name: "Λίστα προσωπικού" }],
  person: [{ name: "Πιστοποιητικά προσωπικού (άδειες ειδικότητας)", exp: true }, { name: "Χρεωστικό έντυπο Μ.Α.Π." },
    { name: "Δελτίο καταλληλότητας – Παθολόγος", exp: true }, { name: "Δελτίο καταλληλότητας – Καρδιολόγος", exp: true }],
  machine: [{ name: "Άδεια μηχανήματος" }, { name: "Ασφάλεια μηχανήματος", exp: true }, { name: "Τέλη χρήσης", exp: true },
    { name: "Συντήρηση" }, { name: "Πιστοποιητικό ανυψωτικής ικανότητας", exp: true }, { name: "Φάρος" },
    { name: "Ήχος οπισθοπορείας" }, { name: "Φαρμακείο" }, { name: "Τρίγωνο" }, { name: "Spill kit" }]
};
const CIVIL_KW_DEFAULT = "civil, πολιτικ, χωματ, εκσκαφ, εξυγιαν, σκυροδ, μπετ, θεμελ, βασε, βάσ, οπλισμ, ξυλοτυπ, καλουπ, επιχωσ, διαμορφ, αποξηλ, τσιμεντ, οδοποι, αποστραγγ, φρεατ, σωλην, τοιχ, περιφραξ, αμμοχαλ, ασφαλτ, κρασπεδ, πλακοστρ, κανάλ, καναλ, τάφρ, ταφρ";
const ALL_CAPS = ["diary", "diary_all", "plan", "hs", "reports", "users", "settings", "server"];

/* ───────────────────────── βοηθητικά */
const $ = (s, r = document) => r.querySelector(s);
const $$ = (s, r = document) => Array.from(r.querySelectorAll(s));
const esc = s => String(s ?? "").replace(/[&<>"']/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
const clone = o => JSON.parse(JSON.stringify(o));
const newId = () => (crypto.randomUUID ? crypto.randomUUID().replace(/-/g, "") : (Date.now().toString(16) + Math.random().toString(16).slice(2))).slice(0, 12);
const num = (v, d = 0) => { const x = parseFloat(String(v ?? "").replace(",", ".")); return isFinite(x) ? x : d; };
const fmtN = (v, dg = 1) => (Math.round(v * 10 ** dg) / 10 ** dg).toLocaleString("el-GR");
const fold = s => String(s || "").toLowerCase().normalize("NFD").replace(/[̀-ͯ]/g, "").replace(/ς/g, "σ");
const pad = n => String(n).padStart(2, "0");
const iso = d => `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}`;
const today = () => iso(new Date());
const pdate = s => { if (!s) return null; const m = /^(\d{4})-(\d{2})-(\d{2})/.exec(s); return m ? new Date(+m[1], +m[2] - 1, +m[3]) : null; };
const addDays = (d, n) => { const x = new Date(d); x.setDate(x.getDate() + n); return x; };
const dayDiff = (a, b) => Math.round((b - a) / 86400000);
const fmtD = s => { const d = pdate(s); return d ? `${pad(d.getDate())}/${pad(d.getMonth() + 1)}/${d.getFullYear()}` : "—"; };
const WD = ["Κυριακή", "Δευτέρα", "Τρίτη", "Τετάρτη", "Πέμπτη", "Παρασκευή", "Σάββατο"];
function wmo(code) {
  const c = +code;
  if (c === 0) return ["☀️", "Αίθριος"]; if (c <= 2) return ["🌤", "Λίγα σύννεφα"]; if (c === 3) return ["☁️", "Συννεφιά"];
  if (c <= 48) return ["🌫", "Ομίχλη"]; if (c <= 57) return ["🌦", "Ψιχάλα"]; if (c <= 67) return ["🌧", "Βροχή"];
  if (c <= 77) return ["❄️", "Χιόνι"]; if (c <= 82) return ["🌧", "Μπόρες"]; if (c <= 86) return ["🌨", "Χιονόπτωση"];
  if (c >= 95) return ["⛈", "Καταιγίδα"]; return ["🌡", "—"];
}

/* ───────────────────────── κατάσταση */
const S = {
  data: null, snap: null, cfg: {}, pid: null, view: "today", me: null, rev: 0,
  syncing: false, syncTimer: null, lastSync: 0, online: false, diaryDate: today(), gZoom: 2, taskFilter: "all", taskQ: ""
};
function loadLS(k, d) { try { const v = localStorage.getItem(k); return v ? JSON.parse(v) : d; } catch (e) { return d; } }
function saveLS(k, v) {
  try { localStorage.setItem(k, JSON.stringify(v)); return true; }
  catch (e) { toast("⚠ Δεν χωράει άλλο στη μνήμη του browser – κάνε 📤 Εξαγωγή και καθάρισε παλιά έργα"); return false; }
}
function persist() { saveLS(LS.data, S.data); saveLS(LS.snap, S.snap); saveLS(LS.cfg, S.cfg); }
const isServer = () => !!(S.cfg.server && S.cfg.pin !== undefined && S.cfg.connected);
const caps = () => isServer() && S.me ? (S.me.role === "admin" || S.me.owner || S.me.legacy ? ALL_CAPS : S.me.caps || []) : ALL_CAPS;
const can = c => caps().includes(c);

/* ───────────────────────── σφραγίδες αλλαγών (ίδια λογική με το PC: stamp / _u / _deleted) */
const NESTED = ["units", "tasks", "log", "stop_days", "weather", "lg_items", "lg_moves", "punch", "measure", "drawings"];   // ίδια με το PC (_NESTED)
function canon(v) {
  if (Array.isArray(v)) return "[" + v.map(canon).join(",") + "]";
  if (v && typeof v === "object") return "{" + Object.keys(v).sort().map(k => JSON.stringify(k) + ":" + canon(v[k])).join(",") + "}";
  return JSON.stringify(v ?? null);
}
const sig = o => canon(Object.fromEntries(Object.entries(o).filter(([k]) => k !== "_u")));
const head = p => Object.fromEntries(Object.entries(p).filter(([k]) => !NESTED.includes(k) && k !== "_u"));
function* entities(d) {
  for (const x of d.library || []) yield ["lib:" + x.name, x, x];
  for (const x of d.users || []) if (x.id) yield ["user:" + x.id, x, x];
  for (const k of ["mail", "site_cfg"]) if (d[k] && typeof d[k] === "object") yield ["cfg:" + k, d[k], d[k]];
  for (const p of d.projects || []) {
    yield ["project:" + p.id, p, head(p)];
    for (const u of p.units || []) yield ["unit:" + u.id, u, u];
    for (const t of p.tasks || []) yield ["task:" + t.id, t, t];
    for (const e of p.log || []) yield ["log:" + e.id, e, e];
    for (const s of p.stop_days || []) yield [`stop:${p.id}:${s.date}`, s, s];
    // 📦 📌 📐 🗂 κάθε στοιχείο με δική του σφραγίδα (αλλιώς μια διόρθωση / διαγραφή από το web χανόταν στη συγχώνευση)
    for (const [k, pf] of [["lg_items", "lgi"], ["lg_moves", "lgm"], ["punch", "pun"], ["measure", "msr"], ["drawings", "drw"]])
      for (const x of p[k] || []) if (x && x.id) yield [`${pf}:${x.id}`, x, x];
  }
}
/* 🕒 οι αλλαγές σφραγίζονται με την ώρα του server (λάθος ρολόι συσκευής ≠ χαμένες αλλαγές) */
const nowMs = () => Date.now() + (S.clockOff || 0);
function clockFrom(j, t0, t1) {
  if (!j || !j.now || t1 - t0 > 20000) return;
  const off = Math.round(j.now - (t0 + t1) / 2);
  S.clockOff = Math.abs(off) > 2000 ? off : 0;
}
function stamp(old, nw) {
  const ts = nowMs();
  for (const p of nw.projects || []) { p.task_order = (p.tasks || []).map(t => t.id); p.unit_order = (p.units || []).map(u => u.id); }
  nw._deleted = nw._deleted || {};
  if (!old) { for (const [, e] of entities(nw)) if (!e._u) e._u = ts; return; }
  const om = new Map(); for (const [k, , s] of entities(old)) om.set(k, sig(s));
  const seen = new Set();
  for (const [k, e, s] of entities(nw)) { seen.add(k); if (!e._u || !om.has(k) || om.get(k) !== sig(s)) e._u = ts; }
  for (const k of om.keys()) if (!seen.has(k)) nw._deleted[k] = ts;
  const cut = ts - 365 * 864e5; for (const k in nw._deleted) if (nw._deleted[k] < cut) delete nw._deleted[k];
}
/** Κάθε αλλαγή περνά από εδώ: σφραγίδα → αποθήκευση → (server) συγχρονισμός → ξανασχεδιασμός. */
function commit(msg) {
  // ↶ ιστορικό για αναίρεση (ίδιο με το PC: έως 30 βήματα, μόνο αυτής της συσκευής)
  if (!S.noUndo && S.snap) { (S.undo = S.undo || []).push(S.snap); if (S.undo.length > 30) S.undo.shift(); S.redo = []; }
  stamp(S.snap, S.data); S.snap = clone(S.data); persist(); undoBtns();
  if (msg) toast(msg);
  if (isServer()) { S.cfg.dirty = true; saveLS(LS.cfg, S.cfg); queueSync(800); }
  render();
}

/* ───────────────────────── μοντέλο */
function newProject(name = "Νέο έργο") {
  return { id: newId(), name, location: "", client: "", contractor: "", manager: "", notes: "", day_mode: 0, logo: "", lat: "", lon: "",
    rain_mm: 10, frost_c: -3, site_code: "", units: [{ id: newId(), name: "Γενικά" }], tasks: [], log: [], stop_days: [], weather: {},
    auto_sched: true, subs: [], sig: { left: { name: "", role: "Εκπρόσωπος πελάτη" }, right: { name: "", role: "Site Manager" }, admie: { company: "ΑΔΜΗΕ", name: "", role: "Επιβλέπων μηχανικός" } }, sig_left: "client" };
}
function migrateProject(p) {
  const d = newProject(); for (const k in d) if (p[k] === undefined) p[k] = d[k];
  if (!p.units.length) p.units.push({ id: newId(), name: "Γενικά" });
  p.sig = p.sig || {}; p.sig.left = p.sig.left || {}; p.sig.right = p.sig.right || {}; p.sig.admie = p.sig.admie || {};
  for (const t of p.tasks) {
    const td = { unit: p.units[0].id, category: "", weight: 5, uom: "", qty_total: 0, start: "", end: "", progress: 0, plan_start: "", plan_end: "", notes: "", deps: [], checklist: [], photos: [] };
    for (const k in td) if (t[k] === undefined) t[k] = td[k];
  }
  for (const e of p.log || []) if (Array.isArray(e.crew)) setCrew(e, e.crew_lines && e.crew_lines.length ? e.crew_lines : e.crew.filter(Boolean));
  return p;
}
const P = () => (S.data.projects || []).find(p => p.id === S.pid) || null;
const status = t => t.end ? "done" : t.start ? "progress" : "todo";
const ST_LABEL = { todo: "⏳ Δεν ξεκίνησε", progress: "▶ Σε εξέλιξη", done: "✔ Ολοκληρώθηκε" };
const wgt = t => Math.max(0, parseInt(t.weight ?? 1) || 0);
function isWork(d, mode, stops) {
  const w = d.getDay();
  if (mode === 1 && w === 0) return false; if (mode === 2 && (w === 0 || w === 6)) return false;
  return !stops.has(iso(d));
}
function countDays(a, b, mode, stops) {
  if (!a || !b || b < a) return 0; let n = 0;
  for (let d = new Date(a); d <= b; d = addDays(d, 1)) if (isWork(d, mode, stops)) n++;
  return n;
}
class Calc {
  constructor(p) {
    this.p = p; this.t0 = pdate(today()); this.mode = +p.day_mode || 0;
    this.stops = new Set((p.stop_days || []).map(s => s.date));
    this.byId = Object.fromEntries(p.tasks.map(t => [t.id, t]));
    this.unitName = Object.fromEntries(p.units.map(u => [u.id, u.name]));
    const raw = {};
    for (const e of p.log || []) {
      if (!pdate(e.date) || !this.byId[e.task]) continue;
      let pct = e.pct; pct = pct !== null && pct !== undefined && String(pct) !== "" && +pct >= 0 ? +pct : -1;
      (raw[e.task] = raw[e.task] || []).push([e.date, num(e.qty), pct]);
    }
    this.logs = {};
    for (const [tid, L] of Object.entries(raw)) {
      L.sort((a, b) => a[0] < b[0] ? -1 : a[0] > b[0] ? 1 : 0); let c = 0;
      this.logs[tid] = { dates: L.map(x => x[0]), cum: L.map(x => (c += x[1])), pcts: L.filter(x => x[2] >= 0).map(x => [x[0], x[2]]) };
    }
  }
  qtyDone(t, upto) {
    const L = this.logs[t.id]; if (!L) return 0; if (!upto) return L.cum[L.cum.length - 1];
    let v = 0; for (let i = 0; i < L.dates.length; i++) { if (L.dates[i] <= upto) v = L.cum[i]; else break; } return v;
  }
  progress(t) {
    const st = status(t); if (st === "done") return 100; if (st === "todo") return 0;
    const ps = (t.parts || []).filter(x => x && typeof x === "object");
    if (ps.length) {
      let tw = 0, s = 0;
      for (const x of ps) { const w = Math.max(.1, num(x.weight, 1)); tw += w; s += w * (x.end ? 100 : x.start ? Math.min(99, +x.progress || 0) : 0); }
      return Math.max(0, Math.min(99, Math.floor(s / tw)));
    }
    const q = num(t.qty_total); if (q > 0) return Math.max(0, Math.min(99, Math.floor(this.qtyDone(t) / q * 100)));
    let pr = +t.progress || 0; const L = this.logs[t.id];
    if (L && L.pcts.length) pr = Math.max(pr, L.pcts[L.pcts.length - 1][1]);
    return Math.max(0, Math.min(99, pr));
  }
  actualAt(t, ds) {
    const s = t.start; if (!s || ds < s) return 0; if (t.end && ds >= t.end) return 100;
    const q = num(t.qty_total); if (q > 0) return Math.min(99, this.qtyDone(t, ds) / q * 100);
    const L = this.logs[t.id];
    if (L && L.pcts.length) { const pr = L.pcts.filter(x => x[0] <= ds); if (pr.length) return pr[pr.length - 1][1]; }
    const sd = pdate(s), d = pdate(ds);
    if (t.end) { const e = pdate(t.end); return 100 * (dayDiff(sd, d) + 1) / (dayDiff(sd, e) + 1); }
    const cur = this.progress(t); if (d >= this.t0) return cur;
    return cur * dayDiff(sd, d) / Math.max(1, dayDiff(sd, this.t0));
  }
  static plannedAt(t, ds) {
    if (!t.plan_start || !t.plan_end) return null; if (ds < t.plan_start) return 0; if (ds >= t.plan_end) return 100;
    const a = pdate(t.plan_start), b = pdate(t.plan_end), d = pdate(ds);
    return 100 * (dayDiff(a, d) + 1) / (dayDiff(a, b) + 1);
  }
  overall(tasks = this.p.tasks) { const W = tasks.reduce((a, t) => a + wgt(t), 0); return W ? tasks.reduce((a, t) => a + wgt(t) * this.progress(t), 0) / W : 0; }
  plannedOverall(tasks = this.p.tasks, ds = today()) {
    const pl = tasks.filter(t => t.plan_start && t.plan_end); const W = pl.reduce((a, t) => a + wgt(t), 0);
    return W ? pl.reduce((a, t) => a + wgt(t) * Calc.plannedAt(t, ds), 0) / W : null;
  }
  curve() {
    const tasks = this.p.tasks, planned = tasks.filter(t => t.plan_start && t.plan_end), base = planned.length ? planned : tasks;
    const ds = [...base.filter(t => t.start).map(t => t.start), ...planned.map(t => t.plan_start)].sort();
    if (!ds.length) return null;
    const ends = [today(), ...planned.map(t => t.plan_end), ...base.filter(t => t.end).map(t => t.end)].sort();
    const d0 = pdate(ds[0]), d1 = pdate(ends[ends.length - 1]); const n = dayDiff(d0, d1) + 1, step = n > 400 ? 7 : 1;
    const dates = []; for (let i = 0; i < n; i += step) dates.push(iso(addDays(d0, i)));
    if (dates[dates.length - 1] !== iso(d1)) dates.push(iso(d1));
    const W = base.reduce((a, t) => a + wgt(t), 0) || 1;
    const act = dates.map(d => d <= today() ? base.reduce((a, t) => a + wgt(t) * this.actualAt(t, d), 0) / W : null);
    const pl = planned.length ? dates.map(d => this.plannedOverall(planned, d)) : null;
    return { dates, act, pl };
  }
  late(t) { return status(t) !== "done" && t.plan_end && t.plan_end < today(); }
}
function isCivil(p, t) {
  if (t.civil === true || t.civil === false) return t.civil;
  const kw = String(p.civil_kw || CIVIL_KW_DEFAULT).split(",").map(k => fold(k.trim())).filter(Boolean);
  const unit = (p.units.find(u => u.id === t.unit) || {}).name || "";
  const txt = fold([t.category, t.name, unit].join(" "));
  return kw.some(k => txt.includes(k));
}
/** 👷 γραμμές προσωπικού – ίδιο σχήμα με PC/κινητό: crew_lines[] + crew (κείμενο) + workers */
function crewLines(e) {
  const l = Array.isArray(e.crew_lines) && e.crew_lines.length ? e.crew_lines : Array.isArray(e.crew) ? e.crew
    : (+e.workers || 0) > 0 ? [{ sub: typeof e.crew === "string" ? e.crew : "", trade: "", n: +e.workers, hours: 0 }] : [];
  return l.filter(c => c && (+c.n || 0) > 0)
    .map(c => (typeof c.names === "string" ? { ...c, names: c.names.split(",").map(x => x.trim()).filter(Boolean) } : c));
}
function setCrew(e, lines) { e.crew_lines = lines; e.crew = (lines.find(l => l.sub) || {}).sub || ""; e.workers = lines.reduce((a, l) => a + (+l.n || 0), 0); }
function workHours(p) { return num(p.work_hours, 8) || 8; }
/** 👷 Συνεργεία της ημέρας χωρίς διπλομέτρημα (ίδιο με το PC): ανά εργολάβο + ειδικότητα το μέγιστο (άτομα ή διαφορετικά ονόματα) και οι μέγιστες ώρες. */
function dayCrew(p, logs) {
  const m = {};
  for (const e of logs) for (const l of crewLines(e)) {
    const k = (l.sub || "—") + " · " + (l.trade || "—"), x = m[k] || (m[k] = { sub: l.sub, trade: l.trade, n: 0, h: 0, names: new Set() });
    (l.names || []).forEach(n => x.names.add(n));
    x.n = Math.max(x.n, +l.n || 0, x.names.size); x.h = Math.max(x.h, num(l.hours) || num(e.hours) || workHours(p));
  }
  return m;
}
function manHours(p, e) { return crewLines(e).reduce((a, c) => a + (+c.n || 0) * (num(c.hours) || num(e.hours) || workHours(p)), 0); }
function parseMachines(txt) {
  const out = [];
  for (let part of String(txt || "").split(/[,;\n+]/)) {
    part = part.trim().replace(/\s+/g, " "); if (!part) continue;
    let m = /^(\d+)\s*(?:[x×χ]\s*)?(.+)$/i.exec(part);
    if (m && !/^\d+\s*(?:m|t|kg|τ)\b/i.test(part)) { out.push([m[2].trim(), +m[1]]); continue; }
    m = /^(.+?)\s*[x×χ]\s*(\d+)$/i.exec(part) || /^(.+?)\s*\((\d+)\)$/.exec(part);
    out.push(m ? [m[1].trim(), +m[2]] : [part, 1]);
  }
  return out;
}
function subsMachines(p) {
  const out = [];
  for (const s of p.subs || []) for (const m of s.machines || []) if (m.name && !m.inactive && !s.inactive) out.push({ ...m, sub: s.name });
  return out;
}
function machineLph(p, name) {
  const f = fold(name); const m = subsMachines(p).find(x => fold(x.name) === f || f.includes(fold(x.name)));
  if (m && num(m.lph)) return num(m.lph);
  const t = MACHINE_TYPES.find(([n]) => fold(n) === f || f.includes(fold(n).split(" (")[0])); return t ? t[1] : 0;
}

/* ───────────────────────── H&S */
function hsRoot(p) {
  const hs = p.hs = p.hs || {}; hs.items = hs.items || []; if (!hs.tpl) hs.tpl = clone(HS_DEFAULT_TPL); if (hs.warn === undefined) hs.warn = 10;
  return hs;
}
const hsShort = n => String(n || "").replace(/^\s*\d+[.)]\s*/, "").trim();
const hsReqs = (hs, it) => [...(hs.tpl[it.kind] || []), ...(it.extra_reqs || [])];
function hsDocStatus(req, doc, warn) {
  doc = doc || {}; if (doc.na) return ["na", null];
  const has = !!(doc.ok || (doc.files || []).length), exp = pdate(doc.expiry);
  if (req.exp && exp) { const days = dayDiff(pdate(today()), exp); if (days < 0) return ["exp", days]; if (days <= warn) return ["warn", days]; return ["ok", days]; }
  if (req.exp && has) return ["warn", null];
  return [has ? "ok" : "miss", null];
}
const HS_RANK = { na: 0, ok: 1, warn: 2, miss: 3, exp: 4 };
const HS_CHIP = { na: ["", "— Δεν απαιτείται"], ok: ["ok", "✔ OK"], warn: ["warn", "⚠ Λήγει"], miss: ["bad", "✖ Λείπει"], exp: ["bad", "⛔ Έληξε"] };
function hsItemStatus(hs, it) {
  let worst = "ok", bad = 0;
  for (const r of hsReqs(hs, it)) { const [st] = hsDocStatus(r, (it.docs || {})[r.name], +hs.warn || 10); if (HS_RANK[st] > HS_RANK[worst]) worst = st; if (st === "miss" || st === "exp") bad++; }
  return [worst, bad];
}
/** Μητρώο υπεργολάβων → φάκελοι H&S (υπεργολάβος, άτομα, μηχανήματα) + αυτόματη «Λίστα προσωπικού». */
function hsSync(p) {
  const hs = hsRoot(p); let changed = false;
  const have = new Map(hs.items.filter(x => x.kind === "sub").map(x => [fold(x.name), x]));
  for (const s of p.subs || []) {
    if (!s.name) continue;
    let x = have.get(fold(s.name));
    if (!x) { x = { id: newId(), kind: "sub", name: s.name, contact: s.phone || "", docs: {} }; hs.items.push(x); have.set(fold(s.name), x); changed = true; }
    for (const k of ["hs_tech", "hs_tech_phone", "hs_tech_email", "safety_rep", "contact", "notes"]) {
      const v = k === "contact" ? (s.contact || s.phone || "") : (s[k] || ""); if ((x[k] || "") !== v) { x[k] = v; changed = true; }
    }
    if (!!x.inactive !== !!s.inactive) { x.inactive = !!s.inactive; changed = true; }
    const lreq = (hs.tpl.sub || []).find(r => fold(r.name).includes("λιστα προσωπικου"));
    if (lreq) {
      const ppl = (s.people || []).filter(y => y.name && !y.inactive); x.docs = x.docs || {}; const doc = x.docs[lreq.name] = x.docs[lreq.name] || {};
      const want = ppl.length ? `Από το μητρώο: ${ppl.length} άτομα – ` + ppl.map(y => y.name).join(", ") : "";
      if (ppl.length && (!doc.auto || doc.notes !== want || !doc.ok)) { Object.assign(doc, { ok: true, auto: true, notes: want }); changed = true; }
      else if (!ppl.length && doc.auto) { delete doc.ok; delete doc.auto; delete doc.notes; changed = true; }
    }
    for (const [kind, key] of [["machine", "machines"], ["person", "people"]]) for (const m of s[key] || []) {
      if (!m.name) continue;
      let y = hs.items.find(z => z.kind === kind && fold(z.sub) === fold(s.name) && fold(z.name) === fold(m.name));
      const want = kind === "machine" ? { plate: m.plate || "", operator: m.operator || "", lph: m.lph || 0 } : { role: m.role || "", phone: m.phone || "" };
      if (!y) { hs.items.push({ id: newId(), kind, name: m.name, sub: s.name, docs: {}, inactive: !!m.inactive, ...want }); changed = true; }
      else for (const [k, v] of Object.entries(want)) if (v && y[k] !== v) { y[k] = v; changed = true; }
    }
  }
  return changed;
}

/* ───────────────────────── καιρός (Open-Meteo) */
async function geocode(q) {
  const r = await fetch(`https://geocoding-api.open-meteo.com/v1/search?name=${encodeURIComponent(q)}&count=1&language=el`);
  const j = await r.json(); return (j.results || [])[0] || null;
}
async function fetchWeather(p, quiet) {
  if (!p) return;
  if ((!p.lat || !p.lon) && p.location) { try { const g = await geocode(p.location.split(",")[0]); if (g) { p.lat = g.latitude.toFixed(5); p.lon = g.longitude.toFixed(5); } } catch (e) { } }
  if (!p.lat || !p.lon) { if (!quiet) toast("🌍 Βάλε περιοχή ή συντεταγμένες στο έργο για τον καιρό"); return; }
  try {
    const u = `https://api.open-meteo.com/v1/forecast?latitude=${p.lat}&longitude=${p.lon}&daily=weather_code,temperature_2m_max,temperature_2m_min,precipitation_sum&timezone=auto&past_days=31&forecast_days=7`;
    const j = await (await fetch(u)).json(); const dd = j.daily || {}; p.weather = p.weather || {}; let n = 0;
    (dd.time || []).forEach((day, i) => {
      const cur = p.weather[day]; if (cur && cur.manual) return;
      // 🌦 «ποιος τον πέρασε πρώτος» μένει· τη σημερινή ημέρα την «παίρνει» όποιος προλάβει (PC, web, κινητό)
      const keep = cur && cur.by ? { by: cur.by, via: cur.via || "", at: cur.at || 0 } : (day === today() ? { by: wxMe(), via: "🌐 web", at: Date.now() } : {});
      const v = Object.assign({ tmax: dd.temperature_2m_max[i], tmin: dd.temperature_2m_min[i], precip: dd.precipitation_sum[i] || 0, code: dd.weather_code[i] }, keep);
      if (!cur || canon(cur) !== canon(v)) { p.weather[day] = v; n++; }
    });
    S.wxDone = S.wxDone || {}; S.wxDone[p.id] = Date.now();
    if (n) commit(quiet ? "" : "🌤 Ο καιρός ενημερώθηκε"); else if (!quiet) toast("🌤 Ο καιρός είναι ήδη ενημερωμένος");
  } catch (e) { if (!quiet) toast("⚠ Δεν ήρθε ο καιρός (χωρίς internet;)"); }
}
function wxMe() { return (S.me && (S.me.full_name || S.me.name)) || S.cfg.device || "web"; }
function wxLine(p, ds) {
  const w = (p.weather || {})[ds]; if (!w) return "";
  const [ic, tx] = wmo(w.code);
  return `${ic} ${tx}${w.tmax != null ? ` · ${Math.round(w.tmin)}…${Math.round(w.tmax)}°C` : ""}${num(w.precip) ? ` · ${fmtN(num(w.precip))} mm` : ""}${w.by ? ` · ✍ ${w.by}` : ""}`;
}

/* ───────────────────────── server */
function serverUrl() { return ON_SERVER ? location.origin : String(S.cfg.server || "").trim().replace(/\/+$/, ""); }
async function api(path, body, ms = 25000) {
  const ctl = new AbortController(); const tm = setTimeout(() => ctl.abort(), ms);
  try {
    const r = await fetch(serverUrl() + path, {
      method: body ? "POST" : "GET", signal: ctl.signal, cache: "no-store",
      headers: { "X-PIN": S.cfg.pin || "", ...devHeaders(), ...(body ? { "Content-Type": "application/json" } : {}) },
      body: body ? JSON.stringify(body) : undefined
    });
    let j = null; try { j = await r.json(); } catch (e) { }
    if (r.status === 401) { if (j && j.login && /^tok:/.test(S.cfg.pin || "")) S.needLogin = true; throw new Error((j && j.msg) || "🔑 Λάθος κωδικός"); }
    if (r.status === 403) throw new Error((j && j.msg) || "⛔ Ο ρόλος σου δεν το επιτρέπει");
    if (r.status === 429) throw new Error((j && j.msg) || "🛡 Πολλά λάθη – περίμενε λίγο");
    if (!r.ok || !j) throw new Error((j && j.msg) || `Σφάλμα server (${r.status})`);
    return j;
  } catch (e) {
    if (e.name === "AbortError") throw new Error("⏱ Ο server δεν απαντά");
    if (e instanceof TypeError) throw new Error(mixedContent() ? "🔒 Η σελίδα είναι https: ο server θέλει https διεύθυνση (στο Pi: siteleader tailscale https)" : "📡 Ο server δεν βρέθηκε – έλεγξε τη διεύθυνση / Tailscale / Wi-Fi");
    throw e;
  } finally { clearTimeout(tm); }
}
const mixedContent = () => location.protocol === "https:" && /^http:/i.test(serverUrl()) && !/^http:\/\/(localhost|127\.0\.0\.1)/i.test(serverUrl());
/** 📱 Ποια συσκευή είμαι (για το μητρώο συσκευών του server) */
function devHeaders() {
  if (!S.cfg.devId) { S.cfg.devId = "web-" + newId(); saveLS(LS.cfg, S.cfg); }
  return { "X-Device": encodeURIComponent((S.inApp ? "" : "🌐 ") + (S.cfg.device || "Browser")), "X-Device-Id": S.cfg.devId, "X-Device-Kind": S.inApp ? "android" : "web",
    "X-Device-Model": encodeURIComponent((navigator.userAgentData && navigator.userAgentData.platform) || navigator.platform || ""), "X-App": "SiteLeader-web/" + APP_VER };
}
/** 🔑 Όνομα + PIN → κλειδί συσκευής (token). Server χωρίς χρήστες → απλό PIN. */
async function loginTo(url, user, pin) {
  const base = url.replace(/\/+$/, "");
  devHeaders();
  const r = await fetch(base + "/api/login", { method: "POST", headers: { "Content-Type": "application/json", ...devHeaders() },
    body: JSON.stringify({ user, pin, device: { id: S.cfg.devId, name: "🌐 " + (S.cfg.device || "Browser"), kind: "web", app: "SiteLeader-web/" + APP_VER } }) })
    .catch(() => { throw new Error(mixedContent() ? "🔒 Η σελίδα είναι https: ο server θέλει https διεύθυνση" : "📡 Ο server δεν βρέθηκε – έλεγξε τη διεύθυνση / Tailscale / Wi-Fi"); });
  const j = await r.json().catch(() => ({}));
  if (r.status === 404) return connect(base, pin);                 // παλιός server
  if (j.nousers) return connect(base, pin);
  if (!j.ok) throw new Error(j.msg || "🔑 Λάθος όνομα ή PIN");
  return connect(base, j.token);
}
async function userList(url) {
  try { const r = await fetch(url.replace(/\/+$/, "") + "/api/users/list", { cache: "no-store" }); if (!r.ok) return []; const j = await r.json(); return j.users || []; }
  catch (e) { return null; }
}
/** 🔐 Πεδία εισόδου: όνομα χρήστη (με προτάσεις από τον server) + κωδικός (password ή PIN) με 👁 */
function loginFields(us) {
  const last = (us || []).find(u => u.id === S.cfg.lastUser || u.name === S.cfg.lastUser);
  return `${fld("👤 Όνομα χρήστη", `<input type="text" name="u" list="slUsers" autocomplete="username" autocapitalize="none" value="${esc(last ? last.name : (S.cfg.lastUser || ""))}">
      <datalist id="slUsers">${(us || []).map(u => `<option value="${esc(u.name)}">`).join("")}</datalist>`, true)}
    ${fld("🔑 Κωδικός (ή PIN)", `<div class="row" style="flex-wrap:nowrap"><input type="password" name="pin" autocomplete="current-password" style="flex:1">
      <button type="button" class="btn small" data-eye title="Εμφάνιση">👁</button></div>`, true)}
    <p class="faint small" style="grid-column:1/-1">Ο ρόλος σου (Admin, Site Manager, Μηχανικός, H&S…) αναγνωρίζεται μόνος του – βλέπεις ό,τι σου επιτρέπεται.</p>`;
}
function bindLoginFields(b, doGo) {
  const pw = $('[name="pin"]', b), us = $('[name="u"]', b);
  $("[data-eye]", b).onclick = e => { pw.type = pw.type === "password" ? "text" : "password"; e.target.textContent = pw.type === "password" ? "👁" : "🙈"; };
  pw.onkeydown = e => { if (e.key === "Enter") doGo(); };
  us.onkeydown = e => { if (e.key === "Enter") pw.focus(); };
  setTimeout(() => (us.value ? pw : us).focus(), 50);
}
async function loginDialog(url) {
  const us = await userList(url);
  if (us === null) { toast(mixedContent() ? "🔒 Χρειάζεται https διεύθυνση" : "📡 Ο server δεν βρέθηκε – έλεγξε τη διεύθυνση / Tailscale / Wi-Fi"); return; }
  modal(`<h2>🔐 Είσοδος</h2><p class="muted small">${esc(url)}</p><div class="form">${us.length ? loginFields(us) : fld("PIN", inp("pin", "", "password", 'autocomplete="current-password"'), true)}</div>
    <div class="acts"><button class="btn" onclick="closeModal()">Άκυρο</button><button class="btn primary" id="go">➜ Μπες</button></div>`, b => {
    const go = async () => {
      const bt = $("#go", b); bt.disabled = true; bt.textContent = "⏳ …";
      try { const u = fv(b, "u"); S.cfg.lastUser = u; await loginTo(url, u, $('[name="pin"]', b).value); closeModal(); render(); }
      catch (e) { toast(e.message); bt.disabled = false; bt.textContent = "➜ Μπες"; }
    };
    $("#go", b).onclick = go;
    if (us.length) bindLoginFields(b, go); else $('[name="pin"]', b).onkeydown = e => { if (e.key === "Enter") go(); };
  });
}
function setDot(cls, title) { const d = $("#syncDot"); if (!d) return; d.className = "sync-dot " + (cls || ""); d.title = title; }
function queueSync(ms = 1000) { clearTimeout(S.syncTimer); S.syncTimer = setTimeout(syncNow, ms); }
async function syncNow(manual) {
  if (!isServer() || S.syncing) return;
  if (!navigator.onLine && !/^http:\/\/(localhost|127\.|192\.168\.|10\.|172\.)/.test(serverUrl())) {
    offlineState("📴 Χωρίς internet"); if (manual) toast("📴 Χωρίς internet – οι αλλαγές σου κρατιούνται εδώ και θα σταλούν μόλις επανέλθει");
    clearTimeout(S.syncTimer); S.syncTimer = setTimeout(syncNow, 30000); return;
  }
  S.syncing = true; setDot("busy", "Συγχρονισμός…");
  try {
    const t0 = Date.now(), sig = canon(S.data);
    // ⚡ τίποτα δεν άλλαξε εδώ από τον προηγούμενο συγχρονισμό → ρωτάμε μόνο αν άλλαξε κάτι στον server
    const quick = S.sentSig === sig && S.rev;
    const j = quick ? await api("/api/data?since=" + S.rev) : await api("/api/sync", { data: S.data });
    clockFrom(j, t0, Date.now());
    if (canon(S.data) !== sig) {
      // ✍ άλλαξε κάτι ΕΝΩ περιμέναμε → δεν «πατάμε» την αλλαγή με την απάντηση· ξαναστέλνουμε αμέσως
      S.sentSig = null; S.resync = true;
    } else {
      if (j.same) { S.me = j.me || S.me; S.lastSync = Date.now(); }
      else { applyServer(j); }
      S.sentSig = S.deferred ? null : canon(S.data);
    }
    if (!S.resync) { S.cfg.dirty = false; saveLS(LS.cfg, S.cfg); }
    const wasOff = S.fails > 0; S.fails = 0;
    const qn = await flushPhotos();
    setDot("on", `✔ Συνδεδεμένο με ${serverUrl()} · ${new Date().toLocaleTimeString("el-GR")}${qn ? ` · 📷 ${qn} φωτό περιμένουν` : ""}`);
    if (manual || wasOff) toast(wasOff ? "✔ Η σύνδεση επανήλθε – όλα στάλθηκαν" : "🔄 Συγχρονίστηκε");
    if (j.undone && j.undone.length) toast("🔒 Ο ρόλος σου δεν επιτρέπει: " + j.undone.join(", "));
    banner();
  } catch (e) {
    if (S.needLogin) {                                         // 🔑 το κλειδί της συσκευής ακυρώθηκε / έληξε
      S.needLogin = false; S.cfg.pin = ""; S.cfg.connected = false; persist(); banner();
      toast("🔑 Χρειάζεται νέα είσοδος (η συσκευή αποσυνδέθηκε από τον Admin;)"); render(); return;
    }
    S.fails = (S.fails || 0) + 1;
    if (/PIN/.test(e.message)) { setDot("err", e.message); toast(e.message); }
    else { offlineState(e.message); if (manual || S.fails === 1) toast(e.message + " – οι αλλαγές σου κρατιούνται εδώ και θα σταλούν αυτόματα"); }
  }
  finally {
    S.syncing = false; clearTimeout(S.syncTimer);
    if (S.resync && !S.fails) { S.resync = false; S.syncTimer = setTimeout(syncNow, 300); return; }
    S.syncTimer = setTimeout(syncNow, S.fails ? Math.min(300000, 15000 * 2 ** Math.min(S.fails - 1, 4)) : 30000);   // 15΄΄ → … → 5΄
  }
}
function offlineState(msg) {
  setDot("err", `${msg}${S.cfg.dirty ? " · ⏳ υπάρχουν αλλαγές που δεν στάλθηκαν" : ""} · νέα προσπάθεια αυτόματα`); banner(msg);
}
/** Λωρίδα κατάστασης όταν δεν υπάρχει σύνδεση (η εφαρμογή συνεχίζει να δουλεύει κανονικά). */
function banner(msg) {
  let b = $("#offBar");
  if (!msg || !isServer()) { if (b) b.remove(); return; }
  if (!b) { b = document.createElement("div"); b.id = "offBar"; b.className = "off-bar"; document.body.appendChild(b); b.onclick = () => syncNow(true); }
  b.textContent = `${msg} · δουλεύεις κανονικά, οι αλλαγές${S.cfg.dirty ? " (⏳ εκκρεμούν)" : ""} σώζονται εδώ · πάτα για νέα προσπάθεια`;
}

/* ───────────────────────── 📷 φωτογραφίες: ουρά στη συσκευή (IndexedDB) → server → ☁ cloud */
const PDB = { db: null };
function pdb() {
  if (PDB.db) return Promise.resolve(PDB.db);
  return new Promise((res, rej) => {
    const r = indexedDB.open("siteleader", 1);
    r.onupgradeneeded = () => r.result.createObjectStore("photos", { keyPath: "id" });
    r.onsuccess = () => { PDB.db = r.result; res(r.result); }; r.onerror = () => rej(r.error);
  });
}
async function pdbAll() { const db = await pdb(); return new Promise(res => { const q = db.transaction("photos").objectStore("photos").getAll(); q.onsuccess = () => res(q.result || []); q.onerror = () => res([]); }); }
async function pdbPut(o) { const db = await pdb(); return new Promise((res, rej) => { const t = db.transaction("photos", "readwrite"); t.objectStore("photos").put(o); t.oncomplete = res; t.onerror = () => rej(t.error); }); }
async function pdbDel(id) { const db = await pdb(); return new Promise(res => { const t = db.transaction("photos", "readwrite"); t.objectStore("photos").delete(id); t.oncomplete = res; t.onerror = res; }); }
async function shrink(file, max = 1920) {
  const url = URL.createObjectURL(file);
  try {
    const img = await new Promise((res, rej) => { const i = new Image(); i.onload = () => res(i); i.onerror = rej; i.src = url; });
    const k = Math.min(1, max / Math.max(img.naturalWidth, img.naturalHeight));
    const c = document.createElement("canvas"); c.width = Math.round(img.naturalWidth * k); c.height = Math.round(img.naturalHeight * k);
    c.getContext("2d").drawImage(img, 0, 0, c.width, c.height);
    return await new Promise(res => c.toBlob(res, "image/jpeg", .82));
  } finally { URL.revokeObjectURL(url); }
}
async function queuePhotos(files, project, task, date, caption) {
  let n = 0;
  for (const f of files) {
    try { const b = await shrink(f); await pdbPut({ id: newId(), project, task, date, caption: caption || "", blob: b, t: Date.now() }); n++; }
    catch (e) { toast("✖ Μία φωτογραφία δεν διαβάστηκε"); }
  }
  if (n) { toast(`📷 ${n} φωτογραφίες στην ουρά – στέλνονται…`); flushPhotos(true); }
}
/** Στέλνει την ουρά· σβήνει από τη συσκευή μόνο ό,τι ο server επιβεβαίωσε. → πόσες μένουν */
async function flushPhotos(report) {
  if (!isServer() || S.phBusy) return 0;
  S.phBusy = true; let q = [];
  try {
    q = await pdbAll(); let sent = 0;
    for (const o of q) {
      try {
        const r = o.path ? await fetch(serverUrl() + `/api/file?path=${encodeURIComponent(o.path)}`,      // 📦 logistics: η κίνηση έχει ήδη τη διαδρομή
          { method: "POST", headers: { "X-PIN": S.cfg.pin || "", ...devHeaders(), "Content-Type": "application/octet-stream" }, body: o.blob }) :
          await fetch(serverUrl() + `/api/photo?project=${encodeURIComponent(o.project)}&task=${encodeURIComponent(o.task)}&caption=${encodeURIComponent(o.caption)}&date=${encodeURIComponent(o.date)}`,
          { method: "POST", headers: { "X-PIN": S.cfg.pin || "", ...devHeaders(), "Content-Type": "image/jpeg" }, body: o.blob });
        const j = await r.json().catch(() => ({}));
        if (r.status === 401 || r.status === 403) { toast(j.msg || "⛔ Δεν επιτρέπεται"); break; }
        if (!r.ok) break;
        if (j.ok === false) toast("📷 " + (j.msg || "Η φωτογραφία δεν μπήκε"));
        await pdbDel(o.id); sent++;
      } catch (e) { break; }                   // 📡 εκτός σύνδεσης → μένουν στην ουρά
    }
    const left = q.length - sent;
    if (report && sent) toast(`📷 Στάλθηκαν ${sent} φωτογραφίες${left ? ` · ${left} περιμένουν` : ""} ☁`);
    if (report && !sent && left) toast(`📡 Χωρίς σύνδεση – ${left} φωτογραφίες περιμένουν με ασφάλεια σε αυτή τη συσκευή`);
    if (sent) { S.resync = true; if (!S.syncing) queueSync(300); }      // να έρθουν οι φωτογραφίες στη λίστα
    return left;
  } catch (e) { return q.length; } finally { S.phBusy = false; }
}
const PH_URL = {};
async function photoUrl(rel) {
  if (PH_URL[rel]) return PH_URL[rel];
  const r = await fetch(serverUrl() + "/files/" + rel.split("/").map(encodeURIComponent).join("/"), { headers: { "X-PIN": S.cfg.pin || "" } });
  if (!r.ok) throw new Error(r.status === 503 ? "☁ στο cloud – χωρίς σύνδεση" : "δεν βρέθηκε");
  return (PH_URL[rel] = URL.createObjectURL(await r.blob()));
}
function photoStrip(t) {
  const phs = (t.photos || []).slice(-12).reverse();
  if (!isServer()) return `<div class="faint small">📷 Οι φωτογραφίες χρειάζονται σύνδεση με τον server (⚙ Ρυθμίσεις) – ανεβαίνουν μετά μόνες τους στο ☁ cloud.</div>`;
  return phs.length ? `<div class="ph-strip">${phs.map(ph => `<a class="ph" data-ph="${esc(ph.file)}" title="${esc((ph.date || "") + " " + (ph.caption || ""))}"><span>⏳</span></a>`).join("")}</div>`
    : `<div class="faint small">Καμία φωτογραφία ακόμα.</div>`;
}
function bindPhotoStrip(root) {
  $$("[data-ph]", root).forEach(a => {
    photoUrl(a.dataset.ph).then(u => { a.innerHTML = `<img src="${u}" alt="">`; a.href = u; a.target = "_blank"; })
      .catch(e => { a.innerHTML = `<span title="${esc(e.message)}">☁</span>`; });
  });
}
function applyServer(j) {
  // ✍ ανοιχτό παράθυρο επεξεργασίας: ΔΕΝ αλλάζουμε τα δεδομένα κάτω από τα πόδια του (η αλλαγή του θα χανόταν)·
  // μόλις κλείσει, ένας πλήρης συγχρονισμός στέλνει την αλλαγή και φέρνει ό,τι νέο έχει ο server.
  if (!$("#modal").hidden) { S.deferred = true; return; }
  const before = canon(S.data);
  S.data = j.data || S.data; S.data.projects = S.data.projects || []; S.data.projects.forEach(migrateProject);
  S.snap = clone(S.data); S.me = j.me || S.me; S.rev = j.rev || 0; S.lastSync = Date.now(); persist();
  if (!P() && S.data.projects.length) S.pid = S.data.projects[0].id;
  if (canon(S.data) !== before) { S.undo = []; S.redo = []; undoBtns(); }   // ήρθαν αλλαγές άλλων → η αναίρεση δεν πρέπει να τις «πατήσει»
  if (canon(S.data) !== before && $("#modal").hidden) render();   // δεν χαλάμε φόρμα που είναι ανοιχτή
  renderTop();
}
async function connect(url, pin) {
  const old = { ...S.cfg }; S.cfg.server = url; S.cfg.pin = pin;
  try {
    const t0 = Date.now();
    const j = await api("/api/data");
    clockFrom(j, t0, Date.now());
    const local = S.data;
    const hasLocal = (local.projects || []).length && !old.connected;
    S.cfg.connected = true; S.me = j.me;
    if (hasLocal && await ask("📤 Υπάρχουν έργα σε αυτή τη συσκευή",
      `Να ανέβουν και στον server (συγχώνευση) τα ${local.projects.length} τοπικά έργα;<br><span class="muted small">Όχι = κρατιούνται μόνο τα έργα του server (τα τοπικά μένουν σε αντίγραφο: Ρυθμίσεις → Επαναφορά).</span>`, "📤 Ναι, ανέβασέ τα", "Όχι")) {
      S.snap = clone(j.data); persist();             // ό,τι είναι τοπικό → νέο → ανεβαίνει
      stamp(null, local); S.data = local;
      saveLS(LS.prev, local); S.syncing = false; await syncNow();
    } else { if (hasLocal) saveLS(LS.prev, local); applyServer(j); }
    persist(); queueSync(30000); toast(`👋 Γεια σου ${j.me && j.me.name ? j.me.name : ""} · ${(j.me && j.me.label) || ""}`);
    return true;
  } catch (e) { S.cfg = old; persist(); throw e; }
}
function disconnect() { S.cfg.connected = false; S.me = null; clearTimeout(S.syncTimer); persist(); setDot("", "Χωρίς server – τα δεδομένα μένουν σε αυτή τη συσκευή"); render(); }

/** ↶ / ↷ αναίρεση – επανάληψη (Ctrl+Z / Ctrl+Y). Οι αλλαγές συγχρονίζονται κανονικά (και οι διαγραφές). */
function undoRedo(redo) {
  const from = redo ? S.redo : S.undo; if (!from || !from.length) return toast(redo ? "Τίποτα για επανάληψη" : "Τίποτα για αναίρεση");
  (redo ? (S.undo = S.undo || []) : (S.redo = S.redo || [])).push(clone(S.data));
  S.data = clone(from.pop()); S.data.projects = S.data.projects || []; S.data.projects.forEach(migrateProject);
  if (!P() && S.data.projects.length) S.pid = S.data.projects[0].id;
  S.noUndo = true; try { commit(redo ? "↷ Επανάληψη" : "↶ Αναίρεση"); } finally { S.noUndo = false; }
}
function undoBtns() {
  const u = $("#btnUndo"), r = $("#btnRedo"); if (!u) return;
  u.disabled = !(S.undo && S.undo.length); r.disabled = !(S.redo && S.redo.length);
}

/* ───────────────────────── UI: modal / toast / ερωτήσεις */
let toastT;
function toast(msg) { if (!msg) return; const t = $("#toast"); t.textContent = msg; t.hidden = false; clearTimeout(toastT); toastT = setTimeout(() => t.hidden = true, 3200); }
function modal(html, onOpen) {
  const m = $("#modal"); $("#modalBody").innerHTML = html; m.hidden = false;
  const f = $("input:not([type=hidden]):not([type=checkbox]),select,textarea", m); if (f && matchMedia("(pointer:fine)").matches) f.focus();
  if (onOpen) onOpen($("#modalBody"));
}
function closeModal() {
  $("#modal").hidden = true; $("#modalBody").innerHTML = "";
  if (S.deferred) { S.deferred = false; S.sentSig = null; setTimeout(() => queueSync(400), 0); }   // μετά το commit της φόρμας
}
function ask(title, html, yes = "OK", no = "Άκυρο", danger) {
  return new Promise(res => {
    modal(`<h2>${title}</h2><div>${html}</div><div class="acts">${no ? `<button class="btn" data-a="0">${no}</button>` : ""}<button class="btn ${danger ? "danger" : "primary"}" data-a="1">${yes}</button></div>`,
      b => $$("[data-a]", b).forEach(x => x.onclick = () => { closeModal(); res(x.dataset.a === "1"); }));
  });
}
const fv = (b, n) => { const el = $(`[name="${n}"]`, b); return el ? (el.type === "checkbox" ? el.checked : el.value.trim()) : ""; };
const opt = (v, l, sel) => `<option value="${esc(v)}"${sel ? " selected" : ""}>${esc(l)}</option>`;
const fld = (label, inner, full) => `<label class="field${full ? " full" : ""}"><span>${label}</span>${inner}</label>`;
const inp = (n, v, type = "text", extra = "") => `<input type="${type}" name="${n}" value="${esc(v ?? "")}" ${extra}>`;
const bar = v => `<div class="bar"><i style="width:${Math.max(0, Math.min(100, v)).toFixed(1)}%"></i></div>`;

/* ───────────────────────── πλοήγηση */
const NAV = [
  ["today", "🏠", "Σήμερα"], ["tasks", "🧱", "Εργασίες"], ["library", "📚", "Βιβλιοθήκη"], ["diary", "📓", "Ημερολόγιο"], ["gantt", "📅", "Gantt"],
  ["dash", "📊", "Πίνακας"], ["subs", "👷", "Υπεργολάβοι"], ["hs", "🦺", "H&S"], ["lg", "📦", "Logistics"], ["punch", "📌", "Εκκρεμότητες"], ["reports", "📄", "Αναφορές"], ["project", "🏗", "Έργο"], ["admin", "🛠", "Διαχείριση"], ["audit", "🕵", "Ιστορικό"], ["settings", "⚙", "Ρυθμίσεις"]
];
const navVisible = k => (k !== "audit" || (isServer() && can("users"))) && (k !== "reports" || can("reports")) && (k !== "library" || can("plan")) && (k !== "admin" || (isServer() && ["users", "server", "plan"].some(can)))
  && (!NAV_MOD[k] || modOn(NAV_MOD[k]));
const BOTTOM = ["today", "tasks", "diary", "dash", "settings"];
function renderNav() {
  const me = S.me || {}, prof = isServer() && (me.full_name || me.name)
    ? `<div class="side-me"><b>👤 ${esc(me.full_name || me.name)}</b><span>${esc([me.title, me.label].filter(Boolean).join(" · "))}</span></div>` : "";
  $("#side").innerHTML = prof + NAV.filter(x => navVisible(x[0])).map(([k, i, l], n) => (k === "project" ? '<div class="sep"></div>' : "") + `<a href="#${k}" class="${S.view === k ? "active" : ""}"><span>${i}</span>${l}</a>`).join("")
    + `<div class="sep"></div><div class="faint small" style="padding:6px 12px">SiteLeader web v${APP_VER}<br>Nikolaos K. Paridis (aka nikkpap)<br>ALU DEV TEAM</div>`;
  $("#bottom").innerHTML = BOTTOM.map(k => { const [, i, l] = NAV.find(x => x[0] === k); return `<a href="#${k}" class="${S.view === k ? "active" : ""}"><b>${i}</b>${l}</a>`; }).join("");
}
/** ✍ «Νικόλαος Παρίδης (Site Manager)» – ίδιο με τον server */
const myName = () => { const m = S.me || {}; return m.full_name ? m.full_name + (m.title ? ` (${m.title})` : "") : (m.name || ""); };
function renderTop() {
  const sel = $("#projSel"); const ps = S.data.projects || [];
  sel.innerHTML = ps.length ? ps.map(p => opt(p.id, (p.site_code ? p.site_code + " · " : "") + p.name, p.id === S.pid)).join("") + opt("__new", "➕ Νέο έργο…") : opt("__new", "➕ Δημιούργησε το πρώτο έργο");
  const mb = $("#meBadge");
  mb.textContent = isServer() && S.me ? (S.me.full_name || S.me.name || "") : "📱 Τοπικά";
  mb.title = isServer() && S.me ? [S.me.full_name, S.me.title, S.me.name && "χρήστης: " + S.me.name, S.me.label].filter(Boolean).join(" · ") : "";
  if (!isServer()) setDot("", "Χωρίς server – τα δεδομένα μένουν σε αυτή τη συσκευή");
}
function go(v) { if (location.hash !== "#" + v) location.hash = v; else { S.view = v; render(); } }
function render() {
  S.view = (location.hash || "#today").slice(1).split("?")[0] || "today";
  if (!NAV.some(n => n[0] === S.view)) S.view = "today";
  renderNav(); renderTop(); $("#side").classList.remove("open");
  const v = $("#view"); const p = P();
  if (ON_SERVER && !S.cfg.connected) { v.innerHTML = viewPin(); bindPin(); return; }
  if (["audit", "admin"].includes(S.view) && !navVisible(S.view)) S.view = "settings";
  if (NAV_MOD[S.view] && p && !modOn(NAV_MOD[S.view], p)) S.view = "today";      // 🧩 κλειστό module
  const needP = !["settings", "audit", "admin"].includes(S.view);
  if (needP && !p) { v.innerHTML = viewWelcome(); bindWelcome(); return; }
  const fn = VIEWS[S.view];
  if (!fn) { v.innerHTML = `<div class="card empty">⏳</div>`; return; }       // η ενότητα φορτώνει ακόμα (π.χ. admin.js)
  v.innerHTML = fn.html(p); if (fn.bind) fn.bind(p, v);
}

/* ───────────────────────── 🔑 είσοδος (όταν η σελίδα έρχεται από τον server) */
function viewPin() {
  return `<div class="card" style="max-width:440px;margin:8vh auto 0"><h1>🔐 Είσοδος</h1>
   <p class="muted">Server: <b>${esc(location.host)}</b></p>
   <form class="form" id="pinForm" onsubmit="return false">${loginFields([])}</form>
   <button class="btn primary big" id="pinGo" style="width:100%;margin-top:14px">➜ Μπες</button>
   <p class="faint small" style="margin-top:12px">Ξέχασες τον κωδικό; Ρώτα τον Admin (🛠 Διαχείριση → Χρήστες).</p></div>`;
}
function bindPin() {
  const b = $("#pinGo"), fm = $("#pinForm");
  userList(location.origin).then(us => {
    const dl = $("#slUsers"); if (dl && us && us.length) dl.innerHTML = us.map(u => `<option value="${esc(u.name)}">`).join("");
  });
  const goPin = async () => {
    b.disabled = true; b.textContent = "⏳ …";
    try { const u = fv(fm, "u"); S.cfg.lastUser = u; await loginTo(location.origin, u, $('[name="pin"]', fm).value); render(); }
    catch (e) { toast(e.message); b.disabled = false; b.textContent = "➜ Μπες"; $('[name="pin"]', fm).select(); }
  };
  b.onclick = goPin; bindLoginFields(fm, goPin);
}

/** github.io (https) + server με http://IP → άνοιξε την εφαρμογή απευθείας από τον server (ίδια διεύθυνση, χωρίς μπλοκάρισμα). */
async function openOnServer(url) {
  const app = url.replace(/\/+$/, "") + "/app/";
  modal(`<h2>🔗 Σύνδεση με ${esc(url)}</h2>
   <p>Αυτή η σελίδα είναι <b>https</b> και ο browser δεν την αφήνει να μιλήσει με διεύθυνση <b>http</b>.</p>
   <p><b>Λύση με ένα πάτημα:</b> άνοιξε την ίδια εφαρμογή απευθείας από τον server σου:</p>
   <p><a class="btn primary big" href="${esc(app)}" style="width:100%">🚀 Άνοιξε ${esc(app)}</a></p>
   <p class="faint small">Βάλε το PIN σου εκεί και πρόσθεσέ τη στην αρχική οθόνη. Δουλεύει στο ίδιο Wi-Fi ή μέσα από Tailscale
   (π.χ. <code>http://100.x.x.x:8766/app/</code>).<br>Εναλλακτικά: στο Pi <code>siteleader tailscale https</code> και βάλε εδώ τη διεύθυνση <code>https://…ts.net</code>.</p>
   <div class="acts"><button class="btn" onclick="closeModal()">Κλείσιμο</button></div>`);
}

/* ───────────────────────── 👋 πρώτη φορά */
function viewWelcome() {
  return `<div class="grid cols-2">
  <div class="card"><h1>👋 Καλώς ήρθες στο SiteLeader</h1>
   <p class="muted">Η πρόοδος του εργοταξίου σου – στο κινητό και στο PC. Τρία βήματα και είσαι έτοιμος:</p>
   <div class="steps"><div><div><b>Φτιάξε το έργο</b><br><span class="muted small">Όνομα, περιοχή (για τον καιρό), πελάτης.</span></div></div>
   <div><div><b>Πρόσθεσε θέσεις & εργασίες</b><br><span class="muted small">π.χ. «Θέση Α → Εκσκαφή, Σκυρόδεμα».</span></div></div>
   <div><div><b>Κάθε μέρα: 📓 Καταγραφή</b><br><span class="muted small">Ποια εργασία, πόσο προχώρησε, ποιοι δούλεψαν.</span></div></div></div>
   <div class="row" style="margin-top:16px"><button class="btn primary big" id="wNew">➕ Νέο έργο</button><button class="btn big" id="wDemo">🎓 Δοκιμαστικό έργο</button></div>
  </div>
  <div class="card"><h2>🔗 Έχεις ήδη SiteLeader;</h2>
   <div class="stack"><button class="btn" id="wSrv">🖥 Σύνδεση με τον server (Pi / PC)</button>
   <button class="btn" id="wImp">📥 Άνοιγμα αρχείου siteleader_data.json</button>
   <p class="hint">Έχεις Raspberry Pi; Άνοιξε <b>http://IP-του-Pi:8766/app/</b> (π.χ. από το QR / στο ίδιο Wi-Fi ή Tailscale) – μπαίνεις κατευθείαν με PIN.<br>
   Χωρίς server όλα μένουν <b>σε αυτή τη συσκευή</b> (λειτουργεί και χωρίς internet). Με server βλέπουν όλοι τα ίδια.</p></div>
  </div></div>`;
}
function bindWelcome() {
  $("#wNew").onclick = () => editProject(null); $("#wDemo").onclick = loadDemo;
  $("#wSrv").onclick = () => go("settings"); $("#wImp").onclick = importJson;
}

/* ───────────────────────── 🏠 Σήμερα */
const VIEWS = {};
VIEWS.today = {
  html(p) {
    const c = new Calc(p), t0 = today(); const ov = c.overall(), pl = c.plannedOverall();
    const act = p.tasks.filter(t => status(t) === "progress"), todo = p.tasks.filter(t => status(t) === "todo"), late = p.tasks.filter(t => c.late(t));
    const logs = (p.log || []).filter(e => e.date === t0 && !e.auto);
    const dc0 = dayCrew(p, logs), mh = Object.values(dc0).reduce((a, x) => a + x.n * x.h, 0), ppl = Object.values(dc0).reduce((a, x) => a + x.n, 0);
    const stop = (p.stop_days || []).find(s => s.date === t0);
    const hs = hsRoot(p); const hsBad = hs.items.filter(it => !it.inactive && ["miss", "exp", "warn"].includes(hsItemStatus(hs, it)[0])).length;
    const next = todo.filter(t => t.plan_start && t.plan_start <= iso(addDays(new Date(), 7))).slice(0, 6);
    return `<div class="row between"><div><h1 data-notr>${esc(p.name)}</h1><div class="muted">${WD[new Date().getDay()]} ${fmtD(t0)} · ${wxLine(p, t0) || "🌤 —"}</div></div>
      ${can("diary") ? `<div class="row"><button class="btn primary big" id="qLog">📓 Καταγραφή ημέρας</button></div>` : ""}</div>
    ${stop ? `<div class="hint" style="margin-top:12px">⛔ Σήμερα είναι ημέρα διακοπής: ${esc(stop.reason || "")}</div>` : ""}
    <div class="grid cols-4" style="margin-top:14px">
      <div class="card kpi"><div class="l">Συνολική πρόοδος</div><div class="v">${fmtN(ov)}%</div>${bar(ov)}${pl != null ? `<div class="small ${ov + .05 < pl ? "" : "muted"}" style="margin-top:6px">Πρόγραμμα: ${fmtN(pl)}% ${ov + 0.05 < pl ? "🔴 καθυστέρηση" : "🟢"}</div>` : ""}</div>
      <div class="card kpi"><div class="l">Σε εξέλιξη / Αναμονή</div><div class="v">${act.length} <span class="muted" style="font-size:1rem">/ ${todo.length}</span></div><div class="small muted">${late.length ? `🔴 ${late.length} εκπρόθεσμες` : "✔ καμία εκπρόθεσμη"}</div></div>
      <div class="card kpi"><div class="l">Σήμερα</div><div class="v">${logs.length} <span class="muted" style="font-size:1rem">καταγραφές</span></div><div class="small muted">👷 ${ppl} άτομα · ${fmtN(mh)} ανθρωποώρες</div></div>
      <div class="card kpi" style="cursor:pointer" onclick="go('hs')"><div class="l">H&S</div><div class="v">${hsBad ? "⚠ " + hsBad : "✔"}</div><div class="small muted">${hsBad ? "φάκελοι θέλουν προσοχή" : "όλα εντάξει"}</div></div>
    </div>
    <div class="unit-h">▶ Σε εξέλιξη τώρα</div>
    ${act.length ? `<div class="tiles">${act.map(t => tile(p, c, t)).join("")}</div>` : `<div class="card empty">Δεν τρέχει καμία εργασία. ${can("diary") && todo.length ? "Ξεκίνα μία από κάτω 👇" : ""}</div>`}
    ${next.length ? `<div class="unit-h">⏭ Ξεκινούν σύντομα (πρόγραμμα)</div><div class="tiles">${next.map(t => tile(p, c, t)).join("")}</div>` : ""}
    ${late.length ? `<div class="unit-h">🔴 Εκπρόθεσμες</div><div class="tiles">${late.slice(0, 9).map(t => tile(p, c, t)).join("")}</div>` : ""}
    ${!p.tasks.length ? `<div class="card empty">Το έργο δεν έχει ακόμα εργασίες.<br><br><button class="btn primary" onclick="editTask(null)">➕ Πρόσθεσε την πρώτη εργασία</button></div>` : ""}`;
  },
  bind(p, v) { const b = $("#qLog", v); if (b) b.onclick = () => editLog(null, null); bindTiles(v); if (!S.wxDone || !S.wxDone[p.id]) fetchWeather(p, true); }
};
function tile(p, c, t) {
  const st = status(t), pr = c.progress(t), late = c.late(t), unit = c.unitName[t.unit] || "";
  const q = num(t.qty_total);
  return `<div class="tile ${st}${late ? " late" : ""}" data-t="${t.id}">
    <div class="row between"><div class="t">${esc(t.name || "—")}</div><span class="chip">${pr}%</span></div>
    <div class="meta">${esc(unit)}${t.category ? " · " + esc(t.category) : ""}${q ? ` · ${fmtN(c.qtyDone(t))}/${fmtN(q)} ${esc(t.uom)}` : ""}${t.plan_end ? ` · πρόγρ. έως ${fmtD(t.plan_end)}` : ""}${late ? " · 🔴" : ""}</div>
    ${bar(pr)}
    ${can("diary") ? `<div class="acts">${st === "todo" ? `<button class="btn small primary" data-act="start">▶ Έναρξη</button>` : ""}
      ${st === "progress" ? `<button class="btn small" data-act="log">📓 Καταγραφή</button><button class="btn small ok" data-act="done">✔ Τέλος</button>` : ""}
      ${st === "done" ? `<button class="btn small" data-act="reopen">↺ Ξανάνοιγμα</button>` : ""}
      ${can("plan") ? `<button class="btn small" data-act="edit">✏</button>` : ""}</div>` : ""}
  </div>`;
}
function bindTiles(root) {
  $$(".tile [data-act]", root).forEach(b => b.onclick = async ev => {
    ev.stopPropagation(); const p = P(); const t = p.tasks.find(x => x.id === b.closest("[data-t]").dataset.t); if (!t) return;
    const a = b.dataset.act;
    if (a === "edit") return editTask(t);
    if (a === "log") return editLog(null, t.id);
    if (a === "start") {
      const c = new Calc(p); const und = (t.deps || []).map(i => c.byId[i]).filter(x => x && status(x) !== "done");
      if (und.length && !await ask("⚠ Προαπαιτούμενα", "Δεν έχουν τελειώσει: <b>" + und.map(x => esc(x.name)).join(", ") + "</b><br>Να ξεκινήσει παρ' όλα αυτά;", "▶ Ναι, έναρξη")) return;
      t.start = today(); t.end = ""; commit(`▶ Ξεκίνησε: ${t.name}`);
    }
    if (a === "done") {
      if (!await ask("✔ Ολοκλήρωση", `Τελείωσε σήμερα η εργασία <b>${esc(t.name)}</b>;`, "✔ Ναι, τελείωσε")) return;
      t.start = t.start || today(); t.end = today(); t.progress = 100; commit(`✔ Ολοκληρώθηκε: ${t.name}`);
    }
    if (a === "reopen") { t.end = ""; t.progress = Math.min(+t.progress || 0, 99); commit("↺ Η εργασία ξανάνοιξε"); }
  });
  $$(".tile", root).forEach(x => x.ondblclick = () => { const t = P().tasks.find(y => y.id === x.dataset.t); if (t && can("plan")) editTask(t); });
}

/* ───────────────────────── 🧱 Εργασίες */
VIEWS.tasks = {
  html(p) {
    const c = new Calc(p); const q = fold(S.taskQ);
    const f = t => (S.taskFilter === "all" || status(t) === S.taskFilter || (S.taskFilter === "late" && c.late(t))) && (!q || fold(t.name + " " + t.category).includes(q));
    const groups = p.units.map(u => [u, p.tasks.filter(t => t.unit === u.id && f(t))]);
    const orphan = p.tasks.filter(t => !p.units.some(u => u.id === t.unit) && f(t));
    const flt = [["all", "Όλες"], ["todo", "⏳ Αναμονή"], ["progress", "▶ Σε εξέλιξη"], ["done", "✔ Τέλος"], ["late", "🔴 Εκπρόθεσμες"]];
    return `<div class="row between"><h1>🧱 Εργασίες</h1><div class="row">${can("plan") ? `<button class="btn" onclick="go('library')">📚 Από βιβλιοθήκη</button><button class="btn" id="addUnit">➕ Θέση / Ζώνη</button><button class="btn primary" id="addTask">➕ Εργασία</button>` : ""}</div></div>
     <div class="row" style="margin:6px 0 4px"><input type="text" id="tq" placeholder="🔎 Αναζήτηση εργασίας…" value="${esc(S.taskQ)}" style="max-width:340px">
      <div class="chips">${flt.map(([k, l]) => `<button class="chip ${S.taskFilter === k ? "sel" : ""}" data-f="${k}">${l}</button>`).join("")}</div></div>
     ${groups.map(([u, ts]) => `<div class="unit-h">📍 ${esc(u.name)} <span class="chip">${fmtN(c.overall(p.tasks.filter(t => t.unit === u.id)))}%</span>
        ${can("plan") ? `<button class="btn small" data-unit="${u.id}">✏</button>` : ""}</div>
        ${ts.length ? `<div class="tiles">${ts.map(t => tile(p, c, t)).join("")}</div>` : `<div class="faint small">— καμία εργασία${S.taskFilter !== "all" || q ? " με αυτό το φίλτρο" : ""} —</div>`}`).join("")}
     ${orphan.length ? `<div class="unit-h">❓ Χωρίς θέση</div><div class="tiles">${orphan.map(t => tile(p, c, t)).join("")}</div>` : ""}`;
  },
  bind(p, v) {
    const a = $("#addTask", v); if (a) a.onclick = () => editTask(null);
    const u = $("#addUnit", v); if (u) u.onclick = () => editUnit(null);
    $$("[data-unit]", v).forEach(b => b.onclick = () => editUnit(p.units.find(x => x.id === b.dataset.unit)));
    $$("[data-f]", v).forEach(b => b.onclick = () => { S.taskFilter = b.dataset.f; render(); });
    const tq = $("#tq", v); tq.oninput = () => { S.taskQ = tq.value; clearTimeout(S.tqT); S.tqT = setTimeout(() => { render(); const x = $("#tq"); x.focus(); x.setSelectionRange(x.value.length, x.value.length); }, 250); };
    bindTiles(v);
  }
};
function editUnit(u) {
  const p = P();
  modal(`<h2>${u ? "✏ Θέση / Ζώνη" : "➕ Νέα Θέση / Ζώνη"}</h2><div class="form">${fld("Όνομα (π.χ. Θέση Α, Ζώνη 2, Υποσταθμός)", inp("name", u ? u.name : ""), true)}</div>
   <div class="acts">${u && p.units.length > 1 ? `<button class="btn danger" id="del">🗑 Διαγραφή</button>` : ""}<button class="btn" onclick="closeModal()">Άκυρο</button><button class="btn primary" id="ok">💾 Αποθήκευση</button></div>`, b => {
    $("#ok", b).onclick = () => { const n = fv(b, "name"); if (!n) return toast("Γράψε όνομα"); if (u) u.name = n; else p.units.push({ id: newId(), name: n }); closeModal(); commit("✔ Αποθηκεύτηκε"); };
    const d = $("#del", b); if (d) d.onclick = async () => {
      const n = p.tasks.filter(t => t.unit === u.id).length;
      if (!await ask("🗑 Διαγραφή θέσης", `Να διαγραφεί η «${esc(u.name)}»;${n ? `<br>Οι ${n} εργασίες της πάνε στη «${esc(p.units.find(x => x.id !== u.id).name)}».` : ""}`, "🗑 Διαγραφή", "Άκυρο", true)) return;
      const to = p.units.find(x => x.id !== u.id).id; p.tasks.forEach(t => { if (t.unit === u.id) t.unit = to; }); p.units = p.units.filter(x => x.id !== u.id); commit("🗑 Διαγράφηκε");
    };
  });
}
function editTask(t) {
  const p = P(); const isNew = !t; t = t || { id: newId(), unit: p.units[0].id, name: "", category: "", weight: 5, uom: "", qty_total: 0, start: "", end: "", progress: 0, plan_start: "", plan_end: "", notes: "", deps: [], checklist: [], photos: [] };
  const cats = [...new Set(p.tasks.map(x => x.category).filter(Boolean))];
  const others = p.tasks.filter(x => x.id !== t.id);
  modal(`<h2>${isNew ? "➕ Νέα εργασία" : "✏ Εργασία"}</h2>
   <div class="form">
    ${fld("Όνομα εργασίας *", inp("name", t.name, "text", 'placeholder="π.χ. Σκυροδέτηση θεμελίων"'), true)}
    ${fld("Θέση / Ζώνη", `<select name="unit">${p.units.map(u => opt(u.id, u.name, u.id === t.unit)).join("")}</select>`)}
    ${fld("Κατηγορία", inp("category", t.category, "text", 'list="catl"') + `<datalist id="catl">${cats.map(x => `<option value="${esc(x)}">`).join("")}</datalist>`)}
    ${fld("Βάρος (1–10, πόσο «μετράει»)", inp("weight", t.weight, "number", 'min="0" max="100"'))}
    ${fld("Ποσότητα (προαιρετικά)", inp("qty_total", t.qty_total || "", "number", 'step="any" placeholder="π.χ. 120"'))}
    ${fld("Μονάδα", inp("uom", t.uom, "text", 'placeholder="m³, m, τεμ."'))}
    ${fld("📅 Πρόγραμμα: έναρξη", inp("plan_start", t.plan_start, "date"))}
    ${fld("📅 Πρόγραμμα: λήξη", inp("plan_end", t.plan_end, "date"))}
    ${fld("▶ Πραγματική έναρξη", inp("start", t.start, "date"))}
    ${fld("✔ Πραγματική λήξη", inp("end", t.end, "date"))}
    ${fld("Πρόοδος % (αν δεν μετράς ποσότητα)", inp("progress", t.progress, "number", 'min="0" max="100"'))}
    ${fld("🏗 Civil (για ημερολόγιο ΑΔΜΗΕ)", `<select name="civil">${opt("auto", `Αυτόματα (${isCivil(p, { ...t, civil: undefined }) ? "ναι" : "όχι"})`, t.civil == null)}${opt("1", "Ναι", t.civil === true)}${opt("0", "Όχι", t.civil === false)}</select>`)}
    ${fld("Προαπαιτούμενες εργασίες", `<select name="deps" multiple size="4">${others.map(x => opt(x.id, x.name, (t.deps || []).includes(x.id))).join("")}</select>`, true)}
    ${fld("Σημειώσεις", `<textarea name="notes">${esc(t.notes)}</textarea>`, true)}
   </div>
   ${!isNew ? `<h3 style="margin-top:14px">📷 Φωτογραφίες (${(t.photos || []).length})</h3>${photoStrip(t)}
     ${isServer() && can("diary") ? `<label class="btn small" style="margin-top:8px">📷 Προσθήκη<input type="file" id="phAdd" accept="image/*" multiple hidden></label>` : ""}` : ""}
   <div class="acts">${!isNew ? `<button class="btn danger" id="del">🗑 Διαγραφή</button><button class="btn" id="xtra">🧩 Φάσεις · ☑ λίστα (${(t.parts || []).length}/${(t.checklist || []).length})</button>` : ""}<button class="btn" onclick="closeModal()">Άκυρο</button><button class="btn primary" id="ok">💾 Αποθήκευση</button></div>`, b => {
    const xb = $("#xtra", b); if (xb) xb.onclick = () => { closeModal(); taskExtras(p.tasks.find(x => x.id === t.id)); };
    bindPhotoStrip(b);
    const pa = $("#phAdd", b); if (pa) pa.onchange = () => { const fs = Array.from(pa.files || []); if (fs.length) { closeModal(); queuePhotos(fs, p.id, t.id, today(), ""); } };
    $("#ok", b).onclick = () => {
      const name = fv(b, "name"); if (!name) return toast("✍ Γράψε όνομα εργασίας");
      const ps = fv(b, "plan_start"), pe = fv(b, "plan_end"), s = fv(b, "start"), e = fv(b, "end");
      if (ps && pe && pe < ps) return toast("⚠ Η λήξη προγράμματος είναι πριν την έναρξη");
      if (s && e && e < s) return toast("⚠ Η λήξη είναι πριν την έναρξη");
      Object.assign(t, { name, unit: fv(b, "unit"), category: fv(b, "category"), weight: Math.max(0, parseInt(fv(b, "weight")) || 0), qty_total: num(fv(b, "qty_total")),
        uom: fv(b, "uom"), plan_start: ps, plan_end: pe, start: e && !s ? e : s, end: e, progress: Math.max(0, Math.min(100, parseInt(fv(b, "progress")) || 0)),
        notes: fv(b, "notes"), deps: $$('[name="deps"] option', b).filter(o => o.selected).map(o => o.value) });
      const cv = fv(b, "civil"); if (cv === "auto") delete t.civil; else t.civil = cv === "1";
      if (isNew) p.tasks.push(t); closeModal(); commit(isNew ? "➕ Η εργασία προστέθηκε" : "💾 Αποθηκεύτηκε");
    };
    const d = $("#del", b); if (d) d.onclick = async () => {
      const n = (p.log || []).filter(e => e.task === t.id).length;
      if (!await ask("🗑 Διαγραφή εργασίας", `Να διαγραφεί η «${esc(t.name)}»${n ? ` και οι ${n} καταγραφές της` : ""};`, "🗑 Διαγραφή", "Άκυρο", true)) return;
      p.tasks = p.tasks.filter(x => x.id !== t.id); p.log = (p.log || []).filter(e => e.task !== t.id); p.tasks.forEach(x => x.deps = (x.deps || []).filter(i => i !== t.id));
      commit("🗑 Διαγράφηκε");
    };
  });
}

/* ───────────────────────── 📓 Ημερολόγιο */
VIEWS.diary = {
  html(p) {
    const d = S.diaryDate, c = new Calc(p); const logs = (p.log || []).filter(e => e.date === d);
    const stop = (p.stop_days || []).find(s => s.date === d);
    const dc = dayCrew(p, logs), mh = Object.values(dc).reduce((a, x) => a + x.n * x.h, 0);
    const crew = Object.fromEntries(Object.entries(dc).map(([k, x]) => [k, x.n]));
    const crewNames = Object.fromEntries(Object.entries(dc).map(([k, x]) => [k, [...x.names]]));
    const mach = {}; logs.forEach(e => parseMachines(e.machines).forEach(([n, q]) => mach[n] = Math.max(mach[n] || 0, q)));
    return `<div class="row between"><h1>📓 Ημερολόγιο</h1>
      <div class="row"><button class="btn" id="dPrev">◀</button><input type="date" id="dDate" value="${d}" style="width:auto"><button class="btn" id="dNext">▶</button><button class="btn" id="dToday">Σήμερα</button></div></div>
     <div class="muted">${WD[pdate(d).getDay()]} ${fmtD(d)} · ${wxLine(p, d) || "🌤 χωρίς καιρό"} ${can("diary") ? `<button class="btn small" id="wxEdit">✍ καιρός</button>` : ""}</div>
     ${stop ? `<div class="hint" style="margin-top:10px">⛔ Ημέρα διακοπής: ${esc(stop.reason || "")}</div>` : ""}
     <div class="row" style="margin:12px 0">${can("diary") ? `<button class="btn primary big" id="addLog">➕ Νέα καταγραφή</button>
       <button class="btn" id="stopTgl">${stop ? "✔ Δεν είναι διακοπή" : "⛔ Ημέρα διακοπής"}</button>` : ""}
       ${can("reports") ? `<button class="btn" id="print">🖨 Ημερήσιο φύλλο</button>` : ""}<button class="btn" id="csv">📤 CSV</button></div>
     <div class="grid cols-2"><div class="card"><h2>📝 Καταγραφές (${logs.length})</h2>
      ${logs.length ? `<div class="tbl-wrap"><table class="tbl"><tr><th>Εργασία</th><th class="num">Ποσ./%</th><th>Συνεργείο</th><th>Μηχανήματα</th></tr>
       ${logs.map(e => { const t = c.byId[e.task] || {}; return `<tr class="click" data-e="${e.id}"><td><b>${esc(t.name || "—")}</b><div class="small muted">${esc(c.unitName[t.unit] || "")}${e.notes ? " · " + esc(e.notes) : ""}${e.by ? " · ✍ " + esc(String(e.by).split(",")[0]) : ""}</div></td>
         <td class="num">${num(e.qty) ? fmtN(num(e.qty)) + " " + esc(t.uom || "") : ""}${e.pct !== undefined && e.pct !== "" && e.pct !== null && +e.pct >= 0 ? `<br>${e.pct}%` : ""}</td>
         <td class="small">${crewLines(e).map(l => `${esc(l.sub || "")} ${esc(l.trade || "")} ×${l.n}${(l.names || []).length ? `<div class="muted">👤 ${esc(l.names.join(", "))}</div>` : ""}`).join("<br>")}</td><td class="small">${esc(e.machines || "")}</td></tr>`; }).join("")}</table></div>`
        : `<div class="empty">Καμία καταγραφή για αυτή τη μέρα.${can("diary") ? "<br>Πάτα <b>➕ Νέα καταγραφή</b>." : ""}</div>`}
     </div>
     <div class="card"><h2>👷 Σύνολα ημέρας</h2>
      <div class="grid cols-4"><div class="kpi"><div class="l">Άτομα</div><div class="v">${Object.values(crew).reduce((a, b) => a + b, 0)}</div></div>
       <div class="kpi"><div class="l">Ανθρωποώρες</div><div class="v">${fmtN(mh)}</div></div><div class="kpi"><div class="l">Μηχανήματα</div><div class="v">${Object.values(mach).reduce((a, b) => a + b, 0)}</div></div></div>
      ${Object.keys(crew).length ? `<h3 style="margin-top:12px">Συνεργεία</h3><div class="chips">${Object.entries(crew).map(([k, n]) => `<span class="chip" title="${esc(crewNames[k].join(", "))}">${esc(k)} ×${n}${crewNames[k].length ? " 👤" : ""}</span>`).join("")}</div>` : ""}
      ${Object.keys(mach).length ? `<h3 style="margin-top:12px">Μηχανήματα</h3><div class="chips">${Object.entries(mach).map(([k, n]) => `<span class="chip">🚜 ${esc(k)} ×${n}</span>`).join("")}</div>` : ""}
     </div></div>`;
  },
  bind(p, v) {
    const setD = d => { S.diaryDate = d; render(); };
    $("#dDate", v).onchange = e => e.target.value && setD(e.target.value);
    $("#dPrev", v).onclick = () => setD(iso(addDays(pdate(S.diaryDate), -1)));
    $("#dNext", v).onclick = () => setD(iso(addDays(pdate(S.diaryDate), 1)));
    $("#dToday", v).onclick = () => setD(today());
    const a = $("#addLog", v); if (a) a.onclick = () => editLog(null, null);
    const st = $("#stopTgl", v); if (st) st.onclick = () => toggleStop(p, S.diaryDate);
    const pr = $("#print", v); if (pr) pr.onclick = () => isServer() && typeof serverExport === "function" ? serverExport({ kind: "daily", project: p.id, from: S.diaryDate, to: S.diaryDate }, pr) : printDaily(p, S.diaryDate);
    const w = $("#wxEdit", v); if (w) w.onclick = () => editWeather(p, S.diaryDate);
    $("#csv", v).onclick = () => exportCsv(p);
    $$("[data-e]", v).forEach(r => r.onclick = () => { if (can("diary")) editLog((p.log || []).find(e => e.id === r.dataset.e)); });
  }
};
async function toggleStop(p, d) {
  const i = (p.stop_days || []).findIndex(s => s.date === d);
  if (i >= 0) { p.stop_days.splice(i, 1); return commit("✔ Η διακοπή αφαιρέθηκε"); }
  modal(`<h2>⛔ Ημέρα διακοπής ${fmtD(d)}</h2><div class="form">${fld("Αιτία", `<select name="r">${["Βροχή", "Παγετός / χιόνι", "Αργία", "Δεν ήρθαν υλικά", "Χωρίς συνεργείο", "Δεν εκτελέστηκαν εργασίες", "Απεργία", "Εντολή πελάτη", "Άλλο"].map(x => opt(x, x)).join("")}</select>`)}${fld("Σημείωση / αιτία για «Άλλο»", inp("n", ""))}</div>
   <div class="acts"><button class="btn" onclick="closeModal()">Άκυρο</button><button class="btn primary" id="ok">⛔ Καταχώριση</button></div>`, b => {
    $("#ok", b).onclick = () => {
      const r = fv(b, "r"), n = fv(b, "n");
      if (r === "Άλλο" && !n) return toast("✍ Γράψε την αιτία στο πεδίο «Σημείωση»");
      p.stop_days = p.stop_days || []; p.stop_days.push({ date: d, reason: r === "Άλλο" ? n : [r, n].filter(Boolean).join(" – ") });
      closeModal(); commit("⛔ Καταχωρίστηκε η διακοπή");
    };
  });
}
function editWeather(p, d) {
  const w = (p.weather || {})[d] || {};
  // 🌦 μία καταχώριση την ημέρα – όποιος προλάβει· μετά διορθώνει μόνο ο Site Manager
  if (w.manual && w.by && !can("diary_all")) return toast(`🌦 Ο καιρός της ${fmtD(d)} γράφτηκε ήδη από ${w.by}${w.via ? " (" + w.via + ")" : ""} – διόρθωση μόνο από Site Manager`);
  const codes = [[0, "☀️ Αίθριος"], [2, "🌤 Λίγα σύννεφα"], [3, "☁️ Συννεφιά"], [45, "🌫 Ομίχλη"], [61, "🌧 Βροχή"], [71, "❄️ Χιόνι"], [95, "⛈ Καταιγίδα"]];
  modal(`<h2>✍ Καιρός ${fmtD(d)}</h2>${w.by ? `<p class="muted">✍ Τον πέρασε: ${esc(w.by)}${w.via ? " · " + esc(w.via) : ""}</p>` : ""}<div class="form">${fld("Καιρός", `<select name="code">${codes.map(([c, l]) => opt(c, l, wmo(w.code)[0] === wmo(c)[0])).join("")}</select>`)}
    ${fld("Ελάχ. °C", inp("tmin", w.tmin ?? "", "number", 'step="any"'))}${fld("Μέγ. °C", inp("tmax", w.tmax ?? "", "number", 'step="any"'))}${fld("Βροχή mm", inp("precip", w.precip ?? "", "number", 'step="any"'))}</div>
   <div class="acts"><button class="btn" id="auto">🌐 Αυτόματα (internet)</button><button class="btn" onclick="closeModal()">Άκυρο</button><button class="btn primary" id="ok">💾 Αποθήκευση</button></div>`, b => {
    $("#ok", b).onclick = () => { p.weather = p.weather || {}; p.weather[d] = { code: +fv(b, "code"), tmin: fv(b, "tmin") === "" ? null : num(fv(b, "tmin")), tmax: fv(b, "tmax") === "" ? null : num(fv(b, "tmax")), precip: num(fv(b, "precip")), manual: true, mt: Date.now(), by: (w.manual && w.by) || wxMe(), via: (w.manual && w.via) || "🌐 web", at: w.at || Date.now() }; closeModal(); commit("🌤 Ο καιρός αποθηκεύτηκε"); };
    $("#auto", b).onclick = () => { if (p.weather && p.weather[d]) delete p.weather[d].manual; closeModal(); fetchWeather(p); };
  });
}
function editLog(e, taskId) {
  const p = P(); if (!p.tasks.length) { toast("Πρόσθεσε πρώτα εργασίες"); return go("tasks"); }
  const isNew = !e; const c = new Calc(p);
  e = e ? clone(e) : { id: newId(), date: S.view === "diary" ? S.diaryDate : today(), task: taskId || "", qty: "", pct: "", crew: [], machines: "", notes: "" };
  const subs = (p.subs || []).filter(s => s.name && !s.inactive);
  const active = p.tasks.filter(t => status(t) !== "done"), done = p.tasks.filter(t => status(t) === "done");
  const tOpts = u => [...active, ...done].filter(t => t.unit === u.id).map(t => opt(t.id, `${t.name} (${c.progress(t)}%)${status(t) === "done" ? " ✔" : ""}`, t.id === e.task)).join("");
  const crewRow = l => `<div class="crew-row"><input type="text" name="c_sub" list="subl" value="${esc(l.sub || "")}" placeholder="Εργολάβος">
     <input type="text" name="c_tr" list="trl" value="${esc(l.trade || "")}" placeholder="Ειδικότητα"><input type="number" name="c_n" value="${esc(l.n || "")}" min="0" placeholder="Άτομα">
     <input type="number" name="c_h" value="${esc(l.hours || "")}" min="0" step="any" placeholder="Ώρες"><button class="btn small" data-rm>✖</button>
     <input type="text" name="c_nm" list="ppl" value="${esc((l.names || []).join(", "))}" placeholder="👤 Ονόματα (προαιρετικά, με κόμμα)" style="grid-column:1/-1"></div>`;
  const regM = subsMachines(p);
  modal(`<h2>${isNew ? "📓 Νέα καταγραφή" : "✏ Καταγραφή"}</h2>
   <div class="form">
    ${fld("Ημερομηνία", inp("date", e.date, "date"))}
    ${fld("Εργασία *", `<select name="task"><option value="">— διάλεξε —</option>${p.units.map(u => `<optgroup label="📍 ${esc(u.name)}">${tOpts(u)}</optgroup>`).join("")}</select>`)}
    ${fld(`Ποσότητα σήμερα <span id="uomL"></span>`, inp("qty", e.qty, "number", 'step="any" min="0"'))}
    ${fld("Ή πρόοδος % (συνολικά ως τώρα)", inp("pct", e.pct === -1 ? "" : e.pct, "number", 'min="0" max="100"'))}
    <label class="check full"><input type="checkbox" name="fin"> ✔ Η εργασία τελείωσε σήμερα</label>
   </div>
   <h3 style="margin-top:16px">👷 Ποιοι δούλεψαν</h3>
   ${subs.length ? `<div class="chips" id="subChips">${subs.map(s => `<button class="chip" data-sub="${esc(s.name)}">+ ${esc(s.name)}</button>`).join("")}</div>` : `<div class="faint small">Tip: βάλε τους υπεργολάβους στο 👷 μενού για γρήγορη επιλογή.</div>`}
   <div id="crew" class="stack" style="margin-top:8px">${crewLines(e).map(crewRow).join("")}</div>
   <button class="btn small" id="addCrew" style="margin-top:6px">➕ Γραμμή συνεργείου</button>
   <datalist id="subl">${subs.map(s => `<option value="${esc(s.name)}">`).join("")}</datalist><datalist id="trl">${TRADES.map(x => `<option value="${esc(x)}">`).join("")}</datalist><datalist id="ppl">${[...new Set(subs.flatMap(s => (s.people || []).filter(y => !y.inactive).map(y => y.name)))].map(x => `<option value="${esc(x)}">`).join("")}</datalist>
   <h3 style="margin-top:16px">🚜 Μηχανήματα</h3>
   ${regM.length ? `<div class="chips">${regM.map(m => `<button class="chip" data-m="${esc(m.name)}">+ ${esc(m.name)}${m.plate ? " · " + esc(m.plate) : ""}</button>`).join("")}</div>` : ""}
   <div class="form" style="margin-top:8px">${fld("Μηχανήματα (π.χ. «2 JCB, Φορτηγό x3»)", inp("machines", e.machines), true)}${fld("Σημειώσεις", `<textarea name="notes">${esc(e.notes)}</textarea>`, true)}
    ${isServer() ? fld("📷 Φωτογραφίες (προαιρετικά)", `<input type="file" name="photos" accept="image/*" multiple>`, true) : ""}</div>
   <div class="acts">${!isNew ? `<button class="btn danger" id="del">🗑 Διαγραφή</button>` : ""}<button class="btn" onclick="closeModal()">Άκυρο</button><button class="btn primary" id="ok">💾 Αποθήκευση</button></div>`, b => {
    const crewBox = $("#crew", b);
    const addRow = l => { crewBox.insertAdjacentHTML("beforeend", crewRow(l || {})); bindRm(); };
    const bindRm = () => $$("[data-rm]", crewBox).forEach(x => x.onclick = () => x.parentElement.remove());
    bindRm(); if (!crewLines(e).length) addRow({});
    $("#addCrew", b).onclick = () => addRow({});
    $$("[data-sub]", b).forEach(x => x.onclick = () => {
      const s = subs.find(y => y.name === x.dataset.sub); const empty = $$(".crew-row", crewBox).find(r => !$('[name="c_sub"]', r).value);
      const l = { sub: s.name, trade: (s.trades || [])[0] || "", n: (s.people || []).filter(y => !y.inactive).length || "" };
      if (empty) empty.remove(); addRow(l);
    });
    $$("[data-m]", b).forEach(x => x.onclick = () => {
      const f = $('[name="machines"]', b); const cur = parseMachines(f.value); const n = x.dataset.m; const k = cur.find(y => fold(y[0]) === fold(n));
      if (k) k[1]++; else cur.push([n, 1]); f.value = cur.map(([a, q]) => q > 1 ? `${q} ${a}` : a).join(", ");
    });
    const upd = () => { const t = p.tasks.find(x => x.id === fv(b, "task")); $("#uomL", b).textContent = t && t.uom ? `(${t.uom})` : ""; };
    $('[name="task"]', b).onchange = upd; upd();
    $("#ok", b).onclick = () => {
      const tid = fv(b, "task"); if (!tid) return toast("👆 Διάλεξε εργασία");
      const t = p.tasks.find(x => x.id === tid); const d = fv(b, "date") || today();
      const crew = $$(".crew-row", crewBox).map(r => {
        const names = $('[name="c_nm"]', r).value.split(",").map(x => x.trim()).filter(Boolean);
        const l = { sub: $('[name="c_sub"]', r).value.trim(), trade: $('[name="c_tr"]', r).value.trim(), n: Math.max(parseInt($('[name="c_n"]', r).value) || 0, names.length), hours: num($('[name="c_h"]', r).value) || "" };
        if (names.length) l.names = names; return l;
      }).filter(l => l.n > 0);
      const pctS = fv(b, "pct"); const fin = fv(b, "fin");
      Object.assign(e, { date: d, task: tid, qty: num(fv(b, "qty")) || "", pct: pctS === "" ? (fin ? 100 : "") : Math.max(0, Math.min(100, parseInt(pctS) || 0)), machines: fv(b, "machines"), notes: fv(b, "notes") });
      setCrew(e, crew);
      if (isNew) e.by = myName() || S.cfg.device || "web";
      p.log = p.log || [];
      const i = p.log.findIndex(x => x.id === e.id); if (i >= 0) p.log[i] = e; else p.log.push(e);
      if (!t.start || t.start > d) t.start = d;
      if (fin || +e.pct === 100) { t.end = t.end && t.end > d ? t.end : d; t.progress = 100; }
      else if (e.pct !== "" && status(t) === "progress") t.progress = Math.max(+t.progress || 0, +e.pct);
      const pf = $('[name="photos"]', b); const files = pf ? Array.from(pf.files || []) : [];
      closeModal(); commit(isNew ? "📓 Η καταγραφή αποθηκεύτηκε" : "💾 Αποθηκεύτηκε");
      if (files.length) queuePhotos(files, p.id, tid, d, e.notes);
    };
    const del = $("#del", b); if (del) del.onclick = async () => {
      if (!await ask("🗑 Διαγραφή καταγραφής", "Σίγουρα;", "🗑 Διαγραφή", "Άκυρο", true)) return;
      p.log = p.log.filter(x => x.id !== e.id); commit("🗑 Διαγράφηκε");
    };
  });
}

/* ───────────────────────── 📅 Gantt */
const GZ = [3, 6, 12, 22, 38];
VIEWS.gantt = {
  html(p) {
    return `<div class="row between"><h1>📅 Gantt</h1><div class="row"><span class="small muted">▭ πρόγραμμα · ▬ πραγματικό · ┃ σήμερα</span>
      <div class="zoom"><button id="zOut" title="Σμίκρυνση (−)">−</button><button id="zIn" title="Μεγέθυνση (+)">+</button></div></div></div>
      <div class="gantt" id="gbox">${ganttSvg(p)}</div>`;
  },
  bind(p, v) {
    const z = d => { S.gZoom = Math.max(0, Math.min(GZ.length - 1, S.gZoom + d)); $("#gbox", v).innerHTML = ganttSvg(p); scrollToday(); };
    $("#zIn", v).onclick = () => z(1); $("#zOut", v).onclick = () => z(-1);
    v.onkeydown = e => { if (e.key === "+" || e.key === "=") z(1); if (e.key === "-") z(-1); };
    const scrollToday = () => { const g = $("#gbox", v), l = $("#todayLine", g); if (l) g.scrollLeft = Math.max(0, +l.getAttribute("x1") - g.clientWidth / 2); };
    scrollToday();
    $$("[data-gt]", v).forEach(r => r.onclick = () => { const t = p.tasks.find(x => x.id === r.dataset.gt); if (t && can("plan")) editTask(t); });
  }
};
function ganttSvg(p) {
  const c = new Calc(p); const dw = GZ[S.gZoom]; const rows = [];
  p.units.forEach(u => { const ts = p.tasks.filter(t => t.unit === u.id); if (ts.length) { rows.push({ u }); ts.forEach(t => rows.push({ t })); } });
  if (!rows.length) return `<div class="empty">Δεν υπάρχουν εργασίες.</div>`;
  const ds = []; p.tasks.forEach(t => ["plan_start", "plan_end", "start", "end"].forEach(k => t[k] && ds.push(t[k]))); ds.push(today()); ds.sort();
  const d0 = addDays(pdate(ds[0]), -3), d1 = addDays(pdate(ds[ds.length - 1]), 7); const n = dayDiff(d0, d1) + 1;
  const LW = Math.min(300, Math.max(170, innerWidth * .28)), RH = 28, HH = 42, W = LW + n * dw, H = HH + rows.length * RH + 4;
  const x = s => LW + dayDiff(d0, pdate(s)) * dw;
  let g = `<svg width="${W}" height="${H}" xmlns="http://www.w3.org/2000/svg" font-family="system-ui,Segoe UI,sans-serif" style="flex:none;margin-left:-${LW}px">`;
  // 📌 στήλη ονομάτων που μένει σταθερή αριστερά όταν κυλάς το χρονοδιάγραμμα
  let lab = `<svg class="g-lab" width="${LW}" height="${H}" xmlns="http://www.w3.org/2000/svg" font-family="system-ui,Segoe UI,sans-serif"><rect x="0" y="0" width="${LW}" height="${H}" fill="var(--card)"/>`;
  // μήνες & ημέρες
  for (let i = 0; i < n; i++) {
    const d = addDays(d0, i), xx = LW + i * dw;
    if (d.getDate() === 1 || i === 0) g += `<text x="${xx + 3}" y="15" font-weight="700">${d.toLocaleDateString("el-GR", { month: "short", year: "2-digit" })}</text><line x1="${xx}" y1="0" x2="${xx}" y2="${H}" stroke="var(--border)"/>`;
    const w = d.getDay(); if (w === 0 || (w === 6 && p.day_mode == 2)) g += `<rect x="${xx}" y="${HH}" width="${dw}" height="${H - HH}" fill="var(--card2)" opacity=".6"/>`;
    if (dw >= 20 || (dw >= 6 && w === 1)) g += `<text x="${xx + dw / 2}" y="34" text-anchor="middle" font-size="10" fill="var(--muted)">${d.getDate()}</text>`;
  }
  (p.stop_days || []).forEach(s => { if (pdate(s.date) >= d0 && pdate(s.date) <= d1) g += `<rect x="${x(s.date)}" y="${HH}" width="${dw}" height="${H - HH}" fill="var(--bad)" opacity=".15"><title>⛔ ${esc(s.reason || "")}</title></rect>`; });
  g += `<line x1="0" y1="${HH}" x2="${W}" y2="${HH}" stroke="var(--border)"/>`;
  rows.forEach((r, i) => {
    const y = HH + i * RH;
    if (r.u) { g += `<rect x="0" y="${y}" width="${W}" height="${RH}" fill="var(--card2)"/>`; lab += `<rect x="0" y="${y}" width="${LW}" height="${RH}" fill="var(--card2)"/><text x="8" y="${y + 18}" font-weight="700">📍 ${esc(r.u.name.length > LW / 8 ? r.u.name.slice(0, Math.floor(LW / 8) - 1) + "…" : r.u.name)}<title>${esc(r.u.name)}</title></text>`; return; }
    const t = r.t, pr = c.progress(t), late = c.late(t), mx = Math.max(12, Math.floor((LW - 20) / 7.2));
    lab += `<g data-gt="${t.id}" style="cursor:pointer"><text x="14" y="${y + 18}">${esc((t.name || "").length > mx ? t.name.slice(0, mx - 1) + "…" : t.name)}<title>${esc(t.name)} · ${pr}%</title></text></g><line x1="0" y1="${y + RH}" x2="${LW}" y2="${y + RH}" stroke="var(--border)" opacity=".4"/>`;
    g += `<g data-gt="${t.id}" style="cursor:pointer"><rect x="0" y="${y}" width="${W}" height="${RH}" fill="transparent"/>
      <text x="14" y="${y + 18}">${esc((t.name || "").length > 34 ? t.name.slice(0, 33) + "…" : t.name)}<title>${esc(t.name)} · ${pr}%</title></text>`;
    if (t.plan_start && t.plan_end) g += `<rect x="${x(t.plan_start)}" y="${y + 5}" width="${Math.max(dw, (dayDiff(pdate(t.plan_start), pdate(t.plan_end)) + 1) * dw)}" height="18" rx="4" fill="none" stroke="var(--faint)" stroke-dasharray="4 3"/>`;
    if (t.start) {
      const e = t.end || today(), w = Math.max(dw, (dayDiff(pdate(t.start), pdate(e)) + 1) * dw), col = t.end ? "var(--ok)" : late ? "var(--bad)" : "var(--primary)";
      g += `<rect x="${x(t.start)}" y="${y + 8}" width="${w}" height="12" rx="3" fill="${col}" opacity=".35"/><rect x="${x(t.start)}" y="${y + 8}" width="${w * pr / 100}" height="12" rx="3" fill="${col}"/>`;
      if (dw >= 6) g += `<text x="${x(t.start) + w + 4}" y="${y + 18}" font-size="11" fill="var(--muted)">${pr}%</text>`;
    }
    g += `</g><line x1="0" y1="${y + RH}" x2="${W}" y2="${y + RH}" stroke="var(--border)" opacity=".4"/>`;
  });
  g += `<rect x="0" y="0" width="${LW}" height="${H}" fill="var(--card)" opacity=".0"/><line x1="${LW}" y1="0" x2="${LW}" y2="${H}" stroke="var(--border)"/>`;
  const tx = x(today()) + dw / 2; g += `<line id="todayLine" x1="${tx}" y1="${HH - 6}" x2="${tx}" y2="${H}" stroke="var(--warn)" stroke-width="2"/>`;
  lab += `<line x1="0" y1="${HH}" x2="${LW}" y2="${HH}" stroke="var(--border)"/><line x1="${LW - 1}" y1="0" x2="${LW - 1}" y2="${H}" stroke="var(--border)"/></svg>`;
  return lab + g + "</svg>";
}

/* ───────────────────────── 📊 Πίνακας */
VIEWS.dash = {
  html(p) {
    const c = new Calc(p); const ov = c.overall(), pl = c.plannedOverall();
    const sc = { todo: 0, progress: 0, done: 0 }; p.tasks.forEach(t => sc[status(t)]++);
    const mh = {}, days = new Set(), fuel = {};
    (p.log || []).forEach(e => {
      if (e.auto) return; days.add(e.date);
      crewLines(e).forEach(l => { const k = l.sub || "—"; mh[k] = (mh[k] || 0) + (+l.n || 0) * (num(l.hours) || workHours(p)); });
      parseMachines(e.machines).forEach(([n, q]) => { const f = fuel[n] = fuel[n] || { q: 0, l: 0 }; f.q += q; f.l += q * workHours(p) * machineLph(p, n); });
    });
    const units = p.units.map(u => [u.name, c.overall(p.tasks.filter(t => t.unit === u.id)), p.tasks.filter(t => t.unit === u.id).length]).filter(x => x[2]);
    const tot = Object.values(mh).reduce((a, b) => a + b, 0), fl = Object.values(fuel).reduce((a, b) => a + b.l, 0);
    return `<div class="row between"><h1>📊 Πίνακας έργου</h1>${can("reports") ? `<button class="btn" id="rep">🖨 Αναφορά προόδου</button>` : ""}</div>
     <div class="grid cols-4">
      <div class="card kpi"><div class="l">Πρόοδος</div><div class="v">${fmtN(ov)}%</div>${bar(ov)}</div>
      <div class="card kpi"><div class="l">Πρόγραμμα σήμερα</div><div class="v">${pl == null ? "—" : fmtN(pl) + "%"}</div><div class="small muted">${pl == null ? "βάλε ημερομηνίες προγράμματος" : ov + .05 < pl ? `🔴 ${fmtN(pl - ov)}% πίσω` : "🟢 εντός"}</div></div>
      <div class="card kpi"><div class="l">Εργασίες</div><div class="v">${p.tasks.length}</div><div class="small muted">✔ ${sc.done} · ▶ ${sc.progress} · ⏳ ${sc.todo}</div></div>
      <div class="card kpi"><div class="l">Ημέρες με καταγραφή</div><div class="v">${days.size}</div><div class="small muted">👷 ${fmtN(tot, 0)} ανθρωποώρες</div></div>
     </div>
     <div class="grid cols-2" style="margin-top:14px">
      <div class="card"><h2>📈 Καμπύλη S (πρόγραμμα vs πραγματικό)</h2><canvas id="scurve" height="260"></canvas></div>
      <div class="card"><h2>📍 Πρόοδος ανά θέση</h2>${units.length ? units.map(([n, v, k]) => `<div style="margin:8px 0"><div class="row between small"><span>${esc(n)} <span class="faint">(${k})</span></span><b>${fmtN(v)}%</b></div>${bar(v)}</div>`).join("") : `<div class="empty">—</div>`}</div>
      <div class="card"><h2>👷 Ανθρωποώρες ανά εργολάβο</h2>${Object.keys(mh).length ? `<div class="tbl-wrap"><table class="tbl"><tr><th>Εργολάβος</th><th class="num">Ώρες</th><th class="num">%</th></tr>${Object.entries(mh).sort((a, b) => b[1] - a[1]).map(([k, v]) => `<tr><td>${esc(k)}</td><td class="num">${fmtN(v, 0)}</td><td class="num">${fmtN(v / tot * 100)}</td></tr>`).join("")}</table></div>` : `<div class="empty">Δεν υπάρχουν ακόμα συνεργεία στο ημερολόγιο.</div>`}</div>
      <div class="card"><h2>⛽ Μηχανήματα & καύσιμα (εκτίμηση)</h2>${Object.keys(fuel).length ? `<div class="tbl-wrap"><table class="tbl"><tr><th>Μηχάνημα</th><th class="num">Ημερομίσθια</th><th class="num">L/h</th><th class="num">Λίτρα</th></tr>${Object.entries(fuel).sort((a, b) => b[1].l - a[1].l).map(([k, v]) => `<tr><td>${esc(k)}</td><td class="num">${v.q}</td><td class="num">${fmtN(machineLph(p, k))}</td><td class="num">${fmtN(v.l, 0)}</td></tr>`).join("")}<tr><th>Σύνολο</th><th></th><th></th><th class="num">${fmtN(fl, 0)} L</th></tr></table></div><p class="faint small">Λίτρα = ημέρες × ${workHours(p)} ώρες × κατανάλωση L/h (από το μητρώο ή τη λίστα τύπων).</p>` : `<div class="empty">Δεν υπάρχουν μηχανήματα στο ημερολόγιο.</div>`}</div>
     </div>`;
  },
  bind(p, v) { drawCurve($("#scurve", v), new Calc(p).curve()); const r = $("#rep", v); if (r) r.onclick = () => printProgress(p); }
};
function drawCurve(cv, cu) {
  if (!cv) return; const dpr = devicePixelRatio || 1, W = cv.parentElement.clientWidth - 2, H = 260;
  cv.width = W * dpr; cv.height = H * dpr; cv.style.width = W + "px"; cv.style.height = H + "px";
  const g = cv.getContext("2d"); g.scale(dpr, dpr); const cs = getComputedStyle(document.documentElement);
  const col = k => cs.getPropertyValue(k).trim();
  g.font = "12px system-ui"; g.fillStyle = col("--muted");
  if (!cu) { g.fillText("Δεν υπάρχουν ακόμα δεδομένα (έναρξη ή πρόγραμμα εργασιών).", 10, 30); return; }
  const L = 40, R = 10, T = 10, B = 28, n = cu.dates.length, X = i => L + (W - L - R) * (n > 1 ? i / (n - 1) : 0), Y = v => T + (H - T - B) * (1 - v / 100);
  g.strokeStyle = col("--border"); g.lineWidth = 1;
  for (let v = 0; v <= 100; v += 25) { g.beginPath(); g.moveTo(L, Y(v)); g.lineTo(W - R, Y(v)); g.stroke(); g.fillText(v + "%", 4, Y(v) + 4); }
  const lbl = [0, Math.floor(n / 2), n - 1]; lbl.forEach(i => { const t = fmtD(cu.dates[i]); g.fillText(t, Math.min(W - R - g.measureText(t).width, Math.max(L, X(i) - 30)), H - 8); });
  const line = (arr, c, dash) => { g.strokeStyle = c; g.lineWidth = 2.5; g.setLineDash(dash || []); g.beginPath(); let s = false; arr.forEach((v, i) => { if (v == null) return; s ? g.lineTo(X(i), Y(v)) : g.moveTo(X(i), Y(v)); s = true; }); g.stroke(); g.setLineDash([]); };
  if (cu.pl) line(cu.pl, col("--faint"), [6, 4]); line(cu.act, col("--primary"));
  const ti = cu.dates.indexOf(today()); if (ti >= 0) { g.strokeStyle = col("--warn"); g.beginPath(); g.moveTo(X(ti), T); g.lineTo(X(ti), H - B); g.stroke(); }
  g.fillStyle = col("--primary"); g.fillRect(L + 6, T + 4, 14, 3); g.fillStyle = col("--text"); g.fillText("Πραγματικό", L + 24, T + 9);
  if (cu.pl) { g.fillStyle = col("--faint"); g.fillRect(L + 110, T + 4, 14, 3); g.fillStyle = col("--text"); g.fillText("Πρόγραμμα", L + 128, T + 9); }
}

/* ───────────────────────── 👷 Υπεργολάβοι (μητρώο) */
VIEWS.subs = {
  html(p) {
    const subs = p.subs || [];
    return `<div class="row between"><h1>👷 Υπεργολάβοι</h1>${can("plan") || can("hs") ? `<button class="btn primary" id="addSub">➕ Υπεργολάβος</button>` : ""}</div>
    <p class="muted small">Ό,τι γράφεις εδώ (άτομα, μηχανήματα, email) περνά αυτόματα στο 📓 ημερολόγιο, στο 🦺 H&S και στον ⛽ υπολογισμό καυσίμων.</p>
    ${subs.length ? `<div class="grid cols-2">${subs.map((s, i) => `<div class="card" style="${s.inactive ? "opacity:.55" : ""}">
      <div class="row between"><h2>🏢 ${esc(s.name)}</h2><button class="btn small" data-s="${i}">✏ Επεξεργασία</button></div>
      <div class="small muted">${(s.trades || []).map(esc).join(", ") || "—"}</div>
      <div class="small" style="margin-top:6px">${s.phone ? `📞 <a href="tel:${esc(s.phone)}">${esc(s.phone)}</a> ` : ""}${s.email ? `✉ <a href="mailto:${esc(s.email)}">${esc(s.email)}</a>` : ""}</div>
      ${s.hs_tech ? `<div class="small">🦺 Τεχν. Ασφαλείας: ${esc(s.hs_tech)} ${esc(s.hs_tech_phone || "")}</div>` : ""}
      <div class="chips" style="margin-top:8px">${(s.people || []).filter(x => !x.inactive).map(x => `<span class="chip">👤 ${esc(x.name)}${x.role ? " · " + esc(x.role) : ""}</span>`).join("")}
       ${(s.machines || []).filter(x => !x.inactive).map(x => `<span class="chip">🚜 ${esc(x.name)}${x.plate ? " · " + esc(x.plate) : ""}${num(x.lph) ? " · " + fmtN(num(x.lph)) + " L/h" : ""}</span>`).join("")}</div>
     </div>`).join("")}</div>` : `<div class="card empty">Δεν υπάρχουν υπεργολάβοι.<br><br>${can("plan") || can("hs") ? `<button class="btn primary" onclick="editSub(null)">➕ Πρόσθεσε τον πρώτο</button>` : ""}</div>`}`;
  },
  bind(p, v) { const a = $("#addSub", v); if (a) a.onclick = () => editSub(null); $$("[data-s]", v).forEach(b => b.onclick = () => editSub(p.subs[+b.dataset.s])); }
};
function editSub(s) {
  const p = P(); const isNew = !s; s = clone(s || { id: newId(), name: "", trades: [], phone: "", email: "", contact: "", hs_tech: "", hs_tech_phone: "", hs_tech_email: "", safety_rep: "", notes: "", inactive: false, people: [], machines: [] });
  const pRow = x => `<div class="crew-row" data-pid="${esc(x.id || newId())}" style="grid-template-columns:1.5fr 1fr 1fr 36px"><input type="text" name="p_n" value="${esc(x.name || "")}" placeholder="Ονοματεπώνυμο">
    <input type="text" name="p_r" list="trl2" value="${esc(x.role || "")}" placeholder="Ειδικότητα"><input type="tel" name="p_t" value="${esc(x.phone || "")}" placeholder="Τηλέφωνο"><button class="btn small" data-rm>✖</button></div>`;
  const mRow = x => `<div class="crew-row" data-mid="${esc(x.id || newId())}" style="grid-template-columns:1.4fr 1.2fr .8fr 70px 36px"><input type="text" name="m_n" value="${esc(x.name || "")}" placeholder="Μηχάνημα">
    <select name="m_t">${opt("", "— τύπος —")}${MACHINE_TYPES.map(([n, l]) => opt(n, `${n} (${l} L/h)`, n === x.type)).join("")}</select>
    <input type="text" name="m_p" value="${esc(x.plate || "")}" placeholder="Πινακίδα"><input type="number" name="m_l" value="${esc(x.lph || "")}" step="any" placeholder="L/h"><button class="btn small" data-rm>✖</button></div>`;
  modal(`<h2>${isNew ? "➕ Νέος υπεργολάβος" : "🏢 " + esc(s.name)}</h2>
   <div class="form">${fld("Επωνυμία *", inp("name", s.name))}${fld("Ειδικότητες (με κόμμα)", inp("trades", (s.trades || []).join(", "), "text", 'placeholder="π.χ. Μπετατζήδες, Σιδεράδες"'))}
    ${fld("📞 Τηλέφωνο", inp("phone", s.phone, "tel"))}${fld("✉ Email", inp("email", s.email, "email"))}
    ${fld("🦺 Τεχνικός Ασφαλείας", inp("hs_tech", s.hs_tech))}${fld("Τηλ. Τεχνικού Ασφαλείας", inp("hs_tech_phone", s.hs_tech_phone, "tel"))}
    ${fld("Email Τεχνικού Ασφαλείας", inp("hs_tech_email", s.hs_tech_email, "email"))}${fld("Υπεύθυνος Ασφαλείας (εργοτάξιο)", inp("safety_rep", s.safety_rep))}
    ${fld("Σημειώσεις", `<textarea name="notes">${esc(s.notes)}</textarea>`, true)}<label class="check full"><input type="checkbox" name="inactive" ${s.inactive ? "checked" : ""}> Ανενεργός (έφυγε από το έργο)</label></div>
   <h3 style="margin-top:14px">👤 Προσωπικό</h3><div id="ppl" class="stack">${(s.people || []).map(pRow).join("")}</div><button class="btn small" id="addP" style="margin-top:6px">➕ Άτομο</button>
   <h3 style="margin-top:14px">🚜 Μηχανήματα</h3><div id="mch" class="stack">${(s.machines || []).map(mRow).join("")}</div><button class="btn small" id="addM" style="margin-top:6px">➕ Μηχάνημα</button>
   <datalist id="trl2">${TRADES.map(x => `<option value="${esc(x)}">`).join("")}</datalist>
   <div class="acts">${!isNew ? `<button class="btn danger" id="del">🗑 Διαγραφή</button>` : ""}<button class="btn" onclick="closeModal()">Άκυρο</button><button class="btn primary" id="ok">💾 Αποθήκευση</button></div>`, b => {
    const rm = () => $$("[data-rm]", b).forEach(x => x.onclick = () => x.parentElement.remove()); rm();
    $("#addP", b).onclick = () => { $("#ppl", b).insertAdjacentHTML("beforeend", pRow({})); rm(); };
    $("#addM", b).onclick = () => { $("#mch", b).insertAdjacentHTML("beforeend", mRow({})); rm(); bindT(); };
    const bindT = () => $$('[name="m_t"]', b).forEach(sel => sel.onchange = () => {
      const r = sel.closest(".crew-row"), t = MACHINE_TYPES.find(x => x[0] === sel.value); if (!t) return;
      if (!$('[name="m_l"]', r).value) $('[name="m_l"]', r).value = t[1]; if (!$('[name="m_n"]', r).value) $('[name="m_n"]', r).value = t[0].split(" (")[0];
    }); bindT();
    $("#ok", b).onclick = () => {
      const name = fv(b, "name"); if (!name) return toast("✍ Γράψε επωνυμία");
      if ((p.subs || []).some(x => x.id !== s.id && fold(x.name) === fold(name))) return toast("⚠ Υπάρχει ήδη υπεργολάβος με αυτό το όνομα");
      const oldP = Object.fromEntries((s.people || []).map(x => [x.id, x])), oldM = Object.fromEntries((s.machines || []).map(x => [x.id, x]));
      Object.assign(s, { name, trades: fv(b, "trades").split(",").map(x => x.trim()).filter(Boolean), phone: fv(b, "phone"), email: fv(b, "email"), contact: fv(b, "phone"),
        hs_tech: fv(b, "hs_tech"), hs_tech_phone: fv(b, "hs_tech_phone"), hs_tech_email: fv(b, "hs_tech_email"), safety_rep: fv(b, "safety_rep"), notes: fv(b, "notes"), inactive: fv(b, "inactive") });
      s.people = $$("#ppl .crew-row", b).map(r => ({ ...(oldP[r.dataset.pid] || {}), id: r.dataset.pid, name: $('[name="p_n"]', r).value.trim(), role: $('[name="p_r"]', r).value.trim(), phone: $('[name="p_t"]', r).value.trim() })).filter(x => x.name);
      s.machines = $$("#mch .crew-row", b).map(r => ({ ...(oldM[r.dataset.mid] || {}), id: r.dataset.mid, name: $('[name="m_n"]', r).value.trim(), type: $('[name="m_t"]', r).value, plate: $('[name="m_p"]', r).value.trim(), lph: num($('[name="m_l"]', r).value) })).filter(x => x.name);
      p.subs = p.subs || []; const i = p.subs.findIndex(x => x.id === s.id); if (i >= 0) {
        const old = p.subs[i].name; p.subs[i] = s;
        if (old !== name) { (hsRoot(p).items).forEach(it => { if (it.kind === "sub" && it.name === old) it.name = name; if (it.sub === old) it.sub = name; }); (p.log || []).forEach(e => { const ls = crewLines(e).map(l => (l.sub === old ? { ...l, sub: name } : l)); if (ls.length) setCrew(e, ls); else if (e.crew === old) e.crew = name; }); }
      } else p.subs.push(s);
      hsSync(p); closeModal(); commit("💾 Ο υπεργολάβος αποθηκεύτηκε");
    };
    const d = $("#del", b); if (d) d.onclick = async () => {
      if (!await ask("🗑 Διαγραφή υπεργολάβου", `Να διαγραφεί ο «${esc(s.name)}»; (Το ημερολόγιο δεν αλλάζει – για κάποιον που απλώς έφυγε, βάλε καλύτερα «Ανενεργός».)`, "🗑 Διαγραφή", "Άκυρο", true)) return;
      p.subs = p.subs.filter(x => x.id !== s.id); commit("🗑 Διαγράφηκε");
    };
  });
}

/* ───────────────────────── 🦺 H&S */
VIEWS.hs = {
  html(p) {
    const hs = hsRoot(p); if (hsSync(p)) { setTimeout(() => commit(), 0); }
    const subs = hs.items.filter(x => x.kind === "sub");
    const under = s => hs.items.filter(x => x.kind !== "sub" && fold(x.sub) === fold(s.name));
    const loose = hs.items.filter(x => x.kind !== "sub" && !subs.some(s => fold(s.name) === fold(x.sub)));
    const node = (it, lv) => { const [st, bad] = hsItemStatus(hs, it); const [cl, lb] = HS_CHIP[st];
      return `<div class="node lv${lv}" data-it="${it.id}" style="${it.inactive ? "opacity:.5" : ""}"><span>${it.kind === "sub" ? "🏢" : it.kind === "person" ? "👤" : "🚜"}</span>
        <div class="grow"><b>${esc(it.name)}</b><div class="small muted">${esc(it.kind === "machine" ? [it.plate, it.operator].filter(Boolean).join(" · ") : it.kind === "person" ? it.role || "" : it.hs_tech ? "Τεχν. Ασφ.: " + it.hs_tech : "")}</div></div>
        <span class="chip ${cl}">${lb}${bad > 1 ? " ×" + bad : ""}</span></div>`; };
    const all = hs.items.filter(x => !x.inactive).map(x => hsItemStatus(hs, x)[0]);
    return `<div class="row between"><h1>🦺 H&S – φάκελοι ασφαλείας</h1><div class="row"><span class="chip ok">✔ ${all.filter(x => x === "ok" || x === "na").length}</span><span class="chip warn">⚠ ${all.filter(x => x === "warn").length}</span><span class="chip bad">✖ ${all.filter(x => x === "miss" || x === "exp").length}</span></div></div>
     <p class="muted small">Οι υπεργολάβοι, τα άτομα και τα μηχανήματα έρχονται αυτόματα από το 👷 μενού Υπεργολάβων. Πάτα σε μία γραμμή για να τσεκάρεις τα έγγραφα και τις λήξεις.</p>
     ${subs.length || loose.length ? `<div class="card tree" style="padding:0">${subs.map(s => node(s, 0) + under(s).map(x => node(x, 1)).join("")).join("")}${loose.map(x => node(x, 0)).join("")}</div>`
       : `<div class="card empty">Δεν υπάρχουν φάκελοι.<br><br><button class="btn primary" onclick="go('subs')">👷 Πρόσθεσε υπεργολάβους</button></div>`}`;
  },
  bind(p, v) { $$("[data-it]", v).forEach(n => n.onclick = () => editHs(p, n.dataset.it)); }
};
function editHs(p, id) {
  const hs = hsRoot(p), it = hs.items.find(x => x.id === id); if (!it) return; const ro = !can("hs");
  const reqs = hsReqs(hs, it), warn = +hs.warn || 10;
  modal(`<h2>${it.kind === "sub" ? "🏢" : it.kind === "person" ? "👤" : "🚜"} ${esc(it.name)}</h2>${it.sub ? `<div class="muted small">Υπεργολάβος: ${esc(it.sub)}</div>` : ""}
   <div class="stack" style="margin-top:10px">${reqs.map((r, i) => { const d = (it.docs || {})[r.name] || {}; const [st, days] = hsDocStatus(r, d, warn); const [cl, lb] = HS_CHIP[st];
      return `<div class="card" style="padding:10px" data-r="${esc(r.name)}"><div class="row between"><b>${esc(hsShort(r.name))}</b><span class="chip ${cl}">${lb}${days != null ? ` (${days < 0 ? "πριν " + -days : days} ημ.)` : ""}</span></div>
       ${d.auto ? `<div class="small muted">🤖 ${esc(d.notes || "")}</div>` : `<div class="row" style="margin-top:6px"><label class="check"><input type="checkbox" name="ok" ${d.ok || (d.files || []).length ? "checked" : ""} ${ro ? "disabled" : ""}> ✔ Υπάρχει</label>
       <label class="check"><input type="checkbox" name="na" ${d.na ? "checked" : ""} ${ro ? "disabled" : ""}> Δεν απαιτείται</label>
       ${r.exp ? `<label class="row small">Λήξη <input type="date" name="exp" value="${esc(d.expiry || "")}" style="width:auto" ${ro ? "disabled" : ""}></label>` : ""}
       ${(d.files || []).length ? `<span class="small faint">📎 ${(d.files || []).length} αρχεία (στο PC)</span>` : ""}</div>`}</div>`; }).join("")}</div>
   <div class="acts"><button class="btn" onclick="closeModal()">${ro ? "Κλείσιμο" : "Άκυρο"}</button>${ro ? "" : `<button class="btn primary" id="ok">💾 Αποθήκευση</button>`}</div>`, b => {
    const ok = $("#ok", b); if (!ok) return;
    ok.onclick = () => {
      it.docs = it.docs || {};
      $$("[data-r]", b).forEach(c => {
        const n = c.dataset.r; if (!$('[name="ok"]', c)) return; const d = it.docs[n] = it.docs[n] || {};
        const okv = $('[name="ok"]', c).checked, na = $('[name="na"]', c).checked, ex = $('[name="exp"]', c);
        if (okv) d.ok = true; else delete d.ok; if (na) d.na = true; else delete d.na; if (ex) { if (ex.value) d.expiry = ex.value; else delete d.expiry; }
        if (!Object.keys(d).length) delete it.docs[n];
      });
      closeModal(); commit("🦺 Αποθηκεύτηκε");
    };
  });
}

/* ───────────────────────── 📦 Logistics (In-Out) – ίδια δεδομένα με PC / κινητό (p.lg_items, p.lg_moves) */
const LG_TYPES = { in: "📥 Παραλαβή", out: "📤 Ανάλωση / έξοδος", checkout: "🔧 Χρέωση σε άτομο", return: "↩ Επιστροφή", gate_in: "🚚 Είσοδος πύλης", gate_out: "🚚 Έξοδος πύλης" };
const LG_KINDS = { material: "🧱 Υλικό", tool: "🔧 Εργαλείο", vehicle: "🚚 Όχημα" };
const lgNum = v => { const n = +v || 0; return Number.isInteger(n) ? String(n) : n.toFixed(2).replace(/\.?0+$/, ""); };
function lgFind(p, raw) {
  let c = String(raw || "").trim(); if (/^slg:/i.test(c)) c = c.slice(4); if (!c) return null;
  const items = p.lg_items || []; const f = c.replace(/\s/g, "").toUpperCase();
  return items.find(x => x.id === c) || items.find(x => x.code && String(x.code).replace(/\s/g, "").toUpperCase() === f) || null;
}
const lgSorted = p => (p.lg_moves || []).slice().sort((a, b) => (a.date + a.time).localeCompare(b.date + b.time) || (a._u || 0) - (b._u || 0));
function lgStock(p) { const s = {}; for (const m of p.lg_moves || []) { if (!m.item) continue; const q = +m.qty || 0; if (m.type === "in") s[m.item] = (s[m.item] || 0) + q; else if (m.type === "out") s[m.item] = (s[m.item] || 0) - q; } return s; }
function lgHolders(p) {
  const out = {};
  for (const m of lgSorted(p)) {
    if (!m.item) continue; const L = out[m.item] = out[m.item] || []; const q = +m.qty || 1;
    if (m.type === "checkout") L.push([m.who || "", m.date, q]);
    else if (m.type === "return") { const h = L.find(h => !m.who || fold(h[0]) === fold(m.who)) || L[0]; if (h) h[2] -= q; out[m.item] = L.filter(h => h[2] > 1e-9); }
  }
  return out;
}
function lgGate(p) { const o = new Map(); for (const m of lgSorted(p)) { if (!["gate_in", "gate_out"].includes(m.type) || m.date !== today()) continue; const k = (m.plate || m.item || "").replace(/\s/g, "").toUpperCase(); if (!k) continue; if (m.type === "gate_in") o.set(k, m); else o.delete(k); } return [...o.values()]; }
const lgItemName = (p, m) => ((p.lg_items || []).find(x => x.id === m.item) || {}).name || m.plate || "—";

VIEWS.lg = {
  html(p) {
    const st = lgStock(p), hold = lgHolders(p), items = p.lg_items || [], ed = can("diary");
    const low = items.filter(x => x.min !== "" && x.min != null && (st[x.id] || 0) < +x.min);
    const nHeld = Object.values(hold).reduce((a, L) => a + L.length, 0), gate = lgGate(p);
    const q = fold(S.lgq || "");
    const rows = items.filter(x => !q || fold([x.name, x.code, x.sub, ...(hold[x.id] || []).map(h => h[0])].join(" ")).includes(q))
      .sort((a, b) => fold(a.name).localeCompare(fold(b.name)));
    const mv = lgSorted(p).reverse().filter(m => !q || fold([lgItemName(p, m), m.who, m.doc, m.sub, m.plate].join(" ")).includes(q)).slice(0, 80);
    const btn = (t, cls) => `<button class="btn ${cls || ""}" data-mv="${t}">${LG_TYPES[t].replace(" σε άτομο", "").replace(" / έξοδος", "")}</button>`;
    return `<div class="row between"><h1>📦 Logistics (In-Out)</h1>${ed ? `<div class="row">${"BarcodeDetector" in window ? `<button class="btn primary" id="lgScan">📷 Σκανάρισμα</button>` : ""}${btn("in", "primary")}${btn("out")}${btn("checkout")}${btn("return")}${btn("gate_in")}${btn("gate_out")}</div>` : ""}</div>
     <div class="row small" style="margin:6px 0 10px">📥 Σήμερα: <b>${(p.lg_moves || []).filter(m => m.type === "in" && m.date === today()).length}</b> παραλαβές
       ${nHeld ? ` · 🔧 <b>${nHeld}</b> εργαλεία χρεωμένα` : ""}${gate.length ? ` · 🚚 μέσα: <b>${esc(gate.map(g => g.plate || lgItemName(p, g)).join(", "))}</b>` : ""}
       ${low.length ? ` · <span class="chip bad">⚠ χαμηλό: ${esc(low.slice(0, 5).map(x => x.name).join(", "))}</span>` : ""}</div>
     <input id="lgq" placeholder="🔍 Αναζήτηση ή barcode…" value="${esc(S.lgq || "")}" style="margin-bottom:10px">
     <div class="grid cols-2"><div class="card"><h2>📦 Απόθεμα & εργαλεία</h2>${rows.length ? `<div class="tbl-wrap"><table class="tbl"><tr><th>Είδος</th><th style="text-align:right">Απόθεμα</th><th>Χρεωμένα</th></tr>
       ${rows.map(x => { const s = st[x.id] || 0, lw = x.min !== "" && x.min != null && s < +x.min;
         return `<tr data-it="${x.id}" style="cursor:pointer"><td>${LG_KINDS[x.kind || "material"].slice(0, 2)} <b>${esc(x.name)}</b><div class="small faint">${esc([x.code, x.sub].filter(Boolean).join(" · "))}</div></td>
         <td style="text-align:right;${lw ? "color:var(--bad);font-weight:700" : ""}">${x.kind === "vehicle" ? "" : lgNum(s) + " " + esc(x.unit || "")}</td><td class="small">${esc((hold[x.id] || []).map(h => h[0] + (h[2] !== 1 ? " (" + lgNum(h[2]) + ")" : "")).join(", "))}</td></tr>`; }).join("")}</table></div>`
       : `<div class="empty">Δεν υπάρχουν είδη. ${ed ? "Πάτα «📥 Παραλαβή» – το είδος φτιάχνεται μόνο του." : ""}</div>`}</div>
     <div class="card"><h2>🔁 Κινήσεις</h2>${mv.length ? `<div class="tbl-wrap"><table class="tbl">${mv.map(m => `<tr data-m="${m.id}"><td class="small">${esc(m.date.slice(8, 10) + "/" + m.date.slice(5, 7))}<br><span class="faint">${esc(m.time || "")}</span></td>
       <td><b>${esc(LG_TYPES[m.type] || m.type)}</b><div>${esc(lgItemName(p, m))}${["gate_in", "gate_out"].includes(m.type) ? "" : " · " + lgNum(m.qty)}</div>
       <div class="small faint">${esc([m.who && "👷 " + m.who, m.sub, m.doc && "📄 " + m.doc, m.plate && m.plate !== lgItemName(p, m) ? "🚚 " + m.plate : "", (m.photos || []).length ? "📷 " + m.photos.length : "", m.by && "✍ " + m.by].filter(Boolean).join(" · "))}</div></td>
       ${ed ? `<td><button class="btn small" data-del="${m.id}" title="Διαγραφή">🗑</button></td>` : ""}</tr>`).join("")}</table></div>` : `<div class="empty">Δεν υπάρχουν κινήσεις.</div>`}</div></div>`;
  },
  bind(p, v) {
    const qi = $("#lgq", v); qi.oninput = () => { S.lgq = qi.value; const pos = qi.selectionStart; render(); const n = $("#lgq"); n.focus(); n.setSelectionRange(pos, pos); };
    qi.onkeydown = e => { if (e.key === "Enter" && qi.value.trim() && can("diary")) { const it = lgFind(p, qi.value); S.lgq = ""; lgMoveDlg(p, it ? (it.kind === "tool" ? "checkout" : it.kind === "vehicle" ? "gate_in" : "in") : "in", it, it ? "" : qi.value.trim()); } };
    $$("[data-mv]", v).forEach(b => b.onclick = () => lgMoveDlg(p, b.dataset.mv));
    $$("[data-it]", v).forEach(r => r.onclick = () => { if (!can("diary")) return; const it = (p.lg_items || []).find(x => x.id === r.dataset.it); lgMoveDlg(p, it.kind === "tool" ? ((lgHolders(p)[it.id] || []).length ? "return" : "checkout") : it.kind === "vehicle" ? "gate_in" : "in", it); });
    $$("[data-del]", v).forEach(b => b.onclick = async () => { if (!await ask("🗑 Διαγραφή κίνησης", "Να σβηστεί η κίνηση;", "🗑 Διαγραφή", "Άκυρο", true)) return; p.lg_moves = (p.lg_moves || []).filter(m => m.id !== b.dataset.del); commit("🗑 Η κίνηση σβήστηκε"); });
    const sc = $("#lgScan", v); if (sc) sc.onclick = () => lgScanCam(raw => { const it = lgFind(p, raw); lgMoveDlg(p, it ? (it.kind === "tool" ? ((lgHolders(p)[it.id] || []).length ? "return" : "checkout") : it.kind === "vehicle" ? "gate_in" : "in") : "in", it, it ? "" : raw); });
  }
};

/** 📷 Σκανάρισμα με την κάμερα του browser (BarcodeDetector – Chrome / Android). */
async function lgScanCam(done) {
  let stream;
  try { stream = await navigator.mediaDevices.getUserMedia({ video: { facingMode: "environment" } }); }
  catch (e) { toast("✖ Η κάμερα δεν άνοιξε"); return; }
  modal(`<h2>📷 Σκανάρισμα barcode / QR</h2><video id="lgv" autoplay playsinline muted style="width:100%;border-radius:10px;background:#000"></video>
    <div class="acts"><button class="btn" id="lgx">Άκυρο</button></div>`, async b => {
    const vd = $("#lgv", b); vd.srcObject = stream; let on = true;
    const stop = () => { on = false; stream.getTracks().forEach(t => t.stop()); };
    $("#lgx", b).onclick = () => { stop(); closeModal(); };
    let det; try { det = new BarcodeDetector(); } catch (e) { stop(); closeModal(); toast("✖ Ο browser δεν υποστηρίζει σκανάρισμα"); return; }
    const tick = async () => {
      if (!on || $("#modal").hidden) { stop(); return; }
      try { const r = await det.detect(vd); if (r.length && r[0].rawValue) { stop(); closeModal(); done(r[0].rawValue.trim()); return; } } catch (e) {}
      setTimeout(tick, 250);
    };
    tick();
  });
}

function lgMoveDlg(p, type, item, code) {
  const items = (p.lg_items || []).slice().sort((a, b) => fold(a.name).localeCompare(fold(b.name)));
  const subs = [...new Set([...(p.subs || []).map(s => s.name), ...(p.lg_moves || []).map(m => m.sub), ...items.map(x => x.sub)].filter(Boolean))];
  const ppl = [...new Set([...(p.subs || []).flatMap(s => (s.people || []).map(x => x.name)), ...(p.lg_moves || []).map(m => m.who)].filter(Boolean))];
  modal(`<h2>📦 Κίνηση</h2><div class="form">
    ${fld("Κίνηση", `<select name="type">${Object.entries(LG_TYPES).map(([k, l]) => opt(k, l, k === type)).join("")}</select>`)}
    ${fld("Είδος", `<select name="item"><option value="">—</option>${items.map(x => opt(x.id, LG_KINDS[x.kind || "material"].slice(0, 2) + " " + x.name + (x.code ? "  [" + x.code + "]" : ""), item && x.id === item.id)).join("")}<option value="__new"${code || (!item && !items.length) ? " selected" : ""}>➕ Νέο είδος…</option></select>`, true)}
    <div id="lgNew" class="form full" style="display:none">${fld("Όνομα νέου είδους", inp("nname", ""))}${fld("Μονάδα", inp("nunit", type === "checkout" ? "τεμ." : ""))}${fld("Κωδικός / barcode", inp("ncode", code || ""))}
      ${fld("Τύπος", `<select name="nkind">${Object.entries(LG_KINDS).map(([k, l]) => opt(k, l, k === (type === "checkout" || type === "return" ? "tool" : type.startsWith("gate") ? "vehicle" : "material"))).join("")}</select>`)}</div>
    ${fld("Ποσότητα", inp("qty", type === "checkout" || type === "return" ? "1" : "", "text", 'inputmode="decimal"'))}
    ${fld("Άτομο", inp("who", "", "text", 'list="lgppl"') + `<datalist id="lgppl">${ppl.map(n => `<option value="${esc(n)}">`).join("")}</datalist>`)}
    ${fld("Προμηθευτής / μεταφορέας", inp("sub", (item && item.sub) || "", "text", 'list="lgsubs"') + `<datalist id="lgsubs">${subs.map(n => `<option value="${esc(n)}">`).join("")}</datalist>`)}
    ${fld("📄 Αρ. δελτίου αποστολής", inp("doc", ""))}${fld("Πινακίδα", inp("plate", ""))}
    ${fld("Σημειώσεις", inp("notes", ""), true)}
    ${fld("📷 Φωτογραφίες (δελτίο, φορτίο, πινακίδα)", `<input type="file" name="ph" accept="image/*" capture="environment" multiple>`, true)}
    </div><div id="lgErr" class="small" style="color:var(--bad)"></div>
    <div class="acts"><button class="btn" onclick="closeModal()">Άκυρο</button><button class="btn primary" id="ok">✔ Καταχώριση</button></div>`, b => {
    const g = n => $(`[name="${n}"]`, b);
    const upd = () => { const t = g("type").value, gt = t.startsWith("gate"); $("#lgNew", b).style.display = g("item").value === "__new" ? "" : "none";
      g("qty").closest(".field").style.display = gt ? "none" : ""; g("plate").closest(".field").style.display = gt ? "" : "none";
      g("who").closest(".field").style.display = ["checkout", "return", "out"].includes(t) ? "" : "none";
      ["sub", "doc"].forEach(n => g(n).closest(".field").style.display = ["checkout", "return"].includes(t) ? "none" : ""); };
    g("type").onchange = upd; g("item").onchange = upd; upd();
    $("#ok", b).onclick = async () => {
      const t = g("type").value, gt = t.startsWith("gate"), err = m => { $("#lgErr", b).textContent = m; };
      let it = null;
      if (g("item").value === "__new") {
        const nm = g("nname").value.trim().replace(/\s+/g, " ");
        if (nm) {
          const cd = g("ncode").value.trim(); if (cd && lgFind(p, cd)) return err("Ο κωδικός υπάρχει ήδη");
          it = { id: newId(), name: nm, kind: g("nkind").value, unit: g("nunit").value.trim(), code: cd, min: "", sub: g("sub").value.trim(), notes: "", by: myName() };
        } else if (!gt) return err("Γράψε όνομα για το νέο είδος");
      } else if (g("item").value) it = items.find(x => x.id === g("item").value);
      if (!it && !gt) return err("Διάλεξε είδος");
      const qty = parseFloat(String(g("qty").value).replace(",", ".")) || (["checkout", "return"].includes(t) ? 1 : 0);
      if (!gt && !(qty > 0)) return err("Γράψε ποσότητα");
      if (t === "checkout" && !g("who").value.trim()) return err("Σε ποιον χρεώνεται;");
      if (gt && !it && !g("plate").value.trim()) return err("Γράψε πινακίδα");
      const photos = [];
      for (const f of g("ph").files || []) {
        try { const blob = await shrink(f); const path = `photos/${p.id}/lg_${newId()}.jpg`; await pdbPut({ id: newId(), path, project: p.id, blob, t: Date.now() }); photos.push(path); }
        catch (e) { toast("✖ Μία φωτογραφία δεν διαβάστηκε"); }
      }
      if (it && !(p.lg_items || []).includes(it)) (p.lg_items = p.lg_items || []).push(it);
      const d = new Date();
      (p.lg_moves = p.lg_moves || []).push({ id: newId(), type: t, date: today(), time: String(d.getHours()).padStart(2, "0") + ":" + String(d.getMinutes()).padStart(2, "0"),
        item: it ? it.id : "", qty: gt ? 0 : qty, who: g("who").value.trim(), sub: g("sub").value.trim(), doc: g("doc").value.trim(),
        plate: g("plate").value.trim().toUpperCase(), notes: g("notes").value.trim(), photos, by: myName() });
      closeModal(); commit(`${LG_TYPES[t]}: ${it ? it.name : g("plate").value.trim().toUpperCase()}`);
      if (photos.length) flushPhotos(true);
    };
  });
}

/* ───────────────────────── 🧩 Modules (ανά έργο ∩ ό,τι επιτρέπει ο Admin στον χρήστη) */
const MOD_DEF = { plan: true, hs: true, logistics: true, punch: false };
function modOn(k, p) {
  p = p || P(); if (!p) return false;
  const m = p.modules || {}; const on = k in m ? !!m[k] : !!MOD_DEF[k];
  const mine = S.me && Array.isArray(S.me.mods) ? S.me.mods.includes(k) : true;
  return on && mine;
}
const NAV_MOD = { hs: "hs", lg: "logistics", punch: "punch" };

/* ───────────────────────── 📌 Εκκρεμότητες (punch list) */
const PN_ST = { open: "🔴 Ανοιχτή", done: "🟠 Έγινε – για έλεγχο", ok: "🟢 Κλειστή" };
VIEWS.punch = {
  html(p) {
    const ed = can("diary"), td = today(), f = S.pnf || "act", q = fold(S.pnq || "");
    const units = Object.fromEntries((p.units || []).map(u => [u.id, u.name]));
    const all = (p.punch || []).slice().sort((a, b) => (b.no || 0) - (a.no || 0));
    const late = x => x.status !== "ok" && x.due && x.due < td;
    const list = all.filter(x => (f === "act" ? x.status !== "ok" : f === "late" ? late(x) : f === "all" ? true : x.status === f) &&
      (!q || fold([x.no, x.title, x.sub, x.notes, units[x.unit]].join(" ")).includes(q)));
    const n = k => all.filter(x => k === "act" ? x.status !== "ok" : k === "late" ? late(x) : k === "all" ? true : x.status === k).length;
    return `<div class="row between"><h1>📌 Εκκρεμότητες</h1>${ed ? `<button class="btn primary" id="pnNew">➕ Νέα</button>` : ""}</div>
      <div class="row" style="margin:8px 0">${[["act", "🔴🟠 Ενεργές"], ["open", "🔴 Ανοιχτές"], ["done", "🟠 Για έλεγχο"], ["ok", "🟢 Κλειστές"], ["late", "⏰ Εκπρόθεσμες"], ["all", "Όλες"]]
        .map(([k, l]) => `<button class="btn small ${f === k ? "primary" : ""}" data-pnf="${k}">${l} ${n(k)}</button>`).join("")}</div>
      <input id="pnq" placeholder="🔍 Αναζήτηση…" value="${esc(S.pnq || "")}" style="margin-bottom:10px;max-width:420px">
      <div class="card">${list.length ? `<div class="tbl-wrap"><table class="tbl"><tr><th>#</th><th>Εκκρεμότητα</th><th>Θέση</th><th>Υπεύθυνος</th><th>Προθεσμία</th><th>Κατάσταση</th>${ed ? "<th></th>" : ""}</tr>
        ${list.map(x => `<tr><td><b>${x.no}</b></td><td>${x.prio === "high" ? "❗ " : ""}<b>${esc(x.title)}</b>${x.notes ? `<div class="small faint">${esc(x.notes)}</div>` : ""}
          <div class="small faint">${(x.photos || []).length || (x.photos_done || []).length ? `📷 ${(x.photos || []).length}/${(x.photos_done || []).length}` : ""}</div></td>
          <td class="small">${esc(units[x.unit] || "")}</td><td>${esc(x.sub || "")}</td>
          <td class="small" style="${late(x) ? "color:var(--bad);font-weight:700" : ""}">${x.due ? (late(x) ? "⏰ " : "") + esc(x.due.slice(8, 10) + "/" + x.due.slice(5, 7)) : ""}</td>
          <td class="small">${esc(PN_ST[x.status] || "")}</td>
          ${ed ? `<td class="row">${x.status === "open" ? `<button class="btn small" data-pns="done" data-id="${x.id}">🟠 Έγινε</button>` : ""}
            ${x.status === "done" ? `<button class="btn small" data-pns="ok" data-id="${x.id}">🟢 Κλείσιμο</button><button class="btn small" data-pns="open" data-id="${x.id}">↩</button>` : ""}
            ${x.status === "ok" ? `<button class="btn small" data-pns="open" data-id="${x.id}">↩</button>` : ""}</td>` : ""}</tr>`).join("")}</table></div>`
        : `<div class="empty">Καμία εκκρεμότητα εδώ.${ed ? " Πάτα «➕ Νέα»." : ""} Σημεία στην κάτοψη βάζεις από το κινητό ή το PC.</div>`}</div>`;
  },
  bind(p, v) {
    $$("[data-pnf]", v).forEach(b => b.onclick = () => { S.pnf = b.dataset.pnf; render(); });
    const qi = $("#pnq", v); qi.oninput = () => { S.pnq = qi.value; const pos = qi.selectionStart; render(); const n = $("#pnq"); n.focus(); n.setSelectionRange(pos, pos); };
    $$("[data-pns]", v).forEach(b => b.onclick = async () => {
      const x = (p.punch || []).find(e => e.id === b.dataset.id); if (!x) return;
      const st = b.dataset.pns, who = (S.me || {}).name || "", d = today();
      x.status = st; (x.hist = x.hist || []).push([d, who, st, ""]);
      if (st === "done") { x.done_by = who; x.done_date = d; } if (st === "ok") { x.ok_by = who; x.ok_date = d; }
      commit(`${PN_ST[st]} · #${x.no}`);
    });
    const nb = $("#pnNew", v); if (nb) nb.onclick = () => {
      const subs = [...new Set([...(p.subs || []).map(s => s.name), ...(p.punch || []).map(x => x.sub)].filter(Boolean))];
      modal(`<h2>📌 Νέα εκκρεμότητα</h2><div class="form">${fld("Τι πρέπει να γίνει *", inp("title", ""), true)}
        ${fld("Υπεύθυνος / υπεργολάβος", inp("sub", "", "text", 'list="pnsubs"') + `<datalist id="pnsubs">${subs.map(n => `<option value="${esc(n)}">`).join("")}</datalist>`)}
        ${fld("Προθεσμία", inp("due", "", "date"))}
        ${fld("Θέση / ζώνη", `<select name="unit"><option value="">—</option>${(p.units || []).map(u => opt(u.id, u.name)).join("")}</select>`)}
        ${fld("Προτεραιότητα", `<select name="prio">${opt("normal", "Κανονική", true)}${opt("high", "❗ Υψηλή")}</select>`)}
        ${fld("Σημειώσεις", inp("notes", ""), true)}
        ${fld("📷 Φωτογραφίες", `<input type="file" name="ph" accept="image/*" capture="environment" multiple>`, true)}</div>
        <div class="acts"><button class="btn" onclick="closeModal()">Άκυρο</button><button class="btn primary" id="ok">✔ Καταχώριση</button></div>`, b => {
        $("#ok", b).onclick = async () => {
          const g = n => $(`[name="${n}"]`, b), title = g("title").value.trim().replace(/\s+/g, " ");
          if (!title) { toast("Γράψε τι πρέπει να γίνει"); return; }
          const photos = [];
          for (const f of g("ph").files || []) {
            try { const blob = await shrink(f); const path = `photos/${p.id}/pn_${newId()}.jpg`; await pdbPut({ id: newId(), path, project: p.id, blob, t: Date.now() }); photos.push(path); } catch (e) {}
          }
          const who = myName(), no = Math.max(0, ...(p.punch || []).map(x => +x.no || 0)) + 1;
          (p.punch = p.punch || []).push({ id: newId(), no, title, unit: g("unit").value, sub: g("sub").value.trim(), due: g("due").value,
            prio: g("prio").value, status: "open", notes: g("notes").value.trim(), photos, photos_done: [], by: who, created: today(), hist: [[today(), who, "open", ""]] });
          closeModal(); commit(`📌 #${no} ${title}`); if (photos.length) flushPhotos(true);
        };
      });
    };
  }
};

/* ───────────────────────── 🏗 Έργο */
VIEWS.project = {
  html(p) {
    const r = (l, v) => `<tr><th style="width:38%">${l}</th><td>${esc(v || "—")}</td></tr>`;
    return `<div class="row between"><h1>🏗 Στοιχεία έργου</h1><div class="row">${can("plan") ? `<button class="btn primary" id="edP">✏ Επεξεργασία</button>` : ""}<button class="btn" id="wx">🌤 Ανανέωση καιρού</button></div></div>
     <div class="grid cols-2"><div class="card"><div class="tbl-wrap"><table class="tbl">${r("Όνομα", p.name)}${r("Κωδικός εργοταξίου", p.site_code)}${r("Περιοχή", p.location)}${r("Πελάτης", p.client)}${r("Ανάδοχος", p.contractor)}${r("Υπεύθυνος (Site Manager)", p.manager)}${r("Ημέρες εργασίας", DAY_MODES[+p.day_mode || 0])}${r("Συντεταγμένες", p.lat && p.lon ? p.lat + ", " + p.lon : "")}</table></div></div>
     <div class="card"><h2>✍ Υπογραφές ημερολογίου</h2><div class="tbl-wrap"><table class="tbl">
      ${r("Αριστερά", { client: "Πελάτης", admie: "ΑΔΜΗΕ", both: "Δύο φύλλα: Πελάτης + ΑΔΜΗΕ (μόνο civil)" }[p.sig_left || "client"])}
      ${r("Πελάτης", [p.sig.left.name, p.sig.left.role].filter(Boolean).join(" – "))}${r("ΑΔΜΗΕ", [p.sig.admie.company, p.sig.admie.name, p.sig.admie.role].filter(Boolean).join(" – "))}
      ${r("Ανάδοχος (δεξιά)", [p.sig.right.name, p.sig.right.role].filter(Boolean).join(" – "))}</table></div>
      <p class="faint small">Οι εικόνες υπογραφών/λογότυπα μπαίνουν από το πρόγραμμα PC.</p></div></div>
     ${can("plan") ? `<div class="card" style="margin-top:14px"><h2>⚠ Ζώνη κινδύνου</h2><div class="row"><button class="btn" id="dup">📄 Αντίγραφο έργου</button><button class="btn danger" id="delP">🗑 Διαγραφή έργου</button></div></div>` : ""}`;
  },
  bind(p, v) {
    const e = $("#edP", v); if (e) e.onclick = () => editProject(p); $("#wx", v).onclick = () => fetchWeather(p);
    const d = $("#delP", v); if (d) d.onclick = async () => {
      if (!await ask("🗑 Διαγραφή έργου", `Θα διαγραφεί <b>οριστικά</b> το «${esc(p.name)}» με όλες τις εργασίες και το ημερολόγιό του${isServer() ? " – και από τον server για όλους" : ""}.`, "🗑 Ναι, διαγραφή", "Άκυρο", true)) return;
      S.data.projects = S.data.projects.filter(x => x.id !== p.id); S.pid = (S.data.projects[0] || {}).id || null; S.cfg.pid = S.pid; commit("🗑 Το έργο διαγράφηκε"); go("today");
    };
    const u = $("#dup", v); if (u) u.onclick = () => {
      const n = clone(p); const map = {}; n.id = newId(); n.name = p.name + " (αντίγραφο)"; delete n._u;
      n.units.forEach(x => { map[x.id] = newId(); x.id = map[x.id]; delete x._u; });
      n.tasks.forEach(t => { const o = t.id; t.id = newId(); map[o] = t.id; t.unit = map[t.unit] || t.unit; delete t._u; t.start = t.end = ""; t.progress = 0; t.photos = []; });
      n.tasks.forEach(t => t.deps = (t.deps || []).map(i => map[i]).filter(Boolean)); n.log = []; n.stop_days = []; n.weather = {};
      S.data.projects.push(n); S.pid = n.id; S.cfg.pid = n.id; commit("📄 Φτιάχτηκε αντίγραφο (χωρίς ημερολόγιο)");
    };
  }
};
function editProject(p) {
  const isNew = !p; p = p ? clone(p) : newProject(""); migrateProject(p);
  modal(`<h2>${isNew ? "➕ Νέο έργο" : "✏ Στοιχεία έργου"}</h2>
   <div class="form">${fld("Όνομα έργου *", inp("name", p.name, "text", 'placeholder="π.χ. BESS Αμύνταιο II"'))}${fld("Κωδικός εργοταξίου", inp("site_code", p.site_code, "text", 'placeholder="π.χ. 7087 UE ROD/LAK"'))}
    ${fld("📍 Περιοχή (για τον καιρό)", inp("location", p.location, "text", 'placeholder="π.χ. Αμύνταιο"'))}${fld("Ημέρες εργασίας", `<select name="day_mode">${DAY_MODES.map((m, i) => opt(i, m, i === +p.day_mode)).join("")}</select>`)}
    ${fld("Πελάτης", inp("client", p.client))}${fld("Ανάδοχος", inp("contractor", p.contractor))}${fld("Site Manager", inp("manager", p.manager))}${fld("Ώρες εργασίας / ημέρα", inp("work_hours", p.work_hours || 8, "number", 'step="any" min="1" max="24"'))}
    ${fld("Γεωγρ. πλάτος (lat)", inp("lat", p.lat, "text", 'inputmode="decimal"'))}${fld("Γεωγρ. μήκος (lon)", inp("lon", p.lon, "text", 'inputmode="decimal"'))}
    <div class="full"><button class="btn small" id="gps" type="button">📍 Θέση από το κινητό (GPS)</button></div>
    <h3 class="full" style="margin-top:8px">✍ Υπογραφές ημερολογίου (πελάτης αριστερά – ανάδοχος δεξιά)</h3>
    ${fld("Αριστερά υπογράφει", `<select name="sig_left">${opt("client", "Πελάτης", p.sig_left === "client")}${opt("admie", "ΑΔΜΗΕ", p.sig_left === "admie")}${opt("both", "Και οι δύο (2 φύλλα)", p.sig_left === "both")}</select>`, true)}
    ${fld("Πελάτης – όνομα", inp("sl_name", p.sig.left.name))}${fld("Πελάτης – ιδιότητα", inp("sl_role", p.sig.left.role))}
    ${fld("ΑΔΜΗΕ – εταιρεία", inp("sa_co", p.sig.admie.company))}${fld("ΑΔΜΗΕ – όνομα", inp("sa_name", p.sig.admie.name))}${fld("ΑΔΜΗΕ – ιδιότητα", inp("sa_role", p.sig.admie.role))}
    ${fld("Ανάδοχος – όνομα", inp("sr_name", p.sig.right.name))}${fld("Ανάδοχος – ιδιότητα", inp("sr_role", p.sig.right.role))}
    ${fld("Σημειώσεις", `<textarea name="notes">${esc(p.notes)}</textarea>`, true)}</div>
   <div class="acts"><button class="btn" onclick="closeModal()">Άκυρο</button><button class="btn primary" id="ok">💾 ${isNew ? "Δημιουργία" : "Αποθήκευση"}</button></div>`, b => {
    $("#gps", b).onclick = () => { if (!navigator.geolocation) return toast("Χωρίς GPS"); navigator.geolocation.getCurrentPosition(pos => { $('[name="lat"]', b).value = pos.coords.latitude.toFixed(5); $('[name="lon"]', b).value = pos.coords.longitude.toFixed(5); toast("📍 OK"); }, () => toast("⚠ Δεν δόθηκε άδεια θέσης"), { enableHighAccuracy: true, timeout: 15000 }); };
    $("#ok", b).onclick = () => {
      const name = fv(b, "name"); if (!name) return toast("✍ Γράψε όνομα έργου");
      const locCh = fv(b, "location") !== p.location;
      Object.assign(p, { name, site_code: fv(b, "site_code"), location: fv(b, "location"), day_mode: +fv(b, "day_mode"), client: fv(b, "client"), contractor: fv(b, "contractor"),
        manager: fv(b, "manager"), work_hours: num(fv(b, "work_hours"), 8), lat: fv(b, "lat").replace(",", "."), lon: fv(b, "lon").replace(",", "."), sig_left: fv(b, "sig_left"), notes: fv(b, "notes") });
      if (locCh && !fv(b, "lat")) { p.lat = ""; p.lon = ""; }
      Object.assign(p.sig.left, { name: fv(b, "sl_name"), role: fv(b, "sl_role") }); Object.assign(p.sig.right, { name: fv(b, "sr_name"), role: fv(b, "sr_role") });
      Object.assign(p.sig.admie, { company: fv(b, "sa_co"), name: fv(b, "sa_name"), role: fv(b, "sa_role") });
      if (isNew) { S.data.projects.push(p); } else { const i = S.data.projects.findIndex(x => x.id === p.id); S.data.projects[i] = Object.assign(S.data.projects[i], p); }
      S.pid = p.id; S.cfg.pid = p.id; closeModal(); commit(isNew ? "🏗 Το έργο δημιουργήθηκε" : "💾 Αποθηκεύτηκε");
      fetchWeather(P(), true); if (isNew) go("tasks");
    };
  });
}

/* ───────────────────────── 🖨 Εκτυπώσεις */
function printHtml(html) { $("#print").innerHTML = html; setTimeout(() => window.print(), 60); }
function dailySheet(p, d, who) {
  const c = new Calc(p); const civil = who === "admie";
  const logs = (p.log || []).filter(e => e.date === d && c.byId[e.task] && (!civil || isCivil(p, c.byId[e.task])));
  const L = who === "admie" ? { t: [p.sig.admie.company || "ΑΔΜΗΕ", p.sig.admie.role].filter(Boolean).join(" – "), n: p.sig.admie.name } : { t: p.sig.left.role || "Για τον Πελάτη" + (p.client ? " (" + p.client + ")" : ""), n: p.sig.left.name };
  const R = { t: p.sig.right.role || "Για τον Ανάδοχο" + (p.contractor ? " (" + p.contractor + ")" : ""), n: p.sig.right.name || p.manager };
  const crew = {}; logs.forEach(e => crewLines(e).forEach(l => { const k = (l.sub || "—") + "|" + (l.trade || "—"); crew[k] = (crew[k] || 0) + (+l.n || 0); }));
  const mach = {}; logs.forEach(e => parseMachines(e.machines).forEach(([n, q]) => mach[n] = Math.max(mach[n] || 0, q)));
  const stop = (p.stop_days || []).find(s => s.date === d);
  return `<div class="sheet-doc page"><div class="hdr"><div style="text-align:left"><b>${esc(p.contractor || "")}</b></div><div><div style="font-size:15pt;font-weight:700">ΗΜΕΡΟΛΟΓΙΟ ΕΡΓΟΥ${civil ? " – ΕΡΓΑΣΙΕΣ CIVIL" : ""}</div><div>${esc(p.name)}${p.site_code ? " · " + esc(p.site_code) : ""}</div></div><div style="text-align:right"><b>${esc(civil ? p.sig.admie.company || "ΑΔΜΗΕ" : p.client || "")}</b></div></div>
   <table><tr><th>Ημερομηνία</th><td>${WD[pdate(d).getDay()]} ${fmtD(d)}</td><th>Καιρός</th><td>${esc(wxLine(p, d).replace(/^\S+\s/, "")) || "—"}</td></tr>
    <tr><th>Θέση</th><td>${esc(p.location || "")}</td><th>Site Manager</th><td>${esc(p.manager || "")}</td></tr>${stop ? `<tr><th>Διακοπή</th><td colspan="3">⛔ ${esc(stop.reason || "")}</td></tr>` : ""}</table>
   <h3>Εργασίες ημέρας</h3><table><tr><th>#</th><th>Θέση / Ζώνη</th><th>Εργασία</th><th>Ποσότητα</th><th>Πρόοδος</th><th>Παρατηρήσεις</th></tr>
    ${logs.length ? logs.map((e, i) => { const t = c.byId[e.task]; return `<tr><td>${i + 1}</td><td>${esc(c.unitName[t.unit] || "")}</td><td>${esc(t.name)}</td><td>${num(e.qty) ? fmtN(num(e.qty)) + " " + esc(t.uom || "") : ""}</td><td>${c.progress(t)}%</td><td>${esc(e.notes || "")}</td></tr>`; }).join("") : `<tr><td colspan="6">— Καμία εργασία —</td></tr>`}</table>
   <h3>Προσωπικό</h3><table><tr><th>Εργολάβος</th><th>Ειδικότητα</th><th>Άτομα</th></tr>${Object.keys(crew).length ? Object.entries(crew).map(([k, n]) => { const [a, b] = k.split("|"); return `<tr><td>${esc(a)}</td><td>${esc(b)}</td><td>${n}</td></tr>`; }).join("") + `<tr><th colspan="2">Σύνολο</th><th>${Object.values(crew).reduce((a, b) => a + b, 0)}</th></tr>` : `<tr><td colspan="3">—</td></tr>`}</table>
   <h3>Μηχανήματα</h3><table><tr><th>Μηχάνημα</th><th>Τεμ.</th></tr>${Object.keys(mach).length ? Object.entries(mach).map(([k, n]) => `<tr><td>${esc(k)}</td><td>${n}</td></tr>`).join("") : `<tr><td colspan="2">—</td></tr>`}</table>
   <div class="sig"><div><b>${esc(L.t)}</b><br>${esc(L.n || "")}</div><div><b>${esc(R.t)}</b><br>${esc(R.n || "")}</div></div>
   <div style="margin-top:8mm;font-size:8pt;color:#666;text-align:center">SiteLeader web · Nikolaos K. Paridis (aka nikkpap) · ALU DEV TEAM</div></div>`;
}
function printDaily(p, d) {
  const runs = p.sig_left === "both" ? ["client", "admie"] : [p.sig_left || "client"];
  printHtml(runs.map(w => dailySheet(p, d, w)).join(""));
}
function printProgress(p) {
  const c = new Calc(p);
  printHtml(`<div class="sheet-doc"><h2>ΑΝΑΦΟΡΑ ΠΡΟΟΔΟΥ – ${esc(p.name)}${p.site_code ? " · " + esc(p.site_code) : ""}</h2><div>${fmtD(today())} · Συνολική πρόοδος <b>${fmtN(c.overall())}%</b>${c.plannedOverall() != null ? ` · Πρόγραμμα ${fmtN(c.plannedOverall())}%` : ""}</div>
   ${p.units.map(u => { const ts = p.tasks.filter(t => t.unit === u.id); return ts.length ? `<h3>${esc(u.name)} – ${fmtN(c.overall(ts))}%</h3><table><tr><th>Εργασία</th><th>Έναρξη</th><th>Λήξη</th><th>Πρόγραμμα</th><th>%</th></tr>${ts.map(t => `<tr><td>${esc(t.name)}</td><td>${fmtD(t.start)}</td><td>${fmtD(t.end)}</td><td>${t.plan_start ? fmtD(t.plan_start) + " – " + fmtD(t.plan_end) : ""}</td><td>${c.progress(t)}%</td></tr>`).join("")}</table>` : ""; }).join("")}
   <div style="margin-top:8mm;font-size:8pt;color:#666;text-align:center">SiteLeader web · Nikolaos K. Paridis (aka nikkpap) · ALU DEV TEAM</div></div>`);
}

/* ───────────────────────── 🕵 Ιστορικό ενεργειών & συσκευές (Admin / Site Manager) */
const ACT = { login: "🔑 Είσοδος", login_fail: "✖ Λάθος PIN", lock: "🛡 Κλείδωμα", logout: "🚪 Έξοδος", revoke: "⛔ Ακύρωση συσκευής",
  unrevoke: "✔ Επαναφορά συσκευής", sync: "🔄 Αλλαγές", ops: "📱 Ενέργειες", photo: "📷 Φωτογραφία", file: "📎 Αρχείο", pc: "💻 PC-server" };
VIEWS.audit = {
  html() {
    S.au = S.au || { from: iso(addDays(new Date(), -7)), to: today(), user: "", q: "" };
    return `<div class="row between"><h1>🕵 Ποιος έκανε τι</h1><span id="onl" class="muted small"></span></div>
     <div class="row" style="margin:8px 0"><label class="row small">Από <input type="date" id="aF" value="${S.au.from}" style="width:auto"></label>
      <label class="row small">Έως <input type="date" id="aT" value="${S.au.to}" style="width:auto"></label>
      <select id="aU" style="width:auto"><option value="">👥 Όλοι</option>${(S.data.users || []).filter(u => u.name && u.active !== false).map(u => opt(u.id, "👤 " + u.name, u.id === S.au.user)).join("")}</select>
      <input type="text" id="aQ" placeholder="🔎 εργασία, συσκευή…" value="${esc(S.au.q)}" style="max-width:240px"><button class="btn primary" id="aGo">🔄 Εμφάνιση</button></div>
     <div class="grid cols-2"><div class="card" style="grid-column:1/-1"><h2>📜 Ιστορικό</h2><div id="aList" class="stack"><div class="empty">⏳</div></div></div>
     <div class="card" style="grid-column:1/-1"><h2>📱 Συσκευές</h2><p class="faint small">⛔ Ακύρωση = η συσκευή βγαίνει αμέσως και θέλει νέα είσοδο (π.χ. χαμένο κινητό).</p><div id="aDev"><div class="empty">⏳</div></div></div></div>`;
  },
  bind(p, v) {
    const load = async () => {
      S.au = { from: $("#aF", v).value, to: $("#aT", v).value, user: $("#aU", v).value, q: $("#aQ", v).value.trim() };
      const box = $("#aList", v);
      try {
        const j = await api("/api/audit?" + new URLSearchParams({ ...S.au, limit: 800 }));
        box.innerHTML = j.entries.length ? `<div class="tbl-wrap"><table class="tbl"><tr><th>Ώρα</th><th>Ποιος · συσκευή</th><th>Ενέργεια</th><th>Έργο · τι άλλαξε</th></tr>${j.entries.map(e => {
          const xs = e.x || (e.m ? [e.m] : []); const bad = ["login_fail", "lock", "revoke"].includes(e.a);
          return `<tr${bad ? ' style="color:var(--bad)"' : ""}><td class="nowrap">${esc(e.t.slice(5, 16).replace("T", " "))}</td><td><b>${esc(e.n || "—")}</b><div class="small muted">${esc(e.d || e.ip || "")}</div></td>
            <td class="nowrap">${ACT[e.a] || esc(e.a)}</td><td>${e.p ? `<div class="small muted">🏗 ${esc(e.p)}</div>` : ""}${xs.map(x => `<div class="small">${esc(x)}</div>`).join("")}</td></tr>`; }).join("")}</table></div>`
          : `<div class="empty">Καμία ενέργεια σε αυτό το διάστημα.</div>`;
      } catch (e) { box.innerHTML = `<div class="empty">${esc(e.message)}</div>`; }
    };
    const loadDev = async () => {
      const box = $("#aDev", v);
      try {
        const j = await api("/api/devices");
        $("#onl", v).textContent = "🟢 Online: " + (j.online.map(o => `${o.user} (${o.devices.join(", ")})`).join(" · ") || "κανείς");
        box.innerHTML = `<div class="tbl-wrap"><table class="tbl"><tr><th></th><th>Συσκευή</th><th>Χρήστης</th><th>Τελευταία φορά</th><th></th></tr>${j.devices.map(d => `<tr${d.revoked ? ' style="opacity:.55"' : ""}>
          <td>${d.online ? "🟢" : "⚪"}</td><td><b>${esc(d.name || d.id)}</b><div class="small muted">${esc([d.kind, d.model, d.ip].filter(Boolean).join(" · "))}</div></td><td>${esc(d.user || "")}</td>
          <td class="nowrap small">${d.last ? new Date(d.last * 1000).toLocaleString("el-GR", { dateStyle: "short", timeStyle: "short" }) : "—"}</td>
          <td>${d.id === S.cfg.devId ? '<span class="chip">αυτή</span>' : `<button class="btn small ${d.revoked ? "" : "danger"}" data-rv="${esc(d.id)}" data-on="${d.revoked ? 0 : 1}">${d.revoked ? "✔ Επαναφορά" : "⛔ Ακύρωση"}</button>`}</td></tr>`).join("")}</table></div>`;
        $$("[data-rv]", box).forEach(b => b.onclick = async () => {
          const on = b.dataset.on === "1";
          if (on && !await ask("⛔ Ακύρωση συσκευής", "Η συσκευή βγαίνει αμέσως και θέλει νέα είσοδο με όνομα + PIN.", "⛔ Ακύρωση", "Άκυρο", true)) return;
          try { const r = await api("/api/devices/revoke", { id: b.dataset.rv, on }); toast(r.msg); } catch (e) { toast(e.message); }
          loadDev();
        });
      } catch (e) { box.innerHTML = `<div class="empty">${esc(e.message)}</div>`; }
    };
    $("#aGo", v).onclick = load; $("#aQ", v).onkeydown = e => { if (e.key === "Enter") load(); };
    load(); loadDev();
  }
};

/* ───────────────────────── 📤 / 📥 αρχεία */
function download(name, text, type = "application/json") {
  const a = document.createElement("a"); a.href = URL.createObjectURL(new Blob([text], { type })); a.download = name; document.body.appendChild(a); a.click();
  setTimeout(() => { URL.revokeObjectURL(a.href); a.remove(); }, 1000);
}
function exportJson() { download(`siteleader_data_${today()}.json`, JSON.stringify(S.data, null, 1)); toast("📤 Το αρχείο κατέβηκε"); }
function exportCsv(p) {
  const c = new Calc(p); const q = v => `"${String(v ?? "").replace(/"/g, '""')}"`;
  const rows = [["Ημερομηνία", "Θέση", "Εργασία", "Ποσότητα", "Μονάδα", "%", "Συνεργείο", "Άτομα", "Ανθρωποώρες", "Μηχανήματα", "Σημειώσεις"]];
  [...(p.log || [])].sort((a, b) => a.date < b.date ? -1 : 1).forEach(e => { const t = c.byId[e.task] || {}; rows.push([e.date, c.unitName[t.unit] || "", t.name || "", e.qty, t.uom || "", e.pct, crewLines(e).map(l => `${l.sub} ${l.trade} x${l.n}`).join("; "), crewLines(e).reduce((a, l) => a + (+l.n || 0), 0), manHours(p, e), e.machines || "", e.notes || ""]); });
  download(`${p.name}_ημερολόγιο.csv`, "﻿" + rows.map(r => r.map(q).join(";")).join("\r\n"), "text/csv"); toast("📤 CSV κατέβηκε (ανοίγει στο Excel)");
}
function importJson() {
  const i = document.createElement("input"); i.type = "file"; i.accept = ".json,application/json";
  i.onchange = async () => {
    const f = i.files[0]; if (!f) return;
    try {
      const j = JSON.parse(await f.text()); if (!j || !Array.isArray(j.projects)) throw new Error("Δεν είναι αρχείο SiteLeader");
      const ids = new Set(S.data.projects.map(p => p.id)); const nw = j.projects.filter(p => !ids.has(p.id)), same = j.projects.filter(p => ids.has(p.id));
      if (!await ask("📥 Εισαγωγή", `Βρέθηκαν <b>${j.projects.length}</b> έργα: ${nw.length} νέα${same.length ? `, ${same.length} υπάρχουν ήδη (θα αντικατασταθούν από το αρχείο)` : ""}.`, "📥 Εισαγωγή")) return;
      saveLS(LS.prev, S.data);
      j.projects.forEach(p => { migrateProject(p); const k = S.data.projects.findIndex(x => x.id === p.id); if (k >= 0) S.data.projects[k] = p; else S.data.projects.push(p); });
      if (j.library && !S.data.library) S.data.library = j.library;
      if (!P()) S.pid = S.data.projects[0].id; S.cfg.pid = S.pid; commit(`📥 Εισήχθησαν ${j.projects.length} έργα`);
    } catch (e) { toast("⚠ " + e.message); }
  };
  i.click();
}

/* ───────────────────────── ⚙ Ρυθμίσεις */
VIEWS.settings = {
  html() {
    const srv = isServer();
    return `<h1>⚙ Ρυθμίσεις</h1><div class="grid cols-2">
     <div class="card"><h2>🖥 Σύνδεση με server ${srv ? '<span class="chip ok">✔ Συνδεδεμένο</span>' : '<span class="chip">📱 Τοπικά</span>'}</h2>
      ${srv ? `<p>Server: <b>${esc(serverUrl())}</b><br>Χρήστης: <b>${esc((S.me && S.me.name) || "—")}</b> · ${esc((S.me && S.me.label) || "")}</p>
        <div id="cloudBox" class="hint" style="margin:10px 0">☁ …</div>
        <div class="row"><button class="btn primary" id="sNow">🔄 Συγχρονισμός τώρα</button><button class="btn danger" id="sOff">${ON_SERVER ? "🚪 Έξοδος" : "⏏ Αποσύνδεση"}</button></div>`
      : `<div class="form">${fld("Διεύθυνση server", inp("url", S.cfg.server || "", "url", 'placeholder="https://siteleader-1.xxxx.ts.net"'), true)}${fld("Όνομα συσκευής (π.χ. Laptop γραφείου)", inp("dev", S.cfg.device || ""), true)}</div>
        <div class="row" style="margin-top:10px"><button class="btn primary" id="sCon">🔗 Σύνδεση</button></div>
        <div class="hint" style="margin-top:12px"><b>Πιο εύκολα:</b> γράψε τη διεύθυνση του Pi (π.χ. <code>192.168.1.32:8766</code>) και πάτα 🔗 –
        θα σου ανοίξει την εφαρμογή <b>απευθείας από τον server</b> (<code>http://IP:8766/app/</code>).<br>
        Ή με https: στο Pi <code>siteleader tailscale https</code> → διεύθυνση <code>https://…ts.net</code>.</div>`}
     </div>
     <div class="card"><h2>💾 Δεδομένα</h2><div class="stack">
      <button class="btn" id="exp">📤 Εξαγωγή όλων (siteleader_data.json)</button><button class="btn" id="imp">📥 Εισαγωγή από αρχείο</button>
      ${loadLS(LS.prev, null) ? `<button class="btn" id="undo">↺ Επαναφορά προηγούμενης κατάστασης</button>` : ""}
      <button class="btn" id="demo">🎓 Πρόσθεσε δοκιμαστικό έργο</button>
      ${!srv ? `<button class="btn danger" id="wipe">🗑 Σβήσιμο όλων από αυτή τη συσκευή</button>` : ""}</div>
      <p class="faint small">${srv ? "Τα δεδομένα είναι στον server· εδώ κρατιέται αντίγραφο για χρήση χωρίς σήμα." : "Τα δεδομένα μένουν μόνο σε αυτόν τον browser. Κάνε τακτικά 📤 Εξαγωγή!"}</p></div>
     <div class="card"><h2>🎨 Εμφάνιση</h2><div class="row"><button class="btn ${S.cfg.theme !== "light" ? "primary" : ""}" data-th="dark">🌙 Σκούρο</button><button class="btn ${S.cfg.theme === "light" ? "primary" : ""}" data-th="light">☀️ Φωτεινό</button></div>
      <p class="faint small" style="margin-top:10px">📲 Εγκατάσταση σαν εφαρμογή: μενού browser → «Προσθήκη στην αρχική οθόνη» / «Εγκατάσταση».</p></div>
     <div class="card"><h2>ℹ Σχετικά</h2><p><b>SiteLeader web</b> v${APP_VER}<br>Nikolaos K. Paridis (aka nikkpap)<br>ALU DEV TEAM</p>
      <p class="small muted">Πλήρης εφαρμογή PC/Android & server: <a href="https://github.com/nikkpap/SiteLeader" target="_blank" rel="noopener">github.com/nikkpap/SiteLeader</a></p></div></div>`;
  },
  bind(p, v) {
    const on = (id, fn) => { const b = $("#" + id, v); if (b) b.onclick = fn; };
    on("sCon", async () => {
      let url = fv(v, "url"); if (!url) return toast("✍ Βάλε διεύθυνση server");
      if (!/^https?:\/\//i.test(url)) url = (/\.ts\.net/i.test(url) ? "https://" : "http://") + url;
      url = url.replace(/\/+$/, "").replace(/\/app$/, "");
      if (!/:\d+/.test(url.replace(/^https?:\/\//i, "")) && /^http:/i.test(url) && /^http:\/\/[\d.]+\/?$/.test(url)) url = url.replace(/\/?$/, ":8766");
      if (location.protocol === "https:" && /^http:/i.test(url) && !/^http:\/\/(localhost|127\.0\.0\.1)/i.test(url)) return openOnServer(url);
      S.cfg.device = fv(v, "dev"); const b = $("#sCon", v); b.disabled = true; b.textContent = "⏳ Σύνδεση…";
      persist(); await loginDialog(url); b.disabled = false; b.textContent = "🔗 Σύνδεση";
    });
    on("sNow", () => syncNow(true));
    const cb = $("#cloudBox", v);
    if (cb) {
      Promise.all([api("/api/cloud").catch(e => ({ err: e.message })), pdbAll().catch(() => [])]).then(([c, q]) => {
        const qq = q.length ? `<br>📷 <b>${q.length}</b> φωτογραφίες σε αυτή τη συσκευή περιμένουν να σταλούν.` : "";
        if (c.err) { cb.innerHTML = `☁ Κατάσταση cloud: ${esc(c.err)}${qq}`; return; }
        cb.innerHTML = c.on ? `☁ <b>${esc(c.kind_label || "Cloud")}</b> · φάκελος «${esc(c.root || "")}» · ${esc(c.msg || "")}<br><span class="small">Στο cloud: ${c.files || 0} αρχεία · στον server περιμένουν: ${c.pending || 0}</span>${qq}`
          : `☁ Cloud αρχείων: <b>ανενεργό</b> – τα αρχεία μένουν στον server. (Ενεργοποίηση από το PC: ⚙ Ρυθμίσεις → ☁ Cloud αρχείων.)${qq}`;
      });
    }
    on("sOff", async () => {
      if (ON_SERVER) { if (await ask("🚪 Έξοδος", "Να βγεις; Θα ζητηθεί ξανά PIN.", "🚪 Έξοδος")) { try { await api("/api/logout", {}); } catch (e) { } S.cfg.pin = ""; S.data = { projects: [], _deleted: {} }; S.snap = null; S.pid = null; disconnect(); } return; }
      if (await ask("⏏ Αποσύνδεση", "Η συσκευή σταματά να συγχρονίζει. Τα δεδομένα μένουν εδώ ως τοπικό αντίγραφο.", "⏏ Αποσύνδεση")) { try { await api("/api/logout", {}); } catch (e) { } S.cfg.pin = ""; disconnect(); }
    });
    on("exp", exportJson); on("imp", importJson); on("demo", loadDemo);
    on("undo", async () => { if (!await ask("↺ Επαναφορά", "Να γυρίσουν τα δεδομένα στην κατάσταση πριν την τελευταία εισαγωγή/σύνδεση;", "↺ Επαναφορά")) return; const prev = loadLS(LS.prev, null); saveLS(LS.prev, S.data); S.data = prev; S.data.projects.forEach(migrateProject); S.pid = (S.data.projects[0] || {}).id; commit("↺ Έγινε επαναφορά"); });
    on("wipe", async () => { if (!await ask("🗑 Σβήσιμο όλων", "Θα σβηστούν <b>όλα</b> τα έργα από αυτή τη συσκευή. Κάνε πρώτα 📤 Εξαγωγή!", "🗑 Σβήσ' τα", "Άκυρο", true)) return; saveLS(LS.prev, S.data); S.data = { projects: [], _deleted: {} }; S.snap = null; S.pid = null; commit("🗑 Σβήστηκαν"); });
    $$("[data-th]", v).forEach(b => b.onclick = () => { S.cfg.theme = b.dataset.th; applyTheme(); persist(); render(); });
  }
};
function applyTheme() { document.documentElement.classList.toggle("light", S.cfg.theme === "light"); $('meta[name="theme-color"]').content = S.cfg.theme === "light" ? "#ffffff" : "#0f172a"; }

/* ───────────────────────── 🎓 δοκιμαστικό έργο */
function loadDemo() {
  const p = newProject("🎓 Δοκιμαστικό – Υποσταθμός BESS"); p.site_code = "DEMO-001"; p.location = "Αμύνταιο"; p.client = "Πελάτης Α.Ε."; p.contractor = "Ανάδοχος Ε.Π.Ε."; p.manager = "Site Manager";
  p.day_mode = 1; p.sig.left = { name: "Γ. Παπαδόπουλος", role: "Επιβλέπων πελάτη" }; p.sig.right = { name: "Site Manager", role: "Υπεύθυνος εργοταξίου" };
  const uA = { id: newId(), name: "Θέση Α – Μετασχηματιστές" }, uB = { id: newId(), name: "Θέση Β – Containers BESS" }, uC = { id: newId(), name: "Περίφραξη & δρόμοι" }; p.units = [uA, uB, uC];
  const T0 = pdate(today()), D = n => iso(addDays(T0, n));
  const mk = (u, name, cat, ps, pe, s, e, qty, uom, w = 5) => ({ id: newId(), unit: u.id, name, category: cat, weight: w, uom: uom || "", qty_total: qty || 0, start: s || "", end: e || "", progress: e ? 100 : 0, plan_start: D(ps), plan_end: D(pe), notes: "", deps: [], checklist: [], photos: [] });
  p.tasks = [mk(uA, "Εκσκαφή θεμελίων", "Χωματουργικά", -30, -22, D(-29), D(-21), 450, "m³", 6), mk(uA, "Οπλισμός & ξυλότυπος", "Σκυρόδεμα", -21, -12, D(-20), D(-10), 0, "", 6),
    mk(uA, "Σκυροδέτηση βάσεων", "Σκυρόδεμα", -11, -2, D(-9), "", 180, "m³", 8), mk(uB, "Εξυγίανση εδάφους", "Χωματουργικά", -15, -6, D(-14), "", 900, "m³", 5),
    mk(uB, "Βάσεις containers", "Σκυρόδεμα", -3, 12, "", "", 24, "τεμ.", 8), mk(uB, "Τοποθέτηση containers", "Ηλεκτρομηχανολογικά", 14, 24, "", "", 12, "τεμ.", 10),
    mk(uC, "Περίφραξη", "Περίφραξη", -10, 10, D(-8), "", 620, "m", 4), mk(uC, "Οδοποιία (βάση 3Α)", "Οδοποιία", 5, 20, "", "", 1800, "m²", 4)];
  p.tasks[2].deps = [p.tasks[1].id]; p.tasks[4].deps = [p.tasks[3].id]; p.tasks[5].deps = [p.tasks[4].id];
  p.subs = [{ id: newId(), name: "Χωματουργική Δυτ. Μακεδονίας", trades: ["Χειριστές μηχανημάτων", "Οδηγοί φορτηγών"], phone: "6900000001", email: "info@example.com", hs_tech: "Κ. Νικολάου", hs_tech_phone: "6900000002", people: [{ id: newId(), name: "Φώτης Κεμερλής", role: "Χειριστής" }, { id: newId(), name: "Νίκος Ιωάννου", role: "Οδηγός" }],
    machines: [{ id: newId(), name: "Εκσκαφέας CAT 320", type: "Εκσκαφέας ερπυστριοφόρος ~20 t", plate: "ΜΕ 123456", lph: 17 }, { id: newId(), name: "Φορτηγό 3αξονικό", type: "Φορτηγό 3αξονικό (ανατρεπόμενο)", plate: "ΚΖΗ 4455", lph: 14 }, { id: newId(), name: "JCB 3CX", type: "Σκαπτικοφορτωτής (JCB 3CX)", lph: 8 }] },
  { id: newId(), name: "Δομική Κατασκευαστική", trades: ["Σιδεράδες", "Καλουπατζήδες", "Μπετατζήδες"], phone: "6900000003", people: [{ id: newId(), name: "Γιώργος Δημητρίου", role: "Εργοδηγός" }, { id: newId(), name: "Πέτρος Αλεξίου", role: "Σιδεράς" }, { id: newId(), name: "Σάκης Μάρκου", role: "Καλουπατζής" }], machines: [{ id: newId(), name: "Αντλία σκυροδέματος", type: "Αντλία σκυροδέματος", lph: 14 }] }];
  const lg = (t, d, qty, crew, mach, pct) => { const e = { id: newId(), date: D(d), task: t.id, qty: qty || "", pct: pct ?? "", machines: mach || "", notes: "", by: "demo" }; setCrew(e, crew); return e; };
  const S1 = p.subs[0].name, S2 = p.subs[1].name;
  for (let d = -29; d <= -21; d++) if (pdate(D(d)).getDay()) p.log.push(lg(p.tasks[0], d, 50, [{ sub: S1, trade: "Χειριστές μηχανημάτων", n: 2, hours: 8 }], "Εκσκαφέας CAT 320, 2 Φορτηγό 3αξονικό"));
  for (let d = -20; d <= -10; d += 2) p.log.push(lg(p.tasks[1], d, "", [{ sub: S2, trade: "Σιδεράδες", n: 3, hours: 8 }, { sub: S2, trade: "Καλουπατζήδες", n: 2, hours: 8 }], "", Math.min(100, (d + 22) * 9)));
  for (let d = -9; d <= 0; d++) if (pdate(D(d)).getDay()) p.log.push(lg(p.tasks[2], d, 14, [{ sub: S2, trade: "Μπετατζήδες", n: 4, hours: 8 }], "Αντλία σκυροδέματος"));
  for (let d = -14; d <= -1; d += 2) p.log.push(lg(p.tasks[3], d, 90, [{ sub: S1, trade: "Χειριστές μηχανημάτων", n: 1, hours: 8 }], "JCB 3CX, Φορτηγό 3αξονικό"));
  for (let d = -8; d <= 0; d += 2) p.log.push(lg(p.tasks[6], d, 60, [{ sub: S2, trade: "Εργάτες", n: 2, hours: 8 }], ""));
  p.stop_days.push({ date: D(-16), reason: "Βροχή" });
  S.data.projects.push(p); hsSync(p); S.pid = p.id; S.cfg.pid = p.id; commit("🎓 Φτιάχτηκε δοκιμαστικό έργο – παίξε άφοβα!"); fetchWeather(P(), true); go("today");
}

/* ───────────────────────── εκκίνηση */
/** 📱 Μέσα στο APK (WebView): ίδιος server, ίδιο κλειδί, ίδια συσκευή με την εφαρμογή – χωρίς δεύτερη είσοδο. */
function fromApp() {
  try {
    if (!window.SLAndroid || !SLAndroid.auth) return;
    const a = JSON.parse(SLAndroid.auth());
    if (!a || !a.server || !a.pin) return;
    S.inApp = true; document.documentElement.classList.add("in-app");
    const ba = document.getElementById("btnApp");
    if (ba) ba.onclick = () => { try { SLAndroid.close(); } catch (e) { history.back(); } };
    if (S.cfg.pin !== a.pin || S.cfg.server !== a.server) { S.data = { projects: [], _deleted: {} }; S.snap = null; S.rev = 0; }
    Object.assign(S.cfg, { server: a.server, pin: a.pin, devId: a.devId || S.cfg.devId, device: a.device || S.cfg.device, connected: true });
    if (a.pid) S.cfg.pid = a.pid;
  } catch (e) { console.warn("SLAndroid", e); }
}
function init() {
  S.cfg = loadLS(LS.cfg, {}); S.data = loadLS(LS.data, null) || { projects: [], _deleted: {} }; S.snap = loadLS(LS.snap, null);
  fromApp();
  S.data.projects = S.data.projects || []; S.data.projects.forEach(migrateProject);
  if (!S.cfg.device) S.cfg.device = (/Android|iPhone|iPad/i.test(navigator.userAgent) ? "Κινητό" : "PC") + "-" + Math.random().toString(36).slice(2, 6);
  S.pid = S.cfg.pid && S.data.projects.some(p => p.id === S.cfg.pid) ? S.cfg.pid : (S.data.projects[0] || {}).id || null;
  applyTheme();
  $("#projSel").onchange = e => { if (e.target.value === "__new") { renderTop(); return editProject(null); } S.pid = S.cfg.pid = e.target.value; persist(); render(); };
  $("#btnMenu").onclick = () => $("#side").classList.toggle("open");
  // ☰ σκίαση πίσω από το μενού στο κινητό – πάτημα έξω κλείνει
  const shade = document.createElement("div"); shade.id = "shade"; document.body.appendChild(shade);
  shade.onclick = () => $("#side").classList.remove("open");
  new MutationObserver(() => shade.classList.toggle("on", $("#side").classList.contains("open"))).observe($("#side"), { attributes: true, attributeFilter: ["class"] });
  $("#syncDot").onclick = () => isServer() ? syncNow(true) : go("settings");
  $("#modal").addEventListener("mousedown", e => { if (e.target.id === "modal") closeModal(); });
  document.addEventListener("keydown", e => {
    if (e.key === "Escape" && !$("#modal").hidden) closeModal();
    const typing = /^(INPUT|TEXTAREA|SELECT)$/.test((e.target || {}).tagName || "");
    if ((e.ctrlKey || e.metaKey) && !typing && $("#modal").hidden) {
      if (e.key.toLowerCase() === "z" && !e.shiftKey) { e.preventDefault(); undoRedo(false); }
      else if (e.key.toLowerCase() === "y" || (e.key.toLowerCase() === "z" && e.shiftKey)) { e.preventDefault(); undoRedo(true); }
    }
  });
  $("#btnUndo").onclick = () => undoRedo(false); $("#btnRedo").onclick = () => undoRedo(true); undoBtns();
  addEventListener("hashchange", render);
  addEventListener("resize", () => { clearTimeout(S.rz); S.rz = setTimeout(() => { if (["dash", "gantt"].includes(S.view) && $("#modal").hidden) render(); }, 200); });
  document.addEventListener("visibilitychange", () => { if (!document.hidden && isServer()) syncNow(); });
  addEventListener("online", () => { if (isServer()) syncNow(); });
  addEventListener("offline", () => { if (isServer()) offlineState("📴 Χωρίς internet"); });
  render();
  if (isServer()) syncNow();
  if ("serviceWorker" in navigator && location.protocol === "https:") navigator.serviceWorker.register("sw.js").catch(() => { });
}
Object.assign(window, { go, closeModal, editTask, editSub, editLog });
init();
