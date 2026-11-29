package no.nimay.app.ui.screens

import androidx.compose.animation.core.animateFloatAsState
import androidx.compose.animation.core.tween
import androidx.activity.compose.rememberLauncherForActivityResult
import com.journeyapps.barcodescanner.ScanContract
import com.journeyapps.barcodescanner.ScanOptions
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
import androidx.compose.foundation.layout.heightIn
import androidx.compose.foundation.layout.offset
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.layout.statusBarsPadding
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.verticalScroll
import androidx.compose.material3.Icon
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.draw.rotate
import androidx.compose.ui.graphics.vector.ImageVector
import androidx.compose.ui.text.style.TextOverflow
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import no.nimay.app.ui.AppSettings
import no.nimay.app.ui.NimayHaptics
import no.nimay.app.ui.NimayIcons
import no.nimay.app.ui.components.Hairline
import no.nimay.app.ui.components.MicroLabel
import no.nimay.app.ui.components.NimaySwitch
import no.nimay.app.ui.theme.NimayMotion
import no.nimay.app.ui.theme.NimayRadius
import no.nimay.app.ui.theme.NimaySpace
import no.nimay.app.ui.theme.NimayTheme
import no.nimay.app.ui.theme.NimayType
import no.nimay.app.voice.VoiceUiState

/**
 * Innstillinger (mockup 04). Kategorier, ikke en flat liste. Avansert ligger
 * sist, dempet, og viser reell diagnostikk for Voice Studio og AEC.
 */
@Composable
fun SettingsScreen(
    settings: AppSettings,
    voiceState: VoiceUiState,
    haptics: NimayHaptics,
    onToggleHaptics: (Boolean) -> Unit,
    onLogin: (String, String) -> Unit,
    onDismissLoginError: () -> Unit,
    onPair: (String) -> Unit = {},
    onPairManual: (String, String, String) -> Unit = { _, _, _ -> },
    onSetServerUrl: (String) -> Unit = {},
    onSetAutoSpeak: (Boolean) -> Unit = {},
) {
    val colors = NimayTheme.colors
    val scroll = rememberScrollState()
    var showLogin by remember { mutableStateOf(false) }
    var showPair by remember { mutableStateOf(false) }
    var showServer by remember { mutableStateOf(false) }

    // QR-paring: ZXing-embedded apner sitt eget kameravindu. Biblioteket er
    // Apache-2.0 og krever ikke Google Play-tjenester.
    val scanLauncher = rememberLauncherForActivityResult(ScanContract()) { result ->
        result.contents?.let { onPair(it) }
    }
    val scanOptions = remember {
        ScanOptions().apply {
            setDesiredBarcodeFormats(ScanOptions.QR_CODE)
            setPrompt("Skann koden fra Nimay Server")
            setBeepEnabled(false)
            setOrientationLocked(true)
            setBarcodeImageEnabled(false)
        }
    }

    Column(
        Modifier
            .fillMaxSize()
            .background(colors.bg)
            .statusBarsPadding()
            .verticalScroll(scroll)
            .padding(horizontal = NimaySpace.gutter)
    ) {
        Spacer(Modifier.height(NimaySpace.x8))
        Text("Innstillinger", style = NimayType.titleL, color = colors.textPrimary)
        Spacer(Modifier.height(NimaySpace.x12))
        FamilyRow()

        Spacer(Modifier.height(NimaySpace.x16))
        SettingsGroup(
            title = "Personlighet og stemme",
            icon = NimayIcons.Speaker,
            value = voiceState.voices.firstOrNull { it.id == voiceState.selectedVoiceId }?.name
                ?.substringBefore(" –")
                ?: "Ingrid",
            initiallyOpen = true,
        ) {
            SettingRow(
                title = "Stemme",
                subtitle = "Nora er varm og rolig. Emil er leken.",
                value = voiceState.voices.firstOrNull { it.id == voiceState.selectedVoiceId }?.name ?: "Nora",
                onClick = {},
            )
            if (haptics.supported) {
                SwitchRow(
                    title = "Kjenn at Nimay svarer",
                    subtitle = "Lett vibrasjon ved fasebytte",
                    checked = settings.haptics,
                    onCheckedChange = {
                        settings.updateHaptics(it)
                        if (it) haptics.tick()
                        onToggleHaptics(it)
                    },
                )
            }
            SwitchRow(
                title = "Reduser bevegelse",
                subtitle = "Ringen står stille",
                checked = settings.reducedMotion,
                onCheckedChange = { settings.updateReducedMotion(it) },
            )
            SwitchRow(
                title = "Vis demodata",
                subtitle = "Eksempelfamilie, avtaler og handleliste. Av som standard.",
                checked = settings.demoMode,
                onCheckedChange = { settings.updateDemoMode(it) },
            )
            SwitchRow(
                title = "Nimay svarer med tale",
                subtitle = "Nye svar leses høyt automatisk",
                checked = voiceState.autoSpeak,
                onCheckedChange = onSetAutoSpeak,
            )
            SwitchRow(
                title = "Teksting i talemodus",
                subtitle = "Nimays svar vises som tekst mens det snakkes",
                checked = settings.captions,
                onCheckedChange = { settings.updateCaptions(it) },
            )
        }

        SettingsGroup(
            title = "Hukommelse",
            icon = NimayIcons.Memory,
            value = "12 ting",
        ) {
            SettingRow(title = "Se alt Nimay husker", onClick = {})
            SettingRow(title = "Glem samtaler etter", value = "Aldri", onClick = {})
            DangerRow(title = "Slett alt Nimay husker", onClick = {})
        }

        SettingsGroup(
            title = "Integrasjoner og tillatelser",
            icon = NimayIcons.Plug,
            value = "3 av 5",
        ) {
            SettingRow(title = "Kalender", value = "Tilkoblet", onClick = {})
            SettingRow(title = "Handleliste", value = "Tilkoblet", onClick = {})
            SettingRow(title = "Mikrofon", value = "Alltid spør", onClick = {})
            SettingRow(title = "Varsler", value = "På", onClick = {})
        }

        SettingsGroup(
            title = "Familie",
            icon = NimayIcons.Users,
            value = "4",
        ) {
            SettingRow(title = "Ingrid", subtitle = "Voksen · administrator", value = "Deg")
            SettingRow(title = "Jonas", subtitle = "Voksen")
            SettingRow(title = "Emil", subtitle = "Barn · begrenset modus")
            SettingRow(title = "Nora", subtitle = "Barn · begrenset modus")
            SettingRow(title = "Legg til familiemedlem", titleColor = colors.rav, onClick = {})
        }

        SettingsGroup(
            title = "Personvern",
            icon = NimayIcons.Shield,
            value = "Lokal",
        ) {
            SettingRow(
                title = "Alt lagres på denne telefonen",
                subtitle = "Samtaler og minner forlater ikke enheten",
            )
            SwitchRow(
                title = "Del anonym bruksstatistikk",
                checked = false,
                onCheckedChange = {},
            )
            DangerRow(title = "Slett all samtalehistorikk", onClick = {})
        }

        SettingsGroup(
            title = "Avansert",
            icon = NimayIcons.Sliders,
            value = null,
            advanced = true,
        ) {
            SettingRow(title = "Modell", value = "Ikke valgt i fase 2")
            SettingRow(
                title = "Pare med QR-kode",
                subtitle = "Skann koden Nimay Server viser ved oppstart",
                value = "Skann",
                titleColor = colors.rav,
                onClick = {
                    onDismissLoginError()
                    haptics.click()
                    scanLauncher.launch(scanOptions)
                },
            )
            SettingRow(
                title = "Skriv inn paringskode",
                subtitle = "Har du ikke kamera, eller virker ikke skanningen?",
                value = "Tast inn",
                onClick = {
                    onDismissLoginError()
                    showPair = true
                },
            )
            SettingRow(
                title = "Tjeneradresse",
                subtitle = voiceState.serverUrl.ifBlank { "ikke satt" },
                value = "Endre",
                onClick = {
                    onDismissLoginError()
                    showServer = true
                },
            )
            SettingRow(
                title = "Voice Studio-konto",
                subtitle = if (voiceState.sessionName == null) {
                    "Ikke innlogget · trykk for å logge inn med navn og PIN"
                } else {
                    "Innlogget som ${voiceState.sessionName} (${voiceState.sessionRole ?: "medlem"})"
                },
                value = if (voiceState.sessionName == null) "Logg inn" else "Bytt",
                titleColor = if (voiceState.sessionName == null) colors.rav else null,
                onClick = {
                    onDismissLoginError()
                    showLogin = true
                },
            )
            SettingRow(
                title = "Voice Studio",
                subtitle = "http://10.0.2.2:8088",
                value = if (voiceState.backend.reachable) {
                    "Tilkoblet"
                } else {
                    "Ikke tilkoblet"
                },
            )
            SettingRow(
                title = "Stemmer",
                value = if (voiceState.backend.reachable) "${voiceState.voices.size}" else "—",
            )
            SettingRow(
                title = "Ekkokansellering",
                subtitle = "AcousticEchoCanceler · ${voiceState.aec.source}",
                value = when {
                    voiceState.aec.enabled -> "På"
                    !voiceState.aec.measured -> "Ikke målt"
                    voiceState.aec.available -> "Tilgjengelig"
                    else -> "Ikke tilgjengelig"
                },
            )
            SettingRow(
                title = "Mikrofonkilde",
                value = voiceState.aec.source,
            )
        }
        Text(
            "For deg som vil justere alt selv. Ingenting her er nødvendig for at Nimay skal virke.",
            style = NimayType.micro.copy(
                fontSize = 11.5.sp,
                lineHeight = 16.sp,
                letterSpacing = 0.sp,
                fontWeight = androidx.compose.ui.text.font.FontWeight(400),
            ),
            color = colors.textDisabled,
            modifier = Modifier.padding(start = 4.dp, end = 4.dp, top = 7.dp),
        )
        Spacer(Modifier.height(NimaySpace.x32))
    }

    if (showLogin) {
        LoginDialog(
            busy = voiceState.loginBusy,
            error = voiceState.loginError,
            sessionName = voiceState.sessionName,
            onDismiss = {
                showLogin = false
                onDismissLoginError()
            },
            onSubmit = onLogin,
        )
    }

    if (showPair) {
        PairDialog(
            busy = voiceState.loginBusy,
            error = voiceState.loginError,
            onDismiss = {
                showPair = false
                onDismissLoginError()
            },
            onSubmit = { host, port, code ->
                onPairManual(host, port, code)
            },
        )
    }

    if (showServer) {
        ServerDialog(
            current = voiceState.serverUrl,
            onDismiss = { showServer = false },
            onSubmit = { url ->
                onSetServerUrl(url)
                showServer = false
            },
        )
    }

    // Lukk pare-dialogen nar paringen lyktes (samme monster som LoginDialog).
    androidx.compose.runtime.LaunchedEffect(voiceState.sessionName) {
        if (voiceState.sessionName != null && showPair) showPair = false
    }
}

@Composable
private fun PairDialog(
    busy: Boolean,
    error: String?,
    onDismiss: () -> Unit,
    onSubmit: (String, String, String) -> Unit,
) {
    val colors = NimayTheme.colors
    var host by remember { mutableStateOf("") }
    var port by remember { mutableStateOf("8088") }
    var code by remember { mutableStateOf("") }

    androidx.compose.ui.window.Dialog(onDismissRequest = onDismiss) {
        Column(
            Modifier
                .fillMaxWidth()
                .clip(NimayRadius.lShape)
                .background(colors.surface2)
                .padding(NimaySpace.gutter)
        ) {
            Text("Pare med kode", style = NimayType.titleM, color = colors.textPrimary)
            Spacer(Modifier.height(4.dp))
            Text(
                "Skriv adressen til PC-en og koden Nimay Server viser. Koden er gyldig i fem minutter og kan brukes én gang.",
                style = NimayType.labelS.copy(fontSize = 12.5.sp, lineHeight = 17.sp),
                color = colors.textTertiary,
            )
            Spacer(Modifier.height(NimaySpace.x16))
            LoginField(value = host, onValueChange = { host = it }, placeholder = "Adresse, f.eks. 192.168.50.3")
            Spacer(Modifier.height(NimaySpace.x8))
            LoginField(value = port, onValueChange = { port = it }, placeholder = "Port (8088)")
            Spacer(Modifier.height(NimaySpace.x8))
            LoginField(
                value = code,
                onValueChange = { code = it.uppercase().take(16) },
                placeholder = "Paringskode",
            )
            if (error != null) {
                Spacer(Modifier.height(NimaySpace.x8))
                Text(
                    error,
                    style = NimayType.labelS.copy(fontSize = 12.5.sp, lineHeight = 17.sp),
                    color = colors.leire,
                )
            }
            Spacer(Modifier.height(NimaySpace.x16))
            Row(Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.End) {
                Row(
                    Modifier
                        .clip(RoundedCornerShape(50))
                        .clickable(onClick = onDismiss)
                        .padding(horizontal = 14.dp, vertical = 10.dp)
                ) {
                    Text("Avbryt", style = NimayType.labelL, color = colors.textTertiary)
                }
                Spacer(Modifier.width(4.dp))
                Row(
                    Modifier
                        .clip(RoundedCornerShape(50))
                        .background(if (busy) colors.surface3 else colors.rav)
                        .clickable(enabled = !busy) { onSubmit(host, port, code) }
                        .padding(horizontal = 16.dp, vertical = 10.dp)
                ) {
                    Text(
                        if (busy) "Parr …" else "Pare",
                        style = NimayType.labelL,
                        color = if (busy) colors.textDisabled else colors.ravOn,
                    )
                }
            }
        }
    }
}

@Composable
private fun ServerDialog(
    current: String,
    onDismiss: () -> Unit,
    onSubmit: (String) -> Unit,
) {
    val colors = NimayTheme.colors
    var url by remember { mutableStateOf(current) }

    androidx.compose.ui.window.Dialog(onDismissRequest = onDismiss) {
        Column(
            Modifier
                .fillMaxWidth()
                .clip(NimayRadius.lShape)
                .background(colors.surface2)
                .padding(NimaySpace.gutter)
        ) {
            Text("Tjeneradresse", style = NimayType.titleM, color = colors.textPrimary)
            Spacer(Modifier.height(4.dp))
            Text(
                "Brukes når du logger inn med navn og PIN i stedet for QR. Eksempel: 192.168.50.3:8088",
                style = NimayType.labelS.copy(fontSize = 12.5.sp, lineHeight = 17.sp),
                color = colors.textTertiary,
            )
            Spacer(Modifier.height(NimaySpace.x16))
            LoginField(value = url, onValueChange = { url = it }, placeholder = "192.168.50.3:8088")
            Spacer(Modifier.height(NimaySpace.x16))
            Row(Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.End) {
                Row(
                    Modifier
                        .clip(RoundedCornerShape(50))
                        .clickable(onClick = onDismiss)
                        .padding(horizontal = 14.dp, vertical = 10.dp)
                ) {
                    Text("Avbryt", style = NimayType.labelL, color = colors.textTertiary)
                }
                Spacer(Modifier.width(4.dp))
                Row(
                    Modifier
                        .clip(RoundedCornerShape(50))
                        .background(colors.rav)
                        .clickable { onSubmit(url) }
                        .padding(horizontal = 16.dp, vertical = 10.dp)
                ) {
                    Text("Lagre", style = NimayType.labelL, color = colors.ravOn)
                }
            }
        }
    }
}

@Composable
private fun LoginDialog(
    busy: Boolean,
    error: String?,
    sessionName: String?,
    onDismiss: () -> Unit,
    onSubmit: (String, String) -> Unit,
) {
    val colors = NimayTheme.colors
    var navn by remember { mutableStateOf("") }
    var pin by remember { mutableStateOf("") }

    androidx.compose.runtime.LaunchedEffect(sessionName) {
        if (sessionName != null) onDismiss()
    }

    androidx.compose.ui.window.Dialog(onDismissRequest = onDismiss) {
        Column(
            Modifier
                .fillMaxWidth()
                .clip(NimayRadius.lShape)
                .background(colors.surface2)
                .padding(NimaySpace.gutter)
        ) {
            Text("Logg inn på Voice Studio", style = NimayType.titleM, color = colors.textPrimary)
            Spacer(Modifier.height(4.dp))
            Text(
                "Samme navn og PIN som i Voice Studio. PIN-en lagres ikke på telefonen — bare tokenet.",
                style = NimayType.labelS.copy(fontSize = 12.5.sp, lineHeight = 17.sp),
                color = colors.textTertiary,
            )
            Spacer(Modifier.height(NimaySpace.x16))
            LoginField(value = navn, onValueChange = { navn = it }, placeholder = "Navn")
            Spacer(Modifier.height(NimaySpace.x8))
            LoginField(
                value = pin,
                onValueChange = { pin = it },
                placeholder = "PIN",
                password = true,
            )
            if (error != null) {
                Spacer(Modifier.height(NimaySpace.x8))
                Text(
                    error,
                    style = NimayType.labelS.copy(fontSize = 12.5.sp, lineHeight = 17.sp),
                    color = colors.leire,
                )
            }
            Spacer(Modifier.height(NimaySpace.x16))
            Row(Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.End) {
                Row(
                    Modifier
                        .clip(RoundedCornerShape(50))
                        .clickable(onClick = onDismiss)
                        .padding(horizontal = 14.dp, vertical = 10.dp)
                ) {
                    Text("Avbryt", style = NimayType.labelL, color = colors.textTertiary)
                }
                Spacer(Modifier.width(4.dp))
                Row(
                    Modifier
                        .clip(RoundedCornerShape(50))
                        .background(if (busy) colors.surface3 else colors.rav)
                        .clickable(enabled = !busy) { onSubmit(navn, pin) }
                        .padding(horizontal = 16.dp, vertical = 10.dp)
                ) {
                    Text(
                        if (busy) "Logger inn …" else "Logg inn",
                        style = NimayType.labelL,
                        color = if (busy) colors.textDisabled else colors.ravOn,
                    )
                }
            }
        }
    }
}

@Composable
private fun LoginField(
    value: String,
    onValueChange: (String) -> Unit,
    placeholder: String,
    password: Boolean = false,
) {
    val colors = NimayTheme.colors
    Box(
        Modifier
            .fillMaxWidth()
            .heightIn(min = 44.dp)
            .clip(NimayRadius.sShape)
            .background(colors.surface1)
            .border(1.dp, colors.fieldBorder, NimayRadius.sShape)
            .padding(horizontal = 14.dp, vertical = 11.dp),
        contentAlignment = Alignment.CenterStart,
    ) {
        if (value.isEmpty()) {
            Text(placeholder, style = NimayType.bodyM, color = colors.textTertiary)
        }
        androidx.compose.foundation.text.BasicTextField(
            value = value,
            onValueChange = onValueChange,
            singleLine = true,
            textStyle = NimayType.bodyM.copy(color = colors.textPrimary),
            cursorBrush = androidx.compose.ui.graphics.SolidColor(colors.rav),
            visualTransformation = if (password) {
                androidx.compose.ui.text.input.PasswordVisualTransformation()
            } else {
                androidx.compose.ui.text.input.VisualTransformation.None
            },
        )
    }
}

@Composable
private fun FamilyRow() {
    val colors = NimayTheme.colors
    Row(verticalAlignment = Alignment.CenterVertically) {
        Row {
            listOf("I", "J", "E", "N").forEachIndexed { index, initial ->
                Box(
                    Modifier
                        .offset(x = if (index == 0) 0.dp else (-7).dp)
                        .size(28.dp)
                        .clip(CircleShape)
                        .background(colors.surface3),
                    contentAlignment = Alignment.Center,
                ) {
                    Text(
                        initial,
                        style = NimayType.labelS.copy(fontSize = 10.5.sp),
                        color = colors.textSecondary,
                    )
                }
            }
        }
        Spacer(Modifier.width(10.dp))
        Column {
            Text("Familien Hansen", style = NimayType.labelS, color = colors.textPrimary)
            Text(
                "4 medlemmer",
                style = NimayType.labelS.copy(fontSize = 11.5.sp, lineHeight = 15.sp),
                color = colors.textTertiary,
            )
        }
    }
}

@Composable
private fun SettingsGroup(
    title: String,
    icon: ImageVector,
    value: String?,
    initiallyOpen: Boolean = false,
    advanced: Boolean = false,
    content: @Composable () -> Unit,
) {
    val colors = NimayTheme.colors
    var open by remember { mutableStateOf(initiallyOpen) }
    val chevron by animateFloatAsState(
        targetValue = if (open) 90f else 0f,
        animationSpec = tween(200, easing = NimayMotion.standard),
        label = "group-chevron",
    )
    val labelColor = if (advanced) colors.textSecondary else colors.textPrimary
    val iconColor = if (advanced) colors.textDisabled else colors.textSecondary

    Column(Modifier.padding(top = NimaySpace.x8)) {
        Row(
            Modifier
                .fillMaxWidth()
                .height(52.dp)
                .clip(
                    if (open) {
                        RoundedCornerShape(topStart = 12.dp, topEnd = 12.dp)
                    } else {
                        RoundedCornerShape(12.dp)
                    }
                )
                .background(if (advanced) colors.bg else colors.surface1)
                .clickable { open = !open }
                .padding(horizontal = 12.dp),
            verticalAlignment = Alignment.CenterVertically,
        ) {
            Icon(icon, contentDescription = null, tint = iconColor, modifier = Modifier.size(19.dp))
            Spacer(Modifier.width(11.dp))
            Text(
                title,
                style = NimayType.labelL,
                color = labelColor,
                maxLines = 1,
                overflow = TextOverflow.Ellipsis,
                modifier = Modifier.weight(1f),
            )
            if (value != null) {
                Spacer(Modifier.width(8.dp))
                Text(
                    text = value,
                    style = NimayType.labelS.copy(fontSize = 12.5.sp),
                    color = if (advanced) colors.textDisabled else colors.textTertiary,
                    maxLines = 1,
                    overflow = TextOverflow.Ellipsis,
                )
            }
            Icon(
                NimayIcons.ChevronRight,
                contentDescription = null,
                tint = colors.textDisabled,
                modifier = Modifier
                    .padding(start = 8.dp)
                    .size(15.dp)
                    .rotate(chevron),
            )
        }
        if (open) {
            Column(
                Modifier
                    .fillMaxWidth()
                    .background(colors.surface1)
                    .padding(horizontal = 12.dp)
            ) {
                content()
            }
            Spacer(Modifier.height(2.dp))
        }
    }
}

@Composable
private fun SettingRow(
    title: String,
    subtitle: String? = null,
    value: String? = null,
    titleColor: androidx.compose.ui.graphics.Color? = null,
    onClick: (() -> Unit)? = null,
) {
    val colors = NimayTheme.colors
    Row(
        Modifier
            .fillMaxWidth()
            .heightIn(min = 46.dp)
            .then(if (onClick != null) Modifier.clickable(onClick = onClick) else Modifier),
        verticalAlignment = Alignment.CenterVertically,
    ) {
        Column(Modifier.weight(1f).padding(vertical = 10.dp)) {
            Text(title, style = NimayType.bodyM, color = titleColor ?: colors.textPrimary)
            if (subtitle != null) {
                Text(
                    subtitle,
                    style = NimayType.labelS.copy(fontSize = 11.5.sp, lineHeight = 15.sp),
                    color = colors.textTertiary,
                    modifier = Modifier.padding(top = 1.dp),
                )
            }
        }
        if (value != null) {
            Text(
                value,
                style = NimayType.labelS.copy(fontSize = 12.5.sp),
                color = colors.textTertiary,
            )
        }
    }
    Hairline()
}

@Composable
private fun SwitchRow(
    title: String,
    subtitle: String? = null,
    checked: Boolean,
    onCheckedChange: (Boolean) -> Unit,
) {
    val colors = NimayTheme.colors
    Row(
        Modifier
            .fillMaxWidth()
            .heightIn(min = 46.dp)
            .clickable { onCheckedChange(!checked) },
        verticalAlignment = Alignment.CenterVertically,
    ) {
        Column(Modifier.weight(1f).padding(vertical = 10.dp)) {
            Text(title, style = NimayType.bodyM, color = colors.textPrimary)
            if (subtitle != null) {
                Text(
                    subtitle,
                    style = NimayType.labelS.copy(fontSize = 11.5.sp, lineHeight = 15.sp),
                    color = colors.textTertiary,
                    modifier = Modifier.padding(top = 1.dp),
                )
            }
        }
        NimaySwitch(checked = checked, onCheckedChange = onCheckedChange)
    }
    Hairline()
}

@Composable
private fun DangerRow(title: String, onClick: () -> Unit) {
    val colors = NimayTheme.colors
    Row(
        Modifier
            .fillMaxWidth()
            .heightIn(min = 46.dp)
            .clickable(onClick = onClick),
        verticalAlignment = Alignment.CenterVertically,
    ) {
        Text(
            title,
            style = NimayType.bodyM,
            color = colors.leire,
            modifier = Modifier.padding(vertical = 12.dp),
        )
    }
    Hairline()
}
