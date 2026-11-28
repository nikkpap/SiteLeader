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

    @Synchronized
    fun enqueue(op: JSONObject) {
        val q = queue(); q.add(op); saveQueue(q)
    }
}
