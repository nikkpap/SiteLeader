/* SiteLeader web · 🛠 Διαχείριση (ό,τι επιτρέπει ο ρόλος)
   χρήστες & κωδικοί · ο κωδικός μου · modules έργων · ☁ cloud (σύνδεση χωρίς PC) · server (εντολές, NAS Manager) · backup
   Ίδια endpoints με το Android (/api/manage, /api/users/*, /api/cloud/*, /api/server/*).
   Nikolaos K. Paridis (aka nikkpap) · ALU DEV TEAM */
"use strict";
const CAP_TXT = [["diary", "Ημερολόγιο"], ["diary_all", "Διόρθωση εγγραφών άλλων"], ["plan", "Δομή · εργασίες · modules"], ["hs", "H&S"],
  ["reports", "Αναφορές"], ["users", "Χρήστες · συσκευές · cloud"], ["server", "Server · ενημερώσεις"]];
const stripAnsi = s => String(s || "").replace(/\x1b\[[0-9;]*[A-Za-z]/g, "");

async function apiBlob(path) {
  const r = await fetch(serverUrl() + path, { headers: { "X-PIN": S.cfg.pin || "", ...devHeaders() }, cache: "no-store" });
  if (!r.ok) { let m = ""; try { m = (await r.json()).msg; } catch (e) { } throw new Error(m || `Σφάλμα server (${r.status})`); }
  return r.blob();
}

VIEWS.admin = {
  html() {
    return `<div class="row between"><h1>🛠 Διαχείριση</h1><button class="btn" id="adRe">🔄 Ανανέωση</button></div>
      <div id="adBox"><div class="card empty">⏳ Φόρτωση…</div></div>`;
  },
  async bind(p, v) {
    $("#adRe", v).onclick = () => render();
    const box = $("#adBox", v);
    let m;
    try { m = await api("/api/manage"); } catch (e) { box.innerHTML = `<div class="card empty">✖ ${esc(e.message)}</div>`; return; }
    if (!box.isConnected) return;                       // ο χρήστης πήγε αλλού στο μεταξύ
    S.mg = m;
    const me = m.me || {}, adm = !!m.admin, cs = me.caps || [];
    const hasU = !!m.users, hasP = !!m.projects, hasS = !!m.server, mgr = hasU || adm;
    box.innerHTML = `<div class="grid cols-2">
      <div class="card"><h2>👤 ${esc(me.full_name || me.name || "Εγώ")}${me.title ? " · " + esc(me.title) : ""}</h2>
        <p class="small" style="margin-top:-6px">${me.name ? "Χρήστης: <b>" + esc(me.name) + "</b> · " : ""}${esc(me.label || "")}</p>
        <p class="muted small">${adm ? "👑 Admin: όλες οι λειτουργίες, από οποιαδήποτε συσκευή." : "Βλέπεις ό,τι επιτρέπει ο ρόλος σου:"}</p>
        ${CAP_TXT.map(([c, t]) => `<div class="small">${adm || cs.includes(c) ? "✔" : "—"} ${t}</div>`).join("")}
        ${me.name ? `<div class="row" style="margin-top:12px"><button class="btn" id="adProf">👤 Ονοματεπώνυμο & τίτλος</button><button class="btn" id="adPw">🔑 Αλλαγή του κωδικού μου</button></div>` : ""}</div>
      ${hasS ? serverCard(m) : ""}
      ${hasU ? `<div class="card" style="grid-column:1/-1"><div class="row between"><h2>👥 Χρήστες & κωδικοί</h2>
        <button class="btn primary" id="adNew">➕ Νέος χρήστης</button></div><div class="tbl-wrap"><table class="tbl">
        <tr><th>Όνομα</th><th>Ρόλος</th><th>Κωδικός</th><th>Modules</th><th>Επικοινωνία</th><th></th></tr>
        ${m.users.map(u => `<tr${u.active === false ? ' style="opacity:.55"' : ""}><td><b>${esc(u.name)}</b>${u.full_name || u.title ? `<div class="faint small">${esc([u.full_name, u.title].filter(Boolean).join(" · "))}</div>` : ""}${u.owner ? ' <span class="chip">👑</span>' : ""}${u.active === false ? ' <span class="chip">⏸ ανενεργός</span>' : ""}</td>
          <td>${esc(u.label)}</td><td>${u.has_pw ? "✔" : '<span style="color:var(--bad)">⚠ χωρίς</span>'}</td>
          <td class="small">${u.mods == null ? "όλα" : u.mods.length ? u.mods.map(k => esc((m.modules.find(x => x.key === k) || {}).title || k)).join(", ") : "κανένα"}</td>
          <td class="small">${esc([u.phone, u.email].filter(Boolean).join(" · "))}</td>
          <td><button class="btn small" data-ue="${esc(u.id)}">✏</button></td></tr>`).join("")}</table></div></div>` : ""}
      ${hasP ? `<div class="card" style="grid-column:1/-1"><h2>🧩 Modules έργων</h2><p class="muted small">Τι χρησιμοποιεί κάθε έργο (ισχύει για όλους).</p>
        <div class="tbl-wrap"><table class="tbl"><tr><th style="min-width:240px">Module</th>${m.projects.map(pp => `<th style="text-align:center"><div title="${esc(pp.name)}" style="max-width:220px;margin:auto;overflow:hidden;text-overflow:ellipsis;white-space:nowrap">${esc(pp.name)}</div></th>`).join("")}</tr>
        ${m.modules.map(md => `<tr><td><b>${esc(md.title)}</b><div class="small muted">${esc(md.desc)}</div></td>${m.projects.map(pp =>
          `<td style="text-align:center"><input type="checkbox" data-mp="${esc(pp.id)}" data-mk="${esc(md.key)}"${(pp.modules || {})[md.key] ? " checked" : ""} style="width:22px;height:22px"></td>`).join("")}</tr>`).join("")}
        </table></div></div>` : ""}
      ${hasS ? `<div class="card"><h2>📧 Αυτόματα email</h2><div id="adMail">⏳</div></div>` : ""}
      ${hasU ? `<div class="card"><h2>📨 Προσκλήσεις & 🌍 Tailscale</h2><div id="adInv"></div></div>` : ""}
      ${mgr ? `<div class="card"><h2>☁ Cloud αρχείων</h2><div id="adCloud">⏳</div></div>
        <div class="card"><h2>💾 Backup & 📱 συσκευές</h2><p class="muted small">Το πιο πρόσφατο πλήρες backup του server (zip).</p>
          <div class="row"><button class="btn" id="adBk">💾 Λήψη backup</button><button class="btn" onclick="go('audit')">🕵 Ιστορικό & συσκευές</button></div></div>` : ""}
    </div>`;
    const pw = $("#adPw", v); if (pw) pw.onclick = myPasswordDlg;
    const pf = $("#adProf", v); if (pf) pf.onclick = () => myProfileDlg(me);
    const nw = $("#adNew", v); if (nw) nw.onclick = () => userDlg({ id: "", role: "site_engineer", active: true }, m);
    $$("[data-ue]", v).forEach(b => b.onclick = () => userDlg(m.users.find(u => u.id === b.dataset.ue), m));
    $$("[data-mp]", v).forEach(cb => cb.onchange = async () => {
      try {
        const r = await api("/api/project/modules", { project: cb.dataset.mp, key: cb.dataset.mk, on: cb.checked });
        if (!r.ok) { cb.checked = !cb.checked; toast("✖ " + r.msg); } else { toast("✔ " + (cb.checked ? "ON" : "OFF")); syncNow(); }
      } catch (e) { cb.checked = !cb.checked; toast(e.message); }
    });
    const bk = $("#adBk", v); if (bk) bk.onclick = async () => {
      bk.disabled = true; bk.textContent = "⏳ Λήψη…";
      try { await saveBlob(`SiteLeader-backup-${today()}.zip`, await apiBlob("/api/backup")); }
      catch (e) { toast(e.message); }
      bk.disabled = false; bk.textContent = "💾 Λήψη backup";
    };
    if (mgr) cloudBox($("#adCloud", v));
    if (hasS) mailBox($("#adMail", v));
    if (hasU) inviteBox($("#adInv", v), m);
    bindServer(v, m);
  }
};

function serverCard(m) {
  const st = m.server, up = st.uptime || 0, cl = st.cloud || {};
  const groups = {}; (m.cmds || []).forEach(c => (groups[c.group] = groups[c.group] || []).push(c));
  return `<div class="card" style="grid-column:1/-1"><h2>🖥 Server</h2>
    <div class="small">Έκδοση <b>v${esc(st.version)}</b> · ${esc(st.host)} · ${esc(st.kind || "")}</div>
    <div class="small">Σε λειτουργία ${up > 86400 ? Math.floor(up / 86400) + " ημ. " : ""}${Math.floor(up % 86400 / 3600)} ώρ. · ${st.projects} έργα</div>
    <div class="small">☁ ${cl.on ? "✔ " + esc(cl.state || "") + (cl.pending ? ` · ${cl.pending} σε αναμονή` : "") : "— κλειστό"}</div>
    ${st.manager ? `<div class="row" style="margin:10px 0"><a class="btn primary" href="${esc(st.manager)}" target="_blank" rel="noopener">🗄 NAS Manager</a></div>` : ""}
    ${Object.entries(groups).map(([g, cs]) => `<div class="small muted" style="margin-top:10px">${esc(g)}</div><div class="row">${cs.map(c =>
      `<button class="btn small" data-cmd="${esc(c.id)}" title="${esc(c.tip || "")}">${esc(c.title)}</button>`).join("")}</div>`).join("")}</div>`;
}
function bindServer(v, m) {
  $$("[data-cmd]", v).forEach(b => b.onclick = async () => {
    const c = (m.cmds || []).find(x => x.id === b.dataset.cmd);
    if (c.confirm && !await ask(c.title, esc(c.confirm), "✔ Ναι")) return;
    try {
      const r = await api("/api/server/run", { id: c.id });
      if (!r.ok) return toast("✖ " + r.msg);
      jobDlg(c.title, r.job.id);
    } catch (e) { toast(e.message); }
  });
}
function jobDlg(title, id) {
  modal(`<h2>${esc(title)}</h2><pre id="jobOut" style="max-height:60vh;overflow:auto;white-space:pre-wrap;font-size:12px;background:#0b1220;color:#cfe3ff;padding:10px;border-radius:8px">⏳ …</pre>
    <div class="acts"><button class="btn primary" onclick="closeModal()">Κλείσιμο</button></div>`, async b => {
    const out = $("#jobOut", b); let off = 0, txt = "";
    for (let i = 0; i < 900 && !$("#modal").hidden; i++) {
      try {
        const r = await api(`/api/server/job?id=${encodeURIComponent(id)}&off=${off}`);
        txt += stripAnsi(r.text); off = r.off ?? off; out.textContent = txt || "⏳ …"; out.scrollTop = 1e9;
        if (!r.ok) { out.textContent += "\n" + (r.msg || ""); break; }
        if (r.job && r.job.done) { out.textContent += "\n✔ Τέλος"; break; }
      } catch (e) { out.textContent += "\n" + e.message; break; }
      await new Promise(r => setTimeout(r, 1000));
    }
  });
}

function myProfileDlg(me) {
  modal(`<h2>👤 Το προφίλ μου</h2><div class="form">
    ${fld("Ονοματεπώνυμο", inp("full_name", me.full_name || "", "text", 'placeholder="π.χ. Νικόλαος Παρίδης"'), true)}
    ${fld("Τίτλος / θέση", inp("title", me.title || "", "text", 'placeholder="π.χ. Site Manager"'), true)}</div>
    <p class="muted small">Φαίνονται στο μενού και στο «✍ ποιος έγραψε» του ημερολογίου, σε όλες τις συσκευές σου.</p>
    <div class="acts"><button class="btn" onclick="closeModal()">Άκυρο</button><button class="btn primary" id="prGo">✔ Αποθήκευση</button></div>`, b => {
    $("#prGo", b).onclick = async () => {
      try {
        const r = await api("/api/me/profile", { full_name: fv(b, "full_name"), title: fv(b, "title") });
        if (!r.ok) return toast("✖ " + r.msg);
        S.me = { ...S.me, ...r.me }; closeModal(); toast("✔ Αποθηκεύτηκε"); render();
      } catch (e) { toast(e.message); }
    };
  });
}

function myPasswordDlg() {
  modal(`<h2>🔑 Ο κωδικός μου</h2><div class="form">
    ${fld("Τρέχων κωδικός", inp("old", "", "password", 'autocomplete="current-password"'), true)}
    ${fld("Νέος κωδικός", inp("n1", "", "password", 'autocomplete="new-password"'), true)}
    ${fld("Ξανά ο νέος", inp("n2", "", "password", 'autocomplete="new-password"'), true)}</div>
    <p class="muted small">PIN 4–8 ψηφία ή κωδικός 6+ χαρακτήρων (γράμματα, αριθμοί, σύμβολα).</p>
    <div class="acts"><button class="btn" onclick="closeModal()">Άκυρο</button><button class="btn primary" id="pwGo">✔ Αλλαγή</button></div>`, b => {
    $("#pwGo", b).onclick = async () => {
      if (fv(b, "n1") !== fv(b, "n2")) return toast("Οι δύο νέοι κωδικοί διαφέρουν");
      try { const r = await api("/api/me/password", { old: fv(b, "old"), new: fv(b, "n1") }); toast(r.msg); if (r.ok) closeModal(); }
      catch (e) { toast(e.message); }
    };
  });
}

function genPw() {
  const a = "abcdefghjkmnpqrstuvwxyzABCDEFGHJKLMNPQRSTUVWXYZ23456789", r = crypto.getRandomValues(new Uint32Array(10));
  return Array.from(r, x => a[x % a.length]).join("");
}
function userDlg(u, m) {
  const isNew = !u.id, adm = !!m.admin;
  const all = u.mods == null;
  modal(`<h2>${isNew ? "➕ Νέος χρήστης" : "✏ " + esc(u.name)}</h2><div class="form">
    ${fld("👤 Όνομα χρήστη (για είσοδο)", inp("name", u.name || "", "text", 'autocomplete="off" autocapitalize="off" placeholder="π.χ. nikkpap"'), true)}
    ${fld("Ονοματεπώνυμο", inp("full_name", u.full_name || "", "text", 'placeholder="π.χ. Νικόλαος Παρίδης"'))}${fld("Τίτλος / θέση", inp("title", u.title || "", "text", 'placeholder="π.χ. Site Manager"'))}
    ${fld("Ρόλος", `<select name="role">${m.roles.map(r => opt(r.key, r.label, r.key === u.role)).join("")}</select>`)}
    ${fld("Κατάσταση", `<select name="active">${opt("1", "✔ Ενεργός", u.active !== false)}${opt("0", "⏸ Ανενεργός (δεν μπαίνει)", u.active === false)}</select>`)}
    ${fld(isNew ? "🔑 Κωδικός" : "🔑 Νέος κωδικός (κενό = μένει ο ίδιος)", `<div class="row" style="flex-wrap:nowrap"><input type="text" name="pw" autocomplete="new-password" style="flex:1"><button type="button" class="btn small" id="uGen" title="Τυχαίος">🎲</button></div>`, true)}
    ${fld("📞 Τηλέφωνο", inp("phone", u.phone || "", "tel"))}${fld("✉ Email", inp("email", u.email || "", "email"))}
    ${adm ? `<div class="field full" id="uMods"><span>🧩 Modules που χρησιμοποιεί</span>
      <label class="row small"><input type="checkbox" name="allm"${all ? " checked" : ""} style="width:auto"> Όλα (και όσα έρθουν)</label>
      <div id="uModList" class="row"${all ? ' style="display:none"' : ""}>${m.modules.map(md => `<label class="row small" style="width:auto"><input type="checkbox" data-mod="${esc(md.key)}"${(u.mods || []).includes(md.key) ? " checked" : ""} style="width:auto"> ${esc(md.title)}</label>`).join("")}</div></div>` : ""}
    </div><p class="muted small">${esc(m.secret_hint || "")} · Τον κωδικό τον στέλνεις εσύ στον χρήστη.</p>
    <div class="acts">${isNew ? "" : `<button class="btn danger" id="uDel">🗑 Διαγραφή</button>`}<button class="btn" onclick="closeModal()">Άκυρο</button><button class="btn primary" id="uSave">✔ Αποθήκευση</button></div>`, b => {
    $("#uGen", b).onclick = () => { $('[name="pw"]', b).value = genPw(); };
    const am = $('[name="allm"]', b); if (am) am.onchange = () => { $("#uModList", b).style.display = am.checked ? "none" : ""; };
    const rs = $('[name="role"]', b), um = $("#uMods", b);
    const syncRole = () => { if (um) um.style.display = rs.value === "admin" ? "none" : ""; }; rs.onchange = syncRole; syncRole();
    $("#uSave", b).onclick = async () => {
      const body = { id: u.id || "", name: fv(b, "name"), role: fv(b, "role"), active: fv(b, "active") === "1", phone: fv(b, "phone"), email: fv(b, "email"), full_name: fv(b, "full_name"), title: fv(b, "title") };
      const pw = $('[name="pw"]', b).value; if (pw) body.password = pw;
      if (adm) body.mods = am.checked || body.role === "admin" ? null : $$("[data-mod]", b).filter(x => x.checked).map(x => x.dataset.mod);
      try {
        const r = await api("/api/users/save", body);
        if (!r.ok) return toast("✖ " + r.msg);
        closeModal(); toast(r.msg + (pw ? " · στείλε του/της τον κωδικό" : "")); syncNow(); render();
      } catch (e) { toast(e.message); }
    };
    const d = $("#uDel", b); if (d) d.onclick = async () => {
      if (!await ask("🗑 Διαγραφή χρήστη", `«${esc(u.name)}» – οι εγγραφές του/της μένουν· οι συσκευές του/της βγαίνουν.`, "🗑 Διαγραφή", "Άκυρο", true)) return;
      try { const r = await api("/api/users/delete", { id: u.id }); toast(r.msg); if (r.ok) { syncNow(); render(); } } catch (e) { toast(e.message); }
    };
  });
}

async function cloudBox(box) {
  let s;
  try { s = await api("/api/cloud"); } catch (e) { box.innerHTML = `<span class="muted">${esc(e.message)}</span>`; return; }
  if (!box.isConnected) return;
  box.innerHTML = `<div class="small">${s.on ? "✔ <b>" + esc(s.state || "συνδεδεμένο") + "</b>" : "— δεν είναι συνδεδεμένο"}${s.account ? " · " + esc(s.account) : ""}${s.root ? " · 📁 " + esc(s.root) : ""}${s.pending ? ` · ${s.pending} σε αναμονή` : ""}</div>
    ${s.state === "err" && s.msg ? `<div class="small" style="color:var(--warn)">⚠ ${esc(s.msg)}</div>` : ""}
    <div class="row" style="margin-top:10px"><button class="btn primary" data-ck="onedrive">🔗 OneDrive</button><button class="btn" data-ck="drive">🔗 Google Drive</button>
    ${s.on ? `<button class="btn" id="cNow">⬆ Ανέβασμα τώρα</button><button class="btn" id="cBk">♻ Backups στο cloud</button><button class="btn danger" id="cOff">■ Διακοπή</button>` : ""}</div>
    <div id="cMore"></div>`;
  $$("[data-ck]", box).forEach(b => b.onclick = () => cloudConnect(b.dataset.ck, box));
  const nowB = $("#cNow", box); if (nowB) nowB.onclick = async () => { try { toast((await api("/api/cloud/now", {})).msg); } catch (e) { toast(e.message); } };
  const off = $("#cOff", box); if (off) off.onclick = async () => {
    if (!await ask("■ Διακοπή cloud", "Τα αρχεία μένουν στο cloud· απλώς δεν ανεβαίνουν νέα.", "■ Διακοπή", "Άκυρο", true)) return;
    try { toast((await api("/api/cloud/off", {})).msg); cloudBox(box); } catch (e) { toast(e.message); }
  };
  const bk = $("#cBk", box); if (bk) bk.onclick = async () => {
    const more = $("#cMore", box); more.innerHTML = "⏳";
    try {
      const j = await api("/api/cloud/backups", {});
      more.innerHTML = (j.backups || []).length ? `<div class="stack" style="margin-top:8px">${j.backups.slice(0, 20).map(x => `<div class="row between small"><span>${esc(x.name)}</span>
        <button class="btn small" data-rs="${esc(x.name)}">♻ Επαναφορά</button></div>`).join("")}</div>` : `<p class="muted small">Κανένα backup στο cloud.</p>`;
      $$("[data-rs]", more).forEach(x => x.onclick = async () => {
        if (!await ask("♻ Επαναφορά", `Επαναφορά από «${esc(x.dataset.rs)}»; Τα τωρινά δεδομένα του server αντικαθίστανται (κρατιέται αντίγραφο ασφαλείας).`, "♻ Επαναφορά", "Άκυρο", true)) return;
        try { toast((await api("/api/cloud/restore", { name: x.dataset.rs }, 600000)).msg); syncNow(true); } catch (e) { toast(e.message); }
      });
    } catch (e) { more.innerHTML = `<p class="muted small">${esc(e.message)}</p>`; }
  };
}
/** ☁ Σύνδεση cloud χωρίς PC: το rclone τρέχει στον server· το login γίνεται σε αυτόν τον browser. */
async function cloudConnect(kind, box) {
  const name = kind === "onedrive" ? "OneDrive" : "Google Drive";
  const win = window.SLAndroid ? null : window.open("about:blank", "_blank");
  toast("⏳ Προετοιμασία…");
  let r;
  try { r = await api("/api/cloud/auth/start", { kind }, 240000); } catch (e) { if (win) win.close(); return toast(e.message); }
  if (!r.ok) { if (win) win.close(); return toast("✖ " + r.msg); }
  if (window.SLAndroid && SLAndroid.cloudLogin) { SLAndroid.cloudLogin(r.url); }        // 📱 μέσα στο APK: login σε παράθυρο της εφαρμογής
  else if (win) win.location = r.url; else window.open(r.url, "_blank");
  modal(`<h2>☁ Σύνδεση ${name}</h2>
    <ol class="small"><li>Στη νέα καρτέλα κάνε <b>login</b> και πάτα <b>«Αποδοχή / Allow»</b>.</li>
    <li>Στο τέλος η καρτέλα πάει σε σελίδα <b>localhost</b> που «δεν ανοίγει» – αυτό είναι σωστό.</li>
    <li><b>Αντέγραψε όλη τη διεύθυνση</b> εκείνης της σελίδας (ξεκινά με <code>http://localhost:53682/?…</code>) και κόλλησέ τη εδώ:</li></ol>
    <div class="form">${fld("Διεύθυνση", inp("u", "", "text", 'placeholder="http://localhost:53682/?code=…"'), true)}${fld("Φάκελος στο cloud", inp("root", "SiteLeader"), true)}</div>
    <div class="acts"><button class="btn" onclick="closeModal()">Άκυρο</button><button class="btn primary" id="cFin">✔ Ολοκλήρωση</button></div>`, b => {
    window.slCloudDone = url => { $('[name="u"]', b).value = url; $("#cFin", b).click(); };     // από το APK
    $("#cFin", b).onclick = async () => {
      const u = fv(b, "u"); if (!/code=/.test(u)) return toast("Η διεύθυνση πρέπει να έχει «code=»");
      const bt = $("#cFin", b); bt.disabled = true; bt.textContent = "⏳ Έλεγχος (έως 2΄)…";
      try {
        const j = await api("/api/cloud/auth/finish", { url: u, root: fv(b, "root") || "SiteLeader" }, 240000);
        toast((j.ok ? "✅ " : "✖ ") + j.msg); if (j.ok) { closeModal(); cloudBox(box); } else { bt.disabled = false; bt.textContent = "✔ Ολοκλήρωση"; }
      } catch (e) { toast(e.message); bt.disabled = false; bt.textContent = "✔ Ολοκλήρωση"; }
    };
  });
}

if (S.view === "admin") render();

/* ───────── 📧 αυτόματα email (εβδομαδιαία αναφορά · H&S) – ίδιες ρυθμίσεις με το PC */
async function mailBox(box) {
  let j; try { j = await api("/api/mail"); } catch (e) { box.innerHTML = `<span class="muted">${esc(e.message)}</span>`; return; }
  if (!box.isConnected) return;
  const m = j.mail, hours = [...Array(24).keys()];
  const sel = (n, list, cur) => `<select name="${n}">${list.map(([v, l]) => opt(v, l, String(v) === String(cur))).join("")}</select>`;
  box.innerHTML = `<div class="form">
    ${fld("Πάροχος", sel("preset", [["", "— επιλογή —"], ...Object.keys(j.presets).map(k => [k, k])], ""))}
    ${fld("SMTP server", inp("host", m.host))}${fld("Θύρα", inp("port", m.port, "number"))}
    ${fld("Ασφάλεια", sel("security", [["starttls", "STARTTLS"], ["ssl", "SSL"], ["none", "Καμία"]], m.security))}
    ${fld("Χρήστης (email)", inp("user", m.user, "email"))}${fld("Κωδικός" + (m.has_password ? " (κενό = ίδιος)" : ""), inp("password", "", "password", 'autocomplete="new-password"'))}
    ${fld("Αποστολέας (προαιρετικά)", inp("sender", m.sender, "email"), true)}</div>
    <p class="faint small">Gmail: χρειάζεται «κωδικός εφαρμογής» (Λογαριασμός Google → Ασφάλεια → Κωδικοί εφαρμογών).</p>
    <h3>📊 Εβδομαδιαία αναφορά</h3><label class="row small"><input type="checkbox" name="weekly_on"${m.weekly_on ? " checked" : ""} style="width:auto"> Ενεργή</label>
    <div class="form">${fld("Προς (κόμμα)", inp("weekly_to", m.weekly_to), true)}${fld("Ημέρα", sel("weekly_day", j.days.map((d, i) => [i, d]), m.weekly_day))}${fld("Ώρα", sel("weekly_hour", hours.map(h => [h, pad(h) + ":00"]), m.weekly_hour))}</div>
    <h3>🦺 H&S εκκρεμότητες</h3><label class="row small"><input type="checkbox" name="hs_on"${m.hs_on ? " checked" : ""} style="width:auto"> Ενεργό</label>
    <div class="form">${fld("Προς (κόμμα)", inp("hs_to", m.hs_to), true)}${fld("Ημέρα", sel("hs_day", j.days.map((d, i) => [i, d]), m.hs_day))}${fld("Ώρα", sel("hs_hour", hours.map(h => [h, pad(h) + ":00"]), m.hs_hour))}</div>
    <h3>📧 Ημερήσια σύνοψη «ποιος έκανε τι σήμερα»</h3><label class="row small"><input type="checkbox" name="activity_on"${m.activity_on ? " checked" : ""} style="width:auto"> Κάθε μέρα</label>
    <div class="form">${fld("Προς (κενό = όπως η εβδομαδιαία)", inp("activity_to", m.activity_to || ""), true)}${fld("Ώρα", sel("activity_hour", hours.filter(h => h >= 6).map(h => [h, pad(h) + ":00"]), m.activity_hour || 20))}</div>
    <div class="row" style="margin-top:8px"><button class="btn primary" id="mlSave">✔ Αποθήκευση</button><button class="btn" id="mlTest">✉ Δοκιμή</button>
    <button class="btn" id="mlW">📊 Στείλε εβδομαδιαία τώρα</button><button class="btn" id="mlH">🦺 Στείλε H&S τώρα</button></div>`;
  const val = n => { const e = $(`[name="${n}"]`, box); return e.type === "checkbox" ? e.checked : e.value; };
  $('[name="preset"]', box).onchange = e => { const pr = j.presets[e.target.value]; if (!pr) return; $('[name="host"]', box).value = pr[0]; $('[name="port"]', box).value = pr[1]; $('[name="security"]', box).value = pr[2]; };
  const body = () => Object.fromEntries(["host", "port", "security", "user", "password", "sender", "weekly_on", "weekly_to", "weekly_day", "weekly_hour", "hs_on", "hs_to", "hs_day", "hs_hour", "activity_on", "activity_to", "activity_hour"].map(k => [k, val(k)]));
  const run = async (path, b, btn) => { const o = btn.textContent; btn.disabled = true; btn.textContent = "⏳ …";
    try { toast((await api(path, b, 90000)).msg); } catch (e) { toast(e.message); } btn.disabled = false; btn.textContent = o; };
  $("#mlSave", box).onclick = e => run("/api/mail/save", body(), e.target);
  $("#mlTest", box).onclick = async e => { await api("/api/mail/save", body()).catch(() => { }); run("/api/mail/test", { to: val("user") }, e.target); };
  $("#mlW", box).onclick = e => run("/api/mail/now", { kind: "weekly" }, e.target);
  $("#mlH", box).onclick = e => run("/api/mail/now", { kind: "hs" }, e.target);
}

/* ───────── 📨 προσκλήσεις (ίδιο link με το PC: siteleader://connect) · 🌍 Tailscale */
function inviteBox(box, m) {
  const st = m.server || {}, urls = (st.urls || []).map(u => u.url).filter(Boolean);
  const pub = urls[0] || serverUrl(), ts = (st.urls || []).filter(u => u.kind === "tailscale").map(u => u.url);
  const proj = (P() || {}).name || "";
  box.innerHTML = `<p class="muted small">Στείλε στον συνεργάτη το μήνυμα: κατεβάζει την εφαρμογή, ανοίγει τη σύνδεση και μπαίνει με το όνομα + τον κωδικό που του έδωσες.</p>
    <div class="form">${fld("Για", `<select name="iu">${opt("", "— οποιονδήποτε —")}${(m.users || []).filter(u => u.active !== false).map(u => opt(u.name, u.name)).join("")}</select>`)}</div>
    <textarea id="invT" rows="9" style="width:100%;font-size:12px;margin-top:6px" readonly></textarea>
    <div class="row"><button class="btn primary" id="invCopy">📋 Αντιγραφή</button>${navigator.share ? `<button class="btn" id="invShare">📤 Αποστολή…</button>` : ""}</div>
    <h3 style="margin-top:14px">🌍 Tailscale</h3>
    <div class="small">${ts.length ? "Διευθύνσεις μέσω Tailscale: " + ts.map(u => `<code>${esc(u)}</code>`).join(" · ") : "Ο server δεν δηλώνει διεύθυνση Tailscale."}</div>
    <p class="faint small">Για νέο άτομο εκτός εταιρείας: <a href="https://login.tailscale.com/admin/machines" target="_blank" rel="noopener">Tailscale admin → Machines</a> → ⋯ του server → <b>Share…</b> → στείλε το link μαζί με την πρόσκληση.</p>`;
  const make = () => {
    const who = $('[name="iu"]', box).value;
    const q = new URLSearchParams({ url: pub, pin: "" }); if (ts.length) q.set("ts", ts.slice(0, 3).join(",")); if (st.host) q.set("host", st.host); if (proj) q.set("name", proj.slice(0, 60));
    $("#invT", box).value = [`🏗 Πρόσκληση στο SiteLeader${proj ? " – " + proj : ""}${who ? " για " + who : ""}`, "",
      "1️⃣ Κατέβασε την εφαρμογή Android:", "https://github.com/nikkpap/SiteLeader/releases/latest", "",
      `2️⃣ ${ts.length ? "Άνοιξε το Tailscale (για σύνδεση από παντού) και μετά " : ""}αντέγραψε ΟΛΟ αυτό το μήνυμα → SiteLeader → «📨 Επικόλληση πρόσκλησης».`,
      `3️⃣ Μπες με ${who ? "όνομα «" + who + "»" : "το όνομά σου"} και τον κωδικό που σου έδωσα.`, "",
      `🌐 Από browser: ${pub}/app/`, "", "siteleader://connect?" + q.toString()].join("\n");
  };
  make(); $('[name="iu"]', box).onchange = make;
  $("#invCopy", box).onclick = async () => { try { await navigator.clipboard.writeText($("#invT", box).value); toast("📋 Αντιγράφηκε"); } catch (e) { $("#invT", box).select(); document.execCommand("copy"); toast("📋 Αντιγράφηκε"); } };
  const sh = $("#invShare", box); if (sh) sh.onclick = () => navigator.share({ title: "SiteLeader", text: $("#invT", box).value }).catch(() => { });
}
