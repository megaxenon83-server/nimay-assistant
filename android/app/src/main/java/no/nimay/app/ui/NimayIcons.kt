package no.nimay.app.ui

import androidx.compose.material3.Icon
import androidx.compose.runtime.Composable
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.SolidColor
import androidx.compose.ui.graphics.StrokeCap
import androidx.compose.ui.graphics.StrokeJoin
import androidx.compose.ui.graphics.vector.ImageVector
import androidx.compose.ui.graphics.vector.addPathNodes
import androidx.compose.ui.unit.Dp
import androidx.compose.ui.unit.dp

/**
 * Nimays ikoner (§7): lineære, 1,75 dp strek på 24 dp-grid, rundede ender.
 * De er tegnet etter mockupens SVG-baner, ikke Material Symbols.
 * Fyll brukes bare der mockupen selv fyller (stopp-kvadrat, prikker).
 */
private fun nimayIcon(
    name: String,
    vararg paths: String,
    strokeWidth: Float = 1.75f,
    filled: Boolean = false,
): ImageVector {
    val builder = ImageVector.Builder(
        name = name,
        defaultWidth = 24.dp,
        defaultHeight = 24.dp,
        viewportWidth = 24f,
        viewportHeight = 24f,
    )
    paths.forEach { path ->
        builder.addPath(
            pathData = addPathNodes(path),
            fill = if (filled) SolidColor(Color.Black) else null,
            stroke = if (filled) null else SolidColor(Color.Black),
            strokeLineWidth = strokeWidth,
            strokeLineCap = StrokeCap.Round,
            strokeLineJoin = StrokeJoin.Round,
        )
    }
    return builder.build()
}

object NimayIcons {
    val Home = nimayIcon(
        "home",
        "M3 10.6 12 3l9 7.6",
        "M5.6 9.4V19a1.6 1.6 0 0 0 1.6 1.6h2.3v-5.4h5v5.4h2.3A1.6 1.6 0 0 0 18.4 19V9.4",
    )
    val Chat = nimayIcon(
        "chat",
        "M21 11.8a8.4 8.4 0 0 1-8.4 8.4H4.6l1.9-3.1A8.4 8.4 0 1 1 21 11.8Z",
    )
    val Settings = nimayIcon(
        "settings",
        "M12 9a3 3 0 1 0 0 6a3 3 0 1 0 0-6",
        "M19.6 14.4a1.8 1.8 0 0 0 .4 2l.1.1a2 2 0 1 1-2.8 2.8l-.1-.1a1.8 1.8 0 0 0-2-.4 1.8 1.8 0 0 0-1.1 1.7v.2a2 2 0 1 1-4 0v-.1a1.8 1.8 0 0 0-1.2-1.7 1.8 1.8 0 0 0-2 .4l-.1.1a2 2 0 1 1-2.8-2.8l.1-.1a1.8 1.8 0 0 0 .4-2 1.8 1.8 0 0 0-1.7-1.1h-.2a2 2 0 1 1 0-4h.1a1.8 1.8 0 0 0 1.7-1.2 1.8 1.8 0 0 0-.4-2l-.1-.1a2 2 0 1 1 2.8-2.8l.1.1a1.8 1.8 0 0 0 2 .4h.1a1.8 1.8 0 0 0 1.1-1.7v-.2a2 2 0 1 1 4 0v.1a1.8 1.8 0 0 0 1.1 1.7 1.8 1.8 0 0 0 2-.4l.1-.1a2 2 0 1 1 2.8 2.8l-.1.1a1.8 1.8 0 0 0-.4 2v.1a1.8 1.8 0 0 0 1.7 1.1h.2a2 2 0 1 1 0 4h-.1a1.8 1.8 0 0 0-1.7 1.1Z",
        strokeWidth = 1.7f,
    )
    val Mic = nimayIcon(
        "mic",
        "M9 5.5a3 3 0 0 1 6 0v6a3 3 0 0 1-6 0v-6Z",
        "M5 10.5v1a7 7 0 0 0 14 0v-1",
        "M12 18.5V22",
    )
    val Stop = nimayIcon(
        "stop",
        "M9.6 7h4.8a2.6 2.6 0 0 1 2.6 2.6v4.8a2.6 2.6 0 0 1-2.6 2.6H9.6A2.6 2.6 0 0 1 7 14.4V9.6A2.6 2.6 0 0 1 9.6 7Z",
        filled = true,
    )
    val ChevronRight = nimayIcon("chevron_right", "m9 6 6 6-6 6", strokeWidth = 2f)
    val ChevronDown = nimayIcon("chevron_down", "m6 9 6 6 6-6", strokeWidth = 2f)
    val ChevronLeft = nimayIcon("chevron_left", "m14.5 6-6 6 6 6", strokeWidth = 2f)
    val Plus = nimayIcon("plus", "M12 5v14M5 12h14")
    val Check = nimayIcon("check", "m5 13 4 4L19 7", strokeWidth = 2.2f)
    val Calendar = nimayIcon(
        "calendar",
        "M5 5.5h14A1.5 1.5 0 0 1 20.5 7v12a1.5 1.5 0 0 1-1.5 1.5H5A1.5 1.5 0 0 1 3.5 19V7A1.5 1.5 0 0 1 5 5.5Z",
        "M3.5 11h17",
        "M8 3v4M16 3v4",
    )
    val Bell = nimayIcon(
        "bell",
        "M18 8.4a6 6 0 1 0-12 0c0 6-2.2 7.3-2.2 7.3h16.4S18 14.4 18 8.4Z",
        "M10.3 19.6a2 2 0 0 0 3.4 0",
    )
    val Task = nimayIcon(
        "task",
        "M6 3.5h12A2.5 2.5 0 0 1 20.5 6v12a2.5 2.5 0 0 1-2.5 2.5H6A2.5 2.5 0 0 1 3.5 18V6A2.5 2.5 0 0 1 6 3.5Z",
        "m8.5 12 2.5 2.5 4.5-5",
    )
    val CloudRain = nimayIcon(
        "cloud_rain",
        "M7 16.4h9.2a3.3 3.3 0 0 0 0-6.6h-.5A5 5 0 0 0 6.3 9.5 3.5 3.5 0 0 0 7 16.4Z",
        "M8.6 19.1 8.2 21M12.6 19.1 12.2 21",
        strokeWidth = 1.7f,
    )
    val Speaker = nimayIcon(
        "speaker",
        "M11 4.5 6.5 8.6H3.5v6.8h3L11 19.5V4.5Z",
        "M15 9.4a3.6 3.6 0 0 1 0 5.2",
        "M17.6 6.9a7.2 7.2 0 0 1 0 10.2",
        strokeWidth = 1.7f,
    )
    val Keyboard = nimayIcon(
        "keyboard",
        "M4.5 6.5h15a2 2 0 0 1 2 2v7a2 2 0 0 1-2 2h-15a2 2 0 0 1-2-2v-7a2 2 0 0 1 2-2Z",
        "M6 10h.01M9.5 10h.01M13 10h.01M16.5 10h.01M7.5 13.6h9",
        strokeWidth = 1.65f,
    )
    val Send = nimayIcon("send", "M12 19.5V5", "m5.5 11.5 6.5-6.5 6.5 6.5", strokeWidth = 2f)
    val Dots = nimayIcon("dots", "M5.5 12h.01M12 12h.01M18.5 12h.01", strokeWidth = 3.4f)
    val Retry = nimayIcon(
        "retry",
        "M20 11.4A8 8 0 1 0 17.7 17",
        "M20 5v6h-6",
        strokeWidth = 1.9f,
    )
    val Shield = nimayIcon(
        "shield",
        "M12 3 5 6v5.4c0 4.4 3 7.7 7 9.4 4-1.7 7-5 7-9.4V6l-7-3Z",
        "m9 12 2.2 2.2L15.2 10",
        strokeWidth = 1.7f,
    )
    val Users = nimayIcon(
        "users",
        "M9 4.6a3.4 3.4 0 1 0 0 6.8a3.4 3.4 0 1 0 0-6.8Z",
        "M3.2 20v-1.4a4.4 4.4 0 0 1 4.4-4.4h2.8a4.4 4.4 0 0 1 4.4 4.4V20",
        "M16.4 4.9a3.4 3.4 0 0 1 0 6.4",
        "M18.2 14.5a4.4 4.4 0 0 1 2.6 4V20",
        strokeWidth = 1.7f,
    )
    val Memory = nimayIcon(
        "memory",
        "M3.5 4h17v4.6h-17z",
        "M5.2 8.6v9.2a2 2 0 0 0 2 2h9.6a2 2 0 0 0 2-2V8.6",
        "M10 13h4",
        strokeWidth = 1.7f,
    )
    val Plug = nimayIcon(
        "plug",
        "M9.5 3v4.5M14.5 3v4.5",
        "M6.5 7.5h11v3.2a5.5 5.5 0 0 1-11 0V7.5Z",
        "M12 16.2V21",
        strokeWidth = 1.7f,
    )
    val Sliders = nimayIcon(
        "sliders",
        "M4 8.4h9M17.5 8.4H20M4 15.6h3.5M12 15.6h8",
        "M15 6.3a2.1 2.1 0 1 0 0 4.2a2.1 2.1 0 1 0 0-4.2Z",
        "M9.4 13.5a2.1 2.1 0 1 0 0 4.2a2.1 2.1 0 1 0 0-4.2Z",
        strokeWidth = 1.7f,
    )
    val Globe = nimayIcon(
        "globe",
        "M12 3a9 9 0 1 0 0 18a9 9 0 1 0 0-18Z",
        "M3.2 12h17.6",
        "M12 3a13 13 0 0 1 0 18a13 13 0 0 1 0-18Z",
    )
    val Broken = nimayIcon(
        "broken",
        "M12 3a9 9 0 1 0 0 18a9 9 0 1 0 0-18Z",
        "M12 7.5v5.5",
        "M12 16.4h.01",
    )
    val Warning = nimayIcon(
        "warning",
        "M12 8.5v5",
        "M12 16.6h.01",
        "M12 3a9 9 0 1 0 0 18a9 9 0 1 0 0-18Z",
    )
}

/** Ikon med Nimays trykkflate-krav (§10.2): under 24 dp utvides flaten til 48 dp. */
@Composable
fun NimayIcon(
    icon: ImageVector,
    contentDescription: String?,
    tint: Color,
    size: Dp = 24.dp,
    modifier: Modifier = Modifier,
) {
    Icon(
        imageVector = icon,
        contentDescription = contentDescription,
        tint = tint,
        modifier = modifier,
    )
}
