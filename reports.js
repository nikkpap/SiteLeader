/* SiteLeader web · 📄 Αναφορές & εξαγωγές (από τον server, ίδιες με το PC) · 📥 εισαγωγή εργασιών από Excel
   Nikolaos K. Paridis (aka nikkpap) · ALU DEV TEAM */
"use strict";
/** 💾 Αρχείο προς τον χρήστη: browser → λήψη · μέσα στο APK → αποθήκευση & άνοιγμα/αποστολή από την εφαρμογή */
async function saveBlob(name, blob) {
  if (window.SLAndroid && SLAndroid.saveFile) {
    const b64 = await new Promise((res, rej) => { const r = new FileReader(); r.onload = () => res(String(r.result).split(",")[1]); r.onerror = rej; r.readAsDataURL(blob); });
    SLAndroid.saveFile(name, b64, blob.type || "application/octet-stream"); return;
  }
  const a = document.createElement("a"); a.href = URL.createObjectURL(blob); a.download = name; document.body.appendChild(a); a.click();
  setTimeout(() => { URL.revokeObjectURL(a.href); a.remove(); }, 2000);
}
async function serverExport(body, btn) {
  const old = btn ? btn.textContent : ""; if (btn) { btn.disabled = true; btn.textContent = "⏳ Δημιουργία…"; }
  try {
    const r = await fetch(serverUrl() + "/api/export", { method: "POST", cache: "no-store",
      headers: { "X-PIN": S.cfg.pin || "", ...devHeaders(), "Content-Type": "application/json" }, body: JSON.stringify(body) });
    const ct = r.headers.get("Content-Type") || "";
    if (!r.ok || ct.startsWith("application/json") && body.kind !== "json") {
      let m = ""; try { m = (await r.json()).msg; } catch (e) { } throw new Error(m || `Σφάλμα server (${r.status})`);
    }
    const name = decodeURIComponent(r.headers.get("X-Filename") || "SiteLeader");
    await saveBlob(name, await r.blob()); toast("✔ " + name);
  } catch (e) { toast(e.message.startsWith("Failed") ? "📡 Ο server δεν απαντά" : e.message); }
  finally { if (btn) { btn.disabled = false; btn.textContent = old; } }
}

VIEWS.reports = {
  html(p) {
    if (!isServer()) return `<h1>📄 Αναφορές & εξαγωγές</h1><div class="card empty">Οι αναφορές PDF / Excel φτιάχνονται από τον server.<br>
      Σύνδεσε τη συσκευή με τον server (⚙ Ρυθμίσεις).<br><br><button class="btn" onclick="exportCsv(P())">📄 CSV ημερολογίου (τοπικά)</button></div>`;
    const t0 = today(), w0 = iso(addDays(new Date(), -6));
    const units = (p.units || []);
    return `<h1>📄 Αναφορές & εξαγωγές</h1><p class="muted">Ίδιες με το πρόγραμμα του PC – τις φτιάχνει ο server και κατεβαίνουν εδώ.</p>
    <div class="grid cols-2">
     <div class="card"><h2>📄 Πλήρης αναφορά έργου (PDF)</h2><div class="form">
       ${units.length > 1 ? fld("Θέση / ζώνη", `<select name="unit">${opt("", "Όλο το έργο")}${units.map(u => opt(u.id, u.name)).join("")}</select>`, true) : ""}
       <label class="row small"><input type="checkbox" name="matrix" checked style="width:auto"> Πίνακας θέσεις × εργασίες</label>
       <label class="row small"><input type="checkbox" name="log" checked style="width:auto"> Ημερολόγιο</label>
       <label class="row small"><input type="checkbox" name="tn" checked style="width:auto"> Σημειώσεις εργασιών</label>
       <label class="row small"><input type="checkbox" name="ph" style="width:auto"> Φωτογραφίες</label></div>
       <button class="btn primary" data-x="full">📄 Δημιουργία PDF</button></div>
     <div class="card"><h2>📓 Ημερήσιο φύλλο ημερολογίου (PDF)</h2><div class="form">
       ${fld("Από", inp("d1", t0, "date"))}${fld("Έως", inp("d2", t0, "date"))}</div>
       <p class="faint small">Ένα φύλλο ανά ημέρα (έως 62), μορφή SiteDiary.</p><button class="btn primary" data-x="daily">📄 Δημιουργία PDF</button></div>
     <div class="card"><h2>📅 Εβδομαδιαία αναφορά (PDF)</h2><div class="form">
       ${fld("Από", inp("w1", w0, "date"))}${fld("Έως", inp("w2", t0, "date"))}
       <label class="row small"><input type="checkbox" name="wph" style="width:auto"> Με φωτογραφίες</label></div>
       <button class="btn primary" data-x="weekly">📅 Δημιουργία PDF</button></div>
     <div class="card"><h2>📊 Χρονοδιάγραμμα</h2><div class="form">
       ${units.length > 1 ? fld("Θέση / ζώνη", `<select name="gunit">${opt("", "Όλο το έργο")}${units.map(u => opt(u.id, u.name)).join("")}</select>`, true) : ""}</div>
       <div class="row"><button class="btn primary" data-x="gantt">📊 Gantt PDF</button></div></div>
     <div class="card"><h2>📗 Excel & αρχεία</h2><div class="row">
       <button class="btn" data-x="excel">📗 Έργο σε Excel</button>
       ${modOn("logistics", p) ? `<button class="btn" data-x="lg_xlsx">📦 Logistics σε Excel</button>` : ""}
       ${modOn("punch", p) ? `<button class="btn" data-x="punch">📌 Εκκρεμότητες PDF</button>` : ""}
       <button class="btn" data-x="json">🧾 Έργο σε JSON</button><button class="btn" data-x="sqlite">🗄 Βάση έργου (SQLite)</button><button class="btn" id="rCsv">📄 CSV ημερολογίου</button></div></div>
     ${can("plan") ? `<div class="card"><h2>📥 Εισαγωγή εργασιών από Excel</h2>
       <p class="muted small">Θέσεις, εργασίες, ποσότητες, ημερομηνίες προγράμματος – με το ίδιο πρότυπο του PC.</p>
       <label class="row small"><input type="checkbox" id="rChain" checked style="width:auto"> Αλυσίδα εξαρτήσεων (κάθε εργασία μετά την προηγούμενη της θέσης)</label>
       <div class="row"><button class="btn" data-x="template">📋 Κατέβασε το πρότυπο</button><button class="btn primary" id="rImp">📥 Εισαγωγή αρχείου .xlsx</button></div></div>
     <div class="card"><h2>📅 Χρονοδιάγραμμα MS Project / Primavera</h2>
       <p class="muted small">.mpp · .xml · .mpx · .xer – θέσεις, εργασίες, ημερομηνίες, βάρη από διάρκεια (ίδιο με το PC).
       ${p.schedule ? `Τελευταίο: <b>${esc(p.schedule.file || p.schedule.title || "")}</b>.` : ""} Το .mpp την 1η φορά θέλει 1–3΄ (ο server κατεβάζει Java).</p>
       <label class="row small"><input type="checkbox" id="rUpd"${p.schedule ? " checked" : ""} style="width:auto"> Ενημέρωση υπάρχοντος (κρατά πρόοδο & ημερολόγιο)</label>
       <label class="row small"><input type="checkbox" id="rEq" style="width:auto"> Ίσα βάρη (αντί για βάρη από τη διάρκεια)</label>
       <button class="btn primary" id="rSch">📅 Εισαγωγή χρονοδιαγράμματος</button></div>` : ""}
     ${can("diary_all") || can("plan") ? `<div class="card"><h2>📥 Ημερολόγιο από SiteDiary</h2>
       <p class="muted small">Βάση SiteDiary (.db / .sqlite) ή PDF ημερήσιου φύλλου SiteDiary / SiteLeader με ενσωματωμένα δεδομένα.</p>
       <button class="btn primary" id="rSd">📥 Επιλογή αρχείου</button></div>` : ""}
    </div>`;
  },
  bind(p, v) {
    const val = n => { const e = $(`[name="${n}"]`, v); return e ? (e.type === "checkbox" ? e.checked : e.value) : ""; };
    $$("[data-x]", v).forEach(b => b.onclick = () => {
      const k = b.dataset.x, body = { kind: k, project: p.id };
      if (k === "full") body.opts = { unit: val("unit") || null, matrix: val("matrix"), log: val("log"), task_notes: val("tn"), photos: val("ph") };
      if (k === "daily") { body.from = val("d1"); body.to = val("d2"); }
      if (k === "weekly") { body.from = val("w1"); body.to = val("w2"); body.photos = val("wph"); }
      if (k === "gantt") body.unit = val("gunit") || null;
      serverExport(body, b);
    });
    const csv = $("#rCsv", v); if (csv) csv.onclick = () => exportCsv(p);
    const sch = $("#rSch", v); if (sch) sch.onclick = async () => {
      const f = await new Promise(res => { const i = document.createElement("input"); i.type = "file"; i.accept = ".mpp,.xml,.mpx,.xer,.mpt"; i.onchange = () => res(i.files[0]); i.click(); });
      if (!f) return;
      if (!await ask("📅 Χρονοδιάγραμμα", `Εισαγωγή του <b>${esc(f.name)}</b> στο έργο «${esc(p.name)}»;`, "📅 Εισαγωγή")) return;
      sch.disabled = true; sch.textContent = "⏳ Επεξεργασία…";
      try {
        if (S.cfg.dirty) await syncNow();
        const ctl = new AbortController(); setTimeout(() => ctl.abort(), 600000);
        const r = await fetch(serverUrl() + "/api/import/schedule?" + new URLSearchParams({ project: p.id, name: f.name, update: $("#rUpd", v).checked ? "1" : "0", weights: $("#rEq", v).checked ? "equal" : "dur" }),
          { method: "POST", signal: ctl.signal, headers: { "X-PIN": S.cfg.pin || "", ...devHeaders(), "Content-Type": "application/octet-stream" }, body: f });
        const j = await r.json(); toast(j.msg); if (j.ok) { S.sentSig = null; await syncNow(true); }
      } catch (e) { toast(e.name === "AbortError" ? "⏱ Πήρε πολύ – ξαναδοκίμασε" : e.message); }
      sch.disabled = false; sch.textContent = "📅 Εισαγωγή χρονοδιαγράμματος";
    };
    const sd = $("#rSd", v); if (sd) sd.onclick = async () => {
      const f = await new Promise(res => { const i = document.createElement("input"); i.type = "file"; i.accept = ".db,.sqlite,.sqlite3,.pdf"; i.onchange = () => res(i.files[0]); i.click(); });
      if (!f) return;
      const send = async extra => { const r = await fetch(serverUrl() + "/api/import/sitediary?" + new URLSearchParams({ project: p.id, name: f.name, ...extra }),
        { method: "POST", headers: { "X-PIN": S.cfg.pin || "", ...devHeaders(), "Content-Type": "application/octet-stream" }, body: f }); return r.json(); };
      sd.disabled = true; sd.textContent = "⏳ …";
      try {
        if (S.cfg.dirty) await syncNow();
        let j = await send({});
        if (j.ok && j.projects) {
          if (!j.projects.length) { toast("Η βάση δεν έχει έργα"); return; }
          const pick = await new Promise(res => modal(`<h2>📥 Ποιο έργο του SiteDiary;</h2><div class="stack">${j.projects.map(x => `<button class="btn" data-sd="${esc(x.id)}">${esc(x.name)} <span class="muted small">(${x.n} φύλλα)</span></button>`).join("")}</div>
            <div class="acts"><button class="btn" id="sdNo">Άκυρο</button></div>`, b => { $$("[data-sd]", b).forEach(x => x.onclick = () => { closeModal(); res(x.dataset.sd); }); $("#sdNo", b).onclick = () => { closeModal(); res(null); }; }));
          if (!pick) return;
          j = await send({ sd: pick });
        }
        toast(j.msg); if (j.ok) { S.sentSig = null; await syncNow(true); }
      } catch (e) { toast(e.message); }
      finally { sd.disabled = false; sd.textContent = "📥 Επιλογή αρχείου"; }
    };
    const imp = $("#rImp", v); if (imp) imp.onclick = () => {
      const i = document.createElement("input"); i.type = "file"; i.accept = ".xlsx,application/vnd.openxmlformats-officedocument.spreadsheetml.sheet";
      i.onchange = async () => {
        const f = i.files[0]; if (!f) return;
        if (!await ask("📥 Εισαγωγή από Excel", `Να προστεθούν οι εργασίες του <b>${esc(f.name)}</b> στο έργο «${esc(p.name)}»;`, "📥 Εισαγωγή")) return;
        imp.disabled = true; imp.textContent = "⏳ …";
        try {
          if (S.cfg.dirty) await syncNow();
          const r = await fetch(serverUrl() + "/api/import/excel?" + new URLSearchParams({ project: p.id, chain: $("#rChain", v).checked ? "1" : "0" }),
            { method: "POST", headers: { "X-PIN": S.cfg.pin || "", ...devHeaders(), "Content-Type": "application/octet-stream" }, body: f });
          const j = await r.json(); toast(j.msg || (j.ok ? "✔" : "✖")); if (j.ok) { S.sentSig = null; await syncNow(true); }
        } catch (e) { toast(e.message); }
        imp.disabled = false; imp.textContent = "📥 Εισαγωγή αρχείου .xlsx";
      };
      i.click();
    };
  }
};
if (S.view === "reports") render();
