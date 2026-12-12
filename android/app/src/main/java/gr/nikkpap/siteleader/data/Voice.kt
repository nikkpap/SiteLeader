package gr.nikkpap.siteleader.data

import java.text.Normalizer

/**
 * 🎙 Φωνητική καταγραφή: «Ζυγός 3, σκυροδέτηση πεδίλων, 4 άτομα ΖΑΧΟΣ, ένα JCB, 80%»
 * → εργασία, συνεργείο, μηχανήματα, ποσοστό, ποσότητα, «τελείωσε».
 * Nikolaos K. Paridis (aka nikkpap) · ALU DEV TEAM
 */
object Voice {
    data class Result(
        val task: Pair<UnitV, TaskV>?, val crew: List<CrewLine>, val machines: List<String>,
        val pct: Int?, val qty: Double?, val done: Boolean, val text: String, val score: Int,
    ) {
        fun summary(): String = buildList {
            task?.let { add("🧱 ${it.first.name} · ${it.second.name}") }
            if (crew.isNotEmpty()) add("👷 " + crew.joinToString { "${it.n} ${it.sub.ifBlank { it.trade }}".trim() })
            if (machines.isNotEmpty()) add("🚜 " + machines.joinToString())
            pct?.let { add("📊 $it%") }
            qty?.let { add("📏 ${if (it % 1.0 == 0.0) it.toInt() else it}") }
            if (done) add("✔ τελείωσε")
        }.joinToString("\n")
    }

    fun fold(s: String): String = Normalizer.normalize(s.lowercase(), Normalizer.Form.NFD)
        .replace(Regex("\\p{Mn}+"), "").replace('ς', 'σ')

    private val WORDS = mapOf(
        "ενα" to 1, "ενασ" to 1, "μια" to 1, "μιαν" to 1, "δυο" to 2, "τρια" to 3, "τρεισ" to 3, "τεσσερα" to 4,
        "τεσσερισ" to 4, "πεντε" to 5, "εξι" to 6, "επτα" to 7, "εφτα" to 7, "οκτω" to 8, "οχτω" to 8, "εννια" to 9,
        "εννεα" to 9, "δεκα" to 10, "εντεκα" to 11, "δωδεκα" to 12, "δεκατρια" to 13, "δεκαπεντε" to 15, "εικοσι" to 20,
        "τριαντα" to 30, "σαραντα" to 40, "πενηντα" to 50, "εξηντα" to 60, "εβδομηντα" to 70, "ογδοντα" to 80,
        "ενενηντα" to 90, "εκατο" to 100,
    )

    private val MACHINES = listOf(
        "jcb" to "JCB", "bobcat" to "Bobcat", "εκσκαφεα" to "Εκσκαφέας", "εκσκαφε" to "Εκσκαφέας", "τσαπα" to "Τσάπα",
        "φαγανα" to "Φαγάνα", "φορτωτη" to "Φορτωτής", "γερανο" to "Γερανός", "γερανα" to "Γερανός",
        "μπετονιερα" to "Μπετονιέρα", "αντλια" to "Αντλία σκυροδέματος", "πρεσσα" to "Αντλία σκυροδέματος",
        "κομπρεσερ" to "Κομπρεσέρ", "οδοστρωτηρα" to "Οδοστρωτήρας", "κυλινδρο" to "Οδοστρωτήρας",
        "φορτηγο" to "Φορτηγό", "ανατρεπομενο" to "Ανατρεπόμενο", "καλαθοφορο" to "Καλαθοφόρο", "κλαρκ" to "Κλαρκ",
        "manitou" to "Manitou", "τηλεσκοπικο" to "Τηλεσκοπικός", "γεννητρια" to "Γεννήτρια", "δονητη" to "Δονητής",
        "σφυρι" to "Σφυρί", "μινι" to "Μίνι εκσκαφέας",
    )

    /** αριθμοί: ψηφία ή ελληνικές λέξεις → λίστα (θέση λέξης, τιμή) */
    private fun numbers(tok: List<String>): List<Pair<Int, Double>> = tok.mapIndexedNotNull { i, w ->
        w.replace(',', '.').toDoubleOrNull()?.let { i to it } ?: WORDS[w]?.let { i to it.toDouble() }
    }

    fun parse(text: String, p: ProjectV): Result {
        val f = fold(text)
        val tok = f.split(Regex("[^\\p{L}\\p{N}.,%]+")).map { it.trim('.', ',') }.filter { it.isNotBlank() }
        val nums = numbers(tok)
        fun numBefore(i: Int, span: Int = 2): Int? = nums.lastOrNull { it.first < i && it.first >= i - span }?.second?.toInt()

        // 📊 ποσοστό
        val pct = Regex("(\\d{1,3})\\s*(%|τοισ\\s*εκατο|τοισεκατο|στα\\s*εκατο)").find(f)?.groupValues?.get(1)?.toIntOrNull()
            ?.coerceIn(0, 100)
        // ✔ τελείωσε
        val done = Regex("τελειωσ|ολοκληρωθ|ολοκληρωσ|κλεισαμε|τελειωμ").containsMatchIn(f)
        // 📏 ποσότητα
        val qty = Regex("(\\d+(?:[.,]\\d+)?)\\s*(κυβικ|m3|μ3|κ\\.μ|μετρ|τετραγωνικ|τ\\.μ|m2|τεμαχ|τεμ\\b|τονο|τον\\b|κιλ)").find(f)
            ?.groupValues?.get(1)?.replace(',', '.')?.toDoubleOrNull()

        // 🧱 εργασία: τα περισσότερα κοινά λέξεις/αριθμοί με «θέση + εργασία»
        val words = tok.filter { (it.length >= 4 && it.toDoubleOrNull() == null) }.map { it.take(6) }.toSet()
        val digits = tok.filter { it.all(Char::isDigit) }.toSet()
        var best: Pair<UnitV, TaskV>? = null
        var bestScore = 0
        for ((u, t) in p.allTasks) {
            val ut = fold("${u.name} ${t.name}").split(Regex("[^\\p{L}\\p{N}]+")).filter { it.isNotBlank() }
            val uw = ut.filter { it.length >= 4 && it.toDoubleOrNull() == null }.map { it.take(6) }.toSet()
            val ud = ut.filter { it.all(Char::isDigit) }.toSet()
            var sc = (words intersect uw).size * 2 + (digits intersect ud).size * 3
            if (t.status == "progress") sc += 1
            if (t.status == "done") sc -= 2
            if (sc > bestScore) { bestScore = sc; best = u to t }
        }
        if (bestScore < 3) best = null

        // 👷 συνεργείο: υπεργολάβοι του έργου + «Ν άτομα/εργάτες»
        val crew = mutableListOf<CrewLine>()
        for (s in p.subs) {
            val sn = fold(s.name).split(Regex("[^\\p{L}\\p{N}]+")).firstOrNull { it.length >= 3 } ?: continue
            val i = tok.indexOfFirst { it.startsWith(sn.take(5)) }
            if (i >= 0) {
                val n = numBefore(i, 3) ?: tok.getOrNull(i + 1)?.let { w -> w.toIntOrNull() ?: WORDS[w] } ?: 1
                val trade = s.trades.firstOrNull { tr -> f.contains(fold(tr).take(5)) } ?: s.trades.firstOrNull() ?: ""
                crew.add(CrewLine(s.name, trade, n))
            }
        }
        val wi = tok.indexOfFirst { Regex("^(ατομ|εργατ|τεχνιτ|ανθρωπ|μαστορ|παιδια)").containsMatchIn(it) }
        if (wi >= 0) {
            val n = numBefore(wi, 2)
            if (n != null && crew.none { it.n == n }) {
                val trade = p.trades.firstOrNull { tr -> f.contains(fold(tr).take(5)) } ?: "Εργάτες"
                if (crew.size == 1 && crew[0].n == 1) crew[0] = crew[0].copy(n = n) else crew.add(CrewLine("", trade, n))
            }
        }

        // 🚜 μηχανήματα
        val machines = mutableListOf<String>()
        for ((k, name) in MACHINES) {
            val i = tok.indexOfFirst { it.startsWith(k) }
            if (i >= 0 && machines.none { it.endsWith(name) }) {
                val n = numBefore(i, 2) ?: 1
                machines.add(if (n > 1) "${n}× $name" else name)
            }
        }
        return Result(best, crew, machines, pct, qty, done, text, bestScore)
    }
}
