/* SiteLeader web · 🧩 Φάσεις (sub-εργασίες με επίπεδα) · ☑ λίστα ελέγχου · 🗂 κατηγορία σε επίπεδα – ίδια με το PC
   Nikolaos K. Paridis (aka nikkpap) · ALU DEV TEAM */
"use strict";
const PSEP = " › ";
const toPath = s => String(s || "").split(/\s*(?:›|>|\/|\\|»)\s*/).map(x => x.trim()).filter(Boolean);
function taskExtras(t) {
  if (!t) return; const p = P(), ed = can("plan"), dia = can("diary");
  const w = { parts: clone(t.parts || []), checklist: clone(t.checklist || []), path: Array.isArray(t.path) ? t.path.join(PSEP) : String(t.path || "") };
  const st = x => x.end ? "done" : x.start ? "progress" : "todo";
  const html = () => `<h2>🧩 ${esc(t.name)}</h2>
    ${fld("🗂 Κατηγορία σε επίπεδα (π.χ. ΕΚΣΚΑΦΗ › ΠΥΛΗ 830 › ΖΥΓΟΣ 3)", `<input type="text" name="path" value="${esc(w.path)}"${ed ? "" : " disabled"}>`, true)}
    <h3 style="margin-top:12px">🧩 Φάσεις (${w.parts.length}) <span class="muted small">– η πρόοδος της εργασίας βγαίνει από τις φάσεις με βάρος</span></h3>
    <div class="stack">${w.parts.map((x, i) => `<div class="card" style="padding:8px"><div class="row" style="flex-wrap:wrap;gap:6px">
      <input type="text" data-pp="${i}" value="${esc(Array.isArray(x.path) ? x.path.join(PSEP) : x.path || "")}" placeholder="Φάση (π.χ. ΦΑΣΗ Α)" style="flex:2;min-width:160px"${ed ? "" : " disabled"}>
      <input type="number" data-pw="${i}" value="${esc(x.weight ?? 1)}" min="0" step="any" title="Βάρος" style="width:70px"${ed ? "" : " disabled"}>
      <select data-ps="${i}"${dia ? "" : " disabled"}>${[["todo", "⏳ Δεν ξεκίνησε"], ["progress", "▶ Σε εξέλιξη"], ["done", "✔ Τέλος"]].map(([k, l]) => opt(k, l, st(x) === k)).join("")}</select>
      <input type="number" data-pr="${i}" value="${esc(x.progress || 0)}" min="0" max="100" title="%" style="width:70px"${dia && st(x) === "progress" ? "" : " disabled"}>
      ${ed ? `<button class="btn small" data-pd="${i}">✖</button>` : ""}</div></div>`).join("") || `<div class="muted small">Καμία φάση.</div>`}</div>
    ${ed ? `<button class="btn small" id="pAdd" style="margin-top:6px">➕ Φάση</button>` : ""}
    <h3 style="margin-top:14px">☑ Λίστα ελέγχου (${w.checklist.filter(c => c.done).length}/${w.checklist.length})</h3>
    <div class="stack">${w.checklist.map((c, i) => `<div class="row" style="flex-wrap:nowrap"><input type="checkbox" data-cd="${i}"${c.done ? " checked" : ""}${dia ? "" : " disabled"} style="width:auto">
      <input type="text" data-ct="${i}" value="${esc(c.text)}" style="flex:1"${ed ? "" : " disabled"}>${ed ? `<button class="btn small" data-cx="${i}">✖</button>` : ""}</div>`).join("") || `<div class="muted small">Κενή.</div>`}</div>
    ${ed ? `<div class="row" style="margin-top:6px;flex-wrap:nowrap"><input type="text" id="cNew" placeholder="➕ νέο σημείο ελέγχου" style="flex:1"><button class="btn small" id="cAdd">➕</button></div>` : ""}
    <div class="acts"><button class="btn" onclick="closeModal()">Άκυρο</button>${ed || dia ? `<button class="btn primary" id="xOk">💾 Αποθήκευση</button>` : ""}</div>`;
  const keep = b => {
    w.path = fv(b, "path");
    $$("[data-pp]", b).forEach(e => { w.parts[+e.dataset.pp].path = toPath(e.value); });
    $$("[data-pw]", b).forEach(e => { w.parts[+e.dataset.pw].weight = num(e.value, 1); });
    $$("[data-pr]", b).forEach(e => { if (!e.disabled) w.parts[+e.dataset.pr].progress = Math.max(0, Math.min(100, parseInt(e.value) || 0)); });
    $$("[data-ct]", b).forEach(e => { w.checklist[+e.dataset.ct].text = e.value.trim(); });
    $$("[data-cd]", b).forEach(e => { w.checklist[+e.dataset.cd].done = e.checked; });
  };
  const bind = b => {
    const again = () => { keep(b); $("#modalBody").innerHTML = html(); bind($("#modalBody")); };
    $$("[data-ps]", b).forEach(e => e.onchange = () => {
      keep(b); const x = w.parts[+e.dataset.ps], d = today();
      if (e.value === "todo") Object.assign(x, { start: "", end: "", progress: 0 });
      if (e.value === "progress") Object.assign(x, { start: x.start || d, end: "" });
      if (e.value === "done") Object.assign(x, { start: x.start || d, end: x.end || d, progress: 100 });
      $("#modalBody").innerHTML = html(); bind($("#modalBody"));
    });
    $$("[data-pd]", b).forEach(e => e.onclick = () => { keep(b); w.parts.splice(+e.dataset.pd, 1); $("#modalBody").innerHTML = html(); bind($("#modalBody")); });
    $$("[data-cx]", b).forEach(e => e.onclick = () => { keep(b); w.checklist.splice(+e.dataset.cx, 1); $("#modalBody").innerHTML = html(); bind($("#modalBody")); });
    const pa = $("#pAdd", b); if (pa) pa.onclick = () => { keep(b); w.parts.push({ id: newId(), path: [], weight: 1, start: "", end: "", progress: 0 }); $("#modalBody").innerHTML = html(); bind($("#modalBody")); };
    const ca = $("#cAdd", b); if (ca) { const add = () => { keep(b); const v = $("#cNew", b).value.trim(); if (v) w.checklist.push({ text: v, done: false }); $("#modalBody").innerHTML = html(); bind($("#modalBody")); setTimeout(() => { const n = $("#cNew"); if (n) n.focus(); }, 0); };
      ca.onclick = add; $("#cNew", b).onkeydown = e => { if (e.key === "Enter") add(); }; }
    const ok = $("#xOk", b); if (ok) ok.onclick = () => {
      keep(b); const tt = P().tasks.find(x => x.id === t.id); if (!tt) return closeModal();
      if (ed) { tt.path = toPath(w.path); tt.parts = w.parts.filter(x => (x.path || []).length); }
      else tt.parts = (tt.parts || []).map(x => { const y = w.parts.find(z => z.id === x.id); return y ? { ...x, start: y.start, end: y.end, progress: y.progress } : x; });
      tt.checklist = w.checklist.filter(c => c.text);
      closeModal(); commit("💾 Αποθηκεύτηκε");
    };
    void again;
  };
  modal(html(), bind);
}
window.taskExtras = taskExtras;
