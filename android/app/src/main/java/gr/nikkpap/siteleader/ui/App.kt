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
import androidx.compose.material3.ExperimentalMaterial3Api
import androidx.compose.material3.HorizontalDivider
import androidx.compose.material3.Icon
import androidx.compose.material3.IconButton
import androidx.compose.material3.LinearProgressIndicator
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.OutlinedButton
import androidx.compose.material3.OutlinedTextField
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

    fun tryConnect(u: String, p: String) {
        busy = true; status = "… δοκιμή σύνδεσης"
        scope.launch {
            val err = vm.test(u, p)
            busy = false
            if (err == null) vm.connect(u, p) else status = "✖ $err"
        }
    }

    Scaffold { pad ->
        Column(
            Modifier.padding(pad).fillMaxSize().verticalScroll(rememberScrollState()).padding(20.dp),
            verticalArrangement = Arrangement.spacedBy(14.dp),
        ) {
            Text("🏗 SiteLeader", fontSize = 30.sp, fontWeight = FontWeight.Bold, color = MaterialTheme.colorScheme.primary)
            Text("Πρόοδος εργασιών εργοταξίου από το κινητό.", style = MaterialTheme.typography.bodyLarge)
            GuideCard("Σύνδεση με τον server του έργου (πλακέτα ή υπολογιστής). Ο πιο εύκολος τρόπος: " +
                "στον υπολογιστή «📱 Κινητά» → σκανάρετε το QR.")
            BigButton("📷 Σκανάρισμα QR", Blue, Modifier.fillMaxWidth()) {
                GmsBarcodeScanning.getClient(ctx).startScan()
                    .addOnSuccessListener { b ->
                        val raw = b.rawValue ?: ""
                        if (raw.startsWith("siteleader://")) {
                            val uri = android.net.Uri.parse(raw)
                            url = uri.getQueryParameter("url") ?: ""
                            pin = uri.getQueryParameter("pin") ?: ""
                        } else url = raw
                        if (url.isNotBlank()) tryConnect(url, pin)
                    }
                    .addOnFailureListener { status = "✖ Το σκανάρισμα δεν ολοκληρώθηκε" }
            }
            BigButton(if (busy && prog > 0f) "🔍 Ψάχνω… ${(prog * 100).toInt()}%" else "🔍 Εύρεση στο WiFi αυτόματα",
                Navy, Modifier.fillMaxWidth(), enabled = !busy) {
                busy = true; found.clear(); status = "🔍 Ψάχνω στο WiFi…"
                scope.launch {
                    val r = vm.discover { d, t -> prog = if (t > 0) d.toFloat() / t else 0f }
                    busy = false; prog = 0f
                    found.addAll(r)
                    status = if (r.isEmpty()) "✖ Δεν βρέθηκε server. Είναι στο ίδιο WiFi και ανοιχτός;"
                    else "✔ Βρέθηκαν ${r.size} — πατήστε για σύνδεση"
                    if (r.size == 1) url = r[0]
                }
            }
            found.forEach { f ->
                OutlinedButton(onClick = { url = f; tryConnect(f, pin) }, Modifier.fillMaxWidth()) { Text("🔗 $f") }
            }
            HorizontalDivider()
            Text("Ή χειροκίνητα:", fontWeight = FontWeight.Bold)
            OutlinedTextField(url, { url = it }, Modifier.fillMaxWidth(), label = { Text("Διεύθυνση (π.χ. siteleader.local)") },
                singleLine = true)
            OutlinedTextField(pin, { pin = it }, Modifier.fillMaxWidth(), label = { Text("PIN (αν υπάρχει)") }, singleLine = true,
                visualTransformation = PasswordVisualTransformation(),
                keyboardOptions = KeyboardOptions(keyboardType = KeyboardType.NumberPassword))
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
    fun go(s: Scr) { stack.add(s) }
    fun back() { if (stack.size > 1) stack.removeAt(stack.size - 1) }
    BackHandler(enabled = stack.size > 1) { back() }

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
    val actions = Actions(
        next = { u -> u.currentTask?.let { t -> withChecks(t) { c -> vm.next(u.id, c) } } },
        start = { t -> vm.start(t) },
        finish = { t -> withChecks(t) { c -> vm.finish(t, c) } },
        openUnit = { go(Scr.UnitS(it.id)) },
        openTask = { go(Scr.TaskS(it.id)) },
        log = { go(Scr.LogS(it?.id)) },
        pick = { go(Scr.Pick(it)) },
        stop = { stopDlg = true },
    )

    Scaffold(
        topBar = {
            TopAppBar(
                title = { TopTitle(vm, top) },
                navigationIcon = {
                    if (stack.size > 1) IconButton(onClick = { back() }) {
                        Icon(Icons.AutoMirrored.Filled.ArrowBack, "Πίσω")
                    }
                },
                actions = {
                    SyncChip(vm)
                    IconButton(onClick = { vm.refresh() }) { Icon(Icons.Default.Refresh, "Ανανέωση") }
                    if (top !is Scr.Settings) IconButton(onClick = { go(Scr.Settings) }) { Icon(Icons.Default.Settings, "Ρυθμίσεις") }
                },
                colors = TopAppBarDefaults.topAppBarColors(containerColor = MaterialTheme.colorScheme.surface),
            )
        },
        snackbarHost = { SnackbarHost(snack) },
    ) { pad ->
        Box(Modifier.padding(pad).fillMaxSize()) {
            val p = vm.project
            when (top) {
                Scr.Home -> HomeScreen(vm, p, actions)
                is Scr.UnitS -> p?.units?.firstOrNull { it.id == top.id }?.let { UnitScreen(it, actions) } ?: Empty("Το θεμέλιο δεν βρέθηκε")
                is Scr.TaskS -> p?.task(top.id)?.let { (u, t) -> TaskScreen(vm, u, t, actions) } ?: Empty("Η εργασία δεν βρέθηκε")
                is Scr.LogS -> if (p != null) LogScreen(vm, p, top.taskId) { back() } else Empty("Χωρίς έργο")
                is Scr.Pick -> if (p != null) PickScreen(vm, p, top.start, withChecks) { back() } else Empty("Χωρίς έργο")
                Scr.Settings -> SettingsScreen(vm)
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
    val pick: (Boolean) -> Unit, val stop: () -> Unit,
)

@Composable
fun TopTitle(vm: MainViewModel, top: Scr) {
    val v = vm.view
    var open by remember { mutableStateOf(false) }
    val title = when (top) {
        is Scr.UnitS -> "🧱 " + (vm.project?.units?.firstOrNull { it.id == top.id }?.name ?: "")
        is Scr.TaskS -> vm.project?.task(top.id)?.let { "${it.first.name} · ${it.second.name}" } ?: ""
        is Scr.LogS -> "📓 Τι έγινε σήμερα"
        is Scr.Pick -> if (top.start) "▶ Τι ξεκινάει;" else "✔ Τι τελείωσε;"
        Scr.Settings -> "⚙ Ρυθμίσεις"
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
        vm.online == true -> "🟢" to Green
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
        if (vm.pinError) item(span = full) {
            GuideCard("🔒 Ο server ζητά PIN ή το PIN άλλαξε. Ρυθμίσεις → Αλλαγή server.", Color(0xFFFDECEA))
        }
        if (p == null) {
            item(span = full) {
                if (vm.loading || vm.online == null) Box(Modifier.fillMaxWidth().padding(40.dp), contentAlignment = Alignment.Center) {
                    CircularProgressIndicator()
                } else GuideCard("👋 Ο server δεν έχει ακόμα έργο. Στον υπολογιστή: SiteLeader → «🧙 Νέο έργο». " +
                    "Μετά εμφανίζεται εδώ μόνο του.")
            }
            return@LazyVerticalGrid
        }
        guideText(p)?.let { g -> item(span = full) { GuideCard(g) } }
        item(span = full) { Header(p) }
        item(span = full) {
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
        if (p.units.isNotEmpty()) item(span = full) {
            Text("🧱 Θεμέλια — πάτα για λεπτομέρειες", fontWeight = FontWeight.Bold, modifier = Modifier.padding(top = 4.dp))
        }
        items(p.units, key = { it.id }) { u -> Tile(u, a) }
        item(span = full) { TodayCard(p) }
        item(span = full) { Spacer(Modifier.height(40.dp)) }
    }
}

fun guideText(p: ProjectV): String? {
    val h = LocalTime.now().hour
    return when {
        p.units.isEmpty() -> "👋 Το έργο δεν έχει ακόμα θεμέλια/εργασίες. Στον υπολογιστή: «🧙 Νέο έργο»."
        p.done + p.progress == 0 -> "Πάτα ▶ στο θεμέλιο που ξεκινά. Το ημερολόγιο γράφεται μόνο του."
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
            Text("📋 Σήμερα", fontWeight = FontWeight.Bold)
            if (p.stopToday) Text("⛔ Ημέρα διακοπής", color = Red)
            if (p.todayLog.isEmpty() && !p.stopToday) Text("τίποτα ακόμα", color = MaterialTheme.colorScheme.onSurfaceVariant)
            p.todayLog.take(12).forEach { l ->
                Text(
                    if (l.auto) "${l.notes} — ${l.unit} · ${l.task}"
                    else "📓 ${l.unit} · ${l.task}" + (if (l.qty > 0) " — ${fmtQ(l.qty)}" else "") +
                        (if (l.notes.isNotBlank()) " — ${l.notes}" else ""),
                    fontSize = 13.sp,
                )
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

// ════════════════════════════ ΗΜΕΡΟΛΟΓΙΟ ════════════════════════════
@Composable
fun LogScreen(vm: MainViewModel, p: ProjectV, taskId: String?, done: () -> Unit) {
    val all = p.allTasks.sortedBy { when (it.second.status) { "progress" -> 0; "todo" -> 1; else -> 2 } }
    var sel by remember { mutableStateOf(all.firstOrNull { it.second.id == taskId } ?: all.firstOrNull { it.second.status == "progress" } ?: all.firstOrNull()) }
    var open by remember { mutableStateOf(false) }
    var qty by remember { mutableStateOf("") }
    var pct by remember { mutableFloatStateOf(sel?.second?.progress?.toFloat() ?: 0f) }
    var usePct by remember { mutableStateOf(false) }
    var crew by remember { mutableStateOf(p.crews.firstOrNull() ?: "") }
    var workers by remember { mutableIntStateOf(0) }
    var machines by remember { mutableStateOf("") }
    var notes by remember { mutableStateOf("") }
    var finished by remember { mutableStateOf(false) }
    val t = sel?.second
    Column(
        Modifier.fillMaxSize().verticalScroll(rememberScrollState()).padding(14.dp),
        verticalArrangement = Arrangement.spacedBy(10.dp),
    ) {
        Text("1. Ποια εργασία;", fontWeight = FontWeight.Bold)
        Box {
            OutlinedButton(onClick = { open = true }, Modifier.fillMaxWidth()) {
                Text(sel?.let { "${statusIcon(it.second.status)} ${it.first.name} · ${it.second.name}" } ?: "— διάλεξε —",
                    maxLines = 1, overflow = TextOverflow.Ellipsis)
            }
            DropdownMenu(open, { open = false }) {
                all.forEach { pr ->
                    DropdownMenuItem(text = { Text("${statusIcon(pr.second.status)} ${pr.first.name} · ${pr.second.name}") },
                        onClick = { sel = pr; open = false; pct = pr.second.progress.toFloat() })
                }
            }
        }
        if (t != null && t.qtyTotal > 0) {
            Text("2. Πόση ποσότητα σήμερα; (${fmtQ(t.qtyDone)} / ${fmtQ(t.qtyTotal)} ${t.uom})", fontWeight = FontWeight.Bold)
            OutlinedTextField(qty, { qty = it.replace(',', '.') }, Modifier.fillMaxWidth(), singleLine = true,
                label = { Text("Ποσότητα (${t.uom})") }, keyboardOptions = KeyboardOptions(keyboardType = KeyboardType.Decimal))
            val left = t.qtyTotal - t.qtyDone
            if (left > 0) TextButton(onClick = { qty = fmtQ(left) }) { Text("= όλο το υπόλοιπο (${fmtQ(left)} ${t.uom})") }
        } else if (t != null) {
            Row(verticalAlignment = Alignment.CenterVertically) {
                Switch(usePct, { usePct = it }); Spacer(Modifier.width(8.dp)); Text("2. Ενημέρωση % προόδου")
            }
            if (usePct) {
                Text("${pct.toInt()}%", fontWeight = FontWeight.Bold)
                Slider(pct, { pct = it }, valueRange = 0f..99f)
            }
        }
        Text("3. Ποιοι δούλεψαν;", fontWeight = FontWeight.Bold)
        OutlinedTextField(crew, { crew = it }, Modifier.fillMaxWidth(), singleLine = true, label = { Text("Συνεργείο") })
        if (p.crews.isNotEmpty()) LazyRow(horizontalArrangement = Arrangement.spacedBy(6.dp)) {
            items(p.crews) { c -> OutlinedButton(onClick = { crew = c }) { Text(c, maxLines = 1) } }
        }
        Row(verticalAlignment = Alignment.CenterVertically) {
            Text("Άτομα:", Modifier.weight(1f))
            OutlinedButton(onClick = { if (workers > 0) workers-- }) { Text("−", fontSize = 20.sp) }
            Text("  $workers  ", fontSize = 22.sp, fontWeight = FontWeight.Bold)
            OutlinedButton(onClick = { workers++ }) { Text("+", fontSize = 20.sp) }
        }
        OutlinedTextField(machines, { machines = it }, Modifier.fillMaxWidth(), singleLine = true, label = { Text("Μηχανήματα") })
        if (p.machines.isNotEmpty()) LazyRow(horizontalArrangement = Arrangement.spacedBy(6.dp)) {
            items(p.machines) { m ->
                OutlinedButton(onClick = { machines = if (machines.isBlank()) m else "$machines, $m" }) { Text(m, maxLines = 1) }
            }
        }
        OutlinedTextField(notes, { notes = it }, Modifier.fillMaxWidth(), label = { Text("Σημειώσεις (🎤 υπαγόρευση από το πληκτρολόγιο)") },
            minLines = 2)
        if (t != null && t.status != "done") Row(verticalAlignment = Alignment.CenterVertically) {
            Switch(finished, { finished = it }); Spacer(Modifier.width(8.dp)); Text("✔ Η εργασία τελείωσε σήμερα")
        }
        val needChecks = finished && t != null && t.checklist.any { !it.done }
        if (needChecks) GuideCard("📋 Για να κλείσει, τσεκάρετε πρώτα τη λίστα ελέγχου στην εργασία.")
        BigButton("💾 Αποθήκευση", Green, Modifier.fillMaxWidth(), enabled = t != null && !needChecks) {
            if (t == null) return@BigButton
            vm.log(t, qty.toDoubleOrNull() ?: 0.0, if (usePct) pct.toInt() else null, crew.trim(), workers,
                machines.trim(), notes.trim(), finished)
            done()
        }
        Spacer(Modifier.height(30.dp))
    }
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
                    "🚚 Δεν ήρθαν υλικά" to Orange, "👷 Χωρίς συνεργείο" to Grey).forEach { (t, c) ->
                    BigButton(t, c, Modifier.fillMaxWidth()) { onPick(t.substringAfter(' ')) }
                }
                OutlinedTextField(other, { other = it }, Modifier.fillMaxWidth(), label = { Text("Άλλο…") }, singleLine = true)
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
fun SettingsScreen(vm: MainViewModel) {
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
                Text("👷 Το όνομά σου", fontWeight = FontWeight.Bold)
                OutlinedTextField(dev, { dev = it; vm.prefs.device = it }, Modifier.fillMaxWidth(), singleLine = true,
                    label = { Text("π.χ. Γιώργος – εργοδηγός") })
                Text("Φαίνεται στο ημερολόγιο ποιος έγραψε τι.", fontSize = 12.sp, color = Grey)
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
                    Text("🔔 Υπενθύμιση στις 17:00 αν δεν γράφτηκε τίποτα")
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
