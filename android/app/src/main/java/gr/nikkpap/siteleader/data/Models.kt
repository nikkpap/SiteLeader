package gr.nikkpap.siteleader.data

import org.json.JSONArray
import org.json.JSONObject

/** Η «εικόνα» του έργου όπως τη δίνει ο server (/api/view). Nikolaos K. Paridis (aka nikkpap) · ALU DEV TEAM */
data class CheckItem(val text: String, val done: Boolean)

data class TaskV(
    val id: String, val name: String, val status: String, val progress: Int, val weight: Int,
    val start: String, val end: String, val days: Int, val planStart: String, val planEnd: String, val planDays: Int,
    val uom: String, val qtyTotal: Double, val qtyDone: Double, val checklist: List<CheckItem>,
    val depsOpen: List<String>, val photos: List<String>, val late: Boolean,
)

data class UnitV(val id: String, val name: String, val pct: Double, val done: Boolean, val current: String, val tasks: List<TaskV>) {
    val currentTask: TaskV? get() = tasks.firstOrNull { it.id == current }
}

data class LogLine(
    val id: String, val task: String, val unit: String, val notes: String, val qty: Double, val auto: Boolean,
    val taskId: String = "", val part: String = "", val by: String = "", val crew: String = "", val machines: String = "",
    val workers: Int = 0,
)

/** Γραμμή προσωπικού: εργολάβος · ειδικότητα · άτομα */
data class CrewLine(val sub: String, val trade: String, val n: Int)

data class SubV(val name: String, val trades: List<String>)

data class HsAlert(val days: Int, val name: String, val req: String)

/** 🗺 Κάτοψη προόδου */
data class PlanPin(val unit: String, val x: Float, val y: Float, val name: String, val pct: Double, val started: Boolean,
                   val task: String = "", val kind: String = "unit")
data class PlanV(val image: String, val w: Int, val h: Int, val size: Int, val pins: List<PlanPin>)

/** 🦺 H&S για το κινητό */
data class HsReqV(val name: String, val exp: Boolean, val state: String, val days: Int?, val expiry: String,
                  val files: List<String>, val notes: String, val hint: String)
data class HsItemV(val id: String, val name: String, val kind: String, val sub: String, val state: String,
                   val bad: Int, val next: String, val info: String, val reqs: List<HsReqV>)

/** 📌 Εκκρεμότητα (punch list): σημείο στην κάτοψη (x,y 0..1), φωτογραφίες πριν / μετά. */
data class PunchV(val id: String, val no: Int, val title: String, val unit: String, val unitName: String, val sub: String,
                  val due: String, val prio: String, val status: String, val notes: String, val x: Float?, val y: Float?,
                  val photos: List<String>, val photosDone: List<String>, val by: String, val created: String,
                  val doneBy: String, val doneDate: String, val pending: Boolean = false) {
    val late: Boolean get() = status != "ok" && due.isNotBlank() && due < java.time.LocalDate.now().toString()
}

/** 🗂 Σχέδιο με την τελευταία αναθεώρηση. */
data class DrawingV(val id: String, val no: String, val title: String, val disc: String, val rev: String, val date: String,
                    val file: String, val note: String, val n: Int, val isNew: Boolean)

/** 📦 Logistics: είδη (απόθεμα, χρεώσεις εργαλείων), τελευταίες κινήσεις, οχήματα μέσα στο εργοτάξιο. */
data class LgHolder(val who: String, val date: String, val qty: Double)
data class LgItemV(val id: String, val name: String, val kind: String, val unit: String, val code: String,
                   val stock: Double, val min: Double?, val sub: String, val holders: List<LgHolder>) {
    val low: Boolean get() = min != null && stock < min
    val held: Double get() = holders.sumOf { it.qty }
}
data class LgMoveV(val id: String, val type: String, val label: String, val date: String, val time: String,
                   val item: String, val qty: Double, val who: String, val doc: String, val sub: String,
                   val plate: String, val by: String, val photos: Int, val pending: Boolean = false)
data class LgGateV(val plate: String, val time: String, val doc: String, val sub: String)
data class LgV(val items: List<LgItemV> = emptyList(), val recent: List<LgMoveV> = emptyList(),
               val gate: List<LgGateV> = emptyList(), val subs: List<String> = emptyList()) {
    /** Είδος από δική μας ετικέτα QR (SLG:id), id ή barcode/κωδικό (χωρίς κενά/κεφαλαία). */
    fun find(raw: String): LgItemV? {
        val c = raw.trim().let { if (it.startsWith("SLG:", true)) it.substring(4) else it }
        if (c.isBlank()) return null
        items.firstOrNull { it.id == c }?.let { return it }
        val f = c.replace(" ", "").uppercase()
        return items.firstOrNull { it.code.replace(" ", "").uppercase() == f && it.code.isNotBlank() }
    }
}

/** Ποιος γράφει τώρα στο ημερολόγιο (ένας-ένας). */
data class LockV(val by: String, val name: String, val since: Int, val mine: Boolean)

data class Sched(val planned: Double, val actual: Double, val delay: Int, val spi: Double?)

data class ProjectV(
    val id: String, val name: String, val location: String, val pct: Double,
    val done: Int, val progress: Int, val todo: Int, val total: Int, val sched: Sched?,
    val stopToday: Boolean, val weatherToday: String?, val units: List<UnitV>, val todayLog: List<LogLine>,
    val crews: List<String>, val machines: List<String>, val days: List<DayLogV> = emptyList(),
    val subs: List<SubV> = emptyList(), val trades: List<String> = emptyList(), val lastCrew: List<CrewLine> = emptyList(),
    val workHours: Double = 0.0, val hsAlerts: List<HsAlert> = emptyList(), val lock: LockV? = null,
    val hs: List<HsItemV> = emptyList(), val plan: PlanV? = null, val lg: LgV = LgV(),
    val modules: Map<String, Boolean> = emptyMap(), val punch: List<PunchV> = emptyList(),
    val drawings: List<DrawingV> = emptyList(),
) {
    /** 🧩 Module ενεργό στο έργο; (παλιός server χωρίς modules: ό,τι υπήρχε ήδη μένει ανοιχτό) */
    fun mod(k: String): Boolean = modules[k] ?: (k in setOf("plan", "hs", "logistics"))
    fun task(id: String): Pair<UnitV, TaskV>? {
        for (u in units) for (t in u.tasks) if (t.id == id) return u to t
        return null
    }
    val allTasks: List<Pair<UnitV, TaskV>> get() = units.flatMap { u -> u.tasks.map { u to it } }
}

data class ViewV(val today: String, val projects: List<Pair<String, String>>, val project: ProjectV?, val me: MeV = MeV())

/** 👥 Ποιος είμαι στον server (ρόλος + δικαιώματα). legacy = ο server δεν έχει χρήστες → όλα επιτρέπονται. */
data class MeV(val name: String = "", val role: String = "", val label: String = "", val caps: Set<String> = emptySet(),
               val legacy: Boolean = true, val shared: Boolean = false, val fullName: String = "", val title: String = "") {
    fun can(cap: String) = legacy || cap in caps
    /** «Νικόλαος Παρίδης · Site Manager» (από τον λογαριασμό) */
    val display: String get() = listOf(fullName.ifBlank { name }, title).filter { it.isNotBlank() }.joinToString(" · ")
}

/** 📓 Μία προηγούμενη ημέρα του ημερολογίου */
data class DayLogV(val date: String, val stop: Boolean, val stopReason: String, val weather: String?, val people: Int, val entries: List<LogLine>)

private fun JSONArray?.strings(): List<String> =
    if (this == null) emptyList() else (0 until length()).map { optString(it) }

private fun JSONArray?.objs(): List<JSONObject> =
    if (this == null) emptyList() else (0 until length()).mapNotNull { optJSONObject(it) }

fun parseView(js: JSONObject): ViewV {
    val projs = js.optJSONArray("projects")
    val list = if (projs == null) emptyList() else (0 until projs.length()).map {
        val o = projs.getJSONObject(it); o.optString("id") to o.optString("name")
    }
    val p = js.optJSONObject("project")
    val m = js.optJSONObject("me")
    val me = if (m == null) MeV() else MeV(m.optString("name"), m.optString("role"), m.optString("label"),
        m.optJSONArray("caps").strings().toSet(), m.optBoolean("legacy", false), m.optBoolean("shared", false),
        m.optString("full_name"), m.optString("title"))
    return ViewV(js.optString("today"), list, p?.let { parseProject(it) }, me)
}

fun parseProject(p: JSONObject): ProjectV {
    val c = p.optJSONObject("counts") ?: JSONObject()
    val s = p.optJSONObject("schedule")
    val units = p.optJSONArray("units") ?: JSONArray()
    val wx = p.optJSONObject("weather_today")
    val wxs = wx?.let {
        "${"%.0f".format(it.optDouble("tmin"))}/${"%.0f".format(it.optDouble("tmax"))}°C · ${"%.1f".format(it.optDouble("precip"))}mm"
    }
    val tl = p.optJSONArray("today_log") ?: JSONArray()
    return ProjectV(
        id = p.optString("id"), name = p.optString("name"), location = p.optString("location"),
        pct = p.optDouble("pct", 0.0), done = c.optInt("done"), progress = c.optInt("progress"), todo = c.optInt("todo"),
        total = p.optInt("total"),
        sched = s?.let { Sched(it.optDouble("planned"), it.optDouble("actual"), it.optInt("delay"),
            if (it.isNull("spi")) null else it.optDouble("spi")) },
        stopToday = p.optBoolean("stop_today"), weatherToday = wxs,
        units = (0 until units.length()).map { parseUnit(units.getJSONObject(it)) },
        todayLog = (0 until tl.length()).map {
            val o = tl.getJSONObject(it)
            LogLine(o.optString("id"), o.optString("task"), o.optString("unit"), o.optString("notes"),
                o.optDouble("qty", 0.0), o.optBoolean("auto"), o.optString("task_id"), o.optString("part"),
                o.optString("by"), o.optString("crew"), o.optString("machines"), o.optInt("workers"))
        },
        crews = p.optJSONArray("crews").strings(), machines = p.optJSONArray("machines").strings(),
        subs = p.optJSONArray("subs").objs().map { SubV(it.optString("name"), it.optJSONArray("trades").strings()) },
        trades = p.optJSONArray("trades").strings(),
        lastCrew = p.optJSONArray("last_crew").objs().map { CrewLine(it.optString("sub"), it.optString("trade"), it.optInt("n")) },
        days = p.optJSONArray("days").objs().map { d ->
            DayLogV(d.optString("date"), d.optBoolean("stop"), d.optString("stop_reason"),
                if (d.isNull("weather")) null else d.optString("weather").takeIf { it.isNotBlank() }, d.optInt("people"),
                d.optJSONArray("entries").objs().map { o ->
                    LogLine(o.optString("id"), o.optString("task"), o.optString("unit"), o.optString("notes"),
                        o.optDouble("qty", 0.0), o.optBoolean("auto"), o.optString("task_id"), o.optString("part"),
                        o.optString("by"), o.optString("crew"), o.optString("machines"), o.optInt("workers"))
                })
        },
        workHours = p.optDouble("work_hours", 0.0),
        hsAlerts = p.optJSONArray("hs_alerts").objs().map { HsAlert(it.optInt("days"), it.optString("name"), it.optString("req")) },
        plan = p.optJSONObject("plan")?.let { o ->
            PlanV(o.optString("image"), o.optInt("w"), o.optInt("h"), o.optInt("size", 28),
                o.optJSONArray("pins").objs().map {
                    PlanPin(it.optString("unit"), it.optDouble("x").toFloat(), it.optDouble("y").toFloat(), it.optString("name"),
                        it.optDouble("pct"), it.optBoolean("started"), it.optString("task"), it.optString("kind", "unit"))
                })
        },
        hs = p.optJSONObject("hs")?.optJSONArray("items").objs().map { x ->
            HsItemV(x.optString("id"), x.optString("name"), x.optString("kind"), x.optString("sub"), x.optString("state"),
                x.optInt("bad"), x.optString("next"), x.optString("info"),
                x.optJSONArray("reqs").objs().map { r ->
                    HsReqV(r.optString("name"), r.optBoolean("exp"), r.optString("state"),
                        if (r.isNull("days")) null else r.optInt("days"), r.optString("expiry"),
                        r.optJSONArray("files").strings(), r.optString("notes"), r.optString("hint"))
                })
        },
        modules = p.optJSONObject("modules")?.let { o -> o.keys().asSequence().associateWith { k -> o.optBoolean(k) } } ?: emptyMap(),
        drawings = p.optJSONArray("drawings").objs().map { d ->
            DrawingV(d.optString("id"), d.optString("no"), d.optString("title"), d.optString("disc"), d.optString("rev"),
                d.optString("date"), d.optString("file"), d.optString("note"), d.optInt("n"), d.optBoolean("new"))
        },
        punch = p.optJSONArray("punch").objs().map { x ->
            PunchV(x.optString("id"), x.optInt("no"), x.optString("title"), x.optString("unit"), x.optString("unit_name"),
                x.optString("sub"), x.optString("due"), x.optString("prio", "normal"), x.optString("status", "open"),
                x.optString("notes"), if (x.isNull("x")) null else x.optDouble("x").toFloat(),
                if (x.isNull("y")) null else x.optDouble("y").toFloat(),
                x.optJSONArray("photos").strings(), x.optJSONArray("photos_done").strings(), x.optString("by"),
                x.optString("created"), x.optString("done_by"), x.optString("done_date"))
        },
        lg = p.optJSONObject("lg")?.let { o ->
            LgV(
                items = o.optJSONArray("items").objs().map { x ->
                    LgItemV(x.optString("id"), x.optString("name"), x.optString("kind", "material"), x.optString("unit"),
                        x.optString("code"), x.optDouble("stock", 0.0),
                        x.optString("min").toDoubleOrNull(), x.optString("sub"),
                        x.optJSONArray("holders").objs().map { h -> LgHolder(h.optString("who"), h.optString("date"), h.optDouble("qty", 1.0)) })
                },
                recent = o.optJSONArray("recent").objs().map { m ->
                    LgMoveV(m.optString("id"), m.optString("type"), m.optString("label"), m.optString("date"), m.optString("time"),
                        m.optString("item"), m.optDouble("qty", 0.0), m.optString("who"), m.optString("doc"), m.optString("sub"),
                        m.optString("plate"), m.optString("by"), m.optInt("photos"))
                },
                gate = o.optJSONArray("gate").objs().map { g -> LgGateV(g.optString("plate"), g.optString("time"), g.optString("doc"), g.optString("sub")) },
                subs = o.optJSONArray("subs").strings(),
            )
        } ?: LgV(),
        lock = p.optJSONObject("lock")?.let { LockV(it.optString("by"), it.optString("name"), it.optInt("since"), it.optBoolean("mine")) },
    )
}

fun parseUnit(u: JSONObject): UnitV {
    val ts = u.optJSONArray("tasks") ?: JSONArray()
    return UnitV(u.optString("id"), u.optString("name"), u.optDouble("pct", 0.0), u.optBoolean("done"),
        u.optString("current"), (0 until ts.length()).map { parseTask(ts.getJSONObject(it)) })
}

fun parseTask(t: JSONObject): TaskV {
    val cl = t.optJSONArray("checklist") ?: JSONArray()
    return TaskV(
        id = t.optString("id"), name = t.optString("name"), status = t.optString("status"),
        progress = t.optInt("progress"), weight = t.optInt("weight"), start = t.optString("start"), end = t.optString("end"),
        days = t.optInt("days"), planStart = t.optString("plan_start"), planEnd = t.optString("plan_end"),
        planDays = t.optInt("plan_days"), uom = t.optString("uom"), qtyTotal = t.optDouble("qty_total", 0.0),
        qtyDone = t.optDouble("qty_done", 0.0),
        checklist = (0 until cl.length()).map { val o = cl.getJSONObject(it); CheckItem(o.optString("text"), o.optBoolean("done")) },
        depsOpen = t.optJSONArray("deps_open").strings(), photos = t.optJSONArray("photos").strings(),
        late = t.optBoolean("late"),
    )
}

/** «2026-11-28» → «28/11» */
fun shortDate(iso: String): String = if (iso.length >= 10) "${iso.substring(8, 10)}/${iso.substring(5, 7)}" else "—"
