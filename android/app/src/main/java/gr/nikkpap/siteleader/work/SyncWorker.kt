package gr.nikkpap.siteleader.work

import android.Manifest
import android.app.NotificationChannel
import android.app.NotificationManager
import android.app.PendingIntent
import android.content.Context
import android.content.Intent
import android.content.pm.PackageManager
import android.os.Build
import androidx.core.app.NotificationCompat
import androidx.core.app.NotificationManagerCompat
import androidx.work.Constraints
import androidx.work.CoroutineWorker
import androidx.work.ExistingPeriodicWorkPolicy
import androidx.work.NetworkType
import androidx.work.PeriodicWorkRequestBuilder
import androidx.work.WorkManager
import androidx.work.WorkerParameters
import gr.nikkpap.siteleader.MainActivity
import gr.nikkpap.siteleader.data.Api
import gr.nikkpap.siteleader.data.Net
import gr.nikkpap.siteleader.data.Outbox
import gr.nikkpap.siteleader.data.Prefs
import gr.nikkpap.siteleader.data.parseView
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.withContext
import java.time.LocalDate
import java.time.LocalTime
import java.util.concurrent.TimeUnit

/** Στο παρασκήνιο: στέλνει ό,τι έμεινε στην ουρά και θυμίζει στις 16:00 αν δεν γράφτηκε τίποτα σήμερα. */
class SyncWorker(ctx: Context, p: WorkerParameters) : CoroutineWorker(ctx, p) {
    override suspend fun doWork(): Result = withContext(Dispatchers.IO) {
        val prefs = Prefs(applicationContext)
        if (!prefs.configured) return@withContext Result.success()
        val dev = prefs.device.ifBlank { "${Build.MANUFACTURER} ${Build.MODEL}" }
        var base = prefs.server
        var started = false
        // 🌍 ο server δεν απαντά εδώ → άλλη διεύθυνση / Tailscale (μόνο αν περιμένουν ενέργειες στην ουρά)
        if (!Net.alive(base)) {
            val r = Net.pick(applicationContext, listOf(prefs.server) + prefs.alts,
                prefs.tsAuto && prefs.queue().isNotEmpty(), prefs.serverHost)
            r.url?.let { base = it }
            if (r.lan && r.url != null) prefs.server = r.url
            started = r.startedTs
        }
        val api = Api(base, prefs.pin, dev)
        runCatching { Outbox.flush(prefs, api) }
        if (started && prefs.tsOff) Net.tsSend(applicationContext, false)    // το ανοίξαμε εμείς → το κλείνουμε
        runCatching {
            val js = api.view(prefs.projectId)
            prefs.cachedView = js.toString()
            val p = parseView(js).project
            val today = LocalDate.now().toString()
            if (prefs.reminders && p != null && LocalTime.now().hour >= 16 && prefs.remindedDay != today &&
                p.todayLog.isEmpty() && !p.stopToday && p.progress > 0 && LocalDate.now().dayOfWeek.value <= 6) {
                notify(applicationContext, "📓 Τι έγινε σήμερα στο εργοτάξιο;",
                    "${p.name}: δεν έχει γραφτεί τίποτα σήμερα. Πάτα για να το γράψεις (ή «⛔ Δεν δουλέψαμε»).")
                prefs.remindedDay = today
            }
        }
        Result.success()
    }

    companion object {
        private const val CH = "reminders"

        fun channel(ctx: Context) {
            if (Build.VERSION.SDK_INT >= 26) {
                val nm = ctx.getSystemService(NotificationManager::class.java)
                nm.createNotificationChannel(NotificationChannel(CH, "Υπενθυμίσεις", NotificationManager.IMPORTANCE_DEFAULT))
            }
        }

        fun schedule(ctx: Context) {
            val req = PeriodicWorkRequestBuilder<SyncWorker>(30, TimeUnit.MINUTES)
                .setConstraints(Constraints.Builder().setRequiredNetworkType(NetworkType.CONNECTED).build())
                .build()
            WorkManager.getInstance(ctx).enqueueUniquePeriodicWork("sync", ExistingPeriodicWorkPolicy.KEEP, req)
        }

        fun notify(ctx: Context, title: String, text: String) {
            if (Build.VERSION.SDK_INT >= 33 &&
                ctx.checkSelfPermission(Manifest.permission.POST_NOTIFICATIONS) != PackageManager.PERMISSION_GRANTED) return
            val pi = PendingIntent.getActivity(ctx, 0, Intent(ctx, MainActivity::class.java),
                PendingIntent.FLAG_IMMUTABLE or PendingIntent.FLAG_UPDATE_CURRENT)
            val n = NotificationCompat.Builder(ctx, CH)
                .setSmallIcon(android.R.drawable.ic_menu_edit)
                .setContentTitle(title).setContentText(text)
                .setStyle(NotificationCompat.BigTextStyle().bigText(text))
                .setContentIntent(pi).setAutoCancel(true).build()
            NotificationManagerCompat.from(ctx).notify(17, n)
        }
    }
}
