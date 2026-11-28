package gr.nikkpap.siteleader

import android.app.Application
import gr.nikkpap.siteleader.work.SyncWorker

class SiteApp : Application() {
    override fun onCreate() {
        super.onCreate()
        SyncWorker.channel(this)
        SyncWorker.schedule(this)
    }
}
