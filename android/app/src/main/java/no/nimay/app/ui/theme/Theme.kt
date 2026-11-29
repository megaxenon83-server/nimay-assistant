package no.nimay.app.ui.theme

import androidx.compose.foundation.isSystemInDarkTheme
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Shapes
import androidx.compose.material3.Typography
import androidx.compose.material3.darkColorScheme
import androidx.compose.material3.lightColorScheme
import androidx.compose.runtime.Composable
import androidx.compose.runtime.CompositionLocalProvider
import androidx.compose.runtime.staticCompositionLocalOf
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.unit.dp

val LocalNimayColors = staticCompositionLocalOf<NimayPalette> { NimayDarkPalette }

/** §8.7: redusert bevegelse slår av puls, rotasjon og glid. */
val LocalReducedMotion = staticCompositionLocalOf { false }

/** Semantiske farger. Skjermene leser disse — aldri HEX direkte (§10.1). */
object NimayTheme {
    val colors: NimayPalette
        @Composable get() = LocalNimayColors.current

    val reducedMotion: Boolean
        @Composable get() = LocalReducedMotion.current
}

private fun nimayTypography() = Typography(
    displayLarge = NimayType.displayL,
    displayMedium = NimayType.displayM,
    displaySmall = NimayType.displayM,
    headlineLarge = NimayType.displayM,
    headlineMedium = NimayType.titleL,
    headlineSmall = NimayType.titleM,
    titleLarge = NimayType.titleL,
    titleMedium = NimayType.titleM,
    titleSmall = NimayType.titleS,
    bodyLarge = NimayType.bodyL,
    bodyMedium = NimayType.bodyM,
    bodySmall = NimayType.labelS,
    labelLarge = NimayType.labelL,
    labelMedium = NimayType.labelS,
    labelSmall = NimayType.micro,
)

private fun nimayShapes() = Shapes(
    extraSmall = RoundedCornerShape(NimayRadius.xs),
    small = RoundedCornerShape(NimayRadius.s),
    medium = RoundedCornerShape(NimayRadius.m),
    large = RoundedCornerShape(NimayRadius.l),
    extraLarge = RoundedCornerShape(28.dp),
)

/**
 * Nimays tema. Material 3 er grunnmuren (semantikk, fokus, tilgjengelighet),
 * men alle farger, former og typografi er overstyrt (§2.5).
 * Dynamisk farge er bevisst ikke brukt.
 */
@Composable
fun NimayTheme(
    darkTheme: Boolean = isSystemInDarkTheme(),
    reducedMotion: Boolean = false,
    content: @Composable () -> Unit,
) {
    val p = if (darkTheme) NimayDarkPalette else NimayLightPalette

    // M3-skjemaet fylles fra samme semantiske tokens, slik at M3-komponenter
    // som fortsatt brukes (f.eks. TextField) ikke faller tilbake til lilla.
    val scheme = if (darkTheme) {
        darkColorScheme(
            primary = p.rav,
            onPrimary = p.ravOn,
            primaryContainer = p.ravDim,
            onPrimaryContainer = p.rav,
            secondary = p.fjord,
            onSecondary = p.bg,
            secondaryContainer = p.fjordDim,
            onSecondaryContainer = p.fjord,
            tertiary = p.neutral,
            onTertiary = p.bg,
            background = p.bg,
            onBackground = p.textPrimary,
            surface = p.bg,
            onSurface = p.textPrimary,
            surfaceVariant = p.surface2,
            onSurfaceVariant = p.textSecondary,
            surfaceContainer = p.surface1,
            surfaceContainerHigh = p.surface2,
            surfaceContainerHighest = p.surface3,
            outline = p.fieldBorder,
            outlineVariant = p.hairline,
            error = p.leire,
            onError = p.bg,
            errorContainer = p.leireDim,
            onErrorContainer = p.leire,
            scrim = Color(0x99000000),
        )
    } else {
        lightColorScheme(
            primary = p.rav,
            onPrimary = p.ravOn,
            primaryContainer = p.ravDim,
            onPrimaryContainer = p.rav,
            secondary = p.fjord,
            onSecondary = Color.White,
            secondaryContainer = p.fjordDim,
            onSecondaryContainer = p.fjord,
            tertiary = p.neutral,
            onTertiary = Color.White,
            background = p.bg,
            onBackground = p.textPrimary,
            surface = p.bg,
            onSurface = p.textPrimary,
            surfaceVariant = p.surface2,
            onSurfaceVariant = p.textSecondary,
            surfaceContainer = p.surface1,
            surfaceContainerHigh = p.surface2,
            surfaceContainerHighest = p.surface3,
            outline = p.fieldBorder,
            outlineVariant = p.hairline,
            error = p.leire,
            onError = Color.White,
            errorContainer = p.leireDim,
            onErrorContainer = p.leire,
            scrim = Color(0x331C1917),
        )
    }

    CompositionLocalProvider(
        LocalNimayColors provides p,
        LocalReducedMotion provides reducedMotion,
    ) {
        MaterialTheme(
            colorScheme = scheme,
            typography = nimayTypography(),
            shapes = nimayShapes(),
            content = content,
        )
    }
}
