package gr.nikkpap.siteleader.data

import org.json.JSONObject
import java.io.File

/** Αποστολή της ουράς (ενέργειες + φωτογραφίες) στον server. Χρησιμοποιείται από την εφαρμογή και το παρασκήνιο. */
object Outbox {
    data class Result(val sent: Int, val errors: List<String>, val pinError: Boolean, val offline: Boolean)

    private fun pretty(m: String): String = when {
        m.startsWith("checklist:") -> "Εκκρεμεί λίστα ελέγχου: " + m.removePrefix("checklist:")
        m.startsWith("deps:") -> "Πρώτα πρέπει να τελειώσουν: " + m.removePrefix("deps:")
        m.startsWith("qc:") -> "🧪 Δεν έχει περάσει ο ποιοτικός έλεγχος: " + m.removePrefix("qc:")
        else -> m
    }

    @Synchronized
    fun flush(prefs: Prefs, api: Api): Result {
        val q = prefs.queue()
        if (q.isEmpty()) return Result(0, emptyList(), false, false)
        val keep = mutableListOf<JSONObject>()
        val errors = mutableListOf<String>()
        var pin = false
        var offline = false
        var sent = 0
        val ops = q.filter { it.optString("type") != "photo" }
        if (ops.isNotEmpty()) {
            try {
                val r = api.ops(ops)
                val res = r.optJSONArray("results")
                if (res != null) for (i in 0 until res.length()) {
                    val o = res.getJSONObject(i)
                    if (!o.optBoolean("ok")) errors.add(pretty(o.optString("msg")))
                }
                sent += ops.size
            } catch (e: HttpError) {
                if (e.code == 401) pin = true
                if (e.code == 400) errors.add(e.message ?: "400") else keep.addAll(ops)
                if (e.code != 400) offline = e.code != 401
            } catch (e: Exception) {
                keep.addAll(ops); offline = true
            }
        }
        for (ph in q.filter { it.optString("type") == "photo" }) {
            if (offline || pin) { keep.add(ph); continue }
            try {
                val f = File(ph.optString("file"))
                if (f.exists()) {
                    api.photo(ph.optString("project"), ph.optString("task"), f.readBytes(),
                        ph.optString("caption"), ph.optString("date"))
                    f.delete()
                    sent++
                }
            } catch (e: Exception) {
                keep.add(ph); offline = true
            }
        }
        // ό,τι μπήκε στην ουρά όσο στέλναμε, μένει
        val ids = q.map { it.optString("id") }.toSet()
        prefs.saveQueue(keep + prefs.queue().filter { it.optString("id") !in ids })
        return Result(sent, errors, pin, offline)
    }
}
