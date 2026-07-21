//! Versioned performance metrics for the Expose product slice.
//!
// @ref LLP 0138#workstream-c-build-a-host-runnable-product-slice — versioned
// frame-time, transaction-time, startup-time, and memory output recording
// host, build, backend, and scenario identity. Host numbers are development
// baselines only; hardware claims require real devices.

/// Schema version of [`MetricsReport::to_text`]. Bump on any field or
/// format change so downstream tooling can key off it.
pub const METRICS_SCHEMA_VERSION: u32 = 1;

/// Identity of the machine the measurement ran on.
#[derive(Clone, Debug, PartialEq, Eq)]
pub struct HostIdentity {
    pub os: String,
    pub arch: String,
}

impl HostIdentity {
    pub fn detect() -> Self {
        HostIdentity {
            os: std::env::consts::OS.to_string(),
            arch: std::env::consts::ARCH.to_string(),
        }
    }
}

/// Identity of the binary that produced the measurement.
#[derive(Clone, Debug, PartialEq, Eq)]
pub struct BuildIdentity {
    pub package: String,
    pub version: String,
    /// "debug" or "release".
    pub profile: String,
}

impl BuildIdentity {
    pub fn new(package: &str, version: &str) -> Self {
        BuildIdentity {
            package: package.to_string(),
            version: version.to_string(),
            profile: if cfg!(debug_assertions) {
                "debug".to_string()
            } else {
                "release".to_string()
            },
        }
    }
}

/// Identity of the versioned scenario fixture that was run.
#[derive(Clone, Debug, PartialEq, Eq)]
pub struct ScenarioIdentity {
    pub name: String,
    pub version: u32,
}

/// Memory figures. This increment records deterministic buffer/scene sizes
/// as a proxy; process RSS needs platform APIs beyond std and is a later
/// increment.
#[derive(Clone, Copy, Debug, Default, PartialEq, Eq)]
pub struct MemoryRecord {
    pub frame_buffer_bytes: u64,
    pub scene_layer_count: u64,
}

/// One complete measurement run.
#[derive(Clone, Debug, PartialEq)]
pub struct MetricsReport {
    pub schema_version: u32,
    pub host: HostIdentity,
    pub build: BuildIdentity,
    /// `RenderBackend::name()` of the backend measured.
    pub backend: String,
    pub scenario: ScenarioIdentity,
    pub startup_us: u64,
    /// Per-transaction apply time, in submission order.
    pub transaction_apply_us: Vec<u64>,
    /// Per-frame render time, in frame order.
    pub frame_render_us: Vec<u64>,
    pub memory: MemoryRecord,
}

impl MetricsReport {
    pub fn new(
        host: HostIdentity,
        build: BuildIdentity,
        backend: &str,
        scenario: ScenarioIdentity,
    ) -> Self {
        MetricsReport {
            schema_version: METRICS_SCHEMA_VERSION,
            host,
            build,
            backend: backend.to_string(),
            scenario,
            startup_us: 0,
            transaction_apply_us: Vec::new(),
            frame_render_us: Vec::new(),
            memory: MemoryRecord::default(),
        }
    }

    /// Stable `key=value` line format. Line one is always
    /// `metrics v<schema_version>`; identity lines precede measurements.
    pub fn to_text(&self) -> String {
        let mut out = String::new();
        out.push_str(&format!("metrics v{}\n", self.schema_version));
        out.push_str(&format!(
            "host.os={} host.arch={}\n",
            self.host.os, self.host.arch
        ));
        out.push_str(&format!(
            "build.package={} build.version={} build.profile={}\n",
            self.build.package, self.build.version, self.build.profile
        ));
        out.push_str(&format!("backend={}\n", self.backend));
        out.push_str(&format!(
            "scenario.name={} scenario.version={}\n",
            self.scenario.name, self.scenario.version
        ));
        out.push_str(&format!("startup_us={}\n", self.startup_us));
        for (i, us) in self.transaction_apply_us.iter().enumerate() {
            out.push_str(&format!("txn[{i}].apply_us={us}\n"));
        }
        for (i, us) in self.frame_render_us.iter().enumerate() {
            out.push_str(&format!("frame[{i}].render_us={us}\n"));
        }
        out.push_str(&format!(
            "memory.frame_buffer_bytes={}\n",
            self.memory.frame_buffer_bytes
        ));
        out.push_str(&format!(
            "memory.scene_layer_count={}\n",
            self.memory.scene_layer_count
        ));
        out
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    fn sample() -> MetricsReport {
        let mut report = MetricsReport::new(
            HostIdentity {
                os: "testos".to_string(),
                arch: "testarch".to_string(),
            },
            BuildIdentity {
                package: "expose-host".to_string(),
                version: "0.1.0".to_string(),
                profile: "debug".to_string(),
            },
            "headless",
            ScenarioIdentity {
                name: "moving-rect".to_string(),
                version: 1,
            },
        );
        report.startup_us = 42;
        report.transaction_apply_us = vec![10, 20];
        report.frame_render_us = vec![100];
        report.memory = MemoryRecord {
            frame_buffer_bytes: 307200,
            scene_layer_count: 4,
        };
        report
    }

    #[test]
    fn text_format_is_stable() {
        let expected = "metrics v1\n\
                        host.os=testos host.arch=testarch\n\
                        build.package=expose-host build.version=0.1.0 build.profile=debug\n\
                        backend=headless\n\
                        scenario.name=moving-rect scenario.version=1\n\
                        startup_us=42\n\
                        txn[0].apply_us=10\n\
                        txn[1].apply_us=20\n\
                        frame[0].render_us=100\n\
                        memory.frame_buffer_bytes=307200\n\
                        memory.scene_layer_count=4\n";
        assert_eq!(sample().to_text(), expected);
    }

    #[test]
    fn identity_is_recorded() {
        let report = sample();
        assert_eq!(report.schema_version, METRICS_SCHEMA_VERSION);
        assert_eq!(report.backend, "headless");
        assert_eq!(report.scenario.name, "moving-rect");
        let detected = HostIdentity::detect();
        assert!(!detected.os.is_empty());
        assert!(!detected.arch.is_empty());
    }
}
