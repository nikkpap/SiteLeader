/* SiteLeader web · modules όπως στο PC:
   🗺 Κάτοψη προόδου (pins: θέση / εργασία / φάση / ελεύθερο) + 📐 μετρήσεις (κλίμακα, μήκος, εμβαδόν, πλήθος)
   🗂 Σχέδια & αναθεωρήσεις · 💶 Επιμετρήσεις & 🧾 πιστοποιήσεις (τιμολόγιο, ποσότητες από ημερολόγιο / μετρήσεις, PDF)
   Ίδια δεδομένα με PC & κινητό (p.plan, p.measure, p.drawings, p.pay). Nikolaos K. Paridis (aka nikkpap) · ALU DEV TEAM */
"use strict";
NAV_MOD.plan = "plan"; NAV_MOD.drawings = "drawings"; NAV_MOD.pay = "pay";
(function addNav() {
  const at = NAV.findIndex(n => n[0] === "reports");
  NAV.splice(at, 0, ["plan", "🗺", "Κάτοψη"], ["drawings", "🗂", "Σχέδια"], ["pay", "💶", "Επιμετρήσεις"]);
})();

/* ───────── κοινά */
const sfold = s => fold(s).replace(/\s+/g, " ").trim();
const kindOf = n => sfold(String(n || "").replace(/\([^()]*\)\s*$/, ""));
async function uploadFile(rel, blob) {
  const r = await fetch(serverUrl() + "/api/file?" + new URLSearchParams({ path: rel }), { method: "POST",
    headers: { "X-PIN": S.cfg.pin || "", ...devHeaders(), "Content-Type": "application/octet-stream" }, body: blob });
  const j = await r.json().catch(() => ({})); if (!r.ok || !j.ok) throw new Error(j.msg || `Σφάλμα αποστολής (${r.status})`);
  return rel;
}
const safeName = s => String(s || "").normalize("NFC").replace(/[\\/:*?"<>|\s]+/g, "_").slice(0, 60) || "file";
function pickFile(accept) {
  return new Promise(res => { const i = document.createElement("input"); i.type = "file"; i.accept = accept; i.onchange = () => res(i.files[0] || null); i.click(); });
}
async function openServerFile(rel, name) {
  try { const r = await fetch(serverUrl() + "/files/" + rel.split("/").map(encodeURIComponent).join("/"), { headers: { "X-PIN": S.cfg.pin || "" } });
    if (!r.ok) throw new Error(r.status === 503 ? "☁ Το αρχείο είναι στο cloud και ο server δεν το βρίσκει τώρα" : "Δεν βρέθηκε το αρχείο");
    const b = await r.blob();
    if (window.SLAndroid || !/pdf|image/.test(b.type)) return saveBlob(name || rel.split("/").pop(), b);
    window.open(URL.createObjectURL(b), "_blank");
  } catch (e) { toast(e.message); }
}

/* ═════════ 🗺 ΚΑΤΟΨΗ ΠΡΟΟΔΟΥ + 📐 ΜΕΤΡΗΣΕΙΣ ═════════ */
function planColor(pct, started) {
  if (!started) return "#9aa5b1"; pct = Math.max(0, Math.min(100, pct));
  if (pct >= 100) return "#1e8449";
  const mix = (a, b, t) => Math.round(a + (b - a) * t);
  if (pct < 50) { const t = pct / 50; return `rgb(${mix(231, 243, t)},${mix(76, 156, t)},${mix(60, 18, t)})`; }
  const t = (pct - 50) / 50; return `rgb(${mix(243, 39, t)},${mix(156, 174, t)},${mix(18, 96, t)})`;
}
const partsOf = t => (t.parts || []).filter(x => x && typeof x === "object");
const partPct = x => x.end ? 100 : !x.start ? 0 : Math.max(0, Math.min(99, parseInt(x.progress) || 0));
const pathStr = x => (Array.isArray(x.path) ? x.path : String(x.path || "").split(/\s*[›>/]\s*/)).filter(Boolean).join(" › ") || x.name || "—";
const pinKey = q => { const k = q.kind || "unit"; return k === "task" ? "t:" + q.task : k === "part" ? `p:${q.task}:${q.part}` : k === "free" ? "f:" + q.id : "u:" + q.unit; };
function pinInfo(p, c, q) {
  const k = q.kind || "unit";
  if (k === "free") { const pct = num(q.pct); return { name: q.label || "📌", pct, started: pct > 0 || !!q.started, free: true }; }
  if (k === "task" || k === "part") {
    const t = c.byId[q.task]; if (!t) return null;
    if (k === "part") { const x = partsOf(t).find(y => y.id === q.part); if (!x) return null; const pct = partPct(x); return { name: `${t.name} › ${pathStr(x)}`, short: pathStr(x), pct, started: pct > 0 || !!x.start, task: t.id }; }
    const pct = c.progress(t); return { name: t.name, pct, started: pct > 0 || !!t.start, task: t.id };
  }
  const ts = p.tasks.filter(t => t.unit === q.unit); const u = p.units.find(x => x.id === q.unit); if (!u) return null;
  const pct = c.overall(ts); return { name: u.name, pct, started: ts.some(t => t.start) || pct > 0, unit: u.id };
}
const MEAS = { len: ["📏 Μήκος", "m"], area: ["⬛ Εμβαδόν", "m²"], count: ["🔢 Πλήθος", "τεμ."] };
function measScale(p) {
  const pl = p.plan || {}, sc = pl.scale || {}, W = pl.w || 0, H = pl.h || 0;
  try { const [x1, y1] = sc.p1, [x2, y2] = sc.p2, m = +sc.m; const d = Math.hypot((x2 - x1) * W, (y2 - y1) * H); return d > 0 && m > 0 ? m / d : null; } catch (e) { return null; }
}
function measValue(p, ms) {
  const pts = ms.pts || []; if (ms.type === "count") return pts.length;
  const k = measScale(p); if (k == null) return null;
  const W = (p.plan || {}).w || 0, H = (p.plan || {}).h || 0, xy = pts.map(([x, y]) => [x * W, y * H]);
  if (ms.type === "len") { let s = 0; for (let i = 1; i < xy.length; i++) s += Math.hypot(xy[i][0] - xy[i - 1][0], xy[i][1] - xy[i - 1][1]); return Math.round(s * k * 1000) / 1000; }
  if (xy.length < 3) return 0; let a = 0;
  for (let i = 0; i < xy.length; i++) { const j = (i + 1) % xy.length; a += xy[i][0] * xy[j][1] - xy[j][0] * xy[i][1]; }
  return Math.round(Math.abs(a) / 2 * k * k * 1000) / 1000;
}

VIEWS.plan = {
  html(p) {
    const pl = p.plan || {}, ed = can("plan"), meas = modOn("measure", p);
    S.pv = S.pv || { mode: "view", target: "", pts: [] };
    if (!pl.image) return `<h1>🗺 Κάτοψη προόδου</h1><div class="card empty">Δεν υπάρχει κάτοψη για αυτό το έργο.<br><br>
      ${ed && isServer() ? `<button class="btn primary" id="plUp">🖼 Φόρτωσε κάτοψη (PNG / JPG)</button><p class="faint small">Για PDF / DWG: εξαγωγή σε εικόνα ή φόρτωση από το PC.</p>` : "Ο Site Manager τη φορτώνει από το PC ή εδώ."}</div>`;
    const c = new Calc(p);
    const opts = [["", "— διάλεξε τι θα καρφώσεις —"], ...p.units.map(u => ["u:" + u.id, "🧱 " + u.name]),
      ...p.tasks.map(t => ["t:" + t.id, "▸ " + (c.unitName[t.unit] ? c.unitName[t.unit] + " › " : "") + t.name]),
      ...p.tasks.flatMap(t => partsOf(t).map(x => [`p:${t.id}:${x.id}`, "  ◆ " + t.name + " › " + pathStr(x)])), ["f:new", "📌 Ελεύθερο σημείο (δικό του %)"]];
    const sc = measScale(p);
    return `<div class="row between"><h1>🗺 Κάτοψη προόδου</h1><div class="row">
      <button class="btn" id="plZo">−</button><button class="btn" id="plFit">⤢</button><button class="btn" id="plZi">+</button>
      ${ed ? `<button class="btn" id="plUp">🖼 Αλλαγή κάτοψης</button>` : ""}</div></div>
    <div class="row" style="margin:8px 0">
      <button class="btn ${S.pv.mode === "view" ? "primary" : ""}" data-m="view">👆 Προβολή</button>
      ${ed ? `<select id="plT" style="max-width:340px">${opts.map(([v, l]) => opt(v, l, v === S.pv.target)).join("")}</select>
      <button class="btn ${S.pv.mode === "pin" ? "primary" : ""}" data-m="pin">📍 Κάρφωσε (κλικ στην κάτοψη)</button>` : ""}
      ${meas && ed ? `<span class="sep-v"></span><button class="btn ${S.pv.mode === "scale" ? "primary" : ""}" data-m="scale">📏 Κλίμακα</button>
        ${Object.entries(MEAS).map(([k, [l]]) => `<button class="btn ${S.pv.mode === k ? "primary" : ""}" data-m="${k}">${l}</button>`).join("")}
        ${S.pv.pts.length ? `<button class="btn primary" id="plDone">✔ Τέλος μέτρησης</button><button class="btn" id="plCancel">✖</button>` : ""}` : ""}
    </div>
    <div class="hint small" id="plHint">${{ view: "Σύρε για μετακίνηση · ροδέλα / + − για ζουμ · πάτα ένα σημείο για λεπτομέρειες.",
      pin: "Διάλεξε από τη λίστα και πάτα πάνω στην κάτοψη. Αν το σημείο υπάρχει ήδη, μετακινείται.", scale: "Πάτα 2 σημεία με γνωστή απόσταση.",
      len: "Πάτα σημεία κατά μήκος· μετά ✔ Τέλος.", area: "Πάτα τις γωνίες της περιοχής· μετά ✔ Τέλος.", count: "Πάτα κάθε τεμάχιο· μετά ✔ Τέλος." }[S.pv.mode] || ""}
      ${meas ? ` · Κλίμακα: ${sc ? "✔ " + (pl.scale.m) + " m" : "⚠ δεν έχει οριστεί"}` : ""}</div>
    <div class="card" style="padding:0;overflow:hidden;position:relative"><canvas id="plC" style="display:block;width:100%;height:68vh;touch-action:none;cursor:${S.pv.mode === "view" ? "grab" : "crosshair"}"></canvas></div>
    <div class="row small muted" style="margin-top:6px"><span style="color:#9aa5b1">● δεν ξεκίνησε</span><span style="color:#e74c3c">● 0%</span><span style="color:#f39c12">● 50%</span><span style="color:#1e8449">● 100%</span><span>● θέση · ◆ εργασία / φάση / ελεύθερο</span></div>
    ${meas ? `<div class="card" style="margin-top:12px"><h2>📐 Μετρήσεις</h2>${(p.measure || []).length ? `<div class="tbl-wrap"><table class="tbl"><tr><th>Όνομα</th><th>Είδος</th><th class="num">Τιμή</th><th>Άρθρο</th><th></th></tr>
      ${(p.measure || []).map(ms => { const v = measValue(p, ms), it = ((p.pay || {}).items || []).find(x => x.id === ms.item);
        return `<tr><td>${esc(ms.name || "—")}</td><td>${MEAS[ms.type] ? MEAS[ms.type][0] : ""}</td><td class="num">${v == null ? "⚠ κλίμακα" : fmtN(v, 2) + " " + MEAS[ms.type][1]}</td>
        <td class="small">${it ? esc((it.code ? it.code + " · " : "") + it.desc) : "—"}</td><td>${ed ? `<button class="btn small" data-me="${ms.id}">✏</button>` : ""}</td></tr>`; }).join("")}</table></div>` : `<div class="empty">Καμία μέτρηση ακόμα.</div>`}</div>` : ""}`;
  },
  bind(p, v) {
    const up = $("#plUp", v); if (up) up.onclick = () => planUpload(p);
    const cv = $("#plC", v); if (!cv) return;
    const pl = p.plan, c = new Calc(p);
    $$("[data-m]", v).forEach(b => b.onclick = () => { S.pv.mode = b.dataset.m; S.pv.pts = []; render(); });
    const t = $("#plT", v); if (t) t.onchange = () => { S.pv.target = t.value; if (t.value) { S.pv.mode = "pin"; render(); } };
    const fin = $("#plDone", v); if (fin) fin.onclick = () => measFinish(p);
    const cn = $("#plCancel", v); if (cn) cn.onclick = () => { S.pv.pts = []; render(); };
    $$("[data-me]", v).forEach(b => b.onclick = () => measEdit(p, (p.measure || []).find(x => x.id === b.dataset.me)));
    const img = new Image(); let view = S.pv.view || null;
    const ctx = cv.getContext("2d"), dpr = window.devicePixelRatio || 1;
    const fit = () => { const W = cv.clientWidth, H = cv.clientHeight, k = Math.min(W / img.width, H / img.height) * 0.98; view = { k, x: (W - img.width * k) / 2, y: (H - img.height * k) / 2 }; };
    const toImg = (cx, cy) => [(cx - view.x) / view.k / img.width, (cy - view.y) / view.k / img.height];
    const toScr = (nx, ny) => [view.x + nx * img.width * view.k, view.y + ny * img.height * view.k];
    const pins = () => (pl.pins || []).map(q => ({ q, i: pinInfo(p, c, q) })).filter(x => x.i);
    function draw() {
      if (!img.width) return;
      cv.width = cv.clientWidth * dpr; cv.height = cv.clientHeight * dpr; ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
      ctx.fillStyle = "#1b2433"; ctx.fillRect(0, 0, cv.clientWidth, cv.clientHeight);
      ctx.drawImage(img, view.x, view.y, img.width * view.k, img.height * view.k);
      const r = Math.max(9, Math.min(26, (pl.size || 28) * Math.sqrt(view.k) * 0.75));
      for (const ms of p.measure || []) drawMeas(ms.type, ms.pts || [], "#2563eb", ms.name);
      if (S.pv.pts.length) drawMeas(S.pv.mode === "scale" ? "len" : S.pv.mode, S.pv.pts, "#f59e0b");
      if (pl.scale && pl.scale.p1 && S.pv.mode === "scale") drawMeas("len", [pl.scale.p1, pl.scale.p2], "#16a34a", pl.scale.m + " m");
      for (const { q, i } of pins()) {
        const [x, y] = toScr(q.x, q.y), col = planColor(i.pct, i.started), kind = q.kind || "unit";
        ctx.beginPath();
        if (kind === "unit") ctx.arc(x, y, r, 0, 7); else { const d = r * 1.35; ctx.moveTo(x, y - d); ctx.lineTo(x + d, y); ctx.lineTo(x, y + d); ctx.lineTo(x - d, y); ctx.closePath(); }
        ctx.fillStyle = col; ctx.fill(); ctx.lineWidth = 2; ctx.strokeStyle = "#fff"; ctx.stroke();
        ctx.fillStyle = "#fff"; ctx.font = `bold ${Math.round(r * 0.72)}px system-ui`; ctx.textAlign = "center"; ctx.textBaseline = "middle";
        ctx.fillText(Math.round(i.pct) + "%", x, y);
        const lbl = (i.short || i.name || "").slice(0, 28); ctx.font = `600 ${Math.max(10, Math.round(r * 0.55))}px system-ui`;
        const w = ctx.measureText(lbl).width + 8; ctx.fillStyle = "rgba(15,23,42,.82)"; ctx.fillRect(x - w / 2, y + r * 1.45, w, r * 0.85);
        ctx.fillStyle = "#fff"; ctx.fillText(lbl, x, y + r * 1.45 + r * 0.43);
      }
    }
    function drawMeas(type, pts, col, label) {
      if (!pts.length) return; const s = pts.map(([x, y]) => toScr(x, y));
      ctx.strokeStyle = col; ctx.fillStyle = col; ctx.lineWidth = 2.5;
      if (type === "count") { s.forEach(([x, y], n) => { ctx.beginPath(); ctx.arc(x, y, 7, 0, 7); ctx.fill(); ctx.fillStyle = "#fff"; ctx.font = "bold 10px system-ui"; ctx.textAlign = "center"; ctx.textBaseline = "middle"; ctx.fillText(n + 1, x, y); ctx.fillStyle = col; }); }
      else { ctx.beginPath(); s.forEach(([x, y], n) => n ? ctx.lineTo(x, y) : ctx.moveTo(x, y)); if (type === "area" && s.length > 2) { ctx.closePath(); ctx.globalAlpha = .18; ctx.fill(); ctx.globalAlpha = 1; } ctx.stroke(); s.forEach(([x, y]) => { ctx.beginPath(); ctx.arc(x, y, 4, 0, 7); ctx.fill(); }); }
      if (label) { const [x, y] = s[0]; ctx.font = "600 12px system-ui"; ctx.textAlign = "left"; ctx.fillStyle = "rgba(15,23,42,.85)"; const w = ctx.measureText(label).width + 8; ctx.fillRect(x + 8, y - 20, w, 17); ctx.fillStyle = "#fff"; ctx.fillText(label, x + 12, y - 11); }
    }
    img.onload = () => { if (!view) fit(); draw(); };
    photoUrl(pl.image).then(u => img.src = u).catch(e => { $("#plHint", v).textContent = "⚠ " + e.message; });
    const zoom = (f, cx = cv.clientWidth / 2, cy = cv.clientHeight / 2) => { if (!view) return; const k = Math.max(0.02, Math.min(20, view.k * f)); view.x = cx - (cx - view.x) * k / view.k; view.y = cy - (cy - view.y) * k / view.k; view.k = k; S.pv.view = view; draw(); };
    $("#plZi", v).onclick = () => zoom(1.3); $("#plZo", v).onclick = () => zoom(1 / 1.3); $("#plFit", v).onclick = () => { fit(); S.pv.view = view; draw(); };
    cv.onwheel = e => { e.preventDefault(); const r = cv.getBoundingClientRect(); zoom(e.deltaY < 0 ? 1.15 : 1 / 1.15, e.clientX - r.left, e.clientY - r.top); };
    let drag = null, moved = false; const ptrs = new Map(); let pinch = null;
    cv.onpointerdown = e => { cv.setPointerCapture(e.pointerId); ptrs.set(e.pointerId, [e.clientX, e.clientY]); moved = false;
      if (ptrs.size === 2) { const [a, b] = [...ptrs.values()]; pinch = { d: Math.hypot(a[0] - b[0], a[1] - b[1]) }; drag = null; } else drag = { x: e.clientX, y: e.clientY }; };
    cv.onpointermove = e => {
      if (!ptrs.has(e.pointerId)) return; ptrs.set(e.pointerId, [e.clientX, e.clientY]);
      if (pinch && ptrs.size === 2) { const [a, b] = [...ptrs.values()], d = Math.hypot(a[0] - b[0], a[1] - b[1]); const r = cv.getBoundingClientRect(); zoom(d / pinch.d, (a[0] + b[0]) / 2 - r.left, (a[1] + b[1]) / 2 - r.top); pinch.d = d; moved = true; return; }
      if (drag && view) { const dx = e.clientX - drag.x, dy = e.clientY - drag.y; if (Math.abs(dx) + Math.abs(dy) > 4) moved = true; if (moved) { view.x += dx; view.y += dy; drag = { x: e.clientX, y: e.clientY }; S.pv.view = view; draw(); } }
    };
    cv.onpointerup = e => {
      ptrs.delete(e.pointerId); if (ptrs.size < 2) pinch = null;
      if (moved || !view || !img.width) { drag = null; return; } drag = null;
      const r = cv.getBoundingClientRect(), cx = e.clientX - r.left, cy = e.clientY - r.top, [nx, ny] = toImg(cx, cy);
      if (nx < 0 || ny < 0 || nx > 1 || ny > 1) return;
      const m = S.pv.mode;
      if (m === "pin") return placePin(p, nx, ny);
      if (m === "scale") { S.pv.pts.push([nx, ny]); if (S.pv.pts.length === 2) return setScale(p); return draw(); }
      if (MEAS[m]) { S.pv.pts.push([nx, ny]); return render(); }
      const hit = pins().map(x => ({ ...x, d: Math.hypot(toScr(x.q.x, x.q.y)[0] - cx, toScr(x.q.x, x.q.y)[1] - cy) })).sort((a, b) => a.d - b.d)[0];
      if (hit && hit.d < 30) pinDlg(p, hit.q, hit.i);
    };
    addEventListener("resize", () => draw(), { once: true });
  }
};
async function planUpload(p) {
  const f = await pickFile("image/png,image/jpeg,image/webp"); if (!f) return;
  try {
    toast("⏳ Ανέβασμα…");
    const url = URL.createObjectURL(f); const im = await new Promise((res, rej) => { const i = new Image(); i.onload = () => res(i); i.onerror = rej; i.src = url; });
    const ext = (f.name.split(".").pop() || "png").toLowerCase();
    const rel = await uploadFile(`photos/${p.id}/plan/plan_${newId().slice(0, 6)}.${ext}`, f);
    const keep = (p.plan || {}).pins && p.plan.pins.length && await ask("🗺 Κάτοψη", "Να κρατηθούν τα σημεία που έχουν ήδη μπει; (σωστό αν η νέα εικόνα έχει ίδιο κάδρο)", "Ναι, κράτα τα", "Όχι");
    p.plan = { ...(p.plan || {}), image: rel, w: im.naturalWidth, h: im.naturalHeight, size: (p.plan || {}).size || 28, pins: keep ? p.plan.pins : [] };
    if (!keep) delete p.plan.scale;
    S.pv.view = null; commit("🗺 Η κάτοψη αποθηκεύτηκε");
  } catch (e) { toast(e.message); }
}
async function placePin(p, x, y) {
  const t = S.pv.target; if (!t) return toast("Διάλεξε πρώτα από τη λίστα τι θα καρφώσεις");
  const pl = p.plan; pl.pins = pl.pins || []; let q;
  if (t === "f:new") {
    const lbl = prompt("Όνομα σημείου:", "📌"); if (lbl === null) return;
    q = { kind: "free", id: newId(), label: lbl.trim() || "📌", pct: 0 };
  } else {
    const [k, a, b] = t.split(":"); q = k === "u" ? { kind: "unit", unit: a } : k === "t" ? { kind: "task", task: a } : { kind: "part", task: a, part: b };
  }
  const key = pinKey(q), old = pl.pins.find(z => pinKey(z) === key);
  if (old) Object.assign(old, { x, y }); else pl.pins.push({ ...q, x, y });
  commit(old ? "📍 Μετακινήθηκε" : "📍 Καρφώθηκε");
}
function pinDlg(p, q, i) {
  const ed = can("plan"), t = i.task && new Calc(p).byId[i.task];
  modal(`<h2>${(q.kind || "unit") === "unit" ? "🧱" : "◆"} ${esc(i.name)}</h2><div class="kpi"><div class="v">${fmtN(i.pct)}%</div></div>${bar(i.pct)}
    ${q.kind === "free" && ed ? `<div class="form" style="margin-top:12px">${fld("Όνομα", inp("lbl", q.label || ""))}${fld("Πρόοδος %", inp("pct", q.pct || 0, "number", 'min="0" max="100"'))}</div>` : ""}
    <div class="acts">${ed ? `<button class="btn danger" id="pnDel">🗑 Αφαίρεση σημείου</button>` : ""}${t ? `<button class="btn" id="pnTask">🧱 Άνοιγμα εργασίας</button>` : ""}
    ${q.kind === "free" && ed ? `<button class="btn primary" id="pnSave">✔ Αποθήκευση</button>` : `<button class="btn primary" onclick="closeModal()">OK</button>`}</div>`, b => {
    const d = $("#pnDel", b); if (d) d.onclick = () => { p.plan.pins = p.plan.pins.filter(z => z !== q); closeModal(); commit("🗑 Το σημείο αφαιρέθηκε"); };
    const tk = $("#pnTask", b); if (tk) tk.onclick = () => { closeModal(); editTask(t); };
    const sv = $("#pnSave", b); if (sv) sv.onclick = () => { q.label = fv(b, "lbl") || "📌"; q.pct = Math.max(0, Math.min(100, num(fv(b, "pct")))); closeModal(); commit("✔ Αποθηκεύτηκε"); };
  });
}
function setScale(p) {
  const [a, b] = S.pv.pts; S.pv.pts = [];
  const m = parseFloat(String(prompt("Πόσα μέτρα είναι η απόσταση ανάμεσα στα 2 σημεία;", "10") || "").replace(",", "."));
  if (!(m > 0)) return render();
  p.plan.scale = { p1: a, p2: b, m }; S.pv.mode = "view"; commit(`📏 Κλίμακα: ${m} m`);
}
function measFinish(p) {
  const type = S.pv.mode, pts = S.pv.pts.slice();
  if ((type === "len" && pts.length < 2) || (type === "area" && pts.length < 3) || !pts.length) return toast("Χρειάζονται περισσότερα σημεία");
  S.pv.pts = []; measEdit(p, { id: newId(), type, pts, name: "", item: "" }, true);
}
function measEdit(p, ms, isNew) {
  const items = (p.pay || {}).items || [], v = measValue(p, ms);
  modal(`<h2>📐 ${MEAS[ms.type][0]}: ${v == null ? "⚠ χωρίς κλίμακα" : fmtN(v, 2) + " " + MEAS[ms.type][1]}</h2><div class="form">
    ${fld("Όνομα", inp("name", ms.name || ""), true)}
    ${modOn("pay", p) ? fld("💶 Άρθρο τιμολογίου (πάει στις επιμετρήσεις)", `<select name="item">${opt("", "—")}${items.map(it => opt(it.id, (it.code ? it.code + " · " : "") + it.desc, it.id === ms.item)).join("")}</select>`, true) : ""}</div>
    <div class="acts">${isNew ? "" : `<button class="btn danger" id="msDel">🗑 Διαγραφή</button>`}<button class="btn" onclick="closeModal()">Άκυρο</button><button class="btn primary" id="msOk">✔ Αποθήκευση</button></div>`, b => {
    $("#msOk", b).onclick = () => { ms.name = fv(b, "name"); ms.item = fv(b, "item") || ""; if (isNew) (p.measure = p.measure || []).push(ms); closeModal(); commit("📐 Αποθηκεύτηκε"); };
    const d = $("#msDel", b); if (d) d.onclick = () => { p.measure = (p.measure || []).filter(x => x !== ms); closeModal(); commit("🗑 Διαγράφηκε"); };
  });
}

/* ═════════ 🗂 ΣΧΕΔΙΑ & ΑΝΑΘΕΩΡΗΣΕΙΣ ═════════ */
const DISC = ["Στατικά", "Αρχιτεκτονικά", "Ηλεκτρολογικά", "Η/Μ", "Τοπογραφικά", "Οδοποιία", "Αποχέτευση / ύδρευση", "Γενικά"];
const drwLatest = d => (d.revs || []).slice(-1)[0] || {};
function nextRev(r) {
  r = String(r || "").trim(); if (!r) return "A";
  const m = /^(.*?)(\d+)$/.exec(r); if (m) return m[1] + String(+m[2] + 1).padStart(m[2].length, "0");
  const ch = r.slice(-1); if (/[A-Ya-y]/.test(ch)) return r.slice(0, -1) + String.fromCharCode(ch.charCodeAt(0) + 1);
  return r + "1";
}
VIEWS.drawings = {
  html(p) {
    S.dq = S.dq || ""; const ed = can("plan");
    const list = (p.drawings || []).filter(d => !S.dq || fold([d.no, d.title, d.disc].join(" ")).includes(fold(S.dq)))
      .sort((a, b) => (a.disc || "").localeCompare(b.disc || "", "el") || (a.no || "").localeCompare(b.no || "", "el", { numeric: true }));
    const groups = {}; list.forEach(d => (groups[d.disc || "Γενικά"] = groups[d.disc || "Γενικά"] || []).push(d));
    const t0 = pdate(today());
    return `<div class="row between"><h1>🗂 Σχέδια & αναθεωρήσεις</h1>${ed && isServer() ? `<button class="btn primary" id="dwAdd">➕ Νέο σχέδιο</button>` : ""}</div>
    <input type="search" id="dwQ" placeholder="🔍 αριθμός, τίτλος, ειδικότητα" value="${esc(S.dq)}" style="max-width:360px;margin:8px 0">
    ${Object.keys(groups).length ? Object.entries(groups).map(([g, ds]) => `<div class="unit-h">${esc(g)} (${ds.length})</div><div class="card"><div class="tbl-wrap"><table class="tbl">
      <tr><th>Αρ.</th><th>Τίτλος</th><th>Rev</th><th>Ημερομηνία</th><th></th></tr>${ds.map(d => { const r = drwLatest(d), nw = r.date && dayDiff(pdate(r.date), t0) <= 7;
        return `<tr><td class="nowrap"><b>${esc(d.no || "")}</b></td><td>${esc(d.title || "")}${nw ? ' <span class="chip ok">🆕 νέα</span>' : ""}${r.note ? `<div class="small muted">${esc(r.note)}</div>` : ""}</td>
        <td><b>${esc(r.rev || "—")}</b>${(d.revs || []).length > 1 ? ` <span class="small muted">(${d.revs.length})</span>` : ""}</td><td class="nowrap">${fmtD(r.date)}</td>
        <td class="nowrap">${r.file ? `<button class="btn small" data-dwo="${esc(d.id)}">📂 Άνοιγμα</button>` : ""}<button class="btn small" data-dwi="${esc(d.id)}">🕘</button></td></tr>`; }).join("")}</table></div></div>`).join("")
      : `<div class="card empty">Κανένα σχέδιο ακόμα.${ed ? " Πάτα ➕ Νέο σχέδιο (PDF, DWG, DXF, εικόνα)." : ""}</div>`}`;
  },
  bind(p, v) {
    let tm; $("#dwQ", v).oninput = e => { clearTimeout(tm); tm = setTimeout(() => { S.dq = e.target.value; render(); const q = $("#dwQ"); q.focus(); q.setSelectionRange(q.value.length, q.value.length); }, 250); };
    const a = $("#dwAdd", v); if (a) a.onclick = () => drwDlg(p, null);
    $$("[data-dwo]", v).forEach(b => b.onclick = () => { const d = p.drawings.find(x => x.id === b.dataset.dwo), r = drwLatest(d); openServerFile(r.file, `${d.no || "drw"}_Rev${r.rev}.${r.file.split(".").pop()}`); });
    $$("[data-dwi]", v).forEach(b => b.onclick = () => drwDlg(p, p.drawings.find(x => x.id === b.dataset.dwi)));
  }
};
function drwDlg(p, d) {
  const isNew = !d, ed = can("plan"); d = d || { id: newId(), no: "", title: "", disc: "Γενικά", revs: [] };
  modal(`<h2>${isNew ? "➕ Νέο σχέδιο" : "🗂 " + esc(d.no + " " + d.title)}</h2><div class="form">
    ${fld("Αριθμός σχεδίου", inp("no", d.no, "text", ed ? "" : "disabled"))}${fld("Ειδικότητα", `<input type="text" name="disc" list="dscl" value="${esc(d.disc || "")}"${ed ? "" : " disabled"}><datalist id="dscl">${DISC.map(x => `<option value="${esc(x)}">`).join("")}</datalist>`)}
    ${fld("Τίτλος", inp("title", d.title, "text", ed ? "" : "disabled"), true)}
    ${ed ? `${fld("Νέα αναθεώρηση", inp("rev", nextRev(drwLatest(d).rev)))}${fld("Σημείωση", inp("note", ""))}
      ${fld("Αρχείο (PDF, DWG, DXF, εικόνα)", `<input type="file" name="f" accept=".pdf,.dwg,.dxf,.png,.jpg,.jpeg">`, true)}` : ""}</div>
    ${(d.revs || []).length ? `<h3>🕘 Αναθεωρήσεις</h3><div class="stack">${d.revs.slice().reverse().map(r => `<div class="row between small"><span><b>Rev ${esc(r.rev)}</b> · ${fmtD(r.date)}${r.by ? " · " + esc(r.by) : ""}${r.note ? " · " + esc(r.note) : ""}</span>
      ${r.file ? `<button class="btn small" data-rf="${esc(r.file)}" data-rv="${esc(r.rev)}">📂</button>` : ""}</div>`).join("")}</div>` : ""}
    <div class="acts">${!isNew && ed ? `<button class="btn danger" id="dwDel">🗑 Διαγραφή</button>` : ""}<button class="btn" onclick="closeModal()">Κλείσιμο</button>${ed ? `<button class="btn primary" id="dwOk">✔ Αποθήκευση</button>` : ""}</div>`, b => {
    $$("[data-rf]", b).forEach(x => x.onclick = () => openServerFile(x.dataset.rf, `${d.no || "drw"}_Rev${x.dataset.rv}.${x.dataset.rf.split(".").pop()}`));
    const del = $("#dwDel", b); if (del) del.onclick = async () => { if (!await ask("🗑 Διαγραφή σχεδίου", `«${esc(d.no + " " + d.title)}» με όλες τις αναθεωρήσεις;`, "🗑 Διαγραφή", "Άκυρο", true)) return; p.drawings = p.drawings.filter(x => x !== d); commit("🗑 Διαγράφηκε"); };
    const ok = $("#dwOk", b); if (!ok) return;
    ok.onclick = async () => {
      const f = $('[name="f"]', b).files[0];
      if (isNew && !f) return toast("Διάλεξε αρχείο");
      if (!fv(b, "no") && !fv(b, "title")) return toast("Γράψε αριθμό ή τίτλο");
      ok.disabled = true; ok.textContent = "⏳ …";
      try {
        Object.assign(d, { no: fv(b, "no"), title: fv(b, "title"), disc: fv(b, "disc") || "Γενικά" });
        if (f) {
          const rev = fv(b, "rev") || nextRev(drwLatest(d).rev), ext = (f.name.split(".").pop() || "pdf").toLowerCase();
          const rel = await uploadFile(`photos/${p.id}/drw/${safeName(d.no || d.title)}_Rev${safeName(rev)}_${newId().slice(0, 6)}.${ext}`, f);
          (d.revs = d.revs || []).push({ rev, date: today(), file: rel, note: fv(b, "note"), by: (S.me && S.me.name) || "" });
        }
        if (isNew) (p.drawings = p.drawings || []).push(d);
        closeModal(); commit(f ? "🗂 Νέα αναθεώρηση αποθηκεύτηκε" : "✔ Αποθηκεύτηκε");
      } catch (e) { toast(e.message); ok.disabled = false; ok.textContent = "✔ Αποθήκευση"; }
    };
  });
}

/* ═════════ 💶 ΕΠΙΜΕΤΡΗΣΕΙΣ & 🧾 ΠΙΣΤΟΠΟΙΗΣΕΙΣ ═════════ */
const payData = p => { p.pay = p.pay || {}; p.pay.items = p.pay.items || []; p.pay.certs = p.pay.certs || []; return p.pay; };
const eur = v => (Math.round(v * 100) / 100).toLocaleString("el-GR", { minimumFractionDigits: 2, maximumFractionDigits: 2 }) + " €";
function payDiaryQty(p, item, d1, d2, sub) {
  const kinds = new Set((item.kinds || []).map(sfold).filter(Boolean)); if (!kinds.size) return 0;
  const tk = Object.fromEntries(p.tasks.map(t => [t.id, kindOf(t.name)])), sf = sfold(sub);
  let q = 0;
  for (const e of p.log || []) {
    if (!(d1 <= (e.date || "") && (e.date || "") <= d2) || !kinds.has(tk[e.task])) continue;
    if (sf && !crewLines(e).some(l => sfold(l.sub).includes(sf)) && !sfold(typeof e.crew === "string" ? e.crew : "").includes(sf)) continue;
    q += num(e.qty);
  }
  return Math.round(q * 1000) / 1000;
}
const payMeasured = (p, id) => Math.round((p.measure || []).filter(m => m.item === id).reduce((a, m) => a + (measValue(p, m) || 0), 0) * 1000) / 1000;
function payPrev(p, cert, id) {
  let q = 0; for (const c of payData(p).certs) { if (c === cert || (c.sub || "") !== (cert.sub || "") || (c.no || 0) >= (cert.no || 0)) continue; for (const l of c.lines || []) if (l.item === id) q += num(l.qty); }
  return Math.round(q * 1000) / 1000;
}
function payTotals(p, cert) {
  const items = Object.fromEntries(payData(p).items.map(x => [x.id, x])); let tot = 0, cum = 0;
  const rows = (cert.lines || []).map(l => { const it = items[l.item]; if (!it) return null; const q = num(l.qty), pr = payPrev(p, cert, it.id), pc = num(it.price);
    tot += q * pc; cum += (pr + q) * pc; return { it, q, pr, cum: pr + q, amount: q * pc, contract: num(it.qty) }; }).filter(Boolean);
  return { rows, tot, cum };
}
VIEWS.pay = {
  html(p) {
    const pd = payData(p), ed = can("plan"), rep = can("reports");
    const kinds = [...new Set(p.tasks.map(t => kindOf(t.name)).filter(Boolean))];
    return `<div class="row between"><h1>💶 Επιμετρήσεις & πιστοποιήσεις</h1><div class="row">${ed ? `<button class="btn" id="pyImp">📥 Τιμολόγιο από Excel / CSV</button><button class="btn" id="pyAddI">➕ Άρθρο</button><button class="btn primary" id="pyAddC">🧾 Νέα πιστοποίηση</button>` : ""}</div></div>
    <div class="card"><h2>📋 Τιμολόγιο (${pd.items.length} άρθρα)</h2>${pd.items.length ? `<div class="tbl-wrap"><table class="tbl"><tr><th>Κωδ.</th><th>Περιγραφή</th><th>Μον.</th><th class="num">Τιμή</th><th class="num">Σύμβαση</th><th class="num">Μετρήσεις</th><th>Είδη εργασιών</th><th></th></tr>
      ${pd.items.map(it => `<tr><td>${esc(it.code || "")}</td><td>${esc(it.desc)}</td><td>${esc(it.unit || "")}</td><td class="num">${eur(num(it.price))}</td><td class="num">${it.qty === "" || it.qty == null ? "—" : fmtN(num(it.qty), 2)}</td>
        <td class="num">${payMeasured(p, it.id) ? fmtN(payMeasured(p, it.id), 2) : "—"}</td><td class="small">${(it.kinds || []).map(esc).join(", ") || '<span class="muted">—</span>'}</td>
        <td>${ed ? `<button class="btn small" data-pi="${esc(it.id)}">✏</button>` : ""}</td></tr>`).join("")}</table></div>` : `<div class="empty">Δεν υπάρχει τιμολόγιο. ${ed ? "Φέρ' το από Excel / CSV ή πρόσθεσε άρθρα." : ""}</div>`}</div>
    <div class="card" style="margin-top:12px"><h2>🧾 Πιστοποιήσεις</h2>${pd.certs.length ? `<div class="tbl-wrap"><table class="tbl"><tr><th>Αρ.</th><th>Υπεργολάβος</th><th>Περίοδος</th><th class="num">Πιστοποίηση</th><th class="num">Σωρευτικά</th><th></th></tr>
      ${pd.certs.slice().sort((a, b) => (b.no || 0) - (a.no || 0)).map(c => { const t = payTotals(p, c); return `<tr><td><b>${c.no}</b></td><td>${esc(c.sub || "Όλο το έργο")}</td><td class="nowrap">${fmtD(c.d1)} – ${fmtD(c.d2)}</td>
        <td class="num"><b>${eur(t.tot)}</b></td><td class="num">${eur(t.cum)}</td><td class="nowrap"><button class="btn small" data-pc="${esc(c.id)}">${ed ? "✏" : "👁"}</button>${rep && isServer() ? `<button class="btn small" data-pp="${esc(c.id)}">📄 PDF</button>` : ""}</td></tr>`; }).join("")}</table></div>` : `<div class="empty">Καμία πιστοποίηση ακόμα.</div>`}</div>
    <datalist id="kindl">${kinds.map(k => `<option value="${esc(k)}">`).join("")}</datalist>`;
  },
  bind(p, v) {
    const im = $("#pyImp", v); if (im) im.onclick = () => payImport(p);
    const ai = $("#pyAddI", v); if (ai) ai.onclick = () => payItemDlg(p, null);
    const ac = $("#pyAddC", v); if (ac) ac.onclick = () => payCertDlg(p, null);
    $$("[data-pi]", v).forEach(b => b.onclick = () => payItemDlg(p, payData(p).items.find(x => x.id === b.dataset.pi)));
    $$("[data-pc]", v).forEach(b => b.onclick = () => payCertDlg(p, payData(p).certs.find(x => x.id === b.dataset.pc)));
    $$("[data-pp]", v).forEach(b => b.onclick = () => serverExport({ kind: "pay", project: p.id, cert: b.dataset.pp }, b));
  }
};
function payItemDlg(p, it) {
  const isNew = !it; it = it || { id: newId(), code: "", desc: "", unit: "", price: 0, qty: "", kinds: [] };
  modal(`<h2>${isNew ? "➕ Νέο άρθρο" : "✏ Άρθρο " + esc(it.code || "")}</h2><div class="form">
    ${fld("Κωδικός", inp("code", it.code))}${fld("Μονάδα", inp("unit", it.unit))}${fld("Περιγραφή", inp("desc", it.desc), true)}
    ${fld("Τιμή μονάδας (€)", inp("price", it.price, "number", 'step="any"'))}${fld("Ποσότητα σύμβασης", inp("qty", it.qty, "number", 'step="any"'))}
    ${fld("Είδη εργασιών που μετράνε (κόμμα) – οι ποσότητες του ημερολογίου προτείνονται μόνες τους", `<input type="text" name="kinds" list="kindl" value="${esc((it.kinds || []).join(", "))}">`, true)}</div>
    <div class="acts">${isNew ? "" : `<button class="btn danger" id="piDel">🗑 Διαγραφή</button>`}<button class="btn" onclick="closeModal()">Άκυρο</button><button class="btn primary" id="piOk">✔ Αποθήκευση</button></div>`, b => {
    $("#piOk", b).onclick = () => {
      if (!fv(b, "desc")) return toast("Γράψε περιγραφή");
      Object.assign(it, { code: fv(b, "code"), unit: fv(b, "unit"), desc: fv(b, "desc"), price: num(fv(b, "price")), qty: fv(b, "qty") === "" ? "" : num(fv(b, "qty")),
        kinds: fv(b, "kinds").split(",").map(x => x.trim()).filter(Boolean) });
      if (isNew) payData(p).items.push(it); closeModal(); commit("✔ Αποθηκεύτηκε");
    };
    const d = $("#piDel", b); if (d) d.onclick = async () => {
      if (payData(p).certs.some(c => (c.lines || []).some(l => l.item === it.id))) return toast("Το άρθρο υπάρχει σε πιστοποίηση – δεν σβήνεται");
      p.pay.items = p.pay.items.filter(x => x !== it); closeModal(); commit("🗑 Διαγράφηκε");
    };
  });
}
async function payImport(p) {
  const f = await pickFile(".xlsx,.xlsm,.csv,.txt,.pdf"); if (!f) return;
  toast("⏳ Ανάγνωση τιμολογίου…");
  try {
    const r = await fetch(serverUrl() + "/api/import/pay?" + new URLSearchParams({ name: f.name }), { method: "POST",
      headers: { "X-PIN": S.cfg.pin || "", ...devHeaders(), "Content-Type": "application/octet-stream" }, body: f });
    const j = await r.json(); if (!j.ok) return toast(j.msg);
    if (!j.items.length) return toast("Δεν βρέθηκαν άρθρα (χρειάζονται στήλες περιγραφή + τιμή)");
    const pd = payData(p), have = new Set(pd.items.map(x => sfold(x.code + " " + x.desc)));
    const nw = j.items.filter(x => !have.has(sfold(x.code + " " + x.desc)));
    if (!await ask("📥 Τιμολόγιο", `Βρέθηκαν <b>${j.items.length}</b> άρθρα · <b>${nw.length}</b> νέα θα προστεθούν.`, "📥 Προσθήκη")) return;
    pd.items.push(...nw); commit(`📥 Προστέθηκαν ${nw.length} άρθρα`);
  } catch (e) { toast(e.message); }
}
function payCertDlg(p, c) {
  const pd = payData(p), ed = can("plan"), isNew = !c;
  const subs = [...new Set([...(p.subs || []).map(s => s.name)].filter(Boolean))];
  c = c || { id: newId(), no: Math.max(0, ...pd.certs.map(x => +x.no || 0)) + 1, sub: "", d1: (pd.certs.slice(-1)[0] || {}).d2 ? iso(addDays(pdate(pd.certs.slice(-1)[0].d2), 1)) : (p.start || iso(addDays(new Date(), -30))), d2: today(), lines: [] };
  const work = clone(c);
  const lineQ = id => { const l = (work.lines || []).find(x => x.item === id); return l ? l.qty : ""; };
  const html = () => {
    const t = payTotals(p, work);
    return `<h2>🧾 Πιστοποίηση #${work.no}</h2><div class="form">
      ${fld("Υπεργολάβος", `<select name="sub"${ed ? "" : " disabled"}>${opt("", "Όλο το έργο", !work.sub)}${subs.map(s => opt(s, s, s === work.sub)).join("")}</select>`)}
      ${fld("Από", inp("d1", work.d1, "date", ed ? "" : "disabled"))}${fld("Έως", inp("d2", work.d2, "date", ed ? "" : "disabled"))}</div>
      ${ed ? `<div class="row"><button class="btn" id="pcFill">⚡ Ποσότητες από ημερολόγιο</button><button class="btn" id="pcMeas">📐 από μετρήσεις</button></div>` : ""}
      <div class="tbl-wrap" style="max-height:48vh;overflow:auto;margin-top:8px"><table class="tbl"><tr><th>Άρθρο</th><th class="num">Ημερολόγιο</th><th class="num">Προηγ.</th><th class="num">Αυτή</th><th class="num">Ποσό</th></tr>
      ${pd.items.map(it => `<tr><td><b>${esc(it.code || "")}</b> ${esc(it.desc)} <span class="muted small">${esc(it.unit || "")} · ${eur(num(it.price))}</span></td>
        <td class="num small">${fmtN(payDiaryQty(p, it, work.d1, work.d2, work.sub), 2)}</td><td class="num small">${fmtN(payPrev(p, work, it.id), 2)}</td>
        <td class="num"><input type="number" step="any" data-q="${esc(it.id)}" value="${esc(lineQ(it.id))}" style="width:110px"${ed ? "" : " disabled"}></td>
        <td class="num">${eur(num(lineQ(it.id)) * num(it.price))}</td></tr>`).join("")}</table></div>
      <p style="margin-top:8px">Αυτή η πιστοποίηση: <b>${eur(t.tot)}</b> · Σωρευτικά: <b>${eur(t.cum)}</b></p>
      <div class="acts">${!isNew && ed ? `<button class="btn danger" id="pcDel">🗑 Διαγραφή</button>` : ""}<button class="btn" onclick="closeModal()">Κλείσιμο</button>${ed ? `<button class="btn primary" id="pcOk">✔ Αποθήκευση</button>` : ""}</div>`;
  };
  const rd = b => {
    if (!ed) return;
    const keep = () => { work.sub = fv(b, "sub"); work.d1 = fv(b, "d1"); work.d2 = fv(b, "d2");
      work.lines = $$("[data-q]", b).map(x => ({ item: x.dataset.q, qty: x.value === "" ? "" : num(x.value) })).filter(l => l.qty !== "" && l.qty !== 0); };
    const again = () => { keep(); $("#modalBody").innerHTML = html(); rd($("#modalBody")); };
    ["sub", "d1", "d2"].forEach(n => $(`[name="${n}"]`, b).onchange = again);
    $$("[data-q]", b).forEach(x => x.onchange = again);
    $("#pcFill", b).onclick = () => { keep(); work.lines = pd.items.map(it => ({ item: it.id, qty: payDiaryQty(p, it, work.d1, work.d2, work.sub) })).filter(l => l.qty); $("#modalBody").innerHTML = html(); rd($("#modalBody")); };
    $("#pcMeas", b).onclick = () => { keep(); work.lines = pd.items.map(it => ({ item: it.id, qty: Math.max(0, payMeasured(p, it.id) - payPrev(p, work, it.id)) })).filter(l => l.qty); $("#modalBody").innerHTML = html(); rd($("#modalBody")); };
    $("#pcOk", b).onclick = () => { keep(); if (isNew) pd.certs.push(work); else Object.assign(c, work); closeModal(); commit(`🧾 Πιστοποίηση #${work.no} αποθηκεύτηκε`); };
    const d = $("#pcDel", b); if (d) d.onclick = async () => { if (!await ask("🗑 Διαγραφή", `Πιστοποίηση #${c.no};`, "🗑 Διαγραφή", "Άκυρο", true)) return; pd.certs = pd.certs.filter(x => x !== c); p.pay.certs = pd.certs; commit("🗑 Διαγράφηκε"); };
  };
  modal(html(), rd);
}
if (["plan", "drawings", "pay"].includes(S.view)) render();
