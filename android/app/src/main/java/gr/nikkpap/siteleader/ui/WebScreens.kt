package gr.nikkpap.siteleader.ui

import android.annotation.SuppressLint
import android.net.Uri
import android.os.Handler
import android.os.Looper
import android.webkit.JavascriptInterface
import android.webkit.ValueCallback
import android.webkit.WebChromeClient
import android.webkit.WebResourceRequest
import android.webkit.WebView
import android.webkit.WebViewClient
import androidx.activity.compose.BackHandler
import androidx.activity.compose.rememberLauncherForActivityResult
import androidx.activity.result.contract.ActivityResultContracts
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.fillMaxHeight
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.padding
import androidx.compose.material3.Card
import androidx.compose.material3.LinearProgressIndicator
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import androidx.compose.ui.viewinterop.AndroidView
import androidx.compose.ui.window.Dialog
import androidx.compose.ui.window.DialogProperties
import gr.nikkpap.siteleader.data.Api
import org.json.JSONObject

/**
 * 🌐 Οθόνες γραφείου μέσα στο APK: το ίδιο web app του server (/app/), με τον ίδιο λογαριασμό και την ίδια συσκευή
 * (χωρίς δεύτερη είσοδο). Κάθε λειτουργία γράφεται μία φορά (web) και εμφανίζεται εδώ.
 * Ασφάλεια: η γέφυρα SLAndroid δίνεται μόνο σε σελίδες του δικού μας server· κάθε άλλη διεύθυνση ανοίγει στον browser.
 * Nikolaos K. Paridis (aka nikkpap) · ALU DEV TEAM
 */
@SuppressLint("SetJavaScriptEnabled", "JavascriptInterface")
@Composable
fun WebScreen(vm: MainViewModel, view: String, onClose: () -> Unit = {}) {
    val ctx = LocalContext.current
    val base = Api.normUrl(vm.activeBase ?: vm.prefs.server).trimEnd('/')
    val origin = Uri.parse(base).let { "${it.scheme}://${it.authority}" }
    var progress by remember { mutableStateOf(0) }
    var web by remember { mutableStateOf<WebView?>(null) }
    var fileCb by remember { mutableStateOf<ValueCallback<Array<Uri>>?>(null) }
    var cloudUrl by remember { mutableStateOf<String?>(null) }
    val cur = remember { arrayOf("") }                    // τρέχουσα σελίδα (η γέφυρα τρέχει σε άλλο thread)
    val pick = rememberLauncherForActivityResult(ActivityResultContracts.GetMultipleContents()) { uris ->
        fileCb?.onReceiveValue(uris.toTypedArray()); fileCb = null
    }
    BackHandler(enabled = web?.canGoBack() == true) { web?.goBack() }

    Column(Modifier.fillMaxSize()) {
        if (progress in 1..99) LinearProgressIndicator(progress = { progress / 100f }, modifier = Modifier.fillMaxWidth())
        AndroidView(modifier = Modifier.fillMaxSize(), factory = { c ->
            WebView(c).apply {
                settings.javaScriptEnabled = true
                settings.domStorageEnabled = true
                settings.databaseEnabled = true
                settings.allowFileAccess = false
                settings.userAgentString = settings.userAgentString + " SiteLeader-Android-WebView"
                addJavascriptInterface(object {
                    @JavascriptInterface
                    fun auth(): String {
                        if (!cur[0].startsWith(origin)) return "{}"                  // μόνο ο δικός μας server
                        return JSONObject().put("server", base).put("pin", vm.prefs.pin).put("devId", Api.devId)
                            .put("device", "📱 " + vm.deviceName()).put("pid", vm.prefs.projectId).toString()
                    }
                    @JavascriptInterface
                    fun close() { if (cur[0].startsWith(origin)) Handler(Looper.getMainLooper()).post { onClose() } }
                    @JavascriptInterface
                    fun cloudLogin(u: String) { Handler(Looper.getMainLooper()).post { cloudUrl = u } }
                    /** 💾 αρχείο από το web (PDF, Excel, zip) → αποθήκευση και άνοιγμα / αποστολή */
                    @JavascriptInterface
                    fun saveFile(name: String, b64: String, mime: String) {
                        if (!cur[0].startsWith(origin)) return
                        val safe = name.replace(Regex("[\\/:*?\"<>|]"), "_").take(120).ifBlank { "SiteLeader" }
                        val f = java.io.File(java.io.File(ctx.cacheDir, "files").apply { mkdirs() }, safe)
                        runCatching { f.writeBytes(android.util.Base64.decode(b64, android.util.Base64.DEFAULT)) }
                            .onFailure { Handler(Looper.getMainLooper()).post { vm.message = MainViewModel.UiMsg("✖ ${it.message}") }; return }
                        Handler(Looper.getMainLooper()).post {
                            val uri = androidx.core.content.FileProvider.getUriForFile(ctx, ctx.packageName + ".files", f)
                            val view = android.content.Intent(android.content.Intent.ACTION_VIEW).setDataAndType(uri, mime)
                                .addFlags(android.content.Intent.FLAG_GRANT_READ_URI_PERMISSION or android.content.Intent.FLAG_ACTIVITY_NEW_TASK)
                            val send = android.content.Intent(android.content.Intent.ACTION_SEND).setType(mime).putExtra(android.content.Intent.EXTRA_STREAM, uri)
                                .addFlags(android.content.Intent.FLAG_GRANT_READ_URI_PERMISSION)
                            val ch = android.content.Intent.createChooser(send, "📤 $safe").addFlags(android.content.Intent.FLAG_ACTIVITY_NEW_TASK)
                                .putExtra(android.content.Intent.EXTRA_INITIAL_INTENTS, arrayOf(view))
                            runCatching { ctx.startActivity(ch) }.onFailure { vm.message = MainViewModel.UiMsg("✔ $safe") }
                        }
                    }
                    @JavascriptInterface
                    fun toast(t: String) { Handler(Looper.getMainLooper()).post { vm.message = MainViewModel.UiMsg(t) } }
                }, "SLAndroid")
                webViewClient = object : WebViewClient() {
                    override fun onPageStarted(view: WebView?, url: String?, favicon: android.graphics.Bitmap?) {
                        cur[0] = url ?: ""; super.onPageStarted(view, url, favicon)
                    }
                    override fun doUpdateVisitedHistory(view: WebView?, url: String?, isReload: Boolean) {
                        cur[0] = url ?: ""; super.doUpdateVisitedHistory(view, url, isReload)
                    }
                    override fun shouldOverrideUrlLoading(view: WebView?, request: WebResourceRequest?): Boolean {
                        val u = request?.url?.toString() ?: return false
                        if (u.startsWith(origin)) return false
                        openUrl(ctx, u); return true                               // ό,τι άλλο → browser
                    }
                }
                webChromeClient = object : WebChromeClient() {
                    override fun onProgressChanged(view: WebView?, newProgress: Int) { progress = newProgress }
                    override fun onShowFileChooser(w: WebView?, cb: ValueCallback<Array<Uri>>?, p: FileChooserParams?): Boolean {
                        fileCb?.onReceiveValue(null); fileCb = cb
                        val t = p?.acceptTypes?.firstOrNull { it.isNotBlank() }?.let { if (it.startsWith(".")) "*/*" else it } ?: "*/*"
                        runCatching { pick.launch(t) }.onFailure { fileCb?.onReceiveValue(null); fileCb = null }
                        return true
                    }
                }
                cur[0] = "$base/app/"
                loadUrl("$base/app/#$view")
                web = this
            }
        }, update = { w ->
            val want = "#$view"
            if (w.url?.startsWith(origin) == true && !w.url!!.endsWith(want)) w.evaluateJavascript("location.hash='$view'", null)
        })
    }

    cloudUrl?.let { u ->
        Dialog(onDismissRequest = { cloudUrl = null }, properties = DialogProperties(usePlatformDefaultWidth = false)) {
            Card(Modifier.fillMaxWidth().fillMaxHeight(0.92f).padding(8.dp)) {
                Column {
                    Row(Modifier.fillMaxWidth().padding(8.dp), verticalAlignment = Alignment.CenterVertically) {
                        Text("☁ Login → «Αποδοχή»", fontWeight = FontWeight.Bold, modifier = Modifier.weight(1f))
                        TextButton(onClick = { cloudUrl = null }) { Text("✖") }
                    }
                    Box(Modifier.fillMaxSize()) {
                        AndroidView(modifier = Modifier.fillMaxSize(), factory = { c ->
                            WebView(c).apply {
                                settings.javaScriptEnabled = true
                                settings.domStorageEnabled = true
                                webViewClient = object : WebViewClient() {
                                    fun hit(x: String?): Boolean {
                                        if (x == null) return false
                                        if ((x.startsWith("http://localhost:53682") || x.startsWith("http://127.0.0.1:53682")) && x.contains("code=")) {
                                            stopLoading(); cloudUrl = null
                                            web?.evaluateJavascript("window.slCloudDone && slCloudDone(${JSONObject.quote(x)})", null)
                                            return true
                                        }
                                        return false
                                    }
                                    override fun shouldOverrideUrlLoading(view: WebView?, request: WebResourceRequest?) = hit(request?.url?.toString())
                                    override fun onPageStarted(view: WebView?, url: String?, favicon: android.graphics.Bitmap?) {
                                        if (!hit(url)) super.onPageStarted(view, url, favicon)
                                    }
                                }
                                loadUrl(u)
                            }
                        })
                    }
                }
            }
        }
    }
}
