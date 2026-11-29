package no.nimay.app.data

/**
 * Grensesnittet mot Nimays backend. Appen skal bare snakke med denne typen —
 * aldri med HTTP direkte fra UI-laget. Implementasjonen er en tym HTTP-klient
 * mot Voice Studio (nimay/voice_server.py).
 */
interface NimayRepository {

    /** Innlogging i Voice Studio: navn + PIN → Bearer-token. */
    suspend fun login(name: String, pin: String): LoginResult

    /**
     * QR-paring: bytter engangskoden fra QR-koden mot et langtids-token.
     * Kontoen opprettes pa tjeneren, sa en mistet telefon kan tilbakekalles
     * uten at resten av familien ma pare pa nytt.
     */
    suspend fun pair(code: String, deviceName: String): PairResult

    /** Sjekker om en adresse svarer, slik at appen kan velge LAN eller Tailscale. */
    suspend fun ping(baseUrl: String): Boolean

    /** Bytter tjeneradresse (LAN, Tailscale eller MagicDNS). */
    fun setBaseUrl(baseUrl: String)

    /** GET /api/health — er tjenesten oppe, og er modellen lastet? */
    suspend fun health(): HealthStatus

    /** GET /api/voices — stemmeprofiler familien kan velge mellom. */
    suspend fun voices(): List<Voice>

    /**
     * POST /api/speak — returnerer WAV for [text] lest inn med [voiceId].
     * Feil er en del av kontrakten: [SpeakResult.Failure] skal vises som en
     * ekte feilfase, aldri skjules bak en animasjon (DESIGN.md §8.4).
     */
    suspend fun speak(text: String, voiceId: String): SpeakResult
}

data class HealthStatus(
    val reachable: Boolean,
    val modelLoaded: Boolean?,
    val message: String,
)

data class Voice(
    val id: String,
    val name: String,
    val description: String,
    val builtIn: Boolean,
)

sealed interface SpeakResult {
    data class Audio(val wav: ByteArray, val metaJson: String?) : SpeakResult
    data class Failure(val message: String, val cause: Throwable? = null) : SpeakResult
}

sealed interface LoginResult {
    data class Success(val token: String, val name: String, val role: String) : LoginResult
    data class Failure(val message: String) : LoginResult
}

sealed interface PairResult {
    data class Success(
        val token: String,
        val name: String,
        val role: String,
        val baseUrl: String,
    ) : PairResult

    data class Failure(val message: String) : PairResult
}
