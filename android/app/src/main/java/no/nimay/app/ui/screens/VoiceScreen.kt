package no.nimay.app.ui.screens

import android.Manifest
import android.content.pm.PackageManager
import androidx.activity.compose.rememberLauncherForActivityResult
import androidx.activity.result.contract.ActivityResultContracts
import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.clickable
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
import androidx.compose.foundation.layout.statusBarsPadding
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material3.Icon
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.collectAsState
import androidx.compose.runtime.getValue
import androidx.compose.runtime.remember
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.text.style.TextAlign
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import androidx.core.content.ContextCompat
import no.nimay.app.ui.NimayHaptics
import no.nimay.app.ui.NimayIcons
import no.nimay.app.ui.components.Hairline
import no.nimay.app.ui.components.NimayIconButton
import no.nimay.app.ui.components.PhaseVisual
import no.nimay.app.ui.components.TalkButton
import no.nimay.app.ui.components.TalkMode
import no.nimay.app.ui.theme.NimayRadius
import no.nimay.app.ui.theme.NimaySpace
import no.nimay.app.ui.theme.NimayTheme
import no.nimay.app.ui.theme.NimayType
import no.nimay.app.ui.theme.SchibstedGrotesk
import no.nimay.app.voice.VoicePhase
import no.nimay.app.voice.VoiceViewModel

/**
 * Talemodus (mockup 02). Én flate som reagerer på fase — ingen falsk
 * fremdrift. Fasebyttet skjer i VoiceViewModel på ekte hendelser.
 */
@Composable
fun VoiceScreen(
    viewModel: VoiceViewModel,
    settings: no.nimay.app.ui.AppSettings,
    haptics: NimayHaptics,
    onClose: () -> Unit,
    onChat: () -> Unit,
) {
    // Skjermen skal ikke slukne midt i en samtale.
    val activity = androidx.compose.ui.platform.LocalContext.current as? android.app.Activity
    androidx.compose.runtime.DisposableEffect(activity) {
        activity?.window?.addFlags(android.view.WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON)
        onDispose {
            activity?.window?.clearFlags(android.view.WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON)
        }
    }

    val colors = NimayTheme.colors
    val state by viewModel.state.collectAsState()
    val context = LocalContext.current

    androidx.compose.runtime.DisposableEffect(Unit) {
        onDispose { viewModel.onLeaveScreen() }
    }

    val leave: () -> Unit = {
        viewModel.onLeaveScreen()
        onClose()
    }

    val permissionLauncher = rememberLauncherForActivityResult(
        ActivityResultContracts.RequestPermission()
    ) { granted ->
        if (granted) {
            if (settings.haptics) haptics.click()
            viewModel.onTalkPressed()
        } else {
            viewModel.onPermissionDenied()
        }
    }

    val onTalk: () -> Unit = {
        val granted = ContextCompat.checkSelfPermission(
            context,
            Manifest.permission.RECORD_AUDIO,
        ) == PackageManager.PERMISSION_GRANTED
        if (!granted) {
            permissionLauncher.launch(Manifest.permission.RECORD_AUDIO)
        } else {
            if (settings.haptics) {
                when (state.phase) {
                    is VoicePhase.Listening, is VoicePhase.Speaking, is VoicePhase.Thinking -> haptics.heavy()
                    else -> haptics.click()
                }
            }
            viewModel.onTalkPressed()
        }
    }

    val phase = state.phase
    val temperature = when (phase) {
        is VoicePhase.Listening, is VoicePhase.Speaking -> colors.rav
        is VoicePhase.Thinking -> colors.fjord
        is VoicePhase.Failed -> colors.leire
        is VoicePhase.Offline -> colors.neutral
        VoicePhase.Idle -> colors.neutral
    }
    val phaseLabel = when (phase) {
        is VoicePhase.Listening -> "Lytter …"
        is VoicePhase.Thinking -> "Tenker …"
        is VoicePhase.Speaking -> "Snakker"
        is VoicePhase.Offline -> "Offline"
        is VoicePhase.Failed -> phase.title
        VoicePhase.Idle -> "Klar"
    }
    val mode = when (phase) {
        is VoicePhase.Listening -> TalkMode.Listening
        is VoicePhase.Speaking, is VoicePhase.Thinking -> TalkMode.Stop
        else -> TalkMode.Idle
    }
    val buttonLabel = when (phase) {
        is VoicePhase.Listening, is VoicePhase.Speaking, is VoicePhase.Thinking -> "Trykk for å avbryte"
        else -> "Trykk for å snakke"
    }

    Column(
        Modifier
            .fillMaxSize()
            .background(colors.bg)
            .statusBarsPadding()
    ) {
        Row(
            Modifier
                .fillMaxWidth()
                .height(46.dp)
                .padding(horizontal = 12.dp),
            verticalAlignment = Alignment.CenterVertically,
            horizontalArrangement = Arrangement.SpaceBetween,
        ) {
            NimayIconButton(
                icon = NimayIcons.ChevronDown,
                contentDescription = "Kollaps talemodus",
                onClick = leave,
            )
            Column(horizontalAlignment = Alignment.CenterHorizontally) {
                Text(
                    text = state.voices.firstOrNull { it.id == state.selectedVoiceId }?.name ?: "Nora",
                    style = NimayType.labelS.copy(fontSize = 13.sp, lineHeight = 17.sp),
                    color = colors.textPrimary,
                )
                Text("Nimay", style = NimayType.labelS.copy(fontSize = 11.sp, lineHeight = 14.sp), color = colors.textTertiary)
            }
            NimayIconButton(
                icon = NimayIcons.Dots,
                contentDescription = "Flere valg",
                onClick = {},
            )
        }

        Column(
            Modifier
                .weight(1f)
                .fillMaxWidth()
                .padding(horizontal = NimaySpace.x24),
            horizontalAlignment = Alignment.CenterHorizontally,
        ) {
            Spacer(Modifier.height(NimaySpace.x24))
            PhaseVisual(
                phase = phase,
                amplitude = state.amplitude,
                levels = state.levels,
            )
            Spacer(Modifier.height(NimaySpace.x8))
            Text(phaseLabel, style = NimayType.titleS, color = temperature)
            if (phase !is VoicePhase.Failed) {
                Spacer(Modifier.height(2.dp))
                Text(
                    text = state.detail,
                    style = NimayType.labelS.copy(fontSize = 12.5.sp, lineHeight = 17.sp),
                    color = colors.textTertiary,
                    textAlign = TextAlign.Center,
                )
            }

            if (phase is VoicePhase.Thinking) {
                Spacer(Modifier.height(NimaySpace.x12))
                Box(
                    Modifier
                        .fillMaxWidth()
                        .clip(NimayRadius.sShape)
                        .background(colors.surface2)
                        .padding(horizontal = 12.dp, vertical = 9.dp)
                ) {
                    Text(
                        text = phase.note,
                        style = NimayType.labelS.copy(fontSize = 12.5.sp, lineHeight = 17.sp),
                        color = colors.textSecondary,
                    )
                }
            }

            if (phase is VoicePhase.Failed) {
                Spacer(Modifier.height(NimaySpace.x12))
                Column(
                    Modifier
                        .fillMaxWidth()
                        .clip(NimayRadius.sShape)
                        .background(colors.leireDim)
                        .padding(12.dp)
                ) {
                    Row(verticalAlignment = Alignment.Top) {
                        Icon(NimayIcons.Broken, contentDescription = null, tint = colors.leire, modifier = Modifier.size(18.dp))
                        Spacer(Modifier.width(8.dp))
                        Column(Modifier.weight(1f)) {
                            Text(phase.title, style = NimayType.labelL, color = colors.leire)
                            Text(
                                phase.detail,
                                style = NimayType.labelS.copy(fontSize = 12.5.sp, lineHeight = 17.sp),
                                color = colors.textSecondary,
                                modifier = Modifier.padding(top = 2.dp),
                            )
                        }
                    }
                }
            }

            if (settings.captions && state.caption.isNotBlank()) {
                Spacer(Modifier.height(NimaySpace.x16))
                Text(
                    text = state.caption,
                    style = NimayType.bodyL,
                    color = colors.textPrimary,
                    modifier = Modifier.fillMaxWidth(),
                )
            }
        }

        Column(
            Modifier
                .fillMaxWidth()
                .padding(horizontal = NimaySpace.x24)
                .navigationBarsPadding(),
            horizontalAlignment = Alignment.CenterHorizontally,
        ) {
            TalkButton(
                mode = mode,
                contentDescription = buttonLabel,
                onClick = onTalk,
                visualSize = 96.dp,
            )
            Spacer(Modifier.height(NimaySpace.x8))
            Text(buttonLabel, style = NimayType.labelS, color = colors.textSecondary)
            Row(
                Modifier.height(40.dp),
                verticalAlignment = Alignment.CenterVertically,
            ) {
                Row(
                    Modifier
                        .clip(RoundedCornerShape(50))
                        .clickable(onClick = onChat)
                        .padding(horizontal = 12.dp, vertical = 8.dp),
                    verticalAlignment = Alignment.CenterVertically,
                ) {
                    Icon(NimayIcons.Keyboard, contentDescription = null, tint = colors.textTertiary, modifier = Modifier.size(15.dp))
                    Spacer(Modifier.width(6.dp))
                    Text("Skriv i stedet", style = NimayType.labelS, color = colors.textTertiary)
                }
                Row(
                    Modifier
                        .clip(RoundedCornerShape(50))
                        .clickable(onClick = leave)
                        .padding(horizontal = 12.dp, vertical = 8.dp),
                ) {
                    Text("Avslutt", style = NimayType.labelS, color = colors.textTertiary)
                }
            }
            Text(
                "Nimay kan ta feil. Sjekk viktige opplysninger.",
                style = NimayType.micro.copy(
                    fontFamily = SchibstedGrotesk,
                    fontSize = 11.sp,
                    lineHeight = 15.sp,
                    letterSpacing = 0.sp,
                ),
                color = colors.textDisabled,
                textAlign = TextAlign.Center,
                modifier = Modifier.padding(top = 2.dp),
            )
            Spacer(Modifier.height(NimaySpace.x8))
        }
    }
}
