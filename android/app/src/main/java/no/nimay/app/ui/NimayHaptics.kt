package no.nimay.app.ui

import android.content.Context
import android.os.Build
import android.os.VibrationEffect
import android.os.Vibrator
import android.os.VibratorManager

/**
 * Haptikk (§9). Maks én hendelse per 300 ms, og ingenting når enheten ikke
 * støtter effekter. Nivåene følger §9.1 — ikke en enkelt «vibrer»-lyd overalt.
 */
class NimayHaptics(context: Context) {

    private val vibrator: Vibrator? = try {
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.S) {
            (context.getSystemService(Context.VIBRATOR_MANAGER_SERVICE) as? VibratorManager)
                ?.defaultVibrator
        } else {
            @Suppress("DEPRECATION")
            context.getSystemService(Context.VIBRATOR_SERVICE) as? Vibrator
        }
    } catch (t: Throwable) {
        null
    }

    private var lastAt = 0L

    val supported: Boolean
        get() = vibrator?.hasVibrator() == true

    fun tick() = play(12, 60, VibrationEffect.EFFECT_TICK)
    fun click() = play(40, 110, VibrationEffect.EFFECT_CLICK)
    fun heavy() = play(60, 180, VibrationEffect.EFFECT_HEAVY_CLICK)

    /** «Nå har jeg hørt deg» — §9.1 `dobbel`. */
    fun doubleTick() {
        val v = vibrator ?: return
        if (!supported) return
        if (!throttle()) return
        try {
            v.vibrate(
                VibrationEffect.createWaveform(
                    longArrayOf(0, 18, 70, 26, 92),
                    intArrayOf(-1, 0, -1, 0, -1),
                    -1,
                )
            )
        } catch (_: Throwable) {
        }
    }

    private fun play(durationMs: Long, amplitude: Int, effectId: Int) {
        val v = vibrator ?: return
        if (!supported) return
        if (!throttle()) return
        try {
            // createPredefined finnes fra API 29; enkelte enheter kaster selv om
            // effekten er deklarert, så vi faller tilbake til en one-shot.
            val effect = try {
                VibrationEffect.createPredefined(effectId)
            } catch (_: Throwable) {
                VibrationEffect.createOneShot(durationMs, amplitude.coerceIn(1, 255))
            }
            v.vibrate(effect)
        } catch (_: Throwable) {
        }
    }

    private fun throttle(): Boolean {
        val now = android.os.SystemClock.elapsedRealtime()
        if (now - lastAt < 300) return false
        lastAt = now
        return true
    }
}
