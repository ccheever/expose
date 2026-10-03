package dev.exact.expose.listbench

import android.annotation.SuppressLint
import android.app.Activity
import android.graphics.Color
import android.os.Bundle
import android.view.Choreographer
import android.view.MotionEvent
import android.view.SurfaceHolder
import android.view.SurfaceView
import android.view.ViewGroup
import android.widget.FrameLayout
import dev.exact.bench.Driver

/** The Rust library: exact2 on its render thread, Expose's compositor presenting to the surface. */
object Native {
    init { System.loadLibrary("exposelistbench") }
    @JvmStatic external fun start(surface: android.view.Surface, width: Int, height: Int, scale: Float, dir: String, live: Boolean)
    @JvmStatic external fun scroll(dy: Float)
    @JvmStatic external fun touch(action: Int, x: Float, y: Float)
    @JvmStatic external fun firstFrame(): Boolean
    @JvmStatic external fun stop()
}

// The easy list on Expose's UI layer: the screen below the status bar is one SurfaceView whose
// window Expose's GPU compositor draws (exact2 lays out, shapes and walks; each list row is a
// retained layer). This activity only owns lifecycle, input and the shared benchmark driver.
class MainActivity : Activity(), SurfaceHolder.Callback {
    private lateinit var driver: Driver
    private var started = false
    private lateinit var dir: String

    @SuppressLint("ClickableViewAccessibility")
    override fun onCreate(state: Bundle?) {
        super.onCreate(state)
        driver = Driver(this, "expose-easy") { dy -> Native.scroll(dy) }
        dir = createDeviceProtectedStorageContext().filesDir.absolutePath
        val surface = SurfaceView(this)
        surface.holder.addCallback(this)
        surface.setOnTouchListener { _, e ->
            val action = when (e.actionMasked) {
                MotionEvent.ACTION_DOWN -> 0; MotionEvent.ACTION_UP -> 1; MotionEvent.ACTION_MOVE -> 2; else -> 3
            }
            Native.touch(action, e.x, e.y); true
        }
        val root = FrameLayout(this).apply { setBackgroundColor(Color.rgb(0xf2, 0xf2, 0xf7)) }
        root.addView(surface, FrameLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.MATCH_PARENT))
        root.setOnApplyWindowInsetsListener { v, insets ->
            val bars = insets.getInsets(android.view.WindowInsets.Type.systemBars())
            v.setPadding(0, bars.top, 0, 0); insets
        }
        setContentView(root)
        waitForFirstFrame()
    }

    private fun waitForFirstFrame() {
        Choreographer.getInstance().postFrameCallback {
            if (Native.firstFrame()) driver.contentReady() else waitForFirstFrame()
        }
    }

    override fun surfaceCreated(holder: SurfaceHolder) {}

    override fun surfaceChanged(holder: SurfaceHolder, format: Int, width: Int, height: Int) {
        if (started) return
        started = true
        val scale = resources.displayMetrics.density * width / resources.displayMetrics.widthPixels
        Native.start(holder.surface, width, height, scale, dir, driver.live)
    }

    override fun surfaceDestroyed(holder: SurfaceHolder) {
        if (started) Native.stop()
        started = false
    }
}
