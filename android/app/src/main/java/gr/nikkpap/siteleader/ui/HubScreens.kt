@file:OptIn(ExperimentalMaterial3Api::class, ExperimentalLayoutApi::class)

package gr.nikkpap.siteleader.ui

import androidx.activity.compose.rememberLauncherForActivityResult
import androidx.activity.result.contract.ActivityResultContracts
import androidx.compose.foundation.Image
import androidx.compose.foundation.background
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.ExperimentalLayoutApi
import androidx.compose.foundation.layout.FlowRow
import androidx.compose.foundation.layout.PaddingValues
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.aspectRatio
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
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.text.KeyboardOptions
import androidx.compose.material3.AlertDialog
import androidx.compose.material3.Card
import androidx.compose.material3.CardDefaults
import androidx.compose.material3.ExperimentalMaterial3Api
import androidx.compose.material3.FilterChip
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.OutlinedButton
import androidx.compose.material3.OutlinedTextField
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.focus.FocusRequester
import androidx.compose.ui.focus.focusRequester
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.asImageBitmap
import androidx.compose.ui.layout.ContentScale
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.input.KeyboardType
import androidx.compose.ui.text.style.TextAlign
import androidx.compose.ui.text.style.TextOverflow
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import gr.nikkpap.siteleader.BuildConfig
import gr.nikkpap.siteleader.data.PhotoV
import gr.nikkpap.siteleader.data.ProjectV
import gr.nikkpap.siteleader.data.TaskV
import gr.nikkpap.siteleader.data.WX_PICK
import gr.nikkpap.siteleader.data.WxV
import gr.nikkpap.siteleader.data.shortDate
import gr.nikkpap.siteleader.data.wmoText
import java.io.File
import java.time.LocalDate

// ════════════════════════════ ☰ ΜΕΝΟΥ · 🔍 ΑΝΑΖΗΤΗΣΗ · 📷 ΦΩΤΟΓΡΑΦΙΕΣ · 🌦 ΚΑΙΡΟΣ ════════════════════════════
// Nikolaos K. Paridis (aka nikkpap) · ALU DEV TEAM

val Teal = Color(0xFF16A085)
val Sky = Color(0xFF0EA5E9)
val Pink = Color(0xFFD6336C)
val Slate = Color(0xFF475569)

/** Ένα πλακίδιο του μενού: πού πάει, εικονίδιο, όνομα, χρώμα, μικρό σήμα (π.χ. «3 ανοιχτές»). */
data class MItem(val target: Scr, val icon: String, val label: String, val color: Color, val badge: String = "")

data class MSection(val title: String, val items: List<MItem>)

/** Όλες οι λειτουργίες της εφαρμογής, ανάλογα με τα modules του έργου και τον ρόλο. */
fun menuSections(vm: MainViewModel, p: ProjectV?): List<MSection> {
    val field = buildList {
        add(MItem(Scr.Home, "🏠", "Σήμερα", Blue))
        add(MItem(Scr.TasksS, "🧱", "Εργασίες", Navy, p?.let { "${it.progress} σε εξέλιξη" } ?: ""))
        add(MItem(Scr.DiaryS, "📓", "Ημερολόγιο", Teal))
        add(MItem(Scr.WxS, "🌦", "Καιρός", Sky, p?.wxToday?.icon ?: "＋"))
        add(MItem(Scr.PhotosS, "📷", "Φωτογραφίες", Pink, p?.photos?.size?.takeIf { it > 0 }?.toString() ?: ""))
        add(MItem(Scr.SearchS, "🔍", "Αναζήτηση", Slate))
        if (p?.plan != null && p.mod("plan")) add(MItem(Scr.PlanS, "🗺", "Κάτοψη", Blue))
        if (p != null && p.mod("logistics")) add(MItem(Scr.LgS, "📦", "Logistics", Purple,
            p.lg.gate.size.takeIf { it > 0 }?.let { "🚚 $it" } ?: ""))
        if (p != null && p.mod("punch")) add(MItem(Scr.PunchS, "📌", "Εκκρεμότητες", Red,
            p.punch.count { it.status != "ok" }.takeIf { it > 0 }?.toString() ?: ""))
        if (p != null && p.mod("hs") && (p.hs.isNotEmpty() || vm.can("hs"))) add(MItem(Scr.HsS, "🦺", "H&S", Orange,
            p.hsAlerts.size.takeIf { it > 0 }?.let { "⚠ $it" } ?: ""))
        if (p != null && p.mod("drawings")) add(MItem(Scr.DrwS, "🗂", "Σχέδια", Slate))
    }
    val office = buildList {
        fun w(v: String, ic: String, nm: String, c: Color) = add(MItem(Scr.WebS(v, "$ic $nm"), ic, nm, c))
        w("gantt", "📅", "Χρονοδιάγραμμα", Navy)
        w("dash", "📊", "Διαγράμματα", Blue)
        w("subs", "👷", "Υπεργολάβοι & προσωπικό", Teal)
        if (vm.me.legacy || vm.can("reports")) w("reports", "📄", "Αναφορές PDF / Excel", Red)
        w("pay", "💶", "Επιμετρήσεις", Green)
        w("plan", "📐", "Κάτοψη & μετρήσεις", Sky)
        if (vm.me.legacy || vm.can("plan")) w("library", "📚", "Βιβλιοθήκη εργασιών", Purple)
        if (vm.me.legacy || vm.can("plan")) w("project", "🏗", "Στοιχεία έργου", Orange)
        if (vm.me.legacy || vm.can("users")) w("audit", "🕵", "Ποιος έκανε τι", Slate)
        w("today", "🌐", "Όλη η εφαρμογή", Grey)
    }
    val acc = buildList {
        if (vm.me.legacy || vm.can("users") || vm.can("server") || vm.can("plan")) add(MItem(Scr.AdminS, "🛠", "Διαχείριση", Navy))
        add(MItem(Scr.Settings, "⚙", "Ρυθμίσεις", Grey))
    }
    return listOf(MSection("Στο εργοτάξιο", field), MSection("Γραφείο", office), MSection("Λογαριασμός", acc))
}

@Composable
fun MenuTile(it: MItem, onClick: () -> Unit) {
    Card(
        Modifier.fillMaxWidth().heightIn(min = 104.dp).clickable(onClick = onClick),
        shape = RoundedCornerShape(18.dp),
        colors = CardDefaults.cardColors(containerColor = MaterialTheme.colorScheme.surfaceContainer),
        elevation = CardDefaults.cardElevation(2.dp),
    ) {
        Box(Modifier.fillMaxWidth().padding(10.dp)) {
            Column(Modifier.fillMaxWidth(), horizontalAlignment = Alignment.CenterHorizontally,
                verticalArrangement = Arrangement.spacedBy(6.dp)) {
                Box(Modifier.size(48.dp).background(it.color.copy(alpha = 0.16f), CircleShape), contentAlignment = Alignment.Center) {
                    Text(it.icon, fontSize = 24.sp)
                }
                Text(it.label, fontWeight = FontWeight.Bold, fontSize = 13.sp, textAlign = TextAlign.Center, maxLines = 2,
                    overflow = TextOverflow.Ellipsis, lineHeight = 15.sp)
            }
            if (it.badge.isNotBlank()) Text(it.badge, color = Color.White, fontSize = 10.sp, fontWeight = FontWeight.Bold, maxLines = 1,
                modifier = Modifier.align(Alignment.TopEnd).background(it.color, RoundedCornerShape(10.dp))
                    .padding(horizontal = 6.dp, vertical = 1.dp))
        }
    }
}

@Composable
fun MenuScreen(vm: MainViewModel, p: ProjectV?, go: (Scr) -> Unit) {
    val secs = menuSections(vm, p)
    LazyVerticalGrid(
        columns = GridCells.Adaptive(104.dp), contentPadding = PaddingValues(12.dp),
        horizontalArrangement = Arrangement.spacedBy(10.dp), verticalArrangement = Arrangement.spacedBy(10.dp),
        modifier = Modifier.fillMaxSize(),
    ) {
        val full: (androidx.compose.foundation.lazy.grid.LazyGridItemSpanScope) -> GridItemSpan = { GridItemSpan(it.maxLineSpan) }
        item(span = full) {
            Card(colors = CardDefaults.cardColors(containerColor = Navy), shape = RoundedCornerShape(18.dp)) {
                Row(Modifier.fillMaxWidth().padding(16.dp), verticalAlignment = Alignment.CenterVertically) {
                    Text("🏗", fontSize = 34.sp)
                    Spacer(Modifier.width(12.dp))
                    Column(Modifier.weight(1f)) {
                        Text(p?.name ?: "SiteLeader", color = Color.White, fontWeight = FontWeight.ExtraBold, fontSize = 18.sp,
                            maxLines = 2, overflow = TextOverflow.Ellipsis)
                        val who = if (!vm.me.legacy) vm.me.display.ifBlank { vm.me.name } else ""
                        if (who.isNotBlank()) Text("👤 $who" + (if (vm.me.label.isNotBlank() && !who.contains(vm.me.label)) " · ${vm.me.label}" else ""),
                            color = Color(0xFFD6E2F0), fontSize = 13.sp, maxLines = 2, overflow = TextOverflow.Ellipsis)
                        p?.let { Text("${it.pct.toInt()}% · ✔ ${it.done} · ◐ ${it.progress} · ○ ${it.todo}", color = Color(0xFFD6E2F0), fontSize = 13.sp) }
                    }
                }
            }
        }
        item(span = full) { SearchBox { go(Scr.SearchS) } }
        secs.forEach { s ->
            if (s.items.isEmpty()) return@forEach
            item(span = full) {
                Text(s.title, fontWeight = FontWeight.ExtraBold, fontSize = 15.sp, color = MaterialTheme.colorScheme.onSurfaceVariant,
                    modifier = Modifier.padding(start = 4.dp, top = 6.dp))
            }
            items(s.items) { m -> MenuTile(m) { go(m.target) } }
        }
        val projs = vm.view?.projects ?: emptyList()
        if (projs.size > 1) {
            item(span = full) {
                Text("Έργα", fontWeight = FontWeight.ExtraBold, fontSize = 15.sp, color = MaterialTheme.colorScheme.onSurfaceVariant,
                    modifier = Modifier.padding(start = 4.dp, top = 6.dp))
            }
            items(projs) { (id, name) ->
                MenuTile(MItem(Scr.Home, if (id == p?.id) "✅" else "🏗", name, if (id == p?.id) Green else Grey)) {
                    vm.selectProject(id); go(Scr.Home)
                }
            }
        }
        item(span = full) {
            Text("SiteLeader v${BuildConfig.VERSION_NAME} · Nikolaos K. Paridis (aka nikkpap) · ALU DEV TEAM",
                fontSize = 11.sp, color = MaterialTheme.colorScheme.onSurfaceVariant, textAlign = TextAlign.Center,
                modifier = Modifier.fillMaxWidth().padding(vertical = 16.dp))
        }
    }
}

/** «🔍 Αναζήτηση σε όλα…» – πατάς και ανοίγει η αναζήτηση */
@Composable
fun SearchBox(onClick: () -> Unit) {
    Row(
        Modifier.fillMaxWidth().background(MaterialTheme.colorScheme.surfaceContainer, RoundedCornerShape(28.dp))
            .clickable(onClick = onClick).padding(horizontal = 18.dp, vertical = 14.dp),
        verticalAlignment = Alignment.CenterVertically,
    ) {
        Text("🔍", fontSize = 18.sp)
        Spacer(Modifier.width(10.dp))
        Text("Αναζήτηση σε όλα: εργασίες, ημερολόγιο, υλικά…", color = MaterialTheme.colorScheme.onSurfaceVariant,
            maxLines = 1, overflow = TextOverflow.Ellipsis, fontSize = 15.sp)
    }
}

// ════════════════════════════ 🔍 ΚΑΘΟΛΙΚΗ ΑΝΑΖΗΤΗΣΗ ════════════════════════════
private fun sFold(s: String): String = java.text.Normalizer.normalize(s.lowercase(), java.text.Normalizer.Form.NFD)
    .replace(Regex("\\p{Mn}+"), "").replace('ς', 'σ')

data class Hit(val group: String, val icon: String, val title: String, val sub: String, val open: () -> Unit)

@Composable
fun SearchScreen(vm: MainViewModel, p: ProjectV?, go: (Scr) -> Unit) {
    var q by remember { mutableStateOf(vm.lastSearch) }
    val fr = remember { FocusRequester() }
    LaunchedEffect(Unit) { runCatching { fr.requestFocus() } }
    val terms = sFold(q).split(' ').filter { it.isNotBlank() }
    fun ok(vararg parts: String): Boolean {
        if (terms.isEmpty()) return false
        val h = sFold(parts.joinToString(" "))
        return terms.all { h.contains(it) }
    }
    val hits = remember(q, p, vm.me) {
        val out = mutableListOf<Hit>()
        if (terms.isEmpty()) return@remember out
        // ☰ λειτουργίες της εφαρμογής
        menuSections(vm, p).flatMap { it.items }.filter { ok(it.label) }.forEach { m ->
            out += Hit("Λειτουργίες", m.icon, m.label, "Άνοιγμα", { go(m.target) })
        }
        if (p != null) {
            p.units.filter { ok(it.name) }.take(30).forEach { u ->
                out += Hit("Θέσεις", "📍", u.name, "${u.pct.toInt()}% · ${u.tasks.size} εργασίες", { go(Scr.UnitS(u.id)) })
            }
            p.allTasks.filter { (u, t) -> ok(t.name, u.name, statusLabel(t.status)) }.take(40).forEach { (u, t) ->
                out += Hit("Εργασίες", statusIcon(t.status), t.name, "${u.name} · ${statusLabel(t.status)}" +
                    (if (t.start.isNotBlank()) " · ${shortDate(t.start)}" else ""), { go(Scr.TaskS(t.id)) })
            }
            val today = LocalDate.now().toString()
            val diary = p.todayLog.map { today to it } + p.days.flatMap { d -> d.entries.map { d.date to it } }
            diary.filter { (d, l) -> ok(l.task, l.unit, l.notes, l.crew, l.machines, l.by, shortDate(d), d) }.take(40).forEach { (d, l) ->
                out += Hit("Ημερολόγιο", "📓", "${shortDate(d)} · ${l.unit} · ${l.task}",
                    listOf(l.notes, l.crew, l.by).filter { it.isNotBlank() }.joinToString(" · "), {
                        vm.diaryJump = d; go(Scr.DiaryS)
                    })
            }
            p.days.filter { it.stop && ok("διακοπη", it.stopReason, shortDate(it.date)) }.take(20).forEach { d ->
                out += Hit("Ημερολόγιο", "⛔", "${shortDate(d.date)} · Ημέρα διακοπής", d.stopReason, { vm.diaryJump = d.date; go(Scr.DiaryS) })
            }
            p.wxRecent.filter { ok("καιρος", it.text, shortDate(it.date), it.by) }.take(14).forEach { w ->
                out += Hit("Καιρός", w.icon, "${shortDate(w.date)} · ${w.label}", listOf(w.temps, w.by).filter { it.isNotBlank() }.joinToString(" · "),
                    { go(Scr.WxS) })
            }
            if (p.mod("logistics")) {
                p.lg.items.filter { ok(it.name, it.code, it.sub, it.holders.joinToString(" ") { h -> h.who }) }.take(30).forEach { x ->
                    out += Hit("Logistics", lgKind(x.kind), x.name, "Απόθεμα ${lgNum(x.stock)} ${x.unit}" +
                        (if (x.holders.isNotEmpty()) " · 🔧 " + x.holders.joinToString(", ") { it.who } else "") +
                        (if (x.code.isNotBlank()) " · ${x.code}" else ""), { go(Scr.LgS) })
                }
                p.lg.recent.filter { ok(it.item, it.who, it.doc, it.plate, it.sub, it.by, it.label, shortDate(it.date)) }.take(30).forEach { m ->
                    out += Hit("Logistics", "🔁", "${m.label}: ${m.item.ifBlank { m.plate }}",
                        listOf(shortDate(m.date), m.who, m.doc.takeIf { it.isNotBlank() }?.let { "Δελτίο $it" } ?: "", m.sub)
                            .filter { it.isNotBlank() }.joinToString(" · "), { go(Scr.LgS) })
                }
            }
            if (p.mod("punch")) p.punch.filter { ok("#${it.no}", it.title, it.notes, it.unitName, it.sub, it.by) }.take(30).forEach { x ->
                out += Hit("Εκκρεμότητες", "📌", "#${x.no} ${x.title}", listOf(x.unitName, x.sub,
                    when (x.status) { "ok" -> "✔ κλειστή"; "done" -> "για έλεγχο"; else -> "ανοιχτή" }).filter { it.isNotBlank() }
                    .joinToString(" · "), { go(Scr.PunchItemS(x.id)) })
            }
            if (p.mod("hs")) p.hs.filter { ok(it.name, it.sub, it.info) }.take(30).forEach { h ->
                out += Hit("H&S", hsKind(h.kind), h.name, listOf(h.sub, h.next).filter { it.isNotBlank() }.joinToString(" · "),
                    { go(Scr.HsItemS(h.id)) })
            }
            if (p.mod("drawings")) p.drawings.filter { ok(it.no, it.title, it.disc, it.rev) }.take(30).forEach { d ->
                out += Hit("Σχέδια", "🗂", "${d.no} ${d.title}", listOf(d.disc, if (d.rev.isNotBlank()) "Αναθ. ${d.rev}" else "")
                    .filter { it.isNotBlank() }.joinToString(" · "), { if (d.file.isNotBlank()) vm.openFile(d.file) else go(Scr.DrwS) })
            }
            p.photos.filter { ok(it.title, it.caption, it.sub, it.by, shortDate(it.date)) }.take(30).forEach { ph ->
                out += Hit("Φωτογραφίες", "📷", ph.title.ifBlank { "Φωτογραφία" }, listOf(shortDate(ph.date), ph.caption, ph.sub)
                    .filter { it.isNotBlank() && it != "—" }.joinToString(" · "), { vm.openFile(ph.file) })
            }
            p.subs.filter { ok(it.name, it.trades.joinToString(" ")) }.take(20).forEach { s ->
                out += Hit("Υπεργολάβοι", "👷", s.name, s.trades.joinToString(", "), { go(Scr.WebS("subs", "👷 Υπεργολάβοι & προσωπικό")) })
            }
        }
        out
    }
    Column(Modifier.fillMaxSize()) {
        OutlinedTextField(q, { q = it; vm.lastSearch = it }, Modifier.fillMaxWidth().padding(12.dp).focusRequester(fr),
            placeholder = { Text("π.χ. σκυροδέτηση, Ρ830, καλώδιο, Νίκος, 12/11…") }, singleLine = true,
            leadingIcon = { Text("🔍", fontSize = 18.sp) }, shape = RoundedCornerShape(28.dp),
            trailingIcon = { if (q.isNotEmpty()) TextButton(onClick = { q = ""; vm.lastSearch = "" }) { Text("✖") } })
        when {
            terms.isEmpty() -> Column(Modifier.padding(horizontal = 16.dp), verticalArrangement = Arrangement.spacedBy(10.dp)) {
                GuideCard("Γράψε μια λέξη – ψάχνω παντού: εργασίες, θέσεις, ημερολόγιο (όλες τις ημέρες), καιρό, logistics, " +
                    "εκκρεμότητες, H&S, σχέδια, φωτογραφίες, υπεργολάβους και λειτουργίες της εφαρμογής.\n" +
                    "Τόνοι και κεφαλαία δεν παίζουν ρόλο.")
                if (p == null) GuideCard("📴 Δεν υπάρχουν ακόμα δεδομένα έργου στο κινητό.")
            }
            hits.isEmpty() -> Empty("Δεν βρέθηκε τίποτα για «$q»")
            else -> LazyColumn(contentPadding = PaddingValues(start = 12.dp, end = 12.dp, bottom = 30.dp),
                verticalArrangement = Arrangement.spacedBy(6.dp)) {
                item { Text("${hits.size} αποτελέσματα", fontSize = 12.sp, color = MaterialTheme.colorScheme.onSurfaceVariant) }
                hits.groupBy { it.group }.forEach { (g, hs) ->
                    item(key = "g_$g") { Text("$g (${hs.size})", fontWeight = FontWeight.ExtraBold, color = Blue, modifier = Modifier.padding(top = 8.dp)) }
                    items(hs) { h ->
                        Card(Modifier.fillMaxWidth().clickable { h.open() },
                            colors = CardDefaults.cardColors(containerColor = MaterialTheme.colorScheme.surfaceContainer)) {
                            Row(Modifier.padding(12.dp), verticalAlignment = Alignment.CenterVertically) {
                                Text(h.icon, fontSize = 22.sp)
                                Spacer(Modifier.width(12.dp))
                                Column(Modifier.weight(1f)) {
                                    Text(h.title, fontWeight = FontWeight.Bold, maxLines = 2, overflow = TextOverflow.Ellipsis)
                                    if (h.sub.isNotBlank()) Text(h.sub, fontSize = 12.sp, color = MaterialTheme.colorScheme.onSurfaceVariant,
                                        maxLines = 2, overflow = TextOverflow.Ellipsis)
                                }
                                Text("›", fontSize = 20.sp, color = Grey)
                            }
                        }
                    }
                }
            }
        }
    }
}

// ════════════════════════════ 📷 ΦΩΤΟΓΡΑΦΙΕΣ ════════════════════════════
@Composable
fun PhotosScreen(vm: MainViewModel, p: ProjectV, go: (Scr) -> Unit) {
    var filter by remember { mutableStateOf("all") }
    var picker by remember { mutableStateOf(false) }
    var view by remember { mutableStateOf<PhotoV?>(null) }
    var camFor by remember { mutableStateOf<Pair<TaskV, String>?>(null) }
    var camFile by remember { mutableStateOf<File?>(null) }
    val cam = rememberLauncherForActivityResult(ActivityResultContracts.TakePicture()) { ok ->
        val f = camFile; val t = camFor
        if (ok && f != null && t != null) vm.addPhoto(t.first, f, t.second)
    }
    // παλιός server χωρίς «photos_feed»: από τις εργασίες
    val all = p.photos.ifEmpty {
        p.allTasks.flatMap { (u, t) -> t.photos.map { PhotoV(it, "", "", "task", t.id, t.name, u.name, "") } }
    }
    val list = all.filter { filter == "all" || it.src == filter }
    val flt = listOf("all" to "Όλες", "task" to "🧱 Εργασίες", "lg" to "📦 Logistics", "punch" to "📌 Εκκρεμότητες")
        .filter { (k, _) -> k == "all" || all.any { it.src == k } }
    LazyVerticalGrid(
        columns = GridCells.Adaptive(108.dp), contentPadding = PaddingValues(12.dp),
        horizontalArrangement = Arrangement.spacedBy(6.dp), verticalArrangement = Arrangement.spacedBy(6.dp),
        modifier = Modifier.fillMaxSize(),
    ) {
        val full: (androidx.compose.foundation.lazy.grid.LazyGridItemSpanScope) -> GridItemSpan = { GridItemSpan(it.maxLineSpan) }
        if (vm.can("diary")) item(span = full) {
            BigButton("📷 Νέα φωτογραφία", Pink, Modifier.fillMaxWidth()) { picker = true }
        }
        if (flt.size > 1) item(span = full) {
            LazyRow(horizontalArrangement = Arrangement.spacedBy(6.dp)) {
                items(flt) { (k, l) ->
                    FilterChip(selected = filter == k, onClick = { filter = k },
                        label = { Text("$l (${if (k == "all") all.size else all.count { it.src == k }})") })
                }
            }
        }
        if (vm.pending > 0) item(span = full) { GuideCard("⏳ ${vm.pending} σε αναμονή για αποστολή – στέλνονται μόνα τους μόλις βρεθεί σύνδεση.", Color(0xFFE8EAF6)) }
        if (list.isEmpty()) item(span = full) {
            GuideCard("Δεν υπάρχουν ακόμα φωτογραφίες." + if (vm.can("diary")) " Πάτα «📷 Νέα φωτογραφία», διάλεξε εργασία και τράβηξε." else "")
        }
        list.groupBy { it.date.take(10) }.forEach { (d, ps) ->
            item(span = full, key = "d_$d") {
                Text(if (d.isBlank()) "Χωρίς ημερομηνία" else dayName(d) + " · ${ps.size}", fontWeight = FontWeight.Bold,
                    modifier = Modifier.padding(top = 8.dp))
            }
            items(ps) { ph -> PhotoCell(vm, ph) { view = ph } }
        }
        item(span = full) { Spacer(Modifier.height(40.dp)) }
    }
    if (picker) TaskPickDialog(p, onDismiss = { picker = false }) { t, cap ->
        picker = false
        camFor = t to cap
        val (f, uri) = vm.cameraFile()
        camFile = f
        cam.launch(uri)
    }
    view?.let { ph ->
        AlertDialog(onDismissRequest = { view = null },
            title = { Text(ph.title.ifBlank { "📷" }, maxLines = 2, overflow = TextOverflow.Ellipsis) },
            text = {
                Column(verticalArrangement = Arrangement.spacedBy(8.dp)) {
                    LaunchedEffect(ph.file) { vm.thumb(ph.file) }
                    val bm = vm.thumbs[ph.file]
                    Box(Modifier.fillMaxWidth().aspectRatio(4f / 3f).background(MaterialTheme.colorScheme.surfaceVariant, RoundedCornerShape(10.dp)),
                        contentAlignment = Alignment.Center) {
                        if (bm != null) Image(bm.asImageBitmap(), null, Modifier.fillMaxSize(), contentScale = ContentScale.Fit) else Text("📷", fontSize = 40.sp)
                    }
                    Text(listOf(if (ph.date.isNotBlank()) dayName(ph.date.take(10)) else "", ph.sub, ph.by.takeIf { it.isNotBlank() }?.let { "✍ $it" } ?: "")
                        .filter { it.isNotBlank() }.joinToString(" · "), fontSize = 13.sp)
                    if (ph.caption.isNotBlank()) Text("📝 ${ph.caption}")
                }
            },
            confirmButton = { TextButton(onClick = { vm.openFile(ph.file); view = null }) { Text("🔍 Άνοιγμα") } },
            dismissButton = {
                Row {
                    when (ph.src) {
                        "task" -> TextButton(onClick = { view = null; go(Scr.TaskS(ph.ref)) }) { Text("🧱 Εργασία") }
                        "punch" -> TextButton(onClick = { view = null; go(Scr.PunchItemS(ph.ref)) }) { Text("📌 Εκκρεμότητα") }
                        "lg" -> TextButton(onClick = { view = null; go(Scr.LgS) }) { Text("📦 Logistics") }
                    }
                    TextButton(onClick = { view = null }) { Text("Κλείσιμο") }
                }
            })
    }
}

@Composable
fun PhotoCell(vm: MainViewModel, ph: PhotoV, onClick: () -> Unit) {
    LaunchedEffect(ph.file) { vm.thumb(ph.file) }
    val bm = vm.thumbs[ph.file]
    Box(Modifier.fillMaxWidth().aspectRatio(1f).background(MaterialTheme.colorScheme.surfaceVariant, RoundedCornerShape(10.dp))
        .clickable(onClick = onClick), contentAlignment = Alignment.Center) {
        if (bm != null) Image(bm.asImageBitmap(), null, Modifier.fillMaxSize(), contentScale = ContentScale.Crop)
        else Text(when (ph.src) { "lg" -> "📦"; "punch" -> "📌"; else -> "📷" }, fontSize = 28.sp)
        Text(ph.title, color = Color.White, fontSize = 10.sp, maxLines = 1, overflow = TextOverflow.Ellipsis,
            modifier = Modifier.align(Alignment.BottomStart).fillMaxWidth().background(Color(0x99000000)).padding(horizontal = 5.dp, vertical = 2.dp))
    }
}

/** Διάλεξε εργασία (σε εξέλιξη πρώτα) + προαιρετική λεζάντα → κάμερα */
@Composable
fun TaskPickDialog(p: ProjectV, onDismiss: () -> Unit, onPick: (TaskV, String) -> Unit) {
    var q by remember { mutableStateOf("") }
    var cap by remember { mutableStateOf("") }
    val terms = sFold(q).split(' ').filter { it.isNotBlank() }
    val ts = p.allTasks.filter { (u, t) -> terms.all { sFold("${t.name} ${u.name}").contains(it) } }
        .sortedBy { (_, t) -> when (t.status) { "progress" -> 0; "todo" -> 1; else -> 2 } }.take(60)
    AlertDialog(onDismissRequest = onDismiss, title = { Text("📷 Σε ποια εργασία;") },
        text = {
            Column(verticalArrangement = Arrangement.spacedBy(8.dp)) {
                OutlinedTextField(q, { q = it }, Modifier.fillMaxWidth(), singleLine = true, placeholder = { Text("🔍 αναζήτηση") })
                OutlinedTextField(cap, { cap = it }, Modifier.fillMaxWidth(), singleLine = true, label = { Text("📝 Λεζάντα (προαιρετικά)") })
                LazyColumn(Modifier.heightIn(max = 320.dp)) {
                    items(ts, key = { it.second.id }) { (u, t) ->
                        Row(Modifier.fillMaxWidth().clickable { onPick(t, cap.trim()) }.padding(vertical = 10.dp),
                            verticalAlignment = Alignment.CenterVertically) {
                            Text(statusIcon(t.status), color = statusColor(t.status), fontWeight = FontWeight.Bold)
                            Spacer(Modifier.width(8.dp))
                            Column(Modifier.weight(1f)) {
                                Text(t.name, fontWeight = FontWeight.Bold, maxLines = 1, overflow = TextOverflow.Ellipsis)
                                Text(u.name, fontSize = 12.sp, color = MaterialTheme.colorScheme.onSurfaceVariant, maxLines = 1)
                            }
                        }
                    }
                }
                if (ts.isEmpty()) Text("Καμία εργασία", color = Grey)
            }
        },
        confirmButton = {}, dismissButton = { TextButton(onClick = onDismiss) { Text("Άκυρο") } })
}

/** «2026-12-20» → «Κυριακή 20/12» (σήμερα / χθες) */
fun dayName(iso: String): String = runCatching {
    val d = LocalDate.parse(iso.take(10))
    val t = LocalDate.now()
    when (d) {
        t -> "Σήμερα " + d.format(java.time.format.DateTimeFormatter.ofPattern("dd/MM"))
        t.minusDays(1) -> "Χθες " + d.format(java.time.format.DateTimeFormatter.ofPattern("dd/MM"))
        else -> d.format(java.time.format.DateTimeFormatter.ofPattern("EEEE dd/MM/yyyy", java.util.Locale("el")))
    }
}.getOrDefault(iso)

// ════════════════════════════ 🌦 ΚΑΙΡΟΣ ΗΜΕΡΑΣ (μία φορά – όποιος προλάβει) ════════════════════════════
/** Κάρτα στην αρχική: ο σημερινός καιρός ή γρήγορη καταχώριση */
@Composable
fun WeatherCard(vm: MainViewModel, p: ProjectV, open: () -> Unit) {
    val w = p.wxToday
    var dlg by remember { mutableStateOf<Int?>(null) }
    Card(Modifier.fillMaxWidth().clickable(onClick = open), shape = RoundedCornerShape(18.dp),
        colors = CardDefaults.cardColors(containerColor = if (w == null) Color(0xFFE0F2FE) else MaterialTheme.colorScheme.surfaceContainer)) {
        if (w != null) Row(Modifier.fillMaxWidth().padding(14.dp), verticalAlignment = Alignment.CenterVertically) {
            Text(w.icon, fontSize = 36.sp)
            Spacer(Modifier.width(12.dp))
            Column(Modifier.weight(1f)) {
                Text("Καιρός σήμερα: ${w.label}", fontWeight = FontWeight.Bold, maxLines = 1, overflow = TextOverflow.Ellipsis)
                Text(listOf(w.temps, if (w.precip > 0) "${"%.1f".format(w.precip)} mm" else "").filter { it.isNotBlank() }.joinToString(" · "),
                    fontSize = 14.sp)
                if (w.by.isNotBlank()) Text("✍ ${w.by}" + (if (w.via.isNotBlank()) " · ${w.via}" else ""), fontSize = 12.sp,
                    color = MaterialTheme.colorScheme.onSurfaceVariant, maxLines = 1, overflow = TextOverflow.Ellipsis)
            }
            Text("›", fontSize = 22.sp, color = Grey)
        } else Column(Modifier.fillMaxWidth().padding(14.dp), verticalArrangement = Arrangement.spacedBy(8.dp)) {
            Text("🌦 Ο σημερινός καιρός δεν έχει περαστεί ακόμα", fontWeight = FontWeight.Bold, color = Color(0xFF0C4A6E))
            Text(if (vm.can("diary")) "Πάτα αυτό που βλέπεις – μία φορά για όλους:" else "Περνιέται μόνος του μόλις υπάρξει internet στον server.",
                fontSize = 13.sp, color = Color(0xFF0C4A6E))
            if (vm.can("diary")) FlowRow(horizontalArrangement = Arrangement.spacedBy(6.dp), verticalArrangement = Arrangement.spacedBy(6.dp)) {
                WX_PICK.take(6).forEach { (c, lab) ->
                    OutlinedButton(onClick = { dlg = c }, contentPadding = PaddingValues(horizontal = 10.dp, vertical = 4.dp)) {
                        Text(lab, fontSize = 13.sp, color = Color(0xFF0C4A6E))
                    }
                }
            }
        }
    }
    dlg?.let { c -> WxDialog(c, null, onDismiss = { dlg = null }) { code, a, b, r -> dlg = null; vm.wxSet(code, a, b, r) } }
}

@Composable
fun WeatherScreen(vm: MainViewModel, p: ProjectV) {
    val w = p.wxToday
    var dlg by remember { mutableStateOf<Pair<Int, WxV?>?>(null) }
    var fixDay by remember { mutableStateOf<WxV?>(null) }
    val mgr = vm.can("diary_all")
    LazyColumn(Modifier.fillMaxSize(), contentPadding = PaddingValues(12.dp), verticalArrangement = Arrangement.spacedBy(10.dp)) {
        item {
            Card(shape = RoundedCornerShape(20.dp), colors = CardDefaults.cardColors(containerColor = Navy)) {
                Column(Modifier.fillMaxWidth().padding(18.dp), verticalArrangement = Arrangement.spacedBy(6.dp)) {
                    Text(dayName(LocalDate.now().toString()) + (if (p.location.isNotBlank()) " · ${p.location}" else ""),
                        color = Color(0xFFD6E2F0), fontSize = 13.sp, maxLines = 1, overflow = TextOverflow.Ellipsis)
                    if (w == null) {
                        Text("🌦 Δεν έχει περαστεί ακόμα", color = Color.White, fontWeight = FontWeight.ExtraBold, fontSize = 22.sp)
                        Text("Ο καιρός της ημέρας γράφεται μία φορά για όλους: αυτόματα από τον πρώτο που ανοίγει την εφαρμογή " +
                            "(PC, web ή κινητό) ή με το χέρι εδώ.", color = Color(0xFFD6E2F0), fontSize = 13.sp)
                    } else {
                        Row(verticalAlignment = Alignment.CenterVertically) {
                            Text(w.icon, fontSize = 54.sp)
                            Spacer(Modifier.width(14.dp))
                            Column {
                                Text(w.label, color = Color.White, fontWeight = FontWeight.ExtraBold, fontSize = 24.sp)
                                if (w.temps.isNotBlank()) Text("🌡 ${w.temps}", color = Color.White, fontSize = 17.sp)
                                Text("💧 ${"%.1f".format(w.precip)} mm", color = Color(0xFFD6E2F0), fontSize = 14.sp)
                            }
                        }
                        if (w.by.isNotBlank()) Text("✍ Τον πέρασε: ${w.by}" + (if (w.via.isNotBlank()) " (${w.via})" else "") +
                            (if (w.manual) "" else " · αυτόματα"), color = Color(0xFFD6E2F0), fontSize = 13.sp)
                    }
                }
            }
        }
        if (vm.can("diary") && (w == null || !w.manual || mgr)) item {
            Text(when { w == null -> "Τι καιρό έχει τώρα στο εργοτάξιο;"; !w.manual -> "Δεν ισχύει; Διάλεξε τι βλέπεις:"
                else -> "✏ Διόρθωση (Site Manager):" }, fontWeight = FontWeight.Bold)
        }
        if (vm.can("diary") && (w == null || !w.manual || mgr)) item {
            Column(verticalArrangement = Arrangement.spacedBy(8.dp)) {
                WX_PICK.chunked(2).forEach { row ->
                    Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                        row.forEach { (c, lab) ->
                            OutlinedButton(onClick = { dlg = c to w }, Modifier.weight(1f).heightIn(min = 52.dp),
                                shape = RoundedCornerShape(14.dp)) { Text(lab, fontSize = 15.sp, maxLines = 1) }
                        }
                        if (row.size == 1) Spacer(Modifier.weight(1f))
                    }
                }
            }
        }
        if (vm.can("diary") && w?.manual == true && !mgr) item {
            GuideCard("✔ Ο καιρός της ημέρας έχει ήδη καταχωριστεί. Αν είναι λάθος, ζήτα διόρθωση από τον Site Manager.")
        }
        val past = p.wxRecent.filter { it.date != LocalDate.now().toString() }
        if (past.isNotEmpty()) item { Text("📅 Προηγούμενες ημέρες", fontWeight = FontWeight.Bold, fontSize = 17.sp, modifier = Modifier.padding(top = 6.dp)) }
        items(past, key = { it.date }) { d ->
            Card(Modifier.fillMaxWidth().clickable(enabled = mgr) { fixDay = d },
                colors = CardDefaults.cardColors(containerColor = MaterialTheme.colorScheme.surfaceContainer)) {
                Row(Modifier.padding(12.dp), verticalAlignment = Alignment.CenterVertically) {
                    Text(d.icon, fontSize = 26.sp)
                    Spacer(Modifier.width(12.dp))
                    Column(Modifier.weight(1f)) {
                        Text("${dayName(d.date)} · ${d.label}", fontWeight = FontWeight.Bold, maxLines = 1, overflow = TextOverflow.Ellipsis)
                        Text(listOf(d.temps, if (d.precip > 0) "${"%.1f".format(d.precip)} mm" else "",
                            d.by.takeIf { it.isNotBlank() }?.let { "✍ $it" } ?: "").filter { it.isNotBlank() }.joinToString(" · "),
                            fontSize = 12.sp, color = MaterialTheme.colorScheme.onSurfaceVariant, maxLines = 1, overflow = TextOverflow.Ellipsis)
                    }
                    if (mgr) Text("✏", color = Grey)
                }
            }
        }
        item { Spacer(Modifier.height(30.dp)) }
    }
    dlg?.let { (c, old) ->
        WxDialog(c, old, onDismiss = { dlg = null }) { code, a, b, r ->
            dlg = null; vm.wxSet(code, a, b, r, force = old?.manual == true)
        }
    }
    fixDay?.let { d ->
        WxDialog(d.code ?: 0, d, pickCode = true, title = "✏ Καιρός ${dayName(d.date)}", onDismiss = { fixDay = null }) { code, a, b, r ->
            fixDay = null; vm.wxSet(code, a, b, r, date = d.date, force = true)
        }
    }
}

/** Καταχώριση καιρού: επιλογή + θερμοκρασίες / βροχή (προαιρετικά) */
@Composable
fun WxDialog(code0: Int, old: WxV?, pickCode: Boolean = false, title: String = "", onDismiss: () -> Unit,
             onOk: (Int, String, String, String) -> Unit) {
    var code by remember { mutableStateOf(code0) }
    fun f(d: Double?) = d?.let { if (it == Math.floor(it)) it.toLong().toString() else "%.1f".format(it) } ?: ""
    var tmin by remember { mutableStateOf(f(old?.tmin)) }
    var tmax by remember { mutableStateOf(f(old?.tmax)) }
    var rain by remember { mutableStateOf(f(old?.precip?.takeIf { it > 0 })) }
    AlertDialog(onDismissRequest = onDismiss, title = { Text(title.ifBlank { wmoText(code) }) },
        text = {
            Column(verticalArrangement = Arrangement.spacedBy(8.dp)) {
                if (pickCode) FlowRow(horizontalArrangement = Arrangement.spacedBy(6.dp), verticalArrangement = Arrangement.spacedBy(6.dp)) {
                    WX_PICK.forEach { (c, lab) -> FilterChip(selected = c == code, onClick = { code = c }, label = { Text(lab, fontSize = 12.sp) }) }
                }
                Text("Θερμοκρασίες και βροχή μπορείς να τις αφήσεις κενές – συμπληρώνονται από το internet.", fontSize = 12.sp,
                    color = MaterialTheme.colorScheme.onSurfaceVariant)
                Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                    OutlinedTextField(tmin, { tmin = it }, Modifier.weight(1f), singleLine = true, label = { Text("🌡 min °C") },
                        keyboardOptions = KeyboardOptions(keyboardType = KeyboardType.Number))
                    OutlinedTextField(tmax, { tmax = it }, Modifier.weight(1f), singleLine = true, label = { Text("🌡 max °C") },
                        keyboardOptions = KeyboardOptions(keyboardType = KeyboardType.Number))
                }
                OutlinedTextField(rain, { rain = it }, Modifier.fillMaxWidth(), singleLine = true, label = { Text("💧 Βροχή mm") },
                    keyboardOptions = KeyboardOptions(keyboardType = KeyboardType.Decimal))
            }
        },
        confirmButton = { TextButton(onClick = { onOk(code, tmin, tmax, rain) }) { Text("✔ Καταχώριση", fontWeight = FontWeight.Bold) } },
        dismissButton = { TextButton(onClick = onDismiss) { Text("Άκυρο") } })
}
