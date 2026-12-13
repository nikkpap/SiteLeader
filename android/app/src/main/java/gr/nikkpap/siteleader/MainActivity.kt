package gr.nikkpap.siteleader

import android.Manifest
import android.content.pm.PackageManager
import android.os.Build
import android.os.Bundle
import androidx.activity.ComponentActivity
import androidx.activity.compose.setContent
import androidx.activity.enableEdgeToEdge
import androidx.activity.result.contract.ActivityResultContracts
import androidx.activity.viewModels
import gr.nikkpap.siteleader.ui.App
import gr.nikkpap.siteleader.ui.MainViewModel

/** SiteLeader (Android) — Nikolaos K. Paridis (aka nikkpap) · ALU DEV TEAM */
class MainActivity : ComponentActivity() {
    private val vm: MainViewModel by viewModels()
    private val notifPerm = registerForActivityResult(ActivityResultContracts.RequestPermission()) { }

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        enableEdgeToEdge()
        if (Build.VERSION.SDK_INT >= 33 &&
            checkSelfPermission(Manifest.permission.POST_NOTIFICATIONS) != PackageManager.PERMISSION_GRANTED) {
            notifPerm.launch(Manifest.permission.POST_NOTIFICATIONS)
        }
        handleInvite(intent)
        setContent { App(vm) }
    }

    override fun onNewIntent(intent: android.content.Intent) {
        super.onNewIntent(intent)
        handleInvite(intent)
    }

    override fun onResume() {
        super.onResume()
        vm.appForeground()
        if (vm.configured) vm.refresh()
    }

    override fun onStop() {
        super.onStop()
        if (!isChangingConfigurations) vm.appBackground(isFinishing)
    }

    override fun onDestroy() {
        if (isFinishing && !isChangingConfigurations) vm.appBackground(true)
        super.onDestroy()
    }

    /** siteleader://connect?url=…&pin=… → συνδέεται μόνο του */
    private fun handleInvite(i: android.content.Intent?) {
        val u = i?.data ?: return
        if (u.scheme == "siteleader" && u.host == "connect") {
            vm.applyInvite(u.getQueryParameter("url").orEmpty(), u.getQueryParameter("pin"), u.getQueryParameter("ts"),
                u.getQueryParameter("host"))
            i.data = null
        }
    }
}
