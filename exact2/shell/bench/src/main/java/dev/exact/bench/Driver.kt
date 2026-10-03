package dev.exact.bench

import android.app.Activity
import android.os.Build
import android.os.Debug
import android.os.Process
import android.os.SystemClock
import android.os.Trace
import android.util.Log
import android.view.Choreographer
import android.view.WindowManager
import org.json.JSONArray
import org.json.JSONObject
import java.io.File

/**
 * The Android counterpart of the iOS probe's scroll driver (~/bench/heavybench/probe/probe.m):
 * after the app reports its first content and a delay, it moves the app's one large list at a
 * constant speed through 2 s segments, advancing by v·dt on every Choreographer frame through the
 * framework's own scroll call (`scroll`, in pixels). Each segment is an async trace section
 * (`bench:<name>`) so the Perfetto trace taken around the run splits per segment; the driver also
 * records its own frame callbacks and the process's CPU per thread (schedstat) as a cross-check.
 *
 * Intent extras: `scenario` (fling | ladder | rest | none), `delay` (ms after first content, 4000),
 * `live` (0/1, read by the app). Results go to logcat (`BENCHJSON`) and `files/bench-<scenario>.json`.
 */
class Driver(
    private val activity: Activity,
    private val app: String,
    private val scroll: (Float) -> Unit,
) {
    class Seg(val name: String, val v: Float, val durS: Float, val warm: Boolean)

    val scenario: String = activity.intent.getStringExtra("scenario") ?: "none"
    val live: Boolean = activity.intent.getStringExtra("live").let { it == "1" || it == "true" }
    private val delayMs = activity.intent.getStringExtra("delay")?.toLongOrNull() ?: 4000L
    private val density = activity.resources.displayMetrics.density
    private val segs = segments(scenario)
    private var seg = -1
    private var segStart = 0L
    private var last = 0L
    private var remainder = 0f
    private var frames = 0
    private var late = 0
    private var worst = 0L
    private var rssPeak = 0L
    private var cpuAt: Map<Int, Pair<String, Long>> = emptyMap()
    private val results = JSONArray()
    private var started = false
    private var firstContentAt = 0L
    private val period = (1e9 / activity.display.refreshRate).toLong()

    companion object {
        const val TAG = "BENCH"
        val processStart: Long = Process.getStartUptimeMillis()

        fun segments(scenario: String): List<Seg> {
            val out = ArrayList<Seg>()
            val speeds = when (scenario) {
                "fling" -> listOf(1000, 3000, 6000, 12000, 24000)
                "ladder" -> listOf(3000, 6000, 12000, 24000, 48000, 96000)
                "rest" -> return listOf(Seg("rest", 0f, 10f, false))
                else -> return emptyList()
            }
            out.add(Seg("warm+3000", 3000f, 2f, true))
            out.add(Seg("warm-3000", -3000f, 2f, true))
            for (v in speeds) {
                out.add(Seg("+$v", v.toFloat(), 2f, false))
                out.add(Seg("-$v", -v.toFloat(), 2f, false))
            }
            return out
        }
    }

    init {
        // Benchmark phones stay PIN-locked: the activity shows over the keyguard instead.
        activity.setShowWhenLocked(true)
        activity.setTurnScreenOn(true)
        activity.window.addFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON)
        // 120 Hz, as the iOS apps ask with CADisableMinimumFrameDurationOnPhone: this phone's OS
        // otherwise votes 90 Hz for an app it does not know.
        val want = (activity.intent.getStringExtra("hz") ?: "120").toFloat()
        val mode = activity.display.supportedModes
            .filter { it.physicalWidth == activity.display.mode.physicalWidth && it.physicalHeight == activity.display.mode.physicalHeight }
            .minByOrNull { kotlin.math.abs(it.refreshRate - want) }
        if (mode != null) {
            val lp = activity.window.attributes
            lp.preferredDisplayModeId = mode.modeId
            lp.preferredRefreshRate = mode.refreshRate
            activity.window.attributes = lp
        }
    }

    /** The app calls this once its first rows are on screen (first ink). */
    fun contentReady() {
        if (firstContentAt != 0L) return
        firstContentAt = SystemClock.uptimeMillis()
        Trace.beginAsyncSection("bench:firstContent", 0); Trace.endAsyncSection("bench:firstContent", 0)
        Log.i(TAG, "firstContent app=$app ms=${firstContentAt - processStart}")
        activity.reportFullyDrawn()
        if (scenario == "jump" && !started) {
            // A fixed scroll, the same pixels every frame whatever the timing: for screenshots that compare builds.
            started = true
            val steps = (activity.intent.getStringExtra("steps") ?: "150").toInt()
            var left = steps
            val step = object : Choreographer.FrameCallback {
                override fun doFrame(now: Long) {
                    if (left-- <= 0) { Log.i(TAG, "BENCHJUMPED app=$app"); return }
                    scroll(40f)
                    Choreographer.getInstance().postFrameCallback(this)
                }
            }
            activity.window.decorView.postDelayed({ Choreographer.getInstance().postFrameCallback(step) }, delayMs)
        }
        if (segs.isNotEmpty() && !started) {
            started = true
            activity.window.decorView.postDelayed({ Choreographer.getInstance().postFrameCallback(::frame) }, delayMs)
        }
    }

    private fun frame(now: Long) {
        if (seg < 0) {
            begin(0, now)
        } else {
            val dt = now - last
            frames++
            if (dt > period * 3 / 2) late++
            if (dt > worst) worst = dt
            if (frames % 4 == 0) rssPeak = maxOf(rssPeak, rss())
            val s = segs[seg]
            if ((now - segStart) / 1e9 >= s.durS) {
                end(now)
                if (seg + 1 >= segs.size) { finish(); return }
                begin(seg + 1, now)
            } else if (s.v != 0f) {
                val px = s.v * density * (dt / 1e9f) + remainder
                val whole = px.toInt().toFloat()
                remainder = px - whole
                scroll(whole)
            }
        }
        last = now
        Choreographer.getInstance().postFrameCallback(::frame)
    }

    private fun begin(i: Int, now: Long) {
        seg = i; segStart = now; last = now; frames = 0; late = 0; worst = 0; remainder = 0f
        rssPeak = rss(); cpuAt = threads()
        Trace.beginAsyncSection("bench:${segs[i].name}", i)
    }

    private fun end(now: Long) {
        val s = segs[seg]
        Trace.endAsyncSection("bench:${s.name}", seg)
        val after = threads()
        val per = JSONObject()
        var total = 0L
        for ((tid, nameNs) in after) {
            val before = cpuAt[tid]?.second ?: 0L
            val d = nameNs.second - before
            if (d <= 0) continue
            total += d
            val key = nameNs.first
            per.put(key, per.optLong(key) + d / 1000) // µs
        }
        val dur = (now - segStart) / 1e9
        results.put(JSONObject().apply {
            put("seg", s.name); put("v", s.v); put("warm", s.warm); put("dur", dur)
            put("frames", frames); put("fps", frames / dur); put("late", late); put("worstMs", worst / 1e6)
            put("cpuMsPerS", total / 1e6 / dur); put("mainMsPerS", (after[Process.myPid()]?.second?.minus(cpuAt[Process.myPid()]?.second ?: 0L) ?: 0L) / 1e6 / dur)
            put("rssPeakMB", rssPeak / 1048576.0)
            put("threadsUs", per)
        })
    }

    private fun finish() {
        val mi = Debug.MemoryInfo(); Debug.getMemoryInfo(mi)
        val out = JSONObject().apply {
            put("app", app); put("scenario", scenario); put("live", live)
            put("device", Build.MODEL); put("refresh", activity.display.refreshRate)
            put("firstContentMs", firstContentAt - processStart)
            put("pssEndMB", mi.totalPss / 1024.0)
            put("segments", results)
        }
        val text = out.toString()
        File(activity.createDeviceProtectedStorageContext().filesDir, "bench-$scenario.json").writeText(text)
        val chunks = text.chunked(3000)
        chunks.forEachIndexed { i, c -> Log.i(TAG, "BENCHJSON ${i + 1}/${chunks.size} $c") }
        Log.i(TAG, "BENCHDONE app=$app scenario=$scenario")
    }

    private fun rss(): Long = try {
        File("/proc/self/statm").readText().split(' ')[1].toLong() * 4096
    } catch (e: Exception) { 0L }

    /** tid → (thread name, ns on CPU) for every thread of this process. */
    private fun threads(): Map<Int, Pair<String, Long>> {
        val out = HashMap<Int, Pair<String, Long>>()
        File("/proc/self/task").listFiles()?.forEach { t ->
            try {
                val tid = t.name.toInt()
                val ns = File(t, "schedstat").readText().substringBefore(' ').toLong()
                val name = File(t, "comm").readText().trim().replace(Regex("[0-9]+$"), "#")
                out[tid] = name to ns
            } catch (e: Exception) {}
        }
        return out
    }
}
