package no.nimay.app.audio

import android.media.AudioAttributes
import android.media.AudioFormat
import android.media.AudioTrack
import android.util.Log
import kotlin.math.log10
import kotlin.math.max
import kotlin.math.min
import kotlin.math.sqrt

/**
 * Spiller Voice Studio-WAVen med AudioTrack i strømmemodus og måler utnivået
 * per buffer. Nivået går til taleflaten, slik at barene følger det som faktisk
 * spilles — ikke en animasjon som ser levende ut (DESIGN.md §8.4).
 */
class TtsPlayer {

    companion object {
        private const val TAG = "NimayTts"
    }

    @Volatile
    private var track: AudioTrack? = null

    @Volatile
    private var abortRequested = false

    /** Returnerer null ved suksess, ellers en feiltekst. Blokkerer til lyden er ferdig. */
    fun play(
        pcm: Pcm,
        onFirstBuffer: () -> Unit,
        onLevel: (Float) -> Unit,
    ): String? {
        abortRequested = false
        val channelMask = AudioFormat.CHANNEL_OUT_MONO
        val bufferBytes = AudioTrack.getMinBufferSize(
            pcm.sampleRate,
            channelMask,
            AudioFormat.ENCODING_PCM_16BIT,
        ).let { if (it > 0) it * 2 else 8192 }

        val audioTrack = try {
            AudioTrack.Builder()
                .setAudioAttributes(
                    AudioAttributes.Builder()
                        .setUsage(AudioAttributes.USAGE_VOICE_COMMUNICATION)
                        .setContentType(AudioAttributes.CONTENT_TYPE_SPEECH)
                        .build()
                )
                .setAudioFormat(
                    AudioFormat.Builder()
                        .setEncoding(AudioFormat.ENCODING_PCM_16BIT)
                        .setSampleRate(pcm.sampleRate)
                        .setChannelMask(channelMask)
                        .build()
                )
                .setBufferSizeInBytes(bufferBytes)
                .setTransferMode(AudioTrack.MODE_STREAM)
                .build()
        } catch (t: Throwable) {
            return "Klarte ikke å åpne lydutgangen: ${t.message ?: t::class.java.simpleName}"
        }

        track = audioTrack
        return try {
            audioTrack.play()
            val chunk = max(pcm.sampleRate / 25, 256) // ca. 40 ms
            var index = 0
            var first = true
            while (index < pcm.samples.size && !abortRequested) {
                val count = min(chunk, pcm.samples.size - index)
                val written = audioTrack.write(pcm.samples, index, count)
                if (written < 0) {
                    return "Lydutgangen avviste data (kode $written)."
                }
                if (first) {
                    first = false
                    onFirstBuffer()
                }
                onLevel(rmsOf(pcm.samples, index, written))
                index += written
            }
            // AudioTrack har en intern buffer. Stopper vi na, kuttes de siste
            // ordene - derfor venter vi til bufferen faktisk er spilt av.
            if (!abortRequested) {
                val frist = System.currentTimeMillis() + 5000
                while (!abortRequested &&
                    audioTrack.playbackHeadPosition < pcm.samples.size &&
                    System.currentTimeMillis() < frist
                ) {
                    Thread.sleep(15)
                }
                // liten hale sa siste stavelse ikke klippes
                Thread.sleep(120)
            }
            if (abortRequested) "Avbrutt" else null
        } catch (t: Throwable) {
            Log.w(TAG, "avspilling feilet", t)
            "Avspilling feilet: ${t.message ?: t::class.java.simpleName}"
        } finally {
            try {
                if (audioTrack.playState == AudioTrack.PLAYSTATE_PLAYING) audioTrack.stop()
            } catch (_: Throwable) {
            }
            try {
                audioTrack.release()
            } catch (_: Throwable) {
            }
            track = null
        }
    }

    fun abort() {
        abortRequested = true
        val t = track ?: return
        try {
            t.pause()
            t.flush()
        } catch (_: Throwable) {
        }
    }

    private fun rmsOf(samples: ShortArray, offset: Int, count: Int): Float {
        if (count <= 0) return 0f
        var sum = 0.0
        for (i in offset until offset + count) {
            val s = samples[i] / 32768.0
            sum += s * s
        }
        val rms = sqrt(sum / count)
        val db = 20.0 * log10(max(rms, 1e-7))
        return ((db + 60.0) / 60.0).coerceIn(0.0, 1.0).toFloat()
    }
}
