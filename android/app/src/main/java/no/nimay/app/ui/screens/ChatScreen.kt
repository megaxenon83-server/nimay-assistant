package no.nimay.app.ui.screens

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
import androidx.compose.foundation.layout.imePadding
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.layout.statusBarsPadding
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.text.BasicTextField
import androidx.compose.foundation.verticalScroll
import androidx.compose.material3.Icon
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateListOf
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.focus.onFocusChanged
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.SolidColor
import androidx.compose.ui.text.TextStyle
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import no.nimay.app.ui.NimayIcons
import no.nimay.app.ui.components.Hairline
import no.nimay.app.ui.components.NimayIconButton
import no.nimay.app.ui.theme.NimayRadius
import no.nimay.app.ui.theme.NimaySpace
import no.nimay.app.ui.theme.NimayTheme
import no.nimay.app.ui.theme.NimayType
import no.nimay.app.ui.theme.SchibstedGrotesk

private data class ChatEntry(val fromUser: Boolean, val text: String)

/**
 * Tekstchat (mockup 03). Historikken under er demodata. Composer er ekte:
 * den legger meldingen i listen og sier ærlig at språkmodellen ikke er koblet
 * til i fase 2 — Voice Studio leverer tale, ikke svar.
 */
@Composable
fun ChatScreen(
    onBack: () -> Unit,
    onTalk: () -> Unit,
) {
    val colors = NimayTheme.colors
    val scroll = rememberScrollState()
    var draft by remember { mutableStateOf("") }
    var focused by remember { mutableStateOf(false) }
    val appended = remember { mutableStateListOf<ChatEntry>() }

    Column(
        Modifier
            .fillMaxSize()
            .background(colors.bg)
            .statusBarsPadding()
            .imePadding()
    ) {
        Row(
            Modifier
                .fillMaxWidth()
                .height(48.dp)
                .padding(start = 4.dp, end = 8.dp),
            verticalAlignment = Alignment.CenterVertically,
        ) {
            NimayIconButton(NimayIcons.ChevronLeft, "Tilbake", onClick = onBack)
            Column(Modifier.weight(1f)) {
                Text("Samtale", style = NimayType.bodyM.copy(fontWeight = FontWeight(600)), color = colors.textPrimary)
                Text(
                    "Hytta i helgen",
                    style = NimayType.labelS.copy(fontSize = 11.sp, lineHeight = 14.sp),
                    color = colors.textTertiary,
                )
            }
            NimayIconButton(NimayIcons.Dots, "Flere valg", onClick = {})
        }
        Hairline()

        Column(
            Modifier
                .weight(1f)
                .fillMaxWidth()
                .verticalScroll(scroll)
                .padding(horizontal = NimaySpace.gutter, vertical = 8.dp)
        ) {
            UserBubble("Blir det fint på hytta i helgen?")

            Spacer(Modifier.height(14.dp))
            ToolCallRow(name = "vær.hent", argument = "Hemsedal · fre–søn")
            Spacer(Modifier.height(10.dp))
            Text(
                "Fredag blir fin. Lørdag blir våt.",
                style = NimayType.bodyL.copy(fontWeight = FontWeight(600)),
                color = colors.textPrimary,
            )
            Spacer(Modifier.height(8.dp))
            BulletLine("Fredag: sol, −2 °C, lett bris")
            BulletLine("Lørdag: snø fra kl. 12, 8–12 mm")
            Spacer(Modifier.height(8.dp))
            Text(
                "Kjør hjemmefra før kl. 14 på fredag. Fjellovergangen er meldt åpen.",
                style = NimayType.bodyL,
                color = colors.textPrimary,
            )
            Spacer(Modifier.height(10.dp))
            SourceRow(listOf("yr.no", "Vegvesenet"))

            Spacer(Modifier.height(20.dp))
            UserBubble("Kan du lage en automasjon for handleliste hver søndag?")
            Spacer(Modifier.height(14.dp))
            Text(
                "Her er regelen. Du kan endre den selv:",
                style = NimayType.bodyL,
                color = colors.textPrimary,
            )
            Spacer(Modifier.height(8.dp))
            CodeBlock(
                """
                {
                  "når":  "hver søndag 18:00",
                  "gjør": "lag handleliste fra ukemenyen",
                  "del":  ["Ingrid", "Jonas"]
                }
                """.trimIndent()
            )
            Spacer(Modifier.height(8.dp))
            Row(verticalAlignment = Alignment.CenterVertically) {
                Icon(NimayIcons.Check, contentDescription = null, tint = colors.fjord, modifier = Modifier.size(15.dp))
                Spacer(Modifier.width(7.dp))
                Text(
                    "Lagt til. Første kjøring er søndag 29. november.",
                    style = NimayType.labelS.copy(fontSize = 12.5.sp, lineHeight = 17.sp),
                    color = colors.textTertiary,
                )
            }

            appended.forEach { entry ->
                Spacer(Modifier.height(14.dp))
                if (entry.fromUser) {
                    UserBubble(entry.text)
                } else {
                    SkeletonNotice(entry.text)
                }
            }
            Spacer(Modifier.height(NimaySpace.x24))
        }

        Text(
            "Nimay kan ta feil. Sjekk viktige opplysninger.",
            style = NimayType.micro.copy(
                fontFamily = SchibstedGrotesk,
                fontSize = 11.sp,
                lineHeight = 15.sp,
                letterSpacing = 0.sp,
                fontWeight = FontWeight(400),
            ),
            color = colors.textDisabled,
            modifier = Modifier
                .fillMaxWidth()
                .padding(horizontal = NimaySpace.gutter, vertical = 6.dp),
            textAlign = androidx.compose.ui.text.style.TextAlign.Center,
        )

        Composer(
            draft = draft,
            onDraftChange = { draft = it },
            focused = focused,
            onFocusChange = { focused = it },
            enabled = draft.isNotBlank(),
            onSend = {
                val text = draft.trim()
                if (text.isNotEmpty()) {
                    appended.add(ChatEntry(true, text))
                    appended.add(
                        ChatEntry(
                            false,
                            "Språkmodellen er ikke koblet til i fase 2. Voice Studio leverer " +
                                "bare tale (TTS), ikke svar. Meldingen din er ikke sendt noe sted.",
                        )
                    )
                    draft = ""
                }
            },
            onTalk = onTalk,
        )
        Spacer(Modifier.height(6.dp))
    }
}

@Composable
private fun UserBubble(text: String) {
    val colors = NimayTheme.colors
    Row(Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.End) {
        Box(
            Modifier
                .width(280.dp)
                .clip(RoundedCornerShape(topStart = 14.dp, topEnd = 14.dp, bottomEnd = 5.dp, bottomStart = 14.dp))
                .background(colors.surface2)
                .padding(horizontal = 13.dp, vertical = 9.dp)
        ) {
            Text(text, style = NimayType.bodyM, color = colors.textPrimary)
        }
    }
}

@Composable
private fun ToolCallRow(name: String, argument: String) {
    val colors = NimayTheme.colors
    Row(
        Modifier
            .fillMaxWidth()
            .height(40.dp)
            .clip(NimayRadius.xsShape)
            .background(colors.surface2)
            .padding(horizontal = 10.dp),
        verticalAlignment = Alignment.CenterVertically,
    ) {
        Icon(NimayIcons.Globe, contentDescription = null, tint = colors.fjord, modifier = Modifier.size(16.dp))
        Spacer(Modifier.width(8.dp))
        Text(name, style = NimayType.mono.copy(fontSize = 12.sp, lineHeight = 16.sp), color = colors.textSecondary)
        Spacer(Modifier.width(8.dp))
        Text(
            argument,
            style = NimayType.labelS.copy(fontSize = 12.sp, lineHeight = 16.sp),
            color = colors.textTertiary,
            maxLines = 1,
            overflow = androidx.compose.ui.text.style.TextOverflow.Ellipsis,
            modifier = Modifier.weight(1f),
        )
        Icon(NimayIcons.Check, contentDescription = null, tint = colors.textTertiary, modifier = Modifier.size(15.dp))
        Spacer(Modifier.width(4.dp))
        Icon(NimayIcons.ChevronDown, contentDescription = null, tint = colors.textDisabled, modifier = Modifier.size(14.dp))
    }
}

@Composable
private fun BulletLine(text: String) {
    val colors = NimayTheme.colors
    Row(Modifier.padding(start = 2.dp, bottom = 3.dp), verticalAlignment = Alignment.CenterVertically) {
        Box(
            Modifier
                .size(4.dp)
                .clip(RoundedCornerShape(50))
                .background(colors.fieldBorder)
        )
        Spacer(Modifier.width(11.dp))
        Text(text, style = NimayType.bodyL, color = colors.textPrimary)
    }
}

@Composable
private fun SourceRow(sources: List<String>) {
    val colors = NimayTheme.colors
    Row(verticalAlignment = Alignment.CenterVertically) {
        Text(
            "KILDER",
            style = NimayType.micro.copy(fontSize = 11.sp, letterSpacing = 0.9.sp),
            color = colors.textTertiary,
        )
        Spacer(Modifier.width(8.dp))
        sources.forEach { source ->
            Row(
                Modifier
                    .padding(end = 6.dp)
                    .height(26.dp)
                    .clip(NimayRadius.xsShape)
                    .background(colors.surface2)
                    .padding(horizontal = 8.dp),
                verticalAlignment = Alignment.CenterVertically,
            ) {
                Text(
                    source,
                    style = NimayType.labelS.copy(fontSize = 11.5.sp, lineHeight = 15.sp),
                    color = colors.textSecondary,
                )
            }
        }
    }
}

@Composable
private fun CodeBlock(code: String) {
    val colors = NimayTheme.colors
    Column(
        Modifier
            .fillMaxWidth()
            .clip(NimayRadius.sShape)
            .background(colors.surface2)
    ) {
        Row(
            Modifier
                .fillMaxWidth()
                .padding(start = 11.dp, end = 10.dp, top = 6.dp, bottom = 6.dp),
            horizontalArrangement = Arrangement.SpaceBetween,
            verticalAlignment = Alignment.CenterVertically,
        ) {
            Text(
                "sondag.handleliste.json",
                style = NimayType.mono.copy(fontSize = 11.sp, lineHeight = 15.sp),
                color = colors.textTertiary,
            )
            Text(
                "Kopier",
                style = NimayType.labelS.copy(fontSize = 11.5.sp, lineHeight = 15.sp),
                color = colors.textSecondary,
            )
        }
        Hairline()
        Text(
            code,
            style = NimayType.mono.copy(fontSize = 12.sp, lineHeight = 18.sp),
            color = colors.textSecondary,
            modifier = Modifier.padding(horizontal = 11.dp, vertical = 8.dp),
        )
    }
}

@Composable
private fun SkeletonNotice(text: String) {
    val colors = NimayTheme.colors
    Column(
        Modifier
            .fillMaxWidth()
            .clip(NimayRadius.sShape)
            .background(colors.surface1)
            .padding(12.dp)
    ) {
        Row(verticalAlignment = Alignment.CenterVertically) {
            Icon(NimayIcons.Warning, contentDescription = null, tint = colors.neutral, modifier = Modifier.size(16.dp))
            Spacer(Modifier.width(7.dp))
            Text("Ikke koblet til", style = NimayType.labelL, color = colors.neutral)
        }
        Spacer(Modifier.height(4.dp))
        Text(text, style = NimayType.bodyM, color = colors.textSecondary)
    }
}

@Composable
private fun Composer(
    draft: String,
    onDraftChange: (String) -> Unit,
    focused: Boolean,
    onFocusChange: (Boolean) -> Unit,
    enabled: Boolean,
    onSend: () -> Unit,
    onTalk: () -> Unit,
) {
    val colors = NimayTheme.colors
    Row(
        Modifier
            .fillMaxWidth()
            .padding(horizontal = 14.dp)
            .padding(bottom = 6.dp),
        verticalAlignment = Alignment.Bottom,
    ) {
        Box(
            Modifier
                .weight(1f)
                .heightIn(min = 44.dp)
                .clip(NimayRadius.sShape)
                .background(colors.surface2)
                .border(
                    width = 1.dp,
                    color = if (focused) colors.rav else colors.fieldBorder,
                    shape = NimayRadius.sShape,
                )
                .padding(horizontal = 14.dp, vertical = 11.dp),
            contentAlignment = Alignment.CenterStart,
        ) {
            if (draft.isEmpty()) {
                Text("Skriv til Nimay …", style = NimayType.bodyM, color = colors.textTertiary)
            }
            BasicTextField(
                value = draft,
                onValueChange = onDraftChange,
                textStyle = NimayType.bodyM.merge(
                    TextStyle(color = colors.textPrimary, fontFamily = SchibstedGrotesk)
                ),
                cursorBrush = SolidColor(colors.rav),
                maxLines = 5,
                modifier = Modifier
                    .fillMaxWidth()
                    .onFocusChanged { onFocusChange(it.isFocused) },
            )
        }
        Spacer(Modifier.width(6.dp))
        NimayIconButton(NimayIcons.Mic, "Snakk i stedet for å skrive", onClick = onTalk, tint = colors.textSecondary)
        Box(
            Modifier
                .size(44.dp)
                .clip(RoundedCornerShape(50))
                .background(if (enabled) colors.rav else colors.surface3)
                .clickable(enabled = enabled, onClick = onSend),
            contentAlignment = Alignment.Center,
        ) {
            Icon(
                NimayIcons.Send,
                contentDescription = "Send",
                tint = if (enabled) colors.ravOn else colors.textDisabled,
                modifier = Modifier.size(21.dp),
            )
        }
    }
}
