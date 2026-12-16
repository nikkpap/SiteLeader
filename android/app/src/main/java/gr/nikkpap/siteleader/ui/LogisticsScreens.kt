package gr.nikkpap.siteleader.ui

import android.content.Context
import androidx.activity.compose.rememberLauncherForActivityResult
import androidx.activity.result.contract.ActivityResultContracts
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.items
import androidx.compose.foundation.text.KeyboardOptions
import androidx.compose.material3.AlertDialog
import androidx.compose.material3.AssistChip
import androidx.compose.material3.Card
import androidx.compose.material3.CardDefaults
import androidx.compose.material3.FilterChip
import androidx.compose.material3.OutlinedButton
import androidx.compose.material3.OutlinedTextField
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateListOf
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.input.KeyboardType
import androidx.compose.ui.text.style.TextOverflow
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import com.google.mlkit.vision.codescanner.GmsBarcodeScanning
import gr.nikkpap.siteleader.data.LgItemV
import gr.nikkpap.siteleader.data.LgMoveV
import gr.nikkpap.siteleader.data.ProjectV
import gr.nikkpap.siteleader.data.shortDate
import org.json.JSONObject
import java.io.File

// ════════════════════════════ 📦 LOGISTICS (In-Out) ════════════════════════════
// Nikolaos K. Paridis (aka nikkpap) · ALU DEV TEAM

val Purple = Color(0xFF8E44AD)

fun lgKind(k: String) = when (k) { "tool" -> "🔧"; "vehicle" -> "🚚"; else -> "🧱" }

fun lgNum(d: Double): String = if (d == Math.floor(d) && kotlin.math.abs(d) < 1e12) d.toLong().toString()
    else "%.2f".format(d).trimEnd('0').trimEnd('.', ',')

fun lgColor(t: String) = when (t) {
    "in" -> Green; "out" -> Red; "checkout" -> Orange; "return" -> Blue; else -> Purple
}

/** 📷 Σκανάρισμα barcode / QR με την κάμερα (Google code scanner – χωρίς άδεια κάμερας). */
fun lgScan(ctx: Context, onFail: (String) -> Unit = {}, onOk: (String) -> Unit) {
    GmsBarcodeScanning.getClient(ctx).startScan()
        .addOnSuccessListener { b -> (b.rawValue ?: "").trim().takeIf { it.isNotBlank() }?.let(onOk) }
        .addOnFailureListener { onFail("✖ Το σκανάρισμα δεν ολοκληρώθηκε") }
}

/** Τι κάνω με ένα είδος που σκάναρα: η πιο πιθανή κίνηση πρώτη. */
fun lgSuggest(it: LgItemV, inside: Boolean): List<String> = when (it.kind) {
    "tool" -> if (it.holders.isNotEmpty()) listOf("return", "checkout", "in", "out") else listOf("checkout", "in", "return", "out")
    "vehicle" -> if (inside) listOf("gate_out", "gate_in") else listOf("gate_in", "gate_out")
    else -> listOf("in", "out")
}

@Composable
fun LogisticsScreen(vm: MainViewModel, p: ProjectV, move: (type: String, item: String?, code: String?) -> Unit) {
    val ctx = LocalContext.current
    val lg = p.lg
    val canEdit = vm.can("diary")
    var q by remember { mutableStateOf("") }
    var tab by remember { mutableStateOf(0) }
    var scanned by remember { mutableStateOf<LgItemV?>(null) }
    var unknown by remember { mutableStateOf<String?>(null) }
    val today = java.time.LocalDate.now().toString()

    fun onScan(raw: String) {
        val it = lg.find(raw)
        if (it != null) scanned = it else unknown = raw
    }

    LazyColumn(Modifier.fillMaxSize().padding(horizontal = 12.dp), verticalArrangement = Arrangement.spacedBy(8.dp)) {
        item {
            Column(Modifier.padding(top = 10.dp), verticalArrangement = Arrangement.spacedBy(8.dp)) {
                val inToday = lg.recent.count { it.type == "in" && it.date == today }
                val held = lg.items.sumOf { it.holders.size }
                val low = lg.items.filter { it.low }
                Text(buildString {
                    append("📥 Σήμερα: $inToday παραλαβές")
                    if (held > 0) append(" · 🔧 $held χρεωμένα")
                    if (lg.gate.isNotEmpty()) append(" · 🚚 μέσα: " + lg.gate.joinToString(", ") { it.plate })
                }, fontWeight = FontWeight.Bold, fontSize = 15.sp)
                if (low.isNotEmpty()) GuideCard("⚠ Χαμηλό απόθεμα: " + low.take(5).joinToString(" · ") {
                    "${it.name} (${lgNum(it.stock)} ${it.unit})"
                }, Color(0xFFFDEBD0))
                if (canEdit) {
                    BigButton("📷 Σκανάρισμα barcode / QR", Navy, Modifier.fillMaxWidth()) {
                        lgScan(ctx, { vm.message = MainViewModel.UiMsg(it) }) { onScan(it) }
                    }
                    Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                        BigButton("📥 Παραλαβή", Green, Modifier.weight(1f)) { move("in", null, null) }
                        BigButton("📤 Ανάλωση", Red, Modifier.weight(1f)) { move("out", null, null) }
                    }
                    Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                        BigButton("🔧 Χρέωση", Orange, Modifier.weight(1f)) { move("checkout", null, null) }
                        BigButton("↩ Επιστροφή", Blue, Modifier.weight(1f)) { move("return", null, null) }
                    }
                    Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                        BigButton("🚚 Πύλη μέσα", Purple, Modifier.weight(1f)) { move("gate_in", null, null) }
                        BigButton("🚚 Πύλη έξω", Purple, Modifier.weight(1f)) { move("gate_out", null, null) }
                    }
                } else Text("👁 Προβολή (κινήσεις καταχωρούν όσοι γράφουν στο ημερολόγιο)", fontSize = 12.sp, color = Grey)
                OutlinedTextField(q, { q = it }, Modifier.fillMaxWidth(), singleLine = true,
                    label = { Text("🔍 Αναζήτηση (είδος, κωδικός, άτομο, δελτίο…)") })
                Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                    FilterChip(tab == 0, { tab = 0 }, label = { Text("📦 Απόθεμα (${lg.items.size})") })
                    FilterChip(tab == 1, { tab = 1 }, label = { Text("🔁 Κινήσεις") })
                }
            }
        }
        if (tab == 0) {
            val list = lg.items.filter {
                q.isBlank() || it.name.contains(q, true) || it.code.contains(q, true) || it.sub.contains(q, true) ||
                    it.holders.any { h -> h.who.contains(q, true) }
            }.sortedWith(compareBy({ !it.low }, { it.holders.isEmpty() }, { it.name.lowercase() }))
            if (list.isEmpty()) item {
                GuideCard(if (lg.items.isEmpty()) "📦 Δεν υπάρχουν ακόμα είδη. Πάτα «📥 Παραλαβή» ή σκάναρε ένα barcode – " +
                    "το είδος φτιάχνεται μόνο του. Στο PC τυπώνεις και ετικέτες QR (καρτέλα «📦 Logistics»)." else "Τίποτα δεν βρέθηκε.")
            }
            items(list, key = { it.id }) { it ->
                Card(Modifier.fillMaxWidth().clickable(enabled = canEdit) { scanned = it },
                    colors = CardDefaults.cardColors(containerColor = if (it.low) Color(0x18E74C3C) else Color(0x08000000))) {
                    Row(Modifier.padding(12.dp), horizontalArrangement = Arrangement.spacedBy(10.dp), verticalAlignment = Alignment.CenterVertically) {
                        Text(lgKind(it.kind), fontSize = 22.sp)
                        Column(Modifier.weight(1f)) {
                            Text(it.name, fontWeight = FontWeight.Bold, fontSize = 16.sp, maxLines = 2, overflow = TextOverflow.Ellipsis)
                            val sub = listOf(it.code, it.sub).filter { s -> s.isNotBlank() }.joinToString(" · ")
                            if (sub.isNotBlank()) Text(sub, fontSize = 12.sp, color = Grey)
                            it.holders.forEach { h -> Text("🔧 ${h.who} · ${shortDate(h.date)}" + if (h.qty != 1.0) " · ${lgNum(h.qty)}" else "",
                                fontSize = 13.sp, color = Orange) }
                        }
                        if (it.kind != "vehicle") Column(horizontalAlignment = Alignment.End) {
                            Text(lgNum(it.stock), fontWeight = FontWeight.ExtraBold, fontSize = 18.sp, color = if (it.low) Red else Color.Unspecified)
                            Text(it.unit, fontSize = 12.sp, color = Grey)
                        }
                    }
                }
            }
        } else {
            val list = lg.recent.filter {
                q.isBlank() || it.item.contains(q, true) || it.who.contains(q, true) || it.doc.contains(q, true) ||
                    it.sub.contains(q, true) || it.plate.contains(q, true)
            }
            if (list.isEmpty()) item { GuideCard("Δεν υπάρχουν κινήσεις.") }
            items(list, key = { it.id }) { MoveCard(it) }
        }
        item { Spacer(Modifier.height(20.dp)) }
    }

    scanned?.let { it ->
        val inside = lg.gate.any { g -> g.plate.replace(" ", "").equals(it.name.replace(" ", ""), true) }
        AlertDialog(onDismissRequest = { scanned = null },
            title = { Text("${lgKind(it.kind)} ${it.name}") },
            text = {
                Column(verticalArrangement = Arrangement.spacedBy(6.dp)) {
                    if (it.kind != "vehicle") Text("Απόθεμα: ${lgNum(it.stock)} ${it.unit}", fontWeight = FontWeight.Bold,
                        color = if (it.low) Red else Color.Unspecified)
                    it.holders.forEach { h -> Text("🔧 Στον/στην ${h.who} από ${shortDate(h.date)}", color = Orange) }
                    if (it.code.isNotBlank()) Text("Κωδικός: ${it.code}", fontSize = 12.sp, color = Grey)
                    Spacer(Modifier.height(4.dp))
                    lgSuggest(it, inside).forEachIndexed { i, t ->
                        val lbl = MainViewModel.LG_LABELS[t] ?: t
                        if (i == 0) BigButton(lbl, lgColor(t), Modifier.fillMaxWidth()) { scanned = null; move(t, it.id, null) }
                        else OutlinedButton(onClick = { scanned = null; move(t, it.id, null) }, Modifier.fillMaxWidth()) { Text(lbl) }
                    }
                }
            },
            confirmButton = { TextButton(onClick = { scanned = null }) { Text("Κλείσιμο") } })
    }
    unknown?.let { code ->
        AlertDialog(onDismissRequest = { unknown = null },
            title = { Text("❓ Άγνωστος κωδικός") },
            text = {
                Column(verticalArrangement = Arrangement.spacedBy(8.dp)) {
                    Text(code, fontWeight = FontWeight.Bold, maxLines = 3, overflow = TextOverflow.Ellipsis)
                    Text("Δεν υπάρχει είδος με αυτόν τον κωδικό. Τι είναι;", color = Grey)
                    BigButton("📥 Παραλαβή νέου είδους", Green, Modifier.fillMaxWidth()) { unknown = null; move("in", null, code) }
                    OutlinedButton(onClick = { unknown = null; move("checkout", null, code) }, Modifier.fillMaxWidth()) {
                        Text("🔧 Νέο εργαλείο → χρέωση")
                    }
                    OutlinedButton(onClick = { unknown = null; move("gate_in", null, code) }, Modifier.fillMaxWidth()) {
                        Text("🚚 Δελτίο αποστολής στην πύλη")
                    }
                }
            },
            confirmButton = { TextButton(onClick = { unknown = null }) { Text("Ακύρωση") } })
    }
}

@Composable
fun MoveCard(m: LgMoveV) {
    Card(Modifier.fillMaxWidth(), colors = CardDefaults.cardColors(containerColor = Color(0x08000000))) {
        Row(Modifier.padding(12.dp), horizontalArrangement = Arrangement.spacedBy(10.dp)) {
            Column(Modifier.weight(1f)) {
                Text(m.label, color = lgColor(m.type), fontWeight = FontWeight.Bold, fontSize = 14.sp)
                Text(m.item + if (m.type !in setOf("gate_in", "gate_out")) " · ${lgNum(m.qty)}" else "",
                    fontWeight = FontWeight.Bold, fontSize = 15.sp)
                val det = listOf(m.who.takeIf { it.isNotBlank() }?.let { "👷 $it" }, m.sub.takeIf { it.isNotBlank() },
                    m.doc.takeIf { it.isNotBlank() }?.let { "📄 $it" },
                    m.plate.takeIf { it.isNotBlank() && it != m.item }?.let { "🚚 $it" },
                    if (m.photos > 0) "📷 ${m.photos}" else null).filterNotNull()
                if (det.isNotEmpty()) Text(det.joinToString(" · "), fontSize = 13.sp, color = Grey)
            }
            Column(horizontalAlignment = Alignment.End) {
                Text(shortDate(m.date), fontSize = 13.sp)
                Text(m.time, fontSize = 12.sp, color = Grey)
                if (m.pending) Text("⏳", fontSize = 12.sp)
            }
        }
    }
}

/** 📥📤🔧🚚 Νέα κίνηση: είδος (λίστα / σκανάρισμα / νέο), ποσότητα, άτομο, δελτίο (και QR του), πινακίδα, φωτογραφίες. */
@Composable
fun LgMoveScreen(vm: MainViewModel, p: ProjectV, type0: String, item0: String?, code0: String?, close: () -> Unit) {
    val ctx = LocalContext.current
    val lg = p.lg
    var type by remember { mutableStateOf(type0) }
    var item by remember { mutableStateOf(item0?.let { id -> lg.items.firstOrNull { it.id == id } }) }
    var q by remember { mutableStateOf("") }
    var isNew by remember { mutableStateOf(code0 != null && type0 != "gate_in") }
    var newName by remember { mutableStateOf("") }
    var newCode by remember { mutableStateOf(if (type0 != "gate_in") code0 ?: "" else "") }
    var newUnit by remember { mutableStateOf(if (type0 == "checkout") "τεμ." else "") }
    var newKind by remember { mutableStateOf(if (type0 == "checkout" || type0 == "return") "tool" else "material") }
    var qty by remember { mutableStateOf(if (type0 == "checkout" || type0 == "return") "1" else "") }
    var who by remember { mutableStateOf("") }
    var sub by remember { mutableStateOf("") }
    var doc by remember { mutableStateOf(if (type0 == "gate_in" && code0 != null && code0.length <= 60) code0 else "") }
    var plate by remember { mutableStateOf("") }
    var notes by remember { mutableStateOf(if (type0 == "gate_in" && code0 != null && code0.length > 60) "QR δελτίου: $code0" else "") }
    var err by remember { mutableStateOf("") }
    var busy by remember { mutableStateOf(false) }
    val photos = remember { mutableStateListOf<File>() }
    var camFile by remember { mutableStateOf<File?>(null) }
    val cam = rememberLauncherForActivityResult(ActivityResultContracts.TakePicture()) { ok ->
        val f = camFile
        if (ok && f != null && f.exists() && f.length() > 0) photos.add(f)
        camFile = null
    }
    val gate = type in setOf("gate_in", "gate_out")
    val tools = type in setOf("checkout", "return")
    val unit = item?.unit ?: newUnit

    fun scanItem() = lgScan(ctx, { err = it }) { raw ->
        val f = lg.find(raw)
        if (f != null) { item = f; isNew = false; err = "" } else { isNew = true; newCode = raw; item = null; err = "" }
    }

    LazyColumn(Modifier.fillMaxSize().padding(horizontal = 12.dp), verticalArrangement = Arrangement.spacedBy(10.dp)) {
        item {
            Column(Modifier.padding(top = 10.dp), verticalArrangement = Arrangement.spacedBy(6.dp)) {
                Row(horizontalArrangement = Arrangement.spacedBy(6.dp)) {
                    listOf("in", "out", "checkout").forEach { t ->
                        FilterChip(type == t, { type = t }, label = { Text(MainViewModel.LG_LABELS[t] ?: t, fontSize = 13.sp) })
                    }
                }
                Row(horizontalArrangement = Arrangement.spacedBy(6.dp)) {
                    listOf("return", "gate_in", "gate_out").forEach { t ->
                        FilterChip(type == t, { type = t }, label = { Text(MainViewModel.LG_LABELS[t] ?: t, fontSize = 13.sp) })
                    }
                }
            }
        }
        // ── είδος
        item {
            Card(Modifier.fillMaxWidth()) {
                Column(Modifier.padding(12.dp), verticalArrangement = Arrangement.spacedBy(8.dp)) {
                    Text(if (gate) "🚚 Όχημα / φορτίο (προαιρετικό)" else "📦 Είδος", fontWeight = FontWeight.Bold)
                    val sel = item
                    if (sel != null) {
                        Row(verticalAlignment = Alignment.CenterVertically) {
                            Column(Modifier.weight(1f)) {
                                Text("${lgKind(sel.kind)} ${sel.name}", fontWeight = FontWeight.Bold, fontSize = 16.sp)
                                if (sel.kind != "vehicle") Text("Απόθεμα ${lgNum(sel.stock)} ${sel.unit}" +
                                    if (sel.holders.isNotEmpty()) " · 🔧 " + sel.holders.joinToString(", ") { it.who } else "",
                                    fontSize = 13.sp, color = Grey)
                            }
                            TextButton(onClick = { item = null }) { Text("✖ Αλλαγή") }
                        }
                    } else if (isNew) {
                        OutlinedTextField(newName, { newName = it }, Modifier.fillMaxWidth(), singleLine = true,
                            label = { Text("Όνομα νέου είδους *") })
                        Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                            OutlinedTextField(newUnit, { newUnit = it }, Modifier.weight(1f), singleLine = true,
                                label = { Text("Μονάδα (τεμ., σακ., m…)") })
                            OutlinedTextField(newCode, { newCode = it }, Modifier.weight(1f), singleLine = true,
                                label = { Text("Κωδικός / barcode") })
                        }
                        Row(horizontalArrangement = Arrangement.spacedBy(6.dp)) {
                            listOf("material" to "🧱 Υλικό", "tool" to "🔧 Εργαλείο", "vehicle" to "🚚 Όχημα").forEach { (k, l) ->
                                FilterChip(newKind == k, { newKind = k }, label = { Text(l, fontSize = 13.sp) })
                            }
                        }
                        TextButton(onClick = { isNew = false }) { Text("↩ Επιλογή υπάρχοντος είδους") }
                    } else {
                        Row(horizontalArrangement = Arrangement.spacedBy(8.dp), verticalAlignment = Alignment.CenterVertically) {
                            OutlinedTextField(q, { q = it }, Modifier.weight(1f), singleLine = true, label = { Text("🔍 Γράψε όνομα ή κωδικό") })
                            OutlinedButton(onClick = { scanItem() }) { Text("📷") }
                        }
                        val pref = when { tools -> "tool"; gate -> "vehicle"; else -> null }
                        val matches = lg.items.filter { q.isBlank() || it.name.contains(q, true) || it.code.contains(q, true) }
                            .sortedWith(compareBy({ pref != null && it.kind != pref }, { it.name.lowercase() })).take(8)
                        matches.forEach { m ->
                            Text("${lgKind(m.kind)} ${m.name}" + if (m.kind != "vehicle") "  ·  ${lgNum(m.stock)} ${m.unit}" else "",
                                Modifier.fillMaxWidth().clickable { item = m; q = "" }.padding(vertical = 8.dp), fontSize = 15.sp)
                        }
                        OutlinedButton(onClick = {
                            isNew = true; newName = q
                            newKind = if (tools) "tool" else if (gate) "vehicle" else "material"
                            if (tools && newUnit.isBlank()) newUnit = "τεμ."
                        }, Modifier.fillMaxWidth()) { Text("➕ Νέο είδος" + if (q.isNotBlank()) " «$q»" else "") }
                    }
                }
            }
        }
        // ── στοιχεία κίνησης
        item {
            Column(verticalArrangement = Arrangement.spacedBy(8.dp)) {
                if (!gate) OutlinedTextField(qty, { qty = it }, Modifier.fillMaxWidth(), singleLine = true,
                    label = { Text("Ποσότητα" + if (unit.isNotBlank()) " ($unit)" else "") },
                    keyboardOptions = KeyboardOptions(keyboardType = KeyboardType.Decimal))
                if (tools || type == "out") {
                    OutlinedTextField(who, { who = it }, Modifier.fillMaxWidth(), singleLine = true,
                        label = { Text(if (type == "checkout") "Σε ποιον; *" else "Άτομο / συνεργείο") })
                    val names = (item?.holders?.map { it.who } ?: emptyList()) + p.crews + p.subs.map { it.name }
                    val sugg = names.distinct().filter { it.isNotBlank() && (who.isBlank() || it.contains(who, true)) && it != who }.take(6)
                    if (sugg.isNotEmpty()) Row(horizontalArrangement = Arrangement.spacedBy(6.dp)) {
                        sugg.take(3).forEach { n -> AssistChip(onClick = { who = n }, label = { Text(n, maxLines = 1) }) }
                    }
                }
                if (gate) OutlinedTextField(plate, { plate = it.uppercase() }, Modifier.fillMaxWidth(), singleLine = true,
                    label = { Text("Πινακίδα" + if (item == null) " *" else "") })
                if (!tools) {
                    OutlinedTextField(sub, { sub = it }, Modifier.fillMaxWidth(), singleLine = true,
                        label = { Text("Προμηθευτής / μεταφορέας") })
                    val sg = lg.subs.filter { it.isNotBlank() && (sub.isBlank() || it.contains(sub, true)) && it != sub }.take(3)
                    if (sg.isNotEmpty()) Row(horizontalArrangement = Arrangement.spacedBy(6.dp)) {
                        sg.forEach { n -> AssistChip(onClick = { sub = n }, label = { Text(n, maxLines = 1) }) }
                    }
                    Row(horizontalArrangement = Arrangement.spacedBy(8.dp), verticalAlignment = Alignment.CenterVertically) {
                        OutlinedTextField(doc, { doc = it }, Modifier.weight(1f), singleLine = true, label = { Text("📄 Αρ. δελτίου αποστολής") })
                        OutlinedButton(onClick = {
                            lgScan(ctx, { err = it }) { raw ->
                                if (raw.length <= 60) doc = raw else notes = (notes + " QR δελτίου: $raw").trim()
                            }
                        }) { Text("📷 QR") }
                    }
                }
                OutlinedTextField(notes, { notes = it }, Modifier.fillMaxWidth(), label = { Text("Σημειώσεις") }, maxLines = 3)
                Row(horizontalArrangement = Arrangement.spacedBy(8.dp), verticalAlignment = Alignment.CenterVertically) {
                    OutlinedButton(onClick = {
                        val (f, uri) = vm.cameraFile(); camFile = f; cam.launch(uri)
                    }) { Text(if (gate) "📷 Πινακίδα / φορτίο" else "📷 Φωτογραφία δελτίου") }
                    if (photos.isNotEmpty()) {
                        Text("📷 ${photos.size}", fontWeight = FontWeight.Bold)
                        TextButton(onClick = { photos.removeAt(photos.size - 1) }) { Text("↶") }
                    }
                }
                if (type == "in") Text("📓 Η παραλαβή μπαίνει μόνη της στο ημερολόγιο («🚚 Παραλαβές υλικών»).", fontSize = 12.sp, color = Grey)
                if (err.isNotBlank()) Text(err, color = Red, fontWeight = FontWeight.Bold)
                BigButton(if (busy) "⏳ Αποθήκευση…" else "✔ Καταχώριση", lgColor(type), Modifier.fillMaxWidth(), enabled = !busy) {
                    val sel = item
                    val nq = qty.replace(',', '.').toDoubleOrNull()
                    err = when {
                        sel == null && !isNew && !gate -> "Διάλεξε, σκάναρε ή φτιάξε είδος"
                        sel == null && isNew && newName.isBlank() && !gate -> "Γράψε όνομα για το νέο είδος"
                        !gate && (nq == null || nq <= 0) -> "Γράψε ποσότητα"
                        type == "checkout" && who.isBlank() -> "Σε ποιον χρεώνεται;"
                        gate && sel == null && !(isNew && newName.isNotBlank()) && plate.isBlank() -> "Γράψε πινακίδα"
                        else -> ""
                    }
                    if (err.isNotBlank()) return@BigButton
                    val ni = if (sel == null && isNew && newName.isNotBlank()) JSONObject().put("name", newName.trim())
                        .put("unit", newUnit.trim()).put("code", newCode.trim()).put("kind", newKind) else null
                    busy = true
                    vm.lgMove(p.id, type, sel?.id, ni, if (gate) "" else qty, who, sub, doc, plate, notes, photos.toList()) { close() }
                }
                Spacer(Modifier.height(24.dp))
            }
        }
    }
}
