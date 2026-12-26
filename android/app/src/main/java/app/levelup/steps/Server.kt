package app.levelup.steps

import android.content.Context
import java.io.IOException
import java.net.HttpURLConnection
import java.net.URL
import org.json.JSONArray
import org.json.JSONObject

/** One day as the phone counted it. [typed] steps were entered by hand and earn nothing. */
data class Day(val date: String, val count: Long, val typed: Long)

/** Minutes asleep in the night that ended on this day. */
data class Night(val date: String, val minutes: Long)

data class Answer(val count: Int, val goal: Int, val met: Boolean)

/** The server said no. 401 means that this phone is no longer linked. */
class Refused(val status: Int, message: String) : IOException(message)

fun syncBody(days: List<Day>, nights: List<Night> = emptyList(), problem: String? = null): JSONObject =
    JSONObject()
        .put("days", JSONArray(days.map { JSONObject().put("day", it.date).put("count", it.count).put("typed", it.typed) }))
        .put("nights", JSONArray(nights.map { JSONObject().put("day", it.date).put("minutes", it.minutes) }))
        .put("problem", problem ?: JSONObject.NULL)

/** Talks to LEVELUP. Its key can send steps and sleep and nothing else, and only this app can read it. */
class Server(context: Context) {
    private val kept = context.getSharedPreferences("link", Context.MODE_PRIVATE)
    private val token get() = kept.getString("token", null)
    val linked get() = token != null

    fun link(code: String) {
        val answer = post("/api/v1/phone/link", JSONObject().put("code", code))
        kept.edit().putString("token", answer.getString("token")).apply()
    }

    fun unlink() = kept.edit().clear().apply()

    fun send(days: List<Day>, nights: List<Night> = emptyList(), problem: String? = null): Answer {
        val answer = try {
            post("/api/v1/phone/steps", syncBody(days, nights, problem))
        } catch (refused: Refused) {
            if (refused.status == 401) unlink()
            throw refused
        }
        return Answer(answer.getInt("count"), answer.getInt("goal"), answer.getBoolean("met"))
    }

    private fun post(path: String, body: JSONObject): JSONObject {
        val connection = URL(BuildConfig.SERVER + path).openConnection() as HttpURLConnection
        try {
            connection.requestMethod = "POST"
            connection.doOutput = true
            connection.connectTimeout = 20_000
            connection.readTimeout = 90_000 // A sleeping server needs up to a minute.
            connection.setRequestProperty("Content-Type", "application/json")
            token?.let { connection.setRequestProperty("Authorization", "Bearer $it") }
            connection.outputStream.use { it.write(body.toString().toByteArray()) }
            val status = connection.responseCode
            val text = (if (status < 400) connection.inputStream else connection.errorStream)
                ?.bufferedReader()?.use { it.readText() }.orEmpty()
            if (status >= 400) {
                val detail = runCatching { JSONObject(text).getString("detail") }.getOrDefault("")
                throw Refused(status, detail)
            }
            return JSONObject(text)
        } finally {
            connection.disconnect()
        }
    }
}
