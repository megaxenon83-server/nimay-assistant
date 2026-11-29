package no.nimay.app.ui

import android.content.Context
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.setValue

/**
 * Lokale innstillinger for skjelettet. Persisteres i SharedPreferences.
 */
class AppSettings(context: Context) {

    private val prefs = context.getSharedPreferences("nimay_settings", Context.MODE_PRIVATE)

    var darkTheme: Boolean by mutableStateOf(prefs.getBoolean("dark_theme", true))
        private set

    var reducedMotion: Boolean by mutableStateOf(prefs.getBoolean("reduced_motion", false))
        private set

    var haptics: Boolean by mutableStateOf(prefs.getBoolean("haptics", true))
        private set

    var captions: Boolean by mutableStateOf(prefs.getBoolean("captions", true))
        private set

    /** Demo-data er av som standard. Brukeren kan sla det pa for a se eksempelet. */
    var demoMode: Boolean by mutableStateOf(prefs.getBoolean("demo_mode", false))
        private set

    fun updateDarkTheme(value: Boolean) {
        darkTheme = value
        prefs.edit().putBoolean("dark_theme", value).apply()
    }

    fun updateReducedMotion(value: Boolean) {
        reducedMotion = value
        prefs.edit().putBoolean("reduced_motion", value).apply()
    }

    fun updateHaptics(value: Boolean) {
        haptics = value
        prefs.edit().putBoolean("haptics", value).apply()
    }

    fun updateDemoMode(value: Boolean) {
        demoMode = value
        prefs.edit().putBoolean("demo_mode", value).apply()
    }

    fun updateCaptions(value: Boolean) {
        captions = value
        prefs.edit().putBoolean("captions", value).apply()
    }
}
