package no.nimay.app.audio

import java.nio.ByteBuffer
import java.nio.ByteOrder

/**
 * Minimal RIFF/WAVE-leser for Voice Studio-svaret (PCM 16-bit, mono eller stereo).
 * Vi dekoder i appen fordi vi vil ha utnivået per buffer til taleflaten —
 * ikke en timer som later som den følger lyden (DESIGN.md §8.4).
 */
data class Pcm(
    val samples: ShortArray,
    val sampleRate: Int,
    val channels: Int,
) {
    val durationMs: Int get() = (samples.size * 1000L / channels / sampleRate).toInt()
}

object WavDecoder {

    fun parse(bytes: ByteArray): Pcm? {
        if (bytes.size < 44) return null
        if (bytes.copyOfRange(0, 4).toString(Charsets.US_ASCII) != "RIFF") return null
        if (bytes.copyOfRange(8, 12).toString(Charsets.US_ASCII) != "WAVE") return null

        var pos = 12
        var channels = 0
        var sampleRate = 0
        var bits = 0
        var dataOffset = -1
        var dataSize = 0

        while (pos + 8 <= bytes.size) {
            val id = bytes.copyOfRange(pos, pos + 4).toString(Charsets.US_ASCII)
            val size = readIntLe(bytes, pos + 4)
            val body = pos + 8
            if (size < 0) return null
            when (id) {
                "fmt " -> {
                    if (body + 16 > bytes.size) return null
                    channels = readShortLe(bytes, body + 2).toInt()
                    sampleRate = readIntLe(bytes, body + 4)
                    bits = readShortLe(bytes, body + 14).toInt()
                }
                "data" -> {
                    dataOffset = body
                    dataSize = minOf(size, bytes.size - body)
                }
            }
            pos = body + size + (size and 1)
        }

        if (dataOffset < 0 || bits != 16 || channels <= 0 || sampleRate <= 0) return null
        val frames = dataSize / 2 / channels
        if (frames <= 0) return null

        val buffer = ByteBuffer.wrap(bytes, dataOffset, dataSize).order(ByteOrder.LITTLE_ENDIAN)
        val interleaved = ShortArray(frames * channels)
        buffer.asShortBuffer().get(interleaved)

        val mono = if (channels == 1) {
            interleaved
        } else {
            ShortArray(frames) { f ->
                var sum = 0
                for (c in 0 until channels) sum += interleaved[f * channels + c]
                (sum / channels).toShort()
            }
        }
        return Pcm(mono, sampleRate, if (channels == 1) 1 else 1)
    }

    private fun readIntLe(b: ByteArray, offset: Int): Int =
        (b[offset].toInt() and 0xFF) or
            ((b[offset + 1].toInt() and 0xFF) shl 8) or
            ((b[offset + 2].toInt() and 0xFF) shl 16) or
            ((b[offset + 3].toInt() and 0xFF) shl 24)

    private fun readShortLe(b: ByteArray, offset: Int): Short =
        ((b[offset].toInt() and 0xFF) or ((b[offset + 1].toInt() and 0xFF) shl 8)).toShort()
}
