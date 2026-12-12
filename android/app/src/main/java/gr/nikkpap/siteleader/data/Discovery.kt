package gr.nikkpap.siteleader.data

import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.async
import kotlinx.coroutines.awaitAll
import kotlinx.coroutines.coroutineScope
import kotlinx.coroutines.sync.Semaphore
import kotlinx.coroutines.sync.withPermit
import kotlinx.coroutines.withContext
import org.json.JSONObject
import java.net.HttpURLConnection
import java.net.Inet4Address
import java.net.InetSocketAddress
import java.net.NetworkInterface
import java.net.Socket
import java.net.URL

/** Βρίσκει SiteLeader servers στο WiFi του κινητού (θύρα 8766). */
object Discovery {
    fun myIps(): List<String> = runCatching {
        NetworkInterface.getNetworkInterfaces().toList()
            .filter { it.isUp && !it.isLoopback }
            .flatMap { it.inetAddresses.toList() }
            .filterIsInstance<Inet4Address>()
            .filter { it.isSiteLocalAddress }
            .mapNotNull { it.hostAddress }
            .distinct()
    }.getOrDefault(emptyList())

    private fun portOpen(ip: String, ms: Int): Boolean = runCatching {
        Socket().use { it.connect(InetSocketAddress(ip, Api.PORT), ms) }; true
    }.getOrDefault(false)

    /** Το hostname που δηλώνει ο server στο /api/status (null = δεν είναι SiteLeader). */
    fun hostOf(host: String, port: Int = Api.PORT): String? = runCatching {
        val c = URL("http://$host:$port/api/status").openConnection() as HttpURLConnection
        c.connectTimeout = 1500; c.readTimeout = 2500
        try {
            if (c.responseCode != 200) return@runCatching null
            val j = JSONObject(c.inputStream.bufferedReader().use { it.readText() })
            if (j.optString("app") == "SiteLeader") j.optString("host") else null
        } finally { c.disconnect() }
    }.getOrNull()

    /** Ξαναβρίσκει τον ΙΔΙΟ server στο WiFi (π.χ. πήρε νέα IP από το router). */
    suspend fun findHost(want: String, port: Int = Api.PORT): String? = withContext(Dispatchers.IO) {
        val mine = myIps()
        if (mine.isEmpty()) return@withContext null
        val hosts = mine.map { it.substringBeforeLast('.') }.distinct().flatMap { n -> (1..254).map { "$n.$it" } }
            .filter { it !in mine }
        val sem = Semaphore(64)
        val hits = coroutineScope {
            hosts.map { ip ->
                async {
                    sem.withPermit {
                        if (!runCatching { Socket().use { it.connect(InetSocketAddress(ip, port), 450) }; true }.getOrDefault(false))
                            null
                        else hostOf(ip, port)?.let { h -> ip to h }
                    }
                }
            }.awaitAll().filterNotNull()
        }
        val m = hits.firstOrNull { want.isNotBlank() && it.second.equals(want, true) }
            ?: hits.singleOrNull()?.takeIf { want.isBlank() }
        m?.let { "http://${it.first}:$port" }
    }

    private fun isSiteLeader(host: String): Boolean = runCatching {
        val c = URL("http://$host:${Api.PORT}/api/status").openConnection() as HttpURLConnection
        c.connectTimeout = 1500; c.readTimeout = 2500
        try {
            if (c.responseCode != 200) return@runCatching false
            JSONObject(c.inputStream.bufferedReader().use { it.readText() }).optString("app") == "SiteLeader"
        } finally { c.disconnect() }
    }.getOrDefault(false)

    suspend fun find(progress: (Int, Int) -> Unit = { _, _ -> }): List<String> = withContext(Dispatchers.IO) {
        val mine = myIps()
        val hosts = mine.map { it.substringBeforeLast('.') }.distinct().flatMap { n -> (1..254).map { "$n.$it" } }
            .filter { it !in mine }
        val sem = Semaphore(64)
        var done = 0
        val found = coroutineScope {
            hosts.map { ip ->
                async {
                    sem.withPermit {
                        val ok = portOpen(ip, 450) && isSiteLeader(ip)
                        synchronized(this@Discovery) { done++; progress(done, hosts.size) }
                        if (ok) "http://$ip:${Api.PORT}" else null
                    }
                }
            }.awaitAll().filterNotNull()
        }
        if (found.isEmpty() && isSiteLeader("siteleader.local")) listOf("http://siteleader.local:${Api.PORT}") else found
    }
}
