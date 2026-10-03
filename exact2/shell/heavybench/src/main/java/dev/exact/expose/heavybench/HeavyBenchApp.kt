package dev.exact.expose.heavybench

import android.app.Application
import android.content.Context
import android.view.WindowInsets
import android.view.WindowManager

/**
 * exact2 boots with the process, before the activity exists, for the window the activity will
 * hand it (the whole window; the status bar's height as its top inset). The activity attaches
 * the window's surface when it has one, and boots again only if the surface is not that size.
 */
class HeavyBenchApp : Application() {
    companion object {
        /** The surface size the process booted for, or null when it did not. */
        var bootedFor: Pair<Int, Int>? = null

        /** The full window's size and its top (status bar) inset, pixels. */
        fun windowSize(context: Context): Triple<Int, Int, Int> {
            val metrics = context.getSystemService(WindowManager::class.java).maximumWindowMetrics
            val top = metrics.windowInsets.getInsets(WindowInsets.Type.systemBars()).top
            return Triple(metrics.bounds.width(), metrics.bounds.height(), top)
        }
    }

    override fun onCreate() {
        super.onCreate()
        val (w, h, top) = windowSize(this)
        val storage = createDeviceProtectedStorageContext().filesDir
        installAssets(java.io.File(storage, "app/assets"))
        Native.boot(w, h, resources.displayMetrics.density, top, storage.absolutePath, false)
        bootedFor = Pair(w, h)
    }

    /** The pictures the plan names as `assets/…`, copied once out of the APK (files are what exact2 reads). */
    private fun installAssets(to: java.io.File) {
        val names = assets.list("images") ?: return
        if (java.io.File(to, ".done").exists()) return
        to.mkdirs()
        for (n in names) assets.open("images/$n").use { i -> java.io.File(to, n).outputStream().use { o -> i.copyTo(o) } }
        java.io.File(to, ".done").writeText("1")
    }
}
