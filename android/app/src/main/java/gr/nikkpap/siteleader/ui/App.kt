@file:OptIn(ExperimentalMaterial3Api::class)

package gr.nikkpap.siteleader.ui

import androidx.activity.compose.BackHandler
import androidx.activity.compose.rememberLauncherForActivityResult
import androidx.activity.result.contract.ActivityResultContracts
import androidx.compose.foundation.Image
import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.PaddingValues
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.heightIn
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.LazyRow
import androidx.compose.foundation.lazy.grid.GridCells
import androidx.compose.foundation.lazy.grid.GridItemSpan
import androidx.compose.foundation.lazy.grid.LazyVerticalGrid
import androidx.compose.foundation.lazy.grid.items
import androidx.compose.foundation.lazy.items
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.text.KeyboardOptions
import androidx.compose.foundation.verticalScroll
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.automirrored.filled.ArrowBack
import androidx.compose.material.icons.filled.Menu
import androidx.compose.material.icons.filled.Refresh
import androidx.compose.material.icons.filled.Settings
import androidx.compose.material3.AlertDialog
import androidx.compose.material3.Button
import androidx.compose.material3.ButtonDefaults
import androidx.compose.material3.Card
import androidx.compose.material3.CardDefaults
import androidx.compose.material3.Checkbox
import androidx.compose.material3.CircularProgressIndicator
import androidx.compose.material3.DropdownMenu
import androidx.compose.material3.DropdownMenuItem
import androidx.compose.material3.FilterChip
import androidx.compose.material3.ExperimentalMaterial3Api
import androidx.compose.material3.HorizontalDivider
import androidx.compose.material3.Icon
import androidx.compose.material3.IconButton
import androidx.compose.material3.LinearProgressIndicator
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.OutlinedButton
import androidx.compose.material3.OutlinedTextField
import androidx.compose.material3.DrawerValue
import androidx.compose.material3.ModalDrawerSheet
import androidx.compose.material3.ModalNavigationDrawer
import androidx.compose.material3.NavigationBar
import androidx.compose.material3.NavigationBarItem
import androidx.compose.material3.NavigationBarItemDefaults
import androidx.compose.material3.NavigationDrawerItem
import androidx.compose.material3.NavigationDrawerItemDefaults
import androidx.compose.material3.rememberDrawerState
import androidx.compose.material3.Scaffold
import androidx.compose.material3.Slider
import androidx.compose.material3.SnackbarDuration
import androidx.compose.material3.SnackbarHost
import androidx.compose.material3.SnackbarHostState
import androidx.compose.material3.SnackbarResult
import androidx.compose.material3.Switch
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.material3.TopAppBar
import androidx.compose.material3.TopAppBarDefaults
import androidx.compose.runtime.Composable
import androidx.compose.runtime.DisposableEffect
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableFloatStateOf
import androidx.compose.runtime.mutableIntStateOf
import androidx.compose.runtime.mutableStateListOf
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.rememberCoroutineScope
import androidx.compose.runtime.setValue
import androidx.compose.runtime.toMutableStateList
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.asImageBitmap
import androidx.compose.ui.layout.ContentScale
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.input.KeyboardType
import androidx.compose.ui.text.input.PasswordVisualTransformation
import androidx.compose.ui.text.style.TextAlign
import androidx.compose.ui.text.style.TextOverflow
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import com.google.mlkit.vision.codescanner.GmsBarcodeScanning
import gr.nikkpap.siteleader.BuildConfig
import gr.nikkpap.siteleader.data.CrewLine
import gr.nikkpap.siteleader.data.DayLogV
import gr.nikkpap.siteleader.data.LockV
import gr.nikkpap.siteleader.data.LogLine
import gr.nikkpap.siteleader.data.ProjectV
import gr.nikkpap.siteleader.data.TaskV
import gr.nikkpap.siteleader.data.UnitV
import gr.nikkpap.siteleader.data.shortDate
import kotlinx.coroutines.launch
import java.io.File
import java.time.LocalTime

/** Οθόνες της εφαρμογής. Nikolaos K. Paridis (aka nikkpap) · ALU DEV TEAM */
sealed class Scr {
    data object Home : Scr()
    data class UnitS(val id: String) : Scr()
    data class TaskS(val id: String) : Scr()
    data class LogS(val taskId: String?) : Scr()
    data class Pick(val start: Boolean) : Scr()
    data object Settings : Scr()
    data object AdminS : Scr()
    /** 🌐 οθόνη του web app μέσα στο APK (ίδια λειτουργία με PC / browser) */
    data class WebS(val view: String, val title: String) : Scr()
    data object HsS : Scr()
    data object PlanS : Scr()
    data object TasksS : Scr()
    data object DiaryS : Scr()
    data class HsItemS(val id: String) : Scr()
    data object LgS : Scr()
    data object PunchS : Scr()
    data class PunchItemS(val id: String?, val x: Float? = null, val y: Float? = null) : Scr()
    data object PunchPickS : Scr()
    data object DrwS : Scr()
    data class LgMoveS(val type: String, val item: String?, val code: String?) : Scr()
}

@Composable
fun App(vm: MainViewModel) {
    SiteTheme(vm.theme) {
        if (!vm.configured) ConnectScreen(vm) else Main(vm)
    }
}

// ════════════════════════════ ΣΥΝΔΕΣΗ ════════════════════════════
@Composable
fun ConnectScreen(vm: MainViewModel) {
    val ctx = LocalContext.current
    val scope = rememberCoroutineScope()
    var url by remember { mutableStateOf(vm.prefs.server) }
    var pin by remember { mutableStateOf(vm.prefs.pin) }
    var status by remember { mutableStateOf("") }
    var busy by remember { mutableStateOf(false) }
    var prog by remember { mutableFloatStateOf(0f) }
    val found = remember { mutableStateListOf<String>() }
    val tsList = remember { mutableStateListOf<String>() }

    var tsHelp by remember { mutableStateOf("") }      // "noapp" · "novpn" · "notfound"
    var invHost by remember { mutableStateOf("") }
    var invName by remember { mutableStateOf("") }
    var clipInv by remember { mutableStateOf<gr.nikkpap.siteleader.data.Invite.Inv?>(null) }
    val Net = gr.nikkpap.siteleader.data.Net
    val names = remember { mutableStateListOf<Pair<String, String>>() }
    if (vm.loginUser.isBlank()) vm.loginUser = vm.prefs.lastUser
    LaunchedEffect(url) {                          // 👤 τα ονόματα του server για την είσοδο
        if (url.isBlank()) { names.clear(); return@LaunchedEffect }
        kotlinx.coroutines.delay(700)
        val l = vm.users(url) ?: return@LaunchedEffect
        names.clear(); names.addAll(l)
        l.firstOrNull { it.first == vm.loginUser }?.let { vm.loginUser = it.second }     // παλιά αποθήκευση: id → όνομα
        if (vm.loginUser.isBlank() && l.size == 1) vm.loginUser = l[0].second
    }

    /** Ονόματα για αναζήτηση στο Tailscale: ό,τι γράφτηκε + η πλακέτα «siteleader» + γνωστά */
    fun tsCands(u: String): List<String> {
        val port = if (u.isNotBlank()) Net.portOf(u) else gr.nikkpap.siteleader.data.Api.PORT
        val names = listOf(u) + tsList + vm.prefs.alts.filter { Net.isTs(it) } +
            listOf(invHost, vm.prefs.serverHost, "siteleader").filter { it.isNotBlank() }.map { "http://${it.lowercase()}:$port" }
        return names.filter { it.isNotBlank() }.distinct()
    }

    suspend fun viaTs(u: String, p: String): Boolean {
        val r = Net.tsFind(ctx, tsCands(u)) { status = it }
        if (r.started) vm.prefs.tsStartedByApp = true
        tsHelp = if (r.state == "ok") "" else r.state
        if (r.url != null && vm.test(r.url, p) == null) {
            busy = false
            vm.connectLogin(if (u.isNotBlank() && Net.hostOf(u) == Net.hostOf(r.url)) u else r.url, p, tsList + listOf(r.url))
            return true
        }
        status = when (r.state) {
            "noapp" -> "✖ Δεν βρέθηκε στο WiFi. Για σύνδεση από παντού χρειάζεται η εφαρμογή Tailscale."
            "novpn" -> "✖ Το Tailscale δεν συνδέθηκε. Άνοιξέ το μία φορά, κάνε σύνδεση στον λογαριασμό σου και ξαναπάτα."
            else -> "✖ Δεν βρέθηκε ούτε στο Tailscale. Γράψε το όνομα του server όπως φαίνεται στο Tailscale " +
                "(π.χ. rhea, siteleader ή το όνομα του υπολογιστή) ή την IP 100.x.x.x και πάτα «✔ Σύνδεση»."
        }
        return false
    }

    fun tryConnect(u: String, p: String) {
        busy = true; status = "… δοκιμή σύνδεσης"; tsHelp = ""
        scope.launch {
            val err = vm.test(u, p)
            if (err == null) { busy = false; vm.connectLogin(u, p, tsList); return@launch }
            if (err.contains("PIN")) { status = "✖ $err"; busy = false; return@launch }
            // ίδιος server σε άλλη IP στο WiFi; (από το όνομά του)
            val hn = invHost.ifBlank { vm.prefs.serverHost }
            if (hn.isNotBlank() && gr.nikkpap.siteleader.data.Discovery.myIps().isNotEmpty()) {
                status = "🔍 Ψάχνω τον server στο WiFi…"
                val f = gr.nikkpap.siteleader.data.Discovery.findHost(hn, Net.portOf(u.ifBlank { "x" }))
                if (f != null && vm.test(f, p) == null) { busy = false; vm.connectLogin(f, p, tsList); return@launch }
            }
            // όχι στο ίδιο WiFi → αυτόματα μέσω Tailscale (το ανοίγει μόνο του)
            if (!viaTs(u, p) && status.isBlank()) status = "✖ $err"
            busy = false
        }
    }

    fun useInvite(inv: gr.nikkpap.siteleader.data.Invite.Inv) {
        url = inv.url.ifBlank { inv.ts.firstOrNull() ?: "" }; pin = inv.pin
        tsList.clear(); tsList.addAll(inv.ts)
        invHost = inv.host; invName = inv.name
        if (inv.host.isNotBlank()) vm.prefs.serverHost = inv.host
        clipInv = null
        if (url.isNotBlank()) tryConnect(url, pin)
    }

    fun clipText(): String = runCatching {
        val cm = ctx.getSystemService(android.content.ClipboardManager::class.java)
        cm.primaryClip?.getItemAt(0)?.coerceToText(ctx)?.toString() ?: ""
    }.getOrDefault("")

    // άνοιξε η εφαρμογή με πρόσκληση στο πρόχειρο → την προτείνει
    LaunchedEffect(Unit) {
        kotlinx.coroutines.delay(600)
        clipInv = gr.nikkpap.siteleader.data.Invite.parse(clipText())
    }

    Scaffold { pad ->
        Column(
            Modifier.padding(pad).fillMaxSize().verticalScroll(rememberScrollState()).padding(20.dp),
            verticalArrangement = Arrangement.spacedBy(14.dp),
        ) {
            Text("🏗 SiteLeader", fontSize = 30.sp, fontWeight = FontWeight.Bold, color = MaterialTheme.colorScheme.primary)
            Text("Πρόοδος εργασιών εργοταξίου από το κινητό.", style = MaterialTheme.typography.bodyLarge)
            GuideCard("Σύνδεση με τον server του έργου (πλακέτα ή υπολογιστής). Ο πιο εύκολος τρόπος: " +
                "στον υπολογιστή «📱 Κινητά» → σκανάρετε το QR, ή αντιγράψτε την πρόσκληση που σας έστειλαν " +
                "και πατήστε «📨 Επικόλληση πρόσκλησης». Δουλεύει και εκτός WiFi (μέσω Tailscale).")
            clipInv?.let { inv ->
                Card(Modifier.fillMaxWidth(), colors = CardDefaults.cardColors(containerColor = Color(0xFFE8F5E9))) {
                    Column(Modifier.padding(14.dp), verticalArrangement = Arrangement.spacedBy(8.dp)) {
                        Text("📨 Βρέθηκε πρόσκληση" + if (inv.name.isNotBlank()) ": ${inv.name}" else "",
                            fontWeight = FontWeight.Bold, color = Color(0xFF1B5E20))
                        Text("Σύνδεση με ${inv.url.ifBlank { inv.ts.firstOrNull() ?: "" }}", color = Color(0xFF1B5E20), fontSize = 13.sp)
                        BigButton("✔ Σύνδεση τώρα", Green, Modifier.fillMaxWidth(), enabled = !busy) { useInvite(inv) }
                    }
                }
            }
            BigButton("📨 Επικόλληση πρόσκλησης", Green, Modifier.fillMaxWidth(), enabled = !busy) {
                val inv = gr.nikkpap.siteleader.data.Invite.parse(clipText())
                if (inv != null) useInvite(inv)
                else status = "✖ Δεν βρέθηκε πρόσκληση στο πρόχειρο. Άνοιξε το μήνυμα (Viber / WhatsApp / email), " +
                    "πάτα παρατεταμένα → Αντιγραφή, και ξαναπάτα εδώ."
            }
            BigButton("📷 Σκανάρισμα QR", Blue, Modifier.fillMaxWidth()) {
                GmsBarcodeScanning.getClient(ctx).startScan()
                    .addOnSuccessListener { b ->
                        val raw = b.rawValue ?: ""
                        val inv = gr.nikkpap.siteleader.data.Invite.parse(raw)
                        if (inv != null) useInvite(inv)
                        else { url = raw; if (url.isNotBlank()) tryConnect(url, pin) }
                    }
                    .addOnFailureListener { status = "✖ Το σκανάρισμα δεν ολοκληρώθηκε" }
            }
            BigButton(if (busy && prog > 0f) "🔍 Ψάχνω… ${(prog * 100).toInt()}%" else "🔍 Αυτόματη εύρεση (WiFi + Tailscale)",
                Navy, Modifier.fillMaxWidth(), enabled = !busy) {
                busy = true; found.clear(); tsHelp = ""
                scope.launch {
                    var r = emptyList<String>()
                    if (gr.nikkpap.siteleader.data.Discovery.myIps().isNotEmpty()) {
                        status = "🔍 Ψάχνω στο WiFi…"
                        r = vm.discover { d, t -> prog = if (t > 0) d.toFloat() / t else 0f }
                    }
                    prog = 0f
                    if (r.isNotEmpty()) {
                        busy = false
                        found.addAll(r)
                        status = "✔ Βρέθηκαν ${r.size} — πατήστε για σύνδεση"
                        if (r.size == 1) url = r[0]
                        return@launch
                    }
                    // δεν είναι στο WiFi (ή είσαι με δεδομένα κινητής) → Tailscale, αυτόματα
                    viaTs(url, pin)
                    busy = false
                }
            }
            if (tsHelp == "noapp") OutlinedButton(onClick = { Net.openTsStore(ctx) }, Modifier.fillMaxWidth()) {
                Text("⬇ Εγκατάσταση Tailscale")
            }
            if (tsHelp == "novpn") OutlinedButton(onClick = { Net.openTsApp(ctx) }, Modifier.fillMaxWidth()) {
                Text("🌍 Άνοιγμα Tailscale (πρώτη σύνδεση)")
            }
            found.forEach { f ->
                OutlinedButton(onClick = { url = f; tryConnect(f, pin) }, Modifier.fillMaxWidth()) { Text("🔗 $f") }
            }
            HorizontalDivider()
            Text("Ή χειροκίνητα:", fontWeight = FontWeight.Bold)
            OutlinedTextField(url, { url = it }, Modifier.fillMaxWidth(), label = { Text("📡 Server (π.χ. rhea ή 192.168.1.150)") },
                singleLine = true)
            Text("Εκτός WiFi; Γράψε το όνομα του server στο Tailscale (π.χ. rhea, siteleader ή το όνομα του υπολογιστή) " +
                "ή την IP 100.x.x.x — το Tailscale ανοίγει μόνο του.", fontSize = 12.sp,
                color = MaterialTheme.colorScheme.onSurfaceVariant)
            Text("🔐 Είσοδος", fontWeight = FontWeight.Bold)
            OutlinedTextField(vm.loginUser, { vm.loginUser = it }, Modifier.fillMaxWidth(), label = { Text("👤 Όνομα χρήστη") },
                singleLine = true)
            if (names.size > 1) LazyRow(horizontalArrangement = Arrangement.spacedBy(6.dp)) {
                items(names) { (id, nm) ->
                    FilterChip(selected = vm.loginUser == nm || vm.loginUser == id, onClick = { vm.loginUser = nm }, label = { Text(nm) })
                }
            }
            var showPin by remember { mutableStateOf(false) }
            OutlinedTextField(pin, { pin = it }, Modifier.fillMaxWidth(), label = { Text("🔑 Κωδικός (ή PIN)") }, singleLine = true,
                visualTransformation = if (showPin) androidx.compose.ui.text.input.VisualTransformation.None else PasswordVisualTransformation(),
                keyboardOptions = KeyboardOptions(keyboardType = KeyboardType.Password),
                trailingIcon = { TextButton(onClick = { showPin = !showPin }) { Text(if (showPin) "🙈" else "👁") } })
            Text("Ο ρόλος σου (Admin, Site Manager, Μηχανικός, H&S…) αναγνωρίζεται μόνος του – βλέπεις ό,τι σου επιτρέπεται.",
                fontSize = 12.sp, color = MaterialTheme.colorScheme.onSurfaceVariant)
            BigButton("✔ Σύνδεση", Green, Modifier.fillMaxWidth(), enabled = url.isNotBlank() && !busy) { tryConnect(url, pin) }
            if (status.isNotBlank()) Text(status, fontWeight = FontWeight.Bold)
            Spacer(Modifier.height(20.dp))
            Text("v${BuildConfig.VERSION_NAME} · Nikolaos K. Paridis (aka nikkpap) · ALU DEV TEAM",
                style = MaterialTheme.typography.bodySmall, color = MaterialTheme.colorScheme.onSurfaceVariant)
        }
    }
}

// ════════════════════════════ ΚΥΡΙΟ ════════════════════════════
@Composable
fun Main(vm: MainViewModel) {
    val stack = remember { mutableStateListOf<Scr>(Scr.Home) }
    val snack = remember { SnackbarHostState() }
    var stopDlg by remember { mutableStateOf(false) }
    var checkFor by remember { mutableStateOf<Pair<TaskV, (List<Boolean>) -> Unit>?>(null) }
    val top = stack.last()
    val drawer = rememberDrawerState(DrawerValue.Closed)
    val navScope = rememberCoroutineScope()
    fun go(s: Scr) { stack.add(s) }
    /** Κύριες ενότητες (κάτω μπάρα / πλαϊνό μενού): ξεκινούν «καθαρά», χωρίς ιστορικό πίσω */
    fun root(s: Scr) { stack.clear(); stack.add(s); navScope.launch { drawer.close() } }
    vm.openWeb = { v -> go(Scr.WebS(v, "🖥")) }
    fun back() { if (stack.size > 1) stack.removeAt(stack.size - 1) else if (stack.last() is Scr.WebS) root(Scr.Home) }
    BackHandler(enabled = stack.size > 1 || drawer.isOpen || stack.last() is Scr.WebS) { if (drawer.isOpen) navScope.launch { drawer.close() } else back() }

    LaunchedEffect(vm.message) {
        val m = vm.message ?: return@LaunchedEffect
        val r = snack.showSnackbar(m.text, actionLabel = if (m.undo != null) "↶ Αναίρεση" else null,
            duration = if (m.undo != null) SnackbarDuration.Long else SnackbarDuration.Short)
        if (r == SnackbarResult.ActionPerformed && m.undo != null) vm.undo(m.undo)
    }

    /** ➡ / ✔ με λίστα ελέγχου όπου χρειάζεται */
    val withChecks: (TaskV, (List<Boolean>?) -> Unit) -> Unit = { t, act ->
        if (t.status == "progress" && t.checklist.any { !it.done }) {
            val cb: (List<Boolean>) -> Unit = { c -> act(c) }
            checkFor = Pair(t, cb)
        } else act(null)
    }
    // 👥 κάθε ενέργεια ελέγχεται με τον ρόλο (ο server ελέγχει ξανά)
    fun diary(what: String, f: () -> Unit) { if (vm.can("diary")) f() else vm.denied(what) }
    val actions = Actions(
        next = { u -> diary("πρόοδο εργασιών") { u.currentTask?.let { t -> withChecks(t) { c -> vm.next(u.id, c) } } } },
        start = { t -> diary("πρόοδο εργασιών") { vm.start(t) } },
        finish = { t -> diary("πρόοδο εργασιών") { withChecks(t) { c -> vm.finish(t, c) } } },
        openUnit = { go(Scr.UnitS(it.id)) },
        openTask = { go(Scr.TaskS(it.id)) },
        log = { t -> diary("γραφή στο ημερολόγιο") { go(Scr.LogS(t?.id)) } },
        pick = { s -> diary("πρόοδο εργασιών") { go(Scr.Pick(s)) } },
        stop = { diary("ημέρες διακοπής") { stopDlg = true } },
        hs = { go(Scr.HsS) },
        plan = { go(Scr.PlanS) },
        lg = { go(Scr.LgS) },
        punch = { go(Scr.PunchS) },
    )

    val p0 = vm.project
    // ☰ ενότητες: (οθόνη, εικονίδιο, όνομα, εμφανίζεται;)
    val sections = listOf(
        Triple(Scr.Home as Scr, "🏠", "Σήμερα") to true,
        Triple(Scr.TasksS as Scr, "🧱", "Εργασίες") to true,
        Triple(Scr.DiaryS as Scr, "📓", "Ημερολόγιο") to true,
        Triple(Scr.PlanS as Scr, "🗺", "Κάτοψη") to (p0?.plan != null && p0.mod("plan")),
        Triple(Scr.HsS as Scr, "🦺", "H&S") to (p0 != null && p0.mod("hs") && (p0.hs.isNotEmpty() || vm.can("hs"))),
        Triple(Scr.LgS as Scr, "📦", "Logistics (In-Out)") to (p0 != null && p0.mod("logistics")),
        Triple(Scr.PunchS as Scr, "📌", "Εκκρεμότητες") to (p0 != null && p0.mod("punch")),
        Triple(Scr.DrwS as Scr, "🗂", "Σχέδια") to (p0 != null && p0.mod("drawings")),
    ).filter { it.second }.map { it.first }
    val bottom = listOf(Scr.Home, Scr.TasksS, Scr.DiaryS) +
        (if (p0 != null && p0.mod("hs") && (p0.hs.isNotEmpty() || vm.can("hs"))) listOf(Scr.HsS)
         else if (p0?.plan != null && p0.mod("plan")) listOf(Scr.PlanS) else emptyList()) +
        listOf(Scr.Settings)
    val rootOf = stack.first()
    val navCol = NavigationDrawerItemDefaults.colors(
        selectedContainerColor = Blue, selectedTextColor = Color.White, selectedIconColor = Color.White)

    ModalNavigationDrawer(drawerState = drawer, drawerContent = {
        ModalDrawerSheet(Modifier.width(300.dp)) {
            Column(Modifier.fillMaxSize().verticalScroll(rememberScrollState()).padding(12.dp)) {
                Row(verticalAlignment = Alignment.CenterVertically, modifier = Modifier.padding(8.dp)) {
                    Text("🏗", fontSize = 30.sp)
                    Spacer(Modifier.width(10.dp))
                    Column {
                        Text("SiteLeader", fontWeight = FontWeight.ExtraBold, fontSize = 20.sp)
                        Text(p0?.name ?: "", maxLines = 1, overflow = TextOverflow.Ellipsis, fontSize = 13.sp,
                            color = MaterialTheme.colorScheme.onSurfaceVariant)
                        if (!vm.me.legacy && vm.me.display.isNotBlank())
                            Text("👤 ${vm.me.display}" + (if (vm.me.label.isNotBlank()) " · ${vm.me.label}" else ""),
                                maxLines = 2, overflow = TextOverflow.Ellipsis, fontSize = 13.sp, fontWeight = FontWeight.Bold, color = Blue)
                    }
                }
                Spacer(Modifier.height(8.dp))
                sections.forEach { (s, ic, nm) ->
                    NavigationDrawerItem(label = { Text(nm, fontSize = 17.sp) }, icon = { Text(ic, fontSize = 20.sp) },
                        selected = rootOf == s, onClick = { root(s) }, colors = navCol,
                        modifier = Modifier.padding(vertical = 2.dp))
                }
                HorizontalDivider(Modifier.padding(vertical = 10.dp))
                val projs = vm.view?.projects ?: emptyList()
                if (projs.size > 1) {
                    Text("Έργα", fontWeight = FontWeight.Bold, color = MaterialTheme.colorScheme.onSurfaceVariant,
                        modifier = Modifier.padding(start = 16.dp, bottom = 4.dp))
                    projs.forEach { (id, name) ->
                        NavigationDrawerItem(label = { Text(name, maxLines = 1, overflow = TextOverflow.Ellipsis) },
                            icon = { Text("🏗", fontSize = 18.sp) }, selected = id == p0?.id, colors = navCol,
                            onClick = { vm.selectProject(id); root(Scr.Home) })
                    }
                    HorizontalDivider(Modifier.padding(vertical = 10.dp))
                }
                // 🖥 Γραφείο: οι ίδιες οθόνες με το PC / browser, μέσα στην εφαρμογή (χωρίς δεύτερη είσοδο)
                Text("🖥 Γραφείο", fontWeight = FontWeight.Bold, color = MaterialTheme.colorScheme.onSurfaceVariant,
                    modifier = Modifier.padding(start = 16.dp, bottom = 4.dp))
                buildList {
                    add(Triple("gantt", "📅", "Χρονοδιάγραμμα (Gantt)"))
                    add(Triple("dash", "📊", "Πίνακας & διαγράμματα"))
                    add(Triple("subs", "👷", "Υπεργολάβοι & προσωπικό"))
                    if (vm.me.legacy || vm.can("reports")) add(Triple("reports", "📄", "Αναφορές PDF / Excel"))
                    add(Triple("pay", "💶", "Επιμετρήσεις & πιστοποιήσεις"))
                    add(Triple("plan", "📐", "Κάτοψη & μετρήσεις (γραφείο)"))
                    if (vm.me.legacy || vm.can("plan")) add(Triple("library", "📚", "Βιβλιοθήκη εργασιών & πακέτα"))
                    if (vm.me.legacy || vm.can("plan")) add(Triple("project", "🏗", "Στοιχεία & δομή έργου"))
                    if (vm.me.legacy || vm.can("users")) add(Triple("audit", "🕵", "Ποιος έκανε τι"))
                    add(Triple("today", "🌐", "Όλη η εφαρμογή (web)"))
                }.forEach { (v, ic, nm) ->
                    NavigationDrawerItem(label = { Text(nm, fontSize = 16.sp) }, icon = { Text(ic, fontSize = 19.sp) },
                        selected = (rootOf as? Scr.WebS)?.view == v, onClick = { root(Scr.WebS(v, "$ic $nm")) }, colors = navCol)
                }
                HorizontalDivider(Modifier.padding(vertical = 10.dp))
                if (vm.me.legacy || vm.can("users") || vm.can("server") || vm.can("plan"))
                    NavigationDrawerItem(label = { Text("Διαχείριση", fontSize = 17.sp) }, icon = { Text("🛠", fontSize = 20.sp) },
                        selected = rootOf == Scr.AdminS, onClick = { root(Scr.AdminS) }, colors = navCol)
                NavigationDrawerItem(label = { Text("Ρυθμίσεις", fontSize = 17.sp) }, icon = { Text("⚙", fontSize = 20.sp) },
                    selected = rootOf == Scr.Settings, onClick = { root(Scr.Settings) }, colors = navCol)
                HorizontalDivider(Modifier.padding(vertical = 10.dp))
                Text("SiteLeader v${BuildConfig.VERSION_NAME}\nNikolaos K. Paridis (aka nikkpap)\nALU DEV TEAM",
                    fontSize = 12.sp, color = MaterialTheme.colorScheme.onSurfaceVariant, modifier = Modifier.padding(16.dp))
            }
        }
    }) {
    Scaffold(
        topBar = {
            if (top !is Scr.WebS) TopAppBar(
                title = { TopTitle(vm, top) },
                navigationIcon = {
                    if (stack.size > 1) IconButton(onClick = { back() }) {
                        Icon(Icons.AutoMirrored.Filled.ArrowBack, "Πίσω")
                    } else IconButton(onClick = { navScope.launch { drawer.open() } }) {
                        Icon(Icons.Default.Menu, "Μενού")
                    }
                },
                actions = {
                    SyncChip(vm)
                    IconButton(onClick = { vm.refresh() }) { Icon(Icons.Default.Refresh, "Ανανέωση") }

                },
                colors = TopAppBarDefaults.topAppBarColors(containerColor = MaterialTheme.colorScheme.surface),
            )
        },
        snackbarHost = { SnackbarHost(snack) },
        bottomBar = {
            if (top !is Scr.WebS) NavigationBar(containerColor = MaterialTheme.colorScheme.surface, tonalElevation = 3.dp) {
                bottom.forEach { s ->
                    val (ic, nm) = when (s) {
                        Scr.Home -> "🏠" to "Σήμερα"; Scr.TasksS -> "🧱" to "Εργασίες"; Scr.DiaryS -> "📓" to "Ημερολόγιο"
                        Scr.HsS -> "🦺" to "H&S"; Scr.PlanS -> "🗺" to "Κάτοψη"; else -> "⚙" to "Ρυθμίσεις"
                    }
                    NavigationBarItem(selected = rootOf == s, onClick = { root(s) },
                        icon = { Text(ic, fontSize = 22.sp) },
                        label = { Text(nm, fontSize = if (nm.length > 8) 10.sp else 11.sp, maxLines = 1, softWrap = false, overflow = TextOverflow.Clip) },
                        colors = NavigationBarItemDefaults.colors(selectedTextColor = Blue, indicatorColor = Blue.copy(alpha = 0.18f)))
                }
            }
        },
    ) { pad ->
        Box(Modifier.padding(pad).fillMaxSize()) {
            val p = vm.project
            when (top) {
                Scr.Home -> HomeScreen(vm, p, actions)
                Scr.TasksS -> if (p != null) TasksScreen(vm, p, actions) else Empty("Χωρίς έργο")
                Scr.DiaryS -> if (p != null) DiaryScreen(vm, p, actions) else Empty("Χωρίς έργο")
                is Scr.UnitS -> p?.units?.firstOrNull { it.id == top.id }?.let { UnitScreen(it, actions) } ?: Empty("Η θέση δεν βρέθηκε")
                is Scr.TaskS -> p?.task(top.id)?.let { (u, t) -> TaskScreen(vm, u, t, actions) } ?: Empty("Η εργασία δεν βρέθηκε")
                is Scr.LogS -> if (p != null) LogScreen(vm, p, top.taskId) { back() } else Empty("Χωρίς έργο")
                is Scr.Pick -> if (p != null) PickScreen(vm, p, top.start, withChecks) { back() } else Empty("Χωρίς έργο")
                Scr.Settings -> SettingsScreen(vm) { go(Scr.AdminS) }
                Scr.AdminS -> AdminScreen(vm)
                is Scr.WebS -> WebScreen(vm, top.view) { back() }
                Scr.PlanS -> if (p != null) PlanScreen(vm, p) { pin ->
                    when {
                        pin.task.isNotEmpty() -> go(Scr.TaskS(pin.task))
                        pin.unit.isNotEmpty() -> go(Scr.UnitS(pin.unit))
                        else -> { vm.message = MainViewModel.UiMsg("✏️ ${pin.name} · ${pin.pct.toInt()}%") }
                    }
                } else Empty("Χωρίς έργο")
                Scr.HsS -> if (p != null) HsScreen(p, offline = { vm.cacheHsFiles() }) { go(Scr.HsItemS(it.id)) } else Empty("Χωρίς έργο")
                is Scr.HsItemS -> p?.hs?.firstOrNull { it.id == top.id }?.let { HsItemScreen(vm, p, it) } ?: Empty("Δεν βρέθηκε")
                Scr.LgS -> if (p != null) LogisticsScreen(vm, p) { t, i, c ->
                    if (vm.can("diary")) go(Scr.LgMoveS(t, i, c)) else vm.denied("κινήσεις logistics")
                } else Empty("Χωρίς έργο")
                Scr.PunchS -> if (p != null) PunchScreen(vm, p, open = { go(Scr.PunchItemS(it)) },
                    newOnPlan = { go(Scr.PunchPickS) }) else Empty("Χωρίς έργο")
                Scr.DrwS -> if (p != null) DrawingsScreen(vm, p) else Empty("Χωρίς έργο")
                Scr.PunchPickS -> if (p != null) PunchPickScreen(vm, p) { x, y -> back(); go(Scr.PunchItemS(null, x, y)) } else Empty("Χωρίς έργο")
                is Scr.PunchItemS -> if (p != null) PunchItemScreen(vm, p, top.id, top.x, top.y) { back() } else Empty("Χωρίς έργο")
                is Scr.LgMoveS -> if (p != null) LgMoveScreen(vm, p, top.type, top.item, top.code) { back() } else Empty("Χωρίς έργο")
            }
        }
    }
    }

    if (stopDlg) StopDialog(onPick = { vm.stop(it); stopDlg = false }, onDismiss = { stopDlg = false })
    checkFor?.let { (t, cb) ->
        ChecklistDialog(t, onOk = { cb(it); checkFor = null }, onDismiss = { checkFor = null })
    }
}

data class Actions(
    val next: (UnitV) -> Unit, val start: (TaskV) -> Unit, val finish: (TaskV) -> Unit,
    val openUnit: (UnitV) -> Unit, val openTask: (TaskV) -> Unit, val log: (TaskV?) -> Unit,
    val pick: (Boolean) -> Unit, val stop: () -> Unit, val hs: () -> Unit = {}, val plan: () -> Unit = {},
    val lg: () -> Unit = {}, val punch: () -> Unit = {},
)

@Composable
fun TopTitle(vm: MainViewModel, top: Scr) {
    val v = vm.view
    var open by remember { mutableStateOf(false) }
    val title = when (top) {
        is Scr.UnitS -> "🧱 " + (vm.project?.units?.firstOrNull { it.id == top.id }?.name ?: "")
        is Scr.TaskS -> vm.project?.task(top.id)?.let { "${it.first.name} · ${it.second.name}" } ?: ""
        is Scr.LogS -> if (vm.diaryDate == java.time.LocalDate.now().toString()) "📓 Τι έγινε σήμερα"
            else "📓 Εγγραφή " + vm.diaryDate.split("-").reversed().take(2).joinToString("/")
        is Scr.Pick -> if (top.start) "▶ Τι ξεκινάει;" else "✔ Τι τελείωσε;"
        Scr.Settings -> "⚙ Ρυθμίσεις"
        Scr.AdminS -> "🛠 Διαχείριση"
        is Scr.WebS -> top.title
        Scr.TasksS -> "🧱 Εργασίες"
        Scr.DiaryS -> "📓 Ημερολόγιο"
        Scr.HsS -> "🦺 H&S"
        Scr.PlanS -> "🗺 Κάτοψη προόδου"
        Scr.LgS -> "📦 Logistics"
        Scr.PunchS -> "📌 Εκκρεμότητες"
        Scr.DrwS -> "🗂 Σχέδια"
        Scr.PunchPickS -> "📍 Πάτα το σημείο"
        is Scr.PunchItemS -> if (top.id == null) "📌 Νέα εκκρεμότητα" else "📌 Εκκρεμότητα"
        is Scr.LgMoveS -> MainViewModel.LG_LABELS[top.type] ?: "📦"
        is Scr.HsItemS -> "🦺 " + (vm.project?.hs?.firstOrNull { it.id == top.id }?.name ?: "")
        Scr.Home -> vm.project?.name ?: "SiteLeader"
    }
    Box {
        Text(title + if (top == Scr.Home && (v?.projects?.size ?: 0) > 1) " ▾" else "",
            maxLines = 1, overflow = TextOverflow.Ellipsis, fontWeight = FontWeight.Bold,
            modifier = Modifier.clickable(enabled = top == Scr.Home && (v?.projects?.size ?: 0) > 1) { open = true })
        DropdownMenu(open, { open = false }) {
            v?.projects?.forEach { (id, name) ->
                DropdownMenuItem(text = { Text(name) }, onClick = { open = false; vm.selectProject(id) })
            }
        }
    }
}

@Composable
fun SyncChip(vm: MainViewModel) {
    val (txt, col) = when {
        vm.pinError -> "🔒 PIN" to Red
        vm.online == false -> (if (vm.pending > 0) "📴 ${vm.pending}" else "📴") to Orange
        vm.pending > 0 -> "⏳ ${vm.pending}" to Orange
        vm.online == true -> (if (vm.viaTs) "🌍" else "🟢") to Green
        else -> "…" to Grey
    }
    Text(txt, color = col, fontWeight = FontWeight.Bold, modifier = Modifier.padding(horizontal = 6.dp))
}

@Composable
fun Empty(t: String) = Box(Modifier.fillMaxSize(), contentAlignment = Alignment.Center) {
    Text(t, color = MaterialTheme.colorScheme.onSurfaceVariant)
}

// ════════════════════════════ ΣΗΜΕΡΑ ════════════════════════════
@Composable
fun HomeScreen(vm: MainViewModel, p: ProjectV?, a: Actions) {
    LazyVerticalGrid(
        columns = GridCells.Adaptive(165.dp),
        contentPadding = PaddingValues(12.dp),
        horizontalArrangement = Arrangement.spacedBy(10.dp),
        verticalArrangement = Arrangement.spacedBy(10.dp),
        modifier = Modifier.fillMaxSize(),
    ) {
        val full: (androidx.compose.foundation.lazy.grid.LazyGridItemSpanScope) -> GridItemSpan = { GridItemSpan(it.maxLineSpan) }
        vm.update?.let { u ->
            item(span = full) {
                Card(colors = CardDefaults.cardColors(containerColor = Color(0xFFDCE9FB))) {
                    Column(Modifier.padding(12.dp)) {
                        Text("🆕 Νέα έκδοση v${u.version}", fontWeight = FontWeight.Bold, color = Navy)
                        if (vm.updProgress >= 0f) LinearProgressIndicator(progress = { vm.updProgress }, Modifier.fillMaxWidth().padding(top = 6.dp))
                        else Button(onClick = { vm.installUpdate() }, Modifier.padding(top = 6.dp)) { Text("⬇ Ενημέρωση τώρα") }
                    }
                }
            }
        }
        if (vm.needTsApp) item(span = full) {
            Card(colors = CardDefaults.cardColors(containerColor = Color(0xFFFDEBD0))) {
                Column(Modifier.padding(12.dp), verticalArrangement = Arrangement.spacedBy(6.dp)) {
                    Text("🌍 Είσαι εκτός εργοταξίου: για σύνδεση από παντού χρειάζεται η εφαρμογή Tailscale " +
                        "(μία φορά: εγκατάσταση + σύνδεση στον ίδιο λογαριασμό με τον server).", color = Color(0xFF3D3D3D))
                    Button(onClick = { vm.openTsStore() }) { Text("⬇ Εγκατάσταση Tailscale") }
                }
            }
        }
        if (vm.pinError) item(span = full) {
            GuideCard("🔒 Ο server ζητά PIN ή το PIN άλλαξε. Ρυθμίσεις → Αλλαγή server.", Color(0xFFFDECEA))
        }
        vm.lastError?.let { err ->
            item(span = full) { GuideCard("⚠ $err\n\nΠάτα ⟳ για νέα προσπάθεια.", Color(0xFFFDECEA)) }
        }
        if (p == null) {
            item(span = full) {
                if (vm.loading || vm.online == null) Box(Modifier.fillMaxWidth().padding(40.dp), contentAlignment = Alignment.Center) {
                    CircularProgressIndicator()
                } else if (vm.online == true && vm.lastError == null) GuideCard("👋 Ο server δεν έχει ακόμα έργο. Στον υπολογιστή: SiteLeader → «🧙 Νέο έργο». " +
                    "Μετά εμφανίζεται εδώ μόνο του.")
            }
            return@LazyVerticalGrid
        }
        p.lock?.takeIf { !it.mine }?.let { lk ->
            item(span = full) { GuideCard("✍ Γράφει τώρα στο ημερολόγιο: ${lk.name}", Color(0xFFDCE9FB)) }
        }
        if (p.mod("hs") && (p.hsAlerts.isNotEmpty() || p.hs.isNotEmpty())) item(span = full) {
            Column(verticalArrangement = Arrangement.spacedBy(6.dp)) {
                if (p.hsAlerts.isNotEmpty()) Box(Modifier.clickable { a.hs() }) {
                    GuideCard("🦺 Λήξεις H&S: " + p.hsAlerts.take(4).joinToString(" · ") {
                        "${it.name} – ${it.req}: " + when { it.days < 0 -> "έληξε"; it.days == 0 -> "λήγει σήμερα"; else -> "σε ${it.days} ημ." }
                    } + (if (p.hsAlerts.size > 4) " …" else "") + "  ›", Color(0xFFFDEBD0))
                }
                if (p.hs.isNotEmpty() && p.mod("hs")) BigButton("🦺 H&S – έγγραφα, λήξεις, φωτογραφίες", Orange, Modifier.fillMaxWidth()) { a.hs() }
            }
        }
        if (p.mod("punch")) item(span = full) {
            val act = p.punch.count { it.status != "ok" }
            val late = p.punch.count { it.late }
            BigButton("📌 Εκκρεμότητες" + (if (act > 0) " · $act ανοιχτές" else "") + (if (late > 0) " · ⏰ $late" else ""),
                if (late > 0) Red else Navy, Modifier.fillMaxWidth()) { a.punch() }
        }
        if (p.mod("logistics")) item(span = full) {
            val held = p.lg.items.sumOf { it.holders.size }
            BigButton("📦 Logistics – παραλαβές, εργαλεία, πύλη" + (if (held > 0) " · 🔧 $held" else "") +
                (if (p.lg.gate.isNotEmpty()) " · 🚚 ${p.lg.gate.size}" else ""), Purple, Modifier.fillMaxWidth()) { a.lg() }
        }
        if (vm.online == false) item(span = full) {
            val at = vm.prefs.cachedAt
            val pl = vm.pendingLogs()
            GuideCard("📴 Εκτός σύνδεσης – βλέπεις τα στοιχεία " + (if (at > 0) "της " +
                java.text.SimpleDateFormat("dd/MM HH:mm", java.util.Locale.US).format(java.util.Date(at)) else "που υπάρχουν στο κινητό") +
                ". Ό,τι γράφεις κρατιέται και στέλνεται μόνο του μόλις βρεθεί σύνδεση." +
                (if (vm.pending > 0) "\n⏳ ${vm.pending} σε αναμονή" else "") +
                pl.take(5).joinToString("") { "\n   📓 $it" }, Color(0xFFE8EAF6))
        }
        guideText(p)?.let { g -> item(span = full) { GuideCard(g) } }
        if (!vm.me.legacy) item(span = full) {
            Text("${vm.me.label}" + (if (vm.me.name.isNotBlank()) " · ${vm.me.name}" else "") +
                (if (vm.me.shared) " (κοινό PIN)" else ""), fontSize = 13.sp, fontWeight = FontWeight.Bold,
                color = MaterialTheme.colorScheme.primary)
        }
        item(span = full) { Header(p) }
        if (!vm.can("diary")) item(span = full) {
            GuideCard(if (vm.can("hs")) "🦺 Ο ρόλος σου είναι H&S: βλέπεις την πρόοδο και τις λήξεις H&S. " +
                "Το ημερολόγιο το γράφουν οι Site Engineers." else "👁 Μόνο προβολή: βλέπεις την πρόοδο του έργου.")
        }
        if (vm.can("diary")) item(span = full) {
            Column(verticalArrangement = Arrangement.spacedBy(8.dp)) {
                Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                    BigButton("▶ Ξεκινάει κάτι", Blue, Modifier.weight(1f)) { a.pick(true) }
                    BigButton("✔ Τελείωσε κάτι", Green, Modifier.weight(1f)) { a.pick(false) }
                }
                Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                    BigButton("📓 Γράψε τι έγινε", Navy, Modifier.weight(1f)) { a.log(null) }
                    BigButton("⛔ Δεν δουλέψαμε", Red, Modifier.weight(1f)) { a.stop() }
                }
            }
        }
        if (p.plan != null) item(span = full) {
            BigButton("🗺 Κάτοψη προόδου", Blue, Modifier.fillMaxWidth()) { a.plan() }
        }
        if (p.units.isNotEmpty()) item(span = full) {
            Text("🧱 Θέσεις — πάτα για λεπτομέρειες", fontWeight = FontWeight.Bold, modifier = Modifier.padding(top = 4.dp))
        }
        items(p.units, key = { it.id }) { u -> Tile(u, a) }
        item(span = full) { TodayCard(p) }
        item(span = full) { Spacer(Modifier.height(40.dp)) }
    }
}

fun guideText(p: ProjectV): String? {
    val h = LocalTime.now().hour
    return when {
        p.units.isEmpty() -> "👋 Το έργο δεν έχει ακόμα θέσεις/εργασίες. Στον υπολογιστή: «🧙 Νέο έργο»."
        p.done + p.progress == 0 -> "Πάτα ▶ στη θέση που ξεκινά. Το ημερολόγιο γράφεται μόνο του."
        p.stopToday -> null
        p.todayLog.isEmpty() && h >= 14 -> "📓 Σήμερα δεν έχει γραφτεί τίποτα ακόμα. Τι έγινε;"
        (p.sched?.delay ?: 0) > 0 -> "⚠ Καθυστέρηση ${p.sched?.delay} ημέρες σε σχέση με το πρόγραμμα."
        else -> null
    }
}

@Composable
fun GuideCard(text: String, bg: Color = Yellow) {
    Card(colors = CardDefaults.cardColors(containerColor = bg), modifier = Modifier.fillMaxWidth()) {
        Text(text, Modifier.padding(14.dp), color = Color(0xFF3D3D3D), fontSize = 15.sp)
    }
}

@Composable
fun Header(p: ProjectV) {
    Card(colors = CardDefaults.cardColors(containerColor = Navy), modifier = Modifier.fillMaxWidth()) {
        Column(Modifier.padding(16.dp)) {
            Row(verticalAlignment = Alignment.CenterVertically) {
                Text("${p.pct.toInt()}%", color = Color.White, fontSize = 40.sp, fontWeight = FontWeight.ExtraBold)
                Spacer(Modifier.width(14.dp))
                Column(Modifier.weight(1f)) {
                    Text(p.name, color = Color.White, fontWeight = FontWeight.Bold, maxLines = 2)
                    Text("✔ ${p.done} · ◐ ${p.progress} · ○ ${p.todo}" + (p.weatherToday?.let { " · $it" } ?: ""),
                        color = Color(0xFFD6E2F0), fontSize = 13.sp)
                }
            }
            LinearProgressIndicator(progress = { (p.pct / 100).toFloat() }, Modifier.fillMaxWidth().padding(vertical = 8.dp).height(10.dp),
                color = Color(0xFF2ECC71), trackColor = Color(0xFF2C4F7C))
            val s = p.sched
            val (txt, col) = when {
                p.stopToday -> "⛔ Σήμερα: ημέρα διακοπής" to Color(0xFF7F8C8D)
                s == null -> "🟡 Χωρίς πρόγραμμα" to Color(0xFF9A7D0A)
                s.delay > 0 -> "🔴 Καθυστέρηση ${s.delay} ημ. (προγρ. ${s.planned.toInt()}%)" to Color(0xFFC0392B)
                else -> "🟢 Εντός προγράμματος" to Color(0xFF1E8449)
            }
            Text(txt, color = Color.White, fontWeight = FontWeight.Bold,
                modifier = Modifier.background(col, RoundedCornerShape(8.dp)).padding(horizontal = 10.dp, vertical = 6.dp))
        }
    }
}

@Composable
fun Tile(u: UnitV, a: Actions) {
    val cur = u.currentTask
    val col = if (u.done) Green else if (u.pct > 0) Orange else Grey
    Card(
        Modifier.fillMaxWidth().clickable { a.openUnit(u) },
        colors = CardDefaults.cardColors(containerColor = MaterialTheme.colorScheme.surfaceContainer),
        elevation = CardDefaults.cardElevation(2.dp),
    ) {
        Box(Modifier.fillMaxWidth().height(6.dp).background(col))
        Column(Modifier.padding(10.dp), verticalArrangement = Arrangement.spacedBy(4.dp)) {
            Row(verticalAlignment = Alignment.CenterVertically) {
                Text(u.name, fontWeight = FontWeight.Bold, fontSize = 16.sp, modifier = Modifier.weight(1f), maxLines = 1)
                Text("${u.pct.toInt()}%", color = col, fontWeight = FontWeight.Bold, fontSize = 18.sp)
            }
            LinearProgressIndicator(progress = { (u.pct / 100).toFloat() }, Modifier.fillMaxWidth().height(6.dp), color = col)
            Text(
                when {
                    u.done -> "🎉 Ολοκληρώθηκε"
                    cur == null -> "—"
                    cur.status == "progress" -> "◐ ${cur.name}"
                    else -> "○ Επόμενο: ${cur.name}"
                }, fontSize = 13.sp, maxLines = 2, overflow = TextOverflow.Ellipsis, modifier = Modifier.heightIn(min = 36.dp),
            )
            if (!u.done && cur != null) {
                val prog = cur.status == "progress"
                Button(
                    onClick = { a.next(u) }, Modifier.fillMaxWidth(),
                    colors = ButtonDefaults.buttonColors(containerColor = if (prog) Green else Blue),
                    contentPadding = PaddingValues(horizontal = 6.dp, vertical = 8.dp),
                ) { Text(if (prog) "✔ Τέλος → επόμενο" else "▶ Έναρξη", fontWeight = FontWeight.Bold, maxLines = 1) }
            }
        }
    }
}

@Composable
fun TodayCard(p: ProjectV) {
    Card(Modifier.fillMaxWidth()) {
        Column(Modifier.padding(12.dp)) {
            Text("📋 Τι έγινε σήμερα" + (p.weatherToday?.let { "  ·  🌦 $it" } ?: ""), fontWeight = FontWeight.Bold)
            val ppl = p.todayLog.filter { !it.auto }.sumOf { it.workers }
            if (ppl > 0) Text("👷 $ppl άτομα σε ${p.todayLog.count { !it.auto }} εγγραφές", fontSize = 13.sp, color = Navy)
            if (p.stopToday) Text("⛔ Ημέρα διακοπής", color = Red)
            if (p.todayLog.isEmpty() && !p.stopToday) Text("τίποτα ακόμα", color = MaterialTheme.colorScheme.onSurfaceVariant)
            p.todayLog.take(20).forEach { l ->
                if (l.auto) Text("${l.notes} — ${l.unit} · ${l.task}", fontSize = 13.sp)
                else Column(Modifier.padding(vertical = 3.dp)) {
                    Text("📓 ${l.unit} · ${l.task}" + (if (l.qty > 0) " — ${fmtQ(l.qty)}" else ""), fontSize = 14.sp, fontWeight = FontWeight.Bold)
                    val sub = listOfNotNull(l.crew.takeIf { it.isNotBlank() }?.let { "👷 $it" },
                        l.machines.takeIf { it.isNotBlank() }?.let { "🚜 $it" },
                        l.notes.takeIf { it.isNotBlank() }?.let { "📝 $it" },
                        l.by.takeIf { it.isNotBlank() }?.let { "✍ $it" }).joinToString("  ·  ")
                    if (sub.isNotBlank()) Text(sub, fontSize = 12.sp, color = MaterialTheme.colorScheme.onSurfaceVariant)
                }
            }
        }
    }
}

fun fmtQ(d: Double): String = if (d == Math.floor(d)) d.toLong().toString() else "%.2f".format(d)

@Composable
fun BigButton(text: String, color: Color, modifier: Modifier = Modifier, enabled: Boolean = true, onClick: () -> Unit) {
    Button(
        onClick = onClick, modifier = modifier.heightIn(min = 58.dp), enabled = enabled,
        colors = ButtonDefaults.buttonColors(containerColor = color, contentColor = Color.White),
        shape = RoundedCornerShape(12.dp),
    ) { Text(text, fontSize = 16.sp, fontWeight = FontWeight.Bold, textAlign = TextAlign.Center) }
}

// ════════════════════════════ ΘΕΜΕΛΙΟ ════════════════════════════
// ════════════════════════════ 🧱 ΕΡΓΑΣΙΕΣ (όλες, ανά θέση) ════════════════════════════
@Composable
fun TasksScreen(vm: MainViewModel, p: ProjectV, a: Actions) {
    var filter by remember { mutableStateOf("all") }
    val flt = listOf("all" to "Όλες", "progress" to "▶ Σε εξέλιξη", "todo" to "⏳ Αναμονή", "done" to "✔ Τέλος", "late" to "🔴 Εκπρόθεσμες")
    fun ok(t: TaskV) = when (filter) { "all" -> true; "late" -> t.late; else -> t.status == filter }
    LazyColumn(Modifier.fillMaxSize(), contentPadding = PaddingValues(12.dp), verticalArrangement = Arrangement.spacedBy(8.dp)) {
        item {
            LazyRow(horizontalArrangement = Arrangement.spacedBy(6.dp)) {
                items(flt) { (k, l) -> FilterChip(selected = filter == k, onClick = { filter = k }, label = { Text(l) }) }
            }
        }
        if (p.units.isEmpty()) item { GuideCard("👋 Το έργο δεν έχει ακόμα θέσεις/εργασίες. Στον υπολογιστή: «🧙 Νέο έργο».") }
        p.units.forEach { u ->
            val ts = u.tasks.filter { ok(it) }
            if (ts.isEmpty() && filter != "all") return@forEach
            item(key = "u_" + u.id) {
                Row(verticalAlignment = Alignment.CenterVertically, modifier = Modifier.fillMaxWidth()
                    .clickable { a.openUnit(u) }.padding(top = 10.dp, bottom = 2.dp)) {
                    Text("📍 ${u.name}", fontWeight = FontWeight.Bold, fontSize = 17.sp, modifier = Modifier.weight(1f),
                        maxLines = 2, overflow = TextOverflow.Ellipsis)
                    Text("${u.pct.toInt()}%  ›", fontWeight = FontWeight.Bold, color = Blue)
                }
                LinearProgressIndicator(progress = { (u.pct / 100).toFloat() }, Modifier.fillMaxWidth())
            }
            items(ts, key = { it.id }) { t -> TaskRow(t, t.id == u.current, a) }
        }
        item { Spacer(Modifier.height(30.dp)) }
    }
}

// ════════════════════════════ 📓 ΗΜΕΡΟΛΟΓΙΟ (σήμερα + προηγούμενες ημέρες) ════════════════════════════
@Composable
fun DiaryScreen(vm: MainViewModel, p: ProjectV, a: Actions) {
    val today = java.time.LocalDate.now()
    var sel by remember { mutableStateOf(today) }
    val iso = sel.toString()
    val isToday = sel == today
    val day = p.days.firstOrNull { it.date == iso }
    val fmt = java.time.format.DateTimeFormatter.ofPattern("EEEE dd/MM/yyyy", java.util.Locale("el"))
    val known = (listOf(today.toString()) + p.days.map { it.date }).distinct()
    Column(Modifier.fillMaxSize().verticalScroll(rememberScrollState()).padding(12.dp),
        verticalArrangement = Arrangement.spacedBy(10.dp)) {
        // 📅 ◀ ημέρα ▶ – και γρήγορη επιλογή από τις ημέρες με εγγραφές
        Row(verticalAlignment = Alignment.CenterVertically, modifier = Modifier.fillMaxWidth()) {
            OutlinedButton(onClick = { sel = sel.minusDays(1) }, contentPadding = PaddingValues(horizontal = 12.dp)) { Text("◀") }
            Column(Modifier.weight(1f), horizontalAlignment = Alignment.CenterHorizontally) {
                Text("📅 " + sel.format(fmt), fontWeight = FontWeight.Bold, fontSize = 16.sp, textAlign = TextAlign.Center)
                Text(if (isToday) "σήμερα" + (p.weatherToday?.let { " · $it" } ?: "") else (day?.weather ?: ""),
                    fontSize = 12.sp, color = Grey, textAlign = TextAlign.Center)
            }
            OutlinedButton(onClick = { if (sel < today) sel = sel.plusDays(1) }, enabled = sel < today,
                contentPadding = PaddingValues(horizontal = 12.dp)) { Text("▶") }
        }
        LazyRow(horizontalArrangement = Arrangement.spacedBy(6.dp)) {
            items(known) { d ->
                val ld = java.time.LocalDate.parse(d)
                val dd = p.days.firstOrNull { it.date == d }
                FilterChip(selected = d == iso, onClick = { sel = ld },
                    label = { Text((if (ld == today) "Σήμερα" else ld.format(java.time.format.DateTimeFormatter.ofPattern("EEE dd/MM", java.util.Locale("el")))) +
                        (if (dd?.stop == true) " ⛔" else if ((dd?.entries?.count { !it.auto } ?: 0) > 0) " · ${dd!!.entries.count { !it.auto }}" else "")) })
            }
        }
        if (isToday) {
            if (p.stopToday) GuideCard("⛔ Σήμερα είναι καταχωρισμένη ημέρα διακοπής.", Color(0xFFFDECEA))
            if (vm.can("diary")) {
                BigButton("📓 Γράψε τι έγινε σήμερα", Navy, Modifier.fillMaxWidth()) { vm.diaryDate = iso; a.log(null) }
                Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                    BigButton("▶ Ξεκινάει κάτι", Blue, Modifier.weight(1f)) { a.pick(true) }
                    BigButton("✔ Τελείωσε κάτι", Green, Modifier.weight(1f)) { a.pick(false) }
                }
                BigButton("⛔ Δεν δουλέψαμε σήμερα", Red, Modifier.fillMaxWidth()) { a.stop() }
            } else GuideCard("👁 Ο ρόλος σου βλέπει το ημερολόγιο αλλά δεν γράφει σε αυτό.")
            val pl = vm.pendingLogs()
            if (pl.isNotEmpty()) GuideCard("⏳ Περιμένουν να σταλούν:" + pl.take(8).joinToString("") { "\n   📓 $it" }, Color(0xFFE8EAF6))
            TodayCard(p)
        } else {
            if (vm.can("diary")) BigButton("📓 Συμπλήρωσε την " + sel.format(java.time.format.DateTimeFormatter.ofPattern("dd/MM")), Navy,
                Modifier.fillMaxWidth()) { vm.diaryDate = iso; a.log(null) }
            DayCard(day, sel.isBefore(today.minusDays(60)))
            if (vm.can("reports")) OutlinedButton(onClick = { vm.openWeb?.invoke("diary") }, Modifier.fillMaxWidth()) {
                Text("🖥 Πλήρες ημερολόγιο (διόρθωση, ώρες, φύλλο PDF)")
            }
        }
        Spacer(Modifier.height(30.dp))
    }
}

@Composable
fun DayCard(d: DayLogV?, old: Boolean) {
    Card(Modifier.fillMaxWidth()) {
        Column(Modifier.padding(12.dp)) {
            if (d == null) {
                Text(if (old) "Πολύ παλιά ημέρα για το κινητό – δες την στο 🖥 Πλήρες ημερολόγιο." else "Καμία εγγραφή αυτή την ημέρα.",
                    color = MaterialTheme.colorScheme.onSurfaceVariant)
                return@Column
            }
            if (d.stop) Text("⛔ Ημέρα διακοπής" + (if (d.stopReason.isNotBlank()) ": ${d.stopReason}" else ""), color = Red, fontWeight = FontWeight.Bold)
            val es = d.entries.filter { !it.auto }
            if (es.isNotEmpty()) Text("📋 ${es.size} εγγραφές" + (if (d.people > 0) " · 👷 ${d.people} άτομα" else ""), fontWeight = FontWeight.Bold)
            d.entries.forEach { l ->
                if (l.auto) Text("${l.notes} — ${l.unit} · ${l.task}", fontSize = 13.sp)
                else Column(Modifier.padding(vertical = 4.dp)) {
                    Text("📓 ${l.unit} · ${l.task}" + (if (l.qty > 0) " — ${fmtQ(l.qty)}" else ""), fontSize = 14.sp, fontWeight = FontWeight.Bold)
                    val sub = listOfNotNull(l.crew.takeIf { it.isNotBlank() }?.let { "👷 $it" },
                        l.machines.takeIf { it.isNotBlank() }?.let { "🚜 $it" },
                        l.notes.takeIf { it.isNotBlank() }?.let { "📝 $it" },
                        l.by.takeIf { it.isNotBlank() }?.let { "✍ $it" }).joinToString("  ·  ")
                    if (sub.isNotBlank()) Text(sub, fontSize = 12.sp, color = MaterialTheme.colorScheme.onSurfaceVariant)
                }
            }
        }
    }
}

@Composable
fun UnitScreen(u: UnitV, a: Actions) {
    Column(Modifier.fillMaxSize()) {
        LazyColumn(Modifier.weight(1f), contentPadding = PaddingValues(12.dp), verticalArrangement = Arrangement.spacedBy(8.dp)) {
            item {
                Text("${u.name} — ${u.pct.toInt()}%", fontSize = 22.sp, fontWeight = FontWeight.Bold)
                LinearProgressIndicator(progress = { (u.pct / 100).toFloat() }, Modifier.fillMaxWidth().padding(vertical = 6.dp))
            }
            items(u.tasks, key = { it.id }) { t -> TaskRow(t, t.id == u.current, a) }
        }
        val cur = u.currentTask
        if (!u.done && cur != null) {
            BigButton(
                if (cur.status == "progress") "✔ Τέλος «${cur.name}» → επόμενο" else "▶ Έναρξη «${cur.name}»",
                if (cur.status == "progress") Green else Blue, Modifier.fillMaxWidth().padding(12.dp),
            ) { a.next(u) }
        }
    }
}

@Composable
fun TaskRow(t: TaskV, current: Boolean, a: Actions) {
    val col = statusColor(t.status)
    Card(
        Modifier.fillMaxWidth().clickable { a.openTask(t) }
            .then(if (current) Modifier.border(2.dp, Blue, RoundedCornerShape(12.dp)) else Modifier),
    ) {
        Row(Modifier.padding(10.dp), verticalAlignment = Alignment.CenterVertically) {
            Box(Modifier.width(6.dp).height(48.dp).background(col, RoundedCornerShape(3.dp)))
            Spacer(Modifier.width(10.dp))
            Column(Modifier.weight(1f)) {
                Text("${statusIcon(t.status)} ${t.name}", fontWeight = FontWeight.Bold)
                val info = buildString {
                    append(statusLabel(t.status))
                    if (t.start.isNotBlank()) append(" · ${shortDate(t.start)}" + (if (t.end.isNotBlank()) "–${shortDate(t.end)}" else "") + " · ${t.days} ημ.")
                    if (t.status != "done") append(" · ${t.progress}%")
                    if (t.status == "todo" && t.depsOpen.isNotEmpty()) append(" · ⏳ περιμένει")
                    if (t.late) append(" · ⚠ αργεί")
                }
                Text(info, fontSize = 12.sp, color = MaterialTheme.colorScheme.onSurfaceVariant)
            }
            when (t.status) {
                "todo" -> Button(onClick = { a.start(t) }, colors = ButtonDefaults.buttonColors(containerColor = Blue)) { Text("▶") }
                "progress" -> Button(onClick = { a.finish(t) }, colors = ButtonDefaults.buttonColors(containerColor = Green)) { Text("✔") }
                else -> Text("✔", color = Green, fontSize = 22.sp)
            }
        }
    }
}

// ════════════════════════════ ΕΡΓΑΣΙΑ ════════════════════════════
@Composable
fun TaskScreen(vm: MainViewModel, u: UnitV, t: TaskV, a: Actions) {
    var pct by remember(t.id, t.progress) { mutableFloatStateOf(t.progress.toFloat()) }
    var camFile by remember { mutableStateOf<File?>(null) }
    val cam = rememberLauncherForActivityResult(ActivityResultContracts.TakePicture()) { ok ->
        val f = camFile
        if (ok && f != null) vm.addPhoto(t, f, "")
    }
    Column(
        Modifier.fillMaxSize().verticalScroll(rememberScrollState()).padding(14.dp),
        verticalArrangement = Arrangement.spacedBy(12.dp),
    ) {
        Text("${statusIcon(t.status)} ${t.name}", fontSize = 22.sp, fontWeight = FontWeight.Bold)
        Text("${u.name} · ${statusLabel(t.status)}", color = statusColor(t.status), fontWeight = FontWeight.Bold)
        Card(Modifier.fillMaxWidth()) {
            Column(Modifier.padding(12.dp), verticalArrangement = Arrangement.spacedBy(4.dp)) {
                Text("Έναρξη: ${shortDate(t.start)}   ·   Λήξη: ${shortDate(t.end)}   ·   ${t.days} ημέρες")
                if (t.planStart.isNotBlank()) Text("Πρόγραμμα: ${shortDate(t.planStart)}–${shortDate(t.planEnd)} (${t.planDays} ημ.)" +
                    if (t.late) "  ⚠ αργεί" else "")
                if (t.qtyTotal > 0) Text("Ποσότητα: ${fmtQ(t.qtyDone)} / ${fmtQ(t.qtyTotal)} ${t.uom}")
                Text("Βαρύτητα: ${t.weight}/10")
                if (t.depsOpen.isNotEmpty()) Text("⏳ Περιμένει: ${t.depsOpen.joinToString(", ")}", color = Orange)
            }
        }
        when (t.status) {
            "todo" -> BigButton("▶ Ξεκινάει τώρα", Blue, Modifier.fillMaxWidth()) { a.start(t) }
            "progress" -> {
                if (t.qtyTotal <= 0) {
                    Text("Πρόοδος: ${pct.toInt()}%", fontWeight = FontWeight.Bold)
                    Slider(value = pct, onValueChange = { pct = it }, valueRange = 0f..99f,
                        onValueChangeFinished = { vm.setProgress(t, pct.toInt()) })
                } else LinearProgressIndicator(progress = { t.progress / 100f }, Modifier.fillMaxWidth())
                BigButton("✔ Τελείωσε", Green, Modifier.fillMaxWidth()) { a.finish(t) }
            }
            else -> Text("🎉 Ολοκληρώθηκε", color = Green, fontSize = 18.sp, fontWeight = FontWeight.Bold)
        }
        BigButton("📓 Γράψε τι έγινε σε αυτή", Navy, Modifier.fillMaxWidth()) { a.log(t) }
        if (t.checklist.isNotEmpty()) {
            Text("📋 Λίστα ελέγχου", fontWeight = FontWeight.Bold, fontSize = 17.sp)
            Card(Modifier.fillMaxWidth()) {
                Column {
                    t.checklist.forEachIndexed { i, c ->
                        Row(Modifier.fillMaxWidth().clickable { vm.check(t, i, !c.done) }.padding(horizontal = 8.dp),
                            verticalAlignment = Alignment.CenterVertically) {
                            Checkbox(c.done, { vm.check(t, i, it) })
                            Text(c.text)
                        }
                    }
                }
            }
        }
        Text("📷 Φωτογραφίες (${t.photos.size})", fontWeight = FontWeight.Bold, fontSize = 17.sp)
        BigButton("📷 Τράβηξε φωτογραφία", Grey, Modifier.fillMaxWidth()) {
            val (f, uri) = vm.cameraFile()
            camFile = f
            cam.launch(uri)
        }
        if (t.photos.isNotEmpty()) LazyRow(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
            items(t.photos.reversed()) { rel ->
                LaunchedEffect(rel) { vm.thumb(rel) }
                val bm = vm.thumbs[rel]
                Box(Modifier.size(130.dp).background(MaterialTheme.colorScheme.surfaceVariant, RoundedCornerShape(8.dp)),
                    contentAlignment = Alignment.Center) {
                    if (bm != null) Image(bm.asImageBitmap(), null, Modifier.fillMaxSize(), contentScale = ContentScale.Crop)
                    else Text("📷")
                }
            }
        }
        Spacer(Modifier.height(30.dp))
    }
}

// ════════════════════════════ ΗΜΕΡΟΛΟΓΙΟ (3 βήματα) ════════════════════════════
private fun fold(s: String): String = java.text.Normalizer.normalize(s.lowercase(), java.text.Normalizer.Form.NFD)
    .replace(Regex("\\p{Mn}+"), "")

@Composable
fun DiaryBusy(vm: MainViewModel, lk: LockV, back: () -> Unit) {
    Column(
        Modifier.fillMaxSize().padding(24.dp), verticalArrangement = Arrangement.spacedBy(16.dp, Alignment.CenterVertically),
        horizontalAlignment = Alignment.CenterHorizontally,
    ) {
        Text("✍", fontSize = 64.sp)
        Text("Γράφει τώρα στο ημερολόγιο:", fontSize = 18.sp, textAlign = TextAlign.Center)
        Text(lk.name, fontSize = 26.sp, fontWeight = FontWeight.Bold, color = Navy, textAlign = TextAlign.Center)
        Text("εδώ και ${maxOf(1, lk.since / 60)} λεπτά", color = Grey)
        GuideCard("Περίμενε λίγο – μόλις τελειώσει, ανοίγει μόνο του εδώ. " +
            "Αν σταμάτησε χωρίς να κλείσει, ξεκλειδώνει μόνο του σε 3 λεπτά.")
        CircularProgressIndicator()
        OutlinedButton(onClick = back, Modifier.fillMaxWidth()) { Text("◀ Πίσω") }
    }
}

@Composable
fun StepBar(step: Int) {
    Row(Modifier.fillMaxWidth().padding(horizontal = 12.dp, vertical = 8.dp), horizontalArrangement = Arrangement.spacedBy(6.dp)) {
        listOf("1 · Τι", "2 · Ποιοι", "3 · Φωτό & ✔").forEachIndexed { i, s ->
            val on = step == i + 1
            val doneStep = step > i + 1
            Text(
                (if (doneStep) "✔ " else "") + s, Modifier.weight(1f)
                    .background(if (on) Blue else if (doneStep) Green else MaterialTheme.colorScheme.surfaceVariant, RoundedCornerShape(20.dp))
                    .padding(vertical = 8.dp),
                color = if (on || doneStep) Color.White else MaterialTheme.colorScheme.onSurfaceVariant,
                fontWeight = FontWeight.Bold, textAlign = TextAlign.Center, fontSize = 14.sp,
            )
        }
    }
}

@Composable
fun LogScreen(vm: MainViewModel, p: ProjectV, taskId: String?, done: () -> Unit) {
    DisposableEffect(Unit) { vm.diaryEnter(); onDispose { vm.diaryExit(); vm.diaryDate = java.time.LocalDate.now().toString() } }
    vm.diaryBusy?.let { DiaryBusy(vm, it, done); return }
    val ctx = LocalContext.current
    val all = remember(p) { p.allTasks.filter { it.second.status != "done" || it.second.end >= vm.diaryDate }
        .sortedBy { when (it.second.status) { "progress" -> 0; "todo" -> if (it.second.depsOpen.isEmpty()) 1 else 2; else -> 3 } } }
    var sel by remember { mutableStateOf(p.allTasks.firstOrNull { it.second.id == taskId }) }
    var step by remember { mutableIntStateOf(if (sel != null) 2 else 1) }
    var q by remember { mutableStateOf("") }
    var qty by remember { mutableStateOf("") }
    var pct by remember { mutableFloatStateOf(sel?.second?.progress?.toFloat() ?: 0f) }
    var usePct by remember { mutableStateOf(false) }
    val lines = remember { mutableStateListOf<CrewLine>().apply { if (taskId != null) addAll(p.lastCrew) } }
    val machines = remember { mutableStateListOf<String>() }
    var machineTxt by remember { mutableStateOf("") }
    var notes by remember { mutableStateOf("") }
    var finished by remember { mutableStateOf(false) }
    val photos = remember { mutableStateListOf<File>() }
    var dup by remember { mutableStateOf<LogLine?>(null) }
    var addCrew by remember { mutableStateOf(false) }
    var camFile by remember { mutableStateOf<File?>(null) }
    val cam = rememberLauncherForActivityResult(ActivityResultContracts.TakePicture()) { ok ->
        val f = camFile
        if (ok && f != null) photos.add(f)
    }
    val speech = rememberLauncherForActivityResult(ActivityResultContracts.StartActivityForResult()) { r ->
        val txt = r.data?.getStringArrayListExtra(android.speech.RecognizerIntent.EXTRA_RESULTS)?.firstOrNull()
        if (!txt.isNullOrBlank()) notes = if (notes.isBlank()) txt else "$notes $txt"
    }
    // 🎙 όλη η καταγραφή με μία φράση → συμπληρώνει μόνος του τον οδηγό
    var heard by remember { mutableStateOf<String?>(null) }
    val voiceAll = rememberLauncherForActivityResult(ActivityResultContracts.StartActivityForResult()) { r ->
        val txt = r.data?.getStringArrayListExtra(android.speech.RecognizerIntent.EXTRA_RESULTS)?.firstOrNull()
        if (!txt.isNullOrBlank()) {
            val v = gr.nikkpap.siteleader.data.Voice.parse(txt, p)
            gr.nikkpap.siteleader.data.AppLog.add("voice: «$txt» → score ${v.score}")
            notes = if (notes.isBlank()) txt else "$notes $txt"
            if (v.crew.isNotEmpty()) { lines.clear(); lines.addAll(v.crew) }
            v.machines.forEach { if (it !in machines) machines.add(it) }
            v.pct?.let { pct = it.toFloat(); usePct = true }
            v.qty?.let { qty = if (it % 1.0 == 0.0) it.toInt().toString() else it.toString() }
            if (v.done) finished = true
            if (v.task != null) {
                sel = v.task
                if (v.pct == null) pct = v.task.second.progress.toFloat()
                if (lines.isEmpty()) lines.addAll(p.lastCrew)
                step = 2
            } else q = txt.split(Regex("[,.]")).firstOrNull()?.trim()?.take(30) ?: ""
            heard = "🎙 «$txt»\n" + v.summary().ifBlank { "Δεν βρέθηκε εργασία – διάλεξέ την από τη λίστα." } +
                if (v.task == null && v.summary().isNotBlank()) "\n→ διάλεξε την εργασία από τη λίστα" else ""
        }
    }
    fun listen() {
        val i = android.content.Intent(android.speech.RecognizerIntent.ACTION_RECOGNIZE_SPEECH)
            .putExtra(android.speech.RecognizerIntent.EXTRA_LANGUAGE_MODEL, android.speech.RecognizerIntent.LANGUAGE_MODEL_FREE_FORM)
            .putExtra(android.speech.RecognizerIntent.EXTRA_LANGUAGE, "el-GR")
            .putExtra(android.speech.RecognizerIntent.EXTRA_PROMPT, "π.χ. «Ζυγός 3 σκυροδέτηση, 4 άτομα Ζάχος, ένα JCB, 80%»")
        try { voiceAll.launch(i) } catch (e: Exception) {
            android.widget.Toast.makeText(ctx, "Η φωνητική υπαγόρευση δεν υπάρχει στο κινητό", android.widget.Toast.LENGTH_LONG).show()
        }
    }
    val t = sel?.second

    fun save(mergeInto: LogLine?) {
        val tt = t ?: return
        val mstr = (machines + machineTxt.split(',').map { it.trim() }.filter { it.isNotBlank() }).distinct().joinToString(", ")
        val q_ = qty.toDoubleOrNull() ?: 0.0
        val pc = if (usePct) pct.toInt() else null
        if (mergeInto != null) vm.logMerge(mergeInto.id, tt, q_, pc, lines.toList(), mstr, notes.trim(), finished)
        else vm.log(tt, q_, pc, lines.toList(), mstr, notes.trim(), finished)
        photos.forEach { vm.addPhoto(tt, it, notes.trim().take(60)) }
        done()
    }

    Column(Modifier.fillMaxSize()) {
        StepBar(step)
        when (step) {
            // ── 1. ΤΙ ΔΟΥΛΕΨΑΜΕ
            1 -> {
                Text("Τι δουλέψατε σήμερα;", fontSize = 20.sp, fontWeight = FontWeight.Bold, modifier = Modifier.padding(horizontal = 14.dp))
                BigButton("🎙 Πες τα όλα με μια φράση", Navy, Modifier.fillMaxWidth().padding(horizontal = 14.dp)) { listen() }
                heard?.let { Text(it, fontSize = 13.sp, color = MaterialTheme.colorScheme.onSurfaceVariant,
                    modifier = Modifier.padding(horizontal = 14.dp)) }
                OutlinedTextField(q, { q = it }, Modifier.fillMaxWidth().padding(horizontal = 14.dp), singleLine = true,
                    label = { Text("🔍 Αναζήτηση (π.χ. εκσκαφή, ζυγός 3)") })
                val f = fold(q.trim())
                val rows = all.filter { f.isBlank() || fold("${it.first.name} ${it.second.name}").contains(f) }
                LazyColumn(Modifier.weight(1f), contentPadding = PaddingValues(12.dp), verticalArrangement = Arrangement.spacedBy(8.dp)) {
                    items(rows, key = { it.second.id }) { (u, tk) ->
                        val today = p.todayLog.filter { !it.auto && it.taskId == tk.id }
                        Card(Modifier.fillMaxWidth().clickable {
                            sel = u to tk; pct = tk.progress.toFloat(); step = 2
                            if (lines.isEmpty()) lines.addAll(p.lastCrew)
                        }, colors = CardDefaults.cardColors(containerColor = MaterialTheme.colorScheme.surfaceContainer)) {
                            Row(Modifier.padding(12.dp), verticalAlignment = Alignment.CenterVertically) {
                                Box(Modifier.width(6.dp).height(44.dp).background(statusColor(tk.status), RoundedCornerShape(3.dp)))
                                Spacer(Modifier.width(10.dp))
                                Column(Modifier.weight(1f)) {
                                    Text("${statusIcon(tk.status)} ${tk.name}", fontWeight = FontWeight.Bold, fontSize = 16.sp)
                                    Text(u.name, fontSize = 13.sp, color = MaterialTheme.colorScheme.onSurfaceVariant, maxLines = 1,
                                        overflow = TextOverflow.Ellipsis)
                                    if (today.isNotEmpty()) Text("📓 γράφτηκε ήδη σήμερα" +
                                        (today.first().by.takeIf { it.isNotBlank() }?.let { " από $it" } ?: ""), fontSize = 12.sp, color = Orange)
                                }
                                Text("›", fontSize = 28.sp, color = Grey)
                            }
                        }
                    }
                }
            }
            // ── 2. ΠΟΙΟΙ & ΠΟΣΟΙ
            2 -> Column(
                Modifier.weight(1f).verticalScroll(rememberScrollState()).padding(14.dp),
                verticalArrangement = Arrangement.spacedBy(10.dp),
            ) {
                if (t != null) Text("${statusIcon(t.status)} ${sel?.first?.name} · ${t.name}", fontWeight = FontWeight.Bold,
                    color = Navy, modifier = Modifier.clickable { step = 1 })
                heard?.let { GuideCard("$it\n\nΈλεγξε και πάτα «Επόμενο» – ό,τι λείπει το συμπληρώνεις.") }
                Text("Ποιοι δούλεψαν;", fontSize = 20.sp, fontWeight = FontWeight.Bold)
                Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                    if (p.lastCrew.isNotEmpty()) OutlinedButton(onClick = { lines.clear(); lines.addAll(p.lastCrew) }, Modifier.weight(1f)) {
                        Text("↺ Όπως την τελευταία φορά", maxLines = 1, overflow = TextOverflow.Ellipsis)
                    }
                    Button(onClick = { addCrew = true }, Modifier.weight(1f), colors = ButtonDefaults.buttonColors(containerColor = Blue)) {
                        Text("➕ Συνεργείο", fontWeight = FontWeight.Bold)
                    }
                }
                if (lines.isEmpty()) Text("Κανείς ακόμα – πάτα «➕ Συνεργείο».", color = Grey)
                lines.forEachIndexed { i, ln ->
                    Card(Modifier.fillMaxWidth()) {
                        Row(Modifier.padding(horizontal = 10.dp, vertical = 6.dp), verticalAlignment = Alignment.CenterVertically) {
                            Column(Modifier.weight(1f)) {
                                Text(ln.trade.ifBlank { "Άτομα" }, fontWeight = FontWeight.Bold)
                                if (ln.sub.isNotBlank()) Text(ln.sub, fontSize = 12.sp, color = Grey)
                            }
                            OutlinedButton(onClick = { if (ln.n > 1) lines[i] = ln.copy(n = ln.n - 1) else lines.removeAt(i) },
                                contentPadding = PaddingValues(0.dp), modifier = Modifier.size(44.dp)) { Text("−", fontSize = 22.sp) }
                            Text("${ln.n}", fontSize = 22.sp, fontWeight = FontWeight.Bold, modifier = Modifier.width(44.dp), textAlign = TextAlign.Center)
                            OutlinedButton(onClick = { lines[i] = ln.copy(n = ln.n + 1) },
                                contentPadding = PaddingValues(0.dp), modifier = Modifier.size(44.dp)) { Text("+", fontSize = 22.sp) }
                        }
                    }
                }
                if (lines.isNotEmpty()) Text("Σύνολο: ${lines.sumOf { it.n }} άτομα", fontWeight = FontWeight.Bold, color = Navy)
                HorizontalDivider()
                Text("🚜 Μηχανήματα", fontSize = 18.sp, fontWeight = FontWeight.Bold)
                if (p.machines.isNotEmpty()) LazyRow(horizontalArrangement = Arrangement.spacedBy(6.dp)) {
                    items(p.machines) { m ->
                        FilterChip(selected = m in machines, onClick = { if (m in machines) machines.remove(m) else machines.add(m) },
                            label = { Text(m) })
                    }
                }
                OutlinedTextField(machineTxt, { machineTxt = it }, Modifier.fillMaxWidth(), singleLine = true,
                    label = { Text("Άλλο μηχάνημα (π.χ. 2 JCB, φορτηγό)") })
                if (t != null && t.qtyTotal > 0) {
                    HorizontalDivider()
                    Text("📏 Πόση ποσότητα σήμερα; (${fmtQ(t.qtyDone)} / ${fmtQ(t.qtyTotal)} ${t.uom})", fontWeight = FontWeight.Bold)
                    OutlinedTextField(qty, { qty = it.replace(',', '.') }, Modifier.fillMaxWidth(), singleLine = true,
                        label = { Text("Ποσότητα (${t.uom})") }, keyboardOptions = KeyboardOptions(keyboardType = KeyboardType.Decimal))
                } else if (t != null && t.status != "done") {
                    Row(verticalAlignment = Alignment.CenterVertically) {
                        Switch(usePct, { usePct = it }); Spacer(Modifier.width(8.dp)); Text("Ενημέρωση % προόδου")
                    }
                    if (usePct) {
                        Text("${pct.toInt()}%", fontWeight = FontWeight.Bold)
                        Slider(pct, { pct = it }, valueRange = 0f..99f)
                    }
                }
            }
            // ── 3. ΦΩΤΟ & ΑΠΟΘΗΚΕΥΣΗ
            else -> Column(
                Modifier.weight(1f).verticalScroll(rememberScrollState()).padding(14.dp),
                verticalArrangement = Arrangement.spacedBy(10.dp),
            ) {
                Text("Κάτι ακόμα;", fontSize = 20.sp, fontWeight = FontWeight.Bold)
                OutlinedTextField(notes, { notes = it }, Modifier.fillMaxWidth(), minLines = 3,
                    label = { Text("Σημειώσεις (τι ακριβώς έγινε)") })
                BigButton("🎤 Πες το με φωνή", Navy, Modifier.fillMaxWidth()) {
                    val i = android.content.Intent(android.speech.RecognizerIntent.ACTION_RECOGNIZE_SPEECH)
                        .putExtra(android.speech.RecognizerIntent.EXTRA_LANGUAGE_MODEL, android.speech.RecognizerIntent.LANGUAGE_MODEL_FREE_FORM)
                        .putExtra(android.speech.RecognizerIntent.EXTRA_LANGUAGE, "el-GR")
                        .putExtra(android.speech.RecognizerIntent.EXTRA_PROMPT, "Πες τι έγινε…")
                    try { speech.launch(i) } catch (e: Exception) {
                        android.widget.Toast.makeText(ctx, "Η φωνητική υπαγόρευση δεν υπάρχει στο κινητό", android.widget.Toast.LENGTH_LONG).show()
                    }
                }
                BigButton("📷 Φωτογραφία" + if (photos.isNotEmpty()) " (${photos.size})" else "", Grey, Modifier.fillMaxWidth()) {
                    val (f, uri) = vm.cameraFile(); camFile = f; cam.launch(uri)
                }
                if (t != null && t.status != "done") Row(verticalAlignment = Alignment.CenterVertically) {
                    Switch(finished, { finished = it }); Spacer(Modifier.width(8.dp)); Text("✔ Η εργασία τελείωσε σήμερα", fontWeight = FontWeight.Bold)
                }
                if (finished && t != null && t.checklist.any { !it.done }) GuideCard("📋 Για να κλείσει, τσεκάρετε πρώτα τη λίστα ελέγχου στην εργασία.")
                Card(Modifier.fillMaxWidth(), colors = CardDefaults.cardColors(containerColor = Yellow)) {
                    Column(Modifier.padding(12.dp)) {
                        Text("Θα γραφτεί:", fontWeight = FontWeight.Bold, color = Color(0xFF3D3D3D))
                        Text("${sel?.first?.name ?: ""} · ${t?.name ?: ""}", color = Color(0xFF3D3D3D))
                        Text("👷 " + (lines.joinToString(", ") { "${it.n} ${it.trade.ifBlank { "άτομα" }}" }.ifBlank { "—" }), color = Color(0xFF3D3D3D))
                        val ms = (machines + machineTxt.split(',').map { it.trim() }.filter { it.isNotBlank() }).distinct()
                        if (ms.isNotEmpty()) Text("🚜 " + ms.joinToString(", "), color = Color(0xFF3D3D3D))
                        if ((qty.toDoubleOrNull() ?: 0.0) > 0) Text("📏 $qty ${t?.uom ?: ""}", color = Color(0xFF3D3D3D))
                    }
                }
            }
        }
        // ── κουμπιά κάτω
        Row(Modifier.fillMaxWidth().padding(12.dp), horizontalArrangement = Arrangement.spacedBy(10.dp)) {
            if (step > 1) OutlinedButton(onClick = { step-- }, Modifier.weight(1f).heightIn(min = 58.dp)) { Text("◀ Πίσω", fontSize = 16.sp) }
            when (step) {
                1 -> {}
                2 -> BigButton("Επόμενο ▶", Blue, Modifier.weight(2f), enabled = t != null) { step = 3 }
                else -> {
                    val blocked = finished && t != null && t.checklist.any { !it.done }
                    BigButton("💾 Αποθήκευση", Green, Modifier.weight(2f), enabled = t != null && !blocked) {
                        val dayLog = if (vm.diaryDate == java.time.LocalDate.now().toString()) p.todayLog
                            else p.days.firstOrNull { it.date == vm.diaryDate }?.entries ?: emptyList()
                        val same = dayLog.firstOrNull { !it.auto && it.taskId == t?.id }
                        if (same != null) dup = same else save(null)
                    }
                }
            }
        }
    }

    if (addCrew) CrewDialog(p, onAdd = { ln ->
        val i = lines.indexOfFirst { it.sub == ln.sub && it.trade == ln.trade }
        if (i >= 0) lines[i] = lines[i].copy(n = lines[i].n + ln.n) else lines.add(ln)
        addCrew = false
    }, onDismiss = { addCrew = false })

    dup?.let { d ->
        AlertDialog(
            onDismissRequest = { dup = null },
            title = { Text("📓 Υπάρχει ήδη εγγραφή!") },
            text = {
                Column(verticalArrangement = Arrangement.spacedBy(6.dp)) {
                    Text("Για «${d.task}» σήμερα" + (if (d.by.isNotBlank()) " από ${d.by}" else "") + ":", fontWeight = FontWeight.Bold)
                    if (d.crew.isNotBlank()) Text("👷 ${d.crew}")
                    if (d.machines.isNotBlank()) Text("🚜 ${d.machines}")
                    if (d.qty > 0) Text("📏 ${fmtQ(d.qty)}")
                    if (d.notes.isNotBlank()) Text("📝 ${d.notes}")
                    Text("Είσαι σίγουρος ότι θέλεις να γράψεις ξανά; Καλύτερα «Συμπλήρωση» για να μη διπλομετρηθούν άτομα.")
                }
            },
            confirmButton = {
                Column(horizontalAlignment = Alignment.End) {
                    Button(onClick = { dup = null; save(d) }, colors = ButtonDefaults.buttonColors(containerColor = Green)) {
                        Text("➕ Συμπλήρωση της υπάρχουσας")
                    }
                    TextButton(onClick = { dup = null; save(null) }) { Text("📓 Νέα, ξεχωριστή εγγραφή") }
                }
            },
            dismissButton = { TextButton(onClick = { dup = null }) { Text("Άκυρο") } },
        )
    }
}

@Composable
fun CrewDialog(p: ProjectV, onAdd: (CrewLine) -> Unit, onDismiss: () -> Unit) {
    var sub by remember { mutableStateOf(p.subs.firstOrNull()?.name ?: "") }
    var trade by remember { mutableStateOf("") }
    var n by remember { mutableIntStateOf(1) }
    val trades = (p.subs.firstOrNull { it.name == sub }?.trades.orEmpty() + p.trades).distinct()
    AlertDialog(
        onDismissRequest = onDismiss,
        title = { Text("➕ Συνεργείο") },
        text = {
            Column(Modifier.verticalScroll(rememberScrollState()), verticalArrangement = Arrangement.spacedBy(8.dp)) {
                Text("Εργολάβος", fontWeight = FontWeight.Bold)
                if (p.subs.isNotEmpty()) LazyRow(horizontalArrangement = Arrangement.spacedBy(6.dp)) {
                    items(p.subs) { s -> FilterChip(selected = sub == s.name, onClick = { sub = s.name; trade = "" }, label = { Text(s.name) }) }
                }
                OutlinedTextField(sub, { sub = it }, Modifier.fillMaxWidth(), singleLine = true, label = { Text("Εργολάβος") })
                Text("Ειδικότητα", fontWeight = FontWeight.Bold)
                LazyRow(horizontalArrangement = Arrangement.spacedBy(6.dp)) {
                    items(trades) { tr -> FilterChip(selected = trade == tr, onClick = { trade = tr }, label = { Text(tr) }) }
                }
                OutlinedTextField(trade, { trade = it }, Modifier.fillMaxWidth(), singleLine = true, label = { Text("Ειδικότητα") })
                Row(verticalAlignment = Alignment.CenterVertically) {
                    Text("Άτομα:", Modifier.weight(1f), fontWeight = FontWeight.Bold)
                    OutlinedButton(onClick = { if (n > 1) n-- }) { Text("−", fontSize = 20.sp) }
                    Text("  $n  ", fontSize = 24.sp, fontWeight = FontWeight.Bold)
                    OutlinedButton(onClick = { n++ }) { Text("+", fontSize = 20.sp) }
                }
            }
        },
        confirmButton = {
            Button(onClick = { onAdd(CrewLine(sub.trim(), trade.trim(), n)) }, enabled = sub.isNotBlank() || trade.isNotBlank()) {
                Text("✔ Προσθήκη")
            }
        },
        dismissButton = { TextButton(onClick = onDismiss) { Text("Άκυρο") } },
    )
}

// ════════════════════════════ ΕΠΙΛΟΓΗ ΠΟΛΛΩΝ ════════════════════════════
@Composable
fun PickScreen(vm: MainViewModel, p: ProjectV, start: Boolean, withChecks: (TaskV, (List<Boolean>?) -> Unit) -> Unit, done: () -> Unit) {
    val rows = if (start) p.allTasks.filter { it.second.status == "todo" }.sortedBy { it.second.depsOpen.isNotEmpty() }
    else p.allTasks.filter { it.second.status == "progress" }
    val sel = remember { mutableStateListOf<String>() }
    Column(Modifier.fillMaxSize()) {
        Text(
            if (start) "Τσεκάρετε ό,τι ξεκινά σήμερα. Πάνω-πάνω όσα είναι έτοιμα (✅)."
            else "Πατήστε ό,τι τελείωσε. Όπου υπάρχει λίστα ελέγχου (📋), θα ανοίξει.",
            Modifier.padding(14.dp),
        )
        if (rows.isEmpty()) Empty(if (start) "Δεν υπάρχει εργασία να ξεκινήσει" else "Δεν υπάρχει εργασία σε εξέλιξη")
        LazyColumn(Modifier.weight(1f), contentPadding = PaddingValues(horizontal = 12.dp), verticalArrangement = Arrangement.spacedBy(6.dp)) {
            items(rows, key = { it.second.id }) { (u, t) ->
                val on = t.id in sel
                Card(Modifier.fillMaxWidth().clickable {
                    if (start) { if (on) sel.remove(t.id) else sel.add(t.id) }
                    else withChecks(t) { c -> vm.finish(t, c) }
                }) {
                    Row(Modifier.padding(10.dp), verticalAlignment = Alignment.CenterVertically) {
                        if (start) Checkbox(on, { if (it) sel.add(t.id) else sel.remove(t.id) })
                        Column(Modifier.weight(1f)) {
                            Text((if (start) (if (t.depsOpen.isEmpty()) "✅ " else "⏳ ") else "◐ ") + "${u.name} · ${t.name}",
                                fontWeight = FontWeight.Bold)
                            if (start && t.depsOpen.isNotEmpty()) Text("περιμένει: ${t.depsOpen.joinToString(", ")}", fontSize = 12.sp, color = Grey)
                            if (!start) Text("${t.progress}% · από ${shortDate(t.start)}" + if (t.checklist.any { !it.done }) " · 📋" else "",
                                fontSize = 12.sp, color = Grey)
                        }
                        if (!start) Text("✔", color = Green, fontSize = 24.sp)
                    }
                }
            }
        }
        if (start) BigButton("▶ Έναρξη (${sel.size})", Blue, Modifier.fillMaxWidth().padding(12.dp), enabled = sel.isNotEmpty()) {
            vm.startMany(rows.map { it.second }.filter { it.id in sel })
            done()
        } else BigButton("Τέλος", Navy, Modifier.fillMaxWidth().padding(12.dp)) { done() }
    }
}

// ════════════════════════════ ΔΙΑΛΟΓΟΙ ════════════════════════════
@Composable
fun StopDialog(onPick: (String) -> Unit, onDismiss: () -> Unit) {
    var other by remember { mutableStateOf("") }
    AlertDialog(
        onDismissRequest = onDismiss,
        title = { Text("⛔ Δεν δουλέψαμε σήμερα") },
        text = {
            Column(verticalArrangement = Arrangement.spacedBy(8.dp)) {
                Text("Η μέρα δεν θα μετράει στις ημέρες των εργασιών.")
                listOf("🌧 Βροχή" to Blue, "❄ Παγετός / χιόνι" to Color(0xFF8E44AD), "🎉 Αργία" to Green,
                    "🚚 Δεν ήρθαν υλικά" to Orange, "👷 Χωρίς συνεργείο" to Grey,
                    "🚫 Δεν εκτελέστηκαν εργασίες" to Navy).forEach { (t, c) ->
                    BigButton(t, c, Modifier.fillMaxWidth()) { onPick(t.substringAfter(' ')) }
                }
                OutlinedTextField(other, { other = it }, Modifier.fillMaxWidth(), label = { Text("✏️ Άλλο (γράψε την αιτία)") },
                    singleLine = true)
            }
        },
        confirmButton = { TextButton(onClick = { if (other.isNotBlank()) onPick(other.trim()) }, enabled = other.isNotBlank()) { Text("OK") } },
        dismissButton = { TextButton(onClick = onDismiss) { Text("Άκυρο") } },
    )
}

@Composable
fun ChecklistDialog(t: TaskV, onOk: (List<Boolean>) -> Unit, onDismiss: () -> Unit) {
    val st = remember(t.id) { t.checklist.map { it.done }.toMutableStateList() }
    AlertDialog(
        onDismissRequest = onDismiss,
        title = { Text("📋 Πριν κλείσει: ${t.name}") },
        text = {
            Column {
                Text("Τσεκάρετε ό,τι ελέγχθηκε. Κλείνει όταν είναι όλα ✔.")
                t.checklist.forEachIndexed { i, c ->
                    Row(Modifier.fillMaxWidth().clickable { st[i] = !st[i] }, verticalAlignment = Alignment.CenterVertically) {
                        Checkbox(st[i], { st[i] = it })
                        Text(c.text)
                    }
                }
                TextButton(onClick = { for (i in st.indices) st[i] = true }) { Text("✔ Όλα ελέγχθηκαν") }
            }
        },
        confirmButton = { Button(onClick = { onOk(st.toList()) }, enabled = st.all { it }) { Text("✔ Κλείσιμο") } },
        dismissButton = { TextButton(onClick = onDismiss) { Text("Άκυρο") } },
    )
}

// ════════════════════════════ ΡΥΘΜΙΣΕΙΣ ════════════════════════════
@Composable
fun SettingsScreen(vm: MainViewModel, openAdmin: () -> Unit = {}) {
    var dev by remember { mutableStateOf(vm.prefs.device) }
    var rem by remember { mutableStateOf(vm.prefs.reminders) }
    var confirm by remember { mutableStateOf(false) }
    Column(
        Modifier.fillMaxSize().verticalScroll(rememberScrollState()).padding(14.dp),
        verticalArrangement = Arrangement.spacedBy(12.dp),
    ) {
        Card(Modifier.fillMaxWidth()) {
            Column(Modifier.padding(12.dp), verticalArrangement = Arrangement.spacedBy(6.dp)) {
                Text("📡 Server", fontWeight = FontWeight.Bold)
                Text(vm.prefs.server)
                Text(when { vm.pinError -> "🔒 Λάθος PIN"; vm.online == true -> "🟢 Συνδεδεμένο"; else -> "📴 Εκτός σύνδεσης" })
                if (vm.pending > 0) Text("⏳ ${vm.pending} ενέργειες περιμένουν σύνδεση (στέλνονται μόνες τους)")
                OutlinedButton(onClick = { confirm = true }) { Text("🔄 Αλλαγή server") }
            }
        }
        Card(Modifier.fillMaxWidth()) {
            Column(Modifier.padding(12.dp), verticalArrangement = Arrangement.spacedBy(6.dp)) {
                var note by remember { mutableStateOf("") }
                var sending by remember { mutableStateOf(false) }
                Text("🐞 Κάτι δεν δουλεύει;", fontWeight = FontWeight.Bold)
                Text("Γράψε τι έγινε και πάτα αποστολή: φτάνει στον server μαζί με τα στοιχεία της εφαρμογής, " +
                    "για να διορθωθεί γρήγορα.", fontSize = 13.sp, color = Grey)
                OutlinedTextField(note, { note = it }, Modifier.fillMaxWidth(), label = { Text("Τι έγινε; (προαιρετικό)") })
                Button(enabled = !sending, onClick = {
                    sending = true
                    vm.sendReport(note) { ok -> sending = false; if (ok) note = "" }
                }) { Text(if (sending) "… αποστολή" else "🐞 Αποστολή αναφοράς") }
            }
        }
        if (vm.me.legacy || vm.can("users") || vm.can("server") || vm.can("plan"))
            BigButton("🛠 Διαχείριση (χρήστες · cloud · server · modules)", Navy, Modifier.fillMaxWidth()) { openAdmin() }
        if (!vm.me.legacy && vm.me.name.isNotBlank()) MyPasswordCard(vm)
        if (!vm.me.legacy) Card(Modifier.fillMaxWidth()) {
            Column(Modifier.padding(12.dp), verticalArrangement = Arrangement.spacedBy(4.dp)) {
                Text("👥 Ο ρόλος μου: ${vm.me.label}" + if (vm.me.name.isNotBlank()) " · ${vm.me.name}" else "",
                    fontWeight = FontWeight.Bold)
                listOf("diary" to "Γράφω ημερολόγιο", "diary_all" to "Διορθώνω εγγραφές άλλων",
                    "plan" to "Δομή · εργασίες", "hs" to "H&S", "reports" to "Αναφορές", "users" to "Χρήστες & προσκλήσεις")
                    .forEach { (c, t) -> Text((if (vm.can(c)) "✔ " else "— ") + t, fontSize = 13.sp) }
            }
        }
        Card(Modifier.fillMaxWidth()) {
            Column(Modifier.padding(12.dp), verticalArrangement = Arrangement.spacedBy(6.dp)) {
                val ctx = LocalContext.current
                Text("📨 Πρόσκληση συνεργάτη", fontWeight = FontWeight.Bold)
                Text("Στείλε με Viber / WhatsApp / email: εφαρμογή + αυτόματη σύνδεση (WiFi, αλλιώς Tailscale).",
                    fontSize = 13.sp, color = Grey)
                Button(onClick = {
                    val i = android.content.Intent(android.content.Intent.ACTION_SEND).setType("text/plain")
                        .putExtra(android.content.Intent.EXTRA_SUBJECT, "Πρόσκληση SiteLeader")
                        .putExtra(android.content.Intent.EXTRA_TEXT, vm.inviteText())
                    runCatching { ctx.startActivity(android.content.Intent.createChooser(i, "📨 Αποστολή πρόσκλησης")) }
                }) { Text("📨 Αποστολή πρόσκλησης") }
            }
        }
        if (vm.me.legacy || vm.can("server")) Card(Modifier.fillMaxWidth()) {
            Column(Modifier.padding(12.dp), verticalArrangement = Arrangement.spacedBy(6.dp)) {
                val ctx = LocalContext.current
                Text("🖥 Έλεγχος server", fontWeight = FontWeight.Bold)
                Text("Υγεία, έτοιμες εντολές (επανεκκίνηση, ενημέρωση, backup…) και τερματικό, στον browser. " +
                    "Θέλει τον «κωδικό ελέγχου» του server (όχι το PIN).", fontSize = 13.sp, color = Grey)
                Button(onClick = {
                    val base = (vm.activeBase ?: vm.prefs.server).trimEnd('/')
                    try {
                        ctx.startActivity(android.content.Intent(android.content.Intent.ACTION_VIEW,
                            android.net.Uri.parse("$base/admin")).addFlags(android.content.Intent.FLAG_ACTIVITY_NEW_TASK))
                    } catch (_: Exception) { }
                }) { Text("🖥 Άνοιγμα ελέγχου server") }
            }
        }
        if (!vm.me.legacy && vm.me.name.isNotBlank()) ProfileCard(vm)
        else Card(Modifier.fillMaxWidth()) {
            Column(Modifier.padding(12.dp), verticalArrangement = Arrangement.spacedBy(6.dp)) {
                Text("👷 Το όνομά σου", fontWeight = FontWeight.Bold)
                OutlinedTextField(dev, { dev = it; vm.prefs.device = it }, Modifier.fillMaxWidth(), singleLine = true,
                    label = { Text("π.χ. Γιώργος – εργοδηγός") })
                Text("Φαίνεται στο ημερολόγιο ποιος έγραψε τι.", fontSize = 12.sp, color = Grey)
            }
        }
        Card(Modifier.fillMaxWidth()) {
            Column(Modifier.padding(12.dp), verticalArrangement = Arrangement.spacedBy(6.dp)) {
                val ctx = LocalContext.current
                var tsA by remember { mutableStateOf(vm.prefs.tsAuto) }
                var tsO by remember { mutableStateOf(vm.prefs.tsOff) }
                Text("🌍 Από παντού (Tailscale)", fontWeight = FontWeight.Bold)
                Text(if (vm.viaTs) "Τώρα: μέσω Tailscale · ${vm.activeBase}" else "Τώρα: τοπικό δίκτυο", fontSize = 13.sp, color = Grey)
                Row(verticalAlignment = Alignment.CenterVertically) {
                    Switch(tsA, { tsA = it; vm.prefs.tsAuto = it }); Spacer(Modifier.width(8.dp))
                    Text("Αυτόματα: όταν ο server δεν είναι στο WiFi, ανοίγει το Tailscale και συνδέεται")
                }
                Row(verticalAlignment = Alignment.CenterVertically) {
                    Switch(tsO, { tsO = it; vm.prefs.tsOff = it }); Spacer(Modifier.width(8.dp))
                    Text("Κλείσιμο του Tailscale όταν κλείνει η εφαρμογή (μόνο αν το άνοιξε η εφαρμογή)")
                }
                if (vm.prefs.alts.any { gr.nikkpap.siteleader.data.Net.isTs(it) })
                    Text("Διευθύνσεις Tailscale: " + vm.prefs.alts.filter { gr.nikkpap.siteleader.data.Net.isTs(it) }.joinToString(", "),
                        fontSize = 12.sp, color = Grey)
                else Text("Ο server δεν έχει ακόμα Tailscale (στην πλακέτα: siteleader tailscale on).", fontSize = 12.sp, color = Grey)
                if (!gr.nikkpap.siteleader.data.Net.tsInstalled(ctx)) OutlinedButton(onClick = { vm.openTsStore() }) {
                    Text("⬇ Εγκατάσταση Tailscale")
                } else Text("ℹ Την πρώτη φορά άνοιξε το Tailscale και σύνδεσέ το μία φορά χειροκίνητα (άδεια VPN).",
                    fontSize = 12.sp, color = Grey)
            }
        }
        Card(Modifier.fillMaxWidth()) {
            Column(Modifier.padding(12.dp), verticalArrangement = Arrangement.spacedBy(6.dp)) {
                Text("🎨 Εμφάνιση", fontWeight = FontWeight.Bold)
                Row(horizontalArrangement = Arrangement.spacedBy(6.dp)) {
                    listOf("system" to "🌓 Αυτόματο", "light" to "☀ Φωτεινό", "dark" to "🌙 Σκούρο").forEach { (k, l) ->
                        if (vm.theme == k) Button(onClick = {}) { Text(l) } else OutlinedButton(onClick = { vm.setThemeMode(k) }) { Text(l) }
                    }
                }
                Row(verticalAlignment = Alignment.CenterVertically) {
                    Switch(rem, { rem = it; vm.prefs.reminders = it }); Spacer(Modifier.width(8.dp))
                    Text("🔔 Υπενθύμιση στις 16:00 αν δεν γράφτηκε τίποτα")
                }
            }
        }
        Card(Modifier.fillMaxWidth()) {
            Column(Modifier.padding(12.dp), verticalArrangement = Arrangement.spacedBy(6.dp)) {
                Text("🔄 Ενημερώσεις", fontWeight = FontWeight.Bold)
                Text("Έκδοση v${BuildConfig.VERSION_NAME}")
                val u = vm.update
                if (u != null) Button(onClick = { vm.installUpdate() }) { Text("⬇ Εγκατάσταση v${u.version}") }
                else OutlinedButton(onClick = { vm.checkUpdate(true) }) { Text("🔄 Έλεγχος για νέα έκδοση") }
            }
        }
        Text("SiteLeader · Nikolaos K. Paridis (aka nikkpap) · ALU DEV TEAM", fontSize = 12.sp, color = Grey)
    }
    if (confirm) AlertDialog(
        onDismissRequest = { confirm = false },
        title = { Text("Αλλαγή server;") },
        text = { Text("Θα αποσυνδεθείτε από ${vm.prefs.server}. " + if (vm.pending > 0) "⚠ ${vm.pending} ενέργειες δεν έχουν σταλεί ακόμα!" else "") },
        confirmButton = { TextButton(onClick = { confirm = false; vm.disconnect() }) { Text("Αποσύνδεση") } },
        dismissButton = { TextButton(onClick = { confirm = false }) { Text("Άκυρο") } },
    )
}
