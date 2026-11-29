package no.nimay.app.ui.theme

import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.unit.dp
import androidx.compose.animation.core.CubicBezierEasing
import androidx.compose.animation.core.Easing

/**
 * Designtokens fra docs/design/DESIGN.md §4–§6.
 *
 * Alle farger er semantiske. Skjermene skal aldri vite om de er i mørk eller lys modus,
 * og skal aldri hardkode en HEX-verdi. Mørk modus er primær; lys er utledet (§4.3).
 */
object NimayColors {
    // Nøytralrampe — mørk (primær)
    val n1000 = Color(0xFF0E0D0B)
    val n950 = Color(0xFF14120F)
    val n900 = Color(0xFF1A1714)
    val n850 = Color(0xFF221E1A)
    val n800 = Color(0xFF2B2621)
    val n700 = Color(0xFF3D342B)
    val n600 = Color(0xFF786C5B)
    val n550 = Color(0xFF6E655A)
    val n400 = Color(0xFF948A7C)
    val n300 = Color(0xFFB5AB9D)
    val n100 = Color(0xFFF2EDE6)

    // Meningsbærende farger (§4.2)
    val rav = Color(0xFFD9A566)
    val ravTrykket = Color(0xFFC2904F)
    val ravPaa = Color(0xFF1A1206)
    val ravDempet = Color(0xFF2A2118)
    val fjord = Color(0xFF8FB0AA)
    val fjordDempet = Color(0xFF1B2422)
    val leire = Color(0xFFD9887B)
    val leireDempet = Color(0xFF2A1C19)
    val noytral = Color(0xFF9C9285)
    val noytralDempet = Color(0xFF201D19)
    val fokusring = Color(0xFFF5E6CF)

    // Lys modus (§4.3)
    val lBase = Color(0xFFEDE8DF)
    val lBg = Color(0xFFF6F3EF)
    val lFlate1 = Color(0xFFFDFBF8)
    val lFlate2 = Color(0xFFFFFFFF)
    val lFlate3 = Color(0xFFEDE8DF)
    val lHaarfin = Color(0xFFE7E0D5)
    val lFelt = Color(0xFF968975)
    val lTekstPrimaer = Color(0xFF1C1917)
    val lTekstSekundaer = Color(0xFF5C5449)
    val lTekstTertiaer = Color(0xFF756B5D)
    val lTekstDeaktivert = Color(0xFFA79C8B)
    val lRav = Color(0xFF8A5A22)
    val lRavPaa = Color(0xFFFFF8EC)
    val lFjord = Color(0xFF3F6660)
    val lLeire = Color(0xFFA8412F)
    val lNoytral = Color(0xFF6B6154)
}

/** Semantiske roller. Brukes av alle skjermer og komponenter. */
data class NimayPalette(
    val isDark: Boolean,
    val bgBase: Color,
    val bg: Color,
    val surface1: Color,
    val surface2: Color,
    val surface3: Color,
    val hairline: Color,
    val fieldBorder: Color,
    val textPrimary: Color,
    val textSecondary: Color,
    val textTertiary: Color,
    val textDisabled: Color,
    val rav: Color,
    val ravPressed: Color,
    val ravOn: Color,
    val ravDim: Color,
    val fjord: Color,
    val fjordDim: Color,
    val leire: Color,
    val leireDim: Color,
    val neutral: Color,
    val neutralDim: Color,
    val focusRing: Color,
) {
    /** Temperatur (§2.2): varm = menneske, kald = maskin, nøytral = ingenting. */
    val scrim: Color get() = if (isDark) Color(0x99000000) else Color(0x331C1917)
}

val NimayDarkPalette = NimayPalette(
    isDark = true,
    bgBase = NimayColors.n1000,
    bg = NimayColors.n950,
    surface1 = NimayColors.n900,
    surface2 = NimayColors.n850,
    surface3 = NimayColors.n800,
    hairline = NimayColors.n700,
    fieldBorder = NimayColors.n600,
    textPrimary = NimayColors.n100,
    textSecondary = NimayColors.n300,
    textTertiary = NimayColors.n400,
    textDisabled = NimayColors.n550,
    rav = NimayColors.rav,
    ravPressed = NimayColors.ravTrykket,
    ravOn = NimayColors.ravPaa,
    ravDim = NimayColors.ravDempet,
    fjord = NimayColors.fjord,
    fjordDim = NimayColors.fjordDempet,
    leire = NimayColors.leire,
    leireDim = NimayColors.leireDempet,
    neutral = NimayColors.noytral,
    neutralDim = NimayColors.noytralDempet,
    focusRing = NimayColors.fokusring,
)

val NimayLightPalette = NimayPalette(
    isDark = false,
    bgBase = NimayColors.lBase,
    bg = NimayColors.lBg,
    surface1 = NimayColors.lFlate1,
    surface2 = NimayColors.lFlate2,
    surface3 = NimayColors.lFlate3,
    hairline = NimayColors.lHaarfin,
    fieldBorder = NimayColors.lFelt,
    textPrimary = NimayColors.lTekstPrimaer,
    textSecondary = NimayColors.lTekstSekundaer,
    textTertiary = NimayColors.lTekstTertiaer,
    textDisabled = NimayColors.lTekstDeaktivert,
    rav = NimayColors.lRav,
    ravPressed = NimayColors.lRav,
    ravOn = NimayColors.lRavPaa,
    ravDim = Color(0xFFF0E3CE),
    fjord = NimayColors.lFjord,
    fjordDim = Color(0xFFE2EAE7),
    leire = NimayColors.lLeire,
    leireDim = Color(0xFFF6E3DD),
    neutral = NimayColors.lNoytral,
    neutralDim = Color(0xFFE9E4DA),
    focusRing = Color(0xFF7A5A22),
)

/** Spacing (§5.1). Alle mål er multipler av 4; 4 og 12 er optiske unntak. */
object NimaySpace {
    val x2 = 2.dp
    val x4 = 4.dp
    val x8 = 8.dp
    val x12 = 12.dp
    val x16 = 16.dp
    val gutter = 20.dp
    val x24 = 24.dp
    val x32 = 32.dp
    val x48 = 48.dp
    val x64 = 64.dp
}

/** Radius (§6.1). Fem trinn, ingen flere. */
object NimayRadius {
    val xs = 6.dp
    val s = 10.dp
    val m = 14.dp
    val l = 20.dp

    val xsShape = RoundedCornerShape(xs)
    val sShape = RoundedCornerShape(s)
    val mShape = RoundedCornerShape(m)
    val lShape = RoundedCornerShape(l)
    val fullShape = RoundedCornerShape(percent = 50)
}

/** Bevegelse (§8.1–§8.2). Nimays fire kurver og seks varigheter. */
object NimayMotion {
    const val instant = 90
    const val quick = 160
    const val base = 240
    const val slow = 360
    const val breath = 3200
    const val spin = 2400

    val standard: Easing = CubicBezierEasing(0.2f, 0f, 0f, 1f)
    val enter: Easing = CubicBezierEasing(0.05f, 0.7f, 0.1f, 1f)
    val calm: Easing = CubicBezierEasing(0.37f, 0f, 0.28f, 1f)
    val exit: Easing = CubicBezierEasing(0.3f, 0f, 1f, 1f)
}
