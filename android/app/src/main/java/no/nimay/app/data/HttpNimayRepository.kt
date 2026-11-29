package no.nimay.app.data

import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.withContext
import okhttp3.MediaType.Companion.toMediaType
import okhttp3.OkHttpClient
import okhttp3.Request
import okhttp3.RequestBody.Companion.toRequestBody
import org.json.JSONArray
import org.json.JSONObject
import java.util.concurrent.TimeUnit

/**
 * Tynn HTTP-klient mot Voice Studio (fase 2-API-et).
 *
 * API-et krever Bearer-token fra /api/login. Basen er 10.0.2.2 sett fra
 * emulatoren, fordi 127.0.0.1 der peker på emulatoren selv.
 */
class HttpNimayRepository(
    initialBaseUrl: String,
    private val client: OkHttpClient = defaultClient(),
) : NimayRepository {

    @Volatile
    private var root: String = initialBaseUrl.trimEnd('/')

    private val baseUrl: String get() = root

    override fun setBaseUrl(baseUrl: String) {
        root = baseUrl.trimEnd('/')
    }

    override suspend fun ping(baseUrl: String): Boolean = withContext(Dispatchers.IO) {
        try {
            val request = Request.Builder().url("$baseUrl/api/health").get().build()
            client.newCall(request).execute().use { it.isSuccessful }
        } catch (t: Throwable) {
            false
        }
    }

    override suspend fun pair(code: String, deviceName: String): PairResult =
        withContext(Dispatchers.IO) {
            try {
                val payload = JSONObject()
                    .put("code", code.trim().uppercase())
                    .put("enhet", deviceName)
                    .toString()
                val request = Request.Builder()
                    .url("$baseUrl/api/pair/claim")
                    .post(payload.toRequestBody("application/json".toMediaType()))
                    .build()
                client.newCall(request).execute().use { response ->
                    val body = response.body?.string().orEmpty()
                    if (!response.isSuccessful) {
                        PairResult.Failure(
                            when (response.code) {
                                400 -> "Koden er brukt eller utløpt. Lag en ny i Voice Studio."
                                403 -> "Tjeneren avviste paringen."
                                else -> "Paringsfeil (HTTP ${response.code})."
                            }
                        )
                    } else {
                        val json = JSONObject(body)
                        val newToken = json.optString("token")
                        if (newToken.isBlank()) {
                            PairResult.Failure("Svaret manglet token.")
                        } else {
                            token = newToken
                            PairResult.Success(
                                token = newToken,
                                name = json.optString("navn", deviceName),
                                role = json.optString("rolle", "member"),
                                baseUrl = baseUrl,
                            )
                        }
                    }
                }
            } catch (t: Throwable) {
                PairResult.Failure(t.message ?: t::class.java.simpleName)
            }
        }

    companion object {
        fun defaultClient(): OkHttpClient = OkHttpClient.Builder()
            .connectTimeout(10, TimeUnit.SECONDS)
            // TTS kan ta tid på en kald modell; dette er ikke en fremdriftsindikator.
            .readTimeout(180, TimeUnit.SECONDS)
            .writeTimeout(30, TimeUnit.SECONDS)
            .build()
    }

    @Volatile
    var token: String? = null

    override suspend fun login(name: String, pin: String): LoginResult =
        withContext(Dispatchers.IO) {
            try {
                val payload = JSONObject().put("navn", name).put("pin", pin).toString()
                val request = Request.Builder()
                    .url("$baseUrl/api/login")
                    .post(payload.toRequestBody("application/json".toMediaType()))
                    .build()
                client.newCall(request).execute().use { response ->
                    val body = response.body?.string().orEmpty()
                    if (!response.isSuccessful) {
                        LoginResult.Failure("Innlogging avvist (HTTP ${response.code}). Sjekk navn og PIN.")
                    } else {
                        val json = JSONObject(body)
                        val newToken = json.optString("token")
                        if (newToken.isBlank()) {
                            LoginResult.Failure("Svaret manglet token.")
                        } else {
                            token = newToken
                            LoginResult.Success(
                                token = newToken,
                                name = json.optString("navn", name),
                                role = json.optString("rolle", "member"),
                            )
                        }
                    }
                }
            } catch (t: Throwable) {
                LoginResult.Failure(t.message ?: t::class.java.simpleName)
            }
        }

    override suspend fun health(): HealthStatus = withContext(Dispatchers.IO) {
        try {
            val request = Request.Builder().url("$baseUrl/api/health").get().build()
            client.newCall(request).execute().use { response ->
                val body = response.body?.string().orEmpty()
                if (!response.isSuccessful) {
                    return@withContext HealthStatus(false, null, "HTTP ${response.code}")
                }
                val json = JSONObject(body)
                HealthStatus(
                    reachable = true,
                    modelLoaded = if (json.has("modell_lastet")) json.optBoolean("modell_lastet") else null,
                    message = body,
                )
            }
        } catch (t: Throwable) {
            HealthStatus(false, null, t.message ?: t::class.java.simpleName)
        }
    }

    override suspend fun voices(): List<Voice> = withContext(Dispatchers.IO) {
        val request = authed(Request.Builder().url("$baseUrl/api/voices").get()).build()
        client.newCall(request).execute().use { response ->
            val body = response.body?.string().orEmpty()
            if (!response.isSuccessful) return@withContext emptyList()
            val array: JSONArray = JSONArray(body)
            buildList {
                for (i in 0 until array.length()) {
                    val o = array.optJSONObject(i) ?: continue
                    add(
                        Voice(
                            id = o.optString("id"),
                            name = o.optString("navn"),
                            description = o.optString("beskrivelse"),
                            builtIn = o.optBoolean("innebygd"),
                        )
                    )
                }
            }
        }
    }

    override suspend fun speak(text: String, voiceId: String): SpeakResult =
        withContext(Dispatchers.IO) {
            try {
                val payload = JSONObject()
                    .put("text", text)
                    .put("voice_id", voiceId)
                    .toString()
                val request = authed(
                    Request.Builder()
                        .url("$baseUrl/api/speak")
                        .post(payload.toRequestBody("application/json".toMediaType()))
                ).build()
                client.newCall(request).execute().use { response ->
                    val bytes = response.body?.bytes() ?: ByteArray(0)
                    if (!response.isSuccessful) {
                        val detail = String(bytes).take(240)
                        SpeakResult.Failure(
                            if (response.code == 401) {
                                "Ikke innlogget på Voice Studio. Logg inn i Innstillinger → Avansert."
                            } else {
                                "Voice Studio svarte HTTP ${response.code} · $detail"
                            }
                        )
                    } else {
                        SpeakResult.Audio(bytes, response.header("X-Nimay-Meta"))
                    }
                }
            } catch (t: Throwable) {
                SpeakResult.Failure(t.message ?: t::class.java.simpleName, t)
            }
        }

    override suspend fun chat(text: String, history: List<ChatTurn>): ChatResult =
        withContext(Dispatchers.IO) {
            try {
                val hist = JSONArray()
                history.forEach { t ->
                    hist.put(JSONObject().put("role", t.role).put("content", t.content))
                }
                val payload = JSONObject()
                    .put("tekst", text)
                    .put("historikk", hist)
                    .toString()
                val request = authed(
                    Request.Builder()
                        .url("$baseUrl/api/chat")
                        .post(payload.toRequestBody("application/json".toMediaType()))
                ).build()
                client.newCall(request).execute().use { response ->
                    val body = response.body?.string().orEmpty()
                    if (!response.isSuccessful) {
                        ChatResult.Failure(
                            when (response.code) {
                                401 -> "Ikke innlogget. Par eller logg inn i Innstillinger."
                                503 -> "Spr\u00e5kmodellen svarer ikke. Er Ollama i gang p\u00e5 PC-en?"
                                else -> "Tjeneren svarte HTTP ${response.code}."
                            }
                        )
                    } else {
                        val json = JSONObject(body)
                        val svar = json.optString("svar").trim()
                        if (svar.isBlank()) {
                            ChatResult.Failure("Modellen svarte tomt. Pr\u00f8v igjen.")
                        } else {
                            val tools = json.optJSONArray("verktoy")?.let { arr ->
                                (0 until arr.length()).map { arr.optString(it) }
                            } ?: emptyList()
                            ChatResult.Success(
                                reply = svar,
                                tools = tools,
                                seconds = json.optDouble("sekunder", 0.0),
                                model = json.optString("modell", ""),
                                wavBase64 = json.optString("wav_b64").takeIf { it.isNotBlank() },
                                handling = json.optJSONObject("handling")?.let { h ->
                                    Handling(
                                        type = h.optString("type"),
                                        url = h.optString("url"),
                                        nummer = h.optString("nummer"),
                                        tid = h.optString("tid"),
                                        til = h.optString("til"),
                                        tekst = h.optString("tekst"),
                                    )
                                },
                            )
                        }
                    }
                }
            } catch (t: Throwable) {
                ChatResult.Failure(t.message ?: t::class.java.simpleName)
            }
        }

    override suspend fun brainStatus(): BrainStatus = withContext(Dispatchers.IO) {
        try {
            val request = authed(Request.Builder().url("$baseUrl/api/brain").get()).build()
            client.newCall(request).execute().use { response ->
                val body = response.body?.string().orEmpty()
                if (!response.isSuccessful) {
                    BrainStatus("", false, emptyList(), "HTTP ${response.code}")
                } else {
                    val json = JSONObject(body)
                    val mods = json.optJSONArray("modeller")?.let { arr ->
                        (0 until arr.length()).map { arr.optString(it) }
                    } ?: emptyList()
                    BrainStatus(
                        model = json.optString("modell"),
                        available = json.optBoolean("tilgjengelig", false),
                        models = mods,
                        error = json.optString("feil"),
                    )
                }
            }
        } catch (t: Throwable) {
            BrainStatus("", false, emptyList(), t.message ?: "ukjent feil")
        }
    }

    override suspend fun familyState(): FamilyState = withContext(Dispatchers.IO) {
        try {
            val request = authed(Request.Builder().url("$baseUrl/api/family/state").get()).build()
            client.newCall(request).execute().use { response ->
                val body = response.body?.string().orEmpty()
                if (!response.isSuccessful) return@use FamilyState()
                val json = JSONObject(body)
                fun list(key: String): List<String> {
                    val arr = json.optJSONArray(key) ?: return emptyList()
                    return (0 until arr.length()).mapNotNull { i ->
                        val item = arr.opt(i)
                        when (item) {
                            is String -> item
                            is JSONObject -> item.optString("tekst")
                            else -> null
                        }
                    }.filter { it.isNotBlank() }
                }
                FamilyState(
                    shopping = list("handleliste"),
                    done = list("ferdige"),
                    reminders = list("paaminnelser"),
                    memories = list("minner"),
                )
            }
        } catch (t: Throwable) {
            FamilyState()
        }
    }

    override suspend fun transcribe(wav: ByteArray): SttResult = withContext(Dispatchers.IO) {
        try {
            val request = authed(
                Request.Builder()
                    .url("$baseUrl/api/stt")
                    .post(wav.toRequestBody("audio/wav".toMediaType()))
            ).build()
            client.newCall(request).execute().use { response ->
                val body = response.body?.string().orEmpty()
                if (!response.isSuccessful) {
                    SttResult.Failure(
                        when (response.code) {
                            401 -> "Ikke innlogget."
                            503 -> "Talegjenkjenningen er ikke klar p\u00e5 tjeneren."
                            else -> "Tjeneren svarte HTTP ${response.code}."
                        }
                    )
                } else {
                    val json = JSONObject(body)
                    SttResult.Success(
                        text = json.optString("tekst").trim(),
                        seconds = json.optDouble("sekunder", 0.0),
                    )
                }
            }
        } catch (t: Throwable) {
            SttResult.Failure(t.message ?: t::class.java.simpleName)
        }
    }

    override suspend fun setItemDone(vare: String, ferdig: Boolean): FamilyState =
        withContext(Dispatchers.IO) {
            try {
                val payload = JSONObject().put("vare", vare).put("ferdig", ferdig).toString()
                val request = authed(
                    Request.Builder()
                        .url("$baseUrl/api/family/handleliste/ferdig")
                        .post(payload.toRequestBody("application/json".toMediaType()))
                ).build()
                client.newCall(request).execute().use { familyState() }
            } catch (t: Throwable) {
                FamilyState()
            }
        }

    override suspend fun removeItem(vare: String): FamilyState = withContext(Dispatchers.IO) {
        try {
            val encoded = java.net.URLEncoder.encode(vare, "UTF-8")
            val request = authed(
                Request.Builder()
                    .url("$baseUrl/api/family/handleliste/$encoded")
                    .delete()
            ).build()
            client.newCall(request).execute().use { familyState() }
        } catch (t: Throwable) {
            FamilyState()
        }
    }

    override suspend fun addItems(varer: List<String>): FamilyState = withContext(Dispatchers.IO) {
        try {
            val arr = JSONArray()
            varer.forEach { arr.put(it) }
            val payload = JSONObject().put("varer", arr).toString()
            val request = authed(
                Request.Builder()
                    .url("$baseUrl/api/family/handleliste")
                    .post(payload.toRequestBody("application/json".toMediaType()))
            ).build()
            client.newCall(request).execute().use { familyState() }
        } catch (t: Throwable) {
            FamilyState()
        }
    }

    override suspend fun filler(): ByteArray? = withContext(Dispatchers.IO) {
        try {
            val request = authed(
                Request.Builder()
                    .url("$baseUrl/api/filler")
                    .post("{}".toRequestBody("application/json".toMediaType()))
            ).build()
            client.newCall(request).execute().use { response ->
                if (!response.isSuccessful) null else response.body?.bytes()
            }
        } catch (t: Throwable) {
            null
        }
    }

    private fun authed(builder: Request.Builder): Request.Builder =
        token?.let { builder.header("Authorization", "Bearer $it") } ?: builder
}
