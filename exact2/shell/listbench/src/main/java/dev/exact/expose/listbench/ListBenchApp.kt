package dev.exact.expose.listbench

import android.app.Application
import android.content.Context
import android.view.WindowInsets
import android.view.WindowManager

/**
 * exact2 boots with the process, before the activity exists, for the window the activity will
 * hand it (the whole window; the status bar's height as its top inset). The activity attaches
 * the window's surface when it has one, and boots again only if the surface is not that size.
 */
class ListBenchApp : Application() {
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
        val dir = createDeviceProtectedStorageContext().filesDir.absolutePath
        Native.boot(w, h, resources.displayMetrics.density, top, dir, false)
        bootedFor = Pair(w, h)
    }
}
