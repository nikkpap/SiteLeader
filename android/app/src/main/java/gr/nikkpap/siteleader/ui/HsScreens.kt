package gr.nikkpap.siteleader.ui

import android.app.DatePickerDialog
import androidx.activity.compose.rememberLauncherForActivityResult
import androidx.activity.result.contract.ActivityResultContracts
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.items
import androidx.compose.material3.AssistChip
import androidx.compose.material3.Card
import androidx.compose.material3.CardDefaults
import androidx.compose.material3.FilterChip
import androidx.compose.material3.OutlinedButton
import androidx.compose.material3.OutlinedTextField
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import gr.nikkpap.siteleader.data.HsItemV
import gr.nikkpap.siteleader.data.HsReqV
import gr.nikkpap.siteleader.data.ProjectV
import gr.nikkpap.siteleader.data.shortDate
import java.io.File
import java.time.LocalDate

// ════════════════════════════ 🦺 H&S ════════════════════════════
// Nikolaos K. Paridis (aka nikkpap) · ALU DEV TEAM

fun hsIcon(st: String) = when (st) {
    "ok" -> "✔"; "warn" -> "⚠"; "exp" -> "⛔"; "miss" -> "✖"; "na" -> "➖"; else -> "•"
}

fun hsColor(st: String) = when (st) {
    "ok" -> Green; "warn" -> Orange; "exp", "miss" -> Red; else -> Grey
}

fun hsKind(k: String) = when (k) { "sub" -> "🏢"; "person" -> "👷"; "machine" -> "🚜"; else -> "•" }

fun hsDays(d: Int?): String = when {
    d == null -> ""
    d < 0 -> "έληξε πριν ${-d} ημ."
    d == 0 -> "λήγει σήμερα"
    else -> "σε $d ημ."
}

@Composable
fun HsScreen(p: ProjectV, offline: () -> Unit = {}, open: (HsItemV) -> Unit) {
    var q by remember { mutableStateOf("") }
    var bad by remember { mutableStateOf(false) }
    if (p.hs.isEmpty()) {
        Column(Modifier.padding(16.dp)) {
            GuideCard("🦺 Δεν υπάρχουν ακόμα στοιχεία H&S. Τα βάζει ο H&S Engineer / Site Manager στο PC (καρτέλα «🦺 H&S»).")
        }
        return
    }
    val list = p.hs.filter { (!bad || it.state in setOf("warn", "exp", "miss")) &&
        (q.isBlank() || it.name.contains(q, true) || it.sub.contains(q, true) || it.info.contains(q, true)) }
    val subs = list.filter { it.kind == "sub" }
    val rest = list.filter { it.kind != "sub" }
    val ordered = buildList {
        subs.forEach { s -> add(s); addAll(rest.filter { it.sub == s.name }) }
        addAll(rest.filter { r -> subs.none { it.name == r.sub } })
    }
    LazyColumn(Modifier.fillMaxSize().padding(horizontal = 12.dp), verticalArrangement = Arrangement.spacedBy(8.dp)) {
        item {
            Column(Modifier.padding(top = 10.dp), verticalArrangement = Arrangement.spacedBy(6.dp)) {
                val nb = p.hs.count { it.state in setOf("warn", "exp", "miss") }
                Text("🦺 H&S · ${p.hs.size} στοιχεία" + if (nb > 0) " · ⚠ $nb με εκκρεμότητες" else " · ✔ όλα εντάξει",
                    fontWeight = FontWeight.Bold, fontSize = 17.sp)
                OutlinedTextField(q, { q = it }, Modifier.fillMaxWidth(), singleLine = true,
                    label = { Text("🔍 Αναζήτηση (όνομα, υπεργολάβος, πινακίδα…)") })
                Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                    FilterChip(bad, { bad = !bad }, label = { Text("⚠ Μόνο εκκρεμότητες") })
                    AssistChip(onClick = offline, label = { Text("⬇ Αρχεία για offline") })
                }
            }
        }
        items(ordered, key = { it.id }) { it ->
            Card(Modifier.fillMaxWidth().padding(start = if (it.kind == "sub") 0.dp else 16.dp).clickable { open(it) },
                colors = CardDefaults.cardColors(containerColor = if (it.kind == "sub") Color(0x142E86DE) else Color(0x08000000))) {
                Row(Modifier.padding(12.dp), horizontalArrangement = Arrangement.spacedBy(10.dp)) {
                    Text(hsIcon(it.state), color = hsColor(it.state), fontSize = 22.sp, fontWeight = FontWeight.Bold)
                    Column(Modifier.weight(1f)) {
                        Text("${hsKind(it.kind)} ${it.name}", fontWeight = FontWeight.Bold, fontSize = 16.sp)
                        if (it.info.isNotBlank()) Text(it.info, fontSize = 13.sp, color = Grey)
                        if (it.next.isNotBlank()) Text("⏰ ${it.next}", fontSize = 13.sp, color = hsColor(it.state))
                        if (it.bad > 0) Text("${it.bad} εκκρεμότητες", fontSize = 13.sp, color = Red)
                    }
                }
            }
        }
        item { Text(" ") }
    }
}

@Composable
fun HsItemScreen(vm: MainViewModel, p: ProjectV, it: HsItemV) {
    val ctx = LocalContext.current
    val canEdit = vm.can("hs")
    var camFor by remember { mutableStateOf<Pair<HsReqV, File>?>(null) }
    val cam = rememberLauncherForActivityResult(ActivityResultContracts.TakePicture()) { ok ->
        val c = camFor
        if (ok && c != null) vm.hsPhoto(p.id, it.id, c.first.name, c.second)
        camFor = null
    }
    LazyColumn(Modifier.fillMaxSize().padding(horizontal = 12.dp), verticalArrangement = Arrangement.spacedBy(8.dp)) {
        item {
            Column(Modifier.padding(top = 10.dp)) {
                Text("${hsKind(it.kind)} ${it.name}", fontWeight = FontWeight.Bold, fontSize = 21.sp)
                if (it.sub.isNotBlank() && it.kind != "sub") Text("🏢 ${it.sub}", color = Grey)
                if (it.info.isNotBlank()) Text(it.info, color = Grey)
                Text("${hsIcon(it.state)} " + when (it.state) {
                    "ok" -> "Όλα εντάξει"; "warn" -> "Λήγει κάτι σύντομα"; "exp" -> "Κάτι έληξε"; "miss" -> "Λείπουν έγγραφα"; else -> ""
                }, color = hsColor(it.state), fontWeight = FontWeight.Bold)
                if (!canEdit) Text("👁 Προβολή (αλλαγές κάνει ο H&S Engineer / Site Manager)", fontSize = 12.sp, color = Grey)
            }
        }
        items(it.reqs, key = { r -> r.name }) { r ->
            Card(Modifier.fillMaxWidth()) {
                Column(Modifier.padding(12.dp), verticalArrangement = Arrangement.spacedBy(6.dp)) {
                    Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                        Text(hsIcon(r.state), color = hsColor(r.state), fontSize = 18.sp, fontWeight = FontWeight.Bold)
                        Column(Modifier.weight(1f)) {
                            Text(r.name, fontWeight = FontWeight.Bold)
                            if (r.hint.isNotBlank()) Text(r.hint, fontSize = 12.sp, color = Grey)
                            if (r.exp) Text(if (r.expiry.isBlank()) "📅 χωρίς ημερομηνία λήξης" else
                                "📅 λήξη ${shortDate(r.expiry)} · ${hsDays(r.days)}", fontSize = 13.sp, color = hsColor(r.state))
                            if (r.notes.isNotBlank()) Text("📝 ${r.notes}", fontSize = 13.sp)
                        }
                    }
                    if (r.files.isNotEmpty()) Row(horizontalArrangement = Arrangement.spacedBy(6.dp)) {
                        r.files.take(4).forEachIndexed { i, f ->
                            val ext = f.substringAfterLast('.', "").lowercase()
                            AssistChip(onClick = { vm.openFile(f) },
                                label = { Text((if (ext == "pdf") "📄 PDF" else if (ext in setOf("jpg", "jpeg", "png", "webp", "heic")) "🖼 Φωτο" else "📎 Αρχείο") + " ${i + 1}") })
                        }
                        if (r.files.size > 4) Text("+${r.files.size - 4}", color = Grey)
                    }
                    if (canEdit) Row(horizontalArrangement = Arrangement.spacedBy(6.dp)) {
                        OutlinedButton(onClick = {
                            val (f, uri) = vm.cameraFile(); camFor = r to f; cam.launch(uri)
                        }) { Text("📷 Έγγραφο") }
                        if (r.exp) OutlinedButton(onClick = {
                            val d = runCatching { LocalDate.parse(r.expiry) }.getOrNull() ?: LocalDate.now().plusYears(1)
                            DatePickerDialog(ctx, { _, y, m, dd ->
                                vm.hsSet(p.id, it.id, r.name, expiry = LocalDate.of(y, m + 1, dd).toString())
                            }, d.year, d.monthValue - 1, d.dayOfMonth).show()
                        }) { Text("📅 Λήξη") }
                        if (r.state == "miss" && !r.exp) OutlinedButton(onClick = { vm.hsSet(p.id, it.id, r.name, ok = true) }) {
                            Text("✔ Εντάξει")
                        }
                    }
                }
            }
        }
        item { Text(" ") }
    }
}
