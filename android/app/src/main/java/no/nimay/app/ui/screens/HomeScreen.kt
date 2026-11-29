package no.nimay.app.ui.screens

import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxHeight
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.heightIn
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.layout.statusBarsPadding
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.verticalScroll
import androidx.compose.material3.Icon
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateListOf
import androidx.compose.runtime.remember
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.vector.ImageVector
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.style.TextDecoration
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import no.nimay.app.ui.NimayHaptics
import no.nimay.app.ui.NimayIcons
import no.nimay.app.ui.components.Hairline
import no.nimay.app.ui.components.MicroLabel
import no.nimay.app.ui.components.SectionHeader
import no.nimay.app.ui.components.TalkButton
import no.nimay.app.ui.components.TalkMode
import no.nimay.app.ui.theme.NimayRadius
import no.nimay.app.ui.theme.NimaySpace
import no.nimay.app.ui.theme.NimayTheme
import no.nimay.app.ui.theme.NimayType
import no.nimay.app.ui.theme.SchibstedGrotesk
import java.time.LocalDate
import java.time.LocalTime
import java.time.format.TextStyle
import java.util.Locale

private data class TimelineEntry(
    val time: String,
    val title: String,
    val meta: String,
    val icon: ImageVector,
)

private val demoDay = listOf(
    TimelineEntry("08:30", "Tannlege", "Ingrid · Tannlege Vika · 45 min", NimayIcons.Calendar),
    TimelineEntry("15:15", "Fotballtrening", "Emil · hentes av Jonas 16:45", NimayIcons.Calendar),
    TimelineEntry("16:30", "Send med svømmebagen", "Påminnelse · Emil", NimayIcons.Bell),
    TimelineEntry("I dag", "Bestille time til bilen", "Gjøremål · Jonas", NimayIcons.Task),
)

/**
 * Hjem (§8, mockup 01). Daglinjen er én leseretning, ikke tre kortstabler.
 * Innholdet i fase 2 er demodata — det finnes ingen kalenderintegrasjon ennå.
 */
@Composable
fun HomeScreen(
    haptics: NimayHaptics,
    hapticsEnabled: Boolean,
    onTalk: () -> Unit,
    onChat: () -> Unit,
    demoMode: Boolean = false,
    handleliste: List<String> = emptyList(),
    ferdige: List<String> = emptyList(),
    onAddItem: (List<String>) -> Unit = {},
    onToggleDone: (String, Boolean) -> Unit = { _, _ -> },
) {
    val colors = NimayTheme.colors
    val scroll = rememberScrollState()
    val day = remember(demoMode) { if (demoMode) demoDay else emptyList() }
    val grocery = remember(demoMode, handleliste, ferdige) {
        mutableStateListOf<Pair<String, Boolean>>().apply {
            if (demoMode) {
                addAll(
                    listOf(
                        "Brød" to true,
                        "Melk" to false,
                        "Kjøttdeig" to false,
                        "Epler" to false,
                        "Tacosaus" to false,
                    )
                )
            } else {
                handleliste.forEach { add(it to false) }
                ferdige.forEach { add(it to true) }
            }
        }
    }

    val visLeggTil = androidx.compose.runtime.remember { androidx.compose.runtime.mutableStateOf(false) }

    fun haptic(action: () -> Unit) {
        if (hapticsEnabled) action()
    }

    Column(
        Modifier
            .fillMaxSize()
            .background(colors.bg)
    ) {
        Column(
            Modifier
                .weight(1f)
                .statusBarsPadding()
                .verticalScroll(scroll)
                .padding(horizontal = NimaySpace.gutter)
        ) {
            Spacer(Modifier.height(NimaySpace.x8))
            MicroLabel(norwegianDate())
            Spacer(Modifier.height(7.dp))
            Text(
                text = greeting(),
                style = NimayType.displayM,
                color = colors.textPrimary,
            )
            if (demoMode) {
                Spacer(Modifier.height(NimaySpace.x8))
                Row(verticalAlignment = Alignment.CenterVertically) {
                    Icon(NimayIcons.CloudRain, contentDescription = null, tint = colors.textTertiary, modifier = Modifier.size(16.dp))
                    Spacer(Modifier.width(6.dp))
                    Text("3° · Lett regn · Oslo", style = NimayType.labelS, color = colors.textSecondary)
                }
            }

            if (demoMode) {
                Spacer(Modifier.height(NimaySpace.x12))
                SuggestionRow(
                    label = "Forslag · i morgen 07:00",
                    text = "Sette påminnelse om søppelbilen?",
                    onClick = { haptic { haptics.tick() } },
                )
            }

            Spacer(Modifier.height(NimaySpace.x16))
            SectionHeader(
                title = "I dag",
                trailing = if (day.isEmpty()) "" else "${day.size} poster",
            )
            if (day.isEmpty()) {
                Text(
                    "Ingen avtaler i dag.",
                    style = NimayType.bodyM,
                    color = colors.textTertiary,
                    modifier = Modifier.padding(start = 12.dp, top = 6.dp, bottom = 6.dp),
                )
            }
            Column {
                day.forEachIndexed { index, entry ->
                    TimelineRow(
                        entry = entry,
                        isFirst = index == 0,
                        isLast = index == day.lastIndex,
                    )
                }
            }

            Spacer(Modifier.height(NimaySpace.x16))
            GroceryCard(
                onAdd = { visLeggTil.value = true },
                items = grocery,
                onToggle = { index ->
                    val (vare, ferdig) = grocery[index]
                    grocery[index] = vare to !ferdig
                    haptic { haptics.tick() }
                    if (!demoMode) onToggleDone(vare, !ferdig)
                },
            )
            Spacer(Modifier.height(NimaySpace.x32))
        }

        Dock(
            haptics = haptics,
            hapticsEnabled = hapticsEnabled,
            onTalk = onTalk,
            onChat = onChat,
        )
    }
}

@Composable
private fun SuggestionRow(label: String, text: String, onClick: () -> Unit) {
    val colors = NimayTheme.colors
    Row(
        Modifier
            .fillMaxWidth()
            .clip(NimayRadius.sShape)
            .background(colors.ravDim)
            .clickable(onClick = onClick)
            .padding(start = 13.dp, end = 12.dp, top = 10.dp, bottom = 10.dp),
        verticalAlignment = Alignment.Top,
    ) {
        Box(
            Modifier
                .padding(top = 6.dp)
                .size(7.dp)
                .clip(RoundedCornerShape(50))
                .background(colors.rav)
        )
        Spacer(Modifier.width(10.dp))
        Column(Modifier.weight(1f)) {
            MicroLabel(label, color = colors.rav)
            Spacer(Modifier.height(3.dp))
            Text(text, style = NimayType.labelL.copy(fontSize = 14.sp, lineHeight = 20.sp), color = colors.textPrimary)
        }
        Icon(
            NimayIcons.ChevronRight,
            contentDescription = null,
            tint = colors.rav.copy(alpha = 0.8f),
            modifier = Modifier
                .padding(top = 3.dp)
                .size(16.dp),
        )
    }
}

@Composable
private fun TimelineRow(entry: TimelineEntry, isFirst: Boolean, isLast: Boolean) {
    val colors = NimayTheme.colors
    Row(Modifier.fillMaxWidth().height(52.dp)) {
        Text(
            text = entry.time,
            style = NimayType.labelS.copy(fontFeatureSettings = "tnum"),
            color = colors.textTertiary,
            modifier = Modifier
                .width(44.dp)
                .padding(top = 6.dp),
            textAlign = androidx.compose.ui.text.style.TextAlign.End,
        )
        // Tidslinjen: én hårfin linje gjennom raden, prikken oppå.
        Box(
            Modifier
                .width(19.dp)
                .fillMaxHeight(),
            contentAlignment = Alignment.TopCenter,
        ) {
            Box(
                Modifier
                    .padding(top = if (isFirst) 12.dp else 0.dp)
                    .width(1.dp)
                    .fillMaxHeight()
                    .background(if (isLast) Color.Transparent else colors.hairline)
            )
            Box(
                Modifier
                    .padding(top = 12.dp)
                    .size(7.dp)
                    .clip(RoundedCornerShape(50))
                    .background(colors.textSecondary)
            )
        }
        Row(Modifier.weight(1f).padding(top = 6.dp), verticalAlignment = Alignment.Top) {
            Icon(entry.icon, contentDescription = null, tint = colors.textTertiary, modifier = Modifier.size(15.dp))
            Spacer(Modifier.width(6.dp))
            Column {
                Text(
                    text = entry.title,
                    style = NimayType.bodyM.copy(fontWeight = FontWeight(500)),
                    color = colors.textPrimary,
                )
                Text(entry.meta, style = NimayType.labelS.copy(fontSize = 12.5.sp, lineHeight = 16.sp), color = colors.textTertiary)
            }
        }
    }
}

@Composable
private fun GroceryCard(
    items: List<Pair<String, Boolean>>,
    onAdd: () -> Unit = {},
    onToggle: (Int) -> Unit,
) {
    val colors = NimayTheme.colors
    val done = items.count { it.second }
    Column(
        Modifier
            .fillMaxWidth()
            .clip(NimayRadius.mShape)
            .background(colors.surface1)
            .padding(start = 12.dp, end = 12.dp, top = 13.dp, bottom = 6.dp)
    ) {
        Row(
            Modifier.fillMaxWidth().padding(horizontal = 2.dp),
            horizontalArrangement = Arrangement.SpaceBetween,
            verticalAlignment = Alignment.Bottom,
        ) {
            Text("Handleliste", style = NimayType.titleS.copy(fontSize = 16.sp), color = colors.textPrimary)
            Text("$done av ${items.size}", style = NimayType.labelS.copy(fontSize = 12.sp), color = colors.textTertiary)
        }
        Spacer(Modifier.height(NimaySpace.x8))
        items.forEachIndexed { index, (label, checked) ->
            GroceryRow(label = label, checked = checked, onClick = { onToggle(index) })
        }
        Row(
            Modifier
                .fillMaxWidth()
                .height(38.dp)
                .clip(NimayRadius.xsShape)
                .clickable(onClick = onAdd)
                .padding(horizontal = 2.dp),
            verticalAlignment = Alignment.CenterVertically,
        ) {
            Icon(NimayIcons.Plus, contentDescription = null, tint = colors.textTertiary, modifier = Modifier.size(16.dp))
            Spacer(Modifier.width(NimaySpace.x8))
            Text("Legg til", style = NimayType.labelL, color = colors.textTertiary)
        }
    }
}

@Composable
private fun AddItemDialog(onDismiss: () -> Unit, onAdd: (List<String>) -> Unit) {
    val colors = NimayTheme.colors
    val tekst = androidx.compose.runtime.remember { androidx.compose.runtime.mutableStateOf("") }
    androidx.compose.ui.window.Dialog(onDismissRequest = onDismiss) {
        androidx.compose.foundation.layout.Column(
            androidx.compose.ui.Modifier
                .fillMaxWidth()
                .clip(NimayRadius.lShape)
                .background(colors.surface2)
                .padding(NimaySpace.gutter)
        ) {
            Text("Legg til på handlelisten", style = NimayType.titleM, color = colors.textPrimary)
            Spacer(Modifier.height(NimaySpace.x12))
            Box(
                androidx.compose.ui.Modifier
                    .fillMaxWidth()
                    .heightIn(min = 44.dp)
                    .clip(NimayRadius.sShape)
                    .background(colors.surface1)
                    .padding(horizontal = 14.dp, vertical = 12.dp)
            ) {
                if (tekst.value.isEmpty()) {
                    Text("F.eks. melk, brød", style = NimayType.bodyM, color = colors.textTertiary)
                }
                androidx.compose.foundation.text.BasicTextField(
                    value = tekst.value,
                    onValueChange = { tekst.value = it },
                    textStyle = NimayType.bodyM.copy(color = colors.textPrimary),
                    cursorBrush = androidx.compose.ui.graphics.SolidColor(colors.rav),
                    modifier = androidx.compose.ui.Modifier.fillMaxWidth(),
                )
            }
            Spacer(Modifier.height(NimaySpace.x16))
            Row(Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.End) {
                Text(
                    "Avbryt",
                    style = NimayType.labelL,
                    color = colors.textTertiary,
                    modifier = Modifier
                        .clip(RoundedCornerShape(50))
                        .clickable(onClick = onDismiss)
                        .padding(horizontal = 14.dp, vertical = 10.dp),
                )
                Spacer(Modifier.width(8.dp))
                Text(
                    "Legg til",
                    style = NimayType.labelL,
                    color = colors.ravOn,
                    modifier = Modifier
                        .clip(RoundedCornerShape(50))
                        .background(colors.rav)
                        .clickable {
                            val varer = tekst.value.split(',').map { it.trim() }.filter { it.isNotEmpty() }
                            if (varer.isNotEmpty()) onAdd(varer)
                            onDismiss()
                        }
                        .padding(horizontal = 16.dp, vertical = 10.dp),
                )
            }
        }
    }
}

@Composable
private fun GroceryRow(label: String, checked: Boolean, onClick: () -> Unit) {
    val colors = NimayTheme.colors
    Row(
        Modifier
            .fillMaxWidth()
            .height(40.dp)
            .clip(NimayRadius.xsShape)
            .clickable(onClick = onClick),
        verticalAlignment = Alignment.CenterVertically,
    ) {
        Box(
            Modifier
                .size(21.dp)
                .clip(NimayRadius.xsShape)
                .then(
                    if (checked) {
                        Modifier.background(colors.rav)
                    } else {
                        Modifier.border(1.5.dp, colors.fieldBorder, NimayRadius.xsShape)
                    }
                ),
            contentAlignment = Alignment.Center,
        ) {
            if (checked) {
                Icon(NimayIcons.Check, contentDescription = null, tint = colors.ravOn, modifier = Modifier.size(13.dp))
            }
        }
        Spacer(Modifier.width(10.dp))
        Text(
            text = label,
            style = NimayType.bodyM,
            color = if (checked) colors.textTertiary else colors.textPrimary,
            textDecoration = if (checked) TextDecoration.LineThrough else null,
        )
    }
}

@Composable
private fun Dock(
    haptics: NimayHaptics,
    hapticsEnabled: Boolean,
    onTalk: () -> Unit,
    onChat: () -> Unit,
) {
    val colors = NimayTheme.colors
    Column(
        Modifier
            .fillMaxWidth()
            .background(colors.bg)
            .padding(top = NimaySpace.x8, bottom = NimaySpace.x4),
        horizontalAlignment = Alignment.CenterHorizontally,
    ) {
        Hairline()
        Spacer(Modifier.height(NimaySpace.x8))
        TalkButton(
            mode = TalkMode.Idle,
            contentDescription = "Start talemodus",
            onClick = {
                if (hapticsEnabled) haptics.click()
                onTalk()
            },
        )
        Text("Trykk for å snakke", style = NimayType.labelS, color = colors.textSecondary)
        Row(
            Modifier
                .height(40.dp)
                .clip(RoundedCornerShape(50))
                .clickable(onClick = onChat)
                .padding(horizontal = 12.dp),
            verticalAlignment = Alignment.CenterVertically,
        ) {
            Icon(NimayIcons.Keyboard, contentDescription = null, tint = colors.textTertiary, modifier = Modifier.size(16.dp))
            Spacer(Modifier.width(6.dp))
            Text("Skriv i stedet", style = NimayType.labelS, color = colors.textTertiary)
        }
    }
}

private fun norwegianDate(): String {
    val locale = Locale.forLanguageTag("nb-NO")
    val today = LocalDate.now()
    val day = today.dayOfWeek.getDisplayName(TextStyle.FULL, locale)
    val month = today.month.getDisplayName(TextStyle.FULL, locale)
    return "${day.replaceFirstChar { it.uppercase() }} ${today.dayOfMonth}. $month"
}

private fun greeting(): String {
    val hour = LocalTime.now().hour
    val name = ""
    return when {
        hour < 5 -> if (name.isBlank()) "God natt" else "God natt, $name"
        hour < 10 -> if (name.isBlank()) "God morgen" else "God morgen, $name"
        hour < 12 -> if (name.isBlank()) "God formiddag" else "God formiddag, $name"
        hour < 18 -> if (name.isBlank()) "God ettermiddag" else "God ettermiddag, $name"
        else -> if (name.isBlank()) "God kveld" else "God kveld, $name"
    }
}
