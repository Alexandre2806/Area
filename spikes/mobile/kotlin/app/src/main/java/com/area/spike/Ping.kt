package com.area.spike

import java.net.HttpURLConnection
import java.net.URL

/** Réponse HTTP brute : code et corps. */
data class HttpResponse(val status: Int, val body: String)

/** Résultat du test de connexion, affiché tel quel à l'écran. */
enum class PingResult(val message: String) {
    OK("Connecté au serveur"),
    INVALID_URL("Adresse invalide : elle doit commencer par http:// ou https://"),
    UNEXPECTED("Réponse inattendue du serveur"),
    UNREACHABLE("Serveur injoignable"),
}

/** Appelle GET <adresse>/ping. Le client HTTP est passé en paramètre pour être remplacé dans les tests. */
fun checkServer(address: String, get: (String) -> HttpResponse = ::httpGet): PingResult {
    val base = address.trim().trimEnd('/')
    if (!base.startsWith("http://") && !base.startsWith("https://")) return PingResult.INVALID_URL
    val response = try {
        get("$base/ping")
    } catch (e: Exception) {
        return PingResult.UNREACHABLE
    }
    val ok = response.status == 200 && Regex("\"status\"\\s*:\\s*\"ok\"").containsMatchIn(response.body)
    return if (ok) PingResult.OK else PingResult.UNEXPECTED
}

/** Vrai client HTTP, sans bibliothèque : 5 s maximum pour se connecter et pour lire. */
fun httpGet(url: String): HttpResponse {
    val connection = URL(url).openConnection() as HttpURLConnection
    connection.connectTimeout = 5_000
    connection.readTimeout = 5_000
    try {
        val status = connection.responseCode
        val stream = if (status < 400) connection.inputStream else connection.errorStream
        return HttpResponse(status, stream?.bufferedReader()?.readText() ?: "")
    } finally {
        connection.disconnect()
    }
}
