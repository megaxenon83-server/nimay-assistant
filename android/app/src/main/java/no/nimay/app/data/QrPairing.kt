package no.nimay.app.data

import org.json.JSONObject
import java.net.URLDecoder

/**
 * Tolkning av paringskoden fra Voice Studio.
 *
 * Tjeneren kan gi to format:
 *   1. JSON:      {"v":1,"app":"nimay","port":8088,"code":"ABC123","hosts":{...}}
 *   2. dyp lenke: nimay://pair?host=192.168.1.10&port=8088&code=ABC123
 *
 * Vi tar begge, og lager en prioritert liste av adresser: LAN forst (raskest,
 * virker hjemme), deretter Tailscale (virker ute), sa MagicDNS (stabile navn).
 */
object QrPairing {

    data class Parsed(
        val code: String,
        val candidates: List<String>,
    )

    fun parse(raw: String): Parsed? {
        val text = raw.trim()
        if (text.isEmpty()) return null
        return if (text.startsWith("{")) parseJson(text) else parseUri(text)
    }

    private fun parseJson(text: String): Parsed? = runCatching {
        val json = JSONObject(text)
        if (json.optString("app") != "nimay") return null
        val code = json.optString("code").trim().uppercase()
        if (code.isEmpty()) return null
        val port = json.optInt("port", 8088)
        val hosts = json.optJSONObject("hosts")
        val candidates = mutableListOf<String>()
        listOf("lan", "tailscale", "magicdns", "annet").forEach { key ->
            val host = hosts?.optString(key).orEmpty()
            if (host.isNotBlank()) candidates += "http://$host:$port"
        }
        Parsed(code, candidates.distinct())
    }.getOrNull()

    private fun parseUri(text: String): Parsed? = runCatching {
        if (!text.startsWith("nimay://pair")) return null
        val query = text.substringAfter('?', "")
        val params = query.split('&').mapNotNull {
            val i = it.indexOf('=')
            if (i <= 0) null else it.substring(0, i) to URLDecoder.decode(it.substring(i + 1), "UTF-8")
        }.toMap()
        val code = params["code"]?.trim()?.uppercase() ?: return null
        val host = params["host"] ?: return null
        val port = params["port"]?.toIntOrNull() ?: 8088
        Parsed(code, listOf("http://$host:$port"))
    }.getOrNull()
}
