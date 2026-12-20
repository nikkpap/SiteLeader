/* SiteLeader web · 🌍 γλώσσα εφαρμογής (ίδιο λεξικό με το PC: Ελληνικά, English, Română, Deutsch, Français, Español, Italiano)
   Μεταφράζει ό,τι εμφανίζεται (κείμενα, placeholders, tooltips). Τα δεδομένα σου (ονόματα εργασιών κ.λπ.) μένουν όπως τα έγραψες.
   Nikolaos K. Paridis (aka nikkpap) · ALU DEV TEAM */
"use strict";
const WEB_LANGS = [["el", "Ελληνικά"], ["en", "English"], ["ro", "Română"], ["de", "Deutsch"], ["fr", "Français"], ["es", "Español"], ["it", "Italiano"]];
const I18N = { map: null, lang: "el", obs: null, busy: false };
const GREEK = /[\u0370-\u03ff\u1f00-\u1fff]/;
function trText(s) {
  if (!I18N.map || !s || !GREEK.test(s)) return null;
  const t = s.trim(); if (!t) return null;
  const pre = s.slice(0, s.length - s.trimStart().length), post = s.slice(s.trimEnd().length);
  let r = I18N.map[t];
  if (r == null) {                                   // «⏳ Δεν ξεκίνησε» → εικονίδιο + κείμενο
    const m = /^([^\p{L}\p{N}]*\s*)(.+?)([\s:…]*)$/u.exec(t);
    if (m && I18N.map[m[2]] != null) r = m[1] + I18N.map[m[2]] + m[3];
  }
  if (r == null && / · /.test(t)) {                  // σύνθετα «Α · Β»
    let any = false; const parts = t.split(/( · )/).map(x => { const y = x === " · " ? x : (I18N.map[x.trim()] ?? (trText(x) || x)); if (y !== x) any = true; return y; });
    if (any) r = parts.join("");
  }
  if (r == null) { missing(t); return null; }
  return pre + r + post;
}
/** Κείμενα χωρίς μετάφραση → ο server τα μεταφράζει μία φορά (online) και τα κρατά για όλους. */
const MISS = new Set(); let missT = null;
function missing(t) {
  if (!isServer() && !ON_SERVER || t.length > 300 || I18N.asked && I18N.asked.has(t)) return;
  MISS.add(t); clearTimeout(missT); missT = setTimeout(askMissing, 900);
}
async function askMissing() {
  const list = [...MISS].slice(0, 300); MISS.clear(); if (!list.length || !I18N.map) return;
  I18N.asked = I18N.asked || new Set(); list.forEach(x => I18N.asked.add(x));
  try {
    const j = await api("/api/i18n/auto", { lang: I18N.lang, strings: list }, 120000);
    if (j.map && Object.keys(j.map).length) { Object.assign(I18N.map, j.map); saveLS("sl.i18n." + I18N.lang, I18N.map); trNode(document.body); }
  } catch (e) { }
}
const NO_TR = el => el && el.closest && el.closest("[data-notr], input, textarea, #projSel, #meBadge, .tile .t, td b, .tbl td:first-child, .unit-h b");
function trNode(root) {
  if (!I18N.map) return;
  const w = document.createTreeWalker(root, NodeFilter.SHOW_TEXT);
  const nodes = []; while (w.nextNode()) nodes.push(w.currentNode);
  for (const n of nodes) { if (NO_TR(n.parentElement)) continue; const r = trText(n.nodeValue); if (r != null && r !== n.nodeValue) n.nodeValue = r; }
  (root.querySelectorAll ? [root, ...root.querySelectorAll("[placeholder],[title],[aria-label],option,button")] : []).forEach(el => {
    for (const a of ["placeholder", "title", "aria-label"]) { const v = el.getAttribute && el.getAttribute(a); const r = v && trText(v); if (r != null && r !== v) el.setAttribute(a, r); }
  });
}
async function setLang(lang, quiet) {
  I18N.lang = lang || "el"; document.documentElement.lang = I18N.lang;
  if (I18N.lang === "el") { I18N.map = null; if (I18N.obs) I18N.obs.disconnect(); if (!quiet) location.reload(); return; }
  const key = "sl.i18n." + I18N.lang;
  I18N.map = loadLS(key, null);
  if (!I18N.map || !Object.keys(I18N.map).length) {
    try {
      const base = isServer() || ON_SERVER ? serverUrl() : "";
      const r = await fetch((base || "") + "/api/i18n?lang=" + encodeURIComponent(I18N.lang), { cache: "no-store" });
      const j = await r.json(); I18N.map = j.map || {}; saveLS(key, I18N.map);
    } catch (e) { toast("🌍 Η μετάφραση χρειάζεται σύνδεση με τον server"); I18N.map = null; return; }
  }
  trNode(document.body);
  if (!I18N.obs) I18N.obs = new MutationObserver(ms => {
    if (I18N.busy || !I18N.map) return; I18N.busy = true;
    try { for (const m of ms) { if (m.type === "characterData") { const r = trText(m.target.nodeValue); if (r != null && r !== m.target.nodeValue) m.target.nodeValue = r; }
      else m.addedNodes.forEach(n => n.nodeType === 1 ? trNode(n) : n.nodeType === 3 && !NO_TR(n.parentElement) && (r => r != null && r !== n.nodeValue && (n.nodeValue = r))(trText(n.nodeValue))); } }
    finally { I18N.busy = false; }
  });
  I18N.obs.observe(document.body, { childList: true, subtree: true, characterData: true });
}
/* ⚙ επιλογή γλώσσας στις Ρυθμίσεις */
(function hookSettings() {
  const v = VIEWS.settings; if (!v || v._i18n) return; v._i18n = true;
  const h = v.html, b = v.bind;
  v.html = p => h(p).replace(/(<h1>[^<]*<\/h1>)/, `$1<div class="card" style="margin-bottom:12px" data-notr><h2>🌍 Γλώσσα / Language</h2>
    <select id="slLang" style="max-width:260px">${WEB_LANGS.map(([k, l]) => opt(k, l, k === (S.cfg.lang || "el"))).join("")}</select>
    <p class="faint small">Ίδιο λεξικό με το πρόγραμμα του PC. Τα δεδομένα σου (εργασίες, ονόματα) δεν μεταφράζονται.</p></div>`);
  v.bind = (p, el) => { if (b) b(p, el); const s = $("#slLang", el); if (s) s.onchange = () => { S.cfg.lang = s.value; saveLS(LS.cfg, S.cfg); setLang(s.value); }; };
})();
if (S.cfg.lang && S.cfg.lang !== "el") setLang(S.cfg.lang, true);
