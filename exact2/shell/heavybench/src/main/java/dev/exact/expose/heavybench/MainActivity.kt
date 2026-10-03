package dev.exact.expose.heavybench

import android.app.Activity
import android.os.Bundle
import android.os.Looper
import android.os.MessageQueue
import android.view.MotionEvent
import android.view.SurfaceHolder
import dev.exact.bench.Driver

/** The Rust library: exact2 on its render thread, Expose's compositor presenting to the window. */
object Native {
    init { System.loadLibrary("exposeheavybench") }
    @JvmStatic external fun boot(width: Int, height: Int, scale: Float, insetTop: Int, dir: String, live: Boolean)
    @JvmStatic external fun attach(surface: android.view.Surface, width: Int, height: Int): Boolean
    @JvmStatic external fun scroll(dy: Float)
    @JvmStatic external fun touch(action: Int, x: Float, y: Float)
    @JvmStatic external fun firstFrame(): Boolean
    @JvmStatic external fun presentedEvent(): Int
    @JvmStatic external fun stop()
}

/**
 * The heavy list on Expose's UI layer. The activity hands its window's own surface to Expose
 * (`Window.takeSurface`, as NativeActivity does): there is no view hierarchy to draw, so Android
 * starts no HWUI renderer for this window, and Expose's GPU compositor draws the whole of it,
 * status bar area included (exact2 reserves it as `env(safe-area-inset-top)`). The activity owns
 * lifecycle, input and the shared benchmark driver, nothing else.
 */
class MainActivity : Activity(), SurfaceHolder.Callback2 {
    private lateinit var driver: Driver
    private var started = false
    private lateinit var dir: String
    /** The window waits to be shown until a frame is on its surface. */
    private var drawn: Runnable? = null

    override fun onCreate(state: Bundle?) {
        super.onCreate(state)
        window.takeSurface(this)
        driver = Driver(this, "expose-heavy") { dy -> Native.scroll(dy) }
        dir = createDeviceProtectedStorageContext().filesDir.absolutePath
        // exact2 booted with the process (HeavyBenchApp) for this window; otherwise it boots now,
        // while the window is still being made. The surface is attached when it exists.
        // Live mode is a launch fact the process boot could not know: boot again with it.
        if (HeavyBenchApp.bootedFor != null && !driver.live) {
            started = true
        } else {
            val (w, h, top) = HeavyBenchApp.windowSize(this)
            bootFor(w, h, top)
        }
        waitForFirstFrame()
    }

    private fun bootFor(width: Int, height: Int, insetTop: Int) {
        Native.boot(width, height, resources.displayMetrics.density, insetTop, dir, driver.live)
        started = true
    }

    /** The first frame reaching the window wakes this looper (an eventfd the present thread writes). */
    private fun waitForFirstFrame() {
        val fd = android.os.ParcelFileDescriptor.fromFd(Native.presentedEvent())
        val queue = Looper.getMainLooper().queue
        queue.addOnFileDescriptorEventListener(fd.fileDescriptor, MessageQueue.OnFileDescriptorEventListener.EVENT_INPUT) { _, _ ->
            if (!Native.firstFrame()) return@addOnFileDescriptorEventListener MessageQueue.OnFileDescriptorEventListener.EVENT_INPUT
            drawn?.run(); drawn = null
            driver.contentReady()
            0
        }
    }

    override fun dispatchTouchEvent(e: MotionEvent): Boolean {
        val action = when (e.actionMasked) {
            MotionEvent.ACTION_DOWN -> 0; MotionEvent.ACTION_UP -> 1; MotionEvent.ACTION_MOVE -> 2; else -> 3
        }
        Native.touch(action, e.x, e.y)
        return true
    }

    override fun surfaceCreated(holder: SurfaceHolder) {}

    override fun surfaceChanged(holder: SurfaceHolder, format: Int, width: Int, height: Int) {
        if (!started || !Native.attach(holder.surface, width, height)) {
            // Not the surface it booted for: boot again at this size.
            val (_, _, top) = HeavyBenchApp.windowSize(this)
            bootFor(width, height, top)
            Native.attach(holder.surface, width, height)
        }
    }

    override fun surfaceRedrawNeeded(holder: SurfaceHolder) {}

    override fun surfaceRedrawNeededAsync(holder: SurfaceHolder, drawingFinished: Runnable) {
        if (Native.firstFrame()) drawingFinished.run() else drawn = drawingFinished
    }

    override fun surfaceDestroyed(holder: SurfaceHolder) {
        if (started) Native.stop()
        started = false
        HeavyBenchApp.bootedFor = null
    }
}
