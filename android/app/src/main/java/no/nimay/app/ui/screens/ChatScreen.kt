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
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.items
import androidx.compose.foundation.lazy.rememberLazyListState
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.text.BasicTextField
import androidx.compose.material3.Icon
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.focus.onFocusChanged
import androidx.compose.ui.graphics.SolidColor
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import no.nimay.app.ui.NimayIcons
import no.nimay.app.ui.components.NimayIconButton
import no.nimay.app.ui.theme.NimayRadius
import no.nimay.app.ui.theme.NimaySpace
import no.nimay.app.ui.theme.NimayTheme
import no.nimay.app.ui.theme.NimayType
import no.nimay.app.ui.theme.SchibstedGrotesk
import no.nimay.app.voice.ChatMessage
import no.nimay.app.voice.VoiceUiState

private val FORSLAG = listOf(
    "Hva er på handlelisten?",
    "Legg melk og brød på handlelisten",
    "Foreslå middag til fire",
)

/**
 * Tekstchat mot den lokale språkmodellen.
 *
 * All tilstand kommer fra [VoiceUiState]: meldinger, ventetilstand og feil.
 * Skjermen finner ikke på svar – er modellen utilgjengelig, vises det som en
 * feil, ikke som en animasjon (DESIGN.md §8.4).
 */
@Composable
fun ChatScreen(
    state: VoiceUiState,
    onBack: () -> Unit,
    onTalk: () -> Unit,
    onSend: (String) -> Unit,
    onReadAloud: (String) -> Unit,
    onClear: () -> Unit,
    onToggleSpeak: () -> Unit = {},
) {
    val colors = NimayTheme.colors
    val listState = rememberLazyListState()
    var draft by remember { mutableStateOf("") }
    var focused by remember { mutableStateOf(false) }

    val brainText = when {
        state.brain == null -> "sjekker modellen …"
        state.brain.available -> state.brain.model.ifBlank { "lokal modell" }
        else -> "modellen svarer ikke"
    }
    val brainOk = state.brain?.available == true

    LaunchedEffect(state.messages.size, state.chatBusy) {
        val n = state.messages.size + if (state.chatBusy) 1 else 0
        if (n > 0) listState.animateScrollToItem(n - 1)
    }

    Column(
        Modifier
            .fillMaxSize()
            .background(colors.bg)
            .statusBarsPadding()
            .imePadding()
    ) {
        // ---- topplinje ----
        Row(
            Modifier
                .fillMaxWidth()
                .height(52.dp)
                .padding(start = 4.dp, end = 8.dp),
            verticalAlignment = Alignment.CenterVertically,
        ) {
            NimayIconButton(NimayIcons.ChevronLeft, "Tilbake", onClick = onBack)
            Column(Modifier.weight(1f)) {
                Text(
                    "Samtale",
                    style = NimayType.bodyM.copy(fontWeight = FontWeight(600)),
                    color = colors.textPrimary,
                )
                Row(verticalAlignment = Alignment.CenterVertically) {
                    Box(
                        Modifier
                            .size(6.dp)
                            .clip(RoundedCornerShape(50))
                            .background(if (brainOk) colors.rav else colors.textDisabled)
                    )
                    Spacer(Modifier.width(6.dp))
                    Text(
                        if (state.speaking) "snakker …" else brainText,
                        style = NimayType.labelS.copy(fontSize = 11.sp, lineHeight = 14.sp),
                        color = if (state.speaking) colors.rav else colors.textTertiary,
                    )
                }
            }
            if (state.messages.isNotEmpty()) {
                Text(
                    "Tøm",
                    style = NimayType.labelS.copy(fontSize = 12.sp),
                    color = colors.textTertiary,
                    modifier = Modifier
                        .clip(RoundedCornerShape(50))
                        .clickable(onClick = onClear)
                        .padding(horizontal = 12.dp, vertical = 8.dp),
                )
            }
            NimayIconButton(
                NimayIcons.Speaker,
                if (state.autoSpeak) "Slå av talesvar" else "Slå på talesvar",
                onClick = onToggleSpeak,
                tint = if (state.autoSpeak) colors.rav else colors.textDisabled,
            )
            NimayIconButton(NimayIcons.Mic, "Snakk", onClick = onTalk)
        }

        // ---- meldinger ----
        if (state.messages.isEmpty()) {
            TomTilstand(Modifier.weight(1f), brainOk = brainOk, onSend = onSend)
        } else {
            LazyColumn(
                state = listState,
                modifier = Modifier
                    .weight(1f)
                    .fillMaxWidth(),
                contentPadding = androidx.compose.foundation.layout.PaddingValues(
                    start = NimaySpace.gutter,
                    end = NimaySpace.gutter,
                    top = 8.dp,
                    bottom = 12.dp,
                ),
                verticalArrangement = Arrangement.spacedBy(10.dp),
            ) {
                items(state.messages) { m ->
                    Boble(m, onReadAloud = onReadAloud)
                }
                if (state.chatBusy) {
                    item { TenkerBoble() }
                }
            }
        }

        if (state.chatError != null && state.messages.isNotEmpty()) {
            Text(
                state.chatError,
                style = NimayType.labelS.copy(fontSize = 12.sp, lineHeight = 16.sp),
                color = colors.leire,
                modifier = Modifier.padding(horizontal = NimaySpace.gutter, vertical = 4.dp),
            )
        }

        // ---- skrivefelt ----
        val canSend = draft.trim().isNotEmpty() && !state.chatBusy
        Row(
            Modifier
                .fillMaxWidth()
                .padding(start = NimaySpace.gutter, end = NimaySpace.gutter, bottom = 12.dp),
            verticalAlignment = Alignment.Bottom,
        ) {
            Box(
                Modifier
                    .weight(1f)
                    .heightIn(min = 46.dp)
                    .clip(NimayRadius.lShape)
                    .background(colors.surface1)
                    .border(1.dp, if (focused) colors.rav else colors.fieldBorder, NimayRadius.lShape)
                    .padding(horizontal = 16.dp, vertical = 13.dp),
                contentAlignment = Alignment.CenterStart,
            ) {
                if (draft.isEmpty()) {
                    Text(
                        if (state.chatBusy) "Nimay tenker …" else "Skriv til Nimay",
                        style = NimayType.bodyM,
                        color = colors.textTertiary,
                    )
                }
                BasicTextField(
                    value = draft,
                    onValueChange = { draft = it },
                    textStyle = NimayType.bodyM.copy(color = colors.textPrimary),
                    cursorBrush = SolidColor(colors.rav),
                    maxLines = 4,
                    modifier = Modifier
                        .fillMaxWidth()
                        .onFocusChanged { focused = it.isFocused },
                )
            }
            Spacer(Modifier.width(8.dp))
            Box(
                Modifier
                    .size(46.dp)
                    .clip(RoundedCornerShape(50))
                    .background(if (canSend) colors.rav else colors.surface3)
                    .clickable(enabled = canSend) {
                        val t = draft.trim()
                        draft = ""
                        onSend(t)
                    },
                contentAlignment = Alignment.Center,
            ) {
                Icon(
                    NimayIcons.Send,
                    contentDescription = "Send",
                    tint = if (canSend) colors.ravOn else colors.textDisabled,
                    modifier = Modifier.size(20.dp),
                )
            }
        }
    }
}

@Composable
private fun TomTilstand(modifier: Modifier, brainOk: Boolean, onSend: (String) -> Unit) {
    val colors = NimayTheme.colors
    Column(
        modifier
            .fillMaxWidth()
            .padding(horizontal = NimaySpace.gutter),
        verticalArrangement = Arrangement.Center,
    ) {
        Text(
            "Hei.",
            style = NimayType.displayM.copy(fontFamily = SchibstedGrotesk),
            color = colors.textPrimary,
        )
        Spacer(Modifier.height(6.dp))
        Text(
            if (brainOk) {
                "Jeg er her. Spør om hva som helst, eller be meg huske noe."
            } else {
                "Jeg får ikke kontakt med språkmodellen akkurat nå. Sjekk at Nimay kjører på PC-en."
            },
            style = NimayType.bodyM,
            color = colors.textSecondary,
        )
        Spacer(Modifier.height(NimaySpace.x16))
        FORSLAG.forEach { f ->
            Row(
                Modifier
                    .fillMaxWidth()
                    .clip(NimayRadius.mShape)
                    .background(colors.surface1)
                    .border(1.dp, colors.hairline, NimayRadius.mShape)
                    .clickable(enabled = brainOk) { onSend(f) }
                    .padding(horizontal = 14.dp, vertical = 12.dp)
            ) {
                Text(
                    f,
                    style = NimayType.labelL,
                    color = if (brainOk) colors.textSecondary else colors.textDisabled,
                )
            }
            Spacer(Modifier.height(8.dp))
        }
    }
}

@Composable
private fun Boble(m: ChatMessage, onReadAloud: (String) -> Unit) {
    val colors = NimayTheme.colors
    val fraMeg = m.role == "user"
    Row(
        Modifier.fillMaxWidth(),
        horizontalArrangement = if (fraMeg) Arrangement.End else Arrangement.Start,
    ) {
        Column(
            Modifier
                .fillMaxWidth(0.86f)
                .clip(
                    if (fraMeg) {
                        RoundedCornerShape(18.dp, 18.dp, 4.dp, 18.dp)
                    } else {
                        RoundedCornerShape(18.dp, 18.dp, 18.dp, 4.dp)
                    }
                )
                .background(if (fraMeg) colors.rav else colors.surface2)
                .padding(horizontal = 14.dp, vertical = 11.dp)
        ) {
            Text(
                m.text,
                style = NimayType.bodyM,
                color = if (fraMeg) colors.ravOn else if (m.feil) colors.leire else colors.textPrimary,
            )
            if (!fraMeg && !m.feil) {
                Spacer(Modifier.height(6.dp))
                Row(verticalAlignment = Alignment.CenterVertically) {
                    if (m.tools.isNotEmpty()) {
                        Text(
                            m.tools.joinToString(", ") { it.replace('_', ' ') },
                            style = NimayType.labelS.copy(fontSize = 10.5.sp),
                            color = colors.textTertiary,
                        )
                        Spacer(Modifier.width(8.dp))
                    }
                    Text(
                        m.klokke,
                        style = NimayType.labelS.copy(fontSize = 10.5.sp),
                        color = colors.textDisabled,
                    )
                    Spacer(Modifier.weight(1f))
                    Text(
                        "Les opp",
                        style = NimayType.labelS.copy(fontSize = 11.sp),
                        color = colors.textTertiary,
                        modifier = Modifier
                            .clip(RoundedCornerShape(50))
                            .clickable { onReadAloud(m.text) }
                            .padding(horizontal = 8.dp, vertical = 4.dp),
                    )
                }
            }
        }
    }
}

@Composable
private fun TenkerBoble() {
    val colors = NimayTheme.colors
    Row(Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.Start) {
        Box(
            Modifier
                .clip(RoundedCornerShape(18.dp, 18.dp, 18.dp, 4.dp))
                .background(colors.surface2)
                .padding(horizontal = 16.dp, vertical = 12.dp)
        ) {
            Text("…", style = NimayType.bodyM, color = colors.textTertiary)
        }
    }
}
