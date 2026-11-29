package no.nimay.app.voice

import android.Manifest
import android.app.Application
import android.content.pm.PackageManager
import androidx.core.content.ContextCompat
import androidx.lifecycle.AndroidViewModel
import androidx.lifecycle.viewModelScope
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.Job
import kotlinx.coroutines.delay
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.asStateFlow
import kotlinx.coroutines.flow.update
import kotlinx.coroutines.isActive
import kotlinx.coroutines.launch
import kotlinx.coroutines.withContext
import no.nimay.app.BuildConfig
import no.nimay.app.audio.MicEngine
import no.nimay.app.audio.Pcm
import no.nimay.app.audio.WavEncoder
import no.nimay.app.audio.TtsPlayer
import no.nimay.app.audio.WavDecoder
import no.nimay.app.data.BrainStatus
import no.nimay.app.data.ChatResult
import no.nimay.app.data.ChatTurn
import no.nimay.app.data.FamilyState
import no.nimay.app.data.HttpNimayRepository
import no.nimay.app.data.NimayRepository
import no.nimay.app.data.SpeakResult
import no.nimay.app.data.SttResult
import no.nimay.app.data.Voice

/**
 * Fasene i talemodus (utdrag av DESIGN.md §8.3). Hver fase bærer sitt eget
 * datagrunnlag, slik at en fase uten måling ikke kan tegnes med falsk
 * fremdrift. Fasebytter skjer bare på hendelser: mikrofon åpnet, HTTP-kall
 * ferdig, første lydbuffer skrevet, avspilling ferdig.
 */
sealed interface VoicePhase {
    data object Idle : VoicePhase
    data object Listening : VoicePhase
    data class Thinking(val note: String) : VoicePhase
    data class Speaking(val text: String) : VoicePhase

    /** Backend er ikke tilgjengelig. En modus, ikke en feil (DESIGN.md �12). */
    data class Offline(val detail: String) : VoicePhase

    data class Failed(val title: String, val detail: String) : VoicePhase
}

data class AecStatus(
    val available: Boolean = false,
    val enabled: Boolean = false,
    val noiseSuppressor: Boolean = false,
    val source: String = "VOICE_COMMUNICATION",
    val measured: Boolean = false,
)

data class BackendStatus(
    val reachable: Boolean = false,
    val modelLoaded: Boolean? = null,
    val message: String = "Sjekker …",
)

data class VoiceUiState(
    val phase: VoicePhase = VoicePhase.Idle,
    val amplitude: Float = 0f,
    val levels: List<Float> = List(BAR_COUNT) { 0f },
    val caption: String = "",
    val detail: String = "Klar. Trykk for å snakke.",
    val aec: AecStatus = AecStatus(),
    val backend: BackendStatus = BackendStatus(),
    val voices: List<Voice> = emptyList(),
    val selectedVoiceId: String? = null,
    val sessionName: String? = null,
    val sessionRole: String? = null,
    val loginBusy: Boolean = false,
    val loginError: String? = null,
    val serverUrl: String = "",
    val messages: List<ChatMessage> = emptyList(),
    val chatBusy: Boolean = false,
    val chatError: String? = null,
    val brain: BrainStatus? = null,
    val family: FamilyState = FamilyState(),
    val autoSpeak: Boolean = true,
    val speaking: Boolean = false,
    val kontinuerlig: Boolean = true,
    val tenkerHoyt: Boolean = false,
) {
    companion object {
        const val BAR_COUNT = 5
    }
}

/** En melding i samtalen. [feil] er satt nar det er en feil, ikke et svar. */
data class ChatMessage(
    val role: String,
    val text: String,
    val tools: List<String> = emptyList(),
    val seconds: Double = 0.0,
    val feil: Boolean = false,
    val klokke: String = "",
)

class VoiceViewModel(application: Application) : AndroidViewModel(application) {

    private val repository = HttpNimayRepository(BuildConfig.NIMAY_API_BASE)
    private val mic = MicEngine(application)
    private val player = TtsPlayer()
    private val sessionPrefs =
        application.getSharedPreferences("voice_session", android.content.Context.MODE_PRIVATE)

    private val _state = MutableStateFlow(VoiceUiState())
    val state: StateFlow<VoiceUiState> = _state.asStateFlow()

    private var speakJob: Job? = null
    private var session = 0

    // Enkel talegjenkjenning pa energiniva: vi vet at brukeren har begynt a
    // snakke, og at det har vaert stille lenge nok til at setningen er ferdig.
    private var snakket = false
    private var sisteTale = 0L
    private var opptakStart = 0L
    private var ventendeTekst = ""
    private var smoothedLevel = 0f

    /**
     * Uten ASR i fase 2 finnes det ingen transkripsjon å sende. Setningen under
     * er derfor en fast demo-setning, og UI-et sier det eksplisitt. Den brukes
     * bare til å bevise at TTS-kjeden (HTTP → WAV → AudioTrack → nivå) virker.
     */
    private val demoText =
        "Hei! Dette er Nimay. Stemmen kommer fra Voice Studio på datamaskinen."

    init {
        // Tokenet (ikke PIN-en) kan ligge igjen fra forrige økt.
        repository.token = sessionPrefs.getString("token", null)
        // Adressen kan være LAN eller Tailscale, avhengig av hvor man sist var.
        sessionPrefs.getString("base_url", null)?.let { repository.setBaseUrl(it) }
        _state.update { it.copy(serverUrl = sessionPrefs.getString("base_url", BuildConfig.NIMAY_API_BASE) ?: BuildConfig.NIMAY_API_BASE) }
        _state.update {
            it.copy(
                autoSpeak = sessionPrefs.getBoolean("auto_speak", true),
                sessionName = sessionPrefs.getString("navn", null),
                sessionRole = sessionPrefs.getString("rolle", null),
            )
        }
        viewModelScope.launch {
            while (isActive) {
                refreshBackend()
                delay(if (_state.value.backend.reachable) 20_000 else 5_000)
            }
        }
    }

    private suspend fun refreshBackend() {
        val health = repository.health()
        val voices = if (health.reachable) {
            try {
                repository.voices()
            } catch (t: Throwable) {
                emptyList()
            }
        } else {
            emptyList()
        }
        _state.update { current ->
            current.copy(
                backend = BackendStatus(
                    reachable = health.reachable,
                    modelLoaded = health.modelLoaded,
                    message = health.message,
                ),
                voices = voices,
                selectedVoiceId = current.selectedVoiceId
                    ?: voices.firstOrNull { it.id == "kvinne_varm" }?.id
                    ?: voices.firstOrNull()?.id,
            )
        }
    }

    /** Innlogging mot Voice Studio. PIN-en lagres aldri; bare tokenet. */
    fun login(navn: String, pin: String) {
        if (navn.isBlank() || pin.isBlank()) {
            _state.update { it.copy(loginError = "Fyll inn både navn og PIN.") }
            return
        }
        _state.update { it.copy(loginBusy = true, loginError = null) }
        viewModelScope.launch {
            when (val result = repository.login(navn.trim(), pin)) {
                is no.nimay.app.data.LoginResult.Failure -> _state.update {
                    it.copy(loginBusy = false, loginError = result.message)
                }

                is no.nimay.app.data.LoginResult.Success -> {
                    sessionPrefs.edit()
                        .putString("token", result.token)
                        .putString("navn", result.name)
                        .putString("rolle", result.role)
                        .apply()
                    _state.update {
                        it.copy(
                            loginBusy = false,
                            loginError = null,
                            sessionName = result.name,
                            sessionRole = result.role,
                        )
                    }
                    refreshBackend()
                }
            }
        }
    }

    fun clearLoginError() {
        _state.update { it.copy(loginError = null) }
    }

    /**
     * QR-paring: leser koden fra kameraet (eller manuelt), finner en adresse som
     * svarer, og bytter engangskoden mot et token. PIN sendes aldri over nettverket.
     */
    fun pairFromQr(raw: String) {
        val parsed = no.nimay.app.data.QrPairing.parse(raw)
        if (parsed == null) {
            _state.update {
                it.copy(loginError = "Fant ingen gyldig Nimay-kode i QR-bildet.")
            }
            return
        }
        _state.update { it.copy(loginBusy = true, loginError = null) }
        viewModelScope.launch {
            // Velg første adresse som faktisk svarer: LAN hjemme, Tailscale ute.
            var chosen: String? = null
            for (candidate in parsed.candidates) {
                if (repository.ping(candidate)) {
                    chosen = candidate
                    break
                }
            }
            if (chosen == null) {
                _state.update {
                    it.copy(
                        loginBusy = false,
                        loginError = "Fant tjeneren ikke. Er Nimay Server startet, og er telefonen på samme nett eller Tailscale?",
                    )
                }
                return@launch
            }
            repository.setBaseUrl(chosen)
            val deviceName = android.os.Build.MODEL ?: "telefon"
            when (val result = repository.pair(parsed.code, deviceName)) {
                is no.nimay.app.data.PairResult.Failure -> _state.update {
                    it.copy(loginBusy = false, loginError = result.message)
                }

                is no.nimay.app.data.PairResult.Success -> {
                    sessionPrefs.edit()
                        .putString("token", result.token)
                        .putString("navn", result.name)
                        .putString("rolle", result.role)
                        .putString("base_url", result.baseUrl)
                        .apply()
                    _state.update {
                        it.copy(
                            loginBusy = false,
                            loginError = null,
                            sessionName = result.name,
                            sessionRole = result.role,
                            serverUrl = result.baseUrl,
                        )
                    }
                    refreshBackend()
                }
            }
        }
    }

    /**
     * Parer med kode og adresse skrevet for hand - for telefoner uten kamera,
     * eller nar QR-bildet ikke kan skannes.
     */
    fun pairManual(host: String, port: String, code: String) {
        val h = host.trim().removePrefix("http://").removePrefix("https://").trimEnd('/')
        if (h.isEmpty()) {
            _state.update { it.copy(loginError = "Skriv inn adressen til tjeneren, f.eks. 192.168.50.3") }
            return
        }
        if (code.trim().length < 6) {
            _state.update { it.copy(loginError = "Paringskoden ser for kort ut.") }
            return
        }
        val p = port.trim().ifEmpty { "8088" }
        pairFromQr("nimay://pair?host=$h&port=$p&code=${code.trim().uppercase()}")
    }

    /** Bytter tjeneradresse uten a pare (for innlogging med navn og PIN). */
    fun setServerUrl(url: String) {
        val clean = url.trim().trimEnd('/')
        if (clean.isEmpty()) return
        val withScheme = if (clean.startsWith("http")) clean else "http://$clean"
        repository.setBaseUrl(withScheme)
        sessionPrefs.edit().putString("base_url", withScheme).apply()
        _state.update { it.copy(serverUrl = withScheme, loginError = null) }
        viewModelScope.launch { refreshBackend() }
    }

    fun selectVoice(id: String) {
        _state.update { it.copy(selectedVoiceId = id) }
    }

    /** Trykk på den store knappen. Oppførsel avhenger av fasen — aldri av en timer. */
    fun onTalkPressed() {
        when (_state.value.phase) {
            is VoicePhase.Idle, is VoicePhase.Failed -> startListening()
            is VoicePhase.Listening -> stopListeningAndSpeak()
            is VoicePhase.Speaking -> abortSpeaking()
            is VoicePhase.Thinking -> abortThinking()
            is VoicePhase.Offline -> startListening()
        }
    }

    fun onPermissionDenied() {
        _state.update {
            it.copy(
                phase = VoicePhase.Failed(
                    "Mikrofon-tillatelse mangler",
                    "Nimay trenger mikrofonen for å lytte. Du kan gi tilgang i " +
                        "Innstillinger → Apper → Nimay → Tillatelser.",
                ),
                detail = "Ingen opptak startet.",
            )
        }
    }

    fun reset() {
        _state.update {
            it.copy(
                phase = VoicePhase.Idle,
                detail = "Klar. Trykk for å snakke.",
                amplitude = 0f,
                levels = List(VoiceUiState.BAR_COUNT) { 0f },
            )
        }
    }

    /**
     * Kalles når talemodus forlates. Mikrofonen skal aldri fortsette å ta opp
     * når skjermen er borte — det er både et personvernkrav og et batterikrav.
     */
    fun onLeaveScreen() {
        mic.stop()
        speakJob?.cancel()
        speakJob = null
        player.abort()
        session++
        smoothedLevel = 0f
        if (_state.value.phase !is VoicePhase.Idle) reset()
    }

    // ---------- samtale ----------

    private fun klokke(): String =
        java.text.SimpleDateFormat("HH:mm", java.util.Locale.getDefault()).format(java.util.Date())

    /** Sender en melding til assistenten og legger svaret i samtalelisten. */
    fun sendChat(tekst: String) {
        val t = tekst.trim()
        if (t.isEmpty() || _state.value.chatBusy) return
        val historikk = _state.value.messages
            .filter { !it.feil && it.text.isNotBlank() }
            .map { ChatTurn(it.role, it.text) }
        _state.update {
            it.copy(
                messages = it.messages + ChatMessage("user", t, klokke = klokke()),
                chatBusy = true,
                chatError = null,
            )
        }
        val tenkeJob = viewModelScope.launch {
            delay(650)
            if (_state.value.chatBusy && _state.value.autoSpeak) {
                val wav = repository.filler()
                if (wav != null) {
                    val pcm = WavDecoder.parse(wav)
                    if (pcm != null) {
                        _state.update { it.copy(speaking = true, tenkerHoyt = true) }
                        withContext(Dispatchers.IO) { player.play(pcm, {}, {}) }
                    }
                }
            }
        }

        viewModelScope.launch {
            when (val result = repository.chat(t, historikk)) {
                is ChatResult.Success -> {
                    tenkeJob.cancel()
                    if (_state.value.tenkerHoyt) {
                        player.abort()
                        _state.update { it.copy(speaking = false, tenkerHoyt = false) }
                    }
                    _state.update {
                        it.copy(
                            messages = it.messages + ChatMessage(
                                role = "assistant",
                                text = result.reply,
                                tools = result.tools,
                                seconds = result.seconds,
                                klokke = klokke(),
                            ),
                            chatBusy = false,
                        )
                    }
                    result.handling?.let { h -> utforHandling(h) }
                    if (_state.value.autoSpeak) speakText(result.reply)
                }

                is ChatResult.Failure -> _state.update {
                    it.copy(
                        messages = it.messages + ChatMessage(
                            role = "assistant",
                            text = result.message,
                            feil = true,
                            klokke = klokke(),
                        ),
                        chatBusy = false,
                        chatError = result.message,
                    )
                }
            }
        }
    }

    private fun utforHandling(h: no.nimay.app.data.Handling) {
        val ctx = getApplication<Application>()
        try {
            var i: android.content.Intent? = null
            when (h.type) {
                "aapne_url" -> i = android.content.Intent(
                    android.content.Intent.ACTION_VIEW,
                    android.net.Uri.parse(h.url),
                )
                "ring" -> i = android.content.Intent(
                    android.content.Intent.ACTION_DIAL,
                    android.net.Uri.parse("tel:" + android.net.Uri.encode(h.nummer)),
                )
                "alarm" -> {
                    val time = android.content.Intent(android.provider.AlarmClock.ACTION_SET_ALARM)
                    time.putExtra(
                        android.provider.AlarmClock.EXTRA_HOUR,
                        h.tid.substringBefore(':').toIntOrNull() ?: 7,
                    )
                    time.putExtra(
                        android.provider.AlarmClock.EXTRA_MINUTES,
                        h.tid.substringAfter(':', "00").take(2).toIntOrNull() ?: 0,
                    )
                    i = time
                }
                "sms" -> {
                    val sms = android.content.Intent(
                        android.content.Intent.ACTION_SENDTO,
                        android.net.Uri.parse("smsto:" + android.net.Uri.encode(h.til)),
                    )
                    sms.putExtra("sms_body", h.tekst)
                    i = sms
                }
                else -> return
            }
            i.addFlags(android.content.Intent.FLAG_ACTIVITY_NEW_TASK)
            ctx.startActivity(i)
        } catch (t: Throwable) {
            _state.update { it.copy(chatError = "Klarte ikke aapne appen: ${t.message}") }
        }
    }

    fun setAutoSpeak(value: Boolean) {
        sessionPrefs.edit().putBoolean("auto_speak", value).apply()
        _state.update { it.copy(autoSpeak = value) }
    }

    fun clearChat() {
        _state.update { it.copy(messages = emptyList(), chatError = null) }
    }

    fun dismissChatError() {
        _state.update { it.copy(chatError = null) }
    }

    /** Henter modellstatus og familiens data (handleliste, minner). */
    fun refreshBrain() {
        viewModelScope.launch {
            val b = repository.brainStatus()
            val f = if (b.available) repository.familyState() else FamilyState()
            _state.update { it.copy(brain = b, family = f) }
        }
    }

    /** Leser en tekst hoyt med valgt stemme. */
    fun readAloud(text: String) {
        viewModelScope.launch { speakText(text) }
    }

    /**
     * Syntetiserer og spiller av [text]. Sier tydelig fra hvis det ikke gikk,
     * i stedet for a vaere stille - en assistent som ikke svarer maa si hvorfor.
     */
    private suspend fun speakText(text: String) {
        if (text.isBlank()) return
        val voiceId = _state.value.selectedVoiceId ?: _state.value.voices.firstOrNull()?.id
        if (voiceId == null) {
            _state.update {
                it.copy(chatError = "Ingen stemme tilgjengelig. Sjekk at Nimay kjører på PC-en.")
            }
            return
        }
        _state.update { it.copy(speaking = true) }
        try {
            when (val result = repository.speak(text, voiceId)) {
                is SpeakResult.Audio -> {
                    val pcm = WavDecoder.parse(result.wav)
                    if (pcm == null) {
                        _state.update { it.copy(chatError = "Fikk ikke lyd fra tjeneren.") }
                        return
                    }
                    withContext(Dispatchers.IO) {
                        player.play(pcm = pcm, onFirstBuffer = {}, onLevel = {})
                    }
                }

                is SpeakResult.Failure -> _state.update { it.copy(chatError = result.message) }
            }
        } finally {
            _state.update { it.copy(speaking = false) }
        }
    }

    private fun startListening() {
        val context = getApplication<Application>()
        val granted = ContextCompat.checkSelfPermission(
            context,
            Manifest.permission.RECORD_AUDIO,
        ) == PackageManager.PERMISSION_GRANTED
        if (!granted) {
            onPermissionDenied()
            return
        }
        session++
        snakket = false
        sisteTale = 0L
        val started = mic.start(
            onLevel = { level -> pushLevel(level) },
            onError = { message -> fail("Mikrofonen stoppet", message) },
        )
        if (!started) return

        val aec = mic.aecInfo
        _state.update {
            it.copy(
                phase = VoicePhase.Listening,
                aec = AecStatus(
                    available = aec.available,
                    enabled = aec.enabled,
                    noiseSuppressor = aec.noiseSuppressor,
                    source = aec.source,
                    measured = true,
                ),
                detail = buildString {
                    append("Mikrofonen er på")
                    append(if (aec.enabled) " · AEC på" else " · AEC ikke tilgjengelig")
                    append(" · ${aec.source}")
                },
                caption = "",
                amplitude = 0f,
                levels = List(VoiceUiState.BAR_COUNT) { 0f },
            )
        }
    }

    private val nolingsord = setOf(
        "eh", "ehm", "ehh", "hmm", "hm", "altså", "liksom", "sant", "og", "men", "så",
        "eee", "øh", "øhm", "vent", "ja", "nei",
    )

    private fun slutterMedNoling(tekst: String): Boolean {
        val ord = tekst.trim().lowercase().trimEnd('.', ',', '!', '?').split(' ')
        val siste = ord.lastOrNull()?.trim() ?: return false
        return siste in nolingsord
    }

    private fun stopListeningAndSpeak() {
        val mySession = session
        val opptak = mic.stopAndTake()

        if (opptak.size < 8_000) {
            _state.update {
                it.copy(
                    phase = VoicePhase.Idle,
                    detail = "Jeg hørte ingenting. Si det en gang til.",
                    amplitude = 0f,
                    levels = List(VoiceUiState.BAR_COUNT) { 0f },
                )
            }
            startListeningIgjen(mySession)
            return
        }

        _state.update {
            it.copy(
                phase = VoicePhase.Thinking("Tolker det du sa …"),
                detail = "Tolker tale …",
                amplitude = 0f,
                levels = List(VoiceUiState.BAR_COUNT) { 0f },
            )
        }

        speakJob = viewModelScope.launch {
            val wav = WavEncoder.encode(opptak, MicEngine.SAMPLE_RATE)
            var tekst = when (val r = repository.transcribe(wav)) {
                is SttResult.Success -> r.text
                is SttResult.Failure -> {
                    if (mySession == session) fail("Fikk ikke tydet lyden", r.message)
                    return@launch
                }
            }
            if (mySession != session) return@launch

            if (tekst.isNotBlank() && slutterMedNoling(tekst)) {
                // Brukeren noler. Vi venter et vindu til i stedet for a svare.
                ventendeTekst = (ventendeTekst + " " + tekst).trim()
                _state.update {
                    it.copy(
                        phase = VoicePhase.Listening,
                        detail = "Tar meg tid – fortsett når du er klar",
                        caption = ventendeTekst,
                    )
                }
                startListeningIgjen(mySession)
                return@launch
            }

            if (tekst.isNotBlank() && ventendeTekst.isNotBlank()) {
                tekst = (ventendeTekst + " " + tekst).trim()
                ventendeTekst = ""
            }

            if (tekst.isBlank()) {
                _state.update {
                    it.copy(
                        phase = VoicePhase.Idle,
                        detail = "Jeg hørte ingen ord. Si det en gang til.",
                        amplitude = 0f,
                        levels = List(VoiceUiState.BAR_COUNT) { 0f },
                    )
                }
                startListeningIgjen(mySession)
                return@launch
            }

            _state.update { it.copy(caption = tekst, detail = "Du sa: $tekst") }
            sendChat(tekst)

            var ventet = 0
            while (ventet < 400 && (_state.value.chatBusy || _state.value.speaking)) {
                delay(150)
                ventet++
            }
            if (mySession == session) {
                _state.update {
                    it.copy(
                        phase = VoicePhase.Idle,
                        detail = "Klar – snakk når du vil",
                        amplitude = 0f,
                        levels = List(VoiceUiState.BAR_COUNT) { 0f },
                    )
                }
                startListeningIgjen(mySession)
            }
        }
    }

    /** Lytter igjen av seg selv når samtalen går kontinuerlig. */
    private fun startListeningIgjen(seksjon: Int) {
        if (!_state.value.kontinuerlig || seksjon != session) return
        viewModelScope.launch {
            delay(600)
            if (seksjon == session && _state.value.kontinuerlig && !mic.isRunning) startListening()
        }
    }

    /** Legger varer til pa handlelisten fra appen (ikke gjennom modellen). */
    fun addShoppingItem(varer: List<String>) {
        val rene = varer.map { it.trim() }.filter { it.isNotEmpty() }
        if (rene.isEmpty()) return
        viewModelScope.launch {
            val ny = repository.addItems(rene)
            _state.update { it.copy(family = ny) }
        }
    }

    fun toggleShoppingItem(vare: String, ferdig: Boolean) {
        viewModelScope.launch {
            val ny = repository.setItemDone(vare, ferdig)
            _state.update { it.copy(family = ny) }
        }
    }

    fun removeShoppingItem(vare: String) {
        viewModelScope.launch {
            val ny = repository.removeItem(vare)
            _state.update { it.copy(family = ny) }
        }
    }

    fun setKontinuerlig(value: Boolean) {
        sessionPrefs.edit().putBoolean("kontinuerlig", value).apply()
        _state.update { it.copy(kontinuerlig = value) }
        if (!value) mic.stop()
    }

    private fun abortSpeaking() {
        player.abort()
        speakJob?.cancel()
        speakJob = null
        session++
        smoothedLevel = 0f
        _state.update {
            it.copy(
                phase = VoicePhase.Idle,
                detail = "Avbrutt · trykk for å snakke",
                amplitude = 0f,
                levels = List(VoiceUiState.BAR_COUNT) { 0f },
            )
        }
    }

    private fun abortThinking() {
        speakJob?.cancel()
        speakJob = null
        session++
        reset()
    }

    private fun fail(title: String, detail: String) {
        mic.stop()
        smoothedLevel = 0f
        _state.update {
            it.copy(
                phase = VoicePhase.Failed(title, detail),
                detail = detail,
                amplitude = 0f,
                levels = List(VoiceUiState.BAR_COUNT) { 0f },
            )
        }
    }

    private fun pushLevel(level: Float) {
        // 80 ms attack / 220 ms release ved ca. 25 oppdateringer i sekundet.
        val alpha = if (level > smoothedLevel) 0.5f else 0.15f
        smoothedLevel += (level - smoothedLevel) * alpha
        val value = smoothedLevel
        _state.update {
            it.copy(
                amplitude = value,
                levels = it.levels.drop(1) + value,
            )
        }

        val naa = System.currentTimeMillis()

        // Avbryt Nimay hvis brukeren begynner a snakke mens hun snakker.
        if (_state.value.speaking && level > 0.10f) {
            player.abort()
            speakJob?.cancel()
            speakJob = null
            _state.update { it.copy(speaking = false) }
            session++
            startListening()
            return
        }

        if (!mic.isRunning) return

        if (level > 0.05f) {
            if (!snakket) {
                snakket = true
                opptakStart = naa
            }
            sisteTale = naa
            return
        }

        if (!snakket) return

        val stille = naa - sisteTale
        val snakketLenge = naa - opptakStart
        // Setningen er ferdig, eller vi har holdt pa for lenge.
        if (stille > 1500 || snakketLenge > 15_000) {
            snakket = false
            stopListeningAndSpeak()
        }
    }

    override fun onCleared() {
        speakJob?.cancel()
        player.abort()
        mic.stop()
        super.onCleared()
    }
}
