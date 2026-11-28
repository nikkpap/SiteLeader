package gr.nikkpap.siteleader.ui

import android.app.Activity
import androidx.compose.foundation.isSystemInDarkTheme
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.darkColorScheme
import androidx.compose.material3.lightColorScheme
import androidx.compose.runtime.Composable
import androidx.compose.runtime.SideEffect
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.toArgb
import androidx.compose.ui.platform.LocalView
import androidx.core.view.WindowCompat

val Navy = Color(0xFF1E3A5F)
val Blue = Color(0xFF2E86DE)
val Green = Color(0xFF27AE60)
val Orange = Color(0xFFF39C12)
val Red = Color(0xFFE74C3C)
val Grey = Color(0xFF7F8C8D)
val Yellow = Color(0xFFFFF8E1)

fun statusColor(s: String): Color = when (s) { "done" -> Green; "progress" -> Orange; else -> Grey }
fun statusLabel(s: String): String = when (s) { "done" -> "Ολοκληρώθηκε"; "progress" -> "Σε εξέλιξη"; else -> "Δεν ξεκίνησε" }
fun statusIcon(s: String): String = when (s) { "done" -> "✔"; "progress" -> "◐"; else -> "○" }

private val Light = lightColorScheme(
    primary = Blue, onPrimary = Color.White, secondary = Navy, onSecondary = Color.White,
    background = Color(0xFFF3F5F9), onBackground = Color(0xFF14202E),
    surface = Color(0xFFF3F5F9), onSurface = Color(0xFF14202E),
    surfaceVariant = Color(0xFFE6EBF3), onSurfaceVariant = Color(0xFF4A5568),
    surfaceContainer = Color.White, surfaceContainerHigh = Color.White, surfaceContainerHighest = Color.White,
    surfaceContainerLow = Color(0xFFF8F9FC), surfaceContainerLowest = Color.White,
    primaryContainer = Color(0xFFDCE9FB), onPrimaryContainer = Color(0xFF0B2A50),
)
private val Dark = darkColorScheme(
    primary = Color(0xFF4DA3FF), onPrimary = Color.White, secondary = Color(0xFF8FB3DE), onSecondary = Color.Black,
    background = Color(0xFF0F131A), onBackground = Color(0xFFE6EBF5),
    surface = Color(0xFF0F131A), onSurface = Color(0xFFE6EBF5),
    surfaceVariant = Color(0xFF1E2533), onSurfaceVariant = Color(0xFF9AA5B8),
    surfaceContainer = Color(0xFF161B25), surfaceContainerHigh = Color(0xFF1A202B), surfaceContainerHighest = Color(0xFF1E2533),
    surfaceContainerLow = Color(0xFF131822), surfaceContainerLowest = Color(0xFF0B0E14),
    primaryContainer = Color(0xFF1C3A60), onPrimaryContainer = Color(0xFFDCE6FF),
)

@Composable
fun SiteTheme(theme: String, content: @Composable () -> Unit) {
    val dark = when (theme) { "dark" -> true; "light" -> false; else -> isSystemInDarkTheme() }
    val scheme = if (dark) Dark else Light
    val view = LocalView.current
    if (!view.isInEditMode) {
        SideEffect {
            val w = (view.context as? Activity)?.window ?: return@SideEffect
            val c = WindowCompat.getInsetsController(w, view)
            c.isAppearanceLightStatusBars = !dark
            c.isAppearanceLightNavigationBars = !dark
            w.decorView.setBackgroundColor(scheme.background.toArgb())
        }
    }
    MaterialTheme(colorScheme = scheme, content = content)
}
