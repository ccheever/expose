"""Generate tools/stage0-check/commands.json from expose-tool.c + annotations.

Command names and accepted argument counts come from the C dispatch table
(cdispatch.parse_dispatch), so the registry cannot list a nonexistent command
or invent an arity. This script only adds the human judgement the C cannot
express: the per-command risk class and the argument roles (which argument is a
write destination, which must parse as a number, whether the command mutates a
fixed/internal sysfs or device path with no destination argument).

Risk classes (LLP 0138 Workstream B item 5), classified by TRANSITIVE effect:
  read_only                  - only reads system state; any output is written to
                               an explicit output-path argument (itself gated by
                               the runner destination allowlist).
  runtime_mutation           - mutates volatile kernel/device/mount/display
                               state (sysfs writes, mounts, USB gadget/role
                               switches, DRM atomic commits, reboot). Never
                               read_only merely because it does not persist.
  persistent_filesystem_write- writes/renames/chmods a persistent filesystem
                               (fsync-backed durable markers, file creation,
                               metadata changes).
  raw_block_write            - writes raw bytes to a block device.

When a command's transitive effect was uncertain it is classified UP (more
dangerous) and flagged with "uncertain": true so it surfaces in review.

@ref LLP 0138#workstream-b-make-privileged-stage0-execution-fail-safely
"""

import json
import os

import cdispatch

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", ".."))
C_PATH = os.path.join(
    REPO, "src", "phase0", "nothing-builtin-init", "payload", "expose-tool.c"
)

RO = "read_only"
RT = "runtime_mutation"
PF = "persistent_filesystem_write"
RB = "raw_block_write"

# name -> annotation dict. Keys:
#   risk (required)
#   dest_arg        index of primary write/mutation destination path, or None
#   dest_kind       "write" (byte write through the guarded helpers; the runner
#                   destination allowlist applies), "mount" (mount/umount point;
#                   not a byte write), or "meta" (chmod/chown metadata change).
#                   Default "write". Only "write" destinations are allowlist-
#                   checked, mirroring where the C guard actually sits.
#   out_arg         index of one evidence output-file path (read_only capture)
#   out_args        indices of multiple evidence output-file paths
#   offset_arg      raw_block byte offset argument index
#   length_arg      raw_block length argument index (None => length is implicit)
#   numeric_args    argument indices that must parse as C numbers
#   numeric_ranges  numeric argument index -> inclusive {min, max}; mirrors
#                   bounded parse_size() calls that would otherwise fail only
#                   after a physical boot
#   hidden_dest     True if it mutates a fixed/internal path not in the arguments
#   uncertain       True if the class is a conservative UP guess
#   note            free text
ANN = {
    "elf-symbols": {
        "risk": RO,
        "numeric_args": [4],
        "note": "read-only ELF symbol-table inventory emitted to the evidence channel",
    },
    "log": {"risk": RO},
    "read-file": {"risk": RO, "out_arg": 3, "numeric_args": [2]},
    "read-file-chunks": {
        "risk": RO,
        "out_arg": 4,
        "numeric_args": [2, 3],
        "numeric_ranges": {2: {"min": 1, "max": 2048}},
    },
    "read-file-chunks-optional": {
        "risk": RO,
        "out_arg": 4,
        "numeric_args": [2, 3],
        "numeric_ranges": {2: {"min": 1, "max": 2048}},
    },
    "read-file-chunks-timeout-optional": {
        "risk": RO,
        "out_arg": 5,
        "numeric_args": [2, 3, 4],
        "numeric_ranges": {2: {"min": 1, "max": 2048}},
    },
    "file-grep": {"risk": RO, "out_arg": 5, "numeric_args": [3, 4]},
    "file-grep-optional": {"risk": RO, "out_arg": 5, "numeric_args": [3, 4]},
    "scan-file-string": {"risk": RO, "out_arg": 5, "numeric_args": [3, 4]},
    "scan-file-string-optional": {"risk": RO, "out_arg": 5, "numeric_args": [3, 4]},
    "read-file-hex": {"risk": RO, "out_arg": 4, "numeric_args": [2, 3]},
    "read-file-hex-optional": {"risk": RO, "out_arg": 4, "numeric_args": [2, 3]},
    "sleep": {"risk": RO, "numeric_args": [0]},
    "run-pd-mapper": {
        "risk": RT,
        "out_arg": 1,
        "hidden_dest": True,
        "note": "launches fixed /expose-pd-mapper for bounded QRTR/PDR service discovery",
    },
    "run-tqftpserv": {
        "risk": RT,
        "out_arg": 1,
        "hidden_dest": True,
        "note": "launches fixed /expose-tqftpserv for bounded native modem firmware service",
    },
    "stage-rmtfs-uio-device": {
        "risk": RT,
        "hidden_dest": True,
        "note": "creates only /dev/qcom_rmtfs_uio1 from N-CLEAR's fixed msm_sharedmem uio0 identity",
    },
    "run-rmtfs-readonly": {
        "risk": RT,
        "out_arg": 1,
        "hidden_dest": True,
        "note": "launches fixed /expose-rmtfs with read-only partition shadows for bounded native modem EFS service",
    },
    "run-qrtr-lookup": {
        "risk": RO,
        "out_arg": 1,
        "note": "runs fixed /expose-qrtr-lookup for bounded native QRTR service enumeration",
    },
    "run-ssc-sensor-probe": {
        "risk": RT,
        "out_arg": 1,
        "hidden_dest": True,
        "note": "runs fixed /expose-ssc-sensors for bounded native SSC discovery, streaming, and explicit close",
    },
    "run-camera-inventory": {
        "risk": RT,
        "out_arg": 1,
        "note": "runs fixed /expose-camera-native --inventory for bounded native camera media-graph and capability discovery",
    },
    "run-camera-preview": {
        "risk": RT,
        "hidden_dest": True,
        "note": "runs the fixed native IMX355 replay corpus and presents its bounded RGBA frame through the strict Exact DRM route",
    },
    "run-camera-live-preview": {
        "risk": RT,
        "hidden_dest": True,
        "note": "runs the fixed continuous native IMX355 request loop and presents changing frames for sixty seconds through the strict Exact DRM route",
    },
    "run-qmi-cellular": {
        "risk": RT,
        "out_arg": 1,
        "hidden_dest": True,
        "note": "runs fixed /expose-qmi-cellular for bounded native QRTR/QMI registration and bearer control",
    },
    "start-qmi-cellular": {
        "risk": RT,
        "out_arg": 1,
        "hidden_dest": True,
        "note": "launches fixed /expose-qmi-cellular before MSS so its bounded DMS lookup observes first publication",
    },
    "start-qmi-cellular-buffered": {
        "risk": RT,
        "out_arg": 1,
        "hidden_dest": True,
        "note": "launches the fixed no-dial IMS diagnostic without ACM inheritance and caps its private output file",
    },
    "start-open-fastrpc-audio": {
        "risk": RT,
        "out_args": [1, 2],
        "hidden_dest": True,
        "note": "launches the two fixed fully open FastRPC root/audio-PD listeners and requires complete remote-listener readiness",
    },
    "start-open-fastrpc-sensors": {
        "risk": RT,
        "out_arg": 1,
        "hidden_dest": True,
        "note": "launches the fixed fully open FastRPC sensor-PD listener and requires complete remote-listener readiness",
    },
    "stop-open-fastrpc-sensors": {
        "risk": RT,
        "hidden_dest": True,
        "note": "stops and joins the fixed FastRPC sensor-PD listener and emits its bounded evidence",
    },
    "start-agm-call-audio": {
        "risk": RT,
        "out_arg": 1,
        "hidden_dest": True,
        "note": "launches fixed /expose-agm-call-audio and fails unless the native RX/TX voice graph and physical route report ready",
    },
    "wait-rung17b-native-call": {
        "risk": RT,
        "hidden_dest": True,
        "note": "joins QMI, direct-AGM audio, and both open FastRPC listeners as one fail-closed transaction",
    },
    "wait-qmi-cellular": {
        "risk": RT,
        "out_arg": 1,
        "hidden_dest": True,
        "note": "joins the previously launched fixed /expose-qmi-cellular and emits its bounded evidence",
    },
    "wait-qmi-cellular-buffered": {
        "risk": RT,
        "out_arg": 1,
        "hidden_dest": True,
        "note": "joins the no-dial IMS diagnostic and losslessly emits one exact bounded output snapshot",
    },
    "run-rung13-wifi": {
        "risk": RT,
        "hidden_dest": True,
        "note": "runs fixed /expose-rung13-wifi with inherited ACM to establish only the ephemeral wlan0 Rung 13 path",
    },
    "start-mss-remoteproc": {
        "risk": RT,
        "hidden_dest": True,
        "note": "starts only the sysfs remoteproc whose name is exactly 4080000.remoteproc-mss",
    },
    "start-cdsp-remoteproc": {
        "risk": RT,
        "hidden_dest": True,
        "note": "starts only the sysfs remoteproc whose name is exactly 32300000.remoteproc-cdsp",
    },
    "start-adsp-remoteproc": {
        "risk": RT,
        "hidden_dest": True,
        "note": "starts only the sysfs remoteproc whose name is exactly 3000000.remoteproc-adsp",
    },
    "start-wpss-remoteproc": {
        "risk": RT,
        "hidden_dest": True,
        "note": "starts only the sysfs remoteproc whose name is exactly 97000000.remoteproc-wpss",
    },
    "stage-mss-firmware-links": {
        "risk": RT,
        "hidden_dest": True,
        "note": "creates only volatile /lib/firmware symlinks to N-CLEAR's read-only /expose-modem/image files",
    },
    "stage-adsp-firmware-links": {
        "risk": RT,
        "hidden_dest": True,
        "note": "creates only volatile /lib/firmware symlinks to N-PINK's read-only modem_a files and requires adsp.mdt",
    },
    "stage-wpss-firmware-links": {
        "risk": RT,
        "hidden_dest": True,
        "note": "creates only volatile /lib/firmware/qca6750 symlinks to N-PINK's read-only modem_a qca6750 files and requires WPSS's exact kernel-selected safe path",
    },
    "stage-cellular-wpss-firmware-links": {
        "risk": RT,
        "hidden_dest": True,
        "note": "creates only volatile /lib/firmware/qca6750 symlinks to N-CLEAR's read-only /expose-modem qca6750 files and requires WPSS's exact kernel-selected safe path",
    },
    "run-tinymix": {
        "risk": RT,
        "out_arg": 3,
        "hidden_dest": True,
        "note": "runs fixed /expose-tinymix; arguments may change volatile ALSA controls",
    },
    "run-tinyplay": {
        "risk": RT,
        "out_arg": 4,
        "numeric_args": [2, 3],
        "hidden_dest": True,
        "note": "runs fixed /expose-tinyplay for one bounded volatile PCM probe",
    },
    "run-tinypcminfo": {
        "risk": RT,
        "out_arg": 3,
        "numeric_args": [1, 2],
        "hidden_dest": True,
        "note": "runs fixed /expose-tinypcminfo against one ALSA card/device pair",
    },
    "apply-speaker-mixer-optional": {
        "risk": RT,
        "hidden_dest": True,
        "note": "changes bounded volatile speaker mixer controls using fixed /expose-tinymix",
    },
    "run-agmplay": {
        "risk": RT,
        "out_arg": 5,
        "hidden_dest": True,
        "note": "runs the fixed diagnostic agmplay path for one bounded PCM playback",
    },
    "run-agm-acoustic-probe": {
        "risk": RT,
        "dest_arg": 1,
        "out_args": [3, 4],
        "hidden_dest": True,
        "note": "runs the bounded diagnostic AGM capture/playback probe and changes volatile audio routes",
    },
    "run-audioadsprpcd": {
        "risk": RT,
        "out_arg": 1,
        "hidden_dest": True,
        "note": "launches the fixed diagnostic ADSP root/audio-PD listeners and captures their output",
    },
    "create-snd-nodes-optional": {
        "risk": RT,
        "hidden_dest": True,
        "note": "creates only volatile /dev/snd nodes described by sysfs",
    },
    "create-fastrpc-nodes-optional": {
        "risk": RT,
        "hidden_dest": True,
        "note": "creates only volatile /dev/fastrpc-* nodes described by sysfs",
    },
    "create-dma-heap-nodes-optional": {
        "risk": RT,
        "hidden_dest": True,
        "note": "creates only volatile /dev/dma_heap nodes described by sysfs",
    },
    "create-audio-misc-nodes-optional": {
        "risk": RT,
        "hidden_dest": True,
        "note": "creates only reviewed volatile audio character nodes and tmpfs data directories",
    },
    "stage-installed-audio-firmware-links": {
        "risk": RT,
        "hidden_dest": True,
        "note": "creates only volatile /lib/firmware symlinks to the read-only installed ADSP firmware",
    },
    "place-acdb-optional": {
        "risk": RT,
        "hidden_dest": True,
        "note": "places fixed read-only ACDB artifacts under volatile target data paths",
    },
    "place-pd-jsn-optional": {
        "risk": RT,
        "hidden_dest": True,
        "note": "places fixed PD JSON links under volatile firmware paths",
    },
    "dump-file-hex-acm-optional": {
        "risk": RO,
        "numeric_args": [2],
        "note": "reads one bounded regular file and emits its hexadecimal bytes to ACM",
    },
    "load-sgm-force-module": {
        "risk": RT,
        "numeric_args": [2, 3],
        "hidden_dest": True,
        "note": "loads only the fixed packaged SGM force helper after pre-load evidence",
    },
    "load-glyph-led-module": {
        "risk": RT,
        "hidden_dest": True,
        "note": "loads only fixed /expose-extra-modules/leds-aw20144.ko with flags=0 and verifies its module node",
    },
    "load-ko-optional": {
        "risk": RT,
        "hidden_dest": True,
        "note": "loads one regular .ko only from /lib/modules or /expose-extra-modules with flags=0",
    },
    "load-noncredit-module-list": {
        "risk": RT,
        "hidden_dest": True,
        "note": "loads only /expose-modules.load or /expose-rung13-modules.load from /lib/modules with finit_module flags=0; noncredit item-12 status is explicit",
    },
    "load-focaltech-touch-chain": {
        "risk": RT,
        "hidden_dest": True,
        "note": "loads the fixed FocalTech dependency/SPI chain with flags=0 after a hard DRM-panel guard",
    },
    "wait-path-optional": {"risk": RO, "numeric_args": [2]},
    "wait-path-required": {"risk": RO, "numeric_args": [2]},
    "run-exact-drm-touch": {
        "risk": PF,
        "numeric_args": [2],
        "enum_args": {
            3: ["fixture-5x7", "exposure-sans"],
            4: ["off", "qpnp-vibrator-ldo", "rt6010-stock-config", "rt6010-stock-rtp"],
            5: ["off", "glyph-aw20144"],
            6: ["counter", "direct-scroll", "wifi-data", "cellular-data"],
            7: ["off", "s1b-dry", "s1b-mark", "s1b-readmark"],
            8: ["off", "display-timed-5", "system-freeze-5"],
        },
        "hidden_dest": True,
        "note": "runs fixed DRM-probe and Exact binaries; optional allowlisted text, haptic, Glyph, scene, marker, and bounded five-second display/system suspend selectors remain closed-schema; the marker mode can durably replace /expose-metadata/d6/marker.txt and rides only on the counter scene",
    },
    "read-block": {"risk": RO, "out_arg": 4, "numeric_args": [2, 3]},
    "list-dir": {"risk": RO, "out_arg": 3, "numeric_args": [2, 4]},
    "list-dir-optional": {"risk": RO, "out_arg": 3, "numeric_args": [2, 4]},
    "stat": {"risk": RO},
    "stat-optional": {"risk": RO},
    "readlink": {"risk": RO, "out_arg": 2, "numeric_args": [3]},
    "readlink-optional": {"risk": RO, "out_arg": 2, "numeric_args": [3]},
    "find-file-string": {"risk": RO, "out_arg": 6, "numeric_args": [3, 4, 5]},
    "find-file-string-optional": {"risk": RO, "out_arg": 6, "numeric_args": [3, 4, 5]},
    "find-path-name": {"risk": RO, "out_arg": 5, "numeric_args": [3, 4]},
    "find-path-name-optional": {"risk": RO, "out_arg": 5, "numeric_args": [3, 4]},
    "kmsg-grep": {"risk": RO, "out_arg": 4, "numeric_args": [2, 3]},
    "kmsg-grep-optional": {"risk": RO, "out_arg": 4, "numeric_args": [2, 3]},
    "kmsg-grep-quiet": {"risk": RO, "out_arg": 4, "numeric_args": [2, 3]},
    "kmsg-grep-quiet-optional": {"risk": RO, "out_arg": 4, "numeric_args": [2, 3]},
    "drm-inventory": {"risk": RO, "note": "reads DRM resources, no commit"},
    "drm-panel-feature-inventory": {"risk": RO},
    "drm-vblank-sequence": {
        "risk": RO,
        "out_arg": 3,
        "numeric_args": [2],
        "note": "queries generic DRM vblank sequence, no wait or commit",
    },
    "drm-vblank-sequence-sample": {
        "risk": RO,
        "out_arg": 4,
        "numeric_args": [2, 3],
        "note": "bounded 1 Hz generic DRM vblank sequence sampling",
    },
    "drm-visibility-diag": {"risk": RO, "note": "reads plane/crtc props, no commit"},
    "drm-plane-props-diag": {"risk": RO},
    "drm-core-state": {"risk": RO, "out_arg": 3},

    # runtime_mutation ---------------------------------------------------------
    "write-file-text": {"risk": RT, "dest_arg": 1, "note": "sysfs value write"},
    "write-file-text-optional": {
        "risk": RT,
        "dest_arg": 1,
        "note": "optional single sysfs value write",
    },
    "write-file-line": {"risk": RT, "dest_arg": 1},
    "append-file-line": {"risk": RT, "dest_arg": 1},
    "write-file-line-optional": {"risk": RT, "dest_arg": 1},
    "append-file-line-optional": {"risk": RT, "dest_arg": 1},
    "write-file-hexline": {"risk": RT, "dest_arg": 1},
    "write-file-hexline-optional": {"risk": RT, "dest_arg": 1},
    "write-file-line-rest": {"risk": RT, "dest_arg": 1},
    "write-file-line-rest-optional": {"risk": RT, "dest_arg": 1},
    "disconnect-usb-gadget": {
        "risk": RT,
        "out_arg": 1,
        "hidden_dest": True,
        "note": "writes /config/usb_gadget UDC and /sys/class/udc soft_connect",
    },
    "mount-debugfs": {"risk": RT, "dest_arg": 1, "dest_kind": "mount"},
    "mount-tracefs": {"risk": RT, "dest_arg": 1, "dest_kind": "mount"},
    "mount-block-ro": {
        "risk": RT,
        "dest_arg": 2,
        "dest_kind": "mount",
        "note": "mkdir+mount target",
    },
    "mount-block-ro-optional": {"risk": RT, "dest_arg": 2, "dest_kind": "mount"},
    "mount-block-range-erofs-ro": {
        "risk": RT,
        "dest_arg": 5,
        "dest_kind": "mount",
        "numeric_args": [2, 3],
        "note": "read-only autoclearing loop mapping of an exact block range",
    },
    "mount-block-range-erofs-ro-exec": {
        "risk": RT,
        "dest_arg": 5,
        "dest_kind": "mount",
        "numeric_args": [2, 3],
        "note": "read-only executable EROFS mount of an exact autoclearing loop range",
    },
    "create-rt6010-richtap-node": {
        "risk": RT,
        "hidden_dest": True,
        "note": "mknod of exact /dev/aw86927_haptic from its fixed misc sysfs dev number",
    },
    "create-kgsl-node": {
        "risk": RT,
        "hidden_dest": True,
        "note": "mknod of exact /dev/kgsl-3d0 from the runtime KGSL character major and fixed minor zero",
    },
    "stage-gpu-firmware-links": {
        "risk": RT,
        "hidden_dest": True,
        "note": "volatile links from exact read-only N-PINK vendor_a firmware into /lib/firmware",
    },
    "mount-block-rw": {"risk": RT, "dest_arg": 2, "dest_kind": "mount"},
    "mount-block-rw-optional": {"risk": RT, "dest_arg": 2, "dest_kind": "mount"},
    "remount-path-rw": {"risk": RT, "dest_arg": 1, "dest_kind": "mount"},
    "remount-path-ro": {"risk": RT, "dest_arg": 1, "dest_kind": "mount"},
    "umount-path": {"risk": RT, "dest_arg": 1, "dest_kind": "mount"},
    "umount-path-optional": {"risk": RT, "dest_arg": 1, "dest_kind": "mount"},
    "reboot-auto": {"risk": RT, "hidden_dest": True, "note": "reboot(2)"},
    "drm-smoke": {"risk": RT, "note": "atomic commit"},
    "drm-crtc-property-atomic": {"risk": RT, "note": "atomic property commit"},
    "drm-crtc-properties-atomic": {"risk": RT, "note": "atomic property commit"},
    "drm-target-test-sweep": {"risk": RT, "note": "atomic test-sweep commits"},

    # persistent_filesystem_write ---------------------------------------------
    "write-file-create-text": {"risk": PF, "dest_arg": 1, "note": "creates a file"},
    "write-file-durable-text": {"risk": PF, "dest_arg": 1},
    "list-dir-durable": {"risk": PF, "dest_arg": 3, "numeric_args": [2, 4]},
    "list-dir-durable-optional": {"risk": PF, "dest_arg": 3, "numeric_args": [2, 4]},
    "dump-sysfs-to-durable": {"risk": PF, "dest_arg": 2, "numeric_args": [3]},
    "dump-sysfs-to-durable-optional": {"risk": PF, "dest_arg": 2, "numeric_args": [3]},
    "copy-file-to-durable": {"risk": PF, "dest_arg": 2, "numeric_args": [3]},
    "copy-file-to-durable-optional": {"risk": PF, "dest_arg": 2, "numeric_args": [3]},
    "copy-file-raw-to-durable": {"risk": PF, "dest_arg": 2, "numeric_args": [3]},
    "copy-file-raw-to-durable-optional": {"risk": PF, "dest_arg": 2, "numeric_args": [3]},
    "kmsg-grep-durable": {"risk": PF, "dest_arg": 4, "numeric_args": [2, 3]},
    "kmsg-grep-durable-optional": {"risk": PF, "dest_arg": 4, "numeric_args": [2, 3]},
    "kmsg-grep-durable-quiet": {"risk": PF, "dest_arg": 4, "numeric_args": [2, 3]},
    "kmsg-grep-durable-quiet-optional": {"risk": PF, "dest_arg": 4, "numeric_args": [2, 3]},
    "chmod-path": {
        "risk": PF,
        "dest_arg": 1,
        "dest_kind": "meta",
        "note": "octal mode metadata change",
    },
    "chmod-path-optional": {"risk": PF, "dest_arg": 1, "dest_kind": "meta"},
    "chown-path": {"risk": PF, "dest_arg": 1, "dest_kind": "meta", "numeric_args": [2, 3]},
    "chown-path-optional": {
        "risk": PF,
        "dest_arg": 1,
        "dest_kind": "meta",
        "numeric_args": [2, 3],
    },
    "wait-path-durable-optional": {
        "risk": PF,
        "dest_arg": 3,
        "numeric_args": [2],
        "uncertain": True,
        "note": "polls; captures to output which may be a durable path",
    },
    "drm-target-smoke": {
        "risk": PF,
        "note": "atomic target commit + durable observe markers",
    },
    # keyboard/drm-keyboard interactive loops: set up USB gadget (configfs) +
    # role switches (sysfs) and, via the observe loop, write durable evidence
    # markers. The plain -command- variants may only reach runtime_mutation but
    # are classified UP to persistent_filesystem_write pending a per-variant
    # audit.
    "keyboard-hostdiag-loop": {"risk": PF},
    "keyboard-hostdiag-observe-loop": {"risk": PF},
    "keyboard-hostdiag-nothing-ssusb-loop": {"risk": PF},
    "keyboard-command-nothing-ssusb-loop": {"risk": PF, "uncertain": True},
    "keyboard-shell-nothing-ssusb-loop": {"risk": PF},
    "keyboard-shell-session-nothing-ssusb-loop": {"risk": PF},
    "keyboard-shell-pixel-direct-role-host-loop": {"risk": PF},
    "keyboard-shell-session-pixel-direct-role-host-loop": {"risk": PF},
    "drm-keyboard-command-nothing-ssusb-loop": {"risk": PF, "uncertain": True},
    "drm-keyboard-shell-session-nothing-ssusb-loop": {"risk": PF},
    "drm-keyboard-shell-session-pixel-direct-role-host-loop": {"risk": PF},
    "drm-keyboard-shell-static-display": {"risk": PF},

    # raw_block_write ----------------------------------------------------------
    "write-block": {
        "risk": RB,
        "dest_arg": 1,
        "offset_arg": 2,
        "length_arg": None,
        "numeric_args": [2],
        "note": "length is strlen(value at arg 3)",
    },
    "write-block-optional": {
        "risk": RB,
        "dest_arg": 1,
        "offset_arg": 2,
        "length_arg": None,
        "numeric_args": [2],
    },
    "write-block-from-file": {
        "risk": RB,
        "dest_arg": 1,
        "offset_arg": 2,
        "length_arg": 4,
        "numeric_args": [2, 4],
        "note": "source at arg 3, up to length bytes",
    },
    "write-block-from-file-optional": {
        "risk": RB,
        "dest_arg": 1,
        "offset_arg": 2,
        "length_arg": 4,
        "numeric_args": [2, 4],
    },
}

DEFAULTS = {
    "dest_arg": None,
    "dest_kind": "write",
    "out_arg": None,
    "offset_arg": None,
    "length_arg": None,
    "numeric_args": [],
    "numeric_ranges": {},
    "hidden_dest": False,
    "uncertain": False,
    "note": "",
}


def build():
    dispatch = cdispatch.parse_dispatch(C_PATH)
    missing = sorted(set(dispatch) - set(ANN))
    extra = sorted(set(ANN) - set(dispatch))
    if missing:
        raise SystemExit("annotation table missing commands: %s" % missing)
    if extra:
        raise SystemExit("annotation table has nonexistent commands: %s" % extra)

    commands = {}
    for name, arity in dispatch.items():
        entry = dict(DEFAULTS)
        entry.update(ANN[name])
        entry["arity"] = arity
        # drop empty note for compactness
        if not entry["note"]:
            del entry["note"]
        if not entry["numeric_ranges"]:
            del entry["numeric_ranges"]
        commands[name] = entry

    doc = {
        "//": "GENERATED by gen_registry.py from expose-tool.c. Risk classes and "
        "argument roles are hand-annotated; command names and arity are derived "
        "from the C dispatch table and cross-checked at validate time.",
        "ref": "LLP 0138#workstream-b-make-privileged-stage0-execution-fail-safely",
        "allowlisted_write_prefixes": [
            "/tmp/",
            "/expose-metadata/",
            "/sys/",
            "/config/",
            "/proc/sys/",
            "/dev/block/",
        ],
        "raw_block_required_fields": [
            "target",
            "offset",
            "length",
            "preimage-hash",
            "postimage-hash",
            "recovery-artifact",
            "operator-authorization",
        ],
        "commands": commands,
    }
    return doc


if __name__ == "__main__":
    doc = build()
    out = os.path.join(HERE, "commands.json")
    with open(out, "w", encoding="utf-8") as fh:
        json.dump(doc, fh, indent=2, sort_keys=True)
        fh.write("\n")
    print("wrote %s (%d commands)" % (out, len(doc["commands"])))
