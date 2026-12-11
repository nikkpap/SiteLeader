package gr.nikkpap.siteleader.data

import android.content.Context
import android.content.Intent
import android.net.ConnectivityManager
import android.net.NetworkCapabilities
import android.net.Uri
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.delay
import kotlinx.coroutines.withContext
import org.json.JSONObject
import java.net.HttpURLConnection
import java.net.URL

/**
 * 🌍 Σύνδεση από παντού: πρώτα το τοπικό δίκτυο (WiFi εργοταξίου), αλλιώς Tailscale.
 * Αν χρειαστεί, ανοίγει μόνο του το Tailscale (CONNECT_VPN) και το κλείνει όταν δεν χρειάζεται (DISCONNECT_VPN).
 * Nikolaos K. Paridis (aka nikkpap) · ALU DEV TEAM
 */
object Net {
    const val TS_PKG = "com.tailscale.ipn"
    private const val TS_RECEIVER = "com.tailscale.ipn.IPNReceiver"

    fun tsInstalled(ctx: Context): Boolean = runCatching {
        ctx.packageManager.getPackageInfo(TS_PKG, 0); true
    }.getOrDefault(false)

    /** Ανοίγει / κλείνει το Tailscale (χρειάζεται να έχει συνδεθεί μία φορά χειροκίνητα). */
    fun tsSend(ctx: Context, connect: Boolean) {
        runCatching {
            val i = Intent(if (connect) "com.tailscale.ipn.CONNECT_VPN" else "com.tailscale.ipn.DISCONNECT_VPN")
                .setClassName(TS_PKG, TS_RECEIVER)
            ctx.sendBroadcast(i)
        }
    }

    fun openTsStore(ctx: Context) {
        runCatching {
            ctx.startActivity(Intent(Intent.ACTION_VIEW, Uri.parse("market://details?id=$TS_PKG"))
                .addFlags(Intent.FLAG_ACTIVITY_NEW_TASK))
        }.onFailure {
            runCatching {
                ctx.startActivity(Intent(Intent.ACTION_VIEW, Uri.parse("https://play.google.com/store/apps/details?id=$TS_PKG"))
                    .addFlags(Intent.FLAG_ACTIVITY_NEW_TASK))
            }
        }
    }

    fun vpnActive(ctx: Context): Boolean = runCatching {
        val cm = ctx.getSystemService(ConnectivityManager::class.java)
        cm.allNetworks.any { cm.getNetworkCapabilities(it)?.hasTransport(NetworkCapabilities.TRANSPORT_VPN) == true }
    }.getOrDefault(false)

    /** 100.64.0.0/10 ή *.ts.net */
    fun isTs(url: String): Boolean {
        val h = runCatching { Uri.parse(Api.normUrl(url)).host ?: "" }.getOrDefault("")
        if (h.endsWith(".ts.net")) return true
        val p = h.split('.')
        if (p.size == 4 && p[0] == "100") {
            val b = p[1].toIntOrNull() ?: return false
            return b in 64..127
        }
        return false
    }

    /** Γρήγορος έλεγχος: είναι SiteLeader server; (χωρίς PIN) */
    fun alive(url: String, timeout: Int = 2500): Boolean = runCatching {
        val c = URL(Api.normUrl(url) + "/api/status").openConnection() as HttpURLConnection
        c.connectTimeout = timeout; c.readTimeout = timeout
        try {
            c.responseCode == 200 && JSONObject(c.inputStream.bufferedReader().readText()).optString("app") == "SiteLeader"
        } finally { c.disconnect() }
    }.getOrDefault(false)

    /** Όλες οι διευθύνσεις που ξέρει ο server για τον εαυτό του (τοπικές + Tailscale). */
    fun serverUrls(url: String): List<String> = runCatching {
        val c = URL(Api.normUrl(url) + "/api/status").openConnection() as HttpURLConnection
        c.connectTimeout = 4000; c.readTimeout = 4000
        try {
            val a = JSONObject(c.inputStream.bufferedReader().readText()).optJSONArray("urls")
            if (a == null) emptyList() else (0 until a.length()).mapNotNull { a.optJSONObject(it)?.optString("url") }
                .filter { it.isNotBlank() }
        } finally { c.disconnect() }
    }.getOrDefault(emptyList())

    data class Pick(val url: String?, val startedTs: Boolean, val needTsApp: Boolean)

    /** Βρίσκει πού απαντά ο server: τοπικά → Tailscale (το ανοίγει μόνο του αν επιτρέπεται). */
    suspend fun pick(ctx: Context, cands: List<String>, allowTs: Boolean): Pick = withContext(Dispatchers.IO) {
        val all = cands.map { Api.normUrl(it) }.filter { it.isNotBlank() }.distinct()
        val local = all.filter { !isTs(it) }
        val ts = all.filter { isTs(it) }
        for (u in local + ts) if (alive(u)) return@withContext Pick(u, false, false)
        if (ts.isEmpty() || !allowTs) return@withContext Pick(null, false, false)
        if (!tsInstalled(ctx)) return@withContext Pick(null, false, true)
        var started = false
        if (!vpnActive(ctx)) { tsSend(ctx, true); started = true }
        repeat(12) {
            delay(1500)
            for (u in ts) if (alive(u, 3000)) return@withContext Pick(u, started, false)
        }
        Pick(null, started, false)
    }
}
