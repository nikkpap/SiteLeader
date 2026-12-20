package gr.nikkpap.siteleader.ui

import android.app.Application
import android.graphics.Bitmap
import android.graphics.BitmapFactory
import android.net.Uri
import android.os.Build
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateMapOf
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.setValue
import androidx.lifecycle.AndroidViewModel
import androidx.lifecycle.viewModelScope
import gr.nikkpap.siteleader.data.Api
import gr.nikkpap.siteleader.data.AppLog
import gr.nikkpap.siteleader.data.MeV
import gr.nikkpap.siteleader.data.CrewLine
import gr.nikkpap.siteleader.data.LockV
import gr.nikkpap.siteleader.data.Net
import gr.nikkpap.siteleader.data.Discovery
import gr.nikkpap.siteleader.data.Invite
import gr.nikkpap.siteleader.data.HttpError
import gr.nikkpap.siteleader.data.Outbox
import gr.nikkpap.siteleader.data.Prefs
import gr.nikkpap.siteleader.data.ProjectV
import gr.nikkpap.siteleader.data.TaskV
import gr.nikkpap.siteleader.data.Updater
import gr.nikkpap.siteleader.data.ViewV
import gr.nikkpap.siteleader.data.parseView
import gr.nikkpap.siteleader.data.WxV
import gr.nikkpap.siteleader.data.wmoText
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.Job
import kotlinx.coroutines.delay
import kotlinx.coroutines.isActive
import kotlinx.coroutines.launch
import kotlinx.coroutines.sync.Mutex
import kotlinx.coroutines.sync.withLock
import kotlinx.coroutines.withContext
import org.json.JSONObject
import java.io.ByteArrayOutputStream
import java.io.File
import java.time.LocalDate
import java.util.UUID

/** Κατάσταση εφαρμογής + ενέργειες. Κάθε ενέργεια μπαίνει σε ουρά → στέλνεται όταν υπάρχει σύνδεση. */
class MainViewModel(app: Application) : AndroidViewModel(app) {
    val prefs = Prefs(app)

    var view by mutableStateOf<ViewV?>(null); private set
    var online by mutableStateOf<Boolean?>(null); private set
    var pinError by mutableStateOf(false); private set
    /** Τι πήγε στραβά στον τελευταίο συγχρονισμό (null = όλα καλά). */
    var lastError by mutableStateOf<String?>(null); private set
    /** 👥 ο ρόλος μου στον server */
    val me: MeV get() = view?.me ?: MeV()
    fun can(cap: String) = me.can(cap)
    fun denied(what: String = "αυτό") {
        message = UiMsg("⛔ Ο ρόλος σου (${me.label}) δεν επιτρέπει $what. Ζήτα από τον Site Manager.")
    }
    var pending by mutableStateOf(0); private set
    var loading by mutableStateOf(false); private set
    var message by mutableStateOf<UiMsg?>(null)
    var theme by mutableStateOf(prefs.theme)
    var update by mutableStateOf<Updater.Info?>(null)
    var configured by mutableStateOf(prefs.configured); private set
    var updProgress by mutableStateOf(-2f)
    val thumbs = mutableStateMapOf<String, Bitmap?>()

    private val flushLock = Mutex()
    private var poller: Job? = null

    // ── ✍ ένας-ένας στο ημερολόγιο ──
    /** null = μπορείς να γράψεις · αλλιώς ποιος γράφει τώρα */
    var diaryBusy by mutableStateOf<LockV?>(null); private set
    var diaryChecking by mutableStateOf(false); private set
    private var diaryJob: Job? = null

    companion object {
        val LG_LABELS = mapOf("in" to "📥 Παραλαβή", "out" to "📤 Ανάλωση", "checkout" to "🔧 Χρέωση",
            "return" to "↩ Επιστροφή", "gate_in" to "🚚 Είσοδος", "gate_out" to "🚚 Έξοδος")
    }

    data class UiMsg(val text: String, val undo: List<JSONObject>? = null, val id: Long = System.nanoTime())

    val project: ProjectV? get() = view?.project

    // ── 🌍 τοπικά ή Tailscale ──
    /** η διεύθυνση που απαντά τώρα (τοπική ή Tailscale) */
    var activeBase by mutableStateOf<String?>(null); private set
    /** ο server δεν βρίσκεται και χρειάζεται η εφαρμογή Tailscale */
    var needTsApp by mutableStateOf(false); private set
    private var lastAltCheck = 0L
    private var bgJob: Job? = null
    val viaTs: Boolean get() = activeBase?.let { Net.isTs(it) } == true

    fun api() = Api(activeBase ?: prefs.server, prefs.pin, deviceName())

    /** Ο server δεν απαντά: δοκιμή άλλων διευθύνσεων και, αν χρειάζεται, άνοιγμα του Tailscale. */
    private suspend fun resolve(): Boolean {
        val ctx = getApplication<Application>()
        val r = Net.pick(ctx, listOf(prefs.server) + prefs.alts, prefs.tsAuto, prefs.serverHost)
        needTsApp = r.needTsApp
        if (r.startedTs) prefs.tsStartedByApp = true
        if (r.url != null) {
            // ίδιος server σε νέα τοπική IP → διορθώνεται μόνη της η διεύθυνση
            if (r.lan && !Net.isTs(r.url) && r.url != Api.normUrl(prefs.server)) {
                prefs.server = r.url
                message = UiMsg("🔎 Ο server βρέθηκε σε νέα διεύθυνση: ${r.url}")
            }
            val changed = r.url != activeBase
            activeBase = r.url
            if (changed && Net.isTs(r.url)) message = UiMsg("🌍 Σύνδεση από παντού μέσω Tailscale")
            return true
        }
        return false
    }

    /** Η εφαρμογή έκλεισε / πήγε στο παρασκήνιο: αν άνοιξε εκείνη το Tailscale, το κλείνει
     *  (αμέσως όταν κλείνει η εφαρμογή, σε 30″ όταν απλώς πας σε άλλη εφαρμογή) – αφού στείλει την ουρά.
     *  Με WorkManager: γίνεται και αν το Android σκοτώσει την εφαρμογή. */
    fun appBackground(finishing: Boolean = false) {
        prefs.appVisible = false
        if (!prefs.tsStartedByApp || !prefs.tsOff) return
        gr.nikkpap.siteleader.work.TsOffWorker.schedule(getApplication(), if (finishing) 2 else 30, activeBase, deviceName())
        if (finishing) activeBase = null
    }

    fun appForeground() {
        prefs.appVisible = true
        gr.nikkpap.siteleader.work.TsOffWorker.cancel(getApplication())
    }

    fun openTsStore() = Net.openTsStore(getApplication())

    // ── ⚙ διαχείριση από το κινητό (ό,τι επιτρέπει ο ρόλος) ──
    suspend fun aGet(path: String, timeout: Int = 20000): JSONObject = withContext(Dispatchers.IO) { api().get(path, timeout) }
    suspend fun aPost(path: String, body: JSONObject, timeout: Int = 30000): JSONObject =
        withContext(Dispatchers.IO) { api().post(path, body.toString().toByteArray(Charsets.UTF_8), timeout = timeout) }
    suspend fun aBytes(path: String): ByteArray = withContext(Dispatchers.IO) { api().bytes(path, 180000) }

    fun deviceName(): String = prefs.device.ifBlank { "${Build.MANUFACTURER} ${Build.MODEL}" }

    init {
        if (prefs.cachedView.isNotBlank()) runCatching { view = parseView(JSONObject(prefs.cachedView)) }
        pending = prefs.queue().size
        if (prefs.configured) start()
        checkUpdate(false)
    }

    fun start() {
        poller?.cancel()
        poller = viewModelScope.launch {
            while (isActive) {
                refresh()
                delay(15_000)
            }
        }
    }

    fun refresh() = viewModelScope.launch {
        if (!prefs.configured) return@launch
        loading = true
        flush()
        try {
            val js = try {
                withContext(Dispatchers.IO) { api().view(prefs.projectId) }
            } catch (e: HttpError) {
                throw e
            } catch (e: Exception) {
                if (!resolve()) throw e
                flush()
                withContext(Dispatchers.IO) { api().view(prefs.projectId) }
            }
            needTsApp = false
            if (System.currentTimeMillis() - lastAltCheck > (if (viaTs) 120_000 else 600_000)) {
                lastAltCheck = System.currentTimeMillis()
                val base = activeBase ?: prefs.server
                val alts = withContext(Dispatchers.IO) { Net.serverUrls(base) }
                if (alts.isNotEmpty()) prefs.alts = (prefs.alts + alts).distinct().takeLast(12)
                // 🔒 ο server δέχεται πλέον μόνο μέσω Tailscale (https) → γίνεται η κύρια διεύθυνση
                if (alts.isNotEmpty() && alts.all { it.startsWith("https://") && Net.isTs(it) } &&
                    Api.normUrl(prefs.server) !in alts.map { Api.normUrl(it) }) {
                    prefs.server = alts[0]
                    message = UiMsg("🌍 Ο server είναι πλέον μόνο μέσω Tailscale: ${alts[0]}")
                }
                val h = withContext(Dispatchers.IO) { Net.serverHost(base) }
                if (h.isNotBlank() && h != prefs.serverHost) prefs.serverHost = h
                // ήρθες πάλι στο WiFi του server → πίσω στο τοπικό δίκτυο (πιο γρήγορο, χωρίς Tailscale)
                if (viaTs) {
                    val lan = withContext(Dispatchers.IO) {
                        (listOf(prefs.server) + prefs.alts).map { Api.normUrl(it) }.distinct()
                            .filter { !Net.isTs(it) && !it.contains(".local:") }.firstOrNull { Net.alive(it, 1500) }
                    }
                    if (lan != null) activeBase = lan
                }
            }
            prefs.cachedView = js.toString()
            prefs.cachedAt = System.currentTimeMillis()
            view = try { parseView(js) } catch (e: Exception) {
                lastError = "Η εικόνα του έργου δεν διαβάστηκε: ${e.message ?: e.javaClass.simpleName}"
                online = true; loading = false; return@launch
            }
            view?.project?.let { if (prefs.projectId != it.id) prefs.projectId = it.id }
            online = true
            pinError = false
            lastError = null
            if ((can("hs") || can("plan")) && System.currentTimeMillis() - hsCacheAt > 30 * 60_000 && unmetered()) {
                hsCacheAt = System.currentTimeMillis()
                launch(Dispatchers.IO) { cacheHsFilesNow() }
            }
            AppLog.pendingCrash()?.let { c ->
                launch(Dispatchers.IO) { if (postReport("💥 Αυτόματη αναφορά κατάρρευσης\n\n$c")) AppLog.clearCrash() }
            }
        } catch (e: HttpError) {
            online = false
            pinError = e.code == 401
            AppLog.add("refresh HTTP ${e.code}: ${e.message}")
            lastError = if (e.code == 401) null else "Ο server απάντησε σφάλμα ${e.code}: ${e.message}. " +
                "Αναβάθμισε το SiteLeader στον υπολογιστή/server στην τελευταία έκδοση."
        } catch (e: Exception) {
            online = false
            lastError = "Δεν βρέθηκε ο server (${e.message ?: e.javaClass.simpleName})."
            AppLog.add("refresh: $lastError")
        }
        loading = false
    }

    fun selectProject(id: String) {
        prefs.projectId = id
        refresh()
    }

    /** Στέλνει την ουρά (ενέργειες + φωτογραφίες). */
    suspend fun flush() = flushLock.withLock {
        if (prefs.queue().isEmpty()) { pending = 0; return@withLock }
        val r = withContext(Dispatchers.IO) { Outbox.flush(prefs, api()) }
        if (r.pinError) pinError = true
        if (r.errors.isNotEmpty()) { message = UiMsg("⚠ " + r.errors.joinToString("\n")); AppLog.add("ops: " + r.errors.joinToString(" | ")) }
        pending = prefs.queue().size
    }

    private fun today(): String = view?.today?.takeIf { it.isNotBlank() } ?: LocalDate.now().toString()

    private fun op(type: String): JSONObject = JSONObject().put("id", UUID.randomUUID().toString())
        .put("type", type).put("date", LocalDate.now().toString())

    /** Βάζει ενέργειες στην ουρά, ενημερώνει αμέσως την οθόνη και στέλνει. */
    private fun send(ops: List<JSONObject>, msg: String, undo: List<JSONObject>? = null) {
        ops.forEach { prefs.enqueue(it) }
        pending = prefs.queue().size
        view = view?.let { optimistic(it, ops) }
        message = UiMsg(msg, undo)
        viewModelScope.launch {
            flush()
            refresh()
        }
    }

    fun undo(ops: List<JSONObject>) = send(ops.map { JSONObject(it.toString()).put("id", UUID.randomUUID().toString()) },
        "↶ Αναιρέθηκε")

    private fun setOp(t: TaskV) = op("set").put("task", t.id).put("start", t.start).put("end", t.end)
        .put("progress", t.progress)

    private fun lockName() = deviceName()

    /** Μπαίνεις στο ημερολόγιο: κλείδωμα στον server (ανανεώνεται κάθε 60″, λήγει μόνο του σε 3′). */
    fun diaryEnter() {
        diaryJob?.cancel()
        diaryJob = viewModelScope.launch {
            while (isActive) {
                val pid = project?.id ?: prefs.projectId
                diaryChecking = diaryBusy == null && !diaryHeld
                val r = withContext(Dispatchers.IO) {
                    runCatching { api().lock(pid, if (diaryHeld) "renew" else "acquire", lockName()) }.getOrNull()
                }
                diaryChecking = false
                if (r == null) {                       // χωρίς σύνδεση: γράφεις, στέλνεται αργότερα
                    diaryBusy = null
                } else if (r.optBoolean("ok", true)) {
                    diaryHeld = true; diaryBusy = null
                } else {
                    diaryHeld = false
                    val o = r.optJSONObject("lock")
                    diaryBusy = LockV(o?.optString("by") ?: "", o?.optString("name") ?: "κάποιος",
                        o?.optInt("since") ?: 0, false)
                }
                delay(if (diaryBusy != null) 8_000 else 60_000)
            }
        }
    }

    private var diaryHeld = false

    fun diaryExit() {
        diaryJob?.cancel(); diaryJob = null
        diaryBusy = null
        if (diaryHeld) {
            diaryHeld = false
            val pid = project?.id ?: prefs.projectId
            viewModelScope.launch(Dispatchers.IO) { runCatching { api().lock(pid, "release", lockName()) } }
        }
    }

    /** 🐞 Αναφορά προς τον server: συσκευή, έκδοση, ρυθμίσεις σύνδεσης, ημερολόγιο εφαρμογής, κατάρρευση. */
    fun reportText(note: String): String = buildString {
        appendLine("📝 ${note.ifBlank { "(χωρίς σχόλιο)" }}")
        appendLine("App: SiteLeader Android ${gr.nikkpap.siteleader.BuildConfig.VERSION_NAME} (${gr.nikkpap.siteleader.BuildConfig.VERSION_CODE})")
        appendLine("Συσκευή: ${AppLog.device()} · όνομα: ${deviceName()}")
        appendLine("Server: ${prefs.server} · ενεργή: ${activeBase ?: "-"} · μέσω Tailscale: $viaTs")
        appendLine("Εναλλακτικές: ${prefs.alts.joinToString()} · όνομα server: ${prefs.serverHost}")
        appendLine("Tailscale αυτόματα: ${prefs.tsAuto} · εγκατεστημένο: ${Net.tsInstalled(getApplication())} · VPN: ${Net.vpnActive(getApplication())}")
        appendLine("Ρόλος: ${me.label} ${me.name} · online: $online · ουρά: ${prefs.queue().size} · σφάλμα: ${lastError ?: "-"}")
        appendLine("Έργο: ${project?.name ?: "-"} (${prefs.projectId})")
        AppLog.pendingCrash()?.let { appendLine("\n── 💥 Κατάρρευση ──\n$it") }
        appendLine("\n── Ημερολόγιο εφαρμογής ──")
        append(AppLog.text())
    }

    private fun postReport(txt: String): Boolean = runCatching {
        api().post("/api/report", txt.toByteArray(Charsets.UTF_8), "text/plain; charset=utf-8", 20000).optBoolean("ok")
    }.getOrDefault(false)

    fun sendReport(note: String, done: (Boolean) -> Unit) {
        viewModelScope.launch {
            val ok = withContext(Dispatchers.IO) { postReport(reportText(note)) }
            if (ok) AppLog.clearCrash()
            message = UiMsg(if (ok) "🐞 Η αναφορά στάλθηκε στον server – ευχαριστώ!" else
                "✖ Δεν στάλθηκε (χωρίς σύνδεση). Δοκίμασε όταν συνδεθείς.")
            done(ok)
        }
    }

    fun start(t: TaskV, force: Boolean = true) =
        send(listOf(op("start").put("task", t.id).put("force", force)), "▶ Ξεκίνησε: ${t.name}", listOf(setOp(t)))

    /** Κλείσιμο: πρώτα τσεκάρονται τα σημεία ελέγχου (αν ζητήθηκε), μετά ολοκλήρωση. */
    fun finish(t: TaskV, checks: List<Boolean>? = null) {
        val ops = mutableListOf<JSONObject>()
        checks?.forEachIndexed { i, d ->
            if (t.checklist.getOrNull(i)?.done != d) ops.add(op("check").put("task", t.id).put("index", i).put("done", d))
        }
        ops.add(op("finish").put("task", t.id))
        send(ops, "✔ Ολοκληρώθηκε: ${t.name}", listOf(setOp(t)))
    }

    /** ➡ Επόμενο στη θέση (το UI ζητά πρώτα τη λίστα ελέγχου αν χρειάζεται). */
    fun next(unitId: String, checks: List<Boolean>? = null) {
        val p = project ?: return
        val u = p.units.firstOrNull { it.id == unitId } ?: return
        val cur = u.currentTask ?: return
        val ops = mutableListOf<JSONObject>()
        val undo = mutableListOf(setOp(cur))
        if (cur.status == "progress") {
            checks?.forEachIndexed { i, d ->
                if (cur.checklist.getOrNull(i)?.done != d) ops.add(op("check").put("task", cur.id).put("index", i).put("done", d))
            }
            val idx = u.tasks.indexOf(cur)
            u.tasks.drop(idx + 1).firstOrNull { it.status == "todo" }?.let { undo.add(setOp(it)) }
        }
        ops.add(op("next").put("project", p.id).put("unit", unitId))
        val txt = if (cur.status == "progress") "✔ ${cur.name} → επόμενο" else "▶ Ξεκίνησε: ${cur.name}"
        send(ops, "${u.name}: $txt", undo)
    }

    fun setProgress(t: TaskV, pct: Int) = send(listOf(op("progress").put("task", t.id).put("pct", pct)), "${t.name}: $pct%")

    fun check(t: TaskV, index: Int, done: Boolean) =
        send(listOf(op("check").put("task", t.id).put("index", index).put("done", done)), if (done) "✓ Ελέγχθηκε" else "Αφαιρέθηκε ο έλεγχος")

    fun startMany(ts: List<TaskV>) = send(ts.map { op("start").put("task", it.id).put("force", true) },
        "▶ Ξεκίνησαν ${ts.size} εργασίες", ts.map { setOp(it) })

    private fun crewJson(lines: List<CrewLine>): org.json.JSONArray {
        val a = org.json.JSONArray()
        lines.filter { it.n > 0 }.forEach {
            a.put(JSONObject().put("sub", it.sub).put("trade", it.trade).put("n", it.n).put("hours", 0))
        }
        return a
    }

    /** 📓 ημέρα για την οποία γράφουμε (σήμερα ή προηγούμενη ημέρα από το ημερολόγιο) */
    var diaryDate by mutableStateOf(LocalDate.now().toString())
    /** 🖥 άνοιγμα οθόνης του web μέσα στην εφαρμογή (το ορίζει η πλοήγηση) */
    var openWeb: ((String) -> Unit)? = null

    fun log(task: TaskV, qty: Double, pct: Int?, lines: List<CrewLine>, machines: String, notes: String, done: Boolean) {
        val id = UUID.randomUUID().toString().take(12)
        val e = JSONObject().put("id", id).put("date", diaryDate.ifBlank { LocalDate.now().toString() }).put("task", task.id)
            .put("qty", qty).put("pct", pct ?: -1).put("crew", lines.firstOrNull()?.sub ?: "")
            .put("workers", lines.sumOf { it.n }).put("crew_lines", crewJson(lines))
            .put("machines", machines).put("notes", notes)
        val ops = listOf(op("log_add").put("task", task.id).put("entry", e).put("done", done))
        val undo = mutableListOf(op("log_del").put("id", id))
        if (done || task.status == "todo") undo.add(setOp(task))
        send(ops, "📓 Γράφτηκε στο ημερολόγιο", undo)
    }

    /** ➕ Συμπλήρωση υπάρχουσας εγγραφής της ημέρας (αντί για δεύτερη ίδια). */
    fun logMerge(entryId: String, task: TaskV, qty: Double, pct: Int?, lines: List<CrewLine>, machines: String,
                 notes: String, done: Boolean) {
        val ops = mutableListOf(op("log_edit").put("entry_id", entryId).put("add_qty", qty).put("pct", pct ?: -1)
            .put("crew_lines", crewJson(lines)).put("machines", machines).put("notes", notes))
        if (done && task.status != "done") ops.add(op("finish").put("task", task.id))
        send(ops, "📓 Η εγγραφή συμπληρώθηκε", if (done) listOf(setOp(task)) else null)
    }

    /** 📓 Άνοιγμα ημερολογίου σε συγκεκριμένη ημέρα (από την αναζήτηση) */
    var diaryJump by mutableStateOf<String?>(null)
    /** 🔍 τελευταία αναζήτηση (μένει όταν γυρνάς πίσω) */
    var lastSearch by mutableStateOf("")

    /** 🌦 Καιρός ημέρας με το χέρι – μία φορά την ημέρα, όποιος προλάβει (PC, web ή κινητό). force = διόρθωση (Site Manager) */
    fun wxSet(code: Int, tmin: String, tmax: String, precip: String, date: String = today(), force: Boolean = false) {
        val p = project ?: return
        val o = op("wx_day").put("project", p.id).put("date", date).put("code", code).put("via", "📱 κινητό")
        tmin.replace(',', '.').trim().toDoubleOrNull()?.let { o.put("tmin", it) }
        tmax.replace(',', '.').trim().toDoubleOrNull()?.let { o.put("tmax", it) }
        precip.replace(',', '.').trim().toDoubleOrNull()?.let { o.put("precip", it) }
        if (force) o.put("force", true)
        send(listOf(o), "🌦 Καιρός: ${wmoText(code)}")
    }

    fun stop(reason: String) {
        val p = project ?: return
        send(listOf(op("stop_add").put("project", p.id).put("reason", reason)), "⛔ Σήμερα: $reason – η μέρα δεν μετράει",
            listOf(op("stop_del").put("project", p.id)))
    }

    /** Φωτογραφία από την κάμερα → σμίκρυνση → ουρά → αποστολή. */
    // ── 🦺 H&S από το κινητό ──
    fun hsSet(pid: String, item: String, req: String, expiry: String? = null, ok: Boolean? = null) {
        val o = op("hs_doc").put("project", pid).put("item", item).put("req", req)
        if (expiry != null) o.put("expiry", expiry)
        if (ok != null) o.put("ok", ok)
        send(listOf(o), "🦺 $req: ενημερώθηκε")
    }

    private fun shrinkJpeg(src: File): File? {
        val o = BitmapFactory.Options().apply { inJustDecodeBounds = true }
        BitmapFactory.decodeFile(src.absolutePath, o)
        var s = 1
        while (o.outWidth / (s * 2) >= 2000 || o.outHeight / (s * 2) >= 2000) s *= 2
        val bm = BitmapFactory.decodeFile(src.absolutePath, BitmapFactory.Options().apply { inSampleSize = s }) ?: return null
        val bo = ByteArrayOutputStream()
        bm.compress(Bitmap.CompressFormat.JPEG, 85, bo)
        val f = File(getApplication<Application>().filesDir, "outbox").apply { mkdirs() }
            .let { File(it, UUID.randomUUID().toString() + ".jpg") }
        f.writeBytes(bo.toByteArray())
        src.delete()
        return f
    }

    /** 📷 Φωτογραφία εγγράφου (ασφάλεια, δίπλωμα…) → ανεβαίνει και μπαίνει στην απαίτηση. */
    fun hsPhoto(pid: String, item: String, req: String, src: File) = viewModelScope.launch {
        val out = withContext(Dispatchers.IO) { shrinkJpeg(src) } ?: run { message = UiMsg("✖ Η φωτογραφία δεν διαβάστηκε"); return@launch }
        val safe = req.filter { it.isLetterOrDigit() }.take(20).ifBlank { "doc" }
        val path = "photos/$pid/hs/${safe}_${LocalDate.now()}_${UUID.randomUUID().toString().take(6)}.jpg"
        prefs.enqueue(op("hs_photo").put("project", pid).put("item", item).put("req", req).put("file", out.absolutePath)
            .put("path", path))
        pending = prefs.queue().size
        message = UiMsg("📷 Το έγγραφο στέλνεται…")
        flush(); refresh()
    }

    // ── 📦 Logistics από το κινητό ──
    /** Νέα κίνηση (παραλαβή / ανάλωση / χρέωση / επιστροφή / πύλη) + φωτογραφίες. newItem = νέο είδος (όνομα, μονάδα…). */
    fun lgMove(pid: String, type: String, itemId: String?, newItem: JSONObject?, qty: String, who: String, sub: String,
               doc: String, plate: String, notes: String, photos: List<File>, done: (Boolean) -> Unit = {}) = viewModelScope.launch {
        val mid = UUID.randomUUID().toString().replace("-", "").take(12)
        val paths = mutableListOf<String>()
        val files = mutableListOf<Pair<File, String>>()
        withContext(Dispatchers.IO) {
            for (src in photos) {
                val out = shrinkJpeg(src) ?: continue
                val path = "photos/$pid/lg_${UUID.randomUUID().toString().replace("-", "").take(12)}.jpg"
                paths.add(path); files.add(out to path)
            }
        }
        val now = java.time.LocalTime.now()
        val mv = JSONObject().put("id", mid).put("type", type).put("qty", qty.replace(',', '.'))
            .put("who", who.trim()).put("sub", sub.trim()).put("doc", doc.trim()).put("plate", plate.trim())
            .put("notes", notes.trim()).put("date", LocalDate.now().toString())
            .put("time", "%02d:%02d".format(now.hour, now.minute)).put("photos", org.json.JSONArray(paths))
        if (newItem != null) mv.put("item", newItem) else if (!itemId.isNullOrBlank()) mv.put("item", itemId)
        val o = op("lg_move").put("project", pid).put("move", mv)
        prefs.enqueue(o)
        files.forEach { (f, path) -> prefs.enqueue(op("lg_file").put("file", f.absolutePath).put("path", path)) }
        pending = prefs.queue().size
        // άμεσα στην οθόνη (και χωρίς σήμα)
        view = view?.let { v ->
            val p = v.project
            if (p == null || p.id != pid) v else {
                val it0 = itemId?.let { id -> p.lg.items.firstOrNull { x -> x.id == id } }
                val q = qty.replace(',', '.').toDoubleOrNull() ?: if (type in setOf("checkout", "return")) 1.0 else 0.0
                val label = LG_LABELS[type] ?: type
                val nm = it0?.name ?: newItem?.optString("name") ?: plate.uppercase()
                val items = p.lg.items.map { x ->
                    if (x.id != itemId) x else when (type) {
                        "in" -> x.copy(stock = x.stock + q)
                        "out" -> x.copy(stock = x.stock - q)
                        "checkout" -> x.copy(holders = x.holders + gr.nikkpap.siteleader.data.LgHolder(who, LocalDate.now().toString(), q))
                        "return" -> x.copy(holders = x.holders.drop(1))
                        else -> x
                    }
                }
                val mvV = gr.nikkpap.siteleader.data.LgMoveV(mid, type, label, LocalDate.now().toString(),
                    "%02d:%02d".format(now.hour, now.minute), nm, q, who, doc, sub, plate.uppercase(), "", paths.size, pending = true)
                v.copy(project = p.copy(lg = p.lg.copy(items = items, recent = listOf(mvV) + p.lg.recent)))
            }
        }
        message = UiMsg("${LG_LABELS[type] ?: "📦"}: " + (itemId?.let { id -> project?.lg?.items?.firstOrNull { it.id == id }?.name }
            ?: newItem?.optString("name") ?: plate.uppercase()) + if (paths.isNotEmpty()) " · 📷 ${paths.size}" else "")
        done(true)
        flush(); refresh()
    }

    // ── 📌 Εκκρεμότητες από το κινητό ──
    /** Σμίκρυνση φωτογραφιών → (αρχείο, διαδρομή στον server). Μπαίνουν στην ουρά ΜΕΤΑ την εγγραφή. */
    private suspend fun prepPhotos(pid: String, photos: List<File>, prefix: String): List<Pair<File, String>> =
        withContext(Dispatchers.IO) {
            photos.mapNotNull { src ->
                shrinkJpeg(src)?.let { it to "photos/$pid/${prefix}_${UUID.randomUUID().toString().replace("-", "").take(12)}.jpg" }
            }
        }

    private fun queueFiles(files: List<Pair<File, String>>) =
        files.forEach { (f, path) -> prefs.enqueue(op("lg_file").put("file", f.absolutePath).put("path", path)) }

    /** Νέα εκκρεμότητα (με σημείο στην κάτοψη και φωτογραφίες «πριν»). */
    fun punchAdd(pid: String, item: JSONObject, photos: List<File>, done: () -> Unit = {}) = viewModelScope.launch {
        val id = UUID.randomUUID().toString().replace("-", "").take(12)
        item.put("id", id)
        val files = prepPhotos(pid, photos, "pn")
        val paths = files.map { it.second }
        if (paths.isNotEmpty()) item.put("photos", org.json.JSONArray(paths))
        prefs.enqueue(op("punch_add").put("project", pid).put("item", item))     // πρώτα η εγγραφή, μετά τα αρχεία
        queueFiles(files)
        pending = prefs.queue().size
        view = view?.let { v ->
            val p = v.project
            if (p == null || p.id != pid) v else {
                val pv = gr.nikkpap.siteleader.data.PunchV(id, (p.punch.maxOfOrNull { it.no } ?: 0) + 1, item.optString("title"),
                    item.optString("unit"), p.units.firstOrNull { it.id == item.optString("unit") }?.name ?: "", item.optString("sub"),
                    item.optString("due"), item.optString("prio", "normal"), "open", item.optString("notes"),
                    if (item.has("x")) item.optDouble("x").toFloat() else null, if (item.has("y")) item.optDouble("y").toFloat() else null,
                    emptyList(), emptyList(), "", LocalDate.now().toString(), "", "", pending = true)
                v.copy(project = p.copy(punch = listOf(pv) + p.punch))
            }
        }
        message = UiMsg("📌 ${item.optString("title")}" + if (paths.isNotEmpty()) " · 📷 ${paths.size}" else "")
        done()
        flush(); refresh()
    }

    /** Αλλαγή κατάστασης (🟠 έγινε / 🟢 κλείσιμο / 🔴 ξανανοίγει) και φωτογραφίες. */
    fun punchSet(pid: String, id: String, status: String?, photos: List<File>, note: String, done: () -> Unit = {}) = viewModelScope.launch {
        val o = op("punch_set").put("project", pid).put("id", id).put("note", note)
        if (status != null) o.put("status", status)
        val files = prepPhotos(pid, photos, "pn")
        if (files.isNotEmpty()) o.put("photos", org.json.JSONArray(files.map { it.second }))
        prefs.enqueue(o)
        queueFiles(files)
        pending = prefs.queue().size
        if (status != null) view = view?.let { v ->
            val p = v.project
            if (p == null || p.id != pid) v else v.copy(project = p.copy(punch = p.punch.map {
                if (it.id == id) it.copy(status = status, pending = true) else it }))
        }
        message = UiMsg(when (status) { "done" -> "🟠 Έγινε – για έλεγχο"; "ok" -> "🟢 Έκλεισε"; "open" -> "🔴 Ξανανοίγει"; else -> "📷 Προστέθηκε" })
        done()
        flush(); refresh()
    }

    // ── 📴 offline ──
    private var hsCacheAt = 0L

    private fun unmetered(): Boolean = runCatching {
        val cm = getApplication<Application>().getSystemService(android.net.ConnectivityManager::class.java)
        !cm.isActiveNetworkMetered
    }.getOrDefault(false)

    /** Κατεβάζει όλα τα αρχεία H&S στο κινητό, ώστε να ανοίγουν και χωρίς σήμα. → πόσα νέα */
    private fun cacheHsFilesNow(): Int {
        val dir = File(getApplication<Application>().cacheDir, "files").apply { mkdirs() }
        var n = 0
        project?.hs?.flatMap { it.reqs }?.flatMap { it.files }?.distinct()?.forEach { path ->
            val out = File(dir, path.substringAfterLast('/'))
            if (!out.exists() || out.length() == 0L) {
                runCatching { out.writeBytes(api().bytes("/files/" + Uri.encode(path, "/"), 60000)); n++ }
            }
        }
        return n
    }

    fun cacheHsFiles() = viewModelScope.launch {
        message = UiMsg("⬇ Αποθήκευση αρχείων H&S στο κινητό…")
        val n = withContext(Dispatchers.IO) { cacheHsFilesNow() }
        message = UiMsg("✔ Αρχεία H&S διαθέσιμα και χωρίς σήμα" + if (n > 0) " ($n νέα)" else "")
    }

    /** Εγγραφές που περιμένουν να σταλούν (για να φαίνονται και εκτός σύνδεσης). */
    fun pendingLogs(): List<String> = prefs.queue().filter { it.optString("type") == "log_add" }.mapNotNull { o ->
        val tid = o.optJSONObject("entry")?.optString("task") ?: o.optString("task")
        project?.task(tid)?.let { (u, t) -> "${u.name} · ${t.name}" }
    }

    /** Bytes αρχείου από τον server, με αποθήκευση στο κινητό (δουλεύει και offline μετά την 1η φορά). */
    fun fileBytes(path: String): ByteArray? {
        val dir = File(getApplication<Application>().cacheDir, "files").apply { mkdirs() }
        val out = File(dir, path.substringAfterLast('/'))
        return runCatching {
            if (!out.exists() || out.length() == 0L) out.writeBytes(api().bytes("/files/" + Uri.encode(path, "/"), 60000))
            out.readBytes()
        }.getOrNull() ?: out.takeIf { it.exists() }?.readBytes()
    }

    /** Άνοιγμα αρχείου από τον server (PDF, φωτογραφία…) με την κατάλληλη εφαρμογή του κινητού. */
    fun openFile(path: String) = viewModelScope.launch {
        val ctx = getApplication<Application>()
        message = UiMsg("⬇ Άνοιγμα…")
        val f = withContext(Dispatchers.IO) {
            runCatching {
                val dir = File(ctx.cacheDir, "files").apply { mkdirs() }
                val out = File(dir, path.substringAfterLast('/'))
                if (!out.exists() || out.length() == 0L) out.writeBytes(api().bytes("/files/" + Uri.encode(path, "/"), 60000))
                out
            }.getOrNull()
        } ?: run { message = UiMsg("✖ Δεν κατέβηκε (χωρίς σύνδεση;)"); return@launch }
        val ext = f.extension.lowercase()
        val mime = android.webkit.MimeTypeMap.getSingleton().getMimeTypeFromExtension(ext) ?: "*/*"
        val uri = androidx.core.content.FileProvider.getUriForFile(ctx, ctx.packageName + ".files", f)
        runCatching {
            ctx.startActivity(android.content.Intent(android.content.Intent.ACTION_VIEW).setDataAndType(uri, mime)
                .addFlags(android.content.Intent.FLAG_GRANT_READ_URI_PERMISSION or android.content.Intent.FLAG_ACTIVITY_NEW_TASK))
        }.onFailure { message = UiMsg("✖ Δεν υπάρχει εφαρμογή για «.$ext» στο κινητό") }
    }

    fun addPhoto(t: TaskV, src: File, caption: String) = viewModelScope.launch {
        val p = project ?: return@launch
        val out = withContext(Dispatchers.IO) {
            val o = BitmapFactory.Options().apply { inJustDecodeBounds = true }
            BitmapFactory.decodeFile(src.absolutePath, o)
            var s = 1
            while (o.outWidth / (s * 2) >= 1600 || o.outHeight / (s * 2) >= 1600) s *= 2
            val bm = BitmapFactory.decodeFile(src.absolutePath, BitmapFactory.Options().apply { inSampleSize = s })
                ?: return@withContext null
            val bo = ByteArrayOutputStream()
            bm.compress(Bitmap.CompressFormat.JPEG, 82, bo)
            val f = File(getApplication<Application>().filesDir, "outbox").apply { mkdirs() }
                .let { File(it, UUID.randomUUID().toString() + ".jpg") }
            f.writeBytes(bo.toByteArray())
            src.delete()
            f
        } ?: run { message = UiMsg("✖ Η φωτογραφία δεν διαβάστηκε"); return@launch }
        prefs.enqueue(op("photo").put("project", p.id).put("task", t.id).put("file", out.absolutePath)
            .put("caption", caption))
        pending = prefs.queue().size
        message = UiMsg("📷 Η φωτογραφία στέλνεται…")
        flush()
        refresh()
    }

    fun thumb(rel: String) {
        if (thumbs.containsKey(rel)) return
        thumbs[rel] = null
        viewModelScope.launch {
            val bm = withContext(Dispatchers.IO) {
                runCatching {
                    val b = api().bytes("/files/" + rel.split("/").joinToString("/") { Api.enc(it) })
                    val o = BitmapFactory.Options().apply { inSampleSize = 4 }
                    BitmapFactory.decodeByteArray(b, 0, b.size, o)
                }.getOrNull()
            }
            thumbs[rel] = bm
        }
    }

    // ── σύνδεση ──
    suspend fun test(url: String, pin: String): String? = withContext(Dispatchers.IO) {
        try {
            val a = Api(url, pin, deviceName())
            val st = a.status()
            if (st.optString("app") != "SiteLeader") return@withContext "Δεν είναι SiteLeader server"
            a.view("")
            null
        } catch (e: HttpError) {
            if (e.code == 401) "Λάθος PIN" else "Σφάλμα ${e.code}"
        } catch (e: Exception) {
            "Δεν απαντά (${e.message ?: "δίκτυο"})"
        }
    }

    /** 👤 Ονόματα χρηστών του server (για την είσοδο). null = δεν απαντά */
    suspend fun users(url: String): List<Pair<String, String>>? = withContext(Dispatchers.IO) {
        runCatching {
            val a = Api(url, "", deviceName()).get("/api/users/list", 5000).optJSONArray("users")
            if (a == null) emptyList() else (0 until a.length()).map { a.getJSONObject(it).let { o -> o.optString("id") to o.optString("name") } }
        }.getOrNull()
    }

    /** 🔑 όνομα + PIN → κλειδί συσκευής «tok:…» · null αν ο server δεν υποστηρίζει είσοδο (παλιός / χωρίς χρήστες) */
    suspend fun login(url: String, user: String, pin: String): String? = withContext(Dispatchers.IO) {
        try {
            val body = JSONObject().put("user", user).put("pin", pin).put("device", JSONObject().put("id", Api.devId)
                .put("name", "📱 " + deviceName()).put("kind", "android").put("model", "${Build.MANUFACTURER} ${Build.MODEL}")
                .put("app", "SiteLeader-Android/${gr.nikkpap.siteleader.BuildConfig.VERSION_NAME}"))
            val r = Api(url, "", deviceName()).post("/api/login", body.toString().toByteArray(Charsets.UTF_8), timeout = 15000)
            if (r.optBoolean("ok")) { loginMe = r.optJSONObject("me"); r.optString("token").ifBlank { null } } else null
        } catch (e: HttpError) {
            if (e.code == 404) null else throw e
        }
    }

    var loginUser by mutableStateOf("")
    @Volatile private var loginMe: JSONObject? = null

    /** Σύνδεση με είσοδο χρήστη: το κινητό κρατά μόνο το κλειδί της συσκευής (όχι το PIN). */
    fun connectLogin(url: String, pin: String, ts: List<String> = emptyList()) = viewModelScope.launch {
        val tok = try { login(url, loginUser, pin) } catch (e: Exception) {
            message = UiMsg("✖ " + (e.message ?: "Λάθος όνομα ή PIN")); return@launch
        }
        prefs.lastUser = loginUser
        connect(url, tok ?: pin, ts)
        loginMe?.let { m -> message = UiMsg("👋 Γεια σου ${m.optString("name")} · ${m.optString("label")}") }
        loginMe = null
    }

    fun connect(url: String, pin: String, ts: List<String> = emptyList()) {
        if (ts.isNotEmpty()) prefs.alts = (prefs.alts + ts).distinct()
        activeBase = null
        prefs.server = Api.normUrl(url)
        prefs.pin = pin
        prefs.projectId = ""
        view = null
        configured = true
        start()
    }

    fun disconnect() {
        poller?.cancel()
        prefs.server = ""
        prefs.cachedView = ""
        view = null
        online = null
        configured = false
    }

    fun applyInvite(url: String, pin: String?, ts: String? = null, host: String? = null) {
        val tsL = ts?.split(',')?.map { it.trim() }?.filter { it.isNotBlank() } ?: emptyList()
        val u = url.ifBlank { tsL.firstOrNull() ?: return }
        if (!host.isNullOrBlank()) prefs.serverHost = host
        // σύνδεση· αν δεν απαντά στο WiFi, ο συγχρονισμός ψάχνει μόνος του: σάρωση WiFi → Tailscale (ανοίγει) → όνομα server
        connect(u, pin ?: "", tsL)
        message = UiMsg("✔ Πρόσκληση: σύνδεση με τον server…")
    }

    /** 📨 Κείμενο πρόσκλησης για συνεργάτη (από τις ρυθμίσεις του κινητού). */
    fun inviteText(): String {
        val all = (listOf(prefs.server) + prefs.alts).map { Api.normUrl(it) }.filter { it.isNotBlank() }.distinct()
        val lan = all.firstOrNull { !Net.isTs(it) } ?: prefs.server
        val ts = all.filter { Net.isTs(it) }
        // με χρήστες: το δικό μου PIN δεν μοιράζεται – ο νέος παίρνει δικό του από τον Site Manager
        val pin = if (me.legacy) prefs.pin else ""
        val link = Invite.link(lan, pin, ts, prefs.serverHost, project?.name ?: "")
        val t = Invite.text(link, project?.name ?: "")
        return if (me.legacy) t else t + "\n\n🔑 Ζήτα το προσωπικό σου PIN από τον Site Manager (μπαίνει στην εφαρμογή στο «PIN»)."
    }

    suspend fun discover(progress: (Int, Int) -> Unit): List<String> = Discovery.find(progress)

    fun setThemeMode(t: String) { theme = t; prefs.theme = t }

    // ── OTA ──
    fun checkUpdate(manual: Boolean) = viewModelScope.launch {
        if (!manual && System.currentTimeMillis() - prefs.lastUpdateCheck < 12 * 3600_000L) return@launch
        try {
            update = Updater.check()
            prefs.lastUpdateCheck = System.currentTimeMillis()
            if (manual && update == null) message = UiMsg("✔ Έχετε την τελευταία έκδοση")
        } catch (e: Exception) {
            if (manual) message = UiMsg("Το GitHub δεν απαντά: ${e.message}")
        }
    }

    fun installUpdate() = viewModelScope.launch {
        val u = update ?: return@launch
        val ctx = getApplication<Application>()
        if (!Updater.canInstall(ctx)) { Updater.openInstallPermission(ctx); return@launch }
        try {
            updProgress = 0f
            val f = Updater.download(ctx, u) { updProgress = it }
            updProgress = -2f
            Updater.install(ctx, f)
        } catch (e: Exception) {
            updProgress = -2f
            message = UiMsg("✖ Λήψη: ${e.message}")
        }
    }

    fun cameraFile(): Pair<File, Uri> {
        val ctx = getApplication<Application>()
        val f = File(File(ctx.cacheDir, "camera").apply { mkdirs() }, "cam_${System.currentTimeMillis()}.jpg")
        return f to androidx.core.content.FileProvider.getUriForFile(ctx, "${ctx.packageName}.files", f)
    }

    // ── άμεση ενημέρωση οθόνης πριν απαντήσει ο server ──
    private fun optimistic(v: ViewV, ops: List<JSONObject>): ViewV {
        var p = v.project ?: return v
        val td = today()
        for (o in ops) {
            fun upd(id: String, f: (TaskV) -> TaskV) {
                p = p.copy(units = p.units.map { u ->
                    u.copy(tasks = u.tasks.map { if (it.id == id) f(it) else it })
                })
            }
            when (o.optString("type")) {
                "start" -> upd(o.optString("task")) { it.copy(status = "progress", start = td, end = "") }
                "finish" -> upd(o.optString("task")) { it.copy(status = "done", end = td, progress = 100) }
                "check" -> upd(o.optString("task")) { t ->
                    t.copy(checklist = t.checklist.mapIndexed { i, c -> if (i == o.optInt("index")) c.copy(done = o.optBoolean("done")) else c })
                }
                "progress" -> upd(o.optString("task")) { it.copy(progress = o.optInt("pct")) }
                "next" -> {
                    val u = p.units.firstOrNull { it.id == o.optString("unit") }
                    val cur = u?.currentTask
                    if (u != null && cur != null) {
                        if (cur.status == "progress") {
                            upd(cur.id) { it.copy(status = "done", end = td, progress = 100) }
                            val nx = u.tasks.drop(u.tasks.indexOf(cur) + 1).firstOrNull { it.status == "todo" }
                            if (nx != null) upd(nx.id) { it.copy(status = "progress", start = td) }
                            p = p.copy(units = p.units.map { x -> if (x.id == u.id) x.copy(current = nx?.id ?: "") else x })
                        } else upd(cur.id) { it.copy(status = "progress", start = td) }
                    }
                }
                "stop_add" -> p = p.copy(stopToday = true)
                "wx_day" -> if (o.optString("date") == td && (p.wxToday?.manual != true || o.optBoolean("force"))) {
                    val old = p.wxToday
                    val w = WxV(td, o.optInt("code"), o.optDouble("tmax").takeIf { !it.isNaN() } ?: old?.tmax,
                        o.optDouble("tmin").takeIf { !it.isNaN() } ?: old?.tmin, o.optDouble("precip").takeIf { !it.isNaN() } ?: (old?.precip ?: 0.0),
                        wmoText(o.optInt("code")), true, (if (old?.manual == true && old.by.isNotBlank()) old.by else me.display.ifBlank { deviceName() }), "📱 κινητό")
                    p = p.copy(wxToday = w, weatherToday = w.short, wxRecent = listOf(w) + p.wxRecent.filter { it.date != td })
                }
            }
        }
        return v.copy(project = p)
    }
}
