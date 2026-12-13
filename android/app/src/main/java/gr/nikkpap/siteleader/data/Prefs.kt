package gr.nikkpap.siteleader.data

import android.content.Context
import org.json.JSONArray
import org.json.JSONObject

/** Ρυθμίσεις + αποθηκευμένη εικόνα + ουρά ενεργειών (για όταν δεν υπάρχει σύνδεση). */
class Prefs(ctx: Context) {
    private val sp = ctx.getSharedPreferences("siteleader", Context.MODE_PRIVATE)

    var server: String
        get() = sp.getString("server", "") ?: ""
        set(v) = sp.edit().putString("server", v).apply()
    var pin: String
        get() = sp.getString("pin", "") ?: ""
        set(v) = sp.edit().putString("pin", v).apply()
    var device: String
        get() = sp.getString("device", "") ?: ""
        set(v) = sp.edit().putString("device", v).apply()
    var projectId: String
        get() = sp.getString("project", "") ?: ""
        set(v) = sp.edit().putString("project", v).apply()
    var theme: String
        get() = sp.getString("theme", "system") ?: "system"
        set(v) = sp.edit().putString("theme", v).apply()
    var cachedView: String
        get() = sp.getString("view", "") ?: ""
        set(v) = sp.edit().putString("view", v).apply()
    var lastUpdateCheck: Long
        get() = sp.getLong("upd", 0)
        set(v) = sp.edit().putLong("upd", v).apply()
    var remindedDay: String
        get() = sp.getString("reminded", "") ?: ""
        set(v) = sp.edit().putString("reminded", v).apply()
    var reminders: Boolean
        get() = sp.getBoolean("reminders", true)
        set(v) = sp.edit().putBoolean("reminders", v).apply()

    /** Άλλες διευθύνσεις του ίδιου server (τοπικές + Tailscale), μία ανά γραμμή. */
    var alts: List<String>
        get() = (sp.getString("alts", "") ?: "").split('\n').filter { it.isNotBlank() }
        set(v) = sp.edit().putString("alts", v.distinct().joinToString("\n")).apply()
    /** 🌍 Tailscale αυτόματα όταν ο server δεν βρίσκεται στο τοπικό δίκτυο */
    var tsAuto: Boolean
        get() = sp.getBoolean("ts_auto", true)
        set(v) = sp.edit().putBoolean("ts_auto", v).apply()
    /** κλείσιμο του Tailscale όταν κλείνει η εφαρμογή (μόνο αν το άνοιξε η εφαρμογή) */
    var tsOff: Boolean
        get() = sp.getBoolean("ts_off", true)
        set(v) = sp.edit().putBoolean("ts_off", v).apply()
    /** η εφαρμογή φαίνεται στην οθόνη (για το αυτόματο κλείσιμο του Tailscale) */
    var appVisible: Boolean
        get() = sp.getBoolean("app_visible", false)
        set(v) = sp.edit().putBoolean("app_visible", v).apply()
    /** όνομα του server (hostname) – για να τον ξαναβρίσκει σε νέα IP ή στο Tailscale (MagicDNS) */
    var serverHost: String
        get() = sp.getString("server_host", "") ?: ""
        set(v) = sp.edit().putString("server_host", v).apply()
    /** 🦺 τελευταία ημέρα που ειδοποιήθηκε για λήξεις H&S */
    /** πότε φορτώθηκαν τελευταία φορά τα στοιχεία από τον server (για offline) */
    var cachedAt: Long
        get() = sp.getLong("cached_at", 0L)
        set(v) = sp.edit().putLong("cached_at", v).apply()
    var hsNotifiedDay: String
        get() = sp.getString("hs_notified", "") ?: ""
        set(v) = sp.edit().putString("hs_notified", v).apply()
    var tsStartedByApp: Boolean
        get() = sp.getBoolean("ts_started", false)
        set(v) = sp.edit().putBoolean("ts_started", v).apply()

    val configured: Boolean get() = server.isNotBlank()

    // ── ουρά ενεργειών ──
    @Synchronized
    fun queue(): MutableList<JSONObject> {
        val a = runCatching { JSONArray(sp.getString("queue", "[]")) }.getOrDefault(JSONArray())
        return (0 until a.length()).map { a.getJSONObject(it) }.toMutableList()
    }

    @Synchronized
    fun saveQueue(q: List<JSONObject>) {
        val a = JSONArray(); q.forEach { a.put(it) }
        sp.edit().putString("queue", a.toString()).apply()
    }

    /** 📱 Μόνιμο ID αυτής της συσκευής (μητρώο συσκευών του server) */
    val deviceId: String
        get() = sp.getString("device_id", null) ?: ("and-" + java.util.UUID.randomUUID().toString().replace("-", "").take(14))
            .also { sp.edit().putString("device_id", it).apply() }
    var lastUser: String
        get() = sp.getString("last_user", "") ?: ""
        set(v) = sp.edit().putString("last_user", v).apply()

    @Synchronized
    fun enqueue(op: JSONObject) {
        val q = queue(); q.add(op); saveQueue(q)
    }

    /** ☁ Αρχεία που έφτασαν στον server και περιμένουν επιβεβαίωση «ανέβηκε στο cloud» για να σβηστούν. */
    @Synchronized
    fun cloudWait(): MutableList<JSONObject> {
        val a = runCatching { JSONArray(sp.getString("cloud_wait", "[]")) }.getOrDefault(JSONArray())
        return (0 until a.length()).map { a.getJSONObject(it) }.toMutableList()
    }

    @Synchronized
    fun saveCloudWait(l: List<JSONObject>) {
        val a = JSONArray(); l.forEach { a.put(it) }
        sp.edit().putString("cloud_wait", a.toString()).apply()
    }
}
