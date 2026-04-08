# LLP 0035: Screen Brightness Policy and Control

**Type:** RFC
**Status:** Draft
**Systems:** Compositor, Power, Sensors
**Author:** Charlie Cheever / Claude
**Date:** 2026-04-08
**Revised:** 2026-04-08
**Related:** LLP 0002, LLP 0016, LLP 0017, LLP 0021

## Summary

This RFC defines how Expose manages screen brightness: the ambient light sensor (ALS) pipeline, auto-brightness curve, user overrides, app-facing brightness hints, privileged overrides, and power-management integration. The goal is comfortable, battery-conscious brightness that apps can influence but not hijack. In manual mode, the user's chosen SDR baseline remains authoritative for ordinary apps; the only app-side exception is a bounded privileged override for special cases such as a camera viewfinder.

## Motivation

Brightness is the single largest variable power draw on a phone. A well-tuned policy can mean an hour or more of extra battery life without the user feeling like they're squinting. Getting it wrong (too dim outdoors, too bright in bed, slow to adapt) is an everyday annoyance that erodes trust in the OS.

Android's adaptive brightness has improved over the years, but the learning model is opaque, the adaptation speed is inconsistent, and per-app overrides are poorly supported. We can do better by being explicit about the policy, making the curve tunable, and giving apps a clean API that the system can mediate.

## Design

### Ambient Light Sensor Pipeline

1. **Sampling.** Read the ALS at ~20 Hz. On devices with multiple ALS (front and rear), prefer the front sensor unless the device is face-down (accelerometer hint). When the screen is off or in doze, reduce sampling to ~1 Hz to save sensor power; resume full rate on wake.
2. **Filtering.** Apply a weighted moving average with an adaptive window to smooth flicker from overhead lighting. The default window is ~500 ms, but when raw samples differ from the current filtered average by more than 10x in either direction (e.g. walking from indoors to direct sunlight, or vice versa), the window shortens to ~100 ms to catch genuine large environment changes quickly. Reject sudden transient spikes (e.g. camera flash) with a simple outlier gate: discard samples more than 5x the current average for one sampling period, unless the elevated readings persist for more than 200 ms (indicating a real transition rather than a flash).
3. **Recompute on every filtered sample.** `BrightnessService` recomputes the target brightness on every filtered sample. External consumers do not need that full rate, but the brightness policy itself should stay responsive in low light.
4. **Event emission.** Emit `brightness.ambient_changed` only when the filtered lux crosses a band-sensitive threshold from the last emitted value:
   - below 20 lux: 10% or 0.5 lux, whichever is larger
   - 20-200 lux: 5% or 2 lux, whichever is larger
   - above 200 lux: 5% or 10 lux, whichever is larger
   - additionally emit if the filtered lux has drifted enough to change the current target by >= 2 nits for >= 2 seconds

This keeps bedside and dark-room behavior responsive without waking downstream listeners on every tiny fluctuation.

### Auto-Brightness Curve

Map filtered lux to a target display nit value using a piecewise-linear curve:

| Lux range       | Nit range     | Notes                              |
|-----------------|---------------|------------------------------------|
| 0 - 5           | 2 - 10        | Dark room / bedtime                |
| 5 - 50          | 10 - 80       | Dim indoor                         |
| 50 - 500        | 80 - 300      | Typical indoor                     |
| 500 - 5,000     | 300 - 600     | Bright indoor / shade outdoors     |
| 5,000 - 50,000  | 600 - 1,200+  | Direct sunlight (HBM if available) |

The curve is stored as a JSON array of `[lux, nit]` control points in system settings, making it straightforward to adjust without code changes. Interpolation between points is linear, and the base curve must remain monotonic non-decreasing. The default curve ships per-device-model, calibrated to each panel's min/max nit range and gamma characteristics — there is no single universal default.

### User Override and Adaptation

- **Manual slider.** The quick-settings brightness slider has two meanings:
  - when auto-brightness is on, the slider adjusts a preference offset on top of the auto policy target
  - when auto-brightness is off, the slider sets an absolute manual level and ALS changes no longer move screen brightness until auto mode is re-enabled

Dragging all the way down enters a "minimum brightness" mode (useful for OLED battery saving). Dragging all the way up requests the highest non-thermal-limited SDR level. Outdoor HBM is not entered directly from the manual slider; it is reserved for auto mode and HDR/compositor-managed paths, and still requires panel support and thermal headroom.
- **Learned preference anchors.** When auto-brightness is on, a manual adjustment records a preference anchor `(lux, delta_nits, weight, timestamp)` at the current lux level instead of directly mutating the base curve.
- **Interpolation and bounds.** The effective learned offset is interpolated between nearby anchors in log-lux space, then clamped to a bounded range such as +/-35% of the base target or +/-120 nits, whichever is smaller. Nearby anchors should merge rather than stack indefinitely. The system stores at most 16 anchors.
- **Monotonic projection.** The effective auto curve is `base_curve + learned_offset`, then projected back to a monotonic non-decreasing envelope so higher ambient light never yields a lower brightness target.
- **Smooth decay.** Learned anchors decay continuously over ~14 days by reducing weight gradually, not by disappearing at a hard cutoff. This avoids visible jumps when old preferences age out.
- **Learning toggle semantics.** When the user turns `Adaptive brightness (learn)` off, the system stops recording new anchors and ignores stored anchors when computing brightness, but retains them on disk. Re-enabling the toggle reuses the retained anchors. A separate `Reset learned brightness` action clears them permanently.
- **Transition speed.** Brightening happens quickly (~300 ms ease-out) because users notice under-brightness immediately. Dimming happens slowly (~1.5 s ease-in-out) to avoid the perception of the screen "dying." Both durations are configurable.

### Manual Brightness Mode (Auto-Brightness Off)

When auto-brightness is disabled, the slider controls an absolute SDR baseline within the current system-allowed range. User-set control points are not recorded in this mode. Ordinary app hints (`requestBrightnessHint`) are suppressed while manual mode is active. Privileged overrides (`requestBrightnessOverride`) are allowed in manual mode but capped at the user's manual level plus a bounded boost large enough for legitimate outdoor-viewfinder use while still remaining below full control: the final target may rise above the manual level by at most `max(+400 nits, +200% of manual level)`, and never above the current request ceiling. This accommodates the camera viewfinder — the primary privileged-override use case — without letting an app fully override the user's explicit brightness choice. The user-visibility toast still applies so the user knows the app is adjusting. In other words: in manual mode, the user-selected SDR baseline is authoritative for ordinary apps, with one explicit privileged exception for a bounded override. Beyond privileged overrides, the only things allowed to move the effective SDR output in manual mode are global system constraints such as thermal protection, battery saver, and doze/AOD transitions. These constraints are temporary overlays, not destructive rewrites: the stored manual slider level remains unchanged. When a constraint clears, recomputation restores the current pre-constraint manual-mode target: if no privileged override is active, that means the user-selected slider level; if a privileged override is still active, that means the slider level plus the still-active bounded privileged boost. HDR peak allowance remains available as a narrow content-rendering exception for HDR surfaces only, unless a stronger global constraint such as battery saver or thermal policy disables or caps it; HDR peak allowance does not change the manual SDR baseline, the slider position, or the fact that ordinary app brightness APIs are suppressed. The ALS may continue to be read at a reduced rate for apps that want ambient light data and so auto mode can resume smoothly, but it does not influence display brightness while manual mode is active, and ambient-light-triggered outdoor HBM is not entered while manual mode is active.

### Policy Composition

Brightness policy composes in this order:

1. Start from the base auto-brightness curve.
2. If auto-brightness is enabled, apply the learned user offset field.
3. If auto-brightness is disabled, ignore ALS for brightness control and use the manual slider level instead.
4. Apply the focused foreground app's brightness request, if any. In auto mode, both hints and privileged overrides may influence the pre-constraint target, bounded by the current request ceiling. Here, `request ceiling` means the maximum SDR target the system is willing to expose to app requests in the current mode before temporary global constraints such as battery saver, thermal throttling, or doze/AOD are applied. It is derived from the panel's SDR capability and current policy mode, excludes HDR peak allowance, and excludes system-owned peak modes such as outdoor HBM. Ordinary hints operate within this ceiling; privileged overrides may target up to it. In manual mode, ordinary hints are suppressed; privileged overrides are allowed but capped at the manual level plus a bounded boost.
5. Apply global system constraints: battery-saver shift or clamp, thermal caps, minimum legibility floor, and doze/AOD mode. These constraints are temporary overlays on top of the current pre-constraint target; they do not rewrite the stored manual slider level, base curve, or learned anchors. Here, "current pre-constraint target" means the brightness state after steps 1-4. In manual mode, that means either the bare manual slider level or the manual slider level plus a still-active bounded privileged override. This produces the resolved SDR baseline and SDR ceiling.
6. If HDR content is present, derive a separate HDR peak-luminance allowance above the current SDR baseline, bounded by panel capability and thermal policy. This allowance applies only to HDR surfaces and does not change the SDR baseline used for system chrome, the brightness slider, or ordinary app APIs.
7. Hand the resolved SDR baseline plus any HDR peak allowance to the compositor/panel driver, which decides whether that means ordinary backlight scaling, HBM entry, AOD-specific handling, or HDR panel mode changes.

This ordering keeps explicit user choice over the SDR baseline and global power/thermal policy above ordinary app requests. The one intentional exception is a bounded privileged override in manual mode for special-access use cases such as the camera viewfinder. When a temporary global constraint clears, brightness returns to the current pre-constraint target after recomputation rather than staying pinned to the temporary constrained value; if a privileged override is still active in manual mode, that restored target includes the still-active bounded override. Because app hints are applied against the current pre-constraint SDR baseline in auto mode, `boost` and `dim` dynamically track ambient light changes while auto mode is active — a `medium` boost indoors stays proportional when the user walks outside, rather than snapping to a stale absolute value.

### Per-App Brightness Requests

Apps sometimes have legitimate reasons to request brightness changes (video player going full-screen, camera viewfinder, reading app night mode). Rather than letting apps set brightness directly, the ordinary SDK is hint-based:

```typescript
// Ordinary apps request a bounded foreground hint
Screen.requestBrightnessHint({
  mode: 'boost',       // 'boost' | 'dim'
  strength: 'medium',  // 'small' | 'medium' | 'large'
  reason: 'video-playback',
});
```

**Modes:**

- **`boost`**: Temporarily increase brightness by a bounded offset. `small`, `medium`, and `large` map to policy-defined deltas expressed as a fraction of the headroom between the current pre-constraint SDR baseline and the current request ceiling defined in policy step 4. Initial defaults: `small` ~10%, `medium` ~20%, `large` ~35%. These values are tunable per-device and may evolve with user feedback. After the boost target is computed, policy step 5 may still clamp the final output if battery saver, thermal throttling, or doze/AOD is active.
- **`dim`**: Temporarily decrease brightness by a bounded offset, expressed as a fraction of the current pre-constraint SDR baseline. Initial defaults: `small` ~10%, `medium` ~20%, `large` ~35%. System enforces a floor (minimum legibility level, approximately 2 nits) so the screen stays usable. Policy step 5 may still clamp the final output further if a stronger global constraint is active.
- **No arbitrary override in the ordinary SDK.** Third-party apps do not get to set an arbitrary numeric brightness target in v1. The public API is intentionally hint-based so apps can influence brightness without taking control away from the user or the system.

Some privileged apps may still need tighter control:

```typescript
// Privileged foreground-only API for system apps or specially approved apps
Screen.requestBrightnessOverride({
  normalizedToRequestCeiling: 0.9,
  reason: 'camera-viewfinder',
});
```

- **Privileged override.** `requestBrightnessOverride` requires a privileged entitlement such as `display-brightness-override`, issued through the Special Access flow described in LLP 0021 rather than an Android-style raw permission bit.
- **Stable numeric meaning.** `normalizedToRequestCeiling` is expressed relative to the current request ceiling used in policy step 4: the maximum app-addressable SDR target in the current mode before temporary global constraints are applied. It excludes HDR peak allowance and system-owned peak modes such as outdoor HBM. After the request target is computed, policy step 5 may still clamp the final output to the currently allowed SDR range. If the request ceiling changes, the request is recomputed against the new request ceiling.
- **Manual-mode behavior.** In manual mode, privileged overrides are allowed but subject to an additional clamp. The system first computes the target as `normalizedToRequestCeiling * request_ceiling`, then clamps the result to `min(target, manual_level + bounded_boost, request_ceiling)`, where `bounded_boost = max(+400 nits, +200% of manual_level)`. Policy step 5 may still clamp that result further if battery saver, thermal throttling, or doze/AOD is active. This lets the camera viewfinder brighten the screen enough to be usable outdoors without fully overriding the user's explicit choice.
- **User visibility.** Privileged overrides should surface a system-owned indicator or toast so the user can tell when an app is actively driving brightness.

**Reason enum.** The `reason` field uses a `BrightnessReason` enum so the system can make informed policy decisions (e.g., per-app memory, analytics, future ML tuning):

| Value               | Typical use                        |
|---------------------|------------------------------------|
| `video-playback`    | Video player, streaming            |
| `camera-viewfinder` | Camera preview                     |
| `reading`           | E-reader, article view             |
| `ar-vr`             | Augmented/virtual reality overlay  |
| `gaming`            | Fullscreen game                    |
| `accessibility`     | User accessibility need            |
| `other`             | Fallback for anything unlisted     |

The enum is extensible; new values can be added in future OS versions. Apps using an unrecognized string are treated as `other`.

**Conflict resolution.** Only the focused foreground app may hold an active brightness request. In split-screen, the pane with input focus wins; picture-in-picture windows and background apps cannot hold a request. System policy, thermal state, battery saver, and explicit user manual mode still outrank ordinary app requests. The one exception is the bounded privileged override allowed in manual mode for special-access use cases.

**Cancellation.** An app can cancel its own active request while still foregrounded by calling `Screen.cancelBrightnessRequest()`. This covers cases like a video player pausing playback and wanting to revert brightness without leaving the foreground.

**Lifecycle and transitions.** All app brightness requests are scoped to the app's foreground lifecycle. When the app loses focus, goes to the background, or is dismissed, its request is automatically removed and brightness returns to the system-managed level. The compositor crossfades between system brightness and an app-held request over ~200 ms; longer dimming behavior remains reserved for environment-driven changes.

### Power Management Integration

- **Battery saver.** Battery saver is a temporary effective clamp, not a rewrite of stored state. In auto mode, it shifts the effective auto-brightness target down by 20% (configurable). In manual mode, it applies the same configured reduction to the effective SDR output, but the stored manual slider level is unchanged. Battery saver disables discretionary peak modes: outdoor HBM is disabled and HDR peak allowance above the SDR ceiling is disabled while battery saver is active. When battery saver turns off, brightness returns to the current pre-constraint manual or auto target after recomputation. If a bounded privileged override is still active in manual mode at that moment, the restored target includes that still-active override; otherwise it returns to the plain manual slider level.
- **Thermal throttling.** The thermal daemon can cap maximum nit output independently of user settings. If the panel is thermal-throttled, the brightness slider's upper bound visually shrinks to reflect the actual available range rather than silently ignoring the top portion. This requires the quick-settings brightness slider widget to accept a dynamic maximum — the slider track shortens and a subtle indicator shows the thermal cap is active. Thermal limits are temporary overlays; they do not rewrite the stored manual slider level, base curve, or learned anchors. When thermal pressure clears, brightness returns to the current pre-constraint target after recomputation. If a bounded privileged override is still active in manual mode, the restored target includes that still-active override.
- **Doze and always-on display (AOD).** When the device enters doze, brightness drops to AOD levels (1-5 nits) with a slow fade. Lift-to-wake triggers a fast ramp to the current pre-constraint manual or auto target after recomputation. If a bounded privileged override is still active in manual mode, the restored target includes that still-active override.
- **Night mode.** Expose's night/comfort mode (color temperature shift) is independent of brightness but interacts with the low end of the curve: below 10 nits, color temperature automatically warms further to reduce eye strain.

### HDR Content and Peak Luminance

When the compositor detects HDR content in the foreground (HDR10, HLG, or Dolby Vision metadata on the surface), the brightness system may derive an HDR peak-luminance allowance on top of the current SDR baseline. This lets HDR highlights render at their intended intensity without rewriting the brightness policy for the rest of the UI. HDR peak allowance may remain active even in manual mode, because it is treated as a compositor-controlled rendering exception rather than an app-controlled brightness request, but it is still subordinate to stronger global constraints such as battery saver and thermal policy.

- **Peak luminance boost.** The panel's peak nit output (often 1,400-1,600+ nits on modern OLEDs) is unlocked for HDR content windows. The SDR baseline and SDR ceiling remain the values used for system chrome, non-HDR app content, and ordinary brightness APIs. In manual mode, this is the only non-app-controlled luminance excursion above the user-selected SDR baseline; the only app-controlled exception is the bounded privileged override described above. Note: per-window peak luminance is an OLED capability (per-pixel emissive control). On LCD panels with a single backlight, HDR peak luminance would raise the entire panel — if Expose ever targets LCD devices, this section needs a fallback policy.
- **Thermal gating.** HDR peak luminance is still subject to thermal throttling. If the thermal daemon is already capping brightness, HDR peaks are capped proportionally.
- **Tone-mapping coordination.** The compositor's HDR tone-mapper needs to know both the current SDR baseline and the active HDR peak allowance to map HDR metadata correctly. `BrightnessService.getBrightnessState()` should report both.
- **App interaction.** App hints and privileged overrides operate on the SDR baseline only. They do not directly raise HDR peak allowance; HDR capability comes from the compositor's HDR path plus panel support.
- **Transition.** When HDR content appears, peak luminance ramps up over ~200 ms. When it disappears, peak luminance returns to the SDR ceiling over ~500 ms.

### Settings Exposed to Users

| Setting                    | Default | Location             |
|----------------------------|---------|----------------------|
| Auto-brightness on/off     | On      | Display settings     |
| Brightness slider          | n/a     | Quick settings       |
| Adaptive brightness (learn)| On      | Display settings     |
| Reset learned brightness   | n/a     | Display settings     |
| Night mode schedule        | Sunset-Sunrise | Display settings |
| Battery saver brightness % | 80%     | Battery settings     |

Turning `Adaptive brightness (learn)` off stops recording and ignores retained anchors, but does not delete them. `Reset learned brightness` clears the retained anchors.

### API Surface

System-level (privileged):
- `BrightnessService.setPolicyMode(mode)` - Set `auto`, `manual`, `doze`, or `aod` policy mode.
- `BrightnessService.setSystemBrightness(nits)` - Set absolute brightness target for system-owned flows.
- `BrightnessService.getAmbientLux()` - Current filtered lux reading.
- `BrightnessService.getBrightnessState()` - Returns effective SDR nits, SDR cap, optional HDR peak nits, cap reason, and active policy inputs.
- `BrightnessService.setCurve(controlPoints)` - Replace the auto-brightness curve.
- `BrightnessService.clearLearnedAnchors()` - Clear all learned preference anchors. Called by the "Reset learned brightness" settings action.

App-level:
- `Screen.requestBrightnessHint(opts)` - Request a bounded foreground brightness hint.
- `Screen.requestBrightnessOverride(opts)` - Privileged foreground-only brightness override.
- `Screen.cancelBrightnessRequest()` - Cancel the calling app's active hint or override while still foregrounded.
- `Screen.getBrightnessState()` - Returns effective SDR brightness plus whether limits are caused by thermal, battery-saver, manual mode, and whether HDR peak allowance is active.
- `Screen.getAmbientLux()` - Current filtered ambient lux reading. Available to all apps without permission (useful for photography, weather, accessibility). Ambient light is a low-bandwidth side channel (can infer indoor/outdoor, rough time of day) but the utility for common app use cases outweighs the minimal privacy risk, and gating it behind a permission would add friction disproportionate to the threat. Android's `TYPE_LIGHT` sensor permission exists but is rarely denied in practice.
- `Screen.onBrightnessChanged(callback)` - Subscribe to brightness state changes.

## Alternatives Considered

**Fully ML-driven adaptive brightness (Android's approach).** Android trains an on-device model from user slider adjustments, time of day, and sensor data. The result is opaque — users can't understand or debug why brightness behaves a certain way, and the model can learn bad habits from noisy input. We chose an explicit piecewise-linear base curve plus bounded learned preference anchors because it is transparent, debuggable, monotonic by construction after projection, and produces predictable behavior. ML adaptation can be layered on later if the simple approach proves insufficient.

**Let apps set absolute brightness directly.** This is what Android's `WindowManager.LayoutParams.screenBrightness` does. It gives apps full control, which means a buggy or aggressive app can blind the user or drain the battery. We rejected that for the ordinary SDK. The public API is hint-based (`boost` / `dim`), and the rare cases that truly need numeric control go through a privileged Special Access flow with explicit user visibility.

**Single global brightness with no per-app awareness.** Simpler, but ignores real use cases (camera viewfinder needs max brightness, reading app wants dim). The per-app request API adds modest complexity for a meaningfully better user experience.

## Open Questions

1. **Machine-learning adaptation.** The simple anchor-based adaptation may be enough for v1, but if user satisfaction data shows people frequently adjusting the slider in the same contexts, a lightweight on-device model (time-of-day, location, app) could reduce manual adjustments. Deferred — revisit after real-world usage data.
2. **Per-app memory.** Should the system remember that the user always dims for a specific app (e.g. a reading app at night) and apply that automatically? This depends on the `BrightnessReason` enum being stable enough to key off of. A reasonable v2 feature once the base system is proven.
3. **Multi-display.** If Expose ever supports external displays or foldable inner/outer screens, brightness policies will need per-display management. The current `BrightnessService` API is implicitly single-display. Extending it with a display ID parameter is straightforward and can be done without breaking the app-level API. Deferred.

## Implementation Notes

The initial implementation can still be staged:

1. Define a `PanelBrightnessDriver` abstraction that exposes scalar brightness control, optional HBM support, optional AOD/doze handling, and current hardware-cap reporting.
2. Implement a first backend using standard Linux backlight interfaces where they are sufficient for scalar brightness control.
3. Add device-specific DRM or panel hooks for target phones where HBM, AOD, or thermal-limit reporting are not cleanly exposed through generic backlight sysfs.
4. Wire up ALS reads through the sensor HAL and implement the filtering, learning, and policy-composition logic in a `BrightnessService` system service.
5. Implement the base curve plus learned-anchor storage and monotonic projection.
6. Hook the quick-settings slider to both manual mode and the auto-mode preference-offset path.
7. Implement `Screen.requestBrightnessHint` first; add the privileged override path only after the capability-broker Special Access flow exists.
8. Land power-management hooks alongside battery saver, doze/AOD, HDR, and thermal integration work.

No novel kernel subsystem is required, but target-device integration may go beyond generic `/sys/class/backlight` control. Ordinary scalar brightness is commonly available there, while HBM, AOD, and thermal-aware clamping may require DRM or panel-specific driver hooks on the target phones.
