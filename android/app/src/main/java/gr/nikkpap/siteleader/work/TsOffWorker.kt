package gr.nikkpap.siteleader.work

import android.content.Context
import androidx.work.CoroutineWorker
import androidx.work.ExistingWorkPolicy
import androidx.work.OneTimeWorkRequestBuilder
import androidx.work.WorkManager
import androidx.work.WorkerParameters
import androidx.work.workDataOf
import gr.nikkpap.siteleader.data.Api
import gr.nikkpap.siteleader.data.Net
import gr.nikkpap.siteleader.data.Outbox
import gr.nikkpap.siteleader.data.Prefs
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.withContext
import java.util.concurrent.TimeUnit

/** 🌍 Κλείσιμο Tailscale όταν κλείνει η εφαρμογή – δουλεύει και αν το Android «σκοτώσει» την εφαρμογή.
 *  Πρώτα στέλνει ό,τι εκκρεμεί (ουρά), μετά κλείνει το VPN – μόνο αν το άνοιξε η εφαρμογή. */
class TsOffWorker(ctx: Context, params: WorkerParameters) : CoroutineWorker(ctx, params) {
    override suspend fun doWork(): Result {
        val prefs = Prefs(applicationContext)
        if (prefs.appVisible || !prefs.tsOff || !prefs.tsStartedByApp) return Result.success()
        withContext(Dispatchers.IO) {
            runCatching {
                if (prefs.queue().isNotEmpty()) {
                    val base = inputData.getString("base") ?: prefs.server
                    Outbox.flush(prefs, Api(base, prefs.pin, inputData.getString("dev") ?: ""))
                }
            }
        }
        if (prefs.appVisible) return Result.success()
        Net.tsSend(applicationContext, false)
        prefs.tsStartedByApp = false
        return Result.success()
    }

    companion object {
        private const val NAME = "ts_off"
        fun schedule(ctx: Context, delaySec: Long, base: String?, dev: String) {
            val req = OneTimeWorkRequestBuilder<TsOffWorker>()
                .setInitialDelay(delaySec, TimeUnit.SECONDS)
                .setInputData(workDataOf("base" to base, "dev" to dev))
                .build()
            WorkManager.getInstance(ctx).enqueueUniqueWork(NAME, ExistingWorkPolicy.REPLACE, req)
        }
        fun cancel(ctx: Context) = WorkManager.getInstance(ctx).cancelUniqueWork(NAME)
    }
}
