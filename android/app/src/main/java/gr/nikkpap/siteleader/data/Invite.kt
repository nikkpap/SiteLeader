package gr.nikkpap.siteleader.data

import android.net.Uri

/**
 * 📨 Πρόσκληση: siteleader://connect?url=…&pin=…&ts=…&host=…&name=…
 * Ο σύνδεσμος μπορεί να είναι μέσα σε οποιοδήποτε μήνυμα (Viber / WhatsApp / email) – τον βρίσκουμε μόνοι μας.
 * Nikolaos K. Paridis (aka nikkpap) · ALU DEV TEAM
 */
object Invite {
    data class Inv(val url: String, val pin: String, val ts: List<String>, val host: String, val name: String)

    private val RE = Regex("siteleader://connect\\?[^\\s\"'<>]+")

    fun parse(text: String?): Inv? {
        val m = RE.find(text ?: return null) ?: return null
        return runCatching {
            val u = Uri.parse(m.value)
            val url = u.getQueryParameter("url").orEmpty()
            val ts = (u.getQueryParameter("ts") ?: "").split(',').map { it.trim() }.filter { it.isNotBlank() }
            if (url.isBlank() && ts.isEmpty()) null
            else Inv(url, u.getQueryParameter("pin").orEmpty(), ts, u.getQueryParameter("host").orEmpty(),
                u.getQueryParameter("name").orEmpty())
        }.getOrNull()
    }

    fun link(url: String, pin: String, ts: List<String>, host: String, name: String): String {
        val b = Uri.Builder().scheme("siteleader").authority("connect").appendQueryParameter("url", url)
            .appendQueryParameter("pin", pin)
        if (ts.isNotEmpty()) b.appendQueryParameter("ts", ts.take(3).joinToString(","))
        if (host.isNotBlank()) b.appendQueryParameter("host", host)
        if (name.isNotBlank()) b.appendQueryParameter("name", name.take(60))
        return b.build().toString()
    }

    fun text(link: String, name: String): String = buildString {
        appendLine("🏗 Πρόσκληση στο SiteLeader" + if (name.isNotBlank()) " – $name" else "")
        appendLine()
        appendLine("1️⃣ Κατέβασε την εφαρμογή Android:")
        appendLine("https://github.com/nikkpap/SiteLeader/releases/latest")
        appendLine()
        appendLine("2️⃣ Αντέγραψε ΟΛΟ αυτό το μήνυμα και άνοιξε το SiteLeader → «📨 Επικόλληση πρόσκλησης». Συνδέεται μόνο του:")
        appendLine("   πρώτα ψάχνει στο WiFi, αλλιώς ανοίγει μόνο του το Tailscale και ψάχνει εκεί.")
        appendLine("   (Για σύνδεση εκτός WiFi εργοταξίου χρειάζεσαι πρόσβαση Tailscale – ζήτα τη από τον υπεύθυνο.)")
        appendLine()
        append(link)
    }
}
