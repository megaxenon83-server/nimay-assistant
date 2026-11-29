@file:OptIn(androidx.compose.ui.text.ExperimentalTextApi::class)

package no.nimay.app.ui.theme

import androidx.compose.ui.text.TextStyle
import androidx.compose.ui.text.font.Font
import androidx.compose.ui.text.font.FontFamily
import androidx.compose.ui.text.font.FontVariation
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.sp
import no.nimay.app.R

/**
 * Typografi (§3). Fraunces til display/titler, Schibsted Grotesk til UI og tekst,
 * JetBrains Mono til tekniske verdier. Variabelaksene skrus mot «rolig»:
 * Fraunces SOFT 40 / WONK 0 (§3.1).
 */
private fun fraunces(weight: Int) = Font(
    resId = R.font.fraunces,
    weight = FontWeight(weight),
    variationSettings = FontVariation.Settings(
        FontVariation.weight(weight),
        FontVariation.Setting("SOFT", 40f),
        FontVariation.Setting("WONK", 0f),
    ),
)

private fun schibsted(weight: Int) = Font(
    resId = R.font.schibsted_grotesk,
    weight = FontWeight(weight),
    variationSettings = FontVariation.Settings(FontVariation.weight(weight)),
)

private fun jetbrains(weight: Int) = Font(
    resId = R.font.jetbrains_mono,
    weight = FontWeight(weight),
    variationSettings = FontVariation.Settings(FontVariation.weight(weight)),
)

val Fraunces = FontFamily(fraunces(400), fraunces(500), fraunces(600))
val SchibstedGrotesk = FontFamily(schibsted(400), schibsted(500), schibsted(600))
val JetBrainsMono = FontFamily(jetbrains(400), jetbrains(500))

/** Typeskalaen (§3.2). Én kilde — skjermene bruker disse, ikke egne sp-verdier. */
object NimayType {
    val displayL = TextStyle(
        fontFamily = Fraunces, fontWeight = FontWeight(400),
        fontSize = 36.sp, lineHeight = 40.sp, letterSpacing = (-0.36).sp,
    )
    val displayM = TextStyle(
        fontFamily = Fraunces, fontWeight = FontWeight(400),
        fontSize = 30.sp, lineHeight = 36.sp, letterSpacing = (-0.30).sp,
    )
    val titleL = TextStyle(
        fontFamily = Fraunces, fontWeight = FontWeight(500),
        fontSize = 24.sp, lineHeight = 30.sp, letterSpacing = (-0.12).sp,
    )
    val titleM = TextStyle(
        fontFamily = Fraunces, fontWeight = FontWeight(500),
        fontSize = 20.sp, lineHeight = 26.sp,
    )
    val titleS = TextStyle(
        fontFamily = SchibstedGrotesk, fontWeight = FontWeight(600),
        fontSize = 17.sp, lineHeight = 24.sp,
    )
    val bodyL = TextStyle(
        fontFamily = SchibstedGrotesk, fontWeight = FontWeight(400),
        fontSize = 16.sp, lineHeight = 26.sp,
    )
    val bodyM = TextStyle(
        fontFamily = SchibstedGrotesk, fontWeight = FontWeight(400),
        fontSize = 15.sp, lineHeight = 22.sp,
    )
    val labelL = TextStyle(
        fontFamily = SchibstedGrotesk, fontWeight = FontWeight(500),
        fontSize = 14.sp, lineHeight = 20.sp,
    )
    val labelS = TextStyle(
        fontFamily = SchibstedGrotesk, fontWeight = FontWeight(500),
        fontSize = 13.sp, lineHeight = 18.sp,
    )
    val micro = TextStyle(
        fontFamily = SchibstedGrotesk, fontWeight = FontWeight(600),
        fontSize = 11.sp, lineHeight = 14.sp, letterSpacing = 0.88.sp,
    )
    val mono = TextStyle(
        fontFamily = JetBrainsMono, fontWeight = FontWeight(400),
        fontSize = 13.sp, lineHeight = 21.sp,
    )
}
