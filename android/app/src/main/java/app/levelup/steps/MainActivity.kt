package app.levelup.steps

import android.content.Intent
import android.content.res.ColorStateList
import android.graphics.Color
import android.graphics.Typeface
import android.net.Uri
import android.os.Bundle
import android.text.InputType
import android.view.Gravity
import android.view.View
import android.widget.Button
import android.widget.EditText
import android.widget.LinearLayout
import android.widget.ScrollView
import android.widget.TextView
import androidx.activity.ComponentActivity
import androidx.core.view.ViewCompat
import androidx.core.view.WindowInsetsCompat
import androidx.health.connect.client.HealthConnectClient
import androidx.health.connect.client.PermissionController
import androidx.lifecycle.lifecycleScope
import java.io.IOException
import java.time.LocalDate
import kotlinx.coroutines.CancellationException
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.launch
import kotlinx.coroutines.withContext

/** The whole app: link the phone, allow steps, and see what was sent. */
class MainActivity : ComponentActivity() {
    private val server by lazy { Server(this) }
    private val health by lazy { Health(this) }
    private lateinit var page: LinearLayout
    private var code = ""
    private var busy = false

    /** Whether sleep may be read too. It is offered, never needed. */
    private var sleeps = true

    private val ask = registerForActivityResult(PermissionController.createRequestPermissionResultContract()) { granted ->
        if (Health.STEPS in granted) sync() else {
            show(getString(R.string.refused))
            lifecycleScope.launch(Dispatchers.IO) { runCatching { server.send(emptyList(), problem = "permission") } }
        }
    }

    override fun onCreate(state: Bundle?) {
        super.onCreate(state)
        page = LinearLayout(this).apply { orientation = LinearLayout.VERTICAL }
        val scroll = ScrollView(this).apply { addView(page) }
        ViewCompat.setOnApplyWindowInsetsListener(scroll) { view, insets ->
            val edges = insets.getInsets(WindowInsetsCompat.Type.systemBars() or WindowInsetsCompat.Type.ime())
            view.setPadding(dp(24) + edges.left, dp(32) + edges.top, dp(24) + edges.right, dp(24) + edges.bottom)
            insets
        }
        setContentView(scroll)
        read(intent)
        begin()
    }

    override fun onNewIntent(intent: Intent) {
        super.onNewIntent(intent)
        read(intent)
        begin()
    }

    /** A link can only fill the code in. Someone else's link must never link this phone by itself. */
    private fun read(intent: Intent?) {
        if (intent?.data?.host == "link") {
            code = intent.data?.getQueryParameter("code").orEmpty().filter(Char::isLetterOrDigit).take(8)
        }
    }

    private fun begin() {
        if (busy) return
        when {
            code.isNotEmpty() || !server.linked -> show()
            !health.ready -> show(blocked())
            else -> lifecycleScope.launch {
                if (health.mayRead()) sync() else show(getString(R.string.needAllow))
            }
        }
    }

    private fun blocked() = getString(
        if (health.status == HealthConnectClient.SDK_UNAVAILABLE) R.string.unavailable else R.string.needUpdate,
    )

    private fun link() = work(R.string.linking) {
        withContext(Dispatchers.IO) { server.link(code) }
        code = ""
        if (health.ready) {
            if (health.mayRead()) return@work send()
            ask.launch(health.wanted())
            return@work getString(R.string.needAllow)
        }
        val missing = health.status == HealthConnectClient.SDK_UNAVAILABLE
        withContext(Dispatchers.IO) { server.send(emptyList(), problem = if (missing) "unavailable" else "update") }
        blocked()
    }

    private fun sync() = work(R.string.sending) { send() }

    private suspend fun send(): String {
        val days = health.days()
        val nights = health.nights()
        sleeps = health.mayReadSleep()
        val today = withContext(Dispatchers.IO) { server.send(days, nights) }
        val alone = health.mayReadAlone()
        if (alone) SyncWorker.start(this) else SyncWorker.stop(this)
        val line = when {
            days.isEmpty() && nights.isEmpty() -> return getString(R.string.none)
            today.goal == 0 -> getString(R.string.noGoal, today.count)
            today.met -> getString(R.string.done, today.count)
            else -> getString(R.string.sent, today.count, today.goal)
        }
        val night = nights.find { it.date == LocalDate.now().toString() }?.let { getString(R.string.slept, it.minutes / 60, it.minutes % 60) + "\n\n" }.orEmpty()
        return line + "\n\n" + night + getString(if (alone) R.string.background else R.string.openOnly)
    }

    /** Shows [busyLine] while [job] runs, then what it returns or a sentence about what went wrong. */
    private fun work(busyLine: Int, job: suspend () -> String) {
        if (busy) return
        busy = true
        show(getString(busyLine))
        lifecycleScope.launch {
            val line = try {
                job()
            } catch (stopped: CancellationException) {
                throw stopped
            } catch (refused: Refused) {
                if (refused.status == 401) getString(R.string.unlinked)
                else refused.message?.ifEmpty { null } ?: getString(R.string.failed)
            } catch (_: IOException) {
                getString(R.string.offline)
            } catch (_: Exception) {
                getString(R.string.failed)
            }
            busy = false
            show(line)
        }
    }

    private fun show(line: String = "") {
        page.removeAllViews()
        text(getString(R.string.app), 30f, bold = true)
        if (line.isNotEmpty()) text(line, 20f)
        if (!busy) buttons()
        text(getString(R.string.why), 15f, faint = true)
        text(getString(R.string.fan), 13f, faint = true)
    }

    private fun buttons() {
        if (code.isNotEmpty() || !server.linked) {
            text(getString(R.string.howLink), 18f)
            val field = EditText(this).apply {
                hint = getString(R.string.linkHint)
                setText(code)
                textSize = 26f
                typeface = Typeface.MONOSPACE
                setTextColor(Color.WHITE)
                setHintTextColor(0x99FFFFFF.toInt())
                inputType = InputType.TYPE_CLASS_TEXT or InputType.TYPE_TEXT_FLAG_CAP_CHARACTERS or InputType.TYPE_TEXT_FLAG_NO_SUGGESTIONS
            }
            add(field)
            button(R.string.link, main = true) {
                code = field.text.toString().filter(Char::isLetterOrDigit)
                if (code.length == 8) link() else field.requestFocus()
            }
            return
        }
        if (health.ready) {
            button(R.string.send, main = true) {
                lifecycleScope.launch { if (health.mayRead()) sync() else ask.launch(health.wanted()) }
            }
            if (!sleeps) button(R.string.addSleep) { ask.launch(health.wanted()) }
        } else if (health.status == HealthConnectClient.SDK_UNAVAILABLE_PROVIDER_UPDATE_REQUIRED) {
            button(R.string.update, main = true) { open("https://play.google.com/store/apps/details?id=com.google.android.apps.healthdata") }
        }
        button(R.string.open) { open(BuildConfig.SERVER + "/play#steps") }
        button(R.string.unlink) {
            server.unlink()
            SyncWorker.stop(this)
            show()
        }
    }

    private fun open(address: String) {
        runCatching { startActivity(Intent(Intent.ACTION_VIEW, Uri.parse(address))) }
    }

    private fun text(line: String, size: Float, bold: Boolean = false, faint: Boolean = false) = add(
        TextView(this).apply {
            text = line
            textSize = size
            setTextColor(if (faint) 0xFFC9B8E8.toInt() else Color.WHITE)
            if (bold) typeface = Typeface.DEFAULT_BOLD
        },
    )

    private fun button(label: Int, main: Boolean = false, onTap: () -> Unit) = add(
        Button(this).apply {
            text = getString(label)
            isAllCaps = false
            textSize = 18f
            gravity = Gravity.CENTER
            minHeight = dp(56)
            backgroundTintList = ColorStateList.valueOf(if (main) getColor(R.color.gold) else 0xFF4A2F78.toInt())
            setTextColor(if (main) 0xFF2B1602.toInt() else Color.WHITE)
            setOnClickListener { onTap() }
        },
    )

    private fun add(view: View) = page.addView(
        view,
        LinearLayout.LayoutParams(LinearLayout.LayoutParams.MATCH_PARENT, LinearLayout.LayoutParams.WRAP_CONTENT)
            .apply { bottomMargin = dp(18) },
    )

    private fun dp(size: Int) = (size * resources.displayMetrics.density).toInt()
}
