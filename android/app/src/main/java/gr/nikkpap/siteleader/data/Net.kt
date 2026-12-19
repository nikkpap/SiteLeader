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

    @Volatile private var tsSuffixCache = ""

    /** Το όνομα του δικτύου Tailscale (π.χ. «tail1451f3.ts.net»), από τα DNS domains του VPN. */
    fun tsSuffix(ctx: Context): String {
        runCatching {
            val cm = ctx.getSystemService(ConnectivityManager::class.java)
            for (n in cm.allNetworks) {
                if (cm.getNetworkCapabilities(n)?.hasTransport(NetworkCapabilities.TRANSPORT_VPN) != true) continue
                val d = cm.getLinkProperties(n)?.domains ?: continue
                d.split(' ', ',').map { it.trim().trimEnd('.') }.firstOrNull { it.endsWith(".ts.net") }
                    ?.let { tsSuffixCache = it; return it }
            }
        }
        return tsSuffixCache
    }

    /** Πλήρες όνομα Tailscale μιας συσκευής από το DNS του Tailscale (100.x ή σκέτο όνομα → rhea.tailXXXX.ts.net). */
    private fun tsFqdn(host: String): String = runCatching {
        val ip = java.net.InetAddress.getByName(host)
        val a = ip.hostAddress ?: ""
        if (!a.startsWith("100.")) "" else ip.canonicalHostName.trimEnd('.').takeIf { it.endsWith(".ts.net") } ?: ""
    }.getOrDefault("")

    /**
     * 🔒 Server «μόνο μέσω Tailscale» (π.χ. NAS με Tailscale serve): απαντά στο https://όνομα.tailXXXX.ts.net.
     * Από «rhea», «http://rhea:8766», «http://100.x.y.z:8766» φτιάχνει και τις https διευθύνσεις (πρώτες).
     */
    fun tsExpand(ctx: Context, urls: List<String>): List<String> {
        val suf = tsSuffix(ctx)
        val extra = mutableListOf<String>()
        for (u in urls) {
            val h = hostOf(u).lowercase().trimEnd('.')
            if (h.isBlank() || h == "localhost") continue
            when {
                h.endsWith(".ts.net") -> extra += "https://$h"
                h.matches(Regex("""\d+\.\d+\.\d+\.\d+""")) -> if (isTs(u)) tsFqdn(h).takeIf { it.isNotBlank() }?.let { extra += "https://$it" }
                !h.contains('.') -> {
                    if (suf.isNotBlank()) extra += "https://$h.$suf"
                    else tsFqdn(h).takeIf { it.isNotBlank() }?.let { extra += "https://$it" }
                }
            }
        }
        return (extra + urls).distinct()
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

    /** Όνομα (hostname) του server, από το /api/status. */
    fun serverHost(url: String): String = runCatching {
        val c = URL(Api.normUrl(url) + "/api/status").openConnection() as HttpURLConnection
        c.connectTimeout = 4000; c.readTimeout = 4000
        try { JSONObject(c.inputStream.bufferedReader().readText()).optString("host") } finally { c.disconnect() }
    }.getOrDefault("")

    fun portOf(url: String): Int = runCatching { Uri.parse(Api.normUrl(url)).port }.getOrDefault(-1)
        .let { if (it > 0) it else Api.PORT }

    data class Pick(val url: String?, val startedTs: Boolean, val needTsApp: Boolean, val lan: Boolean = false)

    @Volatile private var lastScan = 0L

    /**
     * Βρίσκει μόνο του πού απαντά ο server:
     * 1) γνωστές διευθύνσεις στο WiFi  2) σάρωση WiFi για τον ίδιο server (νέα IP)
     * 3) ανοίγει μόνο του το Tailscale → γνωστές διευθύνσεις Tailscale + όνομα MagicDNS του server.
     */
    suspend fun pick(ctx: Context, cands: List<String>, allowTs: Boolean, host: String = "", lanScan: Boolean = true): Pick =
        withContext(Dispatchers.IO) {
            val all = cands.map { Api.normUrl(it) }.filter { it.isNotBlank() }.distinct()
            val port = all.firstOrNull()?.let { portOf(it) } ?: Api.PORT
            val local = all.filter { !isTs(it) }
            val ts = all.filter { isTs(it) }
            for (u in local) if (alive(u)) return@withContext Pick(u, false, false)
            // 2) σάρωση WiFi (το πολύ κάθε 2′, μόνο αν το κινητό έχει τοπική IP)
            if (lanScan && host.isNotBlank() && System.currentTimeMillis() - lastScan > 120_000 && Discovery.myIps().isNotEmpty()) {
                lastScan = System.currentTimeMillis()
                Discovery.findHost(host, port)?.let { return@withContext Pick(it, false, false, lan = true) }
            }
            for (u in ts) if (alive(u)) return@withContext Pick(u, false, false)
            // 3) Tailscale (MagicDNS: το σκέτο όνομα του server λύνεται μέσα στο δίκτυο Tailscale)
            val magic = if (host.isNotBlank()) listOf("http://${host.lowercase()}:$port") else emptyList()
            val tsC = (ts + magic).distinct()
            if (!allowTs || tsC.isEmpty()) return@withContext Pick(null, false, false)
            if (!tsInstalled(ctx)) return@withContext Pick(null, false, true)
            var started = false
            if (!vpnActive(ctx)) { tsSend(ctx, true); started = true }
            repeat(12) {
                delay(1500)
                for (u in tsExpand(ctx, tsC)) if (alive(u, 3000)) return@withContext Pick(u, started, false)
            }
            Pick(null, started, false)
        }

    /** Ανοίγει την εφαρμογή Tailscale (για την πρώτη, χειροκίνητη σύνδεση). */
    fun openTsApp(ctx: Context) {
        runCatching {
            ctx.startActivity(ctx.packageManager.getLaunchIntentForPackage(TS_PKG)!!.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK))
        }.onFailure { openTsStore(ctx) }
    }

    /** Σκέτο όνομα / IP από διεύθυνση: "http://siteleader:8766" → "siteleader" */
    fun hostOf(url: String): String = runCatching { Uri.parse(Api.normUrl(url)).host ?: "" }.getOrDefault("")

    data class TsFind(val url: String?, val started: Boolean, val state: String)

    /**
     * 🌍 Εύρεση μέσω Tailscale χωρίς να ξέρουμε διεύθυνση: ανοίγει το Tailscale, περιμένει να συνδεθεί
     * και δοκιμάζει ονόματα MagicDNS (π.χ. «siteleader» = η πλακέτα) και διευθύνσεις 100.x.
     * state: "ok" · "noapp" (δεν είναι εγκατεστημένο) · "novpn" (δεν συνδέθηκε – θέλει πρώτη χειροκίνητη σύνδεση) · "notfound"
     */
    suspend fun tsFind(ctx: Context, cands: List<String>, onStep: (String) -> Unit = {}): TsFind = withContext(Dispatchers.IO) {
        if (!tsInstalled(ctx)) return@withContext TsFind(null, false, "noapp")
        val urls = cands.map { c ->
            val n = Api.normUrl(c)
            if (n.isBlank()) "" else n
        }.filter { it.isNotBlank() }.distinct()
        var started = false
        if (!vpnActive(ctx)) {
            onStep("🌍 Ανοίγω το Tailscale…")
            tsSend(ctx, true); started = true
            var ok = false
            for (i in 0 until 20) { delay(1000); if (vpnActive(ctx)) { ok = true; break } }
            if (!ok) return@withContext TsFind(null, true, "novpn")
        }
        onStep("🌍 Ψάχνω τον server στο Tailscale…")
        repeat(10) {
            for (u in tsExpand(ctx, urls)) if (alive(u, 3000)) return@withContext TsFind(u, started, "ok")
            delay(1500)
        }
        TsFind(null, started, "notfound")
    }
}
