package no.nimay.app.ui.components

import androidx.compose.animation.core.RepeatMode
import androidx.compose.animation.core.animateFloat
import androidx.compose.animation.core.animateFloatAsState
import androidx.compose.animation.core.infiniteRepeatable
import androidx.compose.animation.core.rememberInfiniteTransition
import androidx.compose.animation.core.tween
import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.clickable
import androidx.compose.foundation.interaction.MutableInteractionSource
import androidx.compose.foundation.interaction.collectIsPressedAsState
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.navigationBarsPadding
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.material3.Icon
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.remember
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.draw.scale
import androidx.compose.ui.graphics.graphicsLayer
import androidx.compose.ui.graphics.vector.ImageVector
import androidx.compose.ui.semantics.Role
import androidx.compose.ui.semantics.contentDescription
import androidx.compose.ui.semantics.role
import androidx.compose.ui.semantics.semantics
import androidx.compose.ui.text.style.TextAlign
import androidx.compose.ui.unit.Dp
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import no.nimay.app.ui.NimayIcons
import no.nimay.app.ui.theme.LocalReducedMotion
import no.nimay.app.ui.theme.NimayMotion
import no.nimay.app.ui.theme.NimayRadius
import no.nimay.app.ui.theme.NimaySpace
import no.nimay.app.ui.theme.NimayTheme
import no.nimay.app.ui.theme.NimayType
import no.nimay.app.ui.theme.SchibstedGrotesk

enum class TalkMode { Idle, Listening, Stop }

/** Trykkrespons på 90 ms og skala 0,97 — uten å endre layout (§10.2). */
@Composable
fun TalkButton(
    mode: TalkMode,
    contentDescription: String,
    onClick: () -> Unit,
    modifier: Modifier = Modifier,
    visualSize: Dp = 96.dp,
) {
    val colors = NimayTheme.colors
    val reducedMotion = LocalReducedMotion.current
    val interaction = remember { MutableInteractionSource() }
    val pressed by interaction.collectIsPressedAsState()
    val scale by animateFloatAsState(
        targetValue = if (pressed) 0.97f else 1f,
        animationSpec = tween(NimayMotion.instant, easing = NimayMotion.standard),
        label = "talk-press",
    )

    val pulse = rememberInfiniteTransition(label = "talk-pulse")
    val pulseScale by pulse.animateFloat(
        initialValue = 1f,
        targetValue = 1.06f,
        animationSpec = infiniteRepeatable(
            animation = tween(NimayMotion.breath, easing = NimayMotion.calm),
            repeatMode = RepeatMode.Reverse,
        ),
        label = "talk-pulse-scale",
    )
    val pulseAlpha by pulse.animateFloat(
        initialValue = 0.34f,
        targetValue = 0.08f,
        animationSpec = infiniteRepeatable(
            animation = tween(NimayMotion.breath, easing = NimayMotion.calm),
            repeatMode = RepeatMode.Reverse,
        ),
        label = "talk-pulse-alpha",
    )

    val visual = if (mode == TalkMode.Stop) colors.surface2 else colors.rav
    val iconTint = if (mode == TalkMode.Stop) colors.rav else colors.ravOn
    val icon = if (mode == TalkMode.Stop) NimayIcons.Stop else NimayIcons.Mic

    Box(
        modifier = modifier
            .size(visualSize + 8.dp)
            .semantics {
                this.contentDescription = contentDescription
                role = Role.Button
            }
            .clickable(
                interactionSource = interaction,
                indication = null,
                onClick = onClick,
            ),
        contentAlignment = Alignment.Center,
    ) {
        if (mode == TalkMode.Listening && !reducedMotion) {
            Box(
                Modifier
                    .size(visualSize)
                    .graphicsLayer {
                        scaleX = pulseScale
                        scaleY = pulseScale
                        alpha = pulseAlpha
                    }
                    .clip(CircleShape)
                    .background(colors.rav)
            )
        }
        Box(
            modifier = Modifier
                .size(visualSize)
                .scale(scale)
                .clip(CircleShape)
                .background(visual)
                .then(
                    if (mode == TalkMode.Stop) {
                        Modifier.border(2.dp, colors.rav, CircleShape)
                    } else {
                        Modifier
                    }
                ),
            contentAlignment = Alignment.Center,
        ) {
            Icon(
                imageVector = icon,
                contentDescription = null,
                tint = iconTint,
                modifier = Modifier.size(38.dp),
            )
        }
    }
}

/** 44 × 26 dp bryter, rav når på — samme som mockupen, ikke M3 Switch. */
@Composable
fun NimaySwitch(
    checked: Boolean,
    onCheckedChange: (Boolean) -> Unit,
    modifier: Modifier = Modifier,
    label: String? = null,
) {
    val colors = NimayTheme.colors
    val density = androidx.compose.ui.platform.LocalDensity.current
    val offset by animateFloatAsState(
        targetValue = if (checked) 18f else 0f,
        animationSpec = tween(180, easing = NimayMotion.standard),
        label = "switch-offset",
    )
    Row(
        modifier = modifier
            .width(44.dp)
            .height(26.dp)
            .clip(CircleShape)
            .background(if (checked) colors.rav else colors.hairline)
            .clickable(
                interactionSource = remember { MutableInteractionSource() },
                indication = null,
                role = Role.Switch,
                onClick = { onCheckedChange(!checked) },
            )
            .padding(3.dp),
        verticalAlignment = Alignment.CenterVertically,
    ) {
        Box(
            Modifier
                .graphicsLayer { translationX = with(density) { offset.dp.toPx() } }
                .size(20.dp)
                .clip(CircleShape)
                .background(if (checked) colors.ravOn else colors.textSecondary)
        )
    }
}

@Composable
fun Hairline(modifier: Modifier = Modifier) {
    Box(
        modifier
            .fillMaxWidth()
            .height(1.dp)
            .background(NimayTheme.colors.hairline)
    )
}

@Composable
fun NimayIconButton(
    icon: ImageVector,
    contentDescription: String,
    onClick: () -> Unit,
    tint: androidx.compose.ui.graphics.Color = NimayTheme.colors.textSecondary,
    modifier: Modifier = Modifier,
) {
    Box(
        modifier = modifier
            .size(44.dp)
            .clip(CircleShape)
            .clickable(
                interactionSource = remember { MutableInteractionSource() },
                indication = null,
                onClick = onClick,
            ),
        contentAlignment = Alignment.Center,
    ) {
        Icon(icon, contentDescription = contentDescription, tint = tint, modifier = Modifier.size(22.dp))
    }
}

/** Mikro-overline (§3.2). Brukes bare til 1–3 ord. */
@Composable
fun MicroLabel(text: String, color: androidx.compose.ui.graphics.Color = NimayTheme.colors.textTertiary) {
    Text(
        text = text.uppercase(),
        style = NimayType.micro.copy(fontFamily = SchibstedGrotesk, letterSpacing = 0.9.sp),
        color = color,
    )
}

@Composable
fun SectionHeader(title: String, trailing: String? = null) {
    val colors = NimayTheme.colors
    Row(
        Modifier.fillMaxWidth(),
        verticalAlignment = Alignment.Bottom,
        horizontalArrangement = Arrangement.SpaceBetween,
    ) {
        Text(title, style = NimayType.titleM, color = colors.textPrimary)
        if (trailing != null) {
            Text(trailing, style = NimayType.labelS, color = colors.textTertiary)
        }
    }
    Spacer(Modifier.height(NimaySpace.x4))
}

data class NavItem(
    val route: String,
    val label: String,
    val icon: ImageVector,
)

/** Bunnavigasjon (§5.3). 56 dp + systemets gestinset, ingen glidende indikator. */
@Composable
fun NimayNavBar(
    items: List<NavItem>,
    currentRoute: String,
    onSelect: (String) -> Unit,
    modifier: Modifier = Modifier,
) {
    val colors = NimayTheme.colors
    Column(modifier.fillMaxWidth().background(colors.bg)) {
        Hairline()
        Row(
            Modifier
                .fillMaxWidth()
                .navigationBarsPadding()
                .height(56.dp)
                .padding(horizontal = 8.dp),
            verticalAlignment = Alignment.CenterVertically,
            horizontalArrangement = Arrangement.SpaceEvenly,
        ) {
            items.forEach { item ->
                val active = item.route == currentRoute
                val tint = if (active) colors.rav else colors.textTertiary
                Column(
                    Modifier
                        .width(64.dp)
                        .height(48.dp)
                        .clip(NimayRadius.sShape)
                        .clickable(
                            interactionSource = remember { MutableInteractionSource() },
                            indication = null,
                            onClick = { onSelect(item.route) },
                        ),
                    horizontalAlignment = Alignment.CenterHorizontally,
                    verticalArrangement = Arrangement.Center,
                ) {
                    Icon(item.icon, contentDescription = item.label, tint = tint, modifier = Modifier.size(21.dp))
                    Text(
                        text = item.label,
                        color = tint,
                        style = NimayType.labelS.copy(fontSize = 10.5.sp, lineHeight = 13.sp),
                        textAlign = TextAlign.Center,
                        modifier = Modifier.padding(top = 3.dp),
                    )
                }
            }
        }
    }
}
