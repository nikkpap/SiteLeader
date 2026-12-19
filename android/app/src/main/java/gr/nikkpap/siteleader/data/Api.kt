package gr.nikkpap.siteleader.data

import gr.nikkpap.siteleader.BuildConfig
import org.json.JSONObject
import java.net.HttpURLConnection
import java.net.URL
import java.net.URLEncoder

class HttpError(val code: Int, msg: String) : Exception(msg)

/** Επικοινωνία με τον SiteLeader server (πλακέτα ή υπολογιστής). */
class Api(base: String, private val pin: String, private val device: String) {
    val base: String = normUrl(base)

    companion object {
        const val PORT = 8766
        fun normUrl(u: String): String {
            var s = u.trim().trimEnd('/')
            if (s.isEmpty()) return s
            // «rhea.tail1234.ts.net» / https://… → https χωρίς θύρα (Tailscale serve) · «192.168.1.150» → http://…:8766
            if (!s.startsWith("http://", true) && !s.startsWith("https://", true))
                s = (if (s.contains(".ts.net", true)) "https://" else "http://") + s
            val hostPart = s.substringAfter("://").substringBefore('/')
            if (s.startsWith("http://", true) && !hostPart.contains(':')) {
                val path = s.substringAfter("://").removePrefix(hostPart)
                s = "http://$hostPart:$PORT$path"
            }
            return s
        }
        fun enc(s: String): String = URLEncoder.encode(s, "UTF-8")
        /** 📱 ID συσκευής (ορίζεται στην εκκίνηση της εφαρμογής) */
        @Volatile var devId: String = ""
    }

    private fun open(path: String, method: String, timeout: Int): HttpURLConnection =
        (URL(base + path).openConnection() as HttpURLConnection).apply {
            requestMethod = method
            connectTimeout = timeout; readTimeout = timeout + 10000
            setRequestProperty("User-Agent", "SiteLeader-Android/${BuildConfig.VERSION_NAME}")
            setRequestProperty("X-PIN", pin)
            setRequestProperty("X-Device", enc("📱 $device").replace("+", "%20"))
            setRequestProperty("X-Device-Id", devId)
            setRequestProperty("X-Device-Kind", "android")
            setRequestProperty("X-Device-Model", enc("${android.os.Build.MANUFACTURER} ${android.os.Build.MODEL}").replace("+", "%20"))
            setRequestProperty("X-App", "SiteLeader-Android/${BuildConfig.VERSION_NAME}")
        }

    private fun read(c: HttpURLConnection): ByteArray {
        val code = c.responseCode
        if (code !in 200..299) {
            val msg = runCatching { c.errorStream?.bufferedReader()?.readText() }.getOrNull() ?: ""
            val m = runCatching { JSONObject(msg).optString("msg") }.getOrNull()
            throw HttpError(code, m?.takeIf { it.isNotBlank() } ?: "HTTP $code")
        }
        return c.inputStream.use { it.readBytes() }
    }

    fun get(path: String, timeout: Int = 8000): JSONObject {
        val c = open(path, "GET", timeout)
        try { return JSONObject(String(read(c), Charsets.UTF_8)) } finally { c.disconnect() }
    }

    fun bytes(path: String, timeout: Int = 15000): ByteArray {
        val c = open(path, "GET", timeout)
        try { return read(c) } finally { c.disconnect() }
    }

    fun post(path: String, body: ByteArray, ctype: String = "application/json", timeout: Int = 15000): JSONObject {
        val c = open(path, "POST", timeout)
        c.doOutput = true
        c.setRequestProperty("Content-Type", ctype)
        c.setFixedLengthStreamingMode(body.size)
        try {
            c.outputStream.use { it.write(body) }
            return JSONObject(String(read(c), Charsets.UTF_8))
        } finally { c.disconnect() }
    }

    fun status(): JSONObject = get("/api/status", 5000)
    fun view(project: String): JSONObject = get("/api/view" + if (project.isNotBlank()) "?project=${enc(project)}" else "")
    fun ops(ops: List<JSONObject>): JSONObject {
        val a = org.json.JSONArray(); ops.forEach { a.put(it) }
        return post("/api/ops", JSONObject().put("ops", a).toString().toByteArray(Charsets.UTF_8))
    }
    /** Κλείδωμα ημερολογίου: acquire / renew / release → {"ok", "lock"} */
    fun lock(project: String, action: String, name: String): JSONObject =
        post("/api/lock", JSONObject().put("project", project).put("action", action).put("name", name)
            .toString().toByteArray(Charsets.UTF_8), timeout = 6000)
    fun photo(project: String, task: String, jpeg: ByteArray, caption: String, date: String): JSONObject =
        post("/api/photo?project=${enc(project)}&task=${enc(task)}&caption=${enc(caption)}&date=${enc(date)}",
            jpeg, "image/jpeg", 60000)
}
