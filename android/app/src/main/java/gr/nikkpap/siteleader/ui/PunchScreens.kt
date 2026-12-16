package gr.nikkpap.siteleader.ui

import android.graphics.Bitmap
import android.graphics.BitmapFactory
import androidx.activity.compose.rememberLauncherForActivityResult
import androidx.activity.result.contract.ActivityResultContracts
import androidx.compose.foundation.Canvas
import androidx.compose.foundation.Image
import androidx.compose.foundation.clickable
import androidx.compose.foundation.gestures.detectTapGestures
import androidx.compose.foundation.gestures.detectTransformGestures
import androidx.compose.foundation.horizontalScroll
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.items
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material3.Card
import androidx.compose.material3.CardDefaults
import androidx.compose.material3.CircularProgressIndicator
import androidx.compose.material3.FilterChip
import androidx.compose.material3.OutlinedButton
import androidx.compose.material3.OutlinedTextField
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableFloatStateOf
import androidx.compose.runtime.mutableStateListOf
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.geometry.Offset
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.asImageBitmap
import androidx.compose.ui.graphics.drawscope.Stroke
import androidx.compose.ui.graphics.drawscope.withTransform
import androidx.compose.ui.graphics.nativeCanvas
import androidx.compose.ui.input.pointer.pointerInput
import androidx.compose.ui.layout.ContentScale
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.style.TextOverflow
import androidx.compose.ui.unit.IntSize
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import gr.nikkpap.siteleader.data.PlanV
import gr.nikkpap.siteleader.data.ProjectV
import gr.nikkpap.siteleader.data.PunchV
import gr.nikkpap.siteleader.data.shortDate
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.withContext
import org.json.JSONObject
import java.io.File
import java.time.LocalDate

// ════════════════════════════ 📌 ΕΚΚΡΕΜΟΤΗΤΕΣ (punch list) ════════════════════════════
// Nikolaos K. Paridis (aka nikkpap) · ALU DEV TEAM

val PUNCH_LABEL = mapOf("open" to "🔴 Ανοιχτή", "done" to "🟠 Έγινε – για έλεγχο", "ok" to "🟢 Κλειστή")
fun punchColor(st: String) = when (st) { "done" -> Orange; "ok" -> Green; else -> Red }

data class PlanMark(val id: String, val x: Float, val y: Float, val color: Color, val label: String, val big: Boolean = false)

/** Bitmap κάτοψης (cache στο κινητό, σμίκρυνση για μνήμη). */
@Composable
fun rememberPlanBitmap(vm: MainViewModel, plan: PlanV): Pair<Bitmap?, Boolean> {
    var bmp by remember(plan.image) { mutableStateOf<Bitmap?>(null) }
    var err by remember(plan.image) { mutableStateOf(false) }
    LaunchedEffect(plan.image) {
        val bytes = withContext(Dispatchers.IO) { vm.fileBytes(plan.image) }
        if (bytes == null) err = true
        else bmp = withContext(Dispatchers.Default) {
            val o = BitmapFactory.Options().apply { inJustDecodeBounds = true }
            BitmapFactory.decodeByteArray(bytes, 0, bytes.size, o)
            var s = 1
            while (o.outWidth / (s * 2) >= 2600 || o.outHeight / (s * 2) >= 2600) s *= 2
            BitmapFactory.decodeByteArray(bytes, 0, bytes.size, BitmapFactory.Options().apply { inSampleSize = s })
        }
    }
    return bmp to err
}

/** 🗺 Κάτοψη με σημάδια· πάτημα → (x, y σε 0..1, id σημαδιού αν πατήθηκε). Δύο δάχτυλα = zoom. */
@Composable
fun PlanMarks(vm: MainViewModel, plan: PlanV, marks: List<PlanMark>, modifier: Modifier = Modifier,
              onTap: (Float, Float, String?) -> Unit) {
    val (b, err) = rememberPlanBitmap(vm, plan)
    var scale by remember { mutableFloatStateOf(1f) }
    var offset by remember { mutableStateOf(Offset.Zero) }
    Box(modifier, contentAlignment = Alignment.Center) {
        when {
            err -> Text("✖ Η κάτοψη δεν κατέβηκε (χωρίς σύνδεση;)")
            b == null -> CircularProgressIndicator()
            else -> {
                val img = remember(b) { b.asImageBitmap() }
                Canvas(
                    Modifier.fillMaxSize()
                        .pointerInput(Unit) {
                            detectTransformGestures { _, pan, zoom, _ ->
                                scale = (scale * zoom).coerceIn(1f, 10f)
                                offset += pan
                            }
                        }
                        .pointerInput(marks, scale, offset) {
                            detectTapGestures { tap ->
                                val fit = minOf(size.width.toFloat() / b.width, size.height.toFloat() / b.height)
                                val dx = (size.width - b.width * fit) / 2
                                val dy = (size.height - b.height * fit) / 2
                                val cx = size.width / 2f; val cy = size.height / 2f
                                val r = maxOf(minOf(b.width, b.height) * fit / 40f * scale, 30f) * 1.3f
                                val hit = marks.map { m ->
                                    val px = ((dx + m.x * b.width * fit) - cx) * scale + cx + offset.x
                                    val py = ((dy + m.y * b.height * fit) - cy) * scale + cy + offset.y
                                    m to kotlin.math.hypot((px - tap.x).toDouble(), (py - tap.y).toDouble())
                                }.minByOrNull { it.second }
                                val nx = (((tap.x - offset.x - cx) / scale + cx) - dx) / (b.width * fit)
                                val ny = (((tap.y - offset.y - cy) / scale + cy) - dy) / (b.height * fit)
                                onTap(nx, ny, if (hit != null && hit.second < r) hit.first.id else null)
                            }
                        },
                ) {
                    val fit = minOf(size.width / b.width, size.height / b.height)
                    val dx = (size.width - b.width * fit) / 2
                    val dy = (size.height - b.height * fit) / 2
                    withTransform({
                        translate(offset.x, offset.y)
                        scale(scale, scale, center)
                    }) {
                        drawImage(img, dstOffset = androidx.compose.ui.unit.IntOffset(dx.toInt(), dy.toInt()),
                            dstSize = IntSize((b.width * fit).toInt(), (b.height * fit).toInt()))
                        val r0 = maxOf(minOf(b.width, b.height) * fit / 40f, 9f / scale)
                        marks.forEach { m ->
                            val r = if (m.big) r0 * 1.5f else r0
                            val c = Offset(dx + m.x * b.width * fit, dy + m.y * b.height * fit)
                            drawCircle(m.color, r, c)
                            drawCircle(if (m.big) Navy else Color.White, r, c, style = Stroke(width = r / 6))
                            val paint = android.graphics.Paint().apply {
                                isAntiAlias = true; color = android.graphics.Color.WHITE
                                textAlign = android.graphics.Paint.Align.CENTER; isFakeBoldText = true; textSize = r * 0.95f
                            }
                            drawContext.canvas.nativeCanvas.drawText(m.label, c.x, c.y + r * 0.34f, paint)
                        }
                    }
                }
            }
        }
    }
}

@Composable
fun PunchScreen(vm: MainViewModel, p: ProjectV, open: (String) -> Unit, newOnPlan: () -> Unit) {
    var f by remember { mutableStateOf("act") }
    var q by remember { mutableStateOf("") }
    var map by remember { mutableStateOf(false) }
    val canEdit = vm.can("diary")
    val list = p.punch.filter {
        (when (f) { "act" -> it.status != "ok"; "late" -> it.late; "all" -> true; else -> it.status == f }) &&
            (q.isBlank() || it.title.contains(q, true) || it.sub.contains(q, true) || it.unitName.contains(q, true) ||
                it.no.toString() == q.trim())
    }
    Column(Modifier.fillMaxSize()) {
        Column(Modifier.padding(horizontal = 12.dp, vertical = 8.dp), verticalArrangement = Arrangement.spacedBy(8.dp)) {
            if (canEdit) Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                BigButton("➕ Νέα", Navy, Modifier.weight(1f)) { open("") }
                if (p.plan != null) BigButton("📍 Στην κάτοψη", Blue, Modifier.weight(1f)) { newOnPlan() }
            }
            Row(Modifier.horizontalScroll(rememberScrollState()), horizontalArrangement = Arrangement.spacedBy(6.dp)) {
                val n = { k: String -> p.punch.count { when (k) { "act" -> it.status != "ok"; "late" -> it.late; "all" -> true; else -> it.status == k } } }
                listOf("act" to "🔴🟠 Ενεργές", "open" to "🔴 Ανοιχτές", "done" to "🟠 Για έλεγχο", "ok" to "🟢 Κλειστές",
                    "late" to "⏰ Εκπρόθεσμες", "all" to "Όλες").forEach { (k, l) ->
                    FilterChip(f == k, { f = k }, label = { Text("$l ${n(k)}", fontSize = 13.sp) })
                }
            }
            Row(verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                OutlinedTextField(q, { q = it }, Modifier.weight(1f), singleLine = true, label = { Text("🔍 Αναζήτηση") })
                if (p.plan != null) FilterChip(map, { map = !map }, label = { Text("🗺") })
            }
        }
        if (map && p.plan != null) {
            PlanMarks(vm, p.plan, list.filter { it.x != null && it.y != null }.map {
                PlanMark(it.id, it.x!!, it.y!!, punchColor(it.status), it.no.toString())
            }, Modifier.fillMaxWidth().weight(1f)) { _, _, id -> if (id != null) open(id) }
            Text("Πάτα ένα σημείο για λεπτομέρειες · δύο δάχτυλα = zoom", fontSize = 12.sp, color = Grey,
                modifier = Modifier.padding(12.dp))
        } else LazyColumn(Modifier.fillMaxSize().padding(horizontal = 12.dp), verticalArrangement = Arrangement.spacedBy(8.dp)) {
            if (list.isEmpty()) item {
                GuideCard(if (p.punch.isEmpty()) "📌 Καμία εκκρεμότητα. Πάτα «➕ Νέα» ή «📍 Στην κάτοψη», γράψε τι πρέπει να γίνει, " +
                    "βγάλε φωτογραφία και διάλεξε υπεργολάβο. Όταν διορθωθεί: «🟠 Έγινε» με φωτογραφία «μετά»." else "Τίποτα σε αυτό το φίλτρο.")
            }
            items(list, key = { it.id }) { x ->
                Card(Modifier.fillMaxWidth().clickable { open(x.id) },
                    colors = CardDefaults.cardColors(containerColor = punchColor(x.status).copy(alpha = 0.08f))) {
                    Row(Modifier.padding(12.dp), horizontalArrangement = Arrangement.spacedBy(10.dp), verticalAlignment = Alignment.CenterVertically) {
                        Box(Modifier.size(34.dp).clip(RoundedCornerShape(17.dp)), contentAlignment = Alignment.Center) {
                            Canvas(Modifier.fillMaxSize()) { drawCircle(punchColor(x.status)) }
                            Text("${x.no}", color = Color.White, fontWeight = FontWeight.Bold, fontSize = 13.sp)
                        }
                        Column(Modifier.weight(1f)) {
                            Text((if (x.prio == "high") "❗ " else "") + x.title, fontWeight = FontWeight.Bold, fontSize = 15.sp,
                                maxLines = 2, overflow = TextOverflow.Ellipsis)
                            val det = listOfNotNull(x.unitName.takeIf { it.isNotBlank() }, x.sub.takeIf { it.isNotBlank() }?.let { "👷 $it" },
                                x.due.takeIf { it.isNotBlank() }?.let { (if (x.late) "⏰ " else "📅 ") + shortDate(it) },
                                if (x.photos.isNotEmpty() || x.photosDone.isNotEmpty()) "📷 ${x.photos.size}/${x.photosDone.size}" else null)
                            if (det.isNotEmpty()) Text(det.joinToString(" · "), fontSize = 13.sp, color = if (x.late) Red else Grey)
                            Text(PUNCH_LABEL[x.status] ?: x.status, fontSize = 12.sp, color = punchColor(x.status))
                        }
                        if (x.pending) Text("⏳")
                    }
                }
            }
            item { Spacer(Modifier.height(20.dp)) }
        }
    }
}

/** 📍 Διάλεξε σημείο στην κάτοψη για νέα εκκρεμότητα. */
@Composable
fun PunchPickScreen(vm: MainViewModel, p: ProjectV, picked: (Float, Float) -> Unit) {
    val plan = p.plan ?: return Empty("Δεν υπάρχει κάτοψη")
    Column(Modifier.fillMaxSize()) {
        Text("📍 Πάτα στο σημείο της εκκρεμότητας (δύο δάχτυλα = zoom)", fontWeight = FontWeight.Bold,
            modifier = Modifier.padding(12.dp))
        PlanMarks(vm, plan, p.punch.filter { it.x != null && it.y != null && it.status != "ok" }.map {
            PlanMark(it.id, it.x!!, it.y!!, punchColor(it.status).copy(alpha = 0.55f), it.no.toString())
        }, Modifier.fillMaxWidth().weight(1f)) { x, y, _ ->
            if (x in 0f..1f && y in 0f..1f) picked(x, y)
        }
    }
}

/** Μικρογραφία φωτογραφίας από τον server (ή τοπικού αρχείου). */
@Composable
fun Thumb(vm: MainViewModel, path: String?, file: File? = null, onClick: () -> Unit = {}) {
    var bmp by remember(path, file) { mutableStateOf<Bitmap?>(null) }
    LaunchedEffect(path, file) {
        bmp = withContext(Dispatchers.IO) {
            runCatching {
                val bytes = file?.readBytes() ?: path?.let { vm.fileBytes(it) } ?: return@runCatching null
                val o = BitmapFactory.Options().apply { inJustDecodeBounds = true }
                BitmapFactory.decodeByteArray(bytes, 0, bytes.size, o)
                var s = 1
                while (o.outWidth / (s * 2) >= 400) s *= 2
                BitmapFactory.decodeByteArray(bytes, 0, bytes.size, BitmapFactory.Options().apply { inSampleSize = s })
            }.getOrNull()
        }
    }
    Box(Modifier.size(96.dp).clip(RoundedCornerShape(10.dp)).clickable { onClick() }, contentAlignment = Alignment.Center) {
        val b = bmp
        if (b != null) Image(b.asImageBitmap(), null, Modifier.fillMaxSize(), contentScale = ContentScale.Crop)
        else Canvas(Modifier.fillMaxSize()) { drawRect(Color(0x22000000)) }
    }
}

@Composable
fun PunchItemScreen(vm: MainViewModel, p: ProjectV, id: String?, x0: Float?, y0: Float?, close: () -> Unit) {
    val it0 = id?.takeIf { it.isNotBlank() }?.let { pid -> p.punch.firstOrNull { it.id == pid } }
    val canEdit = vm.can("diary")
    val photos = remember { mutableStateListOf<File>() }
    var camFile by remember { mutableStateOf<File?>(null) }
    val cam = rememberLauncherForActivityResult(ActivityResultContracts.TakePicture()) { ok ->
        val f = camFile
        if (ok && f != null && f.exists() && f.length() > 0) photos.add(f)
        camFile = null
    }
    fun shoot() { val (f, uri) = vm.cameraFile(); camFile = f; cam.launch(uri) }
    var busy by remember { mutableStateOf(false) }
    var err by remember { mutableStateOf("") }

    if (it0 == null) {
        // ── ➕ νέα
        var title by remember { mutableStateOf("") }
        var unit by remember { mutableStateOf("") }
        var sub by remember { mutableStateOf("") }
        var due by remember { mutableStateOf("") }
        var high by remember { mutableStateOf(false) }
        var notes by remember { mutableStateOf("") }
        var uq by remember { mutableStateOf("") }
        LazyColumn(Modifier.fillMaxSize().padding(horizontal = 12.dp), verticalArrangement = Arrangement.spacedBy(10.dp)) {
            item {
                Column(Modifier.padding(top = 10.dp), verticalArrangement = Arrangement.spacedBy(8.dp)) {
                    if (x0 != null) Text("📍 Με σημείο στην κάτοψη", color = Blue, fontWeight = FontWeight.Bold)
                    OutlinedTextField(title, { title = it }, Modifier.fillMaxWidth(), label = { Text("Τι πρέπει να γίνει *") }, maxLines = 3)
                    OutlinedButton(onClick = { shoot() }, Modifier.fillMaxWidth()) {
                        Text("📷 Φωτογραφία" + if (photos.isNotEmpty()) " (${photos.size})" else "")
                    }
                    if (photos.isNotEmpty()) Row(Modifier.horizontalScroll(rememberScrollState()), horizontalArrangement = Arrangement.spacedBy(6.dp)) {
                        photos.forEach { f -> Thumb(vm, null, f) { photos.remove(f) } }
                    }
                    OutlinedTextField(sub, { sub = it }, Modifier.fillMaxWidth(), singleLine = true, label = { Text("👷 Υπεύθυνος / υπεργολάβος") })
                    val sg = (p.subs.map { it.name } + p.punch.map { it.sub }).distinct()
                        .filter { it.isNotBlank() && it != sub && (sub.isBlank() || it.contains(sub, true)) }.take(4)
                    if (sg.isNotEmpty()) Row(Modifier.horizontalScroll(rememberScrollState()), horizontalArrangement = Arrangement.spacedBy(6.dp)) {
                        sg.forEach { n -> FilterChip(false, { sub = n }, label = { Text(n, maxLines = 1) }) }
                    }
                    Text("Προθεσμία", fontWeight = FontWeight.Bold)
                    Row(Modifier.horizontalScroll(rememberScrollState()), horizontalArrangement = Arrangement.spacedBy(6.dp)) {
                        listOf("" to "Χωρίς", "3" to "+3 ημ.", "7" to "+1 εβδ.", "14" to "+2 εβδ.", "30" to "+1 μήνα").forEach { (k, l) ->
                            val d = if (k.isBlank()) "" else LocalDate.now().plusDays(k.toLong()).toString()
                            FilterChip(due == d, { due = d }, label = { Text(l) })
                        }
                        FilterChip(high, { high = !high }, label = { Text("❗ Υψηλή") })
                    }
                    OutlinedTextField(uq, { uq = it }, Modifier.fillMaxWidth(), singleLine = true,
                        label = { Text("Θέση / ζώνη" + (p.units.firstOrNull { it.id == unit }?.let { ": ${it.name}" } ?: "")) })
                    if (uq.isNotBlank()) p.units.filter { it.name.contains(uq, true) }.take(6).forEach { u ->
                        Text(u.name, Modifier.fillMaxWidth().clickable { unit = u.id; uq = "" }.padding(vertical = 8.dp))
                    }
                    OutlinedTextField(notes, { notes = it }, Modifier.fillMaxWidth(), label = { Text("Σημειώσεις") }, maxLines = 4)
                    if (err.isNotBlank()) Text(err, color = Red, fontWeight = FontWeight.Bold)
                    BigButton(if (busy) "⏳…" else "✔ Καταχώριση", Navy, Modifier.fillMaxWidth(), enabled = !busy && canEdit) {
                        if (title.isBlank()) { err = "Γράψε τι πρέπει να γίνει"; return@BigButton }
                        busy = true
                        val o = JSONObject().put("title", title.trim()).put("unit", unit).put("sub", sub.trim()).put("due", due)
                            .put("prio", if (high) "high" else "normal").put("notes", notes.trim())
                        if (x0 != null && y0 != null) o.put("x", x0.toDouble()).put("y", y0.toDouble())
                        vm.punchAdd(p.id, o, photos.toList()) { close() }
                    }
                    Spacer(Modifier.height(24.dp))
                }
            }
        }
        return
    }
    // ── υπάρχουσα
    val x = it0
    var note by remember { mutableStateOf("") }
    LazyColumn(Modifier.fillMaxSize().padding(horizontal = 12.dp), verticalArrangement = Arrangement.spacedBy(10.dp)) {
        item {
            Column(Modifier.padding(top = 10.dp), verticalArrangement = Arrangement.spacedBy(6.dp)) {
                Text("#${x.no} · " + (if (x.prio == "high") "❗ " else "") + x.title, fontWeight = FontWeight.ExtraBold, fontSize = 18.sp)
                Text(PUNCH_LABEL[x.status] ?: x.status, color = punchColor(x.status), fontWeight = FontWeight.Bold)
                listOfNotNull(x.unitName.takeIf { it.isNotBlank() }?.let { "📍 $it" }, x.sub.takeIf { it.isNotBlank() }?.let { "👷 $it" },
                    x.due.takeIf { it.isNotBlank() }?.let { (if (x.late) "⏰ εκπρόθεσμη · " else "📅 ") + shortDate(it) },
                    "✍ ${x.by} · ${shortDate(x.created)}".takeIf { x.by.isNotBlank() },
                    x.doneBy.takeIf { it.isNotBlank() }?.let { "🟠 $it · ${shortDate(x.doneDate)}" }).forEach {
                    Text(it, fontSize = 14.sp, color = if (it.startsWith("⏰")) Red else Color.Unspecified)
                }
                if (x.notes.isNotBlank()) Text(x.notes, fontSize = 14.sp, color = Grey)
            }
        }
        if (x.photos.isNotEmpty()) item {
            Text("📷 Πριν", fontWeight = FontWeight.Bold)
            Row(Modifier.horizontalScroll(rememberScrollState()), horizontalArrangement = Arrangement.spacedBy(6.dp)) {
                x.photos.forEach { ph -> Thumb(vm, ph) { vm.openFile(ph) } }
            }
        }
        if (x.photosDone.isNotEmpty()) item {
            Text("📷 Μετά", fontWeight = FontWeight.Bold)
            Row(Modifier.horizontalScroll(rememberScrollState()), horizontalArrangement = Arrangement.spacedBy(6.dp)) {
                x.photosDone.forEach { ph -> Thumb(vm, ph) { vm.openFile(ph) } }
            }
        }
        if (x.x != null && x.y != null && p.plan != null) item {
            PlanMarks(vm, p.plan, listOf(PlanMark(x.id, x.x, x.y, punchColor(x.status), x.no.toString(), big = true)),
                Modifier.fillMaxWidth().height(260.dp)) { _, _, _ -> }
        }
        if (canEdit) item {
            Column(verticalArrangement = Arrangement.spacedBy(8.dp)) {
                OutlinedButton(onClick = { shoot() }, Modifier.fillMaxWidth()) {
                    Text((if (x.status == "open") "📷 Φωτογραφία «μετά»" else "📷 Φωτογραφία") + if (photos.isNotEmpty()) " (${photos.size})" else "")
                }
                if (photos.isNotEmpty()) Row(Modifier.horizontalScroll(rememberScrollState()), horizontalArrangement = Arrangement.spacedBy(6.dp)) {
                    photos.forEach { f -> Thumb(vm, null, f) { photos.remove(f) } }
                }
                OutlinedTextField(note, { note = it }, Modifier.fillMaxWidth(), label = { Text("Σχόλιο (προαιρετικό)") }, maxLines = 3)
                when (x.status) {
                    "open" -> BigButton("🟠 Έγινε – για έλεγχο", Orange, Modifier.fillMaxWidth(), enabled = !busy) {
                        busy = true; vm.punchSet(p.id, x.id, "done", photos.toList(), note) { close() }
                    }
                    "done" -> {
                        BigButton("🟢 Ελέγχθηκε – κλείνει", Green, Modifier.fillMaxWidth(), enabled = !busy) {
                            busy = true; vm.punchSet(p.id, x.id, "ok", photos.toList(), note) { close() }
                        }
                        OutlinedButton(onClick = { busy = true; vm.punchSet(p.id, x.id, "open", photos.toList(), note) { close() } },
                            Modifier.fillMaxWidth()) { Text("↩ Δεν έγινε σωστά – ξανανοίγει") }
                    }
                    else -> OutlinedButton(onClick = { busy = true; vm.punchSet(p.id, x.id, "open", photos.toList(), note) { close() } },
                        Modifier.fillMaxWidth()) { Text("↩ Ξανανοίγει") }
                }
                if (photos.isNotEmpty() || note.isNotBlank()) TextButton(onClick = {
                    busy = true; vm.punchSet(p.id, x.id, null, photos.toList(), note) { close() }
                }) { Text("💾 Μόνο αποθήκευση φωτογραφιών / σχολίου") }
                if (err.isNotBlank()) Text(err, color = Red)
                Spacer(Modifier.height(24.dp))
            }
        }
    }
}

// ════════════════════════════ 🗂 ΣΧΕΔΙΑ (πάντα η τελευταία αναθεώρηση) ════════════════════════════
@Composable
fun DrawingsScreen(vm: MainViewModel, p: ProjectV) {
    var q by remember { mutableStateOf("") }
    val list = p.drawings.filter { q.isBlank() || it.no.contains(q, true) || it.title.contains(q, true) || it.disc.contains(q, true) }
    LazyColumn(Modifier.fillMaxSize().padding(horizontal = 12.dp), verticalArrangement = Arrangement.spacedBy(8.dp)) {
        item {
            Column(Modifier.padding(top = 10.dp), verticalArrangement = Arrangement.spacedBy(8.dp)) {
                OutlinedTextField(q, { q = it }, Modifier.fillMaxWidth(), singleLine = true, label = { Text("🔍 Αρ. σχεδίου / τίτλος") })
                val nn = p.drawings.count { it.isNew }
                if (nn > 0) GuideCard("🆕 $nn σχέδια με νέα αναθεώρηση την τελευταία εβδομάδα", Color(0xFFFDEBD0))
            }
        }
        if (list.isEmpty()) item { GuideCard("🗂 Δεν υπάρχουν σχέδια. Τα ανεβάζει ο Site Manager από το PC (καρτέλα «🗂 Σχέδια»).") }
        var lastDisc = ""
        list.forEach { d ->
            if (d.disc != lastDisc) { lastDisc = d.disc; item { Text(d.disc.ifBlank { "—" }, fontWeight = FontWeight.Bold, color = Grey) } }
            item(key = d.id) {
                Card(Modifier.fillMaxWidth().clickable { if (d.file.isNotBlank()) vm.openFile(d.file) },
                    colors = CardDefaults.cardColors(containerColor = if (d.isNew) Color(0x22E67E22) else Color(0x08000000))) {
                    Row(Modifier.padding(12.dp), verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.spacedBy(10.dp)) {
                        Column(Modifier.weight(1f)) {
                            Text(listOf(d.no, d.title).filter { it.isNotBlank() }.joinToString(" · "), fontWeight = FontWeight.Bold,
                                fontSize = 15.sp, maxLines = 2, overflow = TextOverflow.Ellipsis)
                            Text("Rev ${d.rev} · ${shortDate(d.date)}" + (if (d.n > 1) " · ${d.n} αναθεωρήσεις" else "") +
                                (if (d.note.isNotBlank()) " · ${d.note}" else ""), fontSize = 12.sp, color = Grey, maxLines = 2)
                        }
                        Text(if (d.isNew) "🆕" else "📄", fontSize = 22.sp)
                    }
                }
            }
        }
        item { Spacer(Modifier.height(20.dp)) }
    }
}
