/* SiteLeader web · 📚 Βιβλιοθήκη εργασιών (ίδια με το PC): πακέτα ⚡ Υποσταθμός · ☀ Φωτοβολταϊκό · 🌬 Αιολικό · 🔋 BESS με on/off ανά έργο,
   αναζήτηση, επεξεργασία, και προσθήκη πολλών εργασιών σε πολλές θέσεις με αλυσίδα & αυτόματο πρόγραμμα.
   Nikolaos K. Paridis (aka nikkpap) · ALU DEV TEAM */
"use strict";
const PACK_CATS = ["⚡ Υποσταθμός", "☀ Φωτοβολταϊκό", "🌬 Αιολικό πάρκο", "🔋 BESS"];
const libOn = (p, x) => !(PACK_CATS.includes(x.category || "") && (p.lib_packs_off || []).includes(x.category));
const libMatch = (x, q) => { const h = fold([x.name, x.category, x.uom, ...(x.checklist || [])].join(" ")); return fold(q).split(/\s+/).filter(Boolean).every(w => h.includes(w)); };
function nextWork(d, mode, stops) { let x = new Date(d); for (let i = 0; i < 400 && !isWork(x, mode, stops); i++) x = addDays(x, 1); return x; }
function addWork(d, n, mode, stops) {           // ίδιο με το PC: n εργάσιμες μέρες από d (η d μετράει ως 1η)
  let x = nextWork(d, mode, stops), k = 1;
  while (k < Math.max(1, n)) { x = addDays(x, 1); if (isWork(x, mode, stops)) k++; }
  return x;
}

VIEWS.library = {
  html(p) {
    S.lib = S.lib || { q: "", cat: "", sel: [] };
    const lib = (S.data.library || []).filter(x => x && x.name);
    const cats = [...new Set(lib.map(x => x.category || ""))].sort((a, b) => a.localeCompare(b, "el"));
    const shown = lib.filter(x => libOn(p, x) && (!S.lib.cat || (x.category || "") === S.lib.cat) && (!S.lib.q || libMatch(x, S.lib.q)));
    const edit = can("plan");
    return `<div class="row between"><h1>📚 Βιβλιοθήκη εργασιών</h1>${edit ? `<button class="btn" id="lbNew">➕ Νέα εργασία βιβλιοθήκης</button>` : ""}</div>
    <div class="card"><b>Πακέτα για αυτό το έργο</b> <span class="muted small">(κλειστό = δεν φαίνεται εδώ)</span><div class="row" style="margin-top:6px">
      ${PACK_CATS.map(c => `<label class="chip" style="cursor:pointer"><input type="checkbox" data-pk="${esc(c)}"${(p.lib_packs_off || []).includes(c) ? "" : " checked"}${edit ? "" : " disabled"} style="width:auto"> ${esc(c)}</label>`).join("")}</div></div>
    <div class="grid cols-2" style="margin-top:12px">
     <div class="card"><div class="row"><input type="search" id="lbQ" placeholder="🔍 αναζήτηση (χωρίς τόνους)" value="${esc(S.lib.q)}" style="flex:1;min-width:160px">
       <select id="lbC" style="width:auto">${opt("", "Όλες οι κατηγορίες")}${cats.map(c => opt(c, c || "—", c === S.lib.cat)).join("")}</select></div>
       <div class="row small" style="margin:8px 0"><button class="btn small" id="lbAll">☑ Όλες</button><button class="btn small" id="lbNone">☐ Καμία</button>
       <span class="muted">${shown.length} εργασίες · επιλεγμένες: <b id="lbN">${S.lib.sel.length}</b></span></div>
       <div class="stack" style="max-height:60vh;overflow:auto">${shown.map(x => `<label class="row between" style="padding:6px 4px;border-bottom:1px solid var(--line);flex-wrap:nowrap">
         <span class="row" style="flex-wrap:nowrap;gap:8px"><input type="checkbox" data-ls="${esc(x.name)}"${S.lib.sel.includes(x.name) ? " checked" : ""} style="width:auto">
         <span><b>${esc(x.name)}</b><br><span class="small muted">${esc(x.category || "—")} · βάρος ${x.weight ?? 5} · ${x.days || 1} ημ.${x.uom ? " · " + esc(x.uom) : ""}${(x.checklist || []).length ? ` · ☑ ${x.checklist.length}` : ""}</span></span></span>
         ${edit ? `<button class="btn small" data-le="${esc(x.name)}" title="Επεξεργασία">✏</button>` : ""}</label>`).join("") || `<div class="empty">Καμία εργασία</div>`}</div></div>
     <div class="card"><h2>➕ Προσθήκη στο έργο</h2>${edit ? `
       <p class="muted small">Οι επιλεγμένες εργασίες μπαίνουν <b>με τη σειρά της λίστας</b> σε κάθε θέση που διαλέγεις.</p>
       <div class="field full"><span>Θέσεις / ζώνες</span><div class="stack" style="max-height:200px;overflow:auto">
         ${p.units.map(u => `<label class="row small"><input type="checkbox" data-lu="${u.id}" style="width:auto"> ${esc(u.name)}</label>`).join("")}</div>
         <input type="text" id="lbNewU" placeholder="➕ ή νέα θέση (όνομα)" style="margin-top:6px"></div>
       <div class="form">${fld("Έναρξη προγράμματος", inp("lbD", today(), "date"))}${fld("Μετατόπιση ανά θέση (ημέρες)", inp("lbOff", "0", "number", 'min="0" max="60"'))}</div>
       <label class="row small"><input type="checkbox" id="lbChain" checked style="width:auto"> Αλυσίδα (κάθε εργασία μετά την προηγούμενη)</label>
       <label class="row small"><input type="checkbox" id="lbPlan" checked style="width:auto"> Αυτόματο πρόγραμμα από τις ημέρες της βιβλιοθήκης</label>
       <label class="row small"><input type="checkbox" id="lbSkip" checked style="width:auto"> Παράλειψη όσων υπάρχουν ήδη στη θέση</label>
       <button class="btn primary big" id="lbAdd" style="width:100%;margin-top:10px">➕ Προσθήκη</button>` : `<p class="muted">Ο ρόλος σου δεν αλλάζει τη δομή του έργου.</p>`}</div>
    </div>`;
  },
  bind(p, v) {
    const keep = () => { S.lib.q = $("#lbQ", v).value; S.lib.cat = $("#lbC", v).value; };
    let tm; $("#lbQ", v).oninput = () => { clearTimeout(tm); tm = setTimeout(() => { keep(); render(); setTimeout(() => { const q = $("#lbQ"); if (q) { q.focus(); q.setSelectionRange(q.value.length, q.value.length); } }, 0); }, 250); };
    $("#lbC", v).onchange = () => { keep(); render(); };
    $$("[data-ls]", v).forEach(c => c.onchange = () => {
      const n = c.dataset.ls; S.lib.sel = S.lib.sel.filter(x => x !== n); if (c.checked) S.lib.sel.push(n); $("#lbN", v).textContent = S.lib.sel.length;
    });
    $("#lbAll", v).onclick = () => { $$("[data-ls]", v).forEach(c => { if (!c.checked) { c.checked = true; S.lib.sel.push(c.dataset.ls); } }); $("#lbN", v).textContent = S.lib.sel.length; };
    $("#lbNone", v).onclick = () => { S.lib.sel = []; render(); };
    $$("[data-pk]", v).forEach(c => c.onchange = () => {
      const off = new Set(p.lib_packs_off || []); c.checked ? off.delete(c.dataset.pk) : off.add(c.dataset.pk);
      p.lib_packs_off = [...off]; commit(`${c.checked ? "✔" : "—"} ${c.dataset.pk}`);
    });
    $$("[data-le]", v).forEach(b => b.onclick = e => { e.preventDefault(); libEdit((S.data.library || []).find(x => x.name === b.dataset.le)); });
    const nb = $("#lbNew", v); if (nb) nb.onclick = () => libEdit(null);
    const add = $("#lbAdd", v); if (!add) return;
    add.onclick = () => {
      const lib = S.data.library || [];
      const items = S.lib.sel.map(n => lib.find(x => x.name === n)).filter(Boolean);
      const order = $$("[data-ls]", v).map(c => c.dataset.ls);          // σειρά της λίστας
      items.sort((a, b) => (order.indexOf(a.name) + 1 || 1e9) - (order.indexOf(b.name) + 1 || 1e9));
      const units = $$("[data-lu]", v).filter(c => c.checked).map(c => c.dataset.lu);
      const nu = $("#lbNewU", v).value.trim();
      if (nu) { const u = { id: newId(), name: nu }; p.units.push(u); units.push(u.id); }
      if (!items.length || !units.length) return toast("Διάλεξε τουλάχιστον μία εργασία και μία θέση");
      const mode = +p.day_mode || 0, stops = new Set((p.stop_days || []).map(s => s.date));
      const base = nextWork(pdate($("[name=lbD]", v).value) || new Date(), mode, stops), off = Math.max(0, parseInt($("[name=lbOff]", v).value) || 0);
      const chain = $("#lbChain", v).checked, plan = $("#lbPlan", v).checked, skip = $("#lbSkip", v).checked;
      let added = 0;
      units.forEach((uid, k) => {
        const existing = Object.fromEntries(p.tasks.filter(t => t.unit === uid).map(t => [t.name, t]));
        let prev = null, d = k && off ? nextWork(addWork(base, off * k + 1, mode, stops), mode, stops) : base;
        for (const x of items) {
          if (skip && existing[x.name]) { prev = existing[x.name]; continue; }
          const t = { id: newId(), unit: uid, name: x.name, category: x.category || "", weight: parseInt(x.weight ?? 5) || 0, uom: x.uom || "",
            qty_total: num(x.qty), start: "", end: "", progress: 0, plan_start: "", plan_end: "", notes: "", deps: chain && prev ? [prev.id] : [],
            checklist: (x.checklist || []).map(c => ({ text: c, done: false })), photos: [] };
          if (plan) { const ps = nextWork(d, mode, stops), pe = addWork(ps, parseInt(x.days) || 1, mode, stops); t.plan_start = iso(ps); t.plan_end = iso(pe); d = nextWork(addDays(pe, 1), mode, stops); }
          p.tasks.push(t); prev = t; added++;
        }
      });
      S.lib.sel = []; commit(`➕ Προστέθηκαν ${added} εργασίες`); go("tasks");
    };
  }
};
function libEdit(x) {
  const isNew = !x; x = x || { name: "", category: "", weight: 5, uom: "", qty: 0, days: 1, checklist: [] };
  modal(`<h2>${isNew ? "➕ Νέα εργασία βιβλιοθήκης" : "✏ " + esc(x.name)}</h2><div class="form">
    ${fld("Όνομα", inp("name", x.name), true)}${fld("Κατηγορία", `<input type="text" name="category" list="lbCats" value="${esc(x.category || "")}">
      <datalist id="lbCats">${[...new Set([...PACK_CATS, ...(S.data.library || []).map(y => y.category || "")])].filter(Boolean).map(c => `<option value="${esc(c)}">`).join("")}</datalist>`)}
    ${fld("Βάρος (1–10)", inp("weight", x.weight ?? 5, "number", 'min="0" max="100"'))}${fld("Μονάδα", inp("uom", x.uom || ""))}
    ${fld("Ποσότητα (προεπιλογή)", inp("qty", x.qty || 0, "number", 'step="any"'))}${fld("Διάρκεια (εργάσιμες ημέρες)", inp("days", x.days || 1, "number", 'min="1"'))}
    ${fld("☑ Λίστα ελέγχου (μία γραμμή = ένα σημείο)", `<textarea name="cl" rows="5">${esc((x.checklist || []).join("\n"))}</textarea>`, true)}</div>
    <div class="acts">${isNew ? "" : `<button class="btn danger" id="lbDel">🗑 Διαγραφή</button>`}<button class="btn" onclick="closeModal()">Άκυρο</button><button class="btn primary" id="lbSave">✔ Αποθήκευση</button></div>`, b => {
    $("#lbSave", b).onclick = () => {
      const name = fv(b, "name"); if (!name) return toast("Γράψε όνομα");
      S.data.library = S.data.library || [];
      if (S.data.library.some(y => y !== x && fold(y.name) === fold(name))) return toast("Υπάρχει ήδη εργασία με αυτό το όνομα");
      const nx = { ...x, name, category: fv(b, "category"), weight: parseInt(fv(b, "weight")) || 0, uom: fv(b, "uom"), qty: num(fv(b, "qty")),
        days: Math.max(1, parseInt(fv(b, "days")) || 1), checklist: $('[name="cl"]', b).value.split("\n").map(s => s.trim()).filter(Boolean) };
      delete nx._u;
      if (isNew) S.data.library.push(nx); else S.data.library.splice(S.data.library.indexOf(x), 1, nx);
      closeModal(); commit("✔ Αποθηκεύτηκε στη βιβλιοθήκη");
    };
    const d = $("#lbDel", b); if (d) d.onclick = async () => {
      if (!await ask("🗑 Διαγραφή", `Να σβηστεί η «${esc(x.name)}» από τη βιβλιοθήκη; (οι εργασίες των έργων μένουν)`, "🗑 Διαγραφή", "Άκυρο", true)) return;
      S.data.library = S.data.library.filter(y => y !== x); commit("🗑 Διαγράφηκε από τη βιβλιοθήκη");
    };
  });
}
if (S.view === "library") render();
