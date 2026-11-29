package no.nimay.app.ui.components

import androidx.compose.animation.core.LinearEasing
import androidx.compose.animation.core.RepeatMode
import androidx.compose.animation.core.animateFloat
import androidx.compose.animation.core.infiniteRepeatable
import androidx.compose.animation.core.rememberInfiniteTransition
import androidx.compose.animation.core.tween
import androidx.compose.foundation.Canvas
import androidx.compose.foundation.layout.size
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.ui.Modifier
import androidx.compose.ui.geometry.CornerRadius
import androidx.compose.ui.geometry.Offset
import androidx.compose.ui.geometry.Size
import androidx.compose.ui.graphics.Brush
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.StrokeCap
import androidx.compose.ui.graphics.drawscope.Stroke
import androidx.compose.ui.unit.dp
import no.nimay.app.ui.theme.LocalReducedMotion
import no.nimay.app.ui.theme.NimayMotion
import no.nimay.app.ui.theme.NimayTheme
import no.nimay.app.voice.VoicePhase

/**
 * Én animert flate (§8.3, §11.2). Komponenten har ingen egen timer for
 * amplitude: den tegner bare det den får inn. Rotasjon finnes kun i ubestemte
 * arbeidsfaser, og stopper helt ved feil og hvile.
 */
@Composable
fun PhaseVisual(
    phase: VoicePhase,
    amplitude: Float,
    levels: List<Float>,
    modifier: Modifier = Modifier,
) {
    val colors = NimayTheme.colors
    val reduced = LocalReducedMotion.current

    val temperature = when (phase) {
        is VoicePhase.Listening, is VoicePhase.Speaking -> colors.rav
        is VoicePhase.Thinking -> colors.fjord
        is VoicePhase.Failed -> colors.leire
        is VoicePhase.Offline -> colors.neutral
        VoicePhase.Idle -> colors.neutral
    }
    val working = phase is VoicePhase.Thinking
    val speaking = phase is VoicePhase.Speaking
    val listening = phase is VoicePhase.Listening
    val failed = phase is VoicePhase.Failed
    val offline = phase is VoicePhase.Offline
    val idle = phase is VoicePhase.Idle

    val rotation: Float = if (working && !reduced) {
        val transition = rememberInfiniteTransition(label = "phase-spin")
        val angle by transition.animateFloat(
            initialValue = 0f,
            targetValue = 360f,
            animationSpec = infiniteRepeatable(
                animation = tween(NimayMotion.spin, easing = LinearEasing),
                repeatMode = RepeatMode.Restart,
            ),
            label = "phase-angle",
        )
        angle
    } else {
        0f
    }

    Canvas(modifier.size(196.dp)) {
        val center = Offset(size.width / 2f, size.height / 2f)
        val baseRadius = 66.dp.toPx()
        val amplitudeSwing = 8.dp.toPx()
        val glowRadius = 140.dp.toPx()

        val glowStrength = when {
            listening || speaking -> 1f
            working -> 0.8f
            idle -> 0.35f
            else -> 0.2f
        }
        drawCircle(
            brush = Brush.radialGradient(
                0f to temperature.copy(alpha = 0.11f * glowStrength),
                0.44f to temperature.copy(alpha = 0.04f * glowStrength),
                0.70f to Color.Transparent,
                center = center,
                radius = glowRadius,
            ),
            radius = glowRadius,
            center = center,
        )

        if (offline) {
            // Offline er en modus, ikke en feil: ingen ring, ingen bevegelse.
            drawCircle(
                color = temperature,
                radius = 5.dp.toPx(),
                center = center,
            )
            return@Canvas
        }

        if (failed) {
            // Ringen brytes i to buer med 40° gap — form, ikke bare farge (§8.3).
            drawArc(
                color = temperature,
                startAngle = -70f,
                sweepAngle = 140f,
                useCenter = false,
                topLeft = Offset(center.x - baseRadius, center.y - baseRadius),
                size = Size(baseRadius * 2, baseRadius * 2),
                style = Stroke(width = 2.dp.toPx(), cap = StrokeCap.Round),
            )
            drawArc(
                color = temperature,
                startAngle = 110f,
                sweepAngle = 140f,
                useCenter = false,
                topLeft = Offset(center.x - baseRadius, center.y - baseRadius),
                size = Size(baseRadius * 2, baseRadius * 2),
                style = Stroke(width = 2.dp.toPx(), cap = StrokeCap.Round),
            )
        } else {
            // Hvile-ring: antydning, ikke ramme.
            drawCircle(
                color = temperature.copy(alpha = if (working) 0.12f else 0.22f),
                radius = baseRadius,
                center = center,
                style = Stroke(width = 1.dp.toPx()),
            )
            // Amplitude-ring. Ved hvile står den stille — ingen falsk pust.
            val ringRadius = if (listening || speaking) {
                baseRadius + amplitudeSwing * amplitude.coerceIn(0f, 1f)
            } else {
                baseRadius
            }
            val ringAlpha = when {
                listening || speaking -> 0.85f
                working -> 0.35f
                else -> 0.30f
            }
            drawCircle(
                color = temperature.copy(alpha = ringAlpha),
                radius = ringRadius,
                center = center,
                style = Stroke(width = 2.dp.toPx()),
            )
        }

        if (working) {
            drawArc(
                color = temperature,
                startAngle = rotation - 90f,
                sweepAngle = 270f,
                useCenter = false,
                topLeft = Offset(center.x - baseRadius, center.y - baseRadius),
                size = Size(baseRadius * 2, baseRadius * 2),
                style = Stroke(width = 2.dp.toPx(), cap = StrokeCap.Round),
            )
        }

        if (!working && !failed) {
            val barWidth = 3.dp.toPx()
            val gap = 5.dp.toPx()
            val maxHeight = 46.dp.toPx()
            val count = levels.size.coerceAtLeast(1)
            val totalWidth = count * barWidth + (count - 1) * gap
            val startX = center.x - totalWidth / 2f
            levels.forEachIndexed { index, level ->
                val height = maxHeight * (0.10f + 0.90f * level.coerceIn(0f, 1f))
                val x = startX + index * (barWidth + gap)
                drawRoundRect(
                    color = temperature,
                    topLeft = Offset(x, center.y - height / 2f),
                    size = Size(barWidth, height),
                    cornerRadius = CornerRadius(barWidth / 2f, barWidth / 2f),
                )
            }
        }
    }
}
