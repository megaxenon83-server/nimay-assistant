package no.nimay.app.audio

/**
 * Pakker inn 16-bit mono PCM som en WAV-fil, slik at tjeneren kan tyde den
 * uten a gjette formatet. Samme format som Voice Studio svarer med.
 */
object WavEncoder {

    fun encode(samples: ShortArray, sampleRate: Int = 16_000): ByteArray {
        val dataSize = samples.size * 2
        val out = ByteArray(44 + dataSize)
        var i = 0

        fun ascii(s: String) {
            for (c in s) out[i++] = c.code.toByte()
        }

        fun le32(v: Int) {
            out[i++] = (v and 0xFF).toByte()
            out[i++] = ((v shr 8) and 0xFF).toByte()
            out[i++] = ((v shr 16) and 0xFF).toByte()
            out[i++] = ((v shr 24) and 0xFF).toByte()
        }

        fun le16(v: Int) {
            out[i++] = (v and 0xFF).toByte()
            out[i++] = ((v shr 8) and 0xFF).toByte()
        }

        ascii("RIFF")
        le32(36 + dataSize)
        ascii("WAVE")
        ascii("fmt ")
        le32(16)          // fmt-storrelse
        le16(1)           // PCM
        le16(1)           // mono
        le32(sampleRate)
        le32(sampleRate * 2)  // bytes per sekund
        le16(2)           // block align
        le16(16)          // bits per sample
        ascii("data")
        le32(dataSize)

        for (s in samples) {
            out[i++] = (s.toInt() and 0xFF).toByte()
            out[i++] = ((s.toInt() shr 8) and 0xFF).toByte()
        }
        return out
    }
}
