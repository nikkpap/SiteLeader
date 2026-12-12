package gr.nikkpap.siteleader.data

import android.content.Context
import android.os.Build
import java.io.File
import java.text.SimpleDateFormat
import java.util.Date
import java.util.Locale

/**
 * 🐞 Ημερολόγιο εφαρμογής (τελευταίες 600 γραμμές) + καταρρεύσεις → «Αποστολή αναφοράς» στον server.
 * Nikolaos K. Paridis (aka nikkpap) · ALU DEV TEAM
 */
object AppLog {
    private val lines = ArrayDeque<String>()
    private val fmt = SimpleDateFormat("dd/MM HH:mm:ss", Locale.US)
    private var crashFile: File? = null

    @Synchronized
    fun add(msg: String) {
        lines.addLast("${fmt.format(Date())}  $msg")
        while (lines.size > 600) lines.removeFirst()
    }

    @Synchronized
    fun text(): String = lines.joinToString("\n")

    /** Καταρρεύσεις: γράφονται σε αρχείο και στέλνονται μόνες τους στην επόμενη σύνδεση. */
    fun install(ctx: Context) {
        crashFile = File(ctx.filesDir, "crash.txt")
        val prev = Thread.getDefaultUncaughtExceptionHandler()
        Thread.setDefaultUncaughtExceptionHandler { t, e ->
            runCatching {
                crashFile?.writeText("💥 ${fmt.format(Date())} thread=${t.name}\n${e.stackTraceToString()}\n\n── log ──\n${text()}")
            }
            prev?.uncaughtException(t, e)
        }
    }

    fun pendingCrash(): String? = crashFile?.takeIf { it.exists() }?.readText()
    fun clearCrash() { runCatching { crashFile?.delete() } }

    fun device(): String = "${Build.MANUFACTURER} ${Build.MODEL} · Android ${Build.VERSION.RELEASE} (SDK ${Build.VERSION.SDK_INT})"
}
