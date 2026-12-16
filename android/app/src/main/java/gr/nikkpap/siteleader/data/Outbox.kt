package gr.nikkpap.siteleader.data

import org.json.JSONArray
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

    /** ☁ Το αρχείο έφτασε στον server: ΔΕΝ σβήνεται ακόμα – κρατιέται μέχρι ο server να πει ότι ανέβηκε στο cloud. */
    private fun hold(prefs: Prefs, f: File, rel: String) {
        if (rel.isBlank()) { f.delete(); return }
        val dir = File(f.parentFile?.parentFile ?: f.parentFile, "cloudwait").apply { mkdirs() }
        val dst = File(dir, f.name)
        if (!f.renameTo(dst)) { f.copyTo(dst, true); f.delete() }
        prefs.saveCloudWait(prefs.cloudWait() + JSONObject().put("f", dst.absolutePath).put("rel", rel)
            .put("t", System.currentTimeMillis()))
    }

    /** ☁ Ρωτά τον server ποια αρχεία ανέβηκαν στο cloud → μόνο αυτά σβήνονται από το κινητό.
     *  Χωρίς σύνδεση: τίποτα δεν σβήνεται. Server χωρίς cloud: τα κρατά ο server → σβήνονται εδώ. */
    fun cloudCheck(prefs: Prefs, api: Api): Int {
        val w = prefs.cloudWait()
        if (w.isEmpty()) return 0
        val a = JSONArray(); w.forEach { a.put(it.optString("rel")) }
        val (on, done) = try {
            val r = api.post("/api/cloud/done", JSONObject().put("files", a).toString().toByteArray(Charsets.UTF_8),
                timeout = 10000)
            val d = r.optJSONArray("done")
            r.optBoolean("on", false) to (if (d == null) emptySet() else (0 until d.length()).map { d.getString(it) }.toSet())
        } catch (e: HttpError) {
            if (e.code == 404) false to emptySet<String>() else return w.size      // παλιός server (χωρίς cloud) / σφάλμα
        } catch (e: Exception) {
            return w.size                                                         // 📡 εκτός σύνδεσης → κρατιούνται
        }
        val keep = w.filter { o ->
            val gone = !on || o.optString("rel") in done
            if (gone) runCatching { File(o.optString("f")).delete() }
            !gone
        }
        // ό,τι προστέθηκε όσο ρωτούσαμε, μένει
        val seen = w.map { it.optString("f") }.toSet()
        prefs.saveCloudWait(keep + prefs.cloudWait().filter { it.optString("f") !in seen })
        return keep.size
    }

    @Synchronized
    fun flush(prefs: Prefs, api: Api): Result {
        runCatching { cloudCheck(prefs, api) }
        val q = prefs.queue()
        if (q.isEmpty()) return Result(0, emptyList(), false, false)
        val keep = mutableListOf<JSONObject>()
        val errors = mutableListOf<String>()
        var pin = false
        var offline = false
        var sent = 0
        val ops = q.filter { it.optString("type") !in setOf("photo", "hs_photo", "lg_file") }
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
                    val r = api.photo(ph.optString("project"), ph.optString("task"), f.readBytes(),
                        ph.optString("caption"), ph.optString("date"))
                    hold(prefs, f, if (r.optBoolean("ok")) r.optString("file") else "")
                    sent++
                }
            } catch (e: Exception) {
                keep.add(ph); offline = true
            }
        }
        // 🦺 φωτογραφία εγγράφου H&S: ανέβασμα αρχείου → σύνδεση με την απαίτηση
        for (ph in q.filter { it.optString("type") == "hs_photo" }) {
            if (offline || pin) { keep.add(ph); continue }
            try {
                val f = File(ph.optString("file"))
                if (f.exists()) {
                    val path = ph.optString("path")
                    api.post("/api/file?path=" + Api.enc(path), f.readBytes(), "application/octet-stream", 60000)
                    val op = JSONObject().put("id", ph.optString("id")).put("type", "hs_doc")
                        .put("project", ph.optString("project")).put("item", ph.optString("item"))
                        .put("req", ph.optString("req")).put("add_file", path)
                    val r = api.ops(listOf(op)).optJSONArray("results")?.optJSONObject(0)
                    if (r != null && !r.optBoolean("ok")) errors.add(pretty(r.optString("msg")))
                    hold(prefs, f, path)
                    sent++
                }
            } catch (e: HttpError) {
                if (e.code == 401) pin = true
                if (e.code == 403) errors.add(e.message ?: "403") else { keep.add(ph); offline = true }
            } catch (e: Exception) {
                keep.add(ph); offline = true
            }
        }
        // 📦 φωτογραφίες logistics (δελτίο, φορτίο, πινακίδα): η κίνηση έχει ήδη τη διαδρομή → ανεβαίνει μόνο το αρχείο
        for (ph in q.filter { it.optString("type") == "lg_file" }) {
            if (offline || pin) { keep.add(ph); continue }
            try {
                val f = File(ph.optString("file"))
                if (f.exists()) {
                    val path = ph.optString("path")
                    api.post("/api/file?path=" + Api.enc(path), f.readBytes(), "application/octet-stream", 60000)
                    hold(prefs, f, path)
                    sent++
                }
            } catch (e: HttpError) {
                if (e.code == 401) pin = true
                if (e.code == 403) errors.add(e.message ?: "403") else { keep.add(ph); offline = true }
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
