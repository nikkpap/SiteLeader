package gr.nikkpap.siteleader.ui

import android.graphics.Bitmap
import android.graphics.BitmapFactory
import androidx.compose.foundation.Canvas
import androidx.compose.foundation.gestures.detectTapGestures
import androidx.compose.foundation.gestures.detectTransformGestures
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.padding
import androidx.compose.material3.CircularProgressIndicator
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableFloatStateOf
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.geometry.Offset
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.asImageBitmap
import androidx.compose.ui.graphics.drawscope.Stroke
import androidx.compose.ui.graphics.drawscope.withTransform
import androidx.compose.ui.graphics.nativeCanvas
import androidx.compose.ui.input.pointer.pointerInput
import androidx.compose.ui.unit.IntSize
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import gr.nikkpap.siteleader.data.PlanPin
import gr.nikkpap.siteleader.data.ProjectV
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.withContext

// ════════════════════════════ 🗺 ΚΑΤΟΨΗ ΠΡΟΟΔΟΥ ════════════════════════════
// Nikolaos K. Paridis (aka nikkpap) · ALU DEV TEAM

fun planColor(pct: Double, started: Boolean): Color {
    if (!started) return Color(0xFF9AA5B1)
    val p = pct.coerceIn(0.0, 100.0)
    if (p >= 100) return Color(0xFF1E8449)
    return if (p < 50) {
        val t = (p / 50).toFloat()
        Color(231 + ((243 - 231) * t).toInt(), 76 + ((156 - 76) * t).toInt(), 60 + ((18 - 60) * t).toInt())
    } else {
        val t = ((p - 50) / 50).toFloat()
        Color(243 + ((39 - 243) * t).toInt(), 156 + ((174 - 156) * t).toInt(), 18 + ((96 - 18) * t).toInt())
    }
}

@Composable
fun PlanScreen(vm: MainViewModel, p: ProjectV, openPin: (PlanPin) -> Unit) {
    val plan = p.plan
    if (plan == null) {
        Column(Modifier.padding(16.dp)) {
            GuideCard("🗺 Δεν υπάρχει ακόμα κάτοψη. Τη βάζει ο Site Manager στο PC (καρτέλα «🗺 Κάτοψη») με ένα σημείο για κάθε θέση/ζώνη.")
        }
        return
    }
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
    var scale by remember { mutableFloatStateOf(1f) }
    var offset by remember { mutableStateOf(Offset.Zero) }
    var box by remember { mutableStateOf(IntSize.Zero) }
    val b = bmp
    Column(Modifier.fillMaxSize()) {
        Text("🗺 ${plan.pins.size} σημεία · πάτα ένα σημείο για τις εργασίες · δύο δάχτυλα = zoom",
            fontSize = 13.sp, color = Grey, modifier = Modifier.padding(horizontal = 12.dp, vertical = 6.dp))
        Box(Modifier.fillMaxWidth().weight(1f), contentAlignment = Alignment.Center) {
            when {
                err -> Text("✖ Η κάτοψη δεν κατέβηκε (χωρίς σύνδεση;)")
                b == null -> CircularProgressIndicator()
                else -> {
                    val img = remember(b) { b.asImageBitmap() }
                    Canvas(
                        Modifier.fillMaxSize()
                            .pointerInput(Unit) {
                                detectTransformGestures { _, pan, zoom, _ ->
                                    scale = (scale * zoom).coerceIn(1f, 8f)
                                    offset += pan
                                }
                            }
                            .pointerInput(plan, scale, offset) {
                                detectTapGestures { tap ->
                                    val fit = minOf(size.width.toFloat() / b.width, size.height.toFloat() / b.height)
                                    val dx = (size.width - b.width * fit) / 2
                                    val dy = (size.height - b.height * fit) / 2
                                    val cx = size.width / 2f; val cy = size.height / 2f
                                    val k = fit * b.width / maxOf(1, plan.w)
                                    val rs = maxOf(plan.size * k * scale, 28f) * 1.3f
                                    val hit = plan.pins.map { pin ->
                                        val px = ((dx + pin.x * b.width * fit) - cx) * scale + cx + offset.x
                                        val py = ((dy + pin.y * b.height * fit) - cy) * scale + cy + offset.y
                                        pin to kotlin.math.hypot((px - tap.x).toDouble(), (py - tap.y).toDouble())
                                    }.minByOrNull { it.second }
                                    if (hit != null && hit.second < rs) openPin(hit.first)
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
                            val k = fit * b.width / maxOf(1, plan.w)          // κλίμακα από τα px του PC
                            val r = (plan.size * k).coerceAtLeast(8f / scale)
                            val paint = android.graphics.Paint().apply {
                                isAntiAlias = true; color = android.graphics.Color.WHITE
                                textAlign = android.graphics.Paint.Align.CENTER; isFakeBoldText = true; textSize = r * 0.62f
                            }
                            val lab = android.graphics.Paint(paint).apply { color = 0xFF1E3A5F.toInt(); textSize = r * 0.5f }
                            plan.pins.forEach { pin: PlanPin ->
                                val c = Offset(dx + pin.x * b.width * fit, dy + pin.y * b.height * fit)
                                if (pin.kind == "unit") {
                                    drawCircle(planColor(pin.pct, pin.started), r, c)
                                    drawCircle(Color.White, r, c, style = Stroke(width = r / 7))
                                } else {                       // εργασία / φάση / ελεύθερο σημείο: ρόμβος
                                    val rr = r * 1.4f
                                    val d = androidx.compose.ui.graphics.Path().apply {
                                        moveTo(c.x, c.y - rr); lineTo(c.x + rr, c.y); lineTo(c.x, c.y + rr); lineTo(c.x - rr, c.y); close()
                                    }
                                    drawPath(d, planColor(pin.pct, pin.started))
                                    drawPath(d, if (pin.kind == "free") Color(0xFF1E3A5F) else Color.White, style = Stroke(width = r / 7))
                                }
                                drawContext.canvas.nativeCanvas.drawText("${pin.pct.toInt()}%", c.x, c.y + r * 0.22f, paint)
                                val nm = pin.name.substringAfterLast('›').trim()
                                drawContext.canvas.nativeCanvas.drawText(nm, c.x, c.y + r * 1.75f, lab)
                            }
                        }
                    }
                }
            }
        }
        Text("● γκρι: δεν ξεκίνησε · κόκκινο → πράσινο: πρόοδος · σκούρο πράσινο: ολοκληρώθηκε",
            fontSize = 12.sp, color = Grey, modifier = Modifier.padding(12.dp))
    }
}
