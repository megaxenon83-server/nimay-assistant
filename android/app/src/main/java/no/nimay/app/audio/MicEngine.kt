package no.nimay.app.audio

import android.content.Context
import android.media.AudioFormat
import android.media.AudioManager
import android.media.AudioRecord
import android.media.MediaRecorder
import android.media.audiofx.AcousticEchoCanceler
import android.media.audiofx.NoiseSuppressor
import android.os.Handler
import android.os.Looper
import android.util.Log
import java.util.concurrent.atomic.AtomicBoolean
import kotlin.math.log10
import kotlin.math.max
import kotlin.math.sqrt

/**
 * Mikrofon-inngang med ekte RMS-måling.
 *
 * Kilden er VOICE_COMMUNICATION, som er den kilden Android selv bruker til
 * samtaler og den eneste der plattformens [AcousticEchoCanceler] er ment å
 * virke. Vi slår på AEC når enheten rapporterer at den finnes, og rapporterer
 * ærlig tilbake hva som faktisk ble slått på — se research/09-android-aec.md.
 */
class MicEngine(private val context: Context) {

    data class AecInfo(
        val available: Boolean = false,
        val enabled: Boolean = false,
        val noiseSuppressor: Boolean = false,
        val source: String = "VOICE_COMMUNICATION",
        val sampleRate: Int = SAMPLE_RATE,
    )

    companion object {
        const val SAMPLE_RATE = 16_000
        private const val TAG = "NimayMic"
    }

    @Volatile
    var aecInfo: AecInfo = AecInfo()
        private set

    private var record: AudioRecord? = null
    private var aec: AcousticEchoCanceler? = null
    private var noise: NoiseSuppressor? = null
    private var thread: Thread? = null
    private val running = AtomicBoolean(false)

    /** Lyden som er tatt opp siden forrige start, klar for tale-til-tekst. */
    private val opptak = java.util.ArrayList<Short>(16_000 * 20)
    private val mainHandler = Handler(Looper.getMainLooper())
    private var errorSink: ((String) -> Unit)? = null

    val isRunning: Boolean get() = running.get()

    fun start(onLevel: (Float) -> Unit, onError: (String) -> Unit): Boolean {
        synchronized(opptak) { opptak.clear() }
        if (running.get()) return true

        val minBuffer = AudioRecord.getMinBufferSize(
            SAMPLE_RATE,
            AudioFormat.CHANNEL_IN_MONO,
            AudioFormat.ENCODING_PCM_16BIT,
        )
        if (minBuffer <= 0) {
            onError("Mikrofonen støtter ikke 16 kHz mono PCM på denne enheten.")
            return false
        }

        val audioManager = context.getSystemService(Context.AUDIO_SERVICE) as AudioManager
        audioManager.mode = AudioManager.MODE_IN_COMMUNICATION

        val rec = try {
            AudioRecord.Builder()
                .setAudioSource(MediaRecorder.AudioSource.VOICE_COMMUNICATION)
                .setAudioFormat(
                    AudioFormat.Builder()
                        .setEncoding(AudioFormat.ENCODING_PCM_16BIT)
                        .setSampleRate(SAMPLE_RATE)
                        .setChannelMask(AudioFormat.CHANNEL_IN_MONO)
                        .build()
                )
                .setBufferSizeInBytes(max(minBuffer * 2, 4096))
                .build()
        } catch (t: Throwable) {
            audioManager.mode = AudioManager.MODE_NORMAL
            onError("Klarte ikke å åpne mikrofonen: ${t.message ?: t::class.java.simpleName}")
            return false
        }

        if (rec.state != AudioRecord.STATE_INITIALIZED) {
            rec.release()
            audioManager.mode = AudioManager.MODE_NORMAL
            onError("Mikrofonen er opptatt eller utilgjengelig (STATE_UNINITIALIZED).")
            return false
        }

        val aecAvailable = try {
            AcousticEchoCanceler.isAvailable()
        } catch (t: Throwable) {
            false
        }
        if (aecAvailable) {
            aec = try {
                AcousticEchoCanceler.create(rec.audioSessionId)?.also {
                    it.enabled = true
                    Log.i(TAG, "AEC på: ${it.enabled}")
                }
            } catch (t: Throwable) {
                Log.w(TAG, "AEC feilet", t)
                null
            }
        }
        val nsEnabled = try {
            if (NoiseSuppressor.isAvailable()) {
                noise = NoiseSuppressor.create(rec.audioSessionId)?.also { it.enabled = true }
                noise?.enabled == true
            } else false
        } catch (t: Throwable) {
            false
        }

        aecInfo = AecInfo(
            available = aecAvailable,
            enabled = aec?.enabled == true,
            noiseSuppressor = nsEnabled,
        )

        record = rec
        errorSink = onError
        running.set(true)
        thread = Thread {
            val buffer = ShortArray(640) // 40 ms ved 16 kHz
            try {
                rec.startRecording()
                while (running.get()) {
                    val read = rec.read(buffer, 0, buffer.size)
                    if (read > 0) {
                        onLevel(levelOf(buffer, read))
            if (read > 0 && opptak.size < 16_000 * 30) {
                for (i in 0 until read) opptak.add(buffer[i])
            }
                    } else if (read < 0) {
                        postError("Mikrofonlesing feilet (kode $read).")
                        break
                    }
                }
            } catch (t: Throwable) {
                postError("Mikrofonen stoppet: ${t.message ?: t::class.java.simpleName}")
            } finally {
                running.set(false)
                try {
                    if (rec.recordingState == AudioRecord.RECORDSTATE_RECORDING) rec.stop()
                } catch (_: Throwable) {
                }
                rec.release()
                record = null
                releaseEffects()
                audioManager.mode = AudioManager.MODE_NORMAL
            }
        }.apply {
            name = "nimay-mic"
            priority = Thread.MAX_PRIORITY
            start()
        }
        return true
    }

    /** Stopper og returnerer det som ble tatt opp. */
    fun stopAndTake(): ShortArray {
        stop()
        synchronized(opptak) {
            val arr = ShortArray(opptak.size)
            for (i in opptak.indices) arr[i] = opptak[i]
            opptak.clear()
            return arr
        }
    }

    fun stop() {
        if (!running.getAndSet(false)) return
        try {
            thread?.join(700)
        } catch (_: InterruptedException) {
        }
        thread = null
        // Effektene frigis i tråden; dette er et sikkerhetsnett.
        releaseEffects()
    }

    private fun releaseEffects() {
        try {
            aec?.release()
        } catch (_: Throwable) {
        }
        try {
            noise?.release()
        } catch (_: Throwable) {
        }
        aec = null
        noise = null
    }

    private fun postError(message: String) {
        mainHandler.post { errorSink?.invoke(message) }
        Log.w(TAG, message)
    }

    private fun levelOf(samples: ShortArray, count: Int): Float {
        var sum = 0.0
        for (i in 0 until count) {
            val s = samples[i] / 32768.0
            sum += s * s
        }
        val rms = sqrt(sum / count)
        val db = 20.0 * log10(max(rms, 1e-7))
        // −60 dBFS … 0 dBFS → 0 … 1
        return ((db + 60.0) / 60.0).coerceIn(0.0, 1.0).toFloat()
    }
}
