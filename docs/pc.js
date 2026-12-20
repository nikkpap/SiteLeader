/* SiteLeader web · ό,τι κάνει το PC και έλειπε από το web:
   🧱 εργασίες σε δέντρο (θέση › κατηγορία σε επίπεδα) με άνοιγμα/κλείσιμο · 🧩 ανάλυση έργου (θέσεις × εργασίες)
   📋 αντιγραφή θεμελίου / εργασίας · 🧱 νέες θέσεις μαζικά · ➕ εργασίες σε πολλές θέσεις · ↺ επαναφορά εργασίας
   📊 Gantt: σύρε μπάρα = νέα έναρξη, την άκρη = νέα διάρκεια · 🖼 λογότυπα & υπογραφές έργου · 📎 αρχεία στο H&S
   Ίδια δεδομένα με PC & κινητό. Nikolaos K. Paridis (aka nikkpap) · ALU DEV TEAM */
"use strict";

const pathOf = t => (Array.isArray(t.path) ? t.path : toPath(t.path || "")).filter(Boolean);
function cloneTask(t, unitId, keepPlan) {
  const n = clone(t); n.id = newId(); delete n._u; if (unitId) n.unit = unitId;
  n.start = ""; n.end = ""; n.progress = 0; n.photos = [];
  if (!keepPlan) { n.plan_start = ""; n.plan_end = ""; }
  (n.parts || []).forEach(x => { if (x.id) x.id = newId(); delete x._u; x.status = ""; x.pct = 0; delete x.start; delete x.end; });
  (n.checklist || []).forEach(x => { if (typeof x === "object") { delete x._u; x.done = false; } });
  return n;
}
/** 📋 αντίγραφο θέσης με όλες τις εργασίες (χωρίς πρόοδο) – οι εξαρτήσεις μεταφέρονται μέσα στη νέα θέση */
function copyUnitTo(p, src, name, keepPlan) {
  const u = { id: newId(), name }; p.units.push(u);
  const map = {}, ts = p.tasks.filter(t => t.unit === src.id);
  const nw = ts.map(t => { const n = cloneTask(t, u.id, keepPlan); map[t.id] = n.id; return n; });
  nw.forEach(n => n.deps = (n.deps || []).map(i => map[i] || i));
  p.tasks.push(...nw); return u;
}

/* ───────── 🧱 Εργασίες: δέντρο / 🧩 ανάλυση */
S.tOpen = S.tOpen || {};
S.taskMode = S.taskMode || "tree";
const _tasksHtml = VIEWS.tasks.html, _tasksBind = VIEWS.tasks.bind;
VIEWS.tasks.html = function (p) {
  let h = _tasksHtml(p);
  const tools = `<div class="row tbar" style="margin:4px 0 2px">
     <div class="seg"><button class="chip ${S.taskMode === "tree" ? "sel" : ""}" data-tm="tree">📍 Θέσεις</button><button class="chip ${S.taskMode === "matrix" ? "sel" : ""}" data-tm="matrix">🧩 Ανάλυση έργου</button></div>
     ${S.taskMode === "tree" ? `<button class="btn small" id="tAll">⊞ Άνοιγμα όλων</button><button class="btn small" id="tNone">⊟ Κλείσιμο όλων</button>` : ""}
     ${can("plan") ? `<button class="btn small" id="bulkU">🧱 Νέες θέσεις (μαζικά)</button><button class="btn small" id="multiT">➕ Εργασίες σε θέσεις</button>` : ""}</div>`;
  // μετά τη γραμμή αναζήτησης/φίλτρων
  const cut = h.indexOf('<div class="unit-h">'), cut2 = h.indexOf('<div class="unit-h">❓');
  const head = cut < 0 ? h : h.slice(0, cut);
  if (S.taskMode === "matrix") return head + tools + matrixHtml(p);
  return head + tools + treeHtml(p) + (cut2 >= 0 ? h.slice(cut2) : "");
};
function treeHtml(p) {
  const c = new Calc(p), q = fold(S.taskQ || "");
  const f = t => (S.taskFilter === "all" || status(t) === S.taskFilter || (S.taskFilter === "late" && c.late(t))) && (!q || fold(t.name + " " + t.category + " " + pathOf(t).join(" ")).includes(q));
  const filt = S.taskFilter !== "all" || q;
  return p.units.map(u => {
    const all = p.tasks.filter(t => t.unit === u.id), ts = all.filter(f);
    if (filt && !ts.length) return "";
    const ku = "u:" + u.id, open = filt || S.tOpen[ku] !== false;
    // ομάδες ανά κατηγορία σε επίπεδα (όπως το δέντρο του PC)
    const groups = new Map();
    ts.forEach(t => { const k = pathOf(t).join(PSEP); if (!groups.has(k)) groups.set(k, []); groups.get(k).push(t); });
    const body = [...groups.entries()].map(([k, list]) => {
      if (!k) return `<div class="tiles">${list.map(t => tile(p, c, t)).join("")}</div>`;
      const kk = ku + "/" + k, o = filt || S.tOpen[kk] !== false;
      return `<details class="tgrp" data-k="${esc(kk)}"${o ? " open" : ""}><summary>🗂 ${esc(k)} <span class="chip">${fmtN(c.overall(list))}%</span><span class="faint small">${list.length}</span></summary>
        <div class="tiles">${list.map(t => tile(p, c, t)).join("")}</div></details>`;
    }).join("");
    return `<details class="tunit" data-k="${esc(ku)}"${open ? " open" : ""}><summary class="unit-h">📍 ${esc(u.name)} <span class="chip">${fmtN(c.overall(all))}%</span>
        <span class="faint small">${all.length} εργασίες</span>${can("plan") ? `<button class="btn small" data-unit="${u.id}" title="Μετονομασία · αντιγραφή · διαγραφή">✏</button>` : ""}</summary>
      ${body || `<div class="faint small" style="padding:6px 0">— καμία εργασία —</div>`}</details>`;
  }).join("");
}
function matrixHtml(p) {
  const c = new Calc(p); const names = [];
  p.tasks.forEach(t => { if (!names.includes(t.name)) names.push(t.name); });
  if (!p.units.length || !names.length) return `<div class="card empty">Δεν υπάρχουν εργασίες.</div>`;
  const col = (pr, st) => st === "done" ? "var(--ok)" : st === "progress" ? `color-mix(in srgb, var(--warn) ${40 + pr * .5}%, transparent)` : "transparent";
  return `<p class="muted small">Κάθε κελί = μία εργασία μιας θέσης (% προόδου). Πάτα για επεξεργασία · 🟩 τέλος · 🟧 σε εξέλιξη · ⬜ δεν ξεκίνησε</p>
   <div class="tbl-wrap matrix"><table class="tbl"><thead><tr><th class="mx-u">Θέση</th>${names.map(n => `<th title="${esc(n)}"><div class="mx-h">${esc(n)}</div></th>`).join("")}<th>Σύνολο</th></tr></thead>
   <tbody>${p.units.map(u => { const ts = p.tasks.filter(t => t.unit === u.id);
     return `<tr><th class="mx-u">${esc(u.name)}</th>${names.map(n => { const t = ts.find(x => x.name === n); if (!t) return `<td class="faint">·</td>`;
       const pr = c.progress(t), st = status(t); return `<td class="mx-c" data-mx="${t.id}" style="background:${col(pr, st)}" title="${esc(t.name)} · ${pr}%">${st === "todo" ? `<span class="faint">0</span>` : pr}</td>`; }).join("")}
       <td><b>${fmtN(c.overall(ts))}%</b></td></tr>`; }).join("")}</tbody></table></div>`;
}
VIEWS.tasks.bind = function (p, v) {
  _tasksBind(p, v);
  $$("[data-tm]", v).forEach(b => b.onclick = () => { S.taskMode = b.dataset.tm; render(); });
  $$("details[data-k]", v).forEach(d => d.ontoggle = () => { S.tOpen[d.dataset.k] = d.open; });
  $$("summary [data-unit]", v).forEach(b => b.addEventListener("click", e => e.preventDefault()));
  const all = (o) => { $$("details[data-k]", v).forEach(d => { d.open = o; S.tOpen[d.dataset.k] = o; }); };
  const a = $("#tAll", v); if (a) a.onclick = () => all(true);
  const n = $("#tNone", v); if (n) n.onclick = () => all(false);
  $$("[data-mx]", v).forEach(td => td.onclick = () => { const t = p.tasks.find(x => x.id === td.dataset.mx); if (t) can("plan") ? editTask(t) : editLog(null, t.id); });
  const bu = $("#bulkU", v); if (bu) bu.onclick = () => bulkUnits(p);
  const mt = $("#multiT", v); if (mt) mt.onclick = () => tasksToUnits(p);
};

/* 🧱 Νέες θέσεις μαζικά (π.χ. Θέση 1 … Θέση 20) με εργασίες από υπάρχουσα θέση */
function bulkUnits(p) {
  modal(`<h2>🧱 Νέες θέσεις (μαζικά)</h2><div class="form">
    ${fld("Πρόθεμα", inp("pre", "Θέση ", "text"))}${fld("Από αριθμό", inp("a", 1, "number"))}${fld("Έως αριθμό", inp("b", 10, "number"))}
    ${fld("…ή ονόματα (ένα ανά γραμμή – αν γράψεις εδώ, αγνοείται το πρόθεμα)", `<textarea name="names" placeholder="Θέση Α&#10;Θέση Β"></textarea>`, true)}
    ${fld("Εργασίες από τη θέση (πρότυπο)", `<select name="src"><option value="">— χωρίς εργασίες —</option>${p.units.map(u => opt(u.id, `${u.name} (${p.tasks.filter(t => t.unit === u.id).length})`)).join("")}</select>`, true)}
    <label class="check full"><input type="checkbox" name="plan"> Κράτα και τις ημερομηνίες προγράμματος</label></div>
    <div class="acts"><button class="btn" onclick="closeModal()">Άκυρο</button><button class="btn primary" id="ok">🧱 Δημιουργία</button></div>`, b => {
    $("#ok", b).onclick = () => {
      let names = fv(b, "names").split("\n").map(x => x.trim()).filter(Boolean);
      if (!names.length) { const a = parseInt(fv(b, "a")), z = parseInt(fv(b, "b")); if (!(a <= z) || z - a > 300) return toast("⚠ Δώσε σωστό εύρος (έως 300)"); for (let i = a; i <= z; i++) names.push(fv(b, "pre") + i); }
      const ex = new Set(p.units.map(u => fold(u.name))); const dup = names.filter(n => ex.has(fold(n)));
      if (dup.length) return toast("⚠ Υπάρχουν ήδη: " + dup.slice(0, 4).join(", "));
      const src = p.units.find(u => u.id === fv(b, "src")), kp = fv(b, "plan");
      names.forEach(n => src ? copyUnitTo(p, src, n, kp) : p.units.push({ id: newId(), name: n }));
      closeModal(); commit(`🧱 Προστέθηκαν ${names.length} θέσεις`);
    };
  });
}
/* ➕ Ίδια εργασία σε πολλές θέσεις */
function tasksToUnits(p) {
  const cats = [...new Set(p.tasks.map(x => x.category).filter(Boolean))];
  modal(`<h2>➕ Εργασίες σε θέσεις</h2><div class="form">
    ${fld("Όνομα εργασίας *", inp("name", "", "text", 'placeholder="π.χ. Σκυροδέτηση θεμελίων"'), true)}
    ${fld("Κατηγορία", inp("category", "", "text", 'list="catl2"') + `<datalist id="catl2">${cats.map(x => `<option value="${esc(x)}">`).join("")}</datalist>`)}
    ${fld("Βάρος", inp("weight", 5, "number", 'min="0" max="100"'))}${fld("Ποσότητα ανά θέση", inp("qty", "", "number", 'step="any"'))}${fld("Μονάδα", inp("uom", "", "text", 'placeholder="m³"'))}
    ${fld("🗂 Επίπεδα (π.χ. ΕΚΣΚΑΦΗ › ΖΥΓΟΣ 3)", inp("path", ""), true)}
    <div class="full"><div class="row between"><b>Θέσεις</b><span><button class="btn small" type="button" id="sa">☑ Όλες</button><button class="btn small" type="button" id="sn">☐ Καμία</button></span></div>
      <div class="chk-list">${p.units.map(u => `<label class="check"><input type="checkbox" name="u_${u.id}"> ${esc(u.name)}</label>`).join("")}</div></div></div>
    <div class="acts"><button class="btn" onclick="closeModal()">Άκυρο</button><button class="btn primary" id="ok">➕ Προσθήκη</button></div>`, b => {
    $("#sa", b).onclick = () => $$('.chk-list input', b).forEach(x => x.checked = true);
    $("#sn", b).onclick = () => $$('.chk-list input', b).forEach(x => x.checked = false);
    $("#ok", b).onclick = () => {
      const name = fv(b, "name"); if (!name) return toast("✍ Γράψε όνομα εργασίας");
      const us = p.units.filter(u => fv(b, "u_" + u.id)); if (!us.length) return toast("☑ Διάλεξε θέσεις");
      let n = 0;
      us.forEach(u => { if (p.tasks.some(t => t.unit === u.id && fold(t.name) === fold(name))) return; n++;
        p.tasks.push({ id: newId(), unit: u.id, name, category: fv(b, "category"), weight: parseInt(fv(b, "weight")) || 0, uom: fv(b, "uom"), qty_total: num(fv(b, "qty")),
          start: "", end: "", progress: 0, plan_start: "", plan_end: "", notes: "", deps: [], checklist: [], photos: [], path: toPath(fv(b, "path")) }); });
      closeModal(); commit(n ? `➕ Η εργασία μπήκε σε ${n} θέσεις` : "Υπήρχε ήδη σε όλες");
    };
  });
}

/* ✏ θέση: + 📋 αντιγραφή θεμελίου */
const _editUnit = editUnit;
editUnit = function (u) {
  _editUnit(u); if (!u) return;
  const acts = $("#modal .acts"); if (!acts) return;
  const b = document.createElement("button"); b.className = "btn"; b.textContent = "📋 Αντιγραφή θεμελίου"; b.title = "Νέα θέση με τις ίδιες εργασίες (χωρίς πρόοδο)";
  acts.insertBefore(b, acts.querySelector('[onclick="closeModal()"]'));
  b.onclick = () => { const p = P(); closeModal();
    modal(`<h2>📋 Αντιγραφή «${esc(u.name)}»</h2><div class="form">${fld("Όνομα νέας θέσης", inp("name", u.name + " (2)"), true)}
      <label class="check full"><input type="checkbox" name="plan"> Κράτα τις ημερομηνίες προγράμματος</label></div>
      <div class="acts"><button class="btn" onclick="closeModal()">Άκυρο</button><button class="btn primary" id="ok">📋 Αντιγραφή</button></div>`, m => {
      $("#ok", m).onclick = () => { const n = fv(m, "name"); if (!n) return toast("Γράψε όνομα"); if (p.units.some(x => fold(x.name) === fold(n))) return toast("⚠ Υπάρχει ήδη");
        copyUnitTo(p, p.units.find(x => x.id === u.id), n, fv(m, "plan")); closeModal(); commit("📋 Η θέση αντιγράφηκε"); };
    });
  };
};

/* ✏ εργασία: + 📋 αντιγραφή + ↺ επαναφορά */
const _editTask = editTask;
editTask = function (t) {
  _editTask(t); if (!t) return;
  const acts = $("#modal .acts"); if (!acts) return;
  const ref = acts.querySelector('[onclick="closeModal()"]');
  const cp = document.createElement("button"); cp.className = "btn"; cp.textContent = "📋 Αντιγραφή"; cp.title = "Αντίγραφο της εργασίας (με ανάλυση & checklist) με νέο όνομα";
  const rs = document.createElement("button"); rs.className = "btn"; rs.textContent = "↺ Επαναφορά"; rs.title = "Σβήνει έναρξη / λήξη / πρόοδο";
  acts.insertBefore(cp, ref); if (t.start || t.end || +t.progress) acts.insertBefore(rs, ref);
  cp.onclick = () => { const p = P(); closeModal();
    modal(`<h2>📋 Αντιγραφή εργασίας</h2><div class="form">${fld("Νέο όνομα", inp("name", t.name + " (2)"), true)}
      ${fld("Θέση", `<select name="unit">${p.units.map(u => opt(u.id, u.name, u.id === t.unit)).join("")}</select>`, true)}</div>
      <div class="acts"><button class="btn" onclick="closeModal()">Άκυρο</button><button class="btn primary" id="ok">📋 Αντιγραφή</button></div>`, m => {
      $("#ok", m).onclick = () => { const n = cloneTask(t, fv(m, "unit"), true); n.name = fv(m, "name") || t.name; p.tasks.push(n); closeModal(); commit("📋 Η εργασία αντιγράφηκε"); };
    });
  };
  rs.onclick = async () => { closeModal();
    if (!await ask("↺ Επαναφορά εργασίας", `Να σβηστούν έναρξη, λήξη και πρόοδος της «${esc(t.name)}»;<br><span class="small muted">Το ημερολόγιο μένει.</span>`, "↺ Επαναφορά", "Άκυρο", true)) return;
    const x = P().tasks.find(y => y.id === t.id); if (!x) return; x.start = ""; x.end = ""; x.progress = 0; commit("↺ Η εργασία επανήλθε");
  };
};

/* ───────── 📊 Gantt: σύρε τη μπάρα (νέα έναρξη) ή την άκρη της (νέα διάρκεια) */
const _ganttBind = VIEWS.gantt.bind;
VIEWS.gantt.bind = function (p, v) {
  _ganttBind(p, v);
  if (!can("plan")) return;
  const hint = document.createElement("p"); hint.className = "faint small"; hint.textContent = "✋ Σύρε μια μπάρα για νέα έναρξη · την άκρη της για νέα διάρκεια (διακεκομμένη = πρόγραμμα)";
  $("#gbox", v).after(hint);
  const box = $("#gbox", v);
  box.addEventListener("pointerdown", ev => {
    const r = ev.target.closest("[data-gp],[data-ga]"); if (!r) return;
    const svg = r.ownerSVGElement, dw = +svg.dataset.dw, d0 = pdate(svg.dataset.d0);
    const plan = r.hasAttribute("data-gp"), t = p.tasks.find(x => x.id === (r.dataset.gp || r.dataset.ga)); if (!t) return;
    const k0 = plan ? "plan_start" : "start", k1 = plan ? "plan_end" : "end";
    if (!plan && !t.end) return toast("Η πραγματική μπάρα σύρεται όταν η εργασία έχει τελειώσει – άλλαξε το πρόγραμμα");
    const bx = r.getBoundingClientRect(), edge = ev.clientX > bx.right - 10;
    const x0 = ev.clientX, s0 = pdate(t[k0]), e0 = pdate(t[k1]); let dd = 0;
    const ghost = r.cloneNode(); ghost.setAttribute("fill", "var(--primary)"); ghost.setAttribute("opacity", ".45"); ghost.removeAttribute("stroke-dasharray"); r.after(ghost);
    const X = +r.getAttribute("x"), Wd = +r.getAttribute("width");
    ev.preventDefault(); box.setPointerCapture(ev.pointerId);
    const mv = e => { dd = Math.round((e.clientX - x0) / dw);
      if (edge) ghost.setAttribute("width", Math.max(dw, Wd + dd * dw)); else ghost.setAttribute("x", X + dd * dw); };
    const up = () => { box.removeEventListener("pointermove", mv); box.removeEventListener("pointerup", up); box.removeEventListener("pointercancel", up); ghost.remove();
      if (!dd) return;
      if (edge) { const ne = addDays(e0, dd); if (ne < s0) return toast("⚠ Η λήξη δεν μπορεί να είναι πριν την έναρξη"); t[k1] = iso(ne); }
      else { t[k0] = iso(addDays(s0, dd)); t[k1] = iso(addDays(e0, dd)); }
      commit(`📊 ${t.name}: ${fmtD(t[k0])} → ${fmtD(t[k1])}`);
    };
    box.addEventListener("pointermove", mv); box.addEventListener("pointerup", up); box.addEventListener("pointercancel", up);
  });
};

/* ───────── 🏗 Στοιχεία έργου: 🖼 λογότυπα & ✍ υπογραφές (εικόνες) – ίδια αρχεία με το PC */
const IMG_SLOTS = [["logo", "🏢 Λογότυπο αναδόχου (δεξιά)"], ["client_logo", "🏛 Λογότυπο κυρίου του έργου (αριστερά)"],
  ["sig.left", "✍ Υπογραφή πελάτη"], ["sig.admie", "✍ Υπογραφή ΑΔΜΗΕ"], ["sig.right", "✍ Υπογραφή αναδόχου"]];
const slotGet = (p, k) => k.startsWith("sig.") ? ((p.sig || {})[k.slice(4)] || {}).img || "" : p[k] || "";
const slotSet = (p, k, v) => { if (k.startsWith("sig.")) { p.sig = p.sig || {}; (p.sig[k.slice(4)] = p.sig[k.slice(4)] || {}).img = v; } else p[k] = v; };
async function thumb(img, rel) {
  try { const r = await fetch(serverUrl() + "/files/" + rel.split("/").map(encodeURIComponent).join("/"), { headers: { "X-PIN": S.cfg.pin || "" } });
    if (r.ok) img.src = URL.createObjectURL(await r.blob()); else img.alt = "—"; } catch (e) { img.alt = "—"; }
}
const _projHtml = VIEWS.project.html, _projBind = VIEWS.project.bind;
VIEWS.project.html = function (p) {
  const h = _projHtml(p).replace('<p class="faint small">Οι εικόνες υπογραφών/λογότυπα μπαίνουν από το πρόγραμμα PC.</p>', "");
  if (!isServer()) return h;
  return h + `<div class="card" style="margin-top:14px"><h2>🖼 Λογότυπα & υπογραφές (στο ημερήσιο φύλλο)</h2>
    <div class="img-slots">${IMG_SLOTS.map(([k, l]) => { const rel = slotGet(p, k);
      return `<div class="img-slot"><div class="small"><b>${l}</b></div><div class="img-box">${rel ? `<img data-th="${esc(rel)}" alt="">` : `<span class="faint small">— κενό —</span>`}</div>
        ${can("plan") ? `<div class="row"><button class="btn small" data-up="${k}">📷 ${rel ? "Αλλαγή" : "Ανέβασμα"}</button>${rel ? `<button class="btn small" data-rm="${k}">✖</button>` : ""}</div>` : ""}</div>`; }).join("")}</div>
    <p class="faint small">PNG/JPG, καλύτερα με διάφανο φόντο. Φαίνονται σε όλες τις συσκευές και στο PDF του PC.</p></div>`;
};
VIEWS.project.bind = function (p, v) {
  _projBind(p, v);
  $$("[data-th]", v).forEach(i => thumb(i, i.dataset.th));
  $$("[data-up]", v).forEach(b => b.onclick = async () => {
    const f = await pickFile("image/*"); if (!f) return;
    const ext = (f.name.split(".").pop() || "png").toLowerCase().replace(/[^a-z0-9]/g, "") || "png";
    const rel = `photos/${p.id}/brand/${b.dataset.up.replace(".", "_")}_${newId().slice(0, 6)}.${ext}`;
    try { toast("⏳ Ανεβαίνει…"); await uploadFile(rel, f); slotSet(p, b.dataset.up, rel); commit("🖼 Αποθηκεύτηκε"); } catch (e) { toast(e.message); }
  });
  $$("[data-rm]", v).forEach(b => b.onclick = () => { slotSet(p, b.dataset.rm, ""); commit("✖ Αφαιρέθηκε"); });
};

/* ───────── 🦺 H&S: 📎 αρχεία ανά απαίτηση (ανέβασμα & άνοιγμα, όπως «📎 Επισύναψη» του PC) */
const _editHs = editHs;
editHs = function (p, id) {
  _editHs(p, id);
  const hs = hsRoot(p), it = hs.items.find(x => x.id === id); if (!it || !isServer()) return;
  $$("#modal [data-r]").forEach(c => {
    const n = c.dataset.r, d = (it.docs || {})[n] || {}; if (d.auto) return;
    const span = [...c.querySelectorAll(".small.faint")].find(x => x.textContent.includes("📎")); if (span) span.remove();
    const row = document.createElement("div"); row.className = "row"; row.style.marginTop = "6px";
    row.innerHTML = (d.files || []).map((f, i) => `<button class="btn small" type="button" data-hf="${i}">📂 ${esc(f.split("/").pop().replace(/^[0-9a-f]{6}_/, ""))}</button>`).join("")
      + (can("hs") ? `<button class="btn small" type="button" data-ha>📎 Επισύναψη</button>` : "");
    c.appendChild(row);
    $$("[data-hf]", row).forEach(b => b.onclick = () => openServerFile(d.files[+b.dataset.hf]));
    const ha = $("[data-ha]", row); if (ha) ha.onclick = async () => {
      const f = await pickFile("*/*"); if (!f) return;
      const rel = `photos/${p.id}/hs/${newId().slice(0, 6)}_${safeName(f.name)}`;
      try { toast("⏳ Ανεβαίνει…"); await uploadFile(rel, f);
        it.docs = it.docs || {}; const dd = it.docs[n] = it.docs[n] || {}; (dd.files = dd.files || []).push(rel); dd.ok = true;
        closeModal(); commit("📎 Επισυνάφθηκε"); editHs(P(), id);
      } catch (e) { toast(e.message); }
    };
  });
};
