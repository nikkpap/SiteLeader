package gr.nikkpap.siteleader.ui

import android.annotation.SuppressLint
import android.content.Context
import android.content.Intent
import android.net.Uri
import android.webkit.WebResourceRequest
import android.webkit.WebView
import android.webkit.WebViewClient
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.FlowRow
import androidx.compose.foundation.layout.ExperimentalLayoutApi
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxHeight
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.heightIn
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.text.KeyboardOptions
import androidx.compose.foundation.verticalScroll
import androidx.compose.material3.AlertDialog
import androidx.compose.material3.Button
import androidx.compose.material3.ButtonDefaults
import androidx.compose.material3.Card
import androidx.compose.material3.Checkbox
import androidx.compose.material3.CircularProgressIndicator
import androidx.compose.material3.DropdownMenu
import androidx.compose.material3.DropdownMenuItem
import androidx.compose.material3.HorizontalDivider
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.OutlinedButton
import androidx.compose.material3.OutlinedTextField
import androidx.compose.material3.Switch
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableIntStateOf
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.rememberCoroutineScope
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.text.font.FontFamily
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.input.KeyboardType
import androidx.compose.ui.text.input.PasswordVisualTransformation
import androidx.compose.ui.text.input.VisualTransformation
import androidx.compose.ui.text.style.TextOverflow
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import androidx.compose.ui.viewinterop.AndroidView
import androidx.compose.ui.window.Dialog
import androidx.compose.ui.window.DialogProperties
import androidx.core.content.FileProvider
import gr.nikkpap.siteleader.data.HttpError
import kotlinx.coroutines.delay
import kotlinx.coroutines.launch
import org.json.JSONArray
import org.json.JSONObject
import java.io.File

/**
 * ⚙ Διαχείριση από το κινητό – ό,τι επιτρέπει ο ρόλος:
 * χρήστες & κωδικοί · modules έργων · ☁ cloud (σύνδεση OneDrive / Google Drive) · συσκευές · server (εντολές, NAS Manager) · backup.
 * Nikolaos K. Paridis (aka nikkpap) · ALU DEV TEAM
 */
private fun JSONArray?.objs(): List<JSONObject> = if (this == null) emptyList() else (0 until length()).map { getJSONObject(it) }
private fun JSONArray?.strs(): List<String> = if (this == null) emptyList() else (0 until length()).map { getString(it) }
private val ANSI = Regex("\u001B\\[[0-9;]*[A-Za-z]")
private fun errText(e: Exception) = if (e is HttpError) e.message ?: "σφάλμα" else "Ο server δεν απαντά (${e.message ?: "δίκτυο"})"

fun openUrl(ctx: Context, url: String) {
    runCatching { ctx.startActivity(Intent(Intent.ACTION_VIEW, Uri.parse(url)).addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)) }
}

@Composable
fun SectionCard(title: String, content: @Composable () -> Unit) {
    Card(Modifier.fillMaxWidth()) {
        Column(Modifier.padding(14.dp), verticalArrangement = Arrangement.spacedBy(8.dp)) {
            Text(title, fontWeight = FontWeight.Bold, fontSize = 17.sp)
            content()
        }
    }
}

@Composable
fun KV(k: String, v: String) {
    Row(Modifier.fillMaxWidth()) {
        Text(k, color = Grey, fontSize = 14.sp, modifier = Modifier.weight(0.42f))
        Text(v, fontSize = 14.sp, modifier = Modifier.weight(0.58f))
    }
}

@OptIn(ExperimentalLayoutApi::class)
@Composable
fun AdminScreen(vm: MainViewModel) {
    val scope = rememberCoroutineScope()
    val ctx = LocalContext.current
    var m by remember { mutableStateOf<JSONObject?>(null) }
    var err by remember { mutableStateOf("") }
    var reload by remember { mutableIntStateOf(0) }
    var editUser by remember { mutableStateOf<JSONObject?>(null) }
    var runOut by remember { mutableStateOf<Pair<String, String>?>(null) }   // (τίτλος, job id)
    var confirmCmd by remember { mutableStateOf<JSONObject?>(null) }
    LaunchedEffect(reload) {
        err = ""
        try { m = vm.aGet("/api/manage") } catch (e: Exception) { err = errText(e) }
    }
    fun toast(t: String) { vm.message = MainViewModel.UiMsg(t) }

    Column(
        Modifier.fillMaxSize().verticalScroll(rememberScrollState()).padding(14.dp),
        verticalArrangement = Arrangement.spacedBy(12.dp),
    ) {
        if (err.isNotBlank()) Text("✖ $err", color = Red, fontWeight = FontWeight.Bold)
        val mm = m
        if (mm == null) {
            if (err.isBlank()) Row(verticalAlignment = Alignment.CenterVertically) {
                CircularProgressIndicator(); Spacer(Modifier.width(10.dp)); Text("Φόρτωση…")
            }
            OutlinedButton(onClick = { reload++ }) { Text("🔄 Ξανά") }
            return@Column
        }
        val me = mm.optJSONObject("me") ?: JSONObject()
        val isAdmin = mm.optBoolean("admin")
        val caps = me.optJSONArray("caps").strs()
        SectionCard("👤 ${me.optString("name").ifBlank { "Εγώ" }} · ${me.optString("label")}") {
            Text(if (isAdmin) "👑 Admin: όλες οι λειτουργίες, και από το κινητό." else
                "Βλέπεις ό,τι επιτρέπει ο ρόλος σου:", fontSize = 13.sp, color = Grey)
            listOf("diary" to "Ημερολόγιο", "diary_all" to "Διόρθωση εγγραφών άλλων", "plan" to "Δομή · εργασίες · modules",
                "hs" to "H&S", "reports" to "Αναφορές", "users" to "Χρήστες · συσκευές · cloud", "server" to "Server · ενημερώσεις")
                .forEach { (c, t) -> Text((if (c in caps || isAdmin) "✔ " else "— ") + t, fontSize = 14.sp) }
        }

        // ── 👥 χρήστες
        mm.optJSONArray("users")?.let { ua ->
            SectionCard("👥 Χρήστες & κωδικοί") {
                ua.objs().forEach { u ->
                    Row(Modifier.fillMaxWidth().clickable { editUser = u }.padding(vertical = 6.dp),
                        verticalAlignment = Alignment.CenterVertically) {
                        Column(Modifier.weight(1f)) {
                            Text((if (u.optBoolean("active", true)) "" else "⏸ ") + u.optString("name"), fontWeight = FontWeight.Bold)
                            val fnt = listOf(u.optString("full_name"), u.optString("title")).filter { it.isNotBlank() }.joinToString(" · ")
                            if (fnt.isNotBlank()) Text(fnt, fontSize = 13.sp)
                            Text(u.optString("label") + (if (!u.optBoolean("has_pw")) " · ⚠ χωρίς κωδικό" else "") +
                                (if (!u.isNull("mods")) " · 🧩 ${u.optJSONArray("mods")?.length() ?: 0} modules" else ""),
                                fontSize = 13.sp, color = Grey)
                        }
                        Text("✏", fontSize = 20.sp)
                    }
                    HorizontalDivider()
                }
                Button(onClick = { editUser = JSONObject().put("id", "").put("role", "site_engineer").put("active", true) }) {
                    Text("➕ Νέος χρήστης")
                }
            }
        }

        // ── 🧩 modules έργων
        mm.optJSONArray("projects")?.let { pa ->
            val mods = mm.optJSONArray("modules").objs()
            SectionCard("🧩 Modules έργων") {
                Text("Τι χρησιμοποιεί κάθε έργο (ισχύει για όλους).", fontSize = 13.sp, color = Grey)
                pa.objs().forEach { p ->
                    var open by remember { mutableStateOf(pa.length() == 1) }
                    Text((if (open) "▾ " else "▸ ") + p.optString("name"), fontWeight = FontWeight.Bold,
                        maxLines = 2, overflow = TextOverflow.Ellipsis,
                        modifier = Modifier.fillMaxWidth().clickable { open = !open }.padding(vertical = 6.dp))
                    if (open) mods.forEach { md ->
                        val key = md.optString("key")
                        var on by remember(p.optString("id"), key) { mutableStateOf(p.optJSONObject("modules")?.optBoolean(key) == true) }
                        Row(verticalAlignment = Alignment.CenterVertically) {
                            Switch(on, { v ->
                                on = v
                                scope.launch {
                                    try {
                                        val r = vm.aPost("/api/project/modules", JSONObject().put("project", p.optString("id"))
                                            .put("key", key).put("on", v))
                                        if (!r.optBoolean("ok")) { on = !v; toast("✖ " + r.optString("msg")) } else vm.refresh()
                                    } catch (e: Exception) { on = !v; toast("✖ " + errText(e)) }
                                }
                            })
                            Spacer(Modifier.width(8.dp))
                            Column(Modifier.weight(1f)) {
                                Text(md.optString("title"), fontSize = 14.sp)
                                Text(md.optString("desc"), fontSize = 12.sp, color = Grey, maxLines = 2, overflow = TextOverflow.Ellipsis)
                            }
                        }
                    }
                    HorizontalDivider()
                }
            }
        }

        if ("users" in caps || isAdmin) {
            CloudCard(vm)
            DevicesCard(vm)
            SectionCard("💾 Backup") {
                Text("Το πιο πρόσφατο πλήρες backup του server (zip) – αποστολή σε email, Drive, Viber…", fontSize = 13.sp, color = Grey)
                var busy by remember { mutableStateOf(false) }
                Button(enabled = !busy, onClick = {
                    busy = true
                    scope.launch {
                        try {
                            val b = vm.aBytes("/api/backup")
                            val dir = File(ctx.cacheDir, "files").apply { mkdirs() }
                            val f = File(dir, "SiteLeader-backup-${java.text.SimpleDateFormat("yyyyMMdd-HHmm", java.util.Locale.US).format(java.util.Date())}.zip")
                            f.writeBytes(b)
                            val uri = FileProvider.getUriForFile(ctx, ctx.packageName + ".files", f)
                            val i = Intent(Intent.ACTION_SEND).setType("application/zip").putExtra(Intent.EXTRA_STREAM, uri)
                                .addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION)
                            ctx.startActivity(Intent.createChooser(i, "💾 Backup SiteLeader").addFlags(Intent.FLAG_ACTIVITY_NEW_TASK))
                        } catch (e: Exception) { toast("✖ " + errText(e)) }
                        busy = false
                    }
                }) { Text(if (busy) "⏳ Λήψη…" else "💾 Λήψη & αποστολή backup") }
            }
        }

        // ── 🖥 server
        mm.optJSONObject("server")?.let { st ->
            SectionCard("🖥 Server") {
                KV("Έκδοση", "v" + st.optString("version"))
                KV("Μηχάνημα", st.optString("host") + " · " + st.optString("kind"))
                val up = st.optLong("uptime")
                KV("Σε λειτουργία", if (up > 86400) "${up / 86400} ημ. ${(up % 86400) / 3600} ώρ." else "${up / 3600} ώρ. ${(up % 3600) / 60}΄")
                KV("Έργα", st.optInt("projects").toString())
                st.optJSONObject("cloud")?.let { c ->
                    KV("☁ Cloud", if (c.optBoolean("on")) "✔ ${c.optString("state")}" + (if (c.optInt("pending") > 0) " · ${c.optInt("pending")} σε αναμονή" else "") else "— κλειστό")
                }
                val mu = st.optString("manager")
                if (mu.isNotBlank()) Button(onClick = { openUrl(ctx, mu) }, colors = ButtonDefaults.buttonColors(containerColor = Navy)) {
                    Text("🗄 NAS Manager (ενημερώσεις · κατάσταση)")
                }
                val cmds = mm.optJSONArray("cmds").objs()
                cmds.groupBy { it.optString("group") }.forEach { (g, list) ->
                    Text(g, fontWeight = FontWeight.Bold, fontSize = 14.sp)
                    FlowRow(horizontalArrangement = Arrangement.spacedBy(6.dp)) {
                        list.forEach { c ->
                            OutlinedButton(onClick = {
                                if (c.optString("confirm").isNotBlank()) confirmCmd = c
                                else scope.launch {
                                    try {
                                        val r = vm.aPost("/api/server/run", JSONObject().put("id", c.optString("id")))
                                        if (r.optBoolean("ok")) runOut = c.optString("title") to (r.optJSONObject("job")?.optString("id") ?: "")
                                        else toast("✖ " + r.optString("msg"))
                                    } catch (e: Exception) { toast("✖ " + errText(e)) }
                                }
                            }) { Text(c.optString("title"), fontSize = 13.sp) }
                        }
                    }
                }
            }
        }
        OutlinedButton(onClick = { reload++ }, Modifier.fillMaxWidth()) { Text("🔄 Ανανέωση") }
        Text("SiteLeader · Nikolaos K. Paridis (aka nikkpap) · ALU DEV TEAM", fontSize = 12.sp, color = Grey)
    }

    editUser?.let { u ->
        val mm = m ?: return@let
        UserDialog(vm, u, mm, onDone = { changed -> editUser = null; if (changed) reload++ })
    }
    confirmCmd?.let { c ->
        AlertDialog(onDismissRequest = { confirmCmd = null }, title = { Text(c.optString("title")) },
            text = { Text(c.optString("confirm")) },
            confirmButton = {
                TextButton(onClick = {
                    confirmCmd = null
                    scope.launch {
                        try {
                            val r = vm.aPost("/api/server/run", JSONObject().put("id", c.optString("id")))
                            if (r.optBoolean("ok")) runOut = c.optString("title") to (r.optJSONObject("job")?.optString("id") ?: "")
                            else toast("✖ " + r.optString("msg"))
                        } catch (e: Exception) { toast("✖ " + errText(e)) }
                    }
                }) { Text("✔ Ναι") }
            },
            dismissButton = { TextButton(onClick = { confirmCmd = null }) { Text("Άκυρο") } })
    }
    runOut?.let { (title, id) -> JobDialog(vm, title, id) { runOut = null } }
}

@Composable
fun JobDialog(vm: MainViewModel, title: String, id: String, onClose: () -> Unit) {
    var text by remember { mutableStateOf("") }
    var done by remember { mutableStateOf(false) }
    LaunchedEffect(id) {
        var off = 0
        repeat(600) {
            try {
                val r = vm.aGet("/api/server/job?id=$id&off=$off")
                text += ANSI.replace(r.optString("text"), "")
                off = r.optInt("off", off)
                if (r.optJSONObject("job")?.optBoolean("done") == true || !r.optBoolean("ok")) {
                    if (!r.optBoolean("ok")) text += "\n" + r.optString("msg")
                    done = true; return@LaunchedEffect
                }
            } catch (e: Exception) { text += "\n(${errText(e)})"; done = true; return@LaunchedEffect }
            delay(1000)
        }
    }
    AlertDialog(onDismissRequest = onClose, title = { Text(title) },
        text = {
            Column(Modifier.heightIn(max = 460.dp).verticalScroll(rememberScrollState())) {
                Text(text.ifBlank { "⏳ …" }, fontFamily = FontFamily.Monospace, fontSize = 12.sp)
                if (!done) Text("⏳ σε εξέλιξη…", color = Grey, fontSize = 12.sp)
            }
        },
        confirmButton = { TextButton(onClick = onClose) { Text("Κλείσιμο") } })
}

@OptIn(ExperimentalLayoutApi::class)
@Composable
fun UserDialog(vm: MainViewModel, u: JSONObject, m: JSONObject, onDone: (Boolean) -> Unit) {
    val scope = rememberCoroutineScope()
    val isNew = u.optString("id").isBlank()
    val isAdmin = m.optBoolean("admin")
    val roles = m.optJSONArray("roles").objs()
    val mods = m.optJSONArray("modules").objs()
    var name by remember { mutableStateOf(u.optString("name")) }
    var role by remember { mutableStateOf(u.optString("role", "site_engineer")) }
    var active by remember { mutableStateOf(u.optBoolean("active", true)) }
    var pw by remember { mutableStateOf("") }
    var showPw by remember { mutableStateOf(isNew) }
    var phone by remember { mutableStateOf(u.optString("phone")) }
    var email by remember { mutableStateOf(u.optString("email")) }
    var fullName by remember { mutableStateOf(u.optString("full_name")) }
    var title by remember { mutableStateOf(u.optString("title")) }
    var allMods by remember { mutableStateOf(u.isNull("mods") || !u.has("mods")) }
    val sel = remember { androidx.compose.runtime.mutableStateListOf<String>().apply { addAll(u.optJSONArray("mods").strs()) } }
    var roleOpen by remember { mutableStateOf(false) }
    var err by remember { mutableStateOf("") }
    var busy by remember { mutableStateOf(false) }
    var askDel by remember { mutableStateOf(false) }

    fun genPw(): String {
        val a = "abcdefghjkmnpqrstuvwxyzABCDEFGHJKLMNPQRSTUVWXYZ23456789"
        val r = java.security.SecureRandom()
        return (1..10).map { a[r.nextInt(a.length)] }.joinToString("")
    }

    Dialog(onDismissRequest = { onDone(false) }, properties = DialogProperties(usePlatformDefaultWidth = false)) {
        Card(Modifier.fillMaxWidth(0.94f).padding(vertical = 24.dp)) {
            Column(Modifier.padding(16.dp).verticalScroll(rememberScrollState()), verticalArrangement = Arrangement.spacedBy(10.dp)) {
                Text(if (isNew) "➕ Νέος χρήστης" else "✏ ${u.optString("name")}", fontWeight = FontWeight.Bold, fontSize = 19.sp)
                OutlinedTextField(name, { name = it }, Modifier.fillMaxWidth(), label = { Text("👤 Όνομα χρήστη (για είσοδο)") }, singleLine = true,
                    placeholder = { Text("π.χ. nikkpap") })
                OutlinedTextField(fullName, { fullName = it }, Modifier.fillMaxWidth(), label = { Text("Ονοματεπώνυμο") }, singleLine = true,
                    placeholder = { Text("π.χ. Νικόλαος Παρίδης") })
                OutlinedTextField(title, { title = it }, Modifier.fillMaxWidth(), label = { Text("Τίτλος / θέση") }, singleLine = true,
                    placeholder = { Text("π.χ. Site Manager") })
                Box {
                    OutlinedButton(onClick = { roleOpen = true }, Modifier.fillMaxWidth()) {
                        Text("Ρόλος: " + (roles.firstOrNull { it.optString("key") == role }?.optString("label") ?: role))
                    }
                    DropdownMenu(roleOpen, { roleOpen = false }) {
                        roles.forEach { r ->
                            DropdownMenuItem(text = { Text(r.optString("label")) }, onClick = { role = r.optString("key"); roleOpen = false })
                        }
                    }
                }
                OutlinedTextField(pw, { pw = it }, Modifier.fillMaxWidth(), singleLine = true,
                    label = { Text(if (isNew) "🔑 Κωδικός" else "🔑 Νέος κωδικός (κενό = μένει ο ίδιος)") },
                    supportingText = { Text(m.optString("secret_hint"), fontSize = 12.sp) },
                    visualTransformation = if (showPw) VisualTransformation.None else PasswordVisualTransformation(),
                    keyboardOptions = KeyboardOptions(keyboardType = KeyboardType.Password),
                    trailingIcon = { TextButton(onClick = { showPw = !showPw }) { Text(if (showPw) "🙈" else "👁") } })
                TextButton(onClick = { pw = genPw(); showPw = true }) { Text("🎲 Τυχαίος κωδικός") }
                Row(verticalAlignment = Alignment.CenterVertically) {
                    Switch(active, { active = it }); Spacer(Modifier.width(8.dp)); Text(if (active) "Ενεργός" else "⏸ Ανενεργός (δεν μπαίνει)")
                }
                OutlinedTextField(phone, { phone = it }, Modifier.fillMaxWidth(), label = { Text("📞 Τηλέφωνο") }, singleLine = true,
                    keyboardOptions = KeyboardOptions(keyboardType = KeyboardType.Phone))
                OutlinedTextField(email, { email = it }, Modifier.fillMaxWidth(), label = { Text("✉ Email") }, singleLine = true,
                    keyboardOptions = KeyboardOptions(keyboardType = KeyboardType.Email))
                if (isAdmin && role != "admin" && mods.isNotEmpty()) {
                    Text("🧩 Modules που χρησιμοποιεί", fontWeight = FontWeight.Bold)
                    Row(verticalAlignment = Alignment.CenterVertically) {
                        Switch(allMods, { allMods = it }); Spacer(Modifier.width(8.dp)); Text("Όλα (και όσα έρθουν)")
                    }
                    if (!allMods) mods.forEach { md ->
                        val k = md.optString("key")
                        Row(verticalAlignment = Alignment.CenterVertically, modifier = Modifier.clickable {
                            if (k in sel) sel.remove(k) else sel.add(k)
                        }) {
                            Checkbox(k in sel, { if (it) sel.add(k) else sel.remove(k) })
                            Text(md.optString("title"), fontSize = 14.sp)
                        }
                    }
                }
                if (err.isNotBlank()) Text("✖ $err", color = Red, fontWeight = FontWeight.Bold)
                FlowRow(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                    Button(enabled = !busy && name.isNotBlank(), onClick = {
                        busy = true; err = ""
                        scope.launch {
                            try {
                                val b = JSONObject().put("id", u.optString("id")).put("name", name.trim()).put("role", role)
                                    .put("active", active).put("phone", phone).put("email", email)
                                    .put("full_name", fullName.trim()).put("title", title.trim())
                                if (pw.isNotBlank()) b.put("password", pw)
                                if (isAdmin) b.put("mods", if (allMods || role == "admin") JSONObject.NULL else JSONArray(sel.toList()))
                                val r = vm.aPost("/api/users/save", b)
                                if (r.optBoolean("ok")) {
                                    vm.message = MainViewModel.UiMsg(r.optString("msg") +
                                        if (pw.isNotBlank()) " · στείλε του/της τον κωδικό" else "")
                                    onDone(true)
                                } else err = r.optString("msg")
                            } catch (e: Exception) { err = errText(e) }
                            busy = false
                        }
                    }) { Text("✔ Αποθήκευση") }
                    OutlinedButton(onClick = { onDone(false) }) { Text("Άκυρο") }
                    if (!isNew) TextButton(onClick = { askDel = true }) { Text("🗑 Διαγραφή", color = Red) }
                }
            }
        }
    }
    if (askDel) AlertDialog(onDismissRequest = { askDel = false }, title = { Text("Διαγραφή χρήστη;") },
        text = { Text("«${u.optString("name")}» – οι εγγραφές του/της μένουν. Οι συσκευές του/της βγαίνουν.") },
        confirmButton = {
            TextButton(onClick = {
                askDel = false
                scope.launch {
                    try {
                        val r = vm.aPost("/api/users/delete", JSONObject().put("id", u.optString("id")))
                        vm.message = MainViewModel.UiMsg(r.optString("msg"))
                        if (r.optBoolean("ok")) onDone(true)
                    } catch (e: Exception) { err = errText(e) }
                }
            }) { Text("🗑 Διαγραφή", color = Red) }
        },
        dismissButton = { TextButton(onClick = { askDel = false }) { Text("Άκυρο") } })
}

@Composable
fun DevicesCard(vm: MainViewModel) {
    val scope = rememberCoroutineScope()
    var list by remember { mutableStateOf<List<JSONObject>?>(null) }
    var reload by remember { mutableIntStateOf(0) }
    var open by remember { mutableStateOf(false) }
    LaunchedEffect(reload, open) {
        if (open) list = try { vm.aGet("/api/devices").optJSONArray("devices").objs() } catch (_: Exception) { emptyList() }
    }
    SectionCard("📱 Συσκευές") {
        if (!open) OutlinedButton(onClick = { open = true }) { Text("Εμφάνιση συσκευών") }
        else {
            val l = list
            if (l == null) CircularProgressIndicator()
            else if (l.isEmpty()) Text("Καμία", color = Grey)
            else l.take(40).forEach { d ->
                Row(verticalAlignment = Alignment.CenterVertically) {
                    Column(Modifier.weight(1f)) {
                        Text((if (d.optBoolean("revoked")) "⛔ " else if (d.optBoolean("online")) "🟢 " else "⚪ ") +
                            d.optString("name").ifBlank { d.optString("kind") }, fontWeight = FontWeight.Bold, maxLines = 1,
                            overflow = TextOverflow.Ellipsis)
                        Text("${d.optString("user")} · ${d.optString("model")}", fontSize = 12.sp, color = Grey, maxLines = 1,
                            overflow = TextOverflow.Ellipsis)
                    }
                    val rev = d.optBoolean("revoked")
                    TextButton(onClick = {
                        scope.launch {
                            try {
                                val r = vm.aPost("/api/devices/revoke", JSONObject().put("id", d.optString("id")).put("on", !rev))
                                vm.message = MainViewModel.UiMsg(r.optString("msg")); reload++
                            } catch (e: Exception) { vm.message = MainViewModel.UiMsg("✖ " + errText(e)) }
                        }
                    }) { Text(if (rev) "✔ Επαναφορά" else "⛔ Ακύρωση", color = if (rev) Green else Red) }
                }
                HorizontalDivider()
            }
        }
    }
}

@SuppressLint("SetJavaScriptEnabled")
@OptIn(ExperimentalLayoutApi::class)
@Composable
fun CloudCard(vm: MainViewModel) {
    val scope = rememberCoroutineScope()
    val ctx = LocalContext.current
    var st by remember { mutableStateOf<JSONObject?>(null) }
    var reload by remember { mutableIntStateOf(0) }
    var authUrl by remember { mutableStateOf<String?>(null) }
    var authKind by remember { mutableStateOf("onedrive") }
    var pasteMode by remember { mutableStateOf(false) }
    var pasted by remember { mutableStateOf("") }
    var busy by remember { mutableStateOf("") }
    var backups by remember { mutableStateOf<List<JSONObject>?>(null) }
    var askRestore by remember { mutableStateOf<String?>(null) }
    var root by remember { mutableStateOf("SiteLeader") }
    LaunchedEffect(reload) { st = try { vm.aGet("/api/cloud") } catch (_: Exception) { null } }
    fun toast(t: String) { vm.message = MainViewModel.UiMsg(t) }

    fun finish(url: String) {
        authUrl = null; pasteMode = false; busy = "⏳ Ο server ελέγχει τη σύνδεση (έως 2΄)…"
        scope.launch {
            try {
                val r = vm.aPost("/api/cloud/auth/finish", JSONObject().put("url", url).put("root", root), 180000)
                toast((if (r.optBoolean("ok")) "✅ " else "✖ ") + r.optString("msg"))
            } catch (e: Exception) { toast("✖ " + errText(e)) }
            busy = ""; reload++
        }
    }

    fun start(kind: String) {
        authKind = kind; busy = "⏳ Προετοιμασία…"
        scope.launch {
            try {
                val r = vm.aPost("/api/cloud/auth/start", JSONObject().put("kind", kind), 240000)
                if (r.optBoolean("ok")) {
                    if (kind == "onedrive") authUrl = r.optString("url")
                    else { pasteMode = true; openUrl(ctx, r.optString("url")) }     // Google: μόνο σε κανονικό browser
                } else toast("✖ " + r.optString("msg"))
            } catch (e: Exception) { toast("✖ " + errText(e)) }
            busy = ""
        }
    }

    SectionCard("☁ Cloud αρχείων (OneDrive / Google Drive)") {
        val s = st
        if (s == null) Text("—", color = Grey)
        else {
            KV("Κατάσταση", if (s.optBoolean("on")) "✔ ${s.optString("state")}" else "— δεν είναι συνδεδεμένο")
            if (s.optString("account").isNotBlank()) KV("Λογαριασμός", s.optString("account"))
            if (s.optString("root").isNotBlank()) KV("Φάκελος", s.optString("root"))
            if (s.optInt("pending") > 0) KV("Σε αναμονή", s.optInt("pending").toString())
            if (s.optString("state") == "err" && s.optString("msg").isNotBlank()) Text("⚠ " + s.optString("msg"), color = Orange, fontSize = 13.sp)
        }
        if (busy.isNotBlank()) Text(busy, fontWeight = FontWeight.Bold)
        OutlinedTextField(root, { root = it }, Modifier.fillMaxWidth(), singleLine = true, label = { Text("Φάκελος στο cloud") })
        FlowRow(horizontalArrangement = Arrangement.spacedBy(6.dp)) {
            Button(enabled = busy.isBlank(), onClick = { start("onedrive") }) { Text("🔗 OneDrive") }
            OutlinedButton(enabled = busy.isBlank(), onClick = { start("drive") }) { Text("🔗 Google Drive") }
            if (s?.optBoolean("on") == true) {
                OutlinedButton(onClick = {
                    scope.launch { try { toast(vm.aPost("/api/cloud/now", JSONObject()).optString("msg")) } catch (e: Exception) { toast("✖ " + errText(e)) } }
                }) { Text("⬆ Ανέβασμα τώρα") }
                OutlinedButton(onClick = {
                    scope.launch {
                        backups = try { vm.aPost("/api/cloud/backups", JSONObject(), 60000).optJSONArray("backups").objs() } catch (_: Exception) { emptyList() }
                    }
                }) { Text("♻ Backups στο cloud") }
                TextButton(onClick = {
                    scope.launch { try { toast(vm.aPost("/api/cloud/off", JSONObject()).optString("msg")); reload++ } catch (e: Exception) { toast("✖ " + errText(e)) } }
                }) { Text("■ Διακοπή", color = Red) }
            }
        }
        if (pasteMode) {
            Text("Google Drive: κάνε login στον browser και πάτα «Allow». Ο browser θα δείξει σελίδα «localhost» που δεν ανοίγει – " +
                "αντέγραψε ΟΛΗ τη διεύθυνση από πάνω και κόλλησέ τη εδώ:", fontSize = 13.sp)
            OutlinedTextField(pasted, { pasted = it }, Modifier.fillMaxWidth(), label = { Text("http://localhost:53682/?…code=…") })
            Button(enabled = pasted.contains("code="), onClick = { finish(pasted) }) { Text("✔ Ολοκλήρωση σύνδεσης") }
        }
        backups?.let { bl ->
            if (bl.isEmpty()) Text("Κανένα backup στο cloud", color = Grey)
            bl.take(15).forEach { b ->
                Row(verticalAlignment = Alignment.CenterVertically) {
                    Text(b.optString("name"), fontSize = 13.sp, modifier = Modifier.weight(1f), maxLines = 2, overflow = TextOverflow.Ellipsis)
                    TextButton(onClick = { askRestore = b.optString("name") }) { Text("♻") }
                }
            }
        }
    }
    authUrl?.let { u ->
        Dialog(onDismissRequest = { authUrl = null }, properties = DialogProperties(usePlatformDefaultWidth = false)) {
            Card(Modifier.fillMaxWidth().fillMaxHeight(0.92f).padding(8.dp)) {
                Column {
                    Row(Modifier.fillMaxWidth().padding(8.dp), verticalAlignment = Alignment.CenterVertically) {
                        Text("☁ Login ${if (authKind == "onedrive") "OneDrive" else "Google"} → «Αποδοχή»", fontWeight = FontWeight.Bold,
                            modifier = Modifier.weight(1f))
                        TextButton(onClick = { authUrl = null }) { Text("✖") }
                    }
                    AndroidView(modifier = Modifier.fillMaxSize(), factory = { c ->
                        WebView(c).apply {
                            settings.javaScriptEnabled = true
                            settings.domStorageEnabled = true
                            webViewClient = object : WebViewClient() {
                                fun hit(url: String?): Boolean {
                                    val x = url ?: return false
                                    if ((x.startsWith("http://localhost:53682") || x.startsWith("http://127.0.0.1:53682")) && x.contains("code=")) {
                                        stopLoading(); finish(x); return true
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
    askRestore?.let { n ->
        AlertDialog(onDismissRequest = { askRestore = null }, title = { Text("♻ Επαναφορά;") },
            text = { Text("Επαναφορά από «$n»; Τα τωρινά δεδομένα του server αντικαθίστανται (κρατιέται αντίγραφο ασφαλείας).") },
            confirmButton = {
                TextButton(onClick = {
                    askRestore = null
                    scope.launch {
                        try { toast(vm.aPost("/api/cloud/restore", JSONObject().put("name", n), 600000).optString("msg")); vm.refresh() }
                        catch (e: Exception) { toast("✖ " + errText(e)) }
                    }
                }) { Text("♻ Επαναφορά", color = Red) }
            },
            dismissButton = { TextButton(onClick = { askRestore = null }) { Text("Άκυρο") } })
    }
}

/** 🔑 Αλλαγή του δικού μου κωδικού (όλοι οι ρόλοι). */
@Composable
fun MyPasswordCard(vm: MainViewModel) {
    val scope = rememberCoroutineScope()
    var open by remember { mutableStateOf(false) }
    var old by remember { mutableStateOf("") }
    var new1 by remember { mutableStateOf("") }
    var new2 by remember { mutableStateOf("") }
    var msg by remember { mutableStateOf("") }
    SectionCard("🔑 Ο κωδικός μου") {
        if (!open) OutlinedButton(onClick = { open = true }) { Text("Αλλαγή κωδικού") }
        else {
            OutlinedTextField(old, { old = it }, Modifier.fillMaxWidth(), label = { Text("Τρέχων κωδικός") }, singleLine = true,
                visualTransformation = PasswordVisualTransformation(), keyboardOptions = KeyboardOptions(keyboardType = KeyboardType.Password))
            OutlinedTextField(new1, { new1 = it }, Modifier.fillMaxWidth(), label = { Text("Νέος κωδικός") }, singleLine = true,
                supportingText = { Text("PIN 4–8 ψηφία ή κωδικός 6+ χαρακτήρων", fontSize = 12.sp) },
                visualTransformation = PasswordVisualTransformation(), keyboardOptions = KeyboardOptions(keyboardType = KeyboardType.Password))
            OutlinedTextField(new2, { new2 = it }, Modifier.fillMaxWidth(), label = { Text("Ξανά ο νέος") }, singleLine = true,
                visualTransformation = PasswordVisualTransformation(), keyboardOptions = KeyboardOptions(keyboardType = KeyboardType.Password),
                isError = new2.isNotEmpty() && new2 != new1)
            if (msg.isNotBlank()) Text(msg, fontWeight = FontWeight.Bold)
            Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                Button(enabled = old.isNotBlank() && new1.isNotBlank() && new1 == new2, onClick = {
                    scope.launch {
                        msg = try {
                            val r = vm.aPost("/api/me/password", JSONObject().put("old", old).put("new", new1))
                            if (r.optBoolean("ok")) { open = false; old = ""; new1 = ""; new2 = "" }
                            r.optString("msg")
                        } catch (e: Exception) { "✖ " + errText(e) }
                        vm.message = MainViewModel.UiMsg(msg)
                    }
                }) { Text("✔ Αλλαγή") }
                TextButton(onClick = { open = false }) { Text("Άκυρο") }
            }
        }
    }
}

/** 👤 Το προφίλ μου: ονοματεπώνυμο + τίτλος από τον λογαριασμό (αντί για χειροκίνητο «Το όνομά σου») */
@Composable
fun ProfileCard(vm: MainViewModel) {
    val scope = rememberCoroutineScope()
    val me = vm.me
    var open by remember { mutableStateOf(false) }
    var fn by remember(me.fullName) { mutableStateOf(me.fullName) }
    var ti by remember(me.title) { mutableStateOf(me.title) }
    SectionCard("👤 Εγώ") {
        Text(me.fullName.ifBlank { me.name }, fontWeight = FontWeight.Bold, fontSize = 18.sp)
        Text(listOf(me.title, me.label).filter { it.isNotBlank() }.joinToString(" · ") +
            "  ·  χρήστης: ${me.name}", fontSize = 13.sp, color = MaterialTheme.colorScheme.onSurfaceVariant)
        if (me.fullName.isBlank()) Text("Γράψε ονοματεπώνυμο & τίτλο – φαίνονται στο μενού και στο «✍ ποιος έγραψε».", fontSize = 12.sp)
        if (!open) OutlinedButton(onClick = { open = true }) { Text("✏ Ονοματεπώνυμο & τίτλος") }
        else {
            OutlinedTextField(fn, { fn = it }, Modifier.fillMaxWidth(), singleLine = true,
                label = { Text("Ονοματεπώνυμο") }, placeholder = { Text("π.χ. Νικόλαος Παρίδης") })
            OutlinedTextField(ti, { ti = it }, Modifier.fillMaxWidth(), singleLine = true,
                label = { Text("Τίτλος / θέση") }, placeholder = { Text("π.χ. Site Manager") })
            Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                Button(onClick = {
                    scope.launch {
                        val m = try {
                            val r = vm.aPost("/api/me/profile", JSONObject().put("full_name", fn.trim()).put("title", ti.trim()))
                            if (r.optBoolean("ok")) { open = false; vm.refresh(); "✔ Αποθηκεύτηκε" } else "✖ " + r.optString("msg")
                        } catch (e: Exception) { "✖ " + errText(e) }
                        vm.message = MainViewModel.UiMsg(m)
                    }
                }) { Text("✔ Αποθήκευση") }
                TextButton(onClick = { open = false }) { Text("Άκυρο") }
            }
        }
    }
}
