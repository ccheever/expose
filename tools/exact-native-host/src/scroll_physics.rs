//! Compositor-driven scroll fling + overscroll physics for the direct-scroll
//! rung (LLP 0157 rung 6, physics per LLP 0034 §Deceleration/§Rubber-Banding).
//!
//! IMPORTANT — integrity boundary: everything in this module is
//! *compositor-driven* motion, NOT authenticated touch. The host run loop
//! captures a release velocity from genuine finger `Moved` samples, and after a
//! genuine `Up` this module coasts/decelerates/springs the *displayed* offset.
//! Those fling and spring frames are presented as a compositor vertical
//! translation on top of the producer-owned (and hard-clamped) offset; they are
//! never routed back through `ScrollAdapter::begin_pointer_event` /
//! `dispatch_action` as if they were finger events. The producer's offset stays
//! pinned at the lift position; the fling curve lives entirely on the present
//! transform. See LLP 0034 and the callers in main.rs.
//!
//! The module is `std::time`-free and deterministic: callers pass elapsed
//! seconds (`dt`) measured from wall-clock `Instant`s. Because the offset
//! integral is time-continuous (`Δoffset = (v/λ)(1 − e^(−λΔt))`), dropped frames
//! or a variable refresh rate change how *smooth* the curve looks but not how
//! far it travels — the travel distance is a function of elapsed time, not
//! frame count. All offsets/velocities are in logical points and point/second,
//! the same units as the producer's paddingTop offset and the finger `y`.

// ---------------------------------------------------------------------------
// Tunable constants — grouped so the attended feel-test can iterate on feel.
// These are v1 starting points (iOS-matching where documented); expect the
// spring frequency, fast decel rate, and the small-flick thresholds to move
// after a felt A/B against an iPhone (LLP 0034 "Beating iOS").
// ---------------------------------------------------------------------------

/// iOS `UIScrollView.DecelerationRate.normal` per-frame coefficient. λ is
/// derived from this against `DECEL_REFERENCE_FRAME_INTERVAL_S`.
pub const DECEL_RATE_NORMAL: f64 = 0.998;
/// iOS `.fast`-style rate for paging/picker views (unused by the default feed
/// path; wired as a tunable so a fast lane can select it). Tune empirically.
pub const DECEL_RATE_FAST: f64 = 0.99;
/// Reference frame interval the per-frame decel coefficient is quoted at.
/// λ = −ln(rate) / interval. 60 Hz reference keeps the documented iOS numbers
/// meaningful even though we integrate against measured wall-clock time.
pub const DECEL_REFERENCE_FRAME_INTERVAL_S: f64 = 1.0 / 60.0;

/// Below this |release velocity| there is no fling — settle at the lift
/// position (LLP 0034 §Deceleration "Velocity clamping").
pub const VELOCITY_MIN_PT_S: f64 = 50.0;
/// Hard cap on |release velocity| to reject absurd accidental flicks.
pub const VELOCITY_MAX_PT_S: f64 = 8000.0;
/// Release velocity is fit from roughly the last 100 ms of finger samples.
pub const VELOCITY_WINDOW_S: f64 = 0.100;
/// Reject a per-interval sample velocity this many times off the window median
/// before the weighted fit (finger slips / sensor noise).
pub const VELOCITY_OUTLIER_FACTOR: f64 = 3.0;

/// iOS-like logarithmic rubber-band resistance. Higher = stiffer band. LLP 0034
/// §Rubber-Banding default 0.55; "Beating iOS" suggests trying ~0.50 for life.
pub const RUBBER_BAND_C: f64 = 0.55;

/// Cap the overscroll bounce so a hard fling into an edge can't stretch more
/// than this fraction of the viewport (iOS caps at roughly 1/3). Applied by
/// limiting the velocity that transfers from coast into the spring.
pub const OVERSCROLL_PEAK_FRACTION: f64 = 0.33;

/// Overscroll spring natural frequency (rad/s). ~18 → ~300–400 ms settle.
pub const SPRING_OMEGA: f64 = 18.0;
/// Damping ratio. LLP 0034 suggests a touch of underdamping (~0.85) for a
/// ~1–2 pt "alive" overshoot; image 202's critically damped v1 (ζ=1.0) was one
/// of the owner's felt complaints. Start the next attended A/B at 0.85.
pub const SPRING_ZETA: f64 = 0.85;

/// Coast ends (settle) once |v| drops below this. Deliberately higher than the
/// fling-initiation floor (`VELOCITY_MIN_PT_S`): with λ≈0.120/s an exponential
/// tail down to 50 pt/s coasts for ~20–35 s, which no finger expects. A
/// 120 pt/s cut lands hard flicks at a few seconds while keeping slow flicks
/// alive; expected to move after felt A/B.
pub const FLING_SETTLE_VELOCITY_PT_S: f64 = 120.0;
/// Spring is done once displacement and its velocity are both under these.
pub const SPRING_SETTLE_DISP_PT: f64 = 0.1;
pub const SPRING_SETTLE_VEL_PT_S: f64 = 1.0;
/// Safety cap so a pathological curve can never loop forever. Worst honest
/// coast: v0 = VELOCITY_MAX (8000 pt/s) decaying to the 120 pt/s floor takes
/// ln(8000/120)/λ ≈ 35 s ≈ 2100 frames at 60 Hz; cap above that.
pub const FLING_MAX_FRAMES: u32 = 2400;

/// Nominal target present interval for the fling loop's pacing (≈60 Hz). The
/// physics uses *measured* dt regardless; this only paces the sleep so we don't
/// spin. Interior scroll frames present flip-only (~cheap), so 60 Hz is safe.
pub const FLING_TARGET_FRAME_INTERVAL_S: f64 = 1.0 / 60.0;

/// Limit the velocity transferring from a coast into the overscroll spring so
/// the peak stretch stays within `OVERSCROLL_PEAK_FRACTION · dim`. For a spring
/// started at zero displacement with entry velocity `v`, the peak excursion is
/// `v/ω · k(ζ)` — `k = 1/e` when critically damped; for ζ < 1,
/// `k = e^(−ζθ/√(1−ζ²))·sin(θ)/√(1−ζ²)` with `θ = atan2(√(1−ζ²), ζ)` — so cap
/// `v` accordingly for the configured damping, not just the critical case.
#[must_use]
pub fn cap_overscroll_entry_velocity(velocity: f64, dim: f64) -> f64 {
    if dim <= 0.0 {
        return velocity;
    }
    let zeta = SPRING_ZETA;
    let k = if zeta >= 1.0 {
        std::f64::consts::E.recip()
    } else {
        let root = (1.0 - zeta * zeta).sqrt();
        let theta = root.atan2(zeta);
        (-zeta * theta / root).exp() * theta.sin() / root
    };
    let max_velocity = SPRING_OMEGA * k * OVERSCROLL_PEAK_FRACTION * dim;
    velocity.clamp(-max_velocity, max_velocity)
}

/// Decay constant λ for an iOS per-frame deceleration coefficient.
#[must_use]
pub fn decay_lambda(rate: f64, frame_interval_s: f64) -> f64 {
    // rate in (0,1), frame_interval > 0 → λ > 0.
    -rate.ln() / frame_interval_s
}

/// Logarithmic rubber-band displacement for a non-negative raw pull.
/// `d = dim·(1 − 1/(raw/(dim·C) + 1))` (LLP 0034 §Rubber-Banding). Asymptotes to
/// `dim` — you can't pull content off the screen.
#[must_use]
pub fn rubber_band(raw: f64, dim: f64, resistance: f64) -> f64 {
    if raw <= 0.0 || dim <= 0.0 || resistance <= 0.0 {
        return 0.0;
    }
    dim * (1.0 - 1.0 / (raw / (dim * resistance) + 1.0))
}

/// Signed rubber-band: preserves the sign of the pull past the edge.
#[must_use]
pub fn signed_rubber_band(raw_signed: f64, dim: f64, resistance: f64) -> f64 {
    let magnitude = rubber_band(raw_signed.abs(), dim, resistance);
    if raw_signed.is_sign_negative() {
        -magnitude
    } else {
        magnitude
    }
}

/// Weighted, outlier-rejecting release-velocity estimator over the recent
/// finger history. Samples are `(position, t_seconds)` where `position` is the
/// finger `y` in the same domain as the producer offset. Weighted toward recent
/// samples; rejects per-interval velocities far off the window median. Returns a
/// velocity clamped to ±`VELOCITY_MAX_PT_S`; returns 0.0 (no fling) when the fit
/// magnitude is below `VELOCITY_MIN_PT_S` or there is not enough signal.
#[derive(Clone, Debug, Default)]
pub struct VelocityTracker {
    samples: Vec<(f64, f64)>,
}

impl VelocityTracker {
    #[must_use]
    pub fn new() -> Self {
        Self {
            samples: Vec::new(),
        }
    }

    pub fn clear(&mut self) {
        self.samples.clear();
    }

    /// Record a finger sample. `t` is monotonically non-decreasing seconds.
    pub fn push(&mut self, position: f64, t: f64) {
        if position.is_finite() && t.is_finite() {
            self.samples.push((position, t));
        }
    }

    #[must_use]
    pub fn sample_count(&self) -> usize {
        self.samples.len()
    }

    /// Fit a release velocity as of `now` seconds. See struct docs.
    #[must_use]
    pub fn release_velocity(&self, now: f64) -> f64 {
        let cutoff = now - VELOCITY_WINDOW_S;
        let window: Vec<(f64, f64)> = self
            .samples
            .iter()
            .copied()
            .filter(|(_, t)| *t >= cutoff && *t <= now + 1e-9)
            .collect();
        if window.len() < 2 {
            return 0.0;
        }

        // Per-interval instantaneous velocities, for a robust median gate.
        let mut interval_v: Vec<f64> = Vec::with_capacity(window.len() - 1);
        for pair in window.windows(2) {
            let (p0, t0) = pair[0];
            let (p1, t1) = pair[1];
            let dt = t1 - t0;
            if dt > 1e-6 {
                interval_v.push((p1 - p0) / dt);
            }
        }
        if interval_v.is_empty() {
            return 0.0;
        }
        let median = {
            let mut sorted = interval_v.clone();
            sorted.sort_by(|a, b| a.partial_cmp(b).unwrap_or(std::cmp::Ordering::Equal));
            let mid = sorted.len() / 2;
            if sorted.len() % 2 == 0 {
                (sorted[mid - 1] + sorted[mid]) / 2.0
            } else {
                sorted[mid]
            }
        };

        // Weighted least-squares slope of position vs. time, weighting recent
        // samples more (linear recency inside the window) and dropping samples
        // whose adjacent interval velocity is an outlier vs. the median.
        let mut sw = 0.0;
        let mut swx = 0.0;
        let mut swy = 0.0;
        let mut swxx = 0.0;
        let mut swxy = 0.0;
        let mut used = 0usize;
        let median_gate = VELOCITY_OUTLIER_FACTOR * median.abs().max(1.0);
        for (index, &(position, t)) in window.iter().enumerate() {
            // Reject a sample only when BOTH of its adjacent intervals look like
            // outliers, so a single noisy point can't drag the fit but a real
            // fast tail is kept.
            let left_bad = index
                .checked_sub(1)
                .and_then(|_| interval_v.get(index - 1))
                .map(|v| (v - median).abs() > median_gate)
                .unwrap_or(false);
            let right_bad = interval_v
                .get(index)
                .map(|v| (v - median).abs() > median_gate)
                .unwrap_or(false);
            let isolated = index > 0 && index < window.len() - 1;
            if isolated && left_bad && right_bad {
                continue;
            }
            // Recency weight in [~0,1]: 0 at window start, 1 at `now`.
            let weight = ((t - cutoff) / VELOCITY_WINDOW_S).clamp(0.0, 1.0) + 1e-3;
            sw += weight;
            swx += weight * t;
            swy += weight * position;
            swxx += weight * t * t;
            swxy += weight * t * position;
            used += 1;
        }
        if used < 2 {
            return 0.0;
        }
        let denom = sw * swxx - swx * swx;
        if denom.abs() < 1e-9 {
            return 0.0;
        }
        let slope = (sw * swxy - swx * swy) / denom;
        clamp_release_velocity(slope)
    }
}

/// Clamp a raw fit to the fling velocity band; magnitudes below the minimum
/// mean "no fling" and return exactly 0.0.
#[must_use]
pub fn clamp_release_velocity(velocity: f64) -> f64 {
    if !velocity.is_finite() || velocity.abs() < VELOCITY_MIN_PT_S {
        return 0.0;
    }
    velocity.clamp(-VELOCITY_MAX_PT_S, VELOCITY_MAX_PT_S)
}

/// Phase of the fling animation.
#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub enum FlingMode {
    /// Coasting within content bounds under exponential deceleration.
    Coast,
    /// Content is pinned at a bound; the leftover velocity is a critically
    /// damped spring pulling the overscroll stretch back to zero.
    Spring,
    /// Settled — no further motion.
    Done,
}

/// One advanced fling/spring frame.
#[derive(Clone, Copy, Debug, PartialEq)]
pub struct FlingFrame {
    /// Content offset clamped to `[min, max]` (matches the producer's clamp).
    pub offset: f64,
    /// Signed overscroll stretch in logical points (0 while coasting in bounds).
    pub overscroll: f64,
    /// Present translation to apply on top of the producer-rendered lift frame,
    /// in logical points (positive = content moves down):
    /// `(offset − lift) + overscroll`.
    pub translate: f64,
    /// Current coast velocity (pt/s); meaningful in `Coast`.
    pub velocity: f64,
    pub mode: FlingMode,
}

/// Compositor-driven fling + overscroll spring state machine. Stepped by the
/// host present loop with measured `dt`. Never touches the producer.
#[derive(Clone, Debug)]
pub struct FlingState {
    velocity: f64,
    offset: f64,
    lift: f64,
    min: f64,
    max: f64,
    dim: f64,
    overscroll: f64,
    over_velocity: f64,
    mode: FlingMode,
    lambda: f64,
    frames: u32,
    distance: f64,
}

impl FlingState {
    /// Start a coasting fling from a captured release velocity. `lift` is the
    /// producer's pinned offset at finger-up; the curve is displayed relative to
    /// it. `dim` is the scroll viewport height (rubber-band scale). A |velocity|
    /// below the fling minimum yields an immediately-`Done` state.
    #[must_use]
    pub fn new(velocity: f64, lift: f64, min: f64, max: f64, dim: f64) -> Self {
        let velocity = clamp_release_velocity(velocity);
        let lambda = decay_lambda(DECEL_RATE_NORMAL, DECEL_REFERENCE_FRAME_INTERVAL_S);
        let mode = if velocity == 0.0 {
            FlingMode::Done
        } else {
            FlingMode::Coast
        };
        Self {
            velocity,
            offset: lift,
            lift,
            min,
            max,
            dim,
            overscroll: 0.0,
            over_velocity: 0.0,
            mode,
            lambda,
            frames: 0,
            distance: 0.0,
        }
    }

    /// Start already in the spring phase — used when the finger is released
    /// while overscrolled (rubber-band was active). `overscroll0` is the current
    /// signed stretch and `over_velocity0` the residual velocity to carry in.
    #[must_use]
    pub fn new_spring(
        overscroll0: f64,
        over_velocity0: f64,
        lift: f64,
        bound: f64,
        dim: f64,
    ) -> Self {
        let lambda = decay_lambda(DECEL_RATE_NORMAL, DECEL_REFERENCE_FRAME_INTERVAL_S);
        Self {
            velocity: 0.0,
            offset: bound,
            lift,
            min: bound,
            max: bound,
            dim,
            overscroll: overscroll0,
            over_velocity: over_velocity0,
            mode: FlingMode::Spring,
            lambda,
            frames: 0,
            distance: 0.0,
        }
    }

    #[must_use]
    pub fn mode(&self) -> FlingMode {
        self.mode
    }

    #[must_use]
    pub fn is_done(&self) -> bool {
        self.mode == FlingMode::Done
    }

    #[must_use]
    pub fn initial_velocity_is_fling(&self) -> bool {
        self.mode != FlingMode::Done
    }

    #[must_use]
    pub fn frames(&self) -> u32 {
        self.frames
    }

    /// Total content distance coasted (logical points), for the settle marker.
    #[must_use]
    pub fn distance(&self) -> f64 {
        self.distance
    }

    fn current_frame(&self) -> FlingFrame {
        let clamped = self.offset.clamp(self.min, self.max);
        FlingFrame {
            offset: clamped,
            overscroll: self.overscroll,
            translate: (clamped - self.lift) + self.overscroll,
            velocity: self.velocity,
            mode: self.mode,
        }
    }

    /// Advance by measured `dt` seconds and return the new frame. Once `Done`,
    /// repeated calls are no-ops returning the settled frame.
    pub fn step(&mut self, dt: f64) -> FlingFrame {
        if self.mode == FlingMode::Done || !(dt > 0.0) || self.frames >= FLING_MAX_FRAMES {
            if self.frames >= FLING_MAX_FRAMES {
                self.mode = FlingMode::Done;
            }
            return self.current_frame();
        }
        self.frames = self.frames.saturating_add(1);

        match self.mode {
            FlingMode::Coast => {
                // Time-continuous exponential decay integral.
                let decay = (-self.lambda * dt).exp();
                let travel = (self.velocity / self.lambda) * (1.0 - decay);
                self.offset += travel;
                self.velocity *= decay;
                self.distance += travel.abs();

                if self.offset < self.min {
                    // Hit the top bound with leftover velocity → spring.
                    self.offset = self.min;
                    self.over_velocity = cap_overscroll_entry_velocity(self.velocity, self.dim);
                    self.overscroll = 0.0;
                    self.velocity = 0.0;
                    self.mode = FlingMode::Spring;
                } else if self.offset > self.max {
                    self.offset = self.max;
                    self.over_velocity = cap_overscroll_entry_velocity(self.velocity, self.dim);
                    self.overscroll = 0.0;
                    self.velocity = 0.0;
                    self.mode = FlingMode::Spring;
                } else if self.velocity.abs() < FLING_SETTLE_VELOCITY_PT_S {
                    self.velocity = 0.0;
                    self.mode = FlingMode::Done;
                }
            }
            FlingMode::Spring => {
                // Critically damped spring pulling overscroll → 0.
                // x'' = −ω²x − 2ζω x'  (semi-implicit Euler for stability).
                let acceleration = -SPRING_OMEGA * SPRING_OMEGA * self.overscroll
                    - 2.0 * SPRING_ZETA * SPRING_OMEGA * self.over_velocity;
                self.over_velocity += acceleration * dt;
                self.overscroll += self.over_velocity * dt;
                if self.overscroll.abs() < SPRING_SETTLE_DISP_PT
                    && self.over_velocity.abs() < SPRING_SETTLE_VEL_PT_S
                {
                    self.overscroll = 0.0;
                    self.over_velocity = 0.0;
                    self.mode = FlingMode::Done;
                }
            }
            FlingMode::Done => {}
        }
        self.current_frame()
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    const MIN: f64 = 0.0;
    const MAX: f64 = 96.0;
    const DIM: f64 = 240.0;

    #[test]
    fn lambda_is_positive_and_matches_formula() {
        let lambda = decay_lambda(0.998, 1.0 / 60.0);
        assert!(lambda > 0.0);
        // −ln(0.998)·60 ≈ 0.1201...
        assert!((lambda - (-(0.998_f64).ln() * 60.0)).abs() < 1e-12);
    }

    #[test]
    fn rubber_band_is_monotone_bounded_and_zero_at_origin() {
        assert_eq!(rubber_band(0.0, DIM, RUBBER_BAND_C), 0.0);
        let a = rubber_band(20.0, DIM, RUBBER_BAND_C);
        let b = rubber_band(80.0, DIM, RUBBER_BAND_C);
        assert!(a > 0.0 && b > a);
        assert!(b < DIM, "asymptote to dim, never exceed it");
        // resistance harder → smaller displacement past the edge for hard pulls.
        assert!(rubber_band(80.0, DIM, 0.4) > rubber_band(80.0, DIM, 0.7));
    }

    #[test]
    fn signed_rubber_band_tracks_sign() {
        assert!(signed_rubber_band(-30.0, DIM, RUBBER_BAND_C) < 0.0);
        assert!(signed_rubber_band(30.0, DIM, RUBBER_BAND_C) > 0.0);
        assert_eq!(
            signed_rubber_band(30.0, DIM, RUBBER_BAND_C),
            -signed_rubber_band(-30.0, DIM, RUBBER_BAND_C)
        );
    }

    #[test]
    fn slow_flick_does_not_fling() {
        let mut tracker = VelocityTracker::new();
        // ~30 pt/s over 100 ms → below the 50 pt/s floor.
        for i in 0..=5 {
            let t = i as f64 * 0.02;
            tracker.push(t * 30.0, t);
        }
        let v = tracker.release_velocity(0.1);
        assert_eq!(v, 0.0, "sub-threshold flick must not fling, got {v}");
    }

    #[test]
    fn steady_flick_recovers_velocity_and_clamps() {
        let mut tracker = VelocityTracker::new();
        // 2000 pt/s downward over the last 100 ms.
        for i in 0..=10 {
            let t = i as f64 * 0.01;
            tracker.push(t * 2000.0, t);
        }
        let v = tracker.release_velocity(0.1);
        assert!((v - 2000.0).abs() < 60.0, "recovered {v}");

        let mut fast = VelocityTracker::new();
        for i in 0..=10 {
            let t = i as f64 * 0.01;
            fast.push(t * 50_000.0, t);
        }
        assert_eq!(fast.release_velocity(0.1), VELOCITY_MAX_PT_S);
    }

    #[test]
    fn outlier_sample_is_rejected() {
        let mut tracker = VelocityTracker::new();
        // Clean 1000 pt/s line with one glitched middle sample.
        for i in 0..=10 {
            let t = i as f64 * 0.01;
            let mut p = t * 1000.0;
            if i == 5 {
                p += 400.0; // finger-slip glitch
            }
            tracker.push(p, t);
        }
        let v = tracker.release_velocity(0.1);
        assert!((v - 1000.0).abs() < 200.0, "outlier not rejected: {v}");
    }

    #[test]
    fn fling_coasts_then_settles_within_bounds() {
        // Modest downward fling from mid-range that stays inside [0,96].
        let mut state = FlingState::new(400.0, 40.0, MIN, MAX, DIM);
        assert!(state.initial_velocity_is_fling());
        let mut frame = state.current_frame();
        let mut guard = 0;
        while !state.is_done() && guard < 2000 {
            frame = state.step(FLING_TARGET_FRAME_INTERVAL_S);
            assert!(frame.offset >= MIN - 1e-6 && frame.offset <= MAX + 1e-6);
            guard += 1;
        }
        assert!(state.is_done());
        assert!(state.distance() > 0.0);
        // Settled somewhere >= lift (moved down) and within bounds.
        assert!(frame.offset >= 40.0 && frame.offset <= MAX + 1e-6);
    }

    #[test]
    fn hard_fling_hits_bound_and_springs_back_to_zero() {
        // Big downward fling from near the bottom → overscroll past MAX, spring.
        let mut state = FlingState::new(3000.0, 90.0, MIN, MAX, DIM);
        let mut saw_spring = false;
        let mut peak_overscroll = 0.0_f64;
        let mut last = state.current_frame();
        let mut guard = 0;
        while !state.is_done() && guard < 4000 {
            last = state.step(FLING_TARGET_FRAME_INTERVAL_S);
            if state.mode() == FlingMode::Spring {
                saw_spring = true;
                peak_overscroll = peak_overscroll.max(last.overscroll.abs());
            }
            guard += 1;
        }
        assert!(
            saw_spring,
            "hard fling into the bound must enter the spring"
        );
        assert!(
            peak_overscroll > 0.0,
            "overscroll must stretch past the edge"
        );
        assert!(
            peak_overscroll <= OVERSCROLL_PEAK_FRACTION * DIM + 2.0,
            "overscroll peak {peak_overscroll} exceeded the viewport-fraction cap"
        );
        assert!(state.is_done());
        assert!(last.overscroll.abs() < SPRING_SETTLE_DISP_PT + 1e-6);
        assert!((last.offset - MAX).abs() < 1e-6, "content pinned at bound");
    }

    #[test]
    fn frame_drops_do_not_change_travel_distance() {
        // Same fling integrated at 60 Hz vs. with big frame gaps must travel the
        // same total distance (time-continuous integral).
        // Bounds huge so neither hits an edge; compare pure coast travel 0.5 s.
        let mut fine = FlingState::new(1200.0, 40.0, -1.0e9, 1.0e9, 1.0e9);
        let mut coarse = FlingState::new(1200.0, 40.0, -1.0e9, 1.0e9, 1.0e9);
        let mut t = 0.0;
        while t < 0.5 {
            fine.step(1.0 / 120.0);
            t += 1.0 / 120.0;
        }
        // Coarse: two big steps summing to ~0.5 s.
        coarse.step(0.3);
        coarse.step(0.2);
        assert!(
            (fine.distance() - coarse.distance()).abs() < 1.0,
            "fine={} coarse={}",
            fine.distance(),
            coarse.distance()
        );
    }

    #[test]
    fn release_while_overscrolled_springs_back() {
        let mut state = FlingState::new_spring(-45.0, -300.0, 10.0, MIN, DIM);
        assert_eq!(state.mode(), FlingMode::Spring);
        let mut last = state.step(FLING_TARGET_FRAME_INTERVAL_S);
        let mut guard = 0;
        while !state.is_done() && guard < 4000 {
            last = state.step(FLING_TARGET_FRAME_INTERVAL_S);
            guard += 1;
        }
        assert!(state.is_done());
        assert!(last.overscroll.abs() < SPRING_SETTLE_DISP_PT + 1e-6);
    }
}
