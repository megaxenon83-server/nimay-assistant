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

    /** POST /api/chat — sender en melding til assistenten og far et svar. */
    suspend fun chat(text: String, history: List<ChatTurn>): ChatResult

    /** GET /api/brain — hvilken sprakmodell svarer, og er den tilgjengelig? */
    suspend fun brainStatus(): BrainStatus

    /** GET /api/family/state — handleliste, paminnelser og minner. */
    suspend fun familyState(): FamilyState

    /** POST /api/stt — sender innspilt lyd og far tilbake det som ble sagt. */
    suspend fun transcribe(wav: ByteArray): SttResult

    /** Krysser av eller fjerner en vare pa handlelisten. */
    suspend fun setItemDone(vare: String, ferdig: Boolean): FamilyState

    /** Sletter en vare fra handlelisten. */
    suspend fun removeItem(vare: String): FamilyState

    /** Legger varer til og returnerer oppdatert liste. */
    suspend fun addItems(varer: List<String>): FamilyState

    /** Henter et kort tenkelyd-klipp (WAV), eller null hvis det ikke gikk. */
    suspend fun filler(): ByteArray?
}

data class ChatTurn(val role: String, val content: String)

sealed interface ChatResult {
    data class Success(
        val reply: String,
        val tools: List<String> = emptyList(),
        val seconds: Double = 0.0,
        val model: String = "",
        val wavBase64: String? = null,
        val handling: Handling? = null,
    ) : ChatResult

    data class Failure(val message: String) : ChatResult
}

data class BrainStatus(
    val model: String,
    val available: Boolean,
    val models: List<String> = emptyList(),
    val error: String = "",
)

/** En handling Nimay ber telefonen utfore. */
data class Handling(
    val type: String,
    val url: String = "",
    val nummer: String = "",
    val tid: String = "",
    val til: String = "",
    val tekst: String = "",
)

sealed interface SttResult {
    data class Success(val text: String, val seconds: Double = 0.0) : SttResult
    data class Failure(val message: String) : SttResult
}

data class FamilyState(
    val shopping: List<String> = emptyList(),
    val done: List<String> = emptyList(),
    val reminders: List<String> = emptyList(),
    val memories: List<String> = emptyList(),
)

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
