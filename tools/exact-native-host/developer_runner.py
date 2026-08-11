#!/usr/bin/env python3
"""Fail-closed developer-only orchestration for the LLP 0151 retry profile.

This runner deliberately produces ``DeveloperPixelProof`` only.  It reuses
the owner-approved V5 inputs, but it never imports the LLP 0143 credited
runner, emits a credited receipt format, or claims complete read/execute
observation.

The default ``preflight`` and ``validate`` commands are read-only.  Filesystem,
Cargo, package-manager, X11, and process mutations are reachable only through
the explicit ``run`` command or the private boundary child it starts.

@ref LLP 0147#developer-execution-boundary — V5 reuse is developer evidence,
not LLP 0143 credited admission.
@ref LLP 0147#offline-means-offline — build and execution descendants use the
named systemd network boundary and prove their inherited descriptors.
"""

from __future__ import annotations

import argparse
import array
import concurrent.futures
import ctypes
import errno
import fcntl
import hashlib
import io
import json
import os
import pwd
import re
import shutil
import signal
import socket
import stat
import subprocess
import sys
import tarfile
import tempfile
import threading
import time
import types
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path, PurePosixPath
from typing import Any, Callable, Iterable, Mapping, MutableSequence, Sequence


SCRIPT_PATH = Path(__file__).absolute()
ROOT = SCRIPT_PATH.parent.resolve()
REPOSITORY_ROOT = ROOT.parents[1]
GOVERNING_DECISION = Path(
    "llp/0151-standing-execution-authority-and-linux-driven-nothing-phone-pixels.decision.md"
)
LLP0150_PLAN = Path("llp/0150-exact-rust-property-order-ready-retry.plan.md")
LLP0150_ACCEPTANCE_RECORD = Path("llp/acceptance-records/2026-07-26-llp-0150-acceptance.md")
LLP0150_TERMINAL_PACKET_ROOT = Path(
    "docs/exact-developer-pixel-runs/20260727T000021Z-ubuntu-24.04"
)
LLP0150_TERMINAL_EMERGENCY = (
    LLP0150_TERMINAL_PACKET_ROOT / "evidence.emergency-failure.v1.json"
)
LLP0150_TERMINAL_PACKET_MANIFEST = (
    LLP0150_TERMINAL_PACKET_ROOT / "SHA256SUMS"
)
LLP0150_APPEND_ONLY_LEDGER = Path("docs/exact-native-host-gate.md")
PRESENTER_MANIFEST = Path(
    "tools/exact-native-host/developer-presenter/"
    "expo-build-1000-ubuntu-24.04-debs.v1.txt"
)

AUTHORITY_FORMAT = "expose-standing-execution-authority-v1"
EXECUTION_PROFILE = "ubuntu-exact-pixel-v5-presenter-superset-v4"
EVIDENCE_SCHEMA_PROFILE = {
    "artifact_schema": "expose-developer-pixel-evidence-v2",
    "boundary_schema": "expose-offline-boundary-v2",
    "execution_profile": EXECUTION_PROFILE,
    "legacy_envelopes": {
        "failure": "failure.v1.json",
        "receipt": "receipt.v1.json",
        "started": "started.v1.json",
    },
    "receipt_boundary_projection": "legacy-v1-handshake-fields-only",
    "status": "VERSIONED_SUCCESSOR",
}
GOVERNING_DECISION_BLOB = "dd5918d8dc0cb7ef0ab64fd7a75c7cb0a97f8b66"
GOVERNING_DECISION_SHA256 = (
    "e8c25f34438e746d12f8c10d3ae0122bc4b7786d23e0467de4d2ed6c3f9f68e5"
)
GOVERNING_DECISION_SIZE = 14_586
LLP0150_PLAN_BLOB = "1e593d9a8d0f5528f5de3812a3f8fe84457a1609"
LLP0150_PLAN_SHA256 = "fc7a0d97b9639f01f1d7d8e517d672c9508bbd4c9699e8a2e722def525e21670"
LLP0150_PLAN_SIZE = 28_809
LLP0150_PREACCEPTANCE_PLAN_BLOB = "c3fbcb6ac25c26d9c27e2988f1fb631d337349f2"
LLP0150_PREACCEPTANCE_PLAN_SHA256 = (
    "eaab4194081a0694c443b53a7c474387d58f6dba00a1b8cadc76070efe1197f1"
)
LLP0150_PREACCEPTANCE_PLAN_SIZE = 28_806
LLP0150_ACCEPTANCE_RECORD_BLOB = "ebec101d4e51e39921827dba6760719ebb4b3724"
LLP0150_ACCEPTANCE_RECORD_SHA256 = (
    "e1e8b831ccac170eee20c4a5aa90b251a9626244b9cbbf43978f190ea8017195"
)
LLP0150_ACCEPTANCE_RECORD_SIZE = 13_307
LLP0150_TERMINAL_EMERGENCY_BLOB = (
    "a7841c0545ecee95e8cad5049f3399966f27357e"
)
LLP0150_TERMINAL_EMERGENCY_SHA256 = (
    "6d825941276d00baec1f06631939668137122fe688099f56afc4676a619481fb"
)
LLP0150_TERMINAL_EMERGENCY_SIZE = 894
LLP0150_TERMINAL_PACKET_MANIFEST_BLOB = (
    "42b68c5c28fc7bbfa9b9616f458f4cd3f3422418"
)
LLP0150_TERMINAL_PACKET_MANIFEST_SHA256 = (
    "a8068a14ac311da4c06d12ca15513f6e194a7856d5408861cfe3fe06d7783e0c"
)
LLP0150_TERMINAL_PACKET_MANIFEST_SIZE = 3_698
LLP0150_APPEND_ONLY_LEDGER_BLOB = "c2f4a2d4559455642942c9aea57f978192317393"
LLP0150_APPEND_ONLY_LEDGER_SHA256 = (
    "8d0a63be02980b87b203aab6dee1c5d243f2be4e76f6822b00cb6c232ebdc0b0"
)
LLP0150_APPEND_ONLY_LEDGER_SIZE = 115_445
LLP0147_PLAN_BLOB = "bbe40282b7ef232c333d42a88e35d55a2dd59505"
LLP0147_PLAN_SHA256 = (
    "09392e0a9a486a8d1190169af9d50092fe5631786523bf48aa58f99b80916d04"
)
LLP0147_PLAN_SIZE = 28_677
LLP0147_ACCEPTANCE_RECORD_BLOB = "3e4f4ff6aea1f178adfd01df69f74254484216a1"
LLP0147_ACCEPTANCE_RECORD_SHA256 = (
    "c90c3ab3e6e632af4aadfd8b5d930dc81cd5bc9962584d7a2e7db496d2a1edf7"
)
LLP0147_ACCEPTANCE_RECORD_SIZE = 6_774
LLP0148_PLAN_BLOB = "b4688597d924d5b1ad8b3d736111b1ee86b8866a"
LLP0148_PLAN_SHA256 = (
    "9703ed8cb6ac0fe6ef8bf1dcf563d03d9c2e10af0d7116df03f61c41fe1dfee2"
)
LLP0148_PLAN_SIZE = 15_391
LLP0148_ACCEPTANCE_RECORD_BLOB = "9763fb11a5833cea0b36d462cd2e057a190ac071"
LLP0148_ACCEPTANCE_RECORD_SHA256 = (
    "9877e8434055925379e5a7bfe953fa9daddfe03acf109c7734d0eb78395d1bff"
)
LLP0148_ACCEPTANCE_RECORD_SIZE = 6_939
LLP0149_PLAN_BLOB = "08a6d6d361da29c67ad4df5da155bff6fc36cc90"
LLP0149_PLAN_SHA256 = (
    "c6ac7991f38e2be5c91cf22bb92371cc943748fdf251fe95be801ae8390d17cf"
)
LLP0149_PLAN_SIZE = 20_268
LLP0149_ACCEPTANCE_RECORD_BLOB = "d440d90ce08a0fb780bbcb0edb5c3b22dcd64375"
LLP0149_ACCEPTANCE_RECORD_SHA256 = (
    "446e8b345900b1a2eca3e2a9537e4cf276de9d536401c8ba05a1d37b3248375b"
)
LLP0149_ACCEPTANCE_RECORD_SIZE = 8_045
V5_ACCEPTANCE_BLOB = "d1452ae10d3f4382fe601638ce414ab425261238"
V5_ACCEPTANCE_SHA256 = (
    "a205686f9f9dce7bded8fab5d6469e5809888e2a76003fc800e39e78708f5b2d"
)
V5_ACCEPTANCE_SIZE = 12_116
LLP0150_ACCEPTANCE_RECORD_REQUIRED_MARKERS = (
    LLP0150_PREACCEPTANCE_PLAN_BLOB,
    LLP0150_PREACCEPTANCE_PLAN_SHA256,
    LLP0150_PLAN_BLOB,
    LLP0150_PLAN_SHA256,
    LLP0147_PLAN_BLOB,
    LLP0147_ACCEPTANCE_RECORD_BLOB,
    LLP0149_PLAN_BLOB,
    LLP0149_ACCEPTANCE_RECORD_BLOB,
    V5_ACCEPTANCE_BLOB,
    "8a77f5243357ed28c8cb58ae45d04fb16f0ef6d9",
    "f2d04327999082d69f61623d69ecc9c5bacd1f96",
    "DeveloperPixelProof",
    "llp_0143_credited_admission=false",
)

INPUT_ROOT = Path("tools/exact-native-host")
IMPLEMENTATION_SOURCE_PATHS = {
    "acquire": INPUT_ROOT / "acquire.py",
    "capture_toolchain": INPUT_ROOT / "capture_toolchain.py",
    "developer_runner": INPUT_ROOT / "developer_runner.py",
}
ACQUIRE_PROGRAM_SIZE = 126_179
ACQUIRE_PROGRAM_SHA256 = (
    "abad1f68441c9a22fd192713254e240815947bff46263bc7d4843f51f29ca0f7"
)
CAPTURE_PROGRAM_SIZE = 59_590
CAPTURE_PROGRAM_SHA256 = (
    "894dcbb5cc9a42d00323e289f0cccdd8c0025103755bb410264d9ad40d713d04"
)
UBUNTU_CAPTURE_SPEC_SIZE = 11_010
UBUNTU_CAPTURE_SPEC_SHA256 = (
    "1297c18a90a99ed278d9366a79030147f42d6ebe6bfd7cfc521105b4608acf04"
)
INPUT_FILE_IDENTITIES = {
    "Cargo.integration.toml.in": (
        1_564,
        "c9b953d56b36f24bd35b6b7a947f1df361ae50079fe6fa740e05f5a707e050ae",
    ),
    "Cargo.lock": (
        60_113,
        "90c1f15ab71b4eb6a90a1a48708b14cc33b0d8171914667e5ee2f59b3f04661e",
    ),
    "input.lock": (
        8_110,
        "051b73c116ddc33c00569bfe31ed72c42d4d18a7e230612b45eb881475537f9b",
    ),
    "resolved-graph.v1.json": (
        532_286,
        "e744a2553309efeb7f3db88ac862faa91fc2b4211136e179cf0647a8c055a321",
    ),
    "native-toolchains/expo-build-1000-x86_64-unknown-linux-gnu.v1.json": (
        28_045,
        "21425de0d19d3f360bf630976ac0e2555fa7e976194a398b05a2d8e11d78e28d",
    ),
    "known_hosts.expo-build-1000": (
        289,
        "68f79bb13c75b7321224d02c757c453f472b7305731fdfc870da5ea30eccdcdd",
    ),
    "known_hosts.expo-build-450b": (
        95,
        "ce8b03ddd0037e3bee7595de2b324bd250101a1b707f4048fcd7aa4a07686b29",
    ),
}
INTEGRATION_LOCK_BLOB = "fafbac855d2e2f38fcba88552d09bdf197e7c7e2"
INTEGRATION_LOCK_IDENTITY = {
    "authority": "tools/exact-native-host/Cargo.lock",
    "git_blob": INTEGRATION_LOCK_BLOB,
    "sha256": INPUT_FILE_IDENTITIES["Cargo.lock"][1],
    "size": INPUT_FILE_IDENTITIES["Cargo.lock"][0],
}
PRESENTER_MANIFEST_BLOB = "0480785844a1db5e9f1068b8c4de81530b473b43"
PRESENTER_MANIFEST_SHA256 = (
    "5597d52f921e912e89caa43b53591606bacce1a6a790113ad6e7ffc5c1eb6360"
)
PRESENTER_MANIFEST_SIZE = 17_883
PRESENTER_ENTRY_COUNT = 159
PRESENTER_PAYLOAD_BYTES = 89_450_494
PRESENTER_FORMAT = "expose-developer-presenter-deb-closure-v1"
# @ref LLP 0151#ubuntu-r4-presenter-superset-successor — these canonical
# authorities were independently reproduced twice from the fixed 159-deb set
# before mutation. Structural self-consistency alone cannot admit a coherent
# rewrite of the package path/payload/control universe.
PRESENTER_CONTROL_REPORT_V3_SIZE = 4_558_461
PRESENTER_CONTROL_REPORT_V3_SHA256 = (
    "e9f707f308a80c968a28b64abc2677147b3da2b3884bccb11b860f9af8b2463e"
)
PRESENTER_NATIVE_PAYLOAD_AUTHORITY_SIZE = 2_398_426
PRESENTER_NATIVE_PAYLOAD_AUTHORITY_SHA256 = (
    "fb6ffa371b1bcbb2b667858bb29584598b084bf9704ae386df93fbc248e4fdeb"
)
PRESENTER_GENERATED_CONTROL_AUTHORITY_SIZE = 1_053
PRESENTER_GENERATED_CONTROL_AUTHORITY_SHA256 = (
    "4272ea5fd8eb53fff572ded583a8b73510d9ea5f1546d35b26716bc34cc06a15"
)
PRESENTER_DECLARED_PATH_AUTHORITY_SIZE = 2_137_501
PRESENTER_DECLARED_PATH_AUTHORITY_SHA256 = (
    "acbcb31f39f5d76c8c746dc1022a99e623e8aaba5f891dab41d45db3215a6d19"
)
GENERATED_NATIVE_OUTPUT_RULES = (
    {
        "control_files": (
            {
                "mode": 0o755,
                "path": (
                    "/var/lib/dpkg/info/"
                    "libgdk-pixbuf-2.0-0:amd64.postinst"
                ),
                "sha256": (
                    "3fcf1465fb9acc0bd2e04ad5ada30ef21fd30647401125b8110f00065daa399c"
                ),
                "size": 1_079,
            },
            {
                "mode": 0o644,
                "path": (
                    "/var/lib/dpkg/info/"
                    "libgdk-pixbuf-2.0-0:amd64.triggers"
                ),
                "sha256": (
                    "b10fc7a20701b6d5d8c2654549491887ea1cb04d0d7d48cbe6eeacc128ba963c"
                ),
                "size": 204,
            },
        ),
        "generator": {
            "mode": 0o755,
            "path": (
                "/usr/lib/x86_64-linux-gnu/gdk-pixbuf-2.0/"
                "gdk-pixbuf-query-loaders"
            ),
            "sha256": (
                "ba11ad551ee5b33a8c7bddb8a19fec4d4b54c76537360679efc69b3390608971"
            ),
            "size": 14_656,
        },
        "input_set": {
            "count": 11,
            "directory": (
                "/usr/lib/x86_64-linux-gnu/gdk-pixbuf-2.0/"
                "2.10.0/loaders"
            ),
            "legacy_directory": "/usr/lib/gdk-pixbuf-2.0/2.10.0/loaders",
            "sha256": (
                "4abdee9263c9e3f6714bfeac22e2cb631af1e294e280ebfb6d15a5bdac55ef74"
            ),
        },
        "output": {
            "mode": 0o644,
            "path": (
                "/usr/lib/x86_64-linux-gnu/gdk-pixbuf-2.0/"
                "2.10.0/loaders.cache"
            ),
            "sha256": (
                "d7ee1d2443317c87d76fb3f0c7452d22c52cb76434a978b336060ad1cbb67432"
            ),
            "size": 2_582,
        },
        "owner": {
            "architecture": "amd64",
            "filename": (
                "libgdk-pixbuf-2.0-0_"
                "2.42.10+dfsg-3ubuntu3.3_amd64.deb"
            ),
            "package": "libgdk-pixbuf-2.0-0",
            "version": "2.42.10+dfsg-3ubuntu3.3",
        },
        "role": "gdk-pixbuf-loaders-cache",
    },
    {
        "control_files": (
            {
                "mode": 0o755,
                "path": (
                    "/var/lib/dpkg/info/"
                    "libglib2.0-0t64:amd64.postinst"
                ),
                "sha256": (
                    "70a55b455c9ce54a969b31f7754cdcb09d2ce7c9ddc149b1b6ac51b631d3fe73"
                ),
                "size": 1_088,
            },
            {
                "mode": 0o644,
                "path": (
                    "/var/lib/dpkg/info/"
                    "libglib2.0-0t64:amd64.triggers"
                ),
                "sha256": (
                    "274d9375bb2f8eacac4e7d2aae3934fa6ce87d3081ec7fa1c6098a51b4913990"
                ),
                "size": 173,
            },
        ),
        "generator": {
            "mode": 0o755,
            "path": (
                "/usr/lib/x86_64-linux-gnu/glib-2.0/"
                "gio-querymodules"
            ),
            "sha256": (
                "3c33fd53724ceaf6dbe213e149ba6e1bfc19054b2a3d646947d996d876864592"
            ),
            "size": 18_744,
        },
        "input_set": {
            "count": 1,
            "directory": "/usr/lib/x86_64-linux-gnu/gio/modules",
            "paths": (
                "/usr/lib/x86_64-linux-gnu/gio/modules/"
                "libdconfsettings.so",
            ),
            "sha256": (
                "10fa604e138071406a01fcd49db05819dc88b905dc5f5d9946984d0887be6c29"
            ),
        },
        "output": {
            "mode": 0o644,
            "path": (
                "/usr/lib/x86_64-linux-gnu/gio/modules/"
                "giomodule.cache"
            ),
            "sha256": (
                "58a30f87703d65521c086359252484420f879eb5c18991bc17e994097d32f6fb"
            ),
            "size": 39,
        },
        "owner": {
            "architecture": "amd64",
            "package": "libglib2.0-0t64",
            "version": "2.80.0-6ubuntu3.8",
        },
        "reviewed_input_owner_filename": (
            "dconf-gsettings-backend_0.40.0-4ubuntu0.1_amd64.deb"
        ),
        "role": "gio-modules-cache",
    },
    {
        "control_files": (
            {
                "mode": 0o755,
                "path": (
                    "/var/lib/dpkg/info/"
                    "libgtk-3-0t64:amd64.postinst"
                ),
                "sha256": (
                    "1fdb6efcc83add444246b5edc098bc1083e8c627e2fee4dffe23f0f8e6be21e4"
                ),
                "size": 475,
            },
            {
                "mode": 0o644,
                "path": (
                    "/var/lib/dpkg/info/"
                    "libgtk-3-0t64:amd64.triggers"
                ),
                "sha256": (
                    "6a1ea56d65af0d4b85a9ba7741604af0069b1cf50ee16ea39582cfa7a8f644aa"
                ),
                "size": 142,
            },
        ),
        "generator": {
            "mode": 0o755,
            "path": (
                "/usr/lib/x86_64-linux-gnu/libgtk-3-0t64/"
                "gtk-query-immodules-3.0"
            ),
            "sha256": (
                "399e468aae8e855f78166a423247add2f463b1c7d88d1598c7e344d2230c9417"
            ),
            "size": 22_840,
        },
        "input_set": {
            "count": 13,
            "directory": (
                "/usr/lib/x86_64-linux-gnu/gtk-3.0/"
                "3.0.0/immodules"
            ),
            "sha256": (
                "0e9925c51430bc0f4103372367060cba487d0e39843b9f62458000c1d17c9c5e"
            ),
        },
        "output": {
            "mode": 0o644,
            "path": (
                "/usr/lib/x86_64-linux-gnu/gtk-3.0/"
                "3.0.0/immodules.cache"
            ),
            "sha256": (
                "b7a3ad5b167d3c7f87c38fd3c94941a58b87fd36c507c1e61610d25fb543acb7"
            ),
            "size": 2_091,
        },
        "owner": {
            "architecture": "amd64",
            "filename": (
                "libgtk-3-0t64_3.24.41-4ubuntu1.3_amd64.deb"
            ),
            "package": "libgtk-3-0t64",
            "version": "3.24.41-4ubuntu1.3",
        },
        "role": "gtk-immodules-cache",
    },
)
UBUNTU_HOST_ID = "expo-build-1000-x86_64-unknown-linux-gnu"
UBUNTU_TARGET = "x86_64-unknown-linux-gnu"
BUILD_USER = "ccheever"
NATIVE_CLOSURE_SHA256 = (
    "81ad0e3f7003c6530a9964f463cedfd73a768ad13d8deb069bf408a907480f73"
)
CARGO_CLOSURE_SHA256 = (
    "38723a6a1589c2d68ff7d7f0bbcae1cc5f58d85070103d97d5d1a5270578b9f2"
)
TARGET_SELECTION_IDENTITY = (
    "869f429aa914ed94348480b7bec05a457312df9cbceb162741f61065c4a3c700"
)
TARGET_SELECTION_DECLARED_NON_BUILD_COUNT = 794
TARGET_SELECTION_SELECTED_COUNT = 305
ORDERING_PROOF_IDENTITIES = {
    "packages/exact-native-ui/src/counter.rs": {
        "git_blob": "c526c12a8795641e0075824eab6b5f7faa921245",
        "sha256": "49da7f9066be56457b89ee7264addcccd29726fceecd79c65132a745e2376095",
        "size": 10_291,
    },
    "packages/exact-native-ui/src/node.rs": {
        "git_blob": "abf1c07d3a77784f95bd699b4e1551b5bf423055",
        "sha256": "f82778fb3958f2bcf041fe54603c35aab48337a18b3ca443340cbabb65b87836",
        "size": 18_978,
    },
    "contract-native/src/lowering.rs": {
        "git_blob": "b6ee35f038e72d93de7f25a0e015e34e09b4ccbe",
        "sha256": "aa1031fba88792750294ee417aaf17faf08c1374d36651867d7fd8c38fd559d4",
        "size": 13_712,
    },
    "packages/exact-native-ui/src/reconcile.rs": {
        "git_blob": "8f3f2faa304299acf293f2e6ddc804c8d8105d1a",
        "sha256": "e5ed19949a06cf32baa625e66d93fa3d7d4fae57a308dea9ca9baa3306e65a21",
        "size": 11_635,
    },
    "contract-native/src/stylenorm.rs": {
        "git_blob": "f33636d5b2b560096037ef3984e92c7a757da28b",
        "sha256": "2280666bc400bd61ffa866d3b5e260a78cfa90312a0c009d31c5da2719acc24c",
        "size": 22_139,
    },
    "contract-native/Cargo.toml": {
        "git_blob": "599b5b6c481b577d2c4b6e95561accd722cec55b",
        "sha256": "167cf5317c332dd3b3c1f001d7eb5b10c6f8bfd883105ef56af3e41cccf5d83b",
        "size": 1_954,
    },
    "contract-native/src/host.rs": {
        "git_blob": "32cf4f385e610db792c5e8cfdfdc1c51a0ebe45a",
        "sha256": "dd7464240948b09c12f1828b3e8bbb6e91e6728bb150723afdd4b40659ff87cb",
        "size": 41_704,
    },
    "contract-native/src/encoder.rs": {
        "git_blob": "ab7d88b2cd442a0faac8bca8c515363b05e23b91",
        "sha256": "0ce97c2c91d7a8b22a1585fdb8b393f3d79fe8fc8f0514168955d35bfe33ca64",
        "size": 54_277,
    },
}
SERDE_JSON_PACKAGE_ID = (
    "registry+https://github.com/rust-lang/crates.io-index#serde_json@1.0.151"
)
RESOLVED_GRAPH_SERDE_JSON_NODE_ID = (
    "serde_json@1.0.151::registry+https://github.com/rust-lang/crates.io-index"
)
SERDE_JSON_FEATURES = (
    "default",
    "float_roundtrip",
    "indexmap",
    "preserve_order",
    "std",
)

FORMAT_RECEIPT = "exact-developer-pixel-proof-v1"
FORMAT_STARTED = "exact-developer-pixel-proof-started-v1"
FORMAT_COMPLETE = "exact-developer-pixel-proof-complete-v1"
FORMAT_CHECKPOINT_AUTHORITY = (
    "exact-developer-pixel-proof-checkpoint-authority-v1"
)
EVIDENCE_CLASS = "DeveloperPixelProof"
OBSERVATION_NAME = "DeveloperUbuntuPixelObservation"
SUCCESS_REATTESTATION_ARTIFACTS = (
    "reattest-after-build.v1.json",
    "reattest-after-presenter-mutation.v1.json",
    "reattest-after-presenter.v1.json",
    "reattest-after-self-checks.v1.json",
    "reattest-after-session-a.v1.json",
    "reattest-after-session-b.v1.json",
)
SUCCESS_NATIVE_SUPERSET_ARTIFACT_PAIRS = (
    (
        "native-postpresenter-superset-after-mutation.v1.json",
        "reattest-after-presenter-mutation.v1.json",
    ),
    (
        "native-postpresenter-superset-after-presenter.v1.json",
        "reattest-after-presenter.v1.json",
    ),
    (
        "native-postpresenter-superset-after-session-b.v1.json",
        "reattest-after-session-b.v1.json",
    ),
)
IMMUTABLE_UNION_KEYS = (
    "Exact",
    "Expose",
    "authority",
    "build_input_locators",
    "build_toolchain",
    "cargo_closure",
    "implementation_sources",
    "integration_lock",
    "native",
    "ordering_proof_sources",
    "presenter_entries",
    "target_selection",
)
MAX_INPUT_BYTES = 512 * 1024 * 1024
MAX_OUTPUT_BYTES = 32 * 1024 * 1024
FS_IOC_GETFLAGS = 0x80086601
FS_IOC_SETFLAGS = 0x40086602
FS_IMMUTABLE_FL = 0x00000010
CAP_LINUX_IMMUTABLE = 9
CAP_SYS_ADMIN = 21
MAX_ERROR_BYTES = 16 * 1024
READ_CHUNK = 1024 * 1024

FORBIDDEN_CREDIT_TEXT = (
    "PinnedRealProducerHostCredit",
    "UbuntuNativeWindowProof",
    "credited admission",
    "credited_admission",
    "exact-native-host-credit-receipt-v1",
)
NONCREDIT_FIELDS = {
    "complete_exec_set_observed": False,
    "complete_read_set_observed": False,
    "llp_0143_credited_admission": False,
    "pinned_real_producer_host_credit": False,
    "retroactive_credit_permitted": False,
}
UNIT_PROPERTIES = {
    "PrivateNetwork": "yes",
    "PrivateTmp": "no",
    "RestrictAddressFamilies": "AF_UNIX",
    "NoNewPrivileges": "yes",
}
SELF_CHECK_FORMAT = "exact-developer-pixel-self-checks-v1"
SELF_CHECKS = (
    "positive-ready-allowlist",
    "positive-interactive-allowlist",
    "positive-protocol-header",
    "over-declared-protocol-header",
    "under-declared-protocol-header",
    "wrong-operation-count",
    "missing-repeated-root-create",
    "unexpected-31st-operation",
    "wrong-repeated-root-create-id",
    "wrong-repeated-root-create-type",
    "repeated-root-create-relocated-before",
    "repeated-root-create-relocated-after",
    "dirty-parent-flush-order-mutation",
    "reconnect-snapshot-as-ready",
    "reference-viewport-root-style-as-ready",
    "reference-viewport-layout-as-ready",
    "replay-order-mutation",
    "unsupported-node",
    "unsupported-style",
    "unsupported-property",
    "unsupported-event",
    "unsupported-handler",
    "unsupported-layout",
    "positive-nonce",
    "short-nonce",
    "uppercase-nonce",
    "non-hex-nonce",
    "positive-real-rust-producer-ready-parity",
    "typescript-fixture-rejected-by-real-producer-parity",
    "typescript-property-order-as-ready",
    "property-order-label-testid-role-as-ready",
    "property-order-role-testid-label-as-ready",
    "property-order-role-label-testid-as-ready",
)
MAINTAINER_SCRIPT_PATH = "/usr/sbin:/usr/bin:/sbin:/bin"
# dpkg-deb delegates archive listing/extraction and temporary cleanup to
# unqualified Ubuntu helpers. This remains explicitly ambient presenter
# machinery rather than an admitted V5 execution closure.
PRESENTER_HELPER_PATH = "/usr/sbin:/usr/bin:/sbin:/bin"
APT_LOG_IDENTITIES = {
    "eipp.log.xz": (0, 0o644),
    "history.log": (0, 0o644),
    # Ubuntu's APT intentionally makes the terminal transcript readable by
    # the fixed system adm group.
    "term.log": (4, 0o640),
}
PINNED_PRESENTER_CONTROLLERS: dict[str, dict[str, Any]] = {
    # Ubuntu 24.04 expo-build-1000 profile.  APT cache-locator behavior is
    # version-specific, so these are reviewed profile inputs rather than
    # ambient executable discoveries.
    "apt_get": {
        "path": "/usr/bin/apt-get",
        "sha256": "eb53b3b66cbb7a90a370e26439e941b7cf146ddd91a5422063c761ce9e59c53b",
        "size": 51_680,
        "version": "apt 2.8.3 (amd64)",
    },
    "dpkg": {
        "path": "/usr/bin/dpkg",
        "sha256": "567180a568ad6af680314fdcb4d963246985e682b28a9e8fafed8b09abbd50af",
        "size": 318_176,
        "version": "1.22.6 (amd64)",
    },
    "dpkg_deb": {
        "path": "/usr/bin/dpkg-deb",
        "sha256": "fc9dde782ca8309b65ab92e61d13318bf463cd1aa71daa8967b87b81b48b63d2",
        "size": 146_000,
        "version": "1.22.6 (amd64)",
    },
    "dpkg_query": {
        "path": "/usr/bin/dpkg-query",
        "sha256": "cc2a19017c37132e4ad46c1fbddea6472262d0a62a0b8585c383706c20005ea1",
        "size": 137_792,
        "version": "1.22.6 (amd64)",
    },
}

PACKAGE_NAME = re.compile(r"^[a-z0-9][a-z0-9+.-]*$")
PACKAGE_VERSION = re.compile(r"^[!-~]+$")
PACKAGE_ARCH = re.compile(r"^(?:all|amd64)$")
DISPLAY_PATTERN = re.compile(r"^:([1-9][0-9]*)$")
RFB_PORT_PATTERN = re.compile(r"^(?:[1-5][0-9]{4}|6[0-4][0-9]{3}|65[0-4][0-9]{2}|655[0-2][0-9]|6553[0-5])$")
UNIT_PATTERN = re.compile(r"^expose-llp0151-r4-[a-z0-9-]{8,78}$")
TRANSACTION_PATTERN = re.compile(r"^[0-9a-f]{16}$")
TRANSIENT_UNIT_ENV = "EXPOSE_LLP0151_R4_TRANSIENT_UNIT"
PREDECESSOR_TRANSIENT_UNIT_ENV = "EXPOSE_LLP0151_R3_TRANSIENT_UNIT"
EARLIER_TRANSIENT_UNIT_ENV = "EXPOSE_LLP0151_R2_TRANSIENT_UNIT"
INITIAL_TRANSIENT_UNIT_ENV = "EXPOSE_LLP0151_R1_TRANSIENT_UNIT"
LEGACY_TRANSIENT_UNIT_ENV = "EXPOSE_LLP0150_TRANSIENT_UNIT"
ROOT_CONTROL_PARENT = Path("/var/lib")
ROOT_CONTROL_PREFIX = "expose-llp0151-r4-"
ROOT_CONTROL_PATH_PATTERN = re.compile(
    re.escape(str(ROOT_CONTROL_PARENT / ROOT_CONTROL_PREFIX))
    + r"([0-9a-f]{16})"
)
PRESENTER_STAGE_PATH_PATTERN = re.compile(
    re.escape(str(ROOT_CONTROL_PARENT / ROOT_CONTROL_PREFIX))
    + r"[0-9a-f]{16}/presenter-debs"
)
# Linux statvfs(2) ST_NOEXEC. Python does not expose this constant on every
# host on which the static suite runs, so retain the ABI value explicitly.
LINUX_ST_NOEXEC = 0x8
MANIFEST_ENTRY = re.compile(
    r"^([0-9a-f]{64}) ([1-9][0-9]*) ([A-Za-z0-9][A-Za-z0-9+.%_~:-]*\.deb)$"
)
APT_SUMMARY = re.compile(
    r"^([0-9]+) upgraded, ([0-9]+) newly installed, ([0-9]+) to remove "
    r"and ([0-9]+) not upgraded\.$"
)
APT_INST = re.compile(
    r"^Inst ([a-z0-9][a-z0-9+.-]*) "
    r"\(([^ )]+)(?: [^)]*)? \[(all|amd64)\]\)(?: \[\])?$"
)


class RunnerError(Exception):
    """One deterministic fail-closed developer-runner boundary."""

    def __init__(
        self,
        code: str,
        phase: str,
        expected: Any,
        observed: Any,
    ) -> None:
        super().__init__(code)
        self.code = code
        self.phase = phase
        self.expected = expected
        self.observed = observed


def fail(code: str, phase: str, expected: Any, observed: Any) -> None:
    raise RunnerError(code, phase, expected, observed)


def require(
    condition: bool, code: str, phase: str, expected: Any, observed: Any
) -> None:
    if not condition:
        fail(code, phase, expected, observed)


def bootstrap_verify_regular(
    path: Path, expected_size: int, expected_sha256: str, label: str
) -> bytes:
    """Verify a verifier implementation before importing any of its code."""

    try:
        metadata = path.lstat()
        descriptor = os.open(path, os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0))
    except OSError as exc:
        fail(
            "VERIFIER_IDENTITY_UNAVAILABLE",
            "verifier-bootstrap",
            {"label": label, "regular": True},
            {"error": str(exc)[:MAX_ERROR_BYTES]},
        )
    try:
        opened = os.fstat(descriptor)
        require(
            stat.S_ISREG(metadata.st_mode)
            and stat.S_ISREG(opened.st_mode)
            and (metadata.st_dev, metadata.st_ino) == (opened.st_dev, opened.st_ino),
            "VERIFIER_IDENTITY_UNSAFE",
            "verifier-bootstrap",
            {"label": label, "same_regular_inode": True},
            {"path": str(path)},
        )
        raw = b""
        chunks: list[bytes] = []
        total = 0
        while block := os.read(descriptor, READ_CHUNK):
            total += len(block)
            require(
                total <= expected_size,
                "VERIFIER_IDENTITY_MISMATCH",
                "verifier-bootstrap",
                {
                    "label": label,
                    "bytes": expected_size,
                    "sha256": expected_sha256,
                },
                {"bytes_greater_than": expected_size},
            )
            chunks.append(block)
        raw = b"".join(chunks)
    finally:
        os.close(descriptor)
    observed = {"bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest()}
    expected = {"bytes": expected_size, "sha256": expected_sha256}
    require(
        observed == expected,
        "VERIFIER_IDENTITY_MISMATCH",
        "verifier-bootstrap",
        {"label": label, **expected},
        {"label": label, **observed},
    )
    return raw


def load_local_module(
    name: str,
    path: Path,
    expected_size: int,
    expected_sha256: str,
) -> Any:
    # @ref LLP 0147#fixed-inputs — helper code that enforces admission is
    # itself pinned to the V5 implementation identity before import.
    raw = bootstrap_verify_regular(path, expected_size, expected_sha256, name)
    module = types.ModuleType(name)
    module.__dict__.update(
        {
            "__file__": str(path),
            "__loader__": None,
            "__package__": "",
            "__spec__": None,
        }
    )
    previous = sys.dont_write_bytecode
    sys.dont_write_bytecode = True
    try:
        # Compile and execute the bytes read from the verified descriptor. A
        # path-based loader would reopen the file (and may consult bytecode),
        # creating a verify/execute race before Git admission.
        exec(compile(raw, str(path), "exec", dont_inherit=True), module.__dict__)
    except Exception as exc:
        fail(
            "VERIFIER_MODULE_UNAVAILABLE",
            "verifier-bootstrap",
            {"module": str(path), "loadable": True},
            {"error": str(exc)[:MAX_ERROR_BYTES]},
        )
    finally:
        sys.dont_write_bytecode = previous
    return module


acquire = load_local_module(
    "llp0151_r4_acquire_helpers",
    ROOT / "acquire.py",
    ACQUIRE_PROGRAM_SIZE,
    ACQUIRE_PROGRAM_SHA256,
)
capture = load_local_module(
    "llp0151_r4_capture_helpers",
    ROOT / "capture_toolchain.py",
    CAPTURE_PROGRAM_SIZE,
    CAPTURE_PROGRAM_SHA256,
)


def utc_now() -> str:
    return (
        datetime.now(timezone.utc)
        .isoformat(timespec="microseconds")
        .replace("+00:00", "Z")
    )


def canonical_bytes(value: Any) -> bytes:
    return (
        json.dumps(value, ensure_ascii=False, separators=(",", ":"), sort_keys=True)
        + "\n"
    ).encode("utf-8")


def sha256_bytes(value: bytes) -> str:
    return hashlib.sha256(value).hexdigest()


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    try:
        with path.open("rb") as source:
            while block := source.read(READ_CHUNK):
                digest.update(block)
    except OSError as exc:
        fail(
            "INPUT_READ_FAILED",
            "input-verification",
            {"path": str(path), "readable": True},
            {"error": str(exc)[:MAX_ERROR_BYTES]},
        )
    return digest.hexdigest()


def authority_identity(expose_commit: str) -> dict[str, Any]:
    """Return the exact standing-authority profile for one Expose source."""

    require(
        re.fullmatch(r"[0-9a-f]{40}", expose_commit) is not None,
        "LLP0151_SOURCE_COMMIT_INVALID",
        "authority-identity",
        {"Expose": {"commit": "lowercase Git object ID"}},
        {"Expose": {"commit": expose_commit}},
    )
    # @ref LLP 0151#routine-successor-transaction-binding — LLP 0150's
    # consumed execution slot is historical input, never operative authority.
    return {
        "format": AUTHORITY_FORMAT,
        "governing_decision": {
            "git_blob": GOVERNING_DECISION_BLOB,
            "path": GOVERNING_DECISION.as_posix(),
            "sha256": GOVERNING_DECISION_SHA256,
            "size": GOVERNING_DECISION_SIZE,
        },
        "historical_baseline": {
            "execution_slot_consumed": True,
            "historical_input_only": True,
            "llp_0150": {
                "acceptance_record": {
                    "git_blob": LLP0150_ACCEPTANCE_RECORD_BLOB,
                    "path": LLP0150_ACCEPTANCE_RECORD.as_posix(),
                    "sha256": LLP0150_ACCEPTANCE_RECORD_SHA256,
                    "size": LLP0150_ACCEPTANCE_RECORD_SIZE,
                },
                "accepted_plan": {
                    "git_blob": LLP0150_PLAN_BLOB,
                    "path": LLP0150_PLAN.as_posix(),
                    "sha256": LLP0150_PLAN_SHA256,
                    "size": LLP0150_PLAN_SIZE,
                },
                "append_only_ledger": {
                    "git_blob": LLP0150_APPEND_ONLY_LEDGER_BLOB,
                    "origin_path": LLP0150_APPEND_ONLY_LEDGER.as_posix(),
                    "sha256": LLP0150_APPEND_ONLY_LEDGER_SHA256,
                    "size": LLP0150_APPEND_ONLY_LEDGER_SIZE,
                },
                "terminal_emergency_artifact": {
                    "git_blob": LLP0150_TERMINAL_EMERGENCY_BLOB,
                    "path": LLP0150_TERMINAL_EMERGENCY.as_posix(),
                    "sha256": LLP0150_TERMINAL_EMERGENCY_SHA256,
                    "size": LLP0150_TERMINAL_EMERGENCY_SIZE,
                },
                "terminal_packet_manifest": {
                    "git_blob": LLP0150_TERMINAL_PACKET_MANIFEST_BLOB,
                    "path": LLP0150_TERMINAL_PACKET_MANIFEST.as_posix(),
                    "sha256": LLP0150_TERMINAL_PACKET_MANIFEST_SHA256,
                    "size": LLP0150_TERMINAL_PACKET_MANIFEST_SIZE,
                },
            },
            "terminal_outcome": "Reproducible blocker",
        },
        "profile": EXECUTION_PROFILE,
        "source": {"Expose": {"commit": expose_commit}},
    }


def validate_authority_identity(
    value: Any, *, expected_expose_commit: str, phase: str
) -> dict[str, Any]:
    # @ref LLP 0151#routine-successor-transaction-binding — the Decision,
    # reviewed profile, consumed predecessor, and actual source form one
    # closed authority object at every evidence boundary.
    expected = authority_identity(expected_expose_commit)
    require(
        value == expected,
        "LLP0151_AUTHORITY_IDENTITY_INVALID",
        phase,
        expected,
        {"authority": value},
    )
    return expected


def _regular_open_flags() -> int:
    return (
        os.O_RDONLY
        | getattr(os, "O_CLOEXEC", 0)
        | getattr(os, "O_NOFOLLOW", 0)
        | getattr(os, "O_NONBLOCK", 0)
    )


def _regular_identity_tuple(metadata: os.stat_result) -> tuple[int, ...]:
    return (
        metadata.st_dev,
        metadata.st_ino,
        metadata.st_mode,
        metadata.st_nlink,
        metadata.st_uid,
        metadata.st_gid,
        metadata.st_size,
        metadata.st_mtime_ns,
        metadata.st_ctime_ns,
    )


def _require_regular_locator(
    path: Path,
    metadata: os.stat_result,
    label: str,
) -> None:
    try:
        current = path.lstat()
    except OSError as exc:
        fail(
            "INPUT_LOCATOR_CHANGED",
            "input-verification",
            {"label": label, "same_regular_inode": True},
            {"path": str(path), "error": str(exc)[:MAX_ERROR_BYTES]},
        )
    require(
        stat.S_ISREG(current.st_mode)
        and _regular_identity_tuple(current)
        == _regular_identity_tuple(metadata),
        "INPUT_LOCATOR_CHANGED",
        "input-verification",
        {"label": label, "same_regular_inode": True},
        {
            "path": str(path),
            "expected_device": metadata.st_dev,
            "expected_inode": metadata.st_ino,
            "observed_device": current.st_dev,
            "observed_inode": current.st_ino,
        },
    )


def regular_file_metadata(
    path: Path,
    label: str,
) -> os.stat_result:
    """Open a locator without FIFO blocking and return its fd identity."""

    try:
        descriptor = os.open(path, _regular_open_flags())
    except OSError as exc:
        fail(
            "INPUT_READ_FAILED",
            "input-verification",
            {"label": label, "regular_non_symlink": True},
            {"path": str(path), "error": str(exc)[:MAX_ERROR_BYTES]},
        )
    try:
        metadata = os.fstat(descriptor)
        require(
            stat.S_ISREG(metadata.st_mode),
            "INPUT_NOT_REGULAR",
            "input-verification",
            {"label": label, "regular_non_symlink": True},
            {"path": str(path), "mode": stat.S_IFMT(metadata.st_mode)},
        )
        _require_regular_locator(path, metadata, label)
        return metadata
    finally:
        os.close(descriptor)


def read_regular_with_metadata(
    path: Path,
    maximum: int,
    label: str,
) -> tuple[bytes, os.stat_result]:
    """Hash/read bytes and metadata from one nonblocking, no-follow fd."""

    try:
        descriptor = os.open(path, _regular_open_flags())
    except OSError as exc:
        fail(
            "INPUT_READ_FAILED",
            "input-verification",
            {"label": label, "regular_non_symlink": True},
            {"path": str(path), "error": str(exc)[:MAX_ERROR_BYTES]},
        )
    try:
        before = os.fstat(descriptor)
        require(
            stat.S_ISREG(before.st_mode)
            and before.st_nlink > 0,
            "INPUT_NOT_REGULAR",
            "input-verification",
            {"label": label, "regular_non_symlink": True},
            {"path": str(path), "mode": stat.S_IFMT(before.st_mode)},
        )
        _require_regular_locator(path, before, label)
        require(
            before.st_size <= maximum,
            "INPUT_OVERSIZED",
            "input-verification",
            {"label": label, "maximum": maximum},
            {"bytes": before.st_size},
        )
        chunks: list[bytes] = []
        total = 0
        while block := os.read(descriptor, min(READ_CHUNK, maximum + 1 - total)):
            chunks.append(block)
            total += len(block)
            if total > maximum:
                break
        after = os.fstat(descriptor)
        _require_regular_locator(path, after, label)
    finally:
        os.close(descriptor)
    stable = _regular_identity_tuple(before) == _regular_identity_tuple(after)
    raw = b"".join(chunks)
    require(
        stable and len(raw) == before.st_size and len(raw) <= maximum,
        "INPUT_CHANGED_DURING_READ",
        "input-verification",
        {"label": label, "stable": True},
        {"path": str(path), "stable": stable, "bytes": len(raw)},
    )
    # @ref LLP 0151#routine-successor-transaction-binding — evidence for a
    # package or policy locator must bind the bytes, inode metadata, and final
    # pathname to one descriptor; a FIFO or replacement cannot suppress or
    # split the durable record.
    return raw, after


def read_regular(path: Path, maximum: int, label: str) -> bytes:
    return read_regular_with_metadata(path, maximum, label)[0]


def _directory_identity_tuple(metadata: os.stat_result) -> tuple[int, ...]:
    return (
        metadata.st_dev,
        metadata.st_ino,
        metadata.st_mode,
        metadata.st_nlink,
        metadata.st_uid,
        metadata.st_gid,
        metadata.st_size,
        metadata.st_mtime_ns,
        metadata.st_ctime_ns,
    )


def read_directory_with_metadata(
    path: Path,
    label: str,
) -> tuple[list[str], os.stat_result]:
    """Read one directory entry set from the same fd as its identity."""

    flags = (
        os.O_RDONLY
        | getattr(os, "O_CLOEXEC", 0)
        | getattr(os, "O_DIRECTORY", 0)
        | getattr(os, "O_NOFOLLOW", 0)
        | getattr(os, "O_NONBLOCK", 0)
    )
    try:
        descriptor = os.open(path, flags)
    except OSError as exc:
        fail(
            "INPUT_DIRECTORY_READ_FAILED",
            "input-verification",
            {"label": label, "directory_non_symlink": True},
            {"path": str(path), "error": str(exc)[:MAX_ERROR_BYTES]},
        )
    try:
        before = os.fstat(descriptor)
        require(
            stat.S_ISDIR(before.st_mode),
            "INPUT_NOT_DIRECTORY",
            "input-verification",
            {"label": label, "directory_non_symlink": True},
            {"path": str(path), "mode": stat.S_IFMT(before.st_mode)},
        )
        try:
            listed_before = path.lstat()
            entries = sorted(os.listdir(descriptor))
            after = os.fstat(descriptor)
            listed_after = path.lstat()
        except OSError as exc:
            fail(
                "INPUT_DIRECTORY_CHANGED",
                "input-verification",
                {"label": label, "stable_locator_and_entries": True},
                {"path": str(path), "error": str(exc)[:MAX_ERROR_BYTES]},
            )
        stable = (
            _directory_identity_tuple(before)
            == _directory_identity_tuple(after)
            == _directory_identity_tuple(listed_before)
            == _directory_identity_tuple(listed_after)
            and stat.S_ISDIR(listed_before.st_mode)
            and stat.S_ISDIR(listed_after.st_mode)
        )
        require(
            stable,
            "INPUT_DIRECTORY_CHANGED",
            "input-verification",
            {"label": label, "stable_locator_and_entries": True},
            {
                "path": str(path),
                "expected_device": before.st_dev,
                "expected_inode": before.st_ino,
                "observed_device": listed_after.st_dev,
                "observed_inode": listed_after.st_ino,
            },
        )
        return entries, after
    finally:
        os.close(descriptor)


def _fs_flags(descriptor: int, *, set_to: int | None = None) -> int:
    value = array.array("I", [0])
    try:
        fcntl.ioctl(descriptor, FS_IOC_GETFLAGS, value, True)
        if set_to is not None:
            value[0] = set_to
            fcntl.ioctl(descriptor, FS_IOC_SETFLAGS, value, True)
            value[0] = 0
            fcntl.ioctl(descriptor, FS_IOC_GETFLAGS, value, True)
    except OSError as exc:
        fail(
            "FILESYSTEM_IMMUTABILITY_UNAVAILABLE",
            "presenter-immutability",
            {"fs_ioc_flags": True},
            {"error": str(exc)[:MAX_ERROR_BYTES]},
        )
    return int(value[0])


def set_filesystem_immutable(
    path: Path,
    *,
    directory: bool,
    enabled: bool,
    expected_identity: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    """Set/read Linux FS_IMMUTABLE on one exact locator and fd identity."""

    flags = _regular_open_flags()
    if directory:
        flags |= getattr(os, "O_DIRECTORY", 0)
    try:
        descriptor = os.open(path, flags)
    except OSError as exc:
        fail(
            "FILESYSTEM_IMMUTABILITY_TARGET_UNAVAILABLE",
            "presenter-immutability",
            {"path": str(path), "directory": directory},
            {"error": str(exc)[:MAX_ERROR_BYTES]},
        )
    try:
        before = os.fstat(descriptor)
        correct_kind = (
            stat.S_ISDIR(before.st_mode)
            if directory
            else stat.S_ISREG(before.st_mode)
        )
        require(
            correct_kind,
            "FILESYSTEM_IMMUTABILITY_TARGET_INVALID",
            "presenter-immutability",
            {"path": str(path), "directory": directory},
            {"mode": stat.S_IFMT(before.st_mode)},
        )
        current_flags = _fs_flags(descriptor)
        desired_flags = (
            current_flags | FS_IMMUTABLE_FL
            if enabled
            else current_flags & ~FS_IMMUTABLE_FL
        )
        observed_flags = _fs_flags(descriptor, set_to=desired_flags)
        after = os.fstat(descriptor)
        listed = path.lstat()
        observed = {
            "device": after.st_dev,
            "flags": observed_flags,
            "gid": after.st_gid,
            "immutable": bool(observed_flags & FS_IMMUTABLE_FL),
            "inode": after.st_ino,
            "kind": "directory" if directory else "regular",
            "mode": stat.S_IMODE(after.st_mode),
            "nlink": after.st_nlink,
            "path": str(path),
            "uid": after.st_uid,
        }
        expected_projection = (
            {
                key: expected_identity.get(key)
                for key in (
                    "device",
                    "gid",
                    "inode",
                    "kind",
                    "mode",
                    "nlink",
                    "path",
                    "uid",
                )
            }
            if expected_identity is not None
            else None
        )
        stable_identity = lambda item: (
            item.st_dev,
            item.st_ino,
            item.st_mode,
            item.st_nlink,
            item.st_uid,
            item.st_gid,
            item.st_size,
        )
        require(
            stable_identity(before)
            == stable_identity(after)
            == stable_identity(listed)
            and observed["immutable"] is enabled
            and (
                expected_projection is None
                or {
                    key: observed[key]
                    for key in expected_projection
                }
                == expected_projection
            ),
            "FILESYSTEM_IMMUTABILITY_ATTESTATION_FAILED",
            "presenter-immutability",
            {
                "path": str(path),
                "immutable": enabled,
                "same_inode": True,
            },
            {
                "identity": observed,
                "expected_identity": expected_projection,
            },
        )
        return observed
    finally:
        os.close(descriptor)


def attest_filesystem_immutable(
    path: Path,
    *,
    directory: bool,
    enabled: bool,
    expected_metadata: os.stat_result | None = None,
) -> dict[str, Any]:
    flags = _regular_open_flags()
    if directory:
        flags |= getattr(os, "O_DIRECTORY", 0)
    try:
        descriptor = os.open(path, flags)
    except OSError as exc:
        fail(
            "FILESYSTEM_IMMUTABILITY_TARGET_UNAVAILABLE",
            "presenter-immutability",
            {"path": str(path), "directory": directory},
            {"error": str(exc)[:MAX_ERROR_BYTES]},
        )
    try:
        metadata = os.fstat(descriptor)
        listed = path.lstat()
        fs_flags = _fs_flags(descriptor)
        expected_kind = stat.S_ISDIR if directory else stat.S_ISREG
        observed = {
            "device": metadata.st_dev,
            "flags": fs_flags,
            "gid": metadata.st_gid,
            "immutable": bool(fs_flags & FS_IMMUTABLE_FL),
            "inode": metadata.st_ino,
            "kind": "directory" if directory else "regular",
            "mode": stat.S_IMODE(metadata.st_mode),
            "nlink": metadata.st_nlink,
            "path": str(path),
            "uid": metadata.st_uid,
        }
        require(
            expected_kind(metadata.st_mode)
            and _regular_identity_tuple(metadata)
            == _regular_identity_tuple(listed)
            and (
                expected_metadata is None
                or _regular_identity_tuple(metadata)
                == _regular_identity_tuple(expected_metadata)
            )
            and observed["immutable"] is enabled,
            "FILESYSTEM_IMMUTABILITY_ATTESTATION_FAILED",
            "presenter-immutability",
            {
                "path": str(path),
                "immutable": enabled,
                "same_inode": True,
            },
            {"identity": observed},
        )
        return observed
    finally:
        os.close(descriptor)


def seal_presenter_paths(
    targets: Sequence[tuple[Path, bool]],
    *,
    label: str,
) -> dict[str, Any]:
    records: list[dict[str, Any]] = []
    try:
        for path, directory in targets:
            records.append(
                set_filesystem_immutable(
                    path,
                    directory=directory,
                    enabled=True,
                )
            )
    except BaseException as seal_error:
        rollback_failures: list[dict[str, Any]] = []
        for record in reversed(records):
            try:
                set_filesystem_immutable(
                    Path(record["path"]),
                    directory=record["kind"] == "directory",
                    enabled=False,
                    expected_identity=record,
                )
            except BaseException as rollback_error:
                rollback_failures.append(
                    {
                        "path": record.get("path"),
                        "failure": normalize_failure(rollback_error),
                    }
                )
        if rollback_failures:
            fail(
                "PRESENTER_PARTIAL_SEAL_ROLLBACK_FAILED",
                "presenter-immutability",
                {"rollback_complete": True},
                {
                    "seal_failure": normalize_failure(seal_error),
                    "rollback_failures": rollback_failures,
                },
            )
        raise
    identities = [(item["device"], item["inode"]) for item in records]
    require(
        len(records) == len(targets)
        and len(set(identities)) == len(identities),
        "PRESENTER_SEAL_INODE_UNION_INVALID",
        "presenter-immutability",
        {"unique_targets": len(targets)},
        {"targets": len(targets), "unique_inodes": len(set(identities))},
    )
    return {
        "format": "expose-developer-presenter-immutable-seal-v2",
        "label": label,
        "records": records,
        "status": "SEALED",
    }


def reattest_presenter_seal(
    seal: Mapping[str, Any],
) -> dict[str, Any]:
    """Read back every exact immutable inode in one admitted seal."""

    raw_records = seal.get("records")
    require(
        seal.get("format") == "expose-developer-presenter-immutable-seal-v2"
        and seal.get("status") == "SEALED"
        and isinstance(seal.get("label"), str)
        and isinstance(raw_records, list)
        and bool(raw_records),
        "PRESENTER_SEAL_INPUT_INVALID",
        "presenter-immutability",
        {"sealed_records": True},
        {"seal": seal},
    )
    records: list[dict[str, Any]] = []
    for expected in raw_records:
        require(
            isinstance(expected, dict)
            and isinstance(expected.get("path"), str)
            and expected.get("kind") in {"directory", "regular"},
            "PRESENTER_SEAL_INPUT_INVALID",
            "presenter-immutability",
            {"record": "canonical"},
            {"record": expected},
        )
        observed = attest_filesystem_immutable(
            Path(expected["path"]),
            directory=expected["kind"] == "directory",
            enabled=True,
        )
        require(
            observed == expected,
            "PRESENTER_SEAL_IDENTITY_CHANGED",
            "presenter-immutability",
            {"record": expected},
            {"record": observed},
        )
        records.append(observed)
    # @ref LLP 0151#routine-successor-transaction-binding — immutable flags
    # are a live admission fact, so each phase re-reads the same inode union.
    return {
        "format": seal["format"],
        "label": seal["label"],
        "records": records,
        "status": "SEALED",
    }


def reattest_presenter_seals(
    seals: Sequence[Mapping[str, Any]],
    *,
    phase: str,
) -> dict[str, Any]:
    require(
        len(seals) == 2
        and [seal.get("label") for seal in seals]
        == ["presenter-controllers", "presenter-packages-and-policy"],
        "PRESENTER_SEAL_SET_INVALID",
        "presenter-immutability",
        {
            "labels": [
                "presenter-controllers",
                "presenter-packages-and-policy",
            ]
        },
        {"labels": [seal.get("label") for seal in seals]},
    )
    return {
        "format": "expose-developer-presenter-seal-set-v2",
        "phase": phase,
        "seals": [reattest_presenter_seal(seal) for seal in seals],
        "status": "SEALED",
    }


def unseal_presenter_paths(
    seals: Sequence[Mapping[str, Any]],
) -> dict[str, Any]:
    records: list[dict[str, Any]] = []
    for seal in reversed(tuple(seals)):
        raw_records = seal.get("records")
        require(
            seal.get("format")
            == "expose-developer-presenter-immutable-seal-v2"
            and seal.get("status") == "SEALED"
            and isinstance(raw_records, list),
            "PRESENTER_UNSEAL_INPUT_INVALID",
            "teardown",
            {"sealed_records": True},
            {"seal": seal},
        )
        for expected in reversed(raw_records):
            require(
                isinstance(expected, dict)
                and isinstance(expected.get("path"), str)
                and expected.get("kind") in {"directory", "regular"},
                "PRESENTER_UNSEAL_INPUT_INVALID",
                "teardown",
                {"record": "canonical"},
                {"record": expected},
            )
            records.append(
                set_filesystem_immutable(
                    Path(expected["path"]),
                    directory=expected["kind"] == "directory",
                    enabled=False,
                    expected_identity=expected,
                )
            )
    return {
        "format": "expose-developer-presenter-immutable-unseal-v2",
        "records": records,
        "status": "UNSEALED",
    }


def parse_json(raw: bytes, label: str) -> Any:
    def unique(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
        result: dict[str, Any] = {}
        for key, value in pairs:
            require(
                key not in result,
                "JSON_DUPLICATE_KEY",
                "input-verification",
                {"label": label, "unique_keys": True},
                {"duplicate": key},
            )
            result[key] = value
        return result

    try:
        value = json.loads(
            raw,
            object_pairs_hook=unique,
            parse_constant=lambda item: fail(
                "JSON_NONFINITE",
                "input-verification",
                {"label": label, "finite": True},
                {"value": item},
            ),
        )
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        fail(
            "JSON_INVALID",
            "input-verification",
            {"label": label, "canonical_json": True},
            {"error": str(exc)[:MAX_ERROR_BYTES]},
        )
    require(
        canonical_bytes(value) == raw,
        "JSON_NONCANONICAL",
        "input-verification",
        {"label": label, "canonical_json": True},
        {"canonical_json": False},
    )
    return value


def verify_identity(
    path: Path, expected_size: int, expected_sha256: str, label: str
) -> bytes:
    raw = read_regular(path, MAX_INPUT_BYTES, label)
    observed = {"bytes": len(raw), "sha256": sha256_bytes(raw)}
    expected = {"bytes": expected_size, "sha256": expected_sha256}
    require(
        observed == expected,
        "INPUT_IDENTITY_MISMATCH",
        "input-verification",
        {"label": label, **expected},
        {"label": label, **observed},
    )
    return raw


def canonical_root(path: Path, label: str, *, existing: bool) -> Path:
    require(
        path.is_absolute() and Path(os.path.normpath(str(path))) == path,
        "PATH_NOT_CANONICAL",
        "path-admission",
        {"label": label, "absolute_normalized": True},
        {"path": str(path)},
    )
    try:
        resolved = path.resolve(strict=existing)
    except OSError as exc:
        fail(
            "PATH_UNAVAILABLE",
            "path-admission",
            {"label": label, "existing": existing},
            {"path": str(path), "error": str(exc)[:MAX_ERROR_BYTES]},
        )
    if existing:
        require(
            resolved == path and path.is_dir() and not path.is_symlink(),
            "PATH_ALIAS_REJECTED",
            "path-admission",
            {"label": label, "canonical_directory": True},
            {"path": str(path), "resolved": str(resolved)},
        )
    return resolved


def admit_nonoverlap(roots: Mapping[str, Path]) -> None:
    items = sorted(roots.items())
    for index, (name, path) in enumerate(items):
        for other_name, other_path in items[:index]:
            require(
                not acquire.paths_overlap(path, other_path),
                "ROOT_OVERLAP",
                "path-admission",
                {"overlap": False},
                {
                    "first": {"name": name, "path": str(path)},
                    "second": {"name": other_name, "path": str(other_path)},
                },
            )


def reject_injection_environment(environment: Mapping[str, str]) -> None:
    try:
        acquire.reject_injection_environment(environment)
    except Exception as exc:
        fail(
            "AMBIENT_BUILD_INJECTION",
            "environment-admission",
            {"rejected_names": []},
            {"detail": str(exc)[:MAX_ERROR_BYTES]},
        )


def verify_git_blob(
    repository: Any,
    blob: str,
    size: int,
    digest: str,
    label: str,
) -> bytes:
    try:
        raw = repository.command("cat-file", "blob", blob, maximum=MAX_INPUT_BYTES)
    except Exception as exc:
        fail(
            "AUTHORITY_BLOB_MISSING",
            "authority-verification",
            {"label": label, "git_blob": blob},
            {"error": str(exc)[:MAX_ERROR_BYTES]},
        )
    observed = {
        "bytes": len(raw),
        "git_blob": acquire.git_blob_sha1(raw),
        "sha256": sha256_bytes(raw),
    }
    expected = {"bytes": size, "git_blob": blob, "sha256": digest}
    require(
        observed == expected,
        "AUTHORITY_BLOB_MISMATCH",
        "authority-verification",
        {"label": label, **expected},
        {"label": label, **observed},
    )
    return raw


def verify_committed_path_identity(
    repository: Any,
    path: Path,
    *,
    blob: str,
    size: int,
    sha256: str,
    label: str,
) -> bytes:
    """Bind one reviewed blob to the exact committed worktree path."""

    committed = verify_git_blob(repository, blob, size, sha256, label)
    worktree = verify_identity(
        repository.root / path,
        size,
        sha256,
        f"{label} worktree path",
    )
    observed_blob = repository.blob_id(path.as_posix())
    require(
        worktree == committed and observed_blob == blob,
        "AUTHORITY_PATH_BINDING_MISMATCH",
        "authority-verification",
        {"git_blob": blob, "path": path.as_posix(), "sha256": sha256},
        {
            "git_blob": observed_blob,
            "path": path.as_posix(),
            "sha256": sha256_bytes(worktree),
        },
    )
    return worktree


def verify_authority(
    repository: Any, *, expected_expose_commit: str
) -> dict[str, Any]:
    require(
        repository.commit == expected_expose_commit,
        "LLP0151_SOURCE_COMMIT_MISMATCH",
        "authority-verification",
        {"Expose": {"commit": expected_expose_commit}},
        {"Expose": {"commit": repository.commit}},
    )
    decision = verify_committed_path_identity(
        repository,
        GOVERNING_DECISION,
        blob=GOVERNING_DECISION_BLOB,
        size=GOVERNING_DECISION_SIZE,
        sha256=GOVERNING_DECISION_SHA256,
        label="operative Active LLP 0151 Decision",
    )
    require(
        b"**Status:** Active" in decision
        and b"## Routine successor transaction binding" in decision
        and b"Standing authority does not reopen" in decision,
        "GOVERNING_DECISION_MARKERS_MISSING",
        "authority-verification",
        {"status": "Active", "routine_successor_binding": True},
        {"markers": False},
    )
    plan = verify_committed_path_identity(
        repository,
        LLP0150_PLAN,
        blob=LLP0150_PLAN_BLOB,
        size=LLP0150_PLAN_SIZE,
        sha256=LLP0150_PLAN_SHA256,
        label="historical consumed Accepted LLP 0150",
    )
    require(
        b"**Status:** Accepted" in plan
        and b"DeveloperPixelProof" in plan
        and b"llp_0143_credited_admission=false" in plan,
        "ACCEPTED_PLAN_MARKERS_MISSING",
        "authority-verification",
        {"status": "Accepted", "noncredit_markers": True},
        {"markers": False},
    )
    verify_git_blob(
        repository,
        LLP0150_PREACCEPTANCE_PLAN_BLOB,
        LLP0150_PREACCEPTANCE_PLAN_SIZE,
        LLP0150_PREACCEPTANCE_PLAN_SHA256,
        "pre-acceptance LLP 0150",
    )
    verify_git_blob(
        repository,
        LLP0147_PLAN_BLOB,
        LLP0147_PLAN_SIZE,
        LLP0147_PLAN_SHA256,
        "inherited accepted LLP 0147 baseline",
    )
    verify_git_blob(
        repository,
        LLP0147_ACCEPTANCE_RECORD_BLOB,
        LLP0147_ACCEPTANCE_RECORD_SIZE,
        LLP0147_ACCEPTANCE_RECORD_SHA256,
        "inherited LLP 0147 acceptance record",
    )
    # @ref LLP 0150#predecessor-disposition — every predecessor remains
    # historical input only, with its exact terminal authority locally present.
    verify_git_blob(
        repository,
        LLP0148_PLAN_BLOB,
        LLP0148_PLAN_SIZE,
        LLP0148_PLAN_SHA256,
        "historical accepted LLP 0148 baseline",
    )
    verify_git_blob(
        repository,
        LLP0148_ACCEPTANCE_RECORD_BLOB,
        LLP0148_ACCEPTANCE_RECORD_SIZE,
        LLP0148_ACCEPTANCE_RECORD_SHA256,
        "historical LLP 0148 acceptance record",
    )
    verify_git_blob(
        repository,
        LLP0149_PLAN_BLOB,
        LLP0149_PLAN_SIZE,
        LLP0149_PLAN_SHA256,
        "historical accepted LLP 0149 baseline",
    )
    verify_git_blob(
        repository,
        LLP0149_ACCEPTANCE_RECORD_BLOB,
        LLP0149_ACCEPTANCE_RECORD_SIZE,
        LLP0149_ACCEPTANCE_RECORD_SHA256,
        "historical LLP 0149 acceptance record",
    )
    verify_git_blob(
        repository,
        V5_ACCEPTANCE_BLOB,
        V5_ACCEPTANCE_SIZE,
        V5_ACCEPTANCE_SHA256,
        "LLP 0143 V5 acceptance input",
    )
    current_record = verify_committed_path_identity(
        repository,
        LLP0150_ACCEPTANCE_RECORD,
        blob=LLP0150_ACCEPTANCE_RECORD_BLOB,
        size=LLP0150_ACCEPTANCE_RECORD_SIZE,
        sha256=LLP0150_ACCEPTANCE_RECORD_SHA256,
        label="historical LLP 0150 acceptance record",
    )
    text = current_record.decode("utf-8")
    missing = [
        marker
        for marker in LLP0150_ACCEPTANCE_RECORD_REQUIRED_MARKERS
        if marker not in text
    ]
    require(
        not missing,
        "ACCEPTANCE_RECORD_MARKER_MISSING",
        "authority-verification",
        {"missing": []},
        {"missing": missing},
    )
    terminal_emergency = verify_committed_path_identity(
        repository,
        LLP0150_TERMINAL_EMERGENCY,
        blob=LLP0150_TERMINAL_EMERGENCY_BLOB,
        size=LLP0150_TERMINAL_EMERGENCY_SIZE,
        sha256=LLP0150_TERMINAL_EMERGENCY_SHA256,
        label="historical LLP 0150 terminal emergency artifact",
    )
    emergency_value = parse_json(
        terminal_emergency, "historical LLP 0150 terminal emergency artifact"
    )
    require(
        isinstance(emergency_value, dict)
        and emergency_value.get("format")
        == "exact-developer-pixel-proof-emergency-failure-v1"
        and emergency_value.get("evidence_class") == EVIDENCE_CLASS
        and emergency_value.get("outcome_claimed") is False
        and emergency_value.get("transaction_finalized") is False,
        "HISTORICAL_TERMINAL_EMERGENCY_INVALID",
        "authority-verification",
        {
            "format": "exact-developer-pixel-proof-emergency-failure-v1",
            "outcome_claimed": False,
            "transaction_finalized": False,
        },
        {"artifact": emergency_value},
    )
    terminal_manifest = verify_committed_path_identity(
        repository,
        LLP0150_TERMINAL_PACKET_MANIFEST,
        blob=LLP0150_TERMINAL_PACKET_MANIFEST_BLOB,
        size=LLP0150_TERMINAL_PACKET_MANIFEST_SIZE,
        sha256=LLP0150_TERMINAL_PACKET_MANIFEST_SHA256,
        label="historical LLP 0150 terminal packet manifest",
    )
    emergency_manifest_line = (
        f"{LLP0150_TERMINAL_EMERGENCY_SHA256}  "
        "evidence.emergency-failure.v1.json\n"
    ).encode("ascii")
    require(
        terminal_manifest.count(emergency_manifest_line) == 1,
        "HISTORICAL_TERMINAL_PACKET_BINDING_INVALID",
        "authority-verification",
        {"emergency_manifest_line": emergency_manifest_line.decode().rstrip()},
        {"matching_lines": terminal_manifest.count(emergency_manifest_line)},
    )
    # The gate guide is a living successor ledger. Verify the terminal LLP
    # 0150 blob itself rather than falsely requiring its old bytes at HEAD.
    historical_ledger = verify_git_blob(
        repository,
        LLP0150_APPEND_ONLY_LEDGER_BLOB,
        LLP0150_APPEND_ONLY_LEDGER_SIZE,
        LLP0150_APPEND_ONLY_LEDGER_SHA256,
        "historical LLP 0150 append-only ledger",
    )
    require(
        b"### LLP 0150 append-only person-hour ledger" in historical_ledger
        and b"| 0.42 | 2.94 | 3.06 |" in historical_ledger
        and b"### LLP 0150 terminal disposition \xe2\x80\x94 Reproducible blocker"
        in historical_ledger
        and b"consumes LLP 0150's slot at 2.94 additive person-hours"
        in historical_ledger,
        "HISTORICAL_LLP0150_LEDGER_INVALID",
        "authority-verification",
        {
            "append_only_ledger": True,
            "charged_additive_person_hours": "2.94",
            "terminal_outcome": "Reproducible blocker",
        },
        {"markers": False},
    )
    return authority_identity(expected_expose_commit)


def admit_sources(
    expose_root: Path,
    exact_root: Path,
    git: Path,
    expected_expose_commit: str,
) -> tuple[Any, Any]:
    try:
        git = acquire.canonical_existing_file(git, "Git executable", executable=True)
        expose = acquire.GitRepository(git, expose_root, "Expose")
        expose.admit(expected_commit=expected_expose_commit)
        exact = acquire.GitRepository(git, exact_root, "Exact")
        exact.admit(
            expected_commit=acquire.EXACT_COMMIT,
            expected_tree=acquire.EXACT_TREE,
            allowed_gitlinks={"vendor/ibex"},
        )
        exact_lock = read_regular(
            exact_root / "Cargo.lock", acquire.MAX_LOCK_BYTES, "Exact Cargo.lock"
        )
        acquire.require(
            sha256_bytes(exact_lock) == acquire.EXACT_LOCK_SHA256,
            "Exact Cargo.lock identity differs",
        )
        acquire.require(
            exact.text("rev-parse", "HEAD:vendor/taffy") == acquire.TAFFY_TREE,
            "Exact Taffy tree differs",
        )
    except RunnerError:
        raise
    except Exception as exc:
        fail(
            "SOURCE_ADMISSION_FAILED",
            "source-admission",
            {
                "Expose": {"commit": expected_expose_commit, "pristine": True},
                "Exact": {
                    "commit": acquire.EXACT_COMMIT,
                    "tree": acquire.EXACT_TREE,
                    "pristine": True,
                },
            },
            {"error": str(exc)[:MAX_ERROR_BYTES]},
        )
    return expose, exact


def admit_validation_expose_source(
    expose_root: Path,
    git: Path,
    expected_expose_commit: str,
) -> Any:
    """Read-only admission for independent returned-evidence validation."""

    root = canonical_root(expose_root, "Expose", existing=True)
    try:
        git = acquire.canonical_existing_file(
            git, "Git executable", executable=True
        )
        expose = acquire.GitRepository(git, root, "Expose")
        expose.admit(expected_commit=expected_expose_commit)
    except RunnerError:
        raise
    except Exception as exc:
        fail(
            "SOURCE_ADMISSION_FAILED",
            "source-admission",
            {
                "Expose": {
                    "commit": expected_expose_commit,
                    "pristine": True,
                }
            },
            {"error": str(exc)[:MAX_ERROR_BYTES]},
        )
    return expose


def verify_ordering_proof_sources(exact: Any) -> dict[str, dict[str, Any]]:
    """Dual-attest every reviewed Exact object in the property-order proof."""

    # @ref LLP 0150#fixed-inputs — the Rust ordering proof is an eight-object
    # union; whole-repository admission does not replace each object binding.
    attested: dict[str, dict[str, Any]] = {}
    for relative, identity in ORDERING_PROOF_IDENTITIES.items():
        expected = dict(identity)
        blob = verify_git_blob(
            exact,
            str(expected["git_blob"]),
            int(expected["size"]),
            str(expected["sha256"]),
            f"Exact ordering proof {relative}",
        )
        worktree = verify_identity(
            exact.root / relative,
            int(expected["size"]),
            str(expected["sha256"]),
            f"Exact ordering proof worktree {relative}",
        )
        observed_blob = exact.blob_id(relative)
        require(
            blob == worktree and observed_blob == expected["git_blob"],
            "ORDERING_PROOF_PATH_BINDING_MISMATCH",
            "ordering-proof-verification",
            {"path": relative, **expected, "blob_equals_worktree": True},
            {
                "path": relative,
                "git_blob": observed_blob,
                "blob_equals_worktree": blob == worktree,
            },
        )
        attested[relative] = expected
    require(
        list(attested) == list(ORDERING_PROOF_IDENTITIES),
        "ORDERING_PROOF_SET_INVALID",
        "ordering-proof-verification",
        {"paths": list(ORDERING_PROOF_IDENTITIES)},
        {"paths": list(attested)},
    )
    return attested


def load_fixed_inputs(
    expose: Any,
) -> tuple[dict[str, Any], dict[str, Any], dict[str, Any]]:
    raw: dict[str, bytes] = {}
    for relative, (size, digest) in INPUT_FILE_IDENTITIES.items():
        raw[relative] = verify_identity(
            expose.root / INPUT_ROOT / relative,
            size,
            digest,
            f"fixed input {relative}",
        )
    input_lock = parse_json(raw["input.lock"], "input.lock")
    graph = parse_json(raw["resolved-graph.v1.json"], "resolved graph")
    lock_identity = {
        **INTEGRATION_LOCK_IDENTITY,
        "git_blob": expose.blob_id((INPUT_ROOT / "Cargo.lock").as_posix()),
    }
    require(
        lock_identity == INTEGRATION_LOCK_IDENTITY,
        "INTEGRATION_LOCK_AUTHORITY_INVALID",
        "input-verification",
        INTEGRATION_LOCK_IDENTITY,
        lock_identity,
    )
    require(
        isinstance(input_lock, dict)
        and input_lock.get("format") == acquire.FORMAT_INPUT
        and input_lock.get("status") == acquire.STATUS_AWAITING_OWNER,
        "INPUT_LOCK_SCHEMA_MISMATCH",
        "input-verification",
        {
            "format": acquire.FORMAT_INPUT,
            "status": acquire.STATUS_AWAITING_OWNER,
        },
        {
            "format": input_lock.get("format"),
            "status": input_lock.get("status"),
        },
    )
    selection = graph.get("target_selection") if isinstance(graph, dict) else None
    require(
        isinstance(selection, dict)
        and selection.get("identity_sha256") == TARGET_SELECTION_IDENTITY
        and selection.get("cargo_arguments")
        == [
            "build",
            "--locked",
            "--offline",
            "--manifest-path",
            "<INTEGRATION>/Cargo.toml",
            "--package",
            "expose-exact-native-host-integration",
            "--bin",
            "expose-exact-native-host-gate",
        ]
        and selection.get("profile") == "dev"
        and selection.get("selectors", {}).get("tests") is False,
        "TARGET_SELECTION_MISMATCH",
        "input-verification",
        {"identity_sha256": TARGET_SELECTION_IDENTITY},
        {"target_selection": selection},
    )
    graph_nodes = graph.get("nodes") if isinstance(graph, dict) else None
    serde_nodes = [
        node
        for node in graph_nodes or []
        if isinstance(node, dict)
        and node.get("id") == RESOLVED_GRAPH_SERDE_JSON_NODE_ID
    ]
    require(
        len(serde_nodes) == 1
        and serde_nodes[0].get("features") == list(SERDE_JSON_FEATURES),
        "RESOLVED_GRAPH_FEATURE_AUTHORITY_INVALID",
        "input-verification",
        {
            "features": list(SERDE_JSON_FEATURES),
            "node_id": RESOLVED_GRAPH_SERDE_JSON_NODE_ID,
        },
        {
            "matching_nodes": len(serde_nodes),
            "features": (
                serde_nodes[0].get("features")
                if len(serde_nodes) == 1
                else None
            ),
        },
    )
    return input_lock, graph, dict(INTEGRATION_LOCK_IDENTITY)


def verify_dependency_manifests(input_lock: Mapping[str, Any], expose: Any, exact: Any) -> None:
    records = input_lock.get("dependency_manifests")
    require(
        isinstance(records, list) and records,
        "DEPENDENCY_MANIFEST_SET_INVALID",
        "dependency-manifest-verification",
        {"nonempty": True},
        {"records": type(records).__name__},
    )
    identities: list[str] = []
    for record in records:
        require(
            isinstance(record, dict)
            and isinstance(record.get("id"), str)
            and isinstance(record.get("manifest_path"), str)
            and isinstance(record.get("manifest"), dict),
            "DEPENDENCY_MANIFEST_RECORD_INVALID",
            "dependency-manifest-verification",
            {"valid": True},
            {"record": record},
        )
        logical = record["manifest_path"]
        if logical.startswith("<EXPOSE>/"):
            relative = logical.removeprefix("<EXPOSE>/")
            repository = expose
        elif logical.startswith("<EXACT>/"):
            relative = logical.removeprefix("<EXACT>/")
            repository = exact
        elif logical == "<INTEGRATION>/Cargo.toml":
            relative = (INPUT_ROOT / "Cargo.integration.toml.in").as_posix()
            repository = expose
        else:
            fail(
                "DEPENDENCY_MANIFEST_OUTSIDE_ROOT",
                "dependency-manifest-verification",
                {"approved_prefix": True},
                {"manifest_path": logical},
            )
        body = read_regular(
            repository.root / relative,
            acquire.MAX_TEMPLATE_BYTES,
            f"dependency manifest {logical}",
        )
        observed = {
            "git_blob_sha1": repository.blob_id(relative),
            "sha256": sha256_bytes(body),
        }
        if logical == "<INTEGRATION>/Cargo.toml":
            observed["identity_basis"] = "canonical-template"
        require(
            observed == record["manifest"],
            "DEPENDENCY_MANIFEST_MISMATCH",
            "dependency-manifest-verification",
            {"manifest_path": logical, **record["manifest"]},
            {"manifest_path": logical, **observed},
        )
        identities.append(record["id"])
    require(
        identities == sorted(set(identities)),
        "DEPENDENCY_MANIFEST_ORDER_INVALID",
        "dependency-manifest-verification",
        {"sorted_unique": True},
        {"identities": identities},
    )


def verify_cargo_closure(input_lock: Mapping[str, Any], cargo_cas: Path) -> Path:
    binding = input_lock.get("registry_closure")
    require(
        isinstance(binding, dict)
        and binding.get("sha256") == CARGO_CLOSURE_SHA256,
        "CARGO_CLOSURE_BINDING_MISMATCH",
        "cargo-closure-verification",
        {"sha256": CARGO_CLOSURE_SHA256},
        {"binding": binding},
    )
    root = acquire.canonical_existing_dir(
        cargo_cas / "cargo" / "sha256" / CARGO_CLOSURE_SHA256,
        "Cargo closure",
    )
    manifest_raw = verify_identity(
        root / "manifest.v1.json",
        int(binding["byte_size"]),
        CARGO_CLOSURE_SHA256,
        "Cargo closure manifest",
    )
    manifest = parse_json(manifest_raw, "Cargo closure manifest")
    try:
        acquire.verify_registry_closure(root / "vendor", manifest)
    except Exception as exc:
        fail(
            "CARGO_CLOSURE_CONTENT_MISMATCH",
            "cargo-closure-verification",
            {"exact_manifest_match": True},
            {"error": str(exc)[:MAX_ERROR_BYTES]},
        )
    return root


def verify_native_closure(
    input_lock: Mapping[str, Any],
    expose_root: Path,
    native_cas: Path,
    *,
    physical: bool,
) -> dict[str, Any]:
    records = input_lock.get("native_toolchains")
    selected = [
        item
        for item in records or []
        if isinstance(item, dict) and item.get("host_id") == UBUNTU_HOST_ID
    ]
    require(
        len(selected) == 1
        and selected[0].get("target_triple") == UBUNTU_TARGET
        and selected[0].get("closure", {}).get("sha256") == NATIVE_CLOSURE_SHA256,
        "NATIVE_CLOSURE_BINDING_MISMATCH",
        "native-closure-verification",
        {"host_id": UBUNTU_HOST_ID, "sha256": NATIVE_CLOSURE_SHA256},
        {"selected": selected},
    )
    spec = (
        expose_root
        / INPUT_ROOT
        / "native-toolchain-specs"
        / f"{UBUNTU_HOST_ID}.v1.json"
    )
    host = (
        expose_root
        / INPUT_ROOT
        / "native-toolchains"
        / f"{UBUNTU_HOST_ID}.v1.json"
    )
    # The V5 receipt pins the capture specification independently of the host
    # manifest.  Verify it before invoking capture.verify so changed policy
    # cannot weaken physical closure admission.
    # @ref LLP 0147#fixed-inputs — the native verifier's policy bytes are
    # authority, not an ambient implementation detail.
    verify_identity(
        spec,
        UBUNTU_CAPTURE_SPEC_SIZE,
        UBUNTU_CAPTURE_SPEC_SHA256,
        "Ubuntu native capture specification",
    )
    try:
        if physical:
            capture.verify(spec, host, native_cas)
        else:
            capture.validate_capture_artifacts(
                spec, host, native_cas, require_physical_roots=False
            )
    except Exception as exc:
        fail(
            "NATIVE_CLOSURE_CONTENT_MISMATCH",
            "native-closure-verification",
            {"host_id": UBUNTU_HOST_ID, "physical": physical},
            {"error": str(exc)[:MAX_ERROR_BYTES]},
        )
    return selected[0]


def _native_closure_reference(entry: Mapping[str, Any]) -> str:
    return f"{entry['root']}:{entry['path']}"


def _native_closure_absolute_path(
    entry: Mapping[str, Any], roots: Mapping[str, Any]
) -> str:
    root = roots.get(entry.get("root"))
    require(
        isinstance(root, str)
        and Path(root).is_absolute()
        and isinstance(entry.get("path"), str),
        "NATIVE_PRESENTER_ENTRY_INVALID",
        "native-closure-verification",
        {"absolute_root_and_logical_path": True},
        {"entry": entry},
    )
    relative = str(entry["path"])
    path = Path(root) if relative == "." else Path(root) / relative
    return str(path)


def _presenter_record_as_native_entry(
    record: Mapping[str, Any],
    *,
    root: str,
    relative: str,
) -> dict[str, Any]:
    common = {
        "mode": record.get("mode"),
        "path": relative,
        "root": root,
    }
    kind = record.get("kind")
    if kind == "directory":
        return {**common, "type": "directory"}
    if kind == "regular":
        return {
            **common,
            "sha256": record.get("sha256"),
            "size": record.get("size"),
            "type": "regular",
        }
    if kind == "symlink":
        return {
            **common,
            "target": record.get("target"),
            "type": "symlink",
        }
    fail(
        "NATIVE_PRESENTER_ADDITION_TYPE_INVALID",
        "native-closure-verification",
        {"kind": ["directory", "regular", "symlink"]},
        {"kind": kind, "path": record.get("path")},
    )


def _native_root_reference_for_path(
    path: str, roots: Mapping[str, Any]
) -> tuple[str, str] | None:
    candidate = Path(path)
    matches: list[tuple[str, str]] = []
    for name, raw_root in roots.items():
        if not isinstance(name, str) or not isinstance(raw_root, str):
            continue
        root = Path(raw_root)
        if candidate == root:
            matches.append((name, "."))
        elif root in candidate.parents:
            matches.append((name, candidate.relative_to(root).as_posix()))
    require(
        len(matches) <= 1,
        "NATIVE_PRESENTER_ROOT_OVERLAP",
        "native-closure-verification",
        {"matching_roots": "zero_or_one"},
        {"path": path, "matches": matches},
    )
    return matches[0] if matches else None


def _native_host_without_closure(value: Mapping[str, Any]) -> dict[str, Any]:
    return {key: item for key, item in value.items() if key != "closure"}


def _fd_stability_identity(metadata: os.stat_result) -> tuple[int, ...]:
    return (
        metadata.st_dev,
        metadata.st_ino,
        metadata.st_mode,
        metadata.st_uid,
        metadata.st_gid,
        metadata.st_nlink,
        metadata.st_size,
        metadata.st_mtime_ns,
        metadata.st_ctime_ns,
    )


def _decode_mountinfo_path(value: str) -> str:
    try:
        return re.sub(
            r"\\([0-7]{3})",
            lambda match: chr(int(match.group(1), 8)),
            value,
        )
    except (ValueError, OverflowError) as exc:
        fail(
            "NATIVE_MOUNTINFO_INVALID",
            "native-closure-verification",
            {"octal_escapes": "valid"},
            {"error": str(exc)[:MAX_ERROR_BYTES], "value": value[:512]},
        )


def native_mount_topology(
    roots: Mapping[str, Any],
) -> dict[str, Any]:
    """Bind every captured root to one stable mount and reject nested mounts."""

    try:
        descriptor = os.open(
            "/proc/self/mountinfo",
            os.O_RDONLY
            | getattr(os, "O_CLOEXEC", 0)
            | getattr(os, "O_NOFOLLOW", 0)
            | getattr(os, "O_NONBLOCK", 0),
        )
        try:
            before = os.fstat(descriptor)
            chunks: list[bytes] = []
            total = 0
            while True:
                chunk = os.read(
                    descriptor,
                    min(READ_CHUNK, MAX_OUTPUT_BYTES + 1 - total),
                )
                if not chunk:
                    break
                chunks.append(chunk)
                total += len(chunk)
                if total > MAX_OUTPUT_BYTES:
                    break
            after = os.fstat(descriptor)
        finally:
            os.close(descriptor)
        require(
            stat.S_ISREG(before.st_mode)
            and _fd_stability_identity(before)
            == _fd_stability_identity(after)
            and total <= MAX_OUTPUT_BYTES,
            "NATIVE_MOUNTINFO_UNREADABLE",
            "native-closure-verification",
            {"stable_bounded_regular": True},
            {"bytes": total},
        )
        raw = b"".join(chunks)
        text = raw.decode("utf-8")
    except (OSError, UnicodeError, RunnerError) as exc:
        fail(
            "NATIVE_MOUNTINFO_UNREADABLE",
            "native-closure-verification",
            {"proc_self_mountinfo": "readable UTF-8"},
            {"error": str(exc)[:MAX_ERROR_BYTES]},
        )
    mounts: list[dict[str, Any]] = []
    for line in text.splitlines():
        left, separator, right = line.partition(" - ")
        left_fields = left.split()
        right_fields = right.split()
        require(
            separator == " - "
            and len(left_fields) >= 6
            and len(right_fields) >= 3
            and left_fields[0].isdigit()
            and left_fields[1].isdigit()
            and re.fullmatch(r"[0-9]+:[0-9]+", left_fields[2])
            is not None,
            "NATIVE_MOUNTINFO_INVALID",
            "native-closure-verification",
            {"canonical_mountinfo_line": True},
            {"line": line[:512]},
        )
        mount_point = _decode_mountinfo_path(left_fields[4])
        mount_root = _decode_mountinfo_path(left_fields[3])
        filesystem = right_fields[0]
        source = _decode_mountinfo_path(right_fields[1])
        require(
            Path(mount_point).is_absolute()
            and os.path.normpath(mount_point) == mount_point,
            "NATIVE_MOUNTINFO_INVALID",
            "native-closure-verification",
            {"canonical_absolute_mount_point": True},
            {"mount_point": mount_point},
        )
        require(
            Path(mount_root).is_absolute()
            and os.path.normpath(mount_root) == mount_root
            and all(
                isinstance(field, str)
                and 0 < len(field) <= 4_096
                and "\0" not in field
                for field in (
                    filesystem,
                    mount_point,
                    mount_root,
                    source,
                )
            ),
            "NATIVE_MOUNTINFO_INVALID",
            "native-closure-verification",
            {
                "bounded_nul_free_fields": True,
                "canonical_absolute_mount_root": True,
            },
            {
                "filesystem": filesystem[:512],
                "mount_root": mount_root[:512],
                "source": source[:512],
            },
        )
        mounts.append(
            {
                "filesystem": filesystem,
                "major_minor": left_fields[2],
                "mount_id": int(left_fields[0]),
                "mount_point": mount_point,
                "mount_root": mount_root,
                "parent_id": int(left_fields[1]),
                "source": source,
            }
        )
    records: list[dict[str, Any]] = []
    nested: list[dict[str, str]] = []
    for root_name, raw_root in sorted(roots.items()):
        require(
            isinstance(root_name, str)
            and isinstance(raw_root, str)
            and Path(raw_root).is_absolute(),
            "NATIVE_MOUNTINFO_ROOT_INVALID",
            "native-closure-verification",
            {"absolute_roots": True},
            {"root": root_name, "path": raw_root},
        )
        root = Path(raw_root)
        containing = [
            mount
            for mount in mounts
            if (
                root == Path(mount["mount_point"])
                or Path(mount["mount_point"]) in root.parents
            )
        ]
        require(
            bool(containing),
            "NATIVE_MOUNTINFO_ROOT_UNMAPPED",
            "native-closure-verification",
            {"root": root_name, "containing_mount": True},
            {"path": raw_root},
        )
        deepest_length = max(
            len(Path(mount["mount_point"]).parts)
            for mount in containing
        )
        deepest = [
            mount
            for mount in containing
            if len(Path(mount["mount_point"]).parts)
            == deepest_length
        ]
        require(
            len(deepest) == 1,
            "NATIVE_STACKED_MOUNT_FORBIDDEN",
            "native-closure-verification",
            {"root": root_name, "deepest_mount_count": 1},
            {
                "path": raw_root,
                "mounts": deepest,
                "deepest_mount_count": len(deepest),
            },
        )
        selected = deepest[0]
        records.append({"root": root_name, **selected})
        nested.extend(
            {
                "mount_point": mount["mount_point"],
                "root": root_name,
            }
            for mount in mounts
            if root in Path(mount["mount_point"]).parents
        )
    require(
        not nested,
        "NATIVE_NESTED_MOUNT_FORBIDDEN",
        "native-closure-verification",
        {"nested_mounts": []},
        {"nested_mounts": nested[:32], "count": len(nested)},
    )
    return {
        "format": "expose-native-mount-topology-v1",
        "records": records,
        "records_sha256": sha256_bytes(canonical_bytes(records)),
        "root_count": len(records),
        "status": "PASS",
    }


def validate_native_mount_topology(
    value: Any,
    *,
    roots: Mapping[str, Any],
) -> dict[str, Any]:
    records = value.get("records") if isinstance(value, dict) else None
    valid = (
        isinstance(value, dict)
        and set(value)
        == {
            "format",
            "records",
            "records_sha256",
            "root_count",
            "status",
        }
        and value.get("format") == "expose-native-mount-topology-v1"
        and value.get("status") == "PASS"
        and isinstance(records, list)
        and value.get("root_count") == len(roots)
        and len(records) == len(roots)
        and all(isinstance(record, dict) for record in records)
        and [record.get("root") for record in records]
        == sorted(roots)
        and all(
            set(record)
            == {
                "filesystem",
                "major_minor",
                "mount_id",
                "mount_point",
                "mount_root",
                "parent_id",
                "root",
                "source",
            }
            and _positive_integer(record.get("mount_id"))
            and _positive_integer(record.get("parent_id"))
            and isinstance(record.get("filesystem"), str)
            and bool(record["filesystem"])
            and len(record["filesystem"]) <= 4_096
            and "\0" not in record["filesystem"]
            and isinstance(record.get("major_minor"), str)
            and re.fullmatch(r"[0-9]+:[0-9]+", record["major_minor"])
            is not None
            and isinstance(record.get("mount_point"), str)
            and len(record["mount_point"]) <= 4_096
            and "\0" not in record["mount_point"]
            and Path(record["mount_point"]).is_absolute()
            and os.path.normpath(record["mount_point"])
            == record["mount_point"]
            and isinstance(record.get("mount_root"), str)
            and 0 < len(record["mount_root"]) <= 4_096
            and "\0" not in record["mount_root"]
            and Path(record["mount_root"]).is_absolute()
            and os.path.normpath(record["mount_root"])
            == record["mount_root"]
            and isinstance(record.get("source"), str)
            and 0 < len(record["source"]) <= 4_096
            and "\0" not in record["source"]
            and (
                Path(roots[record["root"]])
                == Path(record["mount_point"])
                or Path(record["mount_point"])
                in Path(roots[record["root"]]).parents
            )
            for record in records
        )
        and value.get("records_sha256")
        == sha256_bytes(canonical_bytes(records))
    )
    require(
        valid,
        "NATIVE_MOUNT_TOPOLOGY_EVIDENCE_INVALID",
        "evidence-validation",
        {"exact_root_mount_topology": True},
        {"value": value},
    )
    assert isinstance(value, dict)
    return dict(value)


def require_strong_devices_match_mount_topology(
    entries: Sequence[Mapping[str, Any]],
    mount_topology: Mapping[str, Any],
    *,
    phase: str,
) -> None:
    records = mount_topology.get("records")
    devices: dict[str, int] = {}
    if isinstance(records, list):
        for record in records:
            if not isinstance(record, dict):
                continue
            major_minor = record.get("major_minor")
            root = record.get("root")
            if not isinstance(major_minor, str) or not isinstance(root, str):
                continue
            try:
                major_text, minor_text = major_minor.split(":", 1)
                devices[root] = os.makedev(
                    int(major_text), int(minor_text)
                )
            except (AttributeError, OSError, ValueError):
                devices.clear()
                break
    mismatches = [
        {
            "device": entry.get("device"),
            "expected_device": devices.get(str(entry.get("root"))),
            "path": (
                f"{entry.get('root')}:{entry.get('path')}"
            ),
        }
        for entry in entries
        if (
            not isinstance(entry, Mapping)
            or entry.get("root") not in devices
            or entry.get("device") != devices.get(str(entry.get("root")))
        )
    ]
    require(
        len(devices) == len(mount_topology.get("records", []))
        and not mismatches,
        "NATIVE_STRONG_SCAN_DEVICE_MOUNT_MISMATCH",
        phase,
        {"entry_device": "exact mount major:minor device"},
        {"mismatches": mismatches[:32]},
    )


def _read_xattrs(
    *,
    descriptor: int | None,
    path: str | None,
    label: str,
) -> list[dict[str, Any]]:
    """Read an exact bounded Linux xattr projection without dereferencing links."""

    require(
        sys.platform.startswith("linux")
        and ((descriptor is None) != (path is None)),
        "NATIVE_XATTR_API_UNAVAILABLE",
        "native-closure-verification",
        {"linux_xattr_api": True, "one_locator": True},
        {"platform": sys.platform, "label": label},
    )
    libc = ctypes.CDLL(None, use_errno=True)
    list_function = (
        libc.flistxattr if descriptor is not None else libc.llistxattr
    )
    get_function = (
        libc.fgetxattr if descriptor is not None else libc.lgetxattr
    )
    locator: Any = descriptor if descriptor is not None else os.fsencode(path)

    def call_list(buffer: Any, size: int) -> int:
        result = list_function(locator, buffer, size)
        if result < 0:
            error = ctypes.get_errno()
            raise OSError(error, os.strerror(error))
        return int(result)

    try:
        names_size = call_list(None, 0)
        require(
            0 <= names_size <= 64 * 1024,
            "NATIVE_XATTR_SET_OVERSIZED",
            "native-closure-verification",
            {"maximum_name_bytes": 64 * 1024},
            {"bytes": names_size, "label": label},
        )
        if names_size == 0:
            return []
        names_buffer = ctypes.create_string_buffer(names_size)
        observed_names_size = call_list(names_buffer, names_size)
        require(
            observed_names_size == names_size,
            "NATIVE_XATTR_SET_RACED",
            "native-closure-verification",
            {"stable_name_bytes": names_size},
            {"bytes": observed_names_size, "label": label},
        )
        raw_names = names_buffer.raw[:names_size]
        name_bytes = raw_names.rstrip(b"\0").split(b"\0")
        require(
            b"\0".join(name_bytes) + b"\0" == raw_names
            and len(name_bytes) == len(set(name_bytes))
            and all(name_bytes),
            "NATIVE_XATTR_SET_INVALID",
            "native-closure-verification",
            {"unique_names": True},
            {"label": label},
        )
        name_bytes.sort()
        records: list[dict[str, Any]] = []
        total_value_bytes = 0
        for raw_name in name_bytes:
            try:
                name = raw_name.decode("utf-8")
            except UnicodeDecodeError as exc:
                fail(
                    "NATIVE_XATTR_NAME_INVALID",
                    "native-closure-verification",
                    {"utf8_name": True},
                    {"error": str(exc)[:MAX_ERROR_BYTES], "label": label},
                )
            name_argument = ctypes.c_char_p(raw_name)
            value_size = get_function(
                locator, name_argument, None, 0
            )
            if value_size < 0:
                error = ctypes.get_errno()
                raise OSError(error, os.strerror(error))
            total_value_bytes += int(value_size)
            require(
                0 <= value_size <= MAX_INPUT_BYTES
                and total_value_bytes <= MAX_INPUT_BYTES,
                "NATIVE_XATTR_VALUE_OVERSIZED",
                "native-closure-verification",
                {"maximum_total_bytes": MAX_INPUT_BYTES},
                {
                    "label": label,
                    "name": name,
                    "size": value_size,
                    "total": total_value_bytes,
                },
            )
            value_buffer = ctypes.create_string_buffer(max(1, value_size))
            observed_value_size = get_function(
                locator,
                name_argument,
                value_buffer,
                value_size,
            )
            if observed_value_size < 0:
                error = ctypes.get_errno()
                raise OSError(error, os.strerror(error))
            require(
                observed_value_size == value_size,
                "NATIVE_XATTR_SET_RACED",
                "native-closure-verification",
                {"stable_value_bytes": value_size},
                {
                    "bytes": observed_value_size,
                    "label": label,
                    "name": name,
                },
            )
            raw_value = value_buffer.raw[:value_size]
            records.append(
                {
                    "name": name,
                    "sha256": sha256_bytes(raw_value),
                    "size": len(raw_value),
                }
            )
        return records
    except RunnerError:
        raise
    except (AttributeError, OSError) as exc:
        fail(
            "NATIVE_XATTR_READ_FAILED",
            "native-closure-verification",
            {"xattrs_readable": True},
            {"error": str(exc)[:MAX_ERROR_BYTES], "label": label},
        )


def _strong_native_entry(
    *,
    descriptor: int | None,
    metadata: os.stat_result,
    path: str,
    root: str,
    symlink_target: str | None = None,
    xattrs: Sequence[Mapping[str, Any]] = (),
) -> dict[str, Any]:
    common = {
        "device": metadata.st_dev,
        "gid": metadata.st_gid,
        "inode": metadata.st_ino,
        "mode": stat.S_IMODE(metadata.st_mode),
        "nlink": metadata.st_nlink,
        "path": path,
        "root": root,
        "uid": metadata.st_uid,
        "xattrs": [dict(record) for record in xattrs],
    }
    if stat.S_ISDIR(metadata.st_mode):
        return {**common, "type": "directory"}
    if stat.S_ISREG(metadata.st_mode):
        require(
            descriptor is not None
            and 0 <= metadata.st_size <= MAX_INPUT_BYTES,
            "NATIVE_STRONG_SCAN_FILE_OVERSIZED",
            "native-closure-verification",
            {"maximum": MAX_INPUT_BYTES},
            {"path": f"{root}:{path}", "size": metadata.st_size},
        )
        digest = hashlib.sha256()
        size = 0
        while True:
            chunk = os.read(descriptor, READ_CHUNK)
            if not chunk:
                break
            size += len(chunk)
            require(
                size <= MAX_INPUT_BYTES,
                "NATIVE_STRONG_SCAN_FILE_OVERSIZED",
                "native-closure-verification",
                {"maximum": MAX_INPUT_BYTES},
                {"path": f"{root}:{path}", "size": size},
            )
            digest.update(chunk)
        return {
            **common,
            "sha256": digest.hexdigest(),
            "size": size,
            "type": "regular",
        }
    if stat.S_ISLNK(metadata.st_mode):
        require(
            isinstance(symlink_target, str),
            "NATIVE_STRONG_SCAN_SYMLINK_INVALID",
            "native-closure-verification",
            {"target": "string"},
            {"path": f"{root}:{path}"},
        )
        return {**common, "target": symlink_target, "type": "symlink"}
    fail(
        "NATIVE_STRONG_SCAN_SPECIAL_FILE",
        "native-closure-verification",
        {"types": ["directory", "regular", "symlink"]},
        {
            "mode": stat.S_IFMT(metadata.st_mode),
            "path": f"{root}:{path}",
        },
    )


def strong_scan_native_roots(
    roots: Mapping[str, Any],
) -> list[dict[str, Any]]:
    """Scan every root through stable, no-follow descriptors."""

    # @ref LLP 0151#ubuntu-r4-presenter-superset-successor — a pathname-only
    # rescan cannot prove that the bytes hashed are still the admitted inode.
    # Keep directory and file descriptors open, reject mount/device changes
    # and hardlinks, and require same-fd identity before and after each read.
    mount_topology_before = native_mount_topology(roots)
    records: list[dict[str, Any]] = []
    seen_inodes: dict[tuple[int, int], str] = {}

    def admit_inode(metadata: os.stat_result, label: str) -> None:
        inode_key = (metadata.st_dev, metadata.st_ino)
        require(
            inode_key not in seen_inodes,
            "NATIVE_STRONG_SCAN_HARDLINK_FORBIDDEN",
            "native-closure-verification",
            {"all_entry_inodes": "unique"},
            {
                "path": label,
                "prior_path": seen_inodes.get(inode_key),
            },
        )
        seen_inodes[inode_key] = label

    def visit_directory(
        descriptor: int,
        *,
        root_name: str,
        relative: str,
        root_device: int,
    ) -> None:
        before = os.fstat(descriptor)
        require(
            stat.S_ISDIR(before.st_mode) and before.st_dev == root_device,
            "NATIVE_STRONG_SCAN_MOUNT_OR_TYPE_CHANGED",
            "native-closure-verification",
            {"same_root_device": True, "type": "directory"},
            {
                "device": before.st_dev,
                "path": f"{root_name}:{relative}",
                "root_device": root_device,
            },
        )
        admit_inode(before, f"{root_name}:{relative}")
        records.append(
            _strong_native_entry(
                descriptor=descriptor,
                metadata=before,
                path=relative,
                root=root_name,
                xattrs=_read_xattrs(
                    descriptor=descriptor,
                    path=None,
                    label=f"{root_name}:{relative}",
                ),
            )
        )
        try:
            with os.scandir(descriptor) as iterator:
                names = sorted(
                    (entry.name for entry in iterator),
                    key=os.fsencode,
                )
        except OSError as exc:
            fail(
                "NATIVE_STRONG_SCAN_READ_FAILED",
                "native-closure-verification",
                {"directory_readable": True},
                {
                    "error": str(exc)[:MAX_ERROR_BYTES],
                    "path": f"{root_name}:{relative}",
                },
            )
        for name in names:
            child_relative = (
                name if relative == "." else f"{relative}/{name}"
            )
            try:
                capture.validate_logical_path(
                    child_relative, "native strong-scan path"
                )
                first = os.stat(
                    name, dir_fd=descriptor, follow_symlinks=False
                )
            except Exception as exc:
                fail(
                    "NATIVE_STRONG_SCAN_READ_FAILED",
                    "native-closure-verification",
                    {"entry_readable": True},
                    {
                        "error": str(exc)[:MAX_ERROR_BYTES],
                        "path": f"{root_name}:{child_relative}",
                    },
                )
            require(
                first.st_dev == root_device,
                "NATIVE_STRONG_SCAN_MOUNT_OR_TYPE_CHANGED",
                "native-closure-verification",
                {"same_root_device": True},
                {
                    "device": first.st_dev,
                    "path": f"{root_name}:{child_relative}",
                    "root_device": root_device,
                },
            )
            if stat.S_ISDIR(first.st_mode):
                flags = (
                    os.O_RDONLY
                    | getattr(os, "O_CLOEXEC", 0)
                    | getattr(os, "O_DIRECTORY", 0)
                    | getattr(os, "O_NOFOLLOW", 0)
                    | getattr(os, "O_NONBLOCK", 0)
                )
                try:
                    child_descriptor = os.open(
                        name, flags, dir_fd=descriptor
                    )
                except OSError as exc:
                    fail(
                        "NATIVE_STRONG_SCAN_READ_FAILED",
                        "native-closure-verification",
                        {"directory_openable": True},
                        {
                            "error": str(exc)[:MAX_ERROR_BYTES],
                            "path": f"{root_name}:{child_relative}",
                        },
                    )
                try:
                    opened = os.fstat(child_descriptor)
                    require(
                        _fd_stability_identity(first)
                        == _fd_stability_identity(opened),
                        "NATIVE_STRONG_SCAN_ENTRY_RACED",
                        "native-closure-verification",
                        {"lstat_open_identity": "exact"},
                        {"path": f"{root_name}:{child_relative}"},
                    )
                    visit_directory(
                        child_descriptor,
                        root_name=root_name,
                        relative=child_relative,
                        root_device=root_device,
                    )
                finally:
                    os.close(child_descriptor)
            elif stat.S_ISREG(first.st_mode):
                flags = (
                    os.O_RDONLY
                    | getattr(os, "O_CLOEXEC", 0)
                    | getattr(os, "O_NOFOLLOW", 0)
                    | getattr(os, "O_NONBLOCK", 0)
                )
                try:
                    child_descriptor = os.open(
                        name, flags, dir_fd=descriptor
                    )
                except OSError as exc:
                    fail(
                        "NATIVE_STRONG_SCAN_READ_FAILED",
                        "native-closure-verification",
                        {"regular_openable": True},
                        {
                            "error": str(exc)[:MAX_ERROR_BYTES],
                            "path": f"{root_name}:{child_relative}",
                        },
                    )
                try:
                    opened = os.fstat(child_descriptor)
                    require(
                        _fd_stability_identity(first)
                        == _fd_stability_identity(opened),
                        "NATIVE_STRONG_SCAN_ENTRY_RACED",
                        "native-closure-verification",
                        {"lstat_open_identity": "exact"},
                        {"path": f"{root_name}:{child_relative}"},
                    )
                    record = _strong_native_entry(
                        descriptor=child_descriptor,
                        metadata=opened,
                        path=child_relative,
                        root=root_name,
                        xattrs=_read_xattrs(
                            descriptor=child_descriptor,
                            path=None,
                            label=f"{root_name}:{child_relative}",
                        ),
                    )
                    final = os.fstat(child_descriptor)
                    require(
                        _fd_stability_identity(opened)
                        == _fd_stability_identity(final)
                        and record["size"] == final.st_size,
                        "NATIVE_STRONG_SCAN_ENTRY_RACED",
                        "native-closure-verification",
                        {"same_fd_pre_post_identity": "exact"},
                        {"path": f"{root_name}:{child_relative}"},
                    )
                finally:
                    os.close(child_descriptor)
                require(
                    first.st_nlink == 1,
                    "NATIVE_STRONG_SCAN_HARDLINK_FORBIDDEN",
                    "native-closure-verification",
                    {"regular_nlink": 1},
                    {
                        "nlink": first.st_nlink,
                        "path": f"{root_name}:{child_relative}",
                    },
                )
                admit_inode(first, f"{root_name}:{child_relative}")
                records.append(record)
            elif stat.S_ISLNK(first.st_mode):
                try:
                    target = os.readlink(name, dir_fd=descriptor)
                    symlink_xattrs = _read_xattrs(
                        descriptor=None,
                        path=f"/proc/self/fd/{descriptor}/{name}",
                        label=f"{root_name}:{child_relative}",
                    )
                    final = os.stat(
                        name, dir_fd=descriptor, follow_symlinks=False
                    )
                except OSError as exc:
                    fail(
                        "NATIVE_STRONG_SCAN_READ_FAILED",
                        "native-closure-verification",
                        {"stable_symlink": True},
                        {
                            "error": str(exc)[:MAX_ERROR_BYTES],
                            "path": f"{root_name}:{child_relative}",
                        },
                    )
                require(
                    _fd_stability_identity(first)
                    == _fd_stability_identity(final)
                    and first.st_nlink == 1,
                    "NATIVE_STRONG_SCAN_ENTRY_RACED",
                    "native-closure-verification",
                    {"stable_symlink": True, "nlink": 1},
                    {
                        "nlink": first.st_nlink,
                        "path": f"{root_name}:{child_relative}",
                    },
                )
                admit_inode(first, f"{root_name}:{child_relative}")
                records.append(
                    _strong_native_entry(
                        descriptor=None,
                        metadata=first,
                        path=child_relative,
                        root=root_name,
                        symlink_target=target,
                        xattrs=symlink_xattrs,
                    )
                )
            else:
                _strong_native_entry(
                    descriptor=None,
                    metadata=first,
                    path=child_relative,
                    root=root_name,
                )
            require(
                len(records) <= 100_000,
                "NATIVE_STRONG_SCAN_OVERSIZED",
                "native-closure-verification",
                {"maximum_entries": 100_000},
                {"entries": len(records)},
            )
        after = os.fstat(descriptor)
        require(
            _fd_stability_identity(before)
            == _fd_stability_identity(after),
            "NATIVE_STRONG_SCAN_DIRECTORY_RACED",
            "native-closure-verification",
            {"same_fd_pre_post_identity": "exact"},
            {"path": f"{root_name}:{relative}"},
        )

    for root_name, raw_root in sorted(roots.items()):
        require(
            isinstance(root_name, str)
            and isinstance(raw_root, str)
            and Path(raw_root).is_absolute(),
            "NATIVE_STRONG_SCAN_ROOT_INVALID",
            "native-closure-verification",
            {"absolute_roots": True},
            {"root": root_name, "path": raw_root},
        )
        root_path = Path(raw_root)
        try:
            first = root_path.lstat()
        except OSError as exc:
            fail(
                "NATIVE_STRONG_SCAN_READ_FAILED",
                "native-closure-verification",
                {"root_readable": True},
                {
                    "error": str(exc)[:MAX_ERROR_BYTES],
                    "root": root_name,
                },
            )
        flags = (
            os.O_RDONLY
            | getattr(os, "O_CLOEXEC", 0)
            | getattr(os, "O_NOFOLLOW", 0)
            | getattr(os, "O_NONBLOCK", 0)
        )
        if stat.S_ISDIR(first.st_mode):
            flags |= getattr(os, "O_DIRECTORY", 0)
        try:
            descriptor = os.open(root_path, flags)
        except OSError as exc:
            fail(
                "NATIVE_STRONG_SCAN_READ_FAILED",
                "native-closure-verification",
                {"root_openable": True},
                {
                    "error": str(exc)[:MAX_ERROR_BYTES],
                    "root": root_name,
                },
            )
        try:
            opened = os.fstat(descriptor)
            require(
                _fd_stability_identity(first)
                == _fd_stability_identity(opened)
                and (
                    stat.S_ISDIR(opened.st_mode)
                    or stat.S_ISREG(opened.st_mode)
                ),
                "NATIVE_STRONG_SCAN_ENTRY_RACED",
                "native-closure-verification",
                {"root_lstat_open_identity": "exact"},
                {"root": root_name},
            )
            if stat.S_ISDIR(opened.st_mode):
                visit_directory(
                    descriptor,
                    root_name=root_name,
                    relative=".",
                    root_device=opened.st_dev,
                )
            else:
                record = _strong_native_entry(
                    descriptor=descriptor,
                    metadata=opened,
                    path=".",
                    root=root_name,
                    xattrs=_read_xattrs(
                        descriptor=descriptor,
                        path=None,
                        label=f"{root_name}:.",
                    ),
                )
                final = os.fstat(descriptor)
                require(
                    _fd_stability_identity(opened)
                    == _fd_stability_identity(final)
                    and opened.st_nlink == 1,
                    "NATIVE_STRONG_SCAN_ENTRY_RACED",
                    "native-closure-verification",
                    {"same_fd_pre_post_identity": "exact", "nlink": 1},
                    {"root": root_name},
                )
                admit_inode(opened, f"{root_name}:.")
                records.append(record)
            try:
                final_locator = root_path.lstat()
                final_descriptor = os.fstat(descriptor)
            except OSError as exc:
                fail(
                    "NATIVE_STRONG_SCAN_ROOT_LOCATOR_RACED",
                    "native-closure-verification",
                    {"root_locator_identity": "stable"},
                    {
                        "error": str(exc)[:MAX_ERROR_BYTES],
                        "root": root_name,
                    },
                )
            require(
                _fd_stability_identity(final_locator)
                == _fd_stability_identity(final_descriptor),
                "NATIVE_STRONG_SCAN_ROOT_LOCATOR_RACED",
                "native-closure-verification",
                {"root_locator_identity": "same_open_inode"},
                {"root": root_name},
            )
        finally:
            os.close(descriptor)
    records.sort(key=lambda item: (item["root"], item["path"]))
    mount_topology_after = native_mount_topology(roots)
    require(
        mount_topology_after == mount_topology_before,
        "NATIVE_MOUNT_TOPOLOGY_CHANGED_DURING_SCAN",
        "native-closure-verification",
        mount_topology_before,
        mount_topology_after,
    )
    return records


def _strong_native_closure_projection(
    record: Mapping[str, Any],
) -> dict[str, Any]:
    fields = {"mode", "path", "root", "type"}
    if record.get("type") == "regular":
        fields |= {"sha256", "size"}
    elif record.get("type") == "symlink":
        fields.add("target")
    return {key: record[key] for key in fields}


def validate_strong_native_scan_against_closure(
    records: Sequence[Mapping[str, Any]],
    closure: Mapping[str, Any],
    *,
    phase: str,
) -> None:
    expected_entries, _ = capture.validate_closure_manifest(
        closure, require_physical_roots=False
    )
    references = [
        _native_closure_reference(record) for record in records
    ]
    require(
        references == sorted(set(references))
        and len(records) == len(expected_entries),
        "NATIVE_STRONG_SCAN_REFERENCE_SET_INVALID",
        phase,
        {
            "canonical_unique_references": True,
            "entry_count": len(expected_entries),
        },
        {
            "entry_count": len(records),
            "unique_reference_count": len(set(references)),
        },
    )
    observed_entries = {
        _native_closure_reference(record):
        _strong_native_closure_projection(record)
        for record in records
    }
    require(
        observed_entries == expected_entries,
        "NATIVE_STRONG_SCAN_CLOSURE_MISMATCH",
        phase,
        {
            "entry_count": len(expected_entries),
            "exact_closure_projection": True,
        },
        {
            "entry_count": len(observed_entries),
            "missing": sorted(
                set(expected_entries) - set(observed_entries)
            )[:32],
            "extra": sorted(
                set(observed_entries) - set(expected_entries)
            )[:32],
            "changed": sorted(
                reference
                for reference in set(expected_entries)
                & set(observed_entries)
                if expected_entries[reference]
                != observed_entries[reference]
            )[:32],
        },
    )


def native_strong_scan_record(
    records: Sequence[Mapping[str, Any]],
    *,
    closure_record: Mapping[str, Any],
    mount_topology: Mapping[str, Any],
    phase: str,
) -> dict[str, Any]:
    return {
        "closure": dict(closure_record),
        "entry_count": len(records),
        "entries": [dict(record) for record in records],
        "entries_sha256": sha256_bytes(canonical_bytes(records)),
        "format": "expose-native-strong-scan-v1",
        "mount_topology": dict(mount_topology),
        "phase": phase,
        "status": "PASS",
    }


def require_strong_native_baseline_preserved(
    baseline: Sequence[Mapping[str, Any]],
    observed: Sequence[Mapping[str, Any]],
) -> None:
    baseline_references = [
        _native_closure_reference(record) for record in baseline
    ]
    observed_references = [
        _native_closure_reference(record) for record in observed
    ]
    require(
        baseline_references == sorted(set(baseline_references))
        and observed_references == sorted(set(observed_references)),
        "NATIVE_PRESENTER_STRONG_REFERENCE_SET_INVALID",
        "native-closure-verification",
        {"canonical_unique_references": True},
        {
            "baseline_count": len(baseline_references),
            "baseline_unique": len(set(baseline_references)),
            "observed_count": len(observed_references),
            "observed_unique": len(set(observed_references)),
        },
    )
    baseline_by_reference = {
        _native_closure_reference(record): record for record in baseline
    }
    observed_by_reference = {
        _native_closure_reference(record): record for record in observed
    }
    changed: list[str] = []
    for reference, expected in baseline_by_reference.items():
        actual = observed_by_reference.get(reference)
        if actual is None:
            changed.append(reference)
            continue
        if expected.get("type") == "directory":
            fields = {
                "device",
                "gid",
                "inode",
                "mode",
                "path",
                "root",
                "type",
                "uid",
                "xattrs",
            }
            same = all(
                expected.get(field) == actual.get(field)
                for field in fields
            )
        else:
            same = expected == actual
        if not same:
            changed.append(reference)
    require(
        not changed,
        "NATIVE_PRESENTER_BASELINE_METADATA_CHANGED",
        "native-closure-verification",
        {"changed_or_removed_baseline_metadata": []},
        {"count": len(changed), "sample": sorted(changed)[:32]},
    )


def native_presenter_superset_attestation(
    *,
    expected_host: Mapping[str, Any],
    expected_closure: Mapping[str, Any],
    observed_host: Mapping[str, Any],
    observed_closure: Mapping[str, Any],
    archive_declared_paths: Sequence[str],
    audit_paths: Sequence[str],
    path_prestate: Mapping[str, Any],
    path_delta: Mapping[str, Any],
    presenter_entries: Sequence[PresenterEntry],
    presenter_identities: Sequence[PackageIdentity],
    payload_authority: Mapping[str, Any],
    generated_attestation: Mapping[str, Any],
    baseline_strong_entries: Sequence[Mapping[str, Any]],
    baseline_mount_topology: Mapping[str, Any],
    observed_strong_entries: Sequence[Mapping[str, Any]],
    observed_second_strong_entries: Sequence[Mapping[str, Any]],
    observed_mount_topology: Mapping[str, Any],
    reattested_at: str,
) -> dict[str, Any]:
    """Prove exact V5 plus payload-derived or generated presenter entries."""

    # @ref LLP 0151#ubuntu-r4-presenter-superset-successor — package install
    # may add reviewed presenter files beneath broad V5 roots, but it cannot
    # replace, remove, or silently widen any native build input.
    try:
        expected_entries, _ = capture.validate_closure_manifest(
            expected_closure, require_physical_roots=False
        )
        observed_entries, _ = capture.validate_closure_manifest(
            observed_closure, require_physical_roots=False
        )
    except Exception as exc:
        fail(
            "NATIVE_PRESENTER_CLOSURE_INVALID",
            "native-closure-verification",
            {"expected_and_observed_closures": "valid"},
            {"error": str(exc)[:MAX_ERROR_BYTES]},
        )
    require(
        _native_host_without_closure(observed_host)
        == _native_host_without_closure(expected_host),
        "NATIVE_PRESENTER_HOST_IDENTITY_CHANGED",
        "native-closure-verification",
        {"host_identity_except_closure": "exact"},
        {
            "expected_sha256": sha256_bytes(
                canonical_bytes(_native_host_without_closure(expected_host))
            ),
            "observed_sha256": sha256_bytes(
                canonical_bytes(_native_host_without_closure(observed_host))
            ),
        },
    )
    baseline_changes = sorted(
        reference
        for reference, expected in expected_entries.items()
        if observed_entries.get(reference) != expected
    )
    require(
        not baseline_changes,
        "NATIVE_PRESENTER_BASELINE_CHANGED",
        "native-closure-verification",
        {"changed_or_removed_baseline_entries": []},
        {
            "changed_or_removed_count": len(baseline_changes),
            "sample": baseline_changes[:32],
        },
    )
    validate_strong_native_scan_against_closure(
        baseline_strong_entries,
        expected_closure,
        phase="native-closure-verification",
    )
    validate_strong_native_scan_against_closure(
        observed_strong_entries,
        observed_closure,
        phase="native-closure-verification",
    )
    require(
        list(observed_strong_entries)
        == list(observed_second_strong_entries),
        "NATIVE_PRESENTER_DOUBLE_SCAN_MISMATCH",
        "native-closure-verification",
        {"two_complete_scans": "exact"},
        {
            "first_sha256": sha256_bytes(
                canonical_bytes(observed_strong_entries)
            ),
            "second_sha256": sha256_bytes(
                canonical_bytes(observed_second_strong_entries)
            ),
        },
    )
    require_strong_native_baseline_preserved(
        baseline_strong_entries, observed_strong_entries
    )
    validated_baseline_mounts = validate_native_mount_topology(
        baseline_mount_topology,
        roots=expected_closure["roots"],
    )
    validated_observed_mounts = validate_native_mount_topology(
        observed_mount_topology,
        roots=expected_closure["roots"],
    )
    require(
        validated_observed_mounts == validated_baseline_mounts,
        "NATIVE_PRESENTER_MOUNT_TOPOLOGY_CHANGED",
        "native-closure-verification",
        validated_baseline_mounts,
        validated_observed_mounts,
    )
    payload = validate_presenter_native_payload_authority(
        payload_authority, presenter_entries
    )
    generated_paths = sorted(
        rule["output"]["path"]
        for rule in GENERATED_NATIVE_OUTPUT_RULES
    )
    expected_audit_paths = sorted(
        set(archive_declared_paths) | set(generated_paths)
    )
    require(
        list(archive_declared_paths) == payload["archive_paths"]
        and list(audit_paths) == expected_audit_paths
        and all(
            record["path"] in archive_declared_paths
            for record in payload["entries"]
        ),
        "NATIVE_PRESENTER_AUDIT_UNIVERSE_INVALID",
        "native-closure-verification",
        {
            "audit_path_count": len(expected_audit_paths),
            "audit_paths_sha256": sha256_bytes(
                canonical_bytes(expected_audit_paths)
            ),
            "payload_paths_archive_declared": True,
        },
        {
            "audit_path_count": len(audit_paths),
            "expected_path_count": len(expected_audit_paths),
        },
    )
    validated_prestate = validate_presenter_path_snapshot_evidence(
        path_prestate, expected_paths=audit_paths
    )
    validated_delta = validate_presenter_path_delta_evidence(
        path_delta,
        before=validated_prestate,
        expected_paths=audit_paths,
    )
    authority_by_path: dict[str, dict[str, Any]] = {
        record["path"]: {
            "authority": "reviewed-deb-payload",
            "entry": record["entry"],
            "owners": record["owners"],
        }
        for record in payload["entries"]
    }
    for rule in GENERATED_NATIVE_OUTPUT_RULES:
        output = rule["output"]
        root_reference = _native_root_reference_for_path(
            output["path"], expected_closure["roots"]
        )
        require(
            root_reference is not None
            and output["path"] not in authority_by_path,
            "GENERATED_NATIVE_OUTPUT_POLICY_INVALID",
            "native-closure-verification",
            {"generated_path": output["path"], "unique_native_root": True},
            {"root_reference": root_reference},
        )
        assert root_reference is not None
        root, relative = root_reference
        authority_by_path[output["path"]] = {
            "authority": "reviewed-generated-output",
            "entry": {
                "mode": output["mode"],
                "path": relative,
                "root": root,
                "sha256": output["sha256"],
                "size": output["size"],
                "type": "regular",
            },
            "owners": [rule["role"]],
        }
    validate_generated_native_output_attestation(
        generated_attestation,
        payload,
        presenter_entries,
        presenter_identities,
    )

    prestate_by_path = {
        record["path"]: record
        for record in validated_prestate["records"]
    }
    required_additions_by_path: dict[str, dict[str, Any]] = {}
    for path, authority in authority_by_path.items():
        before = prestate_by_path.get(path)
        require(
            isinstance(before, dict),
            "NATIVE_PRESENTER_AUTHORITY_PRESTATE_MISSING",
            "native-closure-verification",
            {"path": path, "prestate": True},
            {"prestate": before},
        )
        root_reference = _native_root_reference_for_path(
            path, expected_closure["roots"]
        )
        require(
            root_reference is not None,
            "NATIVE_PRESENTER_AUTHORITY_ROOT_INVALID",
            "native-closure-verification",
            {"path": path, "native_root": True},
            {"root_reference": root_reference},
        )
        assert root_reference is not None
        root, relative = root_reference
        reference = f"{root}:{relative}"
        if before.get("exists") is False:
            required_additions_by_path[path] = {
                **authority,
                "reference": reference,
            }
            continue
        # Preexisting payload overlap is admitted only for an exact directory
        # already in V5. A preexisting file or symlink could otherwise satisfy
        # a package recipe without proving that the reviewed artifact arrived.
        require(
            authority["authority"] == "reviewed-deb-payload"
            and authority["entry"]["type"] == "directory"
            and expected_entries.get(reference) == authority["entry"],
            "NATIVE_PRESENTER_PREEXISTING_ARTIFACT_FORBIDDEN",
            "native-closure-verification",
            {
                "path": path,
                "preexisting_overlap": "exact_v5_directory_only",
            },
            {
                "authority": authority,
                "before": before,
                "v5_entry": expected_entries.get(reference),
            },
        )

    additions_by_path: dict[str, dict[str, Any]] = {}
    forbidden_native_changes: list[str] = []
    for change in validated_delta["changes"]:
        path = change["path"]
        reference = _native_root_reference_for_path(
            path, expected_closure["roots"]
        )
        if reference is None:
            continue
        if change["change"] != "added":
            forbidden_native_changes.append(path)
            continue
        authority = authority_by_path.get(path)
        require(
            authority is not None,
            "NATIVE_PRESENTER_ADDITION_UNATTRIBUTED",
            "native-closure-verification",
            {"path": path, "payload_or_generated_authority": True},
            {"authority": None},
        )
        root, relative = reference
        after = change["after"]
        live_entry = _presenter_record_as_native_entry(
            after, root=root, relative=relative
        )
        require(
            after.get("uid") == 0
            and after.get("gid") == 0
            and (
                after.get("kind") == "directory"
                or after.get("nlink") == 1
            )
            and live_entry == authority["entry"],
            "NATIVE_PRESENTER_ADDITION_IDENTITY_MISMATCH",
            "native-closure-verification",
            {
                "entry": authority["entry"],
                "gid": 0,
                "nlink": (
                    "directory_or_one"
                ),
                "uid": 0,
            },
            {"after": after, "entry": live_entry},
        )
        additions_by_path[path] = {
            **authority,
            "reference": f"{root}:{relative}",
        }
    require(
        not forbidden_native_changes,
        "NATIVE_PRESENTER_BASELINE_PATH_MUTATED",
        "native-closure-verification",
        {"updated_or_removed_native_paths": []},
        {
            "count": len(forbidden_native_changes),
            "sample": sorted(forbidden_native_changes)[:32],
        },
    )
    require(
        set(additions_by_path) == set(required_additions_by_path),
        "NATIVE_PRESENTER_REQUIRED_ADDITION_MISSING",
        "native-closure-verification",
        {"required_paths": sorted(required_additions_by_path)},
        {
            "missing": sorted(
                set(required_additions_by_path) - set(additions_by_path)
            )[:32],
            "unexpected": sorted(
                set(additions_by_path) - set(required_additions_by_path)
            )[:32],
        },
    )

    observed_additions = {
        reference: dict(entry)
        for reference, entry in observed_entries.items()
        if reference not in expected_entries
    }
    expected_addition_references = {
        value["reference"]
        for value in required_additions_by_path.values()
    }
    require(
        set(observed_additions) == expected_addition_references,
        "NATIVE_PRESENTER_ADDITION_SET_MISMATCH",
        "native-closure-verification",
        {
            "package_declared_native_additions": sorted(
                expected_addition_references
            )
        },
        {
            "missing": sorted(
                expected_addition_references - set(observed_additions)
            )[:32],
            "unattributed": sorted(
                set(observed_additions) - expected_addition_references
            )[:32],
            "missing_count": len(
                expected_addition_references - set(observed_additions)
            ),
            "unattributed_count": len(
                set(observed_additions) - expected_addition_references
            ),
        },
    )
    identity_mismatches = sorted(
        path
        for path, expected in required_additions_by_path.items()
        if observed_additions.get(str(expected["reference"]))
        != expected["entry"]
    )
    require(
        not identity_mismatches,
        "NATIVE_PRESENTER_ADDITION_IDENTITY_MISMATCH",
        "native-closure-verification",
        {"exact_presenter_path_identities": True},
        {
            "mismatch_count": len(identity_mismatches),
            "sample": identity_mismatches[:32],
        },
    )
    observed_strong_by_reference = {
        _native_closure_reference(record): record
        for record in observed_strong_entries
    }
    unsafe_added_metadata = sorted(
        path
        for path, authority in required_additions_by_path.items()
        if (
            observed_strong_by_reference.get(authority["reference"], {}).get(
                "uid"
            )
            != 0
            or observed_strong_by_reference.get(
                authority["reference"], {}
            ).get("gid")
            != 0
            or (
                authority["entry"]["type"] != "directory"
                and observed_strong_by_reference.get(
                    authority["reference"], {}
                ).get("nlink")
                != 1
            )
            or observed_strong_by_reference.get(
                authority["reference"], {}
            ).get("xattrs")
            != []
        )
    )
    require(
        not unsafe_added_metadata,
        "NATIVE_PRESENTER_ADDITION_METADATA_UNSAFE",
        "native-closure-verification",
        {
            "added_uid_gid": 0,
            "added_xattrs": [],
            "regular_symlink_nlink": 1,
        },
        {
            "count": len(unsafe_added_metadata),
            "sample": unsafe_added_metadata[:32],
        },
    )

    expected_closure_raw = canonical_bytes(expected_closure)
    observed_closure_raw = canonical_bytes(observed_closure)
    expected_closure_record = expected_host.get("closure")
    observed_closure_record = observed_host.get("closure")
    require(
        isinstance(expected_closure_record, dict)
        and expected_closure_record.get("sha256")
        == sha256_bytes(expected_closure_raw)
        and expected_closure_record.get("byte_size")
        == len(expected_closure_raw)
        and isinstance(observed_closure_record, dict)
        and observed_closure_record.get("sha256")
        == sha256_bytes(observed_closure_raw)
        and observed_closure_record.get("byte_size")
        == len(observed_closure_raw),
        "NATIVE_PRESENTER_CLOSURE_BINDING_INVALID",
        "native-closure-verification",
        {"host_manifest_closure_binding": "exact"},
        {
            "expected": expected_closure_record,
            "observed": observed_closure_record,
        },
    )
    added_entries = [
        {
            "absolute_path": _native_closure_absolute_path(
                entry, observed_closure["roots"]
            ),
            "authority": additions_by_path[
                # The exact path set was already required to equal the
                # independently derived absent-before authority set.
                _native_closure_absolute_path(
                    entry, observed_closure["roots"]
                )
            ]["authority"],
            "entry": entry,
            "owners": additions_by_path[
                _native_closure_absolute_path(
                    entry, observed_closure["roots"]
                )
            ]["owners"],
        }
        for _, entry in sorted(observed_additions.items())
    ]
    return {
        "added_entries": added_entries,
        "added_entry_count": len(added_entries),
        "approved_closure": dict(expected_closure_record),
        "baseline_entry_count": len(expected_entries),
        "format": "expose-native-presenter-superset-v1",
        "host_static_sha256": sha256_bytes(
            canonical_bytes(_native_host_without_closure(expected_host))
        ),
        "observed_closure": dict(observed_closure_record),
        "observed_entry_count": len(observed_entries),
        "observed_host_sha256": sha256_bytes(
            canonical_bytes(observed_host)
        ),
        "policy": (
            "exact V5 baseline plus prederived reviewed payload entries "
            "and three exact generated outputs; no baseline replacement, "
            "removal, hardlink, foreign owner, or unattributed addition"
        ),
        "presenter": {
            "after_snapshot_sha256": validated_delta[
                "after_snapshot_sha256"
            ],
            "before_snapshot_sha256": validated_delta[
                "before_snapshot_sha256"
            ],
            "archive_declared_path_count": len(archive_declared_paths),
            "audit_path_count": len(audit_paths),
            "delta_sha256": sha256_bytes(canonical_bytes(validated_delta)),
            "generated_attestation_sha256": sha256_bytes(
                canonical_bytes(generated_attestation)
            ),
            "payload_authority_sha256": sha256_bytes(
                canonical_bytes(payload)
            ),
        },
        "strong_scan": {
            "baseline_entry_count": len(baseline_strong_entries),
            "baseline_entries_sha256": sha256_bytes(
                canonical_bytes(baseline_strong_entries)
            ),
            "baseline_mount_topology": validated_baseline_mounts,
            "first_entries_sha256": sha256_bytes(
                canonical_bytes(observed_strong_entries)
            ),
            "observed_entries": [
                dict(record) for record in observed_strong_entries
            ],
            "observed_entry_count": len(observed_strong_entries),
            "observed_entries_sha256": sha256_bytes(
                canonical_bytes(observed_strong_entries)
            ),
            "observed_mount_topology": validated_observed_mounts,
            "second_entries_sha256": sha256_bytes(
                canonical_bytes(observed_second_strong_entries)
            ),
        },
        "reattested_at": reattested_at,
        "status": "PASS",
    }


def native_presenter_superset_stable_projection(
    value: Mapping[str, Any],
) -> dict[str, Any]:
    return {
        key: item
        for key, item in value.items()
        if key not in {"immutable_union_sha256", "reattested_at"}
    }


def verify_native_closure_after_presenter(
    input_lock: Mapping[str, Any],
    expose_root: Path,
    native_cas: Path,
    *,
    archive_declared_paths: Sequence[str],
    audit_paths: Sequence[str],
    path_prestate: Mapping[str, Any],
    path_delta: Mapping[str, Any],
    presenter_entries: Sequence[PresenterEntry],
    presenter_identities: Sequence[PackageIdentity],
    payload_authority: Mapping[str, Any],
    generated_attestation: Mapping[str, Any],
    baseline_strong_scan: Mapping[str, Any],
    scratch_parent: Path,
    reattested_at: str,
) -> tuple[dict[str, Any], dict[str, Any]]:
    """Physically recapture V5 roots and admit only presenter-attributed adds."""

    native = verify_native_closure(
        input_lock, expose_root, native_cas, physical=False
    )
    spec = (
        expose_root
        / INPUT_ROOT
        / "native-toolchain-specs"
        / f"{UBUNTU_HOST_ID}.v1.json"
    )
    host_path = (
        expose_root
        / INPUT_ROOT
        / "native-toolchains"
        / f"{UBUNTU_HOST_ID}.v1.json"
    )
    verify_identity(
        spec,
        UBUNTU_CAPTURE_SPEC_SIZE,
        UBUNTU_CAPTURE_SPEC_SHA256,
        "Ubuntu native capture specification",
    )
    host_relative = (
        f"native-toolchains/{UBUNTU_HOST_ID}.v1.json"
    )
    verify_identity(
        host_path,
        *INPUT_FILE_IDENTITIES[host_relative],
        "Ubuntu native host manifest",
    )
    try:
        expected_host, _, expected_closure, _ = (
            capture.validate_capture_artifacts(
                spec,
                host_path,
                native_cas,
                require_physical_roots=True,
            )
        )
    except Exception as exc:
        fail(
            "NATIVE_PRESENTER_BASELINE_INVALID",
            "native-closure-verification",
            {"pinned_capture": "valid"},
            {"error": str(exc)[:MAX_ERROR_BYTES]},
        )
    validated_prestate = validate_presenter_path_snapshot_evidence(
        path_prestate, expected_paths=audit_paths
    )
    validated_delta = validate_presenter_path_delta_evidence(
        path_delta,
        before=validated_prestate,
        expected_paths=audit_paths,
    )
    baseline_entries = baseline_strong_scan.get("entries")
    baseline_mount_topology = baseline_strong_scan.get(
        "mount_topology"
    )
    require(
        isinstance(baseline_entries, list)
        and baseline_strong_scan.get("format")
        == "expose-native-strong-scan-v1"
        and baseline_strong_scan.get("phase") == "pre-presenter"
        and baseline_strong_scan.get("status") == "PASS"
        and baseline_strong_scan.get("entry_count")
        == len(baseline_entries)
        and baseline_strong_scan.get("entries_sha256")
        == sha256_bytes(canonical_bytes(baseline_entries))
        and isinstance(baseline_mount_topology, dict)
        and validate_native_mount_topology(
            baseline_mount_topology,
            roots=expected_closure["roots"],
        )
        == baseline_mount_topology
        and baseline_strong_scan.get("closure")
        == expected_host.get("closure"),
        "NATIVE_STRONG_BASELINE_INVALID",
        "native-closure-verification",
        {"pre_presenter_strong_scan": "valid"},
        {
            "format": baseline_strong_scan.get("format"),
            "phase": baseline_strong_scan.get("phase"),
        },
    )
    before_capture = capture_presenter_path_snapshot(audit_paths)
    require(
        presenter_path_delta(validated_prestate, before_capture)
        == validated_delta,
        "PRESENTER_PATH_CHANGED_BEFORE_NATIVE_ATTESTATION",
        "native-closure-verification",
        {"presenter_delta": "stable"},
        {
            "expected_delta_sha256": sha256_bytes(
                canonical_bytes(validated_delta)
            ),
            "observed_delta_sha256": sha256_bytes(
                canonical_bytes(
                    presenter_path_delta(
                        validated_prestate, before_capture
                    )
                )
            ),
        },
    )
    scratch_parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    mount_before_first_scan = native_mount_topology(
        expected_closure["roots"]
    )
    first_strong_scan = strong_scan_native_roots(
        expected_closure["roots"]
    )
    mount_after_first_scan = native_mount_topology(
        expected_closure["roots"]
    )
    try:
        with tempfile.TemporaryDirectory(
            prefix="native-presenter-verify-",
            dir=scratch_parent,
        ) as temporary:
            temporary_root = Path(temporary)
            observed_host_path = temporary_root / "host.v1.json"
            observed_cas = temporary_root / "cas"
            capture.capture(spec, observed_host_path, observed_cas)
            observed_host, _, observed_closure, _ = (
                capture.validate_capture_artifacts(
                    spec,
                    observed_host_path,
                    observed_cas,
                    require_physical_roots=True,
                )
            )
    except RunnerError:
        raise
    except Exception as exc:
        fail(
            "NATIVE_PRESENTER_RECAPTURE_FAILED",
            "native-closure-verification",
            {"physical_recapture": "PASS"},
            {"error": str(exc)[:MAX_ERROR_BYTES]},
        )
    mount_before_second_scan = native_mount_topology(
        expected_closure["roots"]
    )
    second_strong_scan = strong_scan_native_roots(
        expected_closure["roots"]
    )
    observed_mount_topology = native_mount_topology(
        expected_closure["roots"]
    )
    require(
        first_strong_scan == second_strong_scan
        and mount_before_first_scan
        == mount_after_first_scan
        == mount_before_second_scan
        == observed_mount_topology,
        "NATIVE_PRESENTER_DOUBLE_SCAN_MISMATCH",
        "native-closure-verification",
        {
            "two_complete_scans": "exact",
            "mount_topology_all_boundaries": "exact",
        },
        {
            "first_sha256": sha256_bytes(
                canonical_bytes(first_strong_scan)
            ),
            "second_sha256": sha256_bytes(
                canonical_bytes(second_strong_scan)
            ),
            "mount_before_first_sha256": sha256_bytes(
                canonical_bytes(mount_before_first_scan)
            ),
            "mount_after_first_sha256": sha256_bytes(
                canonical_bytes(mount_after_first_scan)
            ),
            "mount_before_second_sha256": sha256_bytes(
                canonical_bytes(mount_before_second_scan)
            ),
            "mount_after_second_sha256": sha256_bytes(
                canonical_bytes(observed_mount_topology)
            ),
        },
    )
    after_capture = capture_presenter_path_snapshot(audit_paths)
    require(
        before_capture == after_capture
        and presenter_path_delta(validated_prestate, after_capture)
        == validated_delta,
        "PRESENTER_PATH_CHANGED_DURING_NATIVE_ATTESTATION",
        "native-closure-verification",
        {"presenter_snapshot": "stable"},
        {
            "before_sha256": before_capture.get("snapshot_sha256"),
            "after_sha256": after_capture.get("snapshot_sha256"),
        },
    )
    return native, native_presenter_superset_attestation(
        expected_host=expected_host,
        expected_closure=expected_closure,
        observed_host=observed_host,
        observed_closure=observed_closure,
        archive_declared_paths=archive_declared_paths,
        audit_paths=audit_paths,
        path_prestate=validated_prestate,
        path_delta=validated_delta,
        presenter_entries=presenter_entries,
        presenter_identities=presenter_identities,
        payload_authority=payload_authority,
        generated_attestation=generated_attestation,
        baseline_strong_entries=baseline_entries,
        baseline_mount_topology=baseline_mount_topology,
        observed_strong_entries=first_strong_scan,
        observed_second_strong_entries=second_strong_scan,
        observed_mount_topology=observed_mount_topology,
        reattested_at=reattested_at,
    )


def capture_native_strong_baseline(
    expose_root: Path,
    native_cas: Path,
) -> dict[str, Any]:
    """Retain transaction-local inode/owner/link identity for exact V5."""

    spec = (
        expose_root
        / INPUT_ROOT
        / "native-toolchain-specs"
        / f"{UBUNTU_HOST_ID}.v1.json"
    )
    host_path = (
        expose_root
        / INPUT_ROOT
        / "native-toolchains"
        / f"{UBUNTU_HOST_ID}.v1.json"
    )
    verify_identity(
        spec,
        UBUNTU_CAPTURE_SPEC_SIZE,
        UBUNTU_CAPTURE_SPEC_SHA256,
        "Ubuntu native capture specification",
    )
    host_relative = f"native-toolchains/{UBUNTU_HOST_ID}.v1.json"
    verify_identity(
        host_path,
        *INPUT_FILE_IDENTITIES[host_relative],
        "Ubuntu native host manifest",
    )
    try:
        host, _, closure, _ = capture.validate_capture_artifacts(
            spec,
            host_path,
            native_cas,
            require_physical_roots=True,
        )
    except Exception as exc:
        fail(
            "NATIVE_STRONG_BASELINE_INVALID",
            "native-closure-verification",
            {"pinned_capture": "valid"},
            {"error": str(exc)[:MAX_ERROR_BYTES]},
        )
    mount_before_first = native_mount_topology(closure["roots"])
    first = strong_scan_native_roots(closure["roots"])
    mount_after_first = native_mount_topology(closure["roots"])
    mount_before_second = native_mount_topology(closure["roots"])
    second = strong_scan_native_roots(closure["roots"])
    mount_topology = native_mount_topology(closure["roots"])
    require(
        first == second
        and mount_before_first
        == mount_after_first
        == mount_before_second
        == mount_topology,
        "NATIVE_STRONG_BASELINE_DOUBLE_SCAN_MISMATCH",
        "native-closure-verification",
        {
            "two_complete_scans": "exact",
            "mount_topology_all_boundaries": "exact",
        },
        {
            "first_sha256": sha256_bytes(canonical_bytes(first)),
            "second_sha256": sha256_bytes(canonical_bytes(second)),
            "mount_before_first_sha256": sha256_bytes(
                canonical_bytes(mount_before_first)
            ),
            "mount_after_first_sha256": sha256_bytes(
                canonical_bytes(mount_after_first)
            ),
            "mount_before_second_sha256": sha256_bytes(
                canonical_bytes(mount_before_second)
            ),
            "mount_after_second_sha256": sha256_bytes(
                canonical_bytes(mount_topology)
            ),
        },
    )
    validate_strong_native_scan_against_closure(
        first, closure, phase="native-closure-verification"
    )
    return native_strong_scan_record(
        first,
        closure_record=host["closure"],
        mount_topology=mount_topology,
        phase="pre-presenter",
    )


def _native_closure_from_strong_entries(
    entries: Sequence[Mapping[str, Any]],
) -> dict[str, Any]:
    spec_path = (
        REPOSITORY_ROOT
        / INPUT_ROOT
        / "native-toolchain-specs"
        / f"{UBUNTU_HOST_ID}.v1.json"
    )
    verify_identity(
        spec_path,
        UBUNTU_CAPTURE_SPEC_SIZE,
        UBUNTU_CAPTURE_SPEC_SHA256,
        "Ubuntu native capture specification",
    )
    try:
        spec = capture.parse_spec(spec_path)
        roots = {
            name: str(path)
            for name, path in capture.declared_roots(
                spec, require_physical_roots=False
            )
        }
    except Exception as exc:
        fail(
            "NATIVE_STRONG_SCAN_SPEC_INVALID",
            "evidence-validation",
            {"pinned_capture_spec": "valid"},
            {"error": str(exc)[:MAX_ERROR_BYTES]},
        )
    closure = {
        "allowed_cross_root_symlinks":
            spec["allowed_cross_root_symlinks"],
        "deployment_target": spec["deployment_target"],
        "entries": [
            _strong_native_closure_projection(entry)
            for entry in entries
        ],
        "format": "exact-native-toolchain-closure-v1",
        "host_id": spec["host_id"],
        "roots": roots,
        "target_triple": spec["target_triple"],
    }
    try:
        capture.validate_closure_manifest(
            closure, require_physical_roots=False
        )
    except Exception as exc:
        fail(
            "NATIVE_STRONG_SCAN_CLOSURE_INVALID",
            "evidence-validation",
            {"reconstructed_closure": "valid"},
            {"error": str(exc)[:MAX_ERROR_BYTES]},
        )
    return closure


def _strong_native_entry_valid(
    value: Any,
    *,
    roots: Mapping[str, Any],
) -> bool:
    if not isinstance(value, dict):
        return False
    entry_type = value.get("type")
    fields = {
        "device",
        "gid",
        "inode",
        "mode",
        "nlink",
        "path",
        "root",
        "type",
        "uid",
        "xattrs",
    }
    if entry_type == "regular":
        fields |= {"sha256", "size"}
    elif entry_type == "symlink":
        fields.add("target")
    elif entry_type != "directory":
        return False
    if (
        set(value) != fields
        or not isinstance(value.get("root"), str)
        or value["root"] not in roots
        or not isinstance(value.get("path"), str)
        or type(value.get("mode")) is not int
        or not (0 <= value["mode"] <= 0o7777)
        or not _positive_integer(value.get("device"))
        or not _positive_integer(value.get("inode"))
        or type(value.get("uid")) is not int
        or value["uid"] < 0
        or type(value.get("gid")) is not int
        or value["gid"] < 0
        or not _positive_integer(value.get("nlink"))
        or not isinstance(value.get("xattrs"), list)
    ):
        return False
    xattrs = value["xattrs"]
    if not all(
        isinstance(record, dict)
        and set(record) == {"name", "sha256", "size"}
        and isinstance(record.get("name"), str)
        and bool(record["name"])
        and "\0" not in record["name"]
        and re.fullmatch(
            r"[0-9a-f]{64}", str(record.get("sha256"))
        )
        is not None
        and type(record.get("size")) is int
        and 0 <= record["size"] <= MAX_INPUT_BYTES
        for record in xattrs
    ):
        return False
    xattr_names = [record["name"] for record in xattrs]
    if xattr_names != sorted(set(xattr_names)):
        return False
    try:
        capture.validate_logical_path(
            value["path"],
            "native strong-scan evidence path",
            allow_dot=True,
        )
    except Exception:
        return False
    if entry_type == "regular":
        return (
            value["nlink"] == 1
            and type(value.get("size")) is int
            and 0 <= value["size"] <= MAX_INPUT_BYTES
            and re.fullmatch(
                r"[0-9a-f]{64}", str(value.get("sha256"))
            )
            is not None
        )
    if entry_type == "symlink":
        return (
            value["nlink"] == 1
            and isinstance(value.get("target"), str)
            and bool(value["target"])
            and "\0" not in value["target"]
        )
    return True


def _presenter_path_state_matches_strong(
    value: Any,
    strong_entry: Any,
    *,
    roots: Mapping[str, Any],
) -> bool:
    """Join the pathname snapshot to the exact inode hashed by strong scan."""

    if not isinstance(value, dict) or not isinstance(strong_entry, dict):
        return False
    path = value.get("path")
    if not isinstance(path, str) or value.get("exists") is not True:
        return False
    root_reference = _native_root_reference_for_path(path, roots)
    if root_reference != (
        strong_entry.get("root"),
        strong_entry.get("path"),
    ):
        return False
    kind = value.get("kind")
    if not isinstance(kind, str):
        return False
    expected_type = {
        "directory": "directory",
        "regular": "regular",
        "symlink": "symlink",
    }.get(kind)
    if expected_type is None or strong_entry.get("type") != expected_type:
        return False
    if any(
        value.get(field) != strong_entry.get(field)
        for field in ("device", "gid", "inode", "mode", "uid")
    ):
        return False
    if expected_type != "directory" and value.get(
        "nlink"
    ) != strong_entry.get("nlink"):
        return False
    if expected_type == "regular":
        return all(
            value.get(field) == strong_entry.get(field)
            for field in ("sha256", "size")
        )
    if expected_type == "symlink":
        return value.get("target") == strong_entry.get("target")
    return True


def require_generated_native_states_match_strong_scan(
    generated_attestation: Mapping[str, Any],
    strong_entries: Sequence[Mapping[str, Any]],
    *,
    roots: Mapping[str, Any],
    phase: str,
) -> None:
    """Join every generated-attestation state inside a native root."""

    strong_by_reference = {
        _native_closure_reference(entry): entry
        for entry in strong_entries
    }
    mismatches: list[dict[str, Any]] = []
    records = generated_attestation.get("records")
    if not isinstance(records, list):
        records = []
    for record in records:
        if not isinstance(record, Mapping):
            continue
        states = [
            record.get("generator"),
            record.get("output"),
            *(
                record.get("control_files")
                if isinstance(record.get("control_files"), list)
                else []
            ),
        ]
        for state in states:
            path = (
                state.get("path")
                if isinstance(state, Mapping)
                else None
            )
            if not isinstance(path, str):
                continue
            root_reference = _native_root_reference_for_path(path, roots)
            if root_reference is None:
                # Control scripts live under /var/lib/dpkg/info. Their exact
                # reviewed bytes are checked, but they are not native closure
                # inode claims and therefore have no strong-scan counterpart.
                continue
            reference = f"{root_reference[0]}:{root_reference[1]}"
            strong_entry = strong_by_reference.get(reference)
            if not _presenter_path_state_matches_strong(
                state, strong_entry, roots=roots
            ):
                mismatches.append(
                    {
                        "path": path,
                        "reference": reference,
                        "role": record.get("role"),
                    }
                )
    require(
        bool(records) and not mismatches,
        "GENERATED_NATIVE_STATE_STRONG_JOIN_INVALID",
        phase,
        {"native_generator_and_output_inodes": "exact strong-scan match"},
        {"mismatches": mismatches[:32]},
    )


def validate_native_strong_entries(
    value: Any,
    *,
    phase: str,
) -> list[dict[str, Any]]:
    roots = expected_build_toolchain_static()["roots"]
    valid = (
        isinstance(value, list)
        and 0 < len(value) <= 100_000
        and all(
            _strong_native_entry_valid(entry, roots=roots)
            for entry in value
        )
    )
    references: list[tuple[str, str]] = []
    inode_identities: list[tuple[int, int]] = []
    if valid:
        assert isinstance(value, list)
        references = [
            (entry["root"], entry["path"]) for entry in value
        ]
        inode_identities = [
            (entry["device"], entry["inode"]) for entry in value
        ]
        valid = (
            references == sorted(set(references))
            and len(inode_identities) == len(set(inode_identities))
        )
    require(
        valid,
        "NATIVE_STRONG_SCAN_EVIDENCE_INVALID",
        phase,
        {"canonical_stable_entries": True},
        {
            "entry_count": len(value) if isinstance(value, list) else None,
        },
    )
    assert isinstance(value, list)
    return [dict(entry) for entry in value]


def validate_native_strong_scan_record(
    value: Any,
    *,
    expected_phase: str,
) -> dict[str, Any]:
    entries = value.get("entries") if isinstance(value, dict) else None
    validated_entries = validate_native_strong_entries(
        entries, phase="evidence-validation"
    )
    closure = _native_closure_from_strong_entries(validated_entries)
    closure_raw = canonical_bytes(closure)
    expected_closure = expected_native_binding()["closure"]
    mount_topology = validate_native_mount_topology(
        value.get("mount_topology") if isinstance(value, dict) else None,
        roots=closure["roots"],
    )
    require_strong_devices_match_mount_topology(
        validated_entries,
        mount_topology,
        phase="evidence-validation",
    )
    valid = (
        isinstance(value, dict)
        and set(value)
        == {
            "closure",
            "entry_count",
            "entries",
            "entries_sha256",
            "format",
            "mount_topology",
            "phase",
            "status",
        }
        and value.get("format") == "expose-native-strong-scan-v1"
        and value.get("phase") == expected_phase
        and value.get("status") == "PASS"
        and value.get("entry_count") == len(validated_entries)
        and value.get("entries_sha256")
        == sha256_bytes(canonical_bytes(validated_entries))
        and value.get("mount_topology") == mount_topology
        and value.get("closure") == expected_closure
        and len(closure_raw) == expected_closure["byte_size"]
        and sha256_bytes(closure_raw) == expected_closure["sha256"]
    )
    require(
        valid,
        "NATIVE_STRONG_BASELINE_EVIDENCE_INVALID",
        "evidence-validation",
        {"exact_v5_strong_baseline": True},
        {"value": value},
    )
    assert isinstance(value, dict)
    return dict(value)


def validate_native_presenter_superset_evidence(
    value: Any,
    *,
    immutable_union: Mapping[str, Any],
    baseline_record: Mapping[str, Any],
    archive_declared_paths: Sequence[str],
    audit_paths: Sequence[str],
    path_prestate: Mapping[str, Any],
    path_delta: Mapping[str, Any],
    presenter_entries: Sequence[PresenterEntry],
    presenter_identities: Sequence[PackageIdentity],
    payload_authority: Mapping[str, Any],
    generated_attestation: Mapping[str, Any],
) -> dict[str, Any]:
    """Reconstruct and validate one physical post-presenter companion."""

    require(
        isinstance(immutable_union, dict),
        "NATIVE_PRESENTER_SUPERSET_EVIDENCE_INVALID",
        "evidence-validation",
        {"immutable_union": "object"},
        {"type": type(immutable_union).__name__},
    )
    # @ref LLP 0151#ubuntu-r4-presenter-superset-successor — legacy immutable
    # union records still name exact V5. This separate companion proves the
    # physical host is unchanged V5 plus only archive-derived payload objects
    # and the three reviewed generated outputs.
    baseline = validate_native_strong_scan_record(
        baseline_record, expected_phase="pre-presenter"
    )
    baseline_entries = baseline["entries"]
    baseline_mount_topology = baseline["mount_topology"]
    payload = validate_presenter_native_payload_authority(
        payload_authority, presenter_entries
    )
    generated = validate_generated_native_output_attestation(
        generated_attestation,
        payload,
        presenter_entries,
        presenter_identities,
    )
    validated_prestate = validate_presenter_path_snapshot_evidence(
        path_prestate, expected_paths=audit_paths
    )
    validated_delta = validate_presenter_path_delta_evidence(
        path_delta,
        before=validated_prestate,
        expected_paths=audit_paths,
    )
    generated_paths = sorted(
        rule["output"]["path"]
        for rule in GENERATED_NATIVE_OUTPUT_RULES
    )
    require(
        list(archive_declared_paths) == payload["archive_paths"]
        and list(audit_paths)
        == sorted(set(archive_declared_paths) | set(generated_paths)),
        "NATIVE_SUPERSET_AUDIT_UNIVERSE_INVALID",
        "evidence-validation",
        {
            "archive_paths": payload["archive_paths"],
            "generated_paths": generated_paths,
        },
        {
            "archive_paths": list(archive_declared_paths),
            "audit_paths": list(audit_paths),
        },
    )
    strong = value.get("strong_scan") if isinstance(value, dict) else None
    observed_raw = (
        strong.get("observed_entries")
        if isinstance(strong, dict)
        else None
    )
    observed_entries = validate_native_strong_entries(
        observed_raw, phase="evidence-validation"
    )
    require_strong_native_baseline_preserved(
        baseline_entries, observed_entries
    )
    expected_closure = _native_closure_from_strong_entries(
        baseline_entries
    )
    observed_closure = _native_closure_from_strong_entries(
        observed_entries
    )
    observed_mount_topology = validate_native_mount_topology(
        (
            strong.get("observed_mount_topology")
            if isinstance(strong, dict)
            else None
        ),
        roots=observed_closure["roots"],
    )
    require(
        observed_mount_topology == baseline_mount_topology,
        "NATIVE_SUPERSET_MOUNT_TOPOLOGY_CHANGED",
        "evidence-validation",
        baseline_mount_topology,
        observed_mount_topology,
    )
    require_strong_devices_match_mount_topology(
        observed_entries,
        observed_mount_topology,
        phase="evidence-validation",
    )
    expected_entries, _ = capture.validate_closure_manifest(
        expected_closure, require_physical_roots=False
    )
    observed_entries_by_reference, _ = capture.validate_closure_manifest(
        observed_closure, require_physical_roots=False
    )
    observed_additions = {
        reference: entry
        for reference, entry in observed_entries_by_reference.items()
        if reference not in expected_entries
    }
    payload_authority_by_path = {
        record["path"]: {
            "authority": "reviewed-deb-payload",
            "entry": record["entry"],
            "owners": record["owners"],
        }
        for record in payload["entries"]
    }
    for rule in GENERATED_NATIVE_OUTPUT_RULES:
        output = rule["output"]
        root_reference = _native_root_reference_for_path(
            output["path"], expected_closure["roots"]
        )
        require(
            root_reference is not None
            and output["path"] not in payload_authority_by_path,
            "NATIVE_SUPERSET_GENERATED_POLICY_INVALID",
            "evidence-validation",
            {"unique_generated_output": output["path"]},
            {"root_reference": root_reference},
        )
        assert root_reference is not None
        root, relative = root_reference
        payload_authority_by_path[output["path"]] = {
            "authority": "reviewed-generated-output",
            "entry": {
                "mode": output["mode"],
                "path": relative,
                "root": root,
                "sha256": output["sha256"],
                "size": output["size"],
                "type": "regular",
            },
            "owners": [rule["role"]],
        }
    baseline_by_reference = {
        _native_closure_reference(entry): entry
        for entry in baseline_entries
    }
    prestate_by_path = {
        record["path"]: record
        for record in validated_prestate["records"]
    }
    delta_by_path = {
        record["path"]: record for record in validated_delta["changes"]
    }
    generated_output_by_path = {
        record["output"]["path"]: record["output"]
        for record in generated["records"]
    }
    required_addition_references: set[str] = set()
    for path, authority in payload_authority_by_path.items():
        before = prestate_by_path.get(path)
        root_reference = _native_root_reference_for_path(
            path, observed_closure["roots"]
        )
        require(
            isinstance(before, dict)
            and root_reference is not None,
            "NATIVE_SUPERSET_AUTHORITY_PRESTATE_INVALID",
            "evidence-validation",
            {"path": path, "prestate_and_root": True},
            {"prestate": before, "root_reference": root_reference},
        )
        assert root_reference is not None
        reference = f"{root_reference[0]}:{root_reference[1]}"
        if before.get("exists") is False:
            required_addition_references.add(reference)
            continue
        require(
            authority["authority"] == "reviewed-deb-payload"
            and authority["entry"]["type"] == "directory"
            and baseline_by_reference.get(reference)
            is not None
            and _presenter_path_state_matches_strong(
                before,
                baseline_by_reference.get(reference),
                roots=expected_closure["roots"],
            )
            and _strong_native_closure_projection(
                baseline_by_reference[reference]
            )
            == authority["entry"],
            "NATIVE_SUPERSET_PREEXISTING_ARTIFACT_FORBIDDEN",
            "evidence-validation",
            {"preexisting_overlap": "exact_v5_directory_only"},
            {"path": path, "authority": authority, "before": before},
        )
    require(
        set(observed_additions) == required_addition_references,
        "NATIVE_SUPERSET_REQUIRED_ADDITION_SET_INVALID",
        "evidence-validation",
        {"references": sorted(required_addition_references)},
        {
            "missing": sorted(
                required_addition_references - set(observed_additions)
            ),
            "unexpected": sorted(
                set(observed_additions) - required_addition_references
            ),
        },
    )
    expected_added_entries: list[dict[str, Any]] = []
    observed_strong_by_reference = {
        _native_closure_reference(entry): entry
        for entry in observed_entries
    }
    require_generated_native_states_match_strong_scan(
        generated,
        observed_entries,
        roots=observed_closure["roots"],
        phase="evidence-validation",
    )
    baseline_inode_set = {
        (entry["device"], entry["inode"]) for entry in baseline_entries
    }
    for reference, entry in sorted(observed_additions.items()):
        absolute = _native_closure_absolute_path(
            entry, observed_closure["roots"]
        )
        authority = payload_authority_by_path.get(absolute)
        require(
            authority is not None and authority["entry"] == entry,
            "NATIVE_SUPERSET_ADDITION_AUTHORITY_INVALID",
            "evidence-validation",
            {"path": absolute, "reviewed_identity": entry},
            {"authority": authority},
        )
        strong_entry = observed_strong_by_reference.get(reference)
        delta_change = delta_by_path.get(absolute)
        require(
            isinstance(strong_entry, dict)
            and isinstance(delta_change, dict)
            and delta_change.get("change") == "added"
            and _presenter_path_state_matches_strong(
                delta_change.get("after"),
                strong_entry,
                roots=observed_closure["roots"],
            )
            and strong_entry.get("uid") == 0
            and strong_entry.get("gid") == 0
            and strong_entry.get("xattrs") == []
            and (
                strong_entry.get("type") == "directory"
                or strong_entry.get("nlink") == 1
            )
            and (
                strong_entry.get("device"),
                strong_entry.get("inode"),
            )
            not in baseline_inode_set,
            "NATIVE_SUPERSET_ADDITION_METADATA_INVALID",
            "evidence-validation",
            {
                "uid": 0,
                "gid": 0,
                "xattrs": [],
                "new_inode": True,
            },
            {"entry": strong_entry},
        )
        if authority["authority"] == "reviewed-generated-output":
            require(
                _presenter_path_state_matches_strong(
                    generated_output_by_path.get(absolute),
                    strong_entry,
                    roots=observed_closure["roots"],
                ),
                "NATIVE_SUPERSET_GENERATED_INODE_JOIN_INVALID",
                "evidence-validation",
                {
                    "generated_output": absolute,
                    "strong_inode_identity": "exact",
                },
                {
                    "attestation": generated_output_by_path.get(absolute),
                    "strong_entry": strong_entry,
                },
            )
        expected_added_entries.append(
            {
                "absolute_path": absolute,
                "authority": authority["authority"],
                "entry": entry,
                "owners": authority["owners"],
            }
        )
    native_delta_additions = {
        change["path"]
        for change in validated_delta["changes"]
        if _native_root_reference_for_path(
            change["path"], expected_closure["roots"]
        )
        is not None
        and change["change"] == "added"
    }
    forbidden_native_delta = [
        change["path"]
        for change in validated_delta["changes"]
        if _native_root_reference_for_path(
            change["path"], expected_closure["roots"]
        )
        is not None
        and change["change"] != "added"
    ]
    expected_added_paths = {
        record["absolute_path"] for record in expected_added_entries
    }
    require(
        not forbidden_native_delta
        and native_delta_additions == expected_added_paths,
        "NATIVE_SUPERSET_DELTA_JOIN_INVALID",
        "evidence-validation",
        {"native_delta": sorted(expected_added_paths)},
        {
            "additions": sorted(native_delta_additions),
            "forbidden": sorted(forbidden_native_delta),
        },
    )
    expected_closure_raw = canonical_bytes(expected_closure)
    observed_closure_raw = canonical_bytes(observed_closure)
    approved_closure = expected_native_binding()["closure"]
    observed_closure_record = {
        "byte_size": len(observed_closure_raw),
        "format": "exact-native-toolchain-closure-v1",
        "sha256": sha256_bytes(observed_closure_raw),
        "storage_pointer": (
            "cas://native-toolchain/sha256/"
            f"{sha256_bytes(observed_closure_raw)}"
        ),
    }
    host_relative = (
        f"native-toolchains/{UBUNTU_HOST_ID}.v1.json"
    )
    host_path = REPOSITORY_ROOT / INPUT_ROOT / host_relative
    host_raw = verify_identity(
        host_path,
        *INPUT_FILE_IDENTITIES[host_relative],
        "Ubuntu native host manifest",
    )
    expected_host = parse_json(
        host_raw, "Ubuntu native host manifest"
    )
    observed_host = {
        **expected_host,
        "closure": observed_closure_record,
    }
    immutable_raw = canonical_bytes(immutable_union)
    expected_policy = (
        "exact V5 baseline plus prederived reviewed payload entries "
        "and three exact generated outputs; no baseline replacement, "
        "removal, hardlink, foreign owner, or unattributed addition"
    )
    expected_presenter = {
        "after_snapshot_sha256":
            validated_delta["after_snapshot_sha256"],
        "before_snapshot_sha256":
            validated_delta["before_snapshot_sha256"],
        "archive_declared_path_count": len(archive_declared_paths),
        "audit_path_count": len(audit_paths),
        "delta_sha256": sha256_bytes(canonical_bytes(validated_delta)),
        "generated_attestation_sha256": sha256_bytes(
            canonical_bytes(generated)
        ),
        "payload_authority_sha256": sha256_bytes(
            canonical_bytes(payload)
        ),
    }
    expected_strong = {
        "baseline_entry_count": len(baseline_entries),
        "baseline_entries_sha256": sha256_bytes(
            canonical_bytes(baseline_entries)
        ),
        "baseline_mount_topology": baseline_mount_topology,
        "first_entries_sha256": sha256_bytes(
            canonical_bytes(observed_entries)
        ),
        "observed_entries": observed_entries,
        "observed_entry_count": len(observed_entries),
        "observed_entries_sha256": sha256_bytes(
            canonical_bytes(observed_entries)
        ),
        "observed_mount_topology": observed_mount_topology,
        "second_entries_sha256": sha256_bytes(
            canonical_bytes(observed_entries)
        ),
    }
    valid = (
        isinstance(value, dict)
        and set(value)
        == {
            "added_entries",
            "added_entry_count",
            "approved_closure",
            "baseline_entry_count",
            "format",
            "host_static_sha256",
            "immutable_union_sha256",
            "observed_closure",
            "observed_entry_count",
            "observed_host_sha256",
            "policy",
            "presenter",
            "reattested_at",
            "status",
            "strong_scan",
        }
        and value.get("format")
        == "expose-native-presenter-superset-v1"
        and value.get("status") == "PASS"
        and value.get("approved_closure") == approved_closure
        and value.get("baseline_entry_count") == len(expected_entries)
        and value.get("added_entries") == expected_added_entries
        and value.get("added_entry_count") == len(expected_added_entries)
        and value.get("observed_entry_count")
        == len(observed_entries_by_reference)
        and value.get("observed_closure") == observed_closure_record
        and value.get("host_static_sha256")
        == sha256_bytes(
            canonical_bytes(_native_host_without_closure(expected_host))
        )
        and value.get("observed_host_sha256")
        == sha256_bytes(canonical_bytes(observed_host))
        and value.get("policy") == expected_policy
        and value.get("presenter") == expected_presenter
        and value.get("strong_scan") == expected_strong
        and value.get("immutable_union_sha256")
        == sha256_bytes(immutable_raw)
        and value.get("reattested_at")
        == immutable_union.get("reattested_at")
        and immutable_union.get("native") == expected_native_binding()
        and len(expected_closure_raw) == approved_closure["byte_size"]
        and sha256_bytes(expected_closure_raw)
        == approved_closure["sha256"]
    )
    require(
        valid,
        "NATIVE_PRESENTER_SUPERSET_EVIDENCE_INVALID",
        "evidence-validation",
        {"reconstructable_exact_post_presenter_superset": True},
        {"value": value},
    )
    assert isinstance(value, dict)
    return dict(value)


def expected_implementation_identities(
    repository: Any, *, expected_expose_commit: str
) -> dict[str, dict[str, Any]]:
    """Derive portable controller identities from admitted commit objects."""

    require(
        repository.commit == expected_expose_commit,
        "LLP0151_SOURCE_COMMIT_MISMATCH",
        "source-admission",
        {"Expose": {"commit": expected_expose_commit}},
        {"Expose": {"commit": repository.commit}},
    )
    result: dict[str, dict[str, Any]] = {}
    for name, relative_path in IMPLEMENTATION_SOURCE_PATHS.items():
        relative = relative_path.as_posix()
        blob = repository.blob_id(relative)
        try:
            committed = repository.command(
                "cat-file", "blob", blob, maximum=MAX_INPUT_BYTES
            )
        except Exception as exc:
            fail(
                "IMPLEMENTATION_SOURCE_BINDING_MISMATCH",
                "source-admission",
                {"name": name, "committed_at_admitted_source": True},
                {"error": str(exc)[:MAX_ERROR_BYTES]},
            )
        require(
            acquire.git_blob_sha1(committed) == blob,
            "IMPLEMENTATION_SOURCE_BINDING_MISMATCH",
            "source-admission",
            {"name": name, "git_blob": blob},
            {
                "name": name,
                "committed_git_blob": acquire.git_blob_sha1(committed),
            },
        )
        result[name] = {
            "git_blob": blob,
            "path": relative,
            "sha256": sha256_bytes(committed),
            "size": len(committed),
        }
    return result


def implementation_identities(repository: Any) -> dict[str, dict[str, Any]]:
    """Bind live deciding Python bytes to portable admitted identities."""

    # @ref LLP 0151#routine-successor-transaction-binding — source authority
    # covers the runner only when the executing inode is the admitted path and
    # its bytes are the blob reachable from the source commit actually run.
    paths = {
        name: repository.root / relative
        for name, relative in IMPLEMENTATION_SOURCE_PATHS.items()
    }
    admitted_runner = paths["developer_runner"]
    require(
        SCRIPT_PATH == admitted_runner
        and SCRIPT_PATH.resolve(strict=True) == admitted_runner.resolve(strict=True)
        and not SCRIPT_PATH.is_symlink(),
        "IMPLEMENTATION_SOURCE_PATH_MISMATCH",
        "source-admission",
        {"executing_path": str(admitted_runner), "symlink": False},
        {
            "executing_path": str(SCRIPT_PATH),
            "resolved": str(SCRIPT_PATH.resolve(strict=True)),
        },
    )
    expected = expected_implementation_identities(
        repository, expected_expose_commit=repository.commit
    )
    result: dict[str, dict[str, Any]] = {}
    for name, path in paths.items():
        raw = read_regular(path, MAX_INPUT_BYTES, f"{name} implementation")
        observed_blob = acquire.git_blob_sha1(raw)
        require(
            observed_blob == expected[name]["git_blob"]
            and sha256_bytes(raw) == expected[name]["sha256"]
            and len(raw) == expected[name]["size"],
            "IMPLEMENTATION_SOURCE_BINDING_MISMATCH",
            "source-admission",
            {
                "name": name,
                "path": expected[name]["path"],
                "live_bytes_equal_committed_blob": True,
            },
            {
                "live_git_blob": observed_blob,
                "path": expected[name]["path"],
            },
        )
        result[name] = dict(expected[name])
    require(
        result["acquire"]["sha256"] == ACQUIRE_PROGRAM_SHA256
        and result["acquire"]["size"] == ACQUIRE_PROGRAM_SIZE
        and result["capture_toolchain"]["sha256"] == CAPTURE_PROGRAM_SHA256
        and result["capture_toolchain"]["size"] == CAPTURE_PROGRAM_SIZE,
        "VERIFIER_IMPLEMENTATION_CHANGED",
        "verifier-bootstrap",
        {
            "acquire": {
                "sha256": ACQUIRE_PROGRAM_SHA256,
                "size": ACQUIRE_PROGRAM_SIZE,
            },
            "capture_toolchain": {
                "sha256": CAPTURE_PROGRAM_SHA256,
                "size": CAPTURE_PROGRAM_SIZE,
            },
        },
        result,
    )
    return result


@dataclass(frozen=True, order=True)
class PresenterEntry:
    filename: str
    sha256: str
    size: int


@dataclass(frozen=True, order=True)
class PackageIdentity:
    package: str
    version: str
    architecture: str
    filename: str = ""


@dataclass(frozen=True)
class AptPolicyPaths:
    archives: Path
    bootstrap: Path
    config: Path
    config_parts: Path
    dpkg: Path
    lists: Path
    log: Path
    netrc: Path
    netrc_parts: Path
    preferences: Path
    preferences_parts: Path
    sources: Path
    source_parts: Path


@dataclass(frozen=True)
class ParsedAptPlan:
    identities: tuple[PackageIdentity, ...]
    not_upgraded: int


@dataclass(frozen=True)
class BuildToolchain:
    paths: Mapping[str, Path]
    roots: Mapping[str, Path]
    identities: Mapping[str, Mapping[str, Any]]

    def evidence(self) -> dict[str, Any]:
        return {
            "identities": {
                key: dict(value) for key, value in sorted(self.identities.items())
            },
            "paths": {key: str(value) for key, value in sorted(self.paths.items())},
            "roots": {key: str(value) for key, value in sorted(self.roots.items())},
        }


def admit_build_toolchain(
    expose_root: Path, *, physical: bool
) -> BuildToolchain:
    """Derive build bytes only from the hash-pinned V5 Ubuntu host manifest."""

    relative = (
        "native-toolchains/"
        f"{UBUNTU_HOST_ID}.v1.json"
    )
    raw = verify_identity(
        expose_root / INPUT_ROOT / relative,
        *INPUT_FILE_IDENTITIES[relative],
        "Ubuntu native host manifest",
    )
    host = parse_json(raw, "Ubuntu native host manifest")
    tool_records = host.get("tools") if isinstance(host, dict) else None
    root_records = host.get("roots") if isinstance(host, dict) else None
    required = {
        "archiver",
        "c_compiler",
        "cargo",
        "cxx_compiler",
        "linker",
        "pkg_config",
        "ranlib",
        "rustc",
    }
    require(
        isinstance(tool_records, list)
        and len(tool_records) == len(required)
        and all(
            isinstance(item, dict)
            and isinstance(item.get("name"), str)
            and isinstance(item.get("declared_path"), str)
            and isinstance(item.get("sha256"), str)
            for item in tool_records
        )
        and {item["name"] for item in tool_records} == required
        and isinstance(root_records, dict)
        and all(isinstance(key, str) and isinstance(value, str) for key, value in root_records.items()),
        "BUILD_TOOLCHAIN_MANIFEST_INVALID",
        "native-toolchain-verification",
        {"tool_names": sorted(required), "roots": "mapping"},
        {"tools": tool_records, "roots_type": type(root_records).__name__},
    )
    paths: dict[str, Path] = {}
    roots: dict[str, Path] = {}
    identities: dict[str, dict[str, Any]] = {}
    for name, value in sorted(root_records.items()):
        path = Path(value)
        require(
            path.is_absolute() and Path(os.path.normpath(str(path))) == path,
            "BUILD_TOOLCHAIN_PATH_INVALID",
            "native-toolchain-verification",
            {"absolute_normalized": True},
            {"name": name, "path": value},
        )
        roots[name] = path
    for record in tool_records:
        name = record["name"]
        path = Path(record["declared_path"])
        require(
            path.is_absolute()
            and Path(os.path.normpath(str(path))) == path
            and re.fullmatch(r"[0-9a-f]{64}", record["sha256"]) is not None,
            "BUILD_TOOLCHAIN_PATH_INVALID",
            "native-toolchain-verification",
            {"name": name, "absolute_normalized": True, "sha256": "lower-hex"},
            {"path": str(path), "sha256": record.get("sha256")},
        )
        identity = {
            "declared_path": str(path),
            "resolved_entry": record.get("resolved_entry"),
            "sha256": record["sha256"],
            "version_output": record.get("version_output"),
        }
        if physical:
            try:
                resolved = path.resolve(strict=True)
                metadata = resolved.stat()
            except OSError as exc:
                fail(
                    "BUILD_TOOL_UNAVAILABLE",
                    "native-toolchain-verification",
                    {"name": name, "available": True},
                    {"path": str(path), "error": str(exc)[:MAX_ERROR_BYTES]},
                )
            observed_sha256 = (
                sha256_bytes(
                    read_regular(
                        resolved,
                        MAX_INPUT_BYTES,
                        f"native build tool {name}",
                    )
                )
                if resolved.is_file()
                else None
            )
            require(
                resolved.is_file()
                and stat.S_ISREG(metadata.st_mode)
                and os.access(resolved, os.X_OK)
                and observed_sha256 == record["sha256"],
                "BUILD_TOOL_IDENTITY_MISMATCH",
                "native-toolchain-verification",
                {"name": name, "sha256": record["sha256"], "executable": True},
                {
                    "path": str(path),
                    "resolved_path": str(resolved),
                    "sha256": observed_sha256,
                },
            )
            identity["resolved_path"] = str(resolved)
            identity["size"] = metadata.st_size
        paths[name] = path
        identities[name] = identity
    return BuildToolchain(paths=paths, roots=roots, identities=identities)


def parse_presenter_manifest(raw: bytes) -> tuple[dict[str, str], tuple[PresenterEntry, ...]]:
    """Parse the whole reviewed manifest before package bytes are admitted.

    @ref LLP 0147#fixed-inputs — package identity comes from reviewed hashes;
    cache filenames are locators, not Debian version authority.
    """

    require(
        raw.endswith(b"\n") and b"\r" not in raw and b"\0" not in raw,
        "PRESENTER_MANIFEST_FRAMING_INVALID",
        "presenter-manifest-verification",
        {"terminated_lf": True, "forbidden_controls": False},
        {"terminated_lf": raw.endswith(b"\n")},
    )
    try:
        lines = raw.decode("ascii").splitlines()
    except UnicodeDecodeError as exc:
        fail(
            "PRESENTER_MANIFEST_NOT_ASCII",
            "presenter-manifest-verification",
            {"ascii": True},
            {"error": str(exc)},
        )
    require(
        len(lines) == 5 + PRESENTER_ENTRY_COUNT,
        "PRESENTER_MANIFEST_LINE_COUNT",
        "presenter-manifest-verification",
        {"lines": 5 + PRESENTER_ENTRY_COUNT},
        {"lines": len(lines)},
    )
    headers: dict[str, str] = {}
    for line in lines[:5]:
        require(
            line.count("=") == 1,
            "PRESENTER_HEADER_INVALID",
            "presenter-manifest-verification",
            {"key_value": True},
            {"line": line},
        )
        key, value = line.split("=", 1)
        require(
            key not in headers and key and value,
            "PRESENTER_HEADER_DUPLICATE",
            "presenter-manifest-verification",
            {"unique_nonempty": True},
            {"key": key},
        )
        headers[key] = value
    expected_headers = {
        "format": PRESENTER_FORMAT,
        "source_host": "expo-build-450b",
        "source_run": "20260725T051642Z-ubuntu-24.04",
        "entry_count": str(PRESENTER_ENTRY_COUNT),
        "payload_bytes": str(PRESENTER_PAYLOAD_BYTES),
    }
    require(
        headers == expected_headers,
        "PRESENTER_HEADER_MISMATCH",
        "presenter-manifest-verification",
        expected_headers,
        headers,
    )
    entries: list[PresenterEntry] = []
    for line in lines[5:]:
        match = MANIFEST_ENTRY.fullmatch(line)
        require(
            match is not None,
            "PRESENTER_ENTRY_INVALID",
            "presenter-manifest-verification",
            {"canonical_entry": True},
            {"line": line[:256]},
        )
        assert match is not None
        entries.append(
            PresenterEntry(
                filename=match.group(3),
                sha256=match.group(1),
                size=int(match.group(2)),
            )
        )
    require(
        [item.filename for item in entries]
        == sorted({item.filename for item in entries})
        and sum(item.size for item in entries) == PRESENTER_PAYLOAD_BYTES,
        "PRESENTER_ENTRY_SET_MISMATCH",
        "presenter-manifest-verification",
        {
            "sorted_unique": True,
            "count": PRESENTER_ENTRY_COUNT,
            "payload_bytes": PRESENTER_PAYLOAD_BYTES,
        },
        {
            "count": len(entries),
            "payload_bytes": sum(item.size for item in entries),
        },
    )
    return headers, tuple(entries)


def parse_deb_control(raw: bytes, filename: str) -> PackageIdentity:
    require(
        raw.endswith(b"\n") and b"\r" not in raw and b"\0" not in raw,
        "DEB_CONTROL_FRAMING_INVALID",
        "presenter-control-verification",
        {"filename": filename, "terminated": True},
        {"terminated": raw.endswith(b"\n")},
    )
    try:
        lines = raw.decode("ascii").splitlines()
    except UnicodeDecodeError as exc:
        fail(
            "DEB_CONTROL_NOT_ASCII",
            "presenter-control-verification",
            {"filename": filename, "ascii": True},
            {"error": str(exc)},
        )
    fields: dict[str, str] = {}
    for line in lines:
        require(
            ": " in line,
            "DEB_CONTROL_LINE_INVALID",
            "presenter-control-verification",
            {"field_line": True},
            {"line": line[:256]},
        )
        key, value = line.split(": ", 1)
        require(
            key in {"Package", "Version", "Architecture"} and key not in fields,
            "DEB_CONTROL_FIELD_INVALID",
            "presenter-control-verification",
            {"fields": ["Architecture", "Package", "Version"]},
            {"field": key},
        )
        fields[key] = value
    require(
        set(fields) == {"Package", "Version", "Architecture"}
        and PACKAGE_NAME.fullmatch(fields.get("Package", "")) is not None
        and PACKAGE_VERSION.fullmatch(fields.get("Version", "")) is not None
        and PACKAGE_ARCH.fullmatch(fields.get("Architecture", "")) is not None,
        "DEB_CONTROL_IDENTITY_INVALID",
        "presenter-control-verification",
        {"valid_package_version_architecture": True},
        {"fields": fields},
    )
    return PackageIdentity(
        package=fields["Package"],
        version=fields["Version"],
        architecture=fields["Architecture"],
        filename=filename,
    )


class CommandExecutor:
    """Bounded subprocess executor with no inherited descriptors."""

    def run(
        self,
        argv: Sequence[str],
        *,
        environment: Mapping[str, str],
        cwd: Path,
        timeout: int = 1800,
        input_bytes: bytes | None = None,
    ) -> subprocess.CompletedProcess[bytes]:
        require(
            argv and all(isinstance(item, str) and "\0" not in item for item in argv),
            "COMMAND_ARGV_INVALID",
            "command-execution",
            {"valid_argv": True},
            {"argv": list(argv)},
        )
        require(
            input_bytes is None or len(input_bytes) <= MAX_ERROR_BYTES,
            "COMMAND_INPUT_OVERSIZED",
            "command-execution",
            {"maximum": MAX_ERROR_BYTES},
            {"bytes": len(input_bytes) if input_bytes is not None else 0},
        )
        try:
            input_options: dict[str, Any] = (
                {"input": input_bytes}
                if input_bytes is not None
                else {"stdin": subprocess.DEVNULL}
            )
            result = subprocess.run(
                list(argv),
                cwd=str(cwd),
                env=dict(environment),
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                close_fds=True,
                check=False,
                timeout=timeout,
                **input_options,
            )
        except (OSError, subprocess.TimeoutExpired) as exc:
            fail(
                "COMMAND_UNAVAILABLE",
                "command-execution",
                {"argv": list(argv), "completed": True},
                {"error": str(exc)[:MAX_ERROR_BYTES]},
            )
        require(
            len(result.stdout) <= MAX_OUTPUT_BYTES
            and len(result.stderr) <= MAX_OUTPUT_BYTES,
            "COMMAND_OUTPUT_OVERSIZED",
            "command-execution",
            {"maximum": MAX_OUTPUT_BYTES},
            {"stdout": len(result.stdout), "stderr": len(result.stderr)},
        )
        return result


@dataclass(frozen=True)
class BoundaryCommandResult:
    argv: tuple[str, ...]
    boundary: dict[str, Any]
    returncode: int
    stderr: bytes
    stdout: bytes
    unit: str
    unit_properties: dict[str, Any]


def boundary_command_environment(
    environment: Mapping[str, str], unit: str
) -> dict[str, str]:
    supplied = [
        key
        for key in (
            TRANSIENT_UNIT_ENV,
            PREDECESSOR_TRANSIENT_UNIT_ENV,
            EARLIER_TRANSIENT_UNIT_ENV,
            INITIAL_TRANSIENT_UNIT_ENV,
            LEGACY_TRANSIENT_UNIT_ENV,
        )
        if key in environment
    ]
    require(
        not supplied and UNIT_PATTERN.fullmatch(unit) is not None,
        "BOUNDARY_ENVIRONMENT_RESERVED_KEY",
        "offline-boundary",
        {"caller_supplied_reserved_names": [], "unit": "canonical"},
        {
            "caller_supplied_reserved_names": supplied,
            "unit": unit,
        },
    )
    return {**dict(environment), TRANSIENT_UNIT_ENV: unit}


def transaction_unit(transaction: str, role: str) -> str:
    require(
        TRANSACTION_PATTERN.fullmatch(transaction) is not None
        and re.fullmatch(r"[a-z][a-z0-9-]*", role) is not None,
        "TRANSACTION_UNIT_INVALID",
        "offline-boundary",
        {"transaction": "16-lower-hex", "role": "canonical"},
        {"transaction": transaction, "role": role},
    )
    unit = f"expose-llp0151-r4-{transaction}-{role}"
    require(
        UNIT_PATTERN.fullmatch(unit) is not None,
        "TRANSACTION_UNIT_INVALID",
        "offline-boundary",
        {"canonical_unit": True},
        {"unit": unit},
    )
    return unit


def transaction_from_root_control(path: str) -> str:
    match = ROOT_CONTROL_PATH_PATTERN.fullmatch(path)
    require(
        match is not None,
        "TRANSACTION_ROOT_INVALID",
        "evidence-validation",
        {
            "root": str(
                ROOT_CONTROL_PARENT
                / f"{ROOT_CONTROL_PREFIX}<16-lower-hex>"
            )
        },
        {"root": path},
    )
    assert match is not None
    return match.group(1)


def validate_root_control_namespace_evidence(value: Any) -> tuple[Path, str]:
    """Admit the one root-control inode that names an R4 transaction."""

    path = value.get("path") if isinstance(value, dict) else None
    valid = (
        isinstance(value, dict)
        and set(value) == {"device", "inode", "mode", "path", "uid"}
        and _positive_integer(value.get("device"))
        and _positive_integer(value.get("inode"))
        and value.get("mode") == 0o711
        and value.get("uid") == 0
        and isinstance(path, str)
    )
    require(
        valid,
        "TRANSACTION_ROOT_IDENTITY_INVALID",
        "evidence-validation",
        {"root_owned_directory_mode": "0711", "exact_schema": True},
        {"root": value},
    )
    assert isinstance(path, str)
    # @ref LLP 0151#routine-successor-transaction-binding — the root-control
    # inode is the sole transaction authority; every transient unit is derived
    # from its token instead of accepting a merely well-formed unit suffix.
    transaction = transaction_from_root_control(path)
    return Path(path), transaction


class OfflineUnitExecutor:
    """Run one fixed command after an active-unit admission handshake.

    The service starts a private child that records its actual descriptor,
    address-family, namespace, PID, and executable identity, then blocks.
    Only after the root parent reads back the live systemd properties and
    validates that handshake does it create the release marker.

    @ref LLP 0147#offline-means-offline — readback precedes Cargo/session
    execution and ``--pipe`` is forbidden because it can make stdio sockets.
    """

    def __init__(
        self,
        *,
        systemd_run: Path,
        systemctl: Path,
        python: Path,
        executor: CommandExecutor | None = None,
    ) -> None:
        self.systemd_run = systemd_run
        self.systemctl = systemctl
        self.python = python
        self.executor = executor or CommandExecutor()

    def execute(
        self,
        *,
        unit: str,
        command: Sequence[str],
        environment: Mapping[str, str],
        cwd: Path,
        user: str,
        control_root: Path,
        timeout: int = 1800,
        immutable_protection: bool = False,
    ) -> BoundaryCommandResult:
        require(
            os.geteuid() == 0 and type(immutable_protection) is bool,
            "ROOT_ORCHESTRATOR_REQUIRED",
            "offline-boundary",
            {"effective_uid": 0, "immutable_protection": "boolean"},
            {
                "effective_uid": os.geteuid(),
                "immutable_protection": immutable_protection,
            },
        )
        account = pwd.getpwnam(user)
        command_environment = boundary_command_environment(environment, unit)
        python_resolved = self.python.resolve(strict=True)
        python_metadata = python_resolved.stat()
        python_identity = {
            "device": python_metadata.st_dev,
            "inode": python_metadata.st_ino,
            "path": str(python_resolved),
            "sha256": sha256_bytes(
                read_regular(
                    python_resolved,
                    MAX_INPUT_BYTES,
                    "boundary Python executable",
                )
            ),
        }
        require(
            not control_root.exists() and not control_root.is_symlink(),
            "BOUNDARY_CONTROL_REUSED",
            "offline-boundary",
            {"exists": False},
            {"path": str(control_root)},
        )
        # Root owns the release namespace. The build UID can read the fixed
        # payload and write only its child subdirectory, so another same-UID
        # process cannot create the release gate and start the command early.
        control_root.mkdir(mode=0o755)
        child_root = control_root / "child"
        child_root.mkdir(mode=0o700)
        os.chown(child_root, account.pw_uid, account.pw_gid)
        release_token = os.urandom(32).hex()
        payload = {
            "argv": list(command),
            "cwd": str(cwd),
            "environment": command_environment,
            "format": "expose-offline-boundary-payload-v2",
            "immutable_protection": immutable_protection,
            "release_token": release_token,
            "unit": unit,
        }
        payload_path = control_root / "payload.v2.json"
        write_exclusive(payload_path, canonical_bytes(payload), mode=0o444)
        stdout_path = control_root / "unit.stdout"
        stderr_path = control_root / "unit.stderr"
        write_exclusive(stdout_path, b"", mode=0o600)
        write_exclusive(stderr_path, b"", mode=0o600)
        child_argv = [
            str(self.python),
            "-I",
            str(SCRIPT_PATH),
            "_boundary-child",
            "--control-root",
            str(control_root),
        ]
        launch = systemd_unit_argv(
            self.systemd_run,
            unit,
            child_argv,
            user=user,
            stdout_path=stdout_path,
            stderr_path=stderr_path,
            immutable_protection=immutable_protection,
        )
        require(
            "--pipe" not in launch,
            "OFFLINE_BOUNDARY_PIPE_FORBIDDEN",
            "offline-boundary",
            {"pipe": False},
            {"argv": launch},
        )
        try:
            process = subprocess.Popen(
                launch,
                cwd=str(cwd),
                env={"LANG": "C", "LC_ALL": "C", "PATH": ""},
                stdin=subprocess.DEVNULL,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.PIPE,
                close_fds=True,
            )
        except OSError as exc:
            fail(
                "OFFLINE_UNIT_START_FAILED",
                "offline-boundary",
                {"unit": unit, "started": True},
                {"error": str(exc)[:MAX_ERROR_BYTES]},
            )
        try:
            result = self._complete_started_unit(
                process=process,
                unit=unit,
                command=command,
                user=user,
                cwd=cwd,
                control_root=control_root,
                child_root=child_root,
                # @ref LLP 0151#routine-successor-transaction-binding —
                # the live child, not the parent payload alone, binds the
                # exact APT_CONFIG-bearing environment at admission.
                environment_sha256=sha256_bytes(
                    canonical_bytes(command_environment)
                ),
                python_identity=python_identity,
                release_token=release_token,
                stdout_path=stdout_path,
                stderr_path=stderr_path,
                timeout=timeout,
                immutable_protection=immutable_protection,
            )
        except BaseException as operation_error:
            try:
                cleanup = self._cleanup_started_unit(process, unit, cwd)
            except BaseException as cleanup_error:
                fail(
                    "OFFLINE_UNIT_TEARDOWN_FAILED",
                    "offline-boundary-teardown",
                    {"unit": unit, "inactive_empty_reaped": True},
                    {
                        "operation_error": repr(operation_error)[:MAX_ERROR_BYTES],
                        "teardown_error": repr(cleanup_error)[:MAX_ERROR_BYTES],
                    },
                )
            if isinstance(operation_error, RunnerError):
                operation_error.observed = {
                    "failure": operation_error.observed,
                    "unit_teardown": cleanup,
                }
                raise
            fail(
                "OFFLINE_UNIT_OPERATION_UNEXPECTED",
                "offline-boundary",
                {"operation": "completed through a named boundary"},
                {
                    "operation_error": repr(operation_error)[:MAX_ERROR_BYTES],
                    "unit_teardown": cleanup,
                },
            )
        cleanup = self._cleanup_started_unit(process, unit, cwd)
        require(
            cleanup.get("status") == "PASS",
            "OFFLINE_UNIT_REQUIRED_FALLBACK_TEARDOWN",
            "offline-boundary-teardown",
            {"graceful": True},
            {"cleanup": cleanup},
        )
        return BoundaryCommandResult(
            argv=result.argv,
            boundary=result.boundary,
            returncode=result.returncode,
            stderr=result.stderr,
            stdout=result.stdout,
            unit=result.unit,
            unit_properties={**result.unit_properties, "teardown": cleanup},
        )

    def _complete_started_unit(
        self,
        *,
        process: subprocess.Popen[bytes],
        unit: str,
        command: Sequence[str],
        user: str,
        cwd: Path,
        control_root: Path,
        child_root: Path,
        environment_sha256: str,
        python_identity: Mapping[str, Any],
        release_token: str,
        stdout_path: Path,
        stderr_path: Path,
        timeout: int,
        immutable_protection: bool,
    ) -> BoundaryCommandResult:
        handshake_path = child_root / "boundary-handshake.v2.json"
        ready_path = child_root / "boundary-ready"
        deadline = time.monotonic() + min(timeout, 60)
        while not ready_path.exists():
            if process.poll() is not None:
                _, launcher_stderr = process.communicate()
                fail(
                    "OFFLINE_UNIT_EARLY_EXIT",
                    "offline-boundary",
                    {"unit": unit, "ready": True},
                    {
                        "exit": process.returncode,
                        "stderr": launcher_stderr[:MAX_ERROR_BYTES].decode(
                            "utf-8", "replace"
                        ),
                    },
                )
            if time.monotonic() >= deadline:
                fail(
                    "OFFLINE_UNIT_READY_TIMEOUT",
                    "offline-boundary",
                    {"unit": unit, "ready": True},
                    {"ready": False},
                )
            time.sleep(0.02)
        handshake = parse_json(
            read_regular(handshake_path, MAX_INPUT_BYTES, "boundary handshake"),
            "boundary handshake",
        )
        show = self.executor.run(
            systemctl_show_argv(
                self.systemctl,
                unit,
                immutable_protection=immutable_protection,
            ),
            environment={"LANG": "C", "LC_ALL": "C", "PATH": ""},
            cwd=cwd,
            timeout=30,
        )
        require(
            show.returncode == 0,
            "OFFLINE_UNIT_READBACK_FAILED",
            "offline-boundary",
            {"exit": 0},
            {
                "exit": show.returncode,
                "stderr": show.stderr[:MAX_ERROR_BYTES].decode("utf-8", "replace"),
            },
        )
        properties = parse_systemd_properties(
            show.stdout,
            user,
            unit,
            immutable_protection=immutable_protection,
        )
        main_pid = int(properties["MainPID"])
        validate_boundary_handshake(
            handshake,
            main_pid,
            unit,
            python_identity=python_identity,
            expected_environment_sha256=environment_sha256,
            immutable_protection=immutable_protection,
        )
        require(
            properties.get("ControlGroup") == handshake.get("cgroup_path"),
            "OFFLINE_BOUNDARY_CGROUP_MISMATCH",
            "offline-boundary",
            {"unit_and_child_cgroup_join": True},
            {
                "systemd": properties.get("ControlGroup"),
                "handshake": handshake.get("cgroup_path"),
            },
        )
        properties["parent_descriptor_readback"] = parent_descriptor_readback(
            main_pid
        )
        for label, output_path in (
            ("stdout", stdout_path),
            ("stderr", stderr_path),
        ):
            try:
                output_metadata = output_path.lstat()
            except OSError as exc:
                fail(
                    "OFFLINE_OUTPUT_SINK_UNAVAILABLE",
                    "offline-boundary",
                    {"label": label, "root_owned_regular": True},
                    {"error": str(exc)[:MAX_ERROR_BYTES]},
                )
            require(
                stat.S_ISREG(output_metadata.st_mode)
                and not output_path.is_symlink()
                and output_metadata.st_uid == 0,
                "OFFLINE_OUTPUT_SINK_UNSAFE",
                "offline-boundary",
                {"label": label, "root_owned_regular": True},
                {
                    "mode": stat.S_IFMT(output_metadata.st_mode),
                    "uid": output_metadata.st_uid,
                },
            )
        host_namespace = os.readlink("/proc/self/ns/net")
        child_namespace = os.readlink(f"/proc/{main_pid}/ns/net")
        require(
            child_namespace == handshake.get("network_namespace")
            and child_namespace != host_namespace,
            "OFFLINE_NAMESPACE_NOT_PRIVATE",
            "offline-boundary",
            {"different_from_host": True, "child": child_namespace},
            {
                "host": host_namespace,
                "child": child_namespace,
                "handshake": handshake.get("network_namespace"),
            },
        )
        # @ref LLP 0147#evidence-packet — retain the exact live identity inputs
        # used above so terminal validation can reconstruct the same offline
        # boundary rather than accepting a thinner receipt-local assertion.
        properties["boundary_python_identity"] = dict(python_identity)
        properties["host_network_namespace"] = host_namespace
        write_exclusive(
            control_root / "release",
            (release_token + "\n").encode("ascii"),
            mode=0o644,
        )
        try:
            _, launcher_stderr = process.communicate(timeout=timeout)
        except subprocess.TimeoutExpired:
            fail(
                "OFFLINE_COMMAND_TIMEOUT",
                "offline-boundary",
                {"unit": unit, "completed": True},
                {"completed": False},
            )
        result = parse_json(
            read_regular(
                child_root / "command-result.v1.json",
                MAX_INPUT_BYTES,
                "boundary command result",
            ),
            "boundary command result",
        )
        require(
            (child_root / "command-result-complete").is_file()
            and not (child_root / "command-result-complete").is_symlink(),
            "OFFLINE_COMMAND_RESULT_INCOMPLETE",
            "offline-boundary",
            {"completion_marker": True},
            {"completion_marker": False},
        )
        stdout = read_regular(stdout_path, MAX_OUTPUT_BYTES, "offline unit stdout")
        stderr = read_regular(stderr_path, MAX_OUTPUT_BYTES, "offline unit stderr")
        require(
            result.get("returncode") == process.returncode
            and result.get("argv") == list(command),
            "OFFLINE_COMMAND_RESULT_MISMATCH",
            "offline-boundary",
            {"argv": list(command), "returncode": process.returncode},
            {"result": result},
        )
        return BoundaryCommandResult(
            argv=tuple(command),
            boundary=handshake,
            returncode=int(result["returncode"]),
            stderr=stderr + launcher_stderr,
            stdout=stdout,
            unit=unit,
            unit_properties=properties,
        )

    def _cleanup_started_unit(
        self, process: subprocess.Popen[bytes], unit: str, cwd: Path
    ) -> dict[str, Any]:
        """Stop the exact unit, reap its launcher, and prove it is empty."""

        stop_exit: int | None = None
        stop_stderr = ""
        fallback: list[dict[str, Any]] = []
        try:
            stop = self.executor.run(
                [str(self.systemctl), "stop", unit],
                environment={"LANG": "C", "LC_ALL": "C", "PATH": ""},
                cwd=cwd,
                timeout=30,
            )
            stop_exit = stop.returncode
            stop_stderr = stop.stderr[:MAX_ERROR_BYTES].decode(
                "utf-8", "replace"
            )
            stop_failed = stop.returncode != 0
        except BaseException as exc:
            stop_failed = True
            fallback.append(
                {"action": "stop", "error": repr(exc)[:MAX_ERROR_BYTES]}
            )

        if process.poll() is None:
            try:
                process.communicate(timeout=30)
            except subprocess.TimeoutExpired:
                process.kill()
                process.wait(timeout=30)
                fallback.append(
                    {
                        "action": "launcher-SIGKILL",
                        "reason": "launcher-reap-timeout",
                    }
                )
        expected_control_group = f"/system.slice/{unit}.service"
        terminal_properties = {
            "ActiveState": "inactive",
            "ControlGroup": "",
            "LoadState": "not-found",
            "MainPID": "0",
            "SubState": "dead",
        }

        def targeted_kill_fallback() -> None:
            for signal_name in ("SIGTERM", "SIGKILL"):
                try:
                    signalled = self.executor.run(
                        [
                            str(self.systemctl),
                            "kill",
                            "--kill-whom=all",
                            f"--signal={signal_name}",
                            unit,
                        ],
                        environment={"LANG": "C", "LC_ALL": "C", "PATH": ""},
                        cwd=cwd,
                        timeout=30,
                    )
                    fallback.append(
                        {
                            "action": signal_name,
                            "exit": signalled.returncode,
                            "stderr": signalled.stderr[:MAX_ERROR_BYTES].decode(
                                "utf-8", "replace"
                            ),
                        }
                    )
                except BaseException as exc:
                    fallback.append(
                        {
                            "action": signal_name,
                            "error": repr(exc)[:MAX_ERROR_BYTES],
                        }
                    )

        def readback() -> dict[str, str]:
            show = self.executor.run(
                [
                    str(self.systemctl),
                    "show",
                    unit,
                    "--property=ActiveState",
                    "--property=ControlGroup",
                    "--property=LoadState",
                    "--property=MainPID",
                    "--property=SubState",
                ],
                environment={"LANG": "C", "LC_ALL": "C", "PATH": ""},
                cwd=cwd,
                timeout=30,
            )
            require(
                show.returncode == 0,
                "OFFLINE_UNIT_TEARDOWN_READBACK_FAILED",
                "offline-boundary-teardown",
                {"unit": unit, "readback": True},
                {
                    "exit": show.returncode,
                    "stderr": show.stderr.decode(
                        "utf-8", "replace"
                    )[:MAX_ERROR_BYTES],
                },
            )
            try:
                lines = show.stdout.decode("ascii").splitlines()
            except UnicodeDecodeError as exc:
                fail(
                    "OFFLINE_UNIT_TEARDOWN_READBACK_INVALID",
                    "offline-boundary-teardown",
                    {"ascii": True},
                    {"error": str(exc)[:MAX_ERROR_BYTES]},
                )
            fields: dict[str, str] = {}
            for line in lines:
                require(
                    line.count("=") == 1,
                    "OFFLINE_UNIT_TEARDOWN_READBACK_INVALID",
                    "offline-boundary-teardown",
                    {"key_value": True},
                    {"line": line},
                )
                key, value = line.split("=", 1)
                require(
                    key not in fields,
                    "OFFLINE_UNIT_TEARDOWN_READBACK_INVALID",
                    "offline-boundary-teardown",
                    {"unique_fields": True},
                    {"duplicate": key},
                )
                fields[key] = value
            return fields

        try:
            pre_reset_fields = readback()
        except BaseException as exc:
            if not stop_failed:
                raise
            fallback.append(
                {
                    "action": "post-stop-readback",
                    "error": repr(exc)[:MAX_ERROR_BYTES],
                }
            )
            targeted_kill_fallback()
            pre_reset_fields = readback()
        else:
            # @ref LLP 0147#offline-means-offline — systemd may garbage
            # collect a completed transient unit before `systemctl stop`
            # observes it.  Only the exact terminal readback can discharge a
            # nonzero stop without targeted kill fallback.
            if stop_failed and pre_reset_fields != terminal_properties:
                targeted_kill_fallback()
                pre_reset_fields = readback()

        if stop_exit == 0:
            stop_disposition = "stopped"
        elif (
            stop_exit is not None
            and not fallback
            and pre_reset_fields == terminal_properties
        ):
            stop_disposition = "already-unloaded"
        else:
            stop_disposition = "fallback"
        require(
            set(pre_reset_fields)
            == {
                "ActiveState",
                "ControlGroup",
                "LoadState",
                "MainPID",
                "SubState",
            }
            and pre_reset_fields.get("LoadState") in {"loaded", "not-found"}
            and pre_reset_fields.get("ActiveState")
            in {"inactive", "failed"}
            and pre_reset_fields.get("MainPID") == "0"
            and isinstance(pre_reset_fields.get("SubState"), str)
            and bool(pre_reset_fields["SubState"])
            and pre_reset_fields["ControlGroup"]
            in {"", expected_control_group}
            and (
                pre_reset_fields["LoadState"] != "not-found"
                or (
                    pre_reset_fields["ActiveState"] == "inactive"
                    and pre_reset_fields["ControlGroup"] == ""
                    and pre_reset_fields["SubState"] == "dead"
                )
            ),
            "OFFLINE_UNIT_NOT_EMPTY",
            "offline-boundary-teardown",
            {
                "active": False,
                "MainPID": "0",
                "load_state": ["loaded", "not-found"],
                "control_group": ["", expected_control_group],
            },
            {"properties": pre_reset_fields},
        )
        reset_exit: int | None = None
        if pre_reset_fields["LoadState"] == "loaded":
            reset = self.executor.run(
                [str(self.systemctl), "reset-failed", unit],
                environment={"LANG": "C", "LC_ALL": "C", "PATH": ""},
                cwd=cwd,
                timeout=30,
            )
            reset_exit = reset.returncode
            require(
                reset.returncode == 0,
                "OFFLINE_UNIT_RESET_FAILED",
                "offline-boundary-teardown",
                {"unit": unit, "exit": 0},
                {
                    "exit": reset.returncode,
                    "stderr": reset.stderr[:MAX_ERROR_BYTES].decode(
                        "utf-8", "replace"
                    ),
                },
            )
            reset_disposition = "loaded-unit-reset"
            fields = readback()
        else:
            reset_disposition = "already-unloaded"
            # @ref LLP 0147#evidence-packet — pre-reset and terminal readback
            # are distinct evidence records even when systemd has already
            # released the transient unit.  Keep the five-field readback
            # immutable when the recursive cgroup inventory is added below.
            fields = dict(pre_reset_fields)
        require(
            fields == terminal_properties,
            "OFFLINE_UNIT_NOT_UNLOADED",
            "offline-boundary-teardown",
            terminal_properties,
            {"properties": fields},
        )
        # @ref LLP 0147#offline-means-offline — systemd 255 clears
        # ControlGroup after releasing a transient unit.  The live handshake
        # already binds the exact unit cgroup; teardown must inspect that
        # derived path even when the post-stop property is empty.
        cgroup_root = (
            Path("/sys/fs/cgroup")
            / expected_control_group.removeprefix("/")
        )
        (
            cgroup_path_present,
            cgroup_members,
        ) = snapshot_cgroup_members(cgroup_root)
        require(
            all(not values for values in cgroup_members.values()),
            "OFFLINE_UNIT_CGROUP_NOT_EMPTY",
            "offline-boundary-teardown",
            {"descendant_members": {}},
            {"members": cgroup_members},
        )
        fields["CGroupMembers"] = cgroup_members
        return {
            "cgroup_path": str(cgroup_root),
            "cgroup_path_present": cgroup_path_present,
            "fallback": fallback,
            "launcher_reaped": process.poll() is not None,
            "pre_reset_properties": pre_reset_fields,
            "properties": fields,
            "reset_disposition": reset_disposition,
            "reset_exit": reset_exit,
            "status": "PASS" if not fallback else "FALLBACK_COMPLETE",
            "stop_disposition": stop_disposition,
            "stop_exit": stop_exit,
            "stop_stderr": stop_stderr,
        }


def execute_boundary_child(options: argparse.Namespace) -> int:
    control = canonical_root(options.control_root, "boundary control", existing=True)
    child = canonical_root(control / "child", "boundary child output", existing=True)
    payload = parse_json(
        read_regular(control / "payload.v2.json", MAX_INPUT_BYTES, "boundary payload"),
        "boundary payload",
    )
    require(
        isinstance(payload, dict)
        and set(payload)
        == {
            "argv",
            "cwd",
            "environment",
            "format",
            "immutable_protection",
            "release_token",
            "unit",
        }
        and isinstance(payload["argv"], list)
        and payload["argv"]
        and all(isinstance(item, str) and "\0" not in item for item in payload["argv"])
        and isinstance(payload["environment"], dict)
        and all(
            isinstance(key, str)
            and isinstance(value, str)
            and "\0" not in key + value
            for key, value in payload["environment"].items()
        )
        and type(payload["immutable_protection"]) is bool
        and payload["format"] == "expose-offline-boundary-payload-v2"
        and UNIT_PATTERN.fullmatch(payload["unit"]) is not None
        and re.fullmatch(r"[0-9a-f]{64}", payload["release_token"]) is not None,
        "BOUNDARY_PAYLOAD_INVALID",
        "offline-boundary",
        {"valid": True},
        {"payload": payload},
    )
    identity = read_process_identity(os.getpid(), payload["unit"])
    # @ref LLP 0151#routine-successor-transaction-binding — the fresh child
    # records the exact R4 protection mode rather than inheriting an unbound
    # package-boundary assertion from a predecessor transaction.
    # @ref LLP 0147#offline-means-offline — command release follows live child
    # capability, descriptor, socket, namespace, and cgroup proof.
    ready = {
        "address_families": address_family_probe(),
        "cgroup_path": identity.cgroup_path,
        "executable": identity.executable,
        "executable_device": identity.executable_device,
        "executable_inode": identity.executable_inode,
        "executable_sha256": identity.executable_sha256,
        "environment_sha256": sha256_bytes(
            canonical_bytes(payload["environment"])
        ),
        "format": "expose-offline-boundary-handshake-v2",
        "immutable_capabilities": immutable_capability_probe(
            payload["immutable_protection"]
        ),
        "network_namespace": os.readlink("/proc/self/ns/net"),
        "nonstdio_descriptors": inherited_nonstdio_probe(),
        "pid": identity.pid,
        "process_group": identity.process_group,
        "start_ticks": identity.start_ticks,
        "stdio": inherited_descriptor_probe(),
        "unit": payload["unit"],
    }
    write_exclusive(child / "boundary-handshake.v2.json", canonical_bytes(ready))
    # Publish readiness only after the payload is durable; polling the payload
    # pathname itself could race the O_EXCL write before its body is complete.
    write_exclusive(child / "boundary-ready", b"ready\n")
    release = control / "release"
    deadline = time.monotonic() + 60
    while not release.exists():
        require(
            time.monotonic() < deadline,
            "BOUNDARY_RELEASE_TIMEOUT",
            "offline-boundary",
            {"released": True},
            {"released": False},
        )
        time.sleep(0.02)
    token = read_regular(release, 128, "boundary release")
    require(
        token == (payload["release_token"] + "\n").encode("ascii"),
        "BOUNDARY_RELEASE_MISMATCH",
        "offline-boundary",
        {"token": payload["release_token"]},
        {"sha256": sha256_bytes(token)},
    )
    result = subprocess.run(
        payload["argv"],
        cwd=payload["cwd"],
        env=payload["environment"],
        stdin=None,
        stdout=None,
        stderr=None,
        close_fds=True,
        check=False,
    )
    write_exclusive(
        child / "command-result.v1.json",
        canonical_bytes({"argv": payload["argv"], "returncode": result.returncode}),
    )
    write_exclusive(child / "command-result-complete", b"complete\n")
    return int(result.returncode)


def presenter_helper_environment() -> dict[str, str]:
    """Return the fixed ambient helper path required by Ubuntu dpkg-deb.

    @ref LLP 0147#fixed-inputs — dpkg-deb control fields remain the package
    identity authority, but its tar/rm helpers are ambient DeveloperPixelProof
    machinery and never upgrade complete-exec or LLP 0143 credit claims.
    """

    return {
        "LANG": "C",
        "LC_ALL": "C",
        "PATH": PRESENTER_HELPER_PATH,
    }


def presenter_package_environment() -> dict[str, str]:
    """Return the fixed root package/maintainer-script environment."""

    return {
        "DEBIAN_FRONTEND": "noninteractive",
        "HOME": "/root",
        "LANG": "C",
        "LC_ALL": "C",
        # Debian maintainer scripts resolve their package-owned helpers by
        # name. This fixed Ubuntu path is ambient developer-control state,
        # explicitly recorded without upgrading complete-exec claims.
        # @ref LLP 0147#fixed-inputs — presenter installation is not a V5
        # execution-closure admission and remains DeveloperPixelProof.
        "PATH": MAINTAINER_SCRIPT_PATH,
        "TZ": "UTC",
    }


def verify_presenter_payload(
    entries: Sequence[PresenterEntry],
    deb_root: Path,
    dpkg_deb: Path,
    executor: CommandExecutor,
) -> tuple[PackageIdentity, ...]:
    scanned = list(os.scandir(deb_root))
    invalid = sorted(
        item.name for item in scanned if not item.is_file(follow_symlinks=False)
    )
    require(
        not invalid,
        "PRESENTER_PAYLOAD_NONREGULAR_ENTRY",
        "presenter-control-verification",
        {"nonregular_entries": []},
        {"nonregular_entries": invalid},
    )
    observed_names = sorted(item.name for item in scanned)
    expected_names = [item.filename for item in entries]
    require(
        observed_names == expected_names,
        "PRESENTER_PAYLOAD_SET_MISMATCH",
        "presenter-control-verification",
        {"filenames": expected_names},
        {"filenames": observed_names},
    )
    identities: list[PackageIdentity] = []
    for entry in entries:
        path = deb_root / entry.filename
        raw = read_regular(path, entry.size, f"presenter package {entry.filename}")
        require(
            len(raw) == entry.size and sha256_bytes(raw) == entry.sha256,
            "PRESENTER_PACKAGE_IDENTITY_MISMATCH",
            "presenter-control-verification",
            {"filename": entry.filename, "size": entry.size, "sha256": entry.sha256},
            {"size": len(raw), "sha256": sha256_bytes(raw)},
        )
        result = executor.run(
            [
                str(dpkg_deb),
                "--field",
                str(path),
                "Package",
                "Version",
                "Architecture",
            ],
            environment=presenter_helper_environment(),
            cwd=deb_root,
            timeout=30,
        )
        require(
            result.returncode == 0,
            "DEB_CONTROL_READ_FAILED",
            "presenter-control-verification",
            {"filename": entry.filename, "exit": 0},
            {
                "exit": result.returncode,
                "stderr": result.stderr[:MAX_ERROR_BYTES].decode("utf-8", "replace"),
            },
        )
        identities.append(parse_deb_control(result.stdout, entry.filename))
    package_keys = [
        (item.package, item.version, item.architecture) for item in identities
    ]
    require(
        len(set(package_keys)) == len(package_keys)
        and len({item.package for item in identities}) == len(identities),
        "DEB_CONTROL_IDENTITY_DUPLICATE",
        "presenter-control-verification",
        {"unique": True},
        {"identities": package_keys},
    )
    return tuple(sorted(identities))


def stage_presenter_payload(
    entries: Sequence[PresenterEntry],
    source_root: Path,
    staged_root: Path,
) -> dict[str, Any]:
    """Copy the reviewed payload into a root-owned immutable install view."""

    require(
        os.geteuid() == 0
        and not staged_root.exists()
        and not staged_root.is_symlink()
        and staged_root.parent.is_dir(),
        "PRESENTER_STAGE_ROOT_INVALID",
        "presenter-staging",
        {"effective_uid": 0, "new_root": True},
        {"effective_uid": os.geteuid(), "path": str(staged_root)},
    )
    expected_names = [item.filename for item in entries]
    observed_names, _ = read_directory_with_metadata(
        source_root, "presenter payload source"
    )
    nonregular = sorted(
        name
        for name in observed_names
        if not stat.S_ISREG(
            regular_file_metadata(
                source_root / name,
                f"presenter source locator {name}",
            ).st_mode
        )
    )
    require(
        observed_names == expected_names and not nonregular,
        "PRESENTER_PAYLOAD_SET_MISMATCH",
        "presenter-staging",
        {"filenames": expected_names, "nonregular": []},
        {"filenames": observed_names, "nonregular": nonregular},
    )
    staged_root.mkdir(mode=0o700)
    records: list[dict[str, Any]] = []
    for entry in entries:
        raw = read_regular(
            source_root / entry.filename,
            entry.size,
            f"presenter source {entry.filename}",
        )
        require(
            len(raw) == entry.size and sha256_bytes(raw) == entry.sha256,
            "PRESENTER_PACKAGE_IDENTITY_MISMATCH",
            "presenter-staging",
            {"filename": entry.filename, "size": entry.size, "sha256": entry.sha256},
            {"size": len(raw), "sha256": sha256_bytes(raw)},
        )
        destination = staged_root / entry.filename
        write_exclusive(destination, raw, mode=0o444)
        staged_raw, metadata = read_regular_with_metadata(
            destination,
            entry.size,
            f"new staged presenter {entry.filename}",
        )
        require(
            stat.S_ISREG(metadata.st_mode)
            and staged_raw == raw
            and metadata.st_uid == 0
            and metadata.st_gid == 0
            and stat.S_IMODE(metadata.st_mode) == 0o444,
            "PRESENTER_STAGE_IDENTITY_CHANGED",
            "presenter-staging",
            {
                "regular": True,
                "uid": 0,
                "gid": 0,
                "mode": "0444",
                "nlink": 1,
            },
            {
                "gid": metadata.st_gid,
                "mode": f"{stat.S_IMODE(metadata.st_mode):04o}",
                "uid": metadata.st_uid,
            },
        )
        require(
            metadata.st_nlink == 1,
            "PRESENTER_STAGE_LINK_UNION_INVALID",
            "presenter-staging",
            {"filename": entry.filename, "nlink": 1},
            {"nlink": metadata.st_nlink},
        )
        records.append(
            {
                "device": metadata.st_dev,
                "filename": entry.filename,
                "gid": metadata.st_gid,
                "inode": metadata.st_ino,
                "mode": stat.S_IMODE(metadata.st_mode),
                "nlink": metadata.st_nlink,
                "sha256": entry.sha256,
                "size": entry.size,
                "uid": metadata.st_uid,
            }
        )
    inode_identities = {
        (item["device"], item["inode"]) for item in records
    }
    require(
        len(inode_identities) == len(records)
        and len({item["device"] for item in records}) == 1,
        "PRESENTER_STAGE_INODE_UNION_INVALID",
        "presenter-staging",
        {"unique_inodes": len(records), "single_device": True},
        {
            "records": len(records),
            "unique_inodes": len(inode_identities),
            "devices": sorted({item["device"] for item in records}),
        },
    )
    os.chmod(staged_root, 0o555)
    final_names, root_metadata = read_directory_with_metadata(
        staged_root, "staged presenter root final"
    )
    require(
        final_names == expected_names
        and root_metadata.st_uid == 0
        and root_metadata.st_gid == 0
        and stat.S_IMODE(root_metadata.st_mode) == 0o555,
        "PRESENTER_STAGE_ROOT_INVALID",
        "presenter-staging",
        {"exact_root_identity": True},
        {"filenames": final_names, "path": str(staged_root)},
    )
    parent = os.open(staged_root.parent, directory_flags())
    try:
        os.fsync(parent)
    finally:
        os.close(parent)
    return {
        "entry_count": len(records),
        "format": "expose-developer-presenter-staged-v2",
        "payload_bytes": sum(item["size"] for item in records),
        "records": records,
        "root": str(staged_root),
        "root_device": root_metadata.st_dev,
        "root_gid": root_metadata.st_gid,
        "root_inode": root_metadata.st_ino,
        "root_mode": "0555",
        "root_nlink": root_metadata.st_nlink,
        "root_uid": root_metadata.st_uid,
    }


def stage_pinned_presenter_controllers(
    controllers: Mapping[str, Mapping[str, Any]],
    staged_root: Path,
) -> tuple[dict[str, Path], dict[str, Any]]:
    """Copy the exact reviewed APT/dpkg tools into the transaction root."""

    require(
        os.geteuid() == 0
        and set(controllers) >= set(PINNED_PRESENTER_CONTROLLERS)
        and not staged_root.exists()
        and not staged_root.is_symlink()
        and staged_root.parent.is_dir(),
        "PRESENTER_CONTROLLER_STAGE_ROOT_INVALID",
        "controller-admission",
        {
            "effective_uid": 0,
            "controllers": sorted(PINNED_PRESENTER_CONTROLLERS),
            "new_root": True,
        },
        {
            "effective_uid": os.geteuid(),
            "controllers": sorted(controllers),
            "path": str(staged_root),
        },
    )
    staged_root.mkdir(mode=0o700)
    filenames = {
        "apt_get": "apt-get",
        "dpkg": "dpkg",
        "dpkg_deb": "dpkg-deb",
        "dpkg_query": "dpkg-query",
    }
    paths: dict[str, Path] = {}
    records: dict[str, Any] = {}
    for name, filename in sorted(filenames.items()):
        source_identity = dict(controllers[name])
        expected_profile = PINNED_PRESENTER_CONTROLLERS[name]
        expected_source = {
            key: expected_profile[key] for key in ("path", "sha256", "size")
        }
        require(
            source_identity == expected_source,
            "PRESENTER_CONTROLLER_IDENTITY_MISMATCH",
            "controller-admission",
            {"name": name, **expected_source},
            {"name": name, **source_identity},
        )
        source = Path(source_identity["path"])
        raw, source_metadata = read_regular_with_metadata(
            source,
            int(source_identity["size"]),
            f"pinned presenter controller {name}",
        )
        require(
            len(raw) == source_identity["size"]
            and sha256_bytes(raw) == source_identity["sha256"],
            "PRESENTER_CONTROLLER_IDENTITY_MISMATCH",
            "controller-admission",
            {"name": name, **expected_source},
            {
                "name": name,
                "path": str(source),
                "sha256": sha256_bytes(raw),
                "size": len(raw),
            },
        )
        destination = staged_root / filename
        write_exclusive(destination, raw, mode=0o555)
        destination_raw, destination_metadata = read_regular_with_metadata(
            destination,
            len(raw),
            f"staged presenter controller {name}",
        )
        require(
            destination_raw == raw
            and destination_metadata.st_uid == 0
            and destination_metadata.st_gid == 0
            and stat.S_IMODE(destination_metadata.st_mode) == 0o555
            and destination_metadata.st_nlink == 1,
            "PRESENTER_CONTROLLER_STAGE_IDENTITY_INVALID",
            "controller-admission",
            {
                "name": name,
                "uid": 0,
                "gid": 0,
                "mode": "0555",
                "nlink": 1,
            },
            {
                "gid": destination_metadata.st_gid,
                "mode": f"{stat.S_IMODE(destination_metadata.st_mode):04o}",
                "nlink": destination_metadata.st_nlink,
                "uid": destination_metadata.st_uid,
            },
        )
        paths[name] = destination
        records[name] = {
            "source": {
                "device": source_metadata.st_dev,
                "gid": source_metadata.st_gid,
                "inode": source_metadata.st_ino,
                "mode": stat.S_IMODE(source_metadata.st_mode),
                "nlink": source_metadata.st_nlink,
                **source_identity,
                "uid": source_metadata.st_uid,
            },
            "staged": {
                "device": destination_metadata.st_dev,
                "gid": destination_metadata.st_gid,
                "inode": destination_metadata.st_ino,
                "mode": stat.S_IMODE(destination_metadata.st_mode),
                "nlink": destination_metadata.st_nlink,
                "path": str(destination),
                "sha256": sha256_bytes(destination_raw),
                "size": len(destination_raw),
                "uid": destination_metadata.st_uid,
            },
            "version": expected_profile["version"],
        }
    os.chmod(staged_root, 0o555)
    root_names, root_metadata = read_directory_with_metadata(
        staged_root, "staged presenter controller root"
    )
    require(
        root_names == sorted(filenames.values())
        and root_metadata.st_uid == 0
        and root_metadata.st_gid == 0
        and stat.S_IMODE(root_metadata.st_mode) == 0o555,
        "PRESENTER_CONTROLLER_STAGE_ROOT_INVALID",
        "controller-admission",
        {"exact_root_identity": True},
        {"filenames": root_names, "path": str(staged_root)},
    )
    return paths, {
        "controllers": records,
        "format": "expose-developer-presenter-controllers-v2",
        "root": str(staged_root),
        "root_identity": {
            "device": root_metadata.st_dev,
            "gid": root_metadata.st_gid,
            "inode": root_metadata.st_ino,
            "kind": "directory",
            "mode": stat.S_IMODE(root_metadata.st_mode),
            "nlink": root_metadata.st_nlink,
            "path": str(staged_root),
            "uid": root_metadata.st_uid,
        },
    }


def root_control_parent_identity(
    path: Path = ROOT_CONTROL_PARENT,
) -> dict[str, Any]:
    """Prove the fixed root namespace parent permits staged execution."""

    try:
        metadata = path.lstat()
        filesystem = os.statvfs(path)
    except OSError as exc:
        fail(
            "ROOT_CONTROL_PARENT_UNAVAILABLE",
            "presenter-staging",
            {
                "path": str(ROOT_CONTROL_PARENT),
                "root_owned_exec_directory": True,
            },
            {"path": str(path), "error": str(exc)[:MAX_ERROR_BYTES]},
        )
    mode = stat.S_IMODE(metadata.st_mode)
    noexec = bool(filesystem.f_flag & LINUX_ST_NOEXEC)
    valid = (
        path == ROOT_CONTROL_PARENT
        and stat.S_ISDIR(metadata.st_mode)
        and not path.is_symlink()
        and metadata.st_uid == 0
        and metadata.st_gid == 0
        and mode == 0o755
        and not noexec
    )
    # @ref LLP 0151#routine-successor-transaction-binding — the R2 failure
    # proved that root ownership and immutable inodes are insufficient when
    # their backing mount is noexec. R4 admits one fixed root-owned parent and
    # reads back executable-filesystem state before creating any controller.
    require(
        valid,
        "ROOT_CONTROL_PARENT_UNSAFE",
        "presenter-staging",
        {
            "gid": 0,
            "mode": "0755",
            "mount_noexec": False,
            "path": str(ROOT_CONTROL_PARENT),
            "uid": 0,
        },
        {
            "gid": metadata.st_gid,
            "mode": f"{mode:04o}",
            "mount_noexec": noexec,
            "path": str(path),
            "uid": metadata.st_uid,
        },
    )
    return {
        "device": metadata.st_dev,
        "filesystem_flags": filesystem.f_flag,
        "gid": metadata.st_gid,
        "inode": metadata.st_ino,
        "mode": mode,
        "mount_noexec": noexec,
        "path": str(path),
        "uid": metadata.st_uid,
    }


def root_control_identity(path: Path) -> dict[str, Any]:
    root_control_parent_identity()
    metadata = path.lstat()
    require(
        stat.S_ISDIR(metadata.st_mode)
        and not path.is_symlink()
        and metadata.st_uid == 0
        and stat.S_IMODE(metadata.st_mode) == 0o711,
        "ROOT_CONTROL_NAMESPACE_UNSAFE",
        "presenter-staging",
        {"root_owned_directory_mode": "0711"},
        {
            "path": str(path),
            "uid": metadata.st_uid,
            "mode": stat.S_IMODE(metadata.st_mode),
        },
    )
    return {
        "device": metadata.st_dev,
        "inode": metadata.st_ino,
        "mode": stat.S_IMODE(metadata.st_mode),
        "path": str(path),
        "uid": metadata.st_uid,
    }


def remove_root_control(path: Path, expected: Mapping[str, Any]) -> dict[str, Any]:
    current = root_control_identity(path)
    require(
        current == dict(expected)
        and path.parent == ROOT_CONTROL_PARENT
        and ROOT_CONTROL_PATH_PATTERN.fullmatch(str(path)) is not None,
        "ROOT_CONTROL_CLEANUP_TARGET_INVALID",
        "teardown",
        {"identity": dict(expected), "bounded_run_child": True},
        {"identity": current, "path": str(path)},
    )
    try:
        shutil.rmtree(path)
    except OSError as exc:
        fail(
            "ROOT_CONTROL_CLEANUP_FAILED",
            "teardown",
            {"removed": True},
            {"error": str(exc)[:MAX_ERROR_BYTES]},
        )
    require(
        not path.exists() and not path.is_symlink(),
        "ROOT_CONTROL_CLEANUP_FAILED",
        "teardown",
        {"removed": True},
        {"removed": False},
    )
    return {
        "identity": current,
        "path": str(path),
        "removed": True,
    }


def reattest_staged_presenter(
    entries: Sequence[PresenterEntry],
    staged_root: Path,
    *,
    expected_nlink: int = 2,
) -> dict[str, Any]:
    records: list[dict[str, Any]] = []
    observed, root_metadata = read_directory_with_metadata(
        staged_root, "staged presenter root"
    )
    require(
        stat.S_ISDIR(root_metadata.st_mode)
        and stat.S_IMODE(root_metadata.st_mode) == 0o555
        and root_metadata.st_uid == 0
        and root_metadata.st_gid == 0,
        "PRESENTER_STAGE_PERMISSIONS_CHANGED",
        "presenter-staging",
        {"directory": True, "uid": 0, "gid": 0, "mode": "0555"},
        {
            "gid": root_metadata.st_gid,
            "uid": root_metadata.st_uid,
            "mode": f"{stat.S_IMODE(root_metadata.st_mode):04o}",
        },
    )
    require(
        observed == [item.filename for item in entries],
        "PRESENTER_STAGE_SET_CHANGED",
        "presenter-staging",
        {"filenames": [item.filename for item in entries]},
        {"filenames": observed},
    )
    for entry in entries:
        path = staged_root / entry.filename
        raw, metadata = read_regular_with_metadata(
            path,
            entry.size,
            f"staged presenter {entry.filename}",
        )
        require(
            stat.S_ISREG(metadata.st_mode)
            and len(raw) == entry.size
            and sha256_bytes(raw) == entry.sha256
            and metadata.st_uid == 0
            and metadata.st_gid == 0
            and stat.S_IMODE(metadata.st_mode) == 0o444,
            "PRESENTER_STAGE_IDENTITY_CHANGED",
            "presenter-staging",
            {
                "filename": entry.filename,
                "sha256": entry.sha256,
                "size": entry.size,
                "uid": 0,
                "gid": 0,
                "mode": "0444",
                "nlink": expected_nlink,
            },
            {
                "gid": metadata.st_gid,
                "sha256": sha256_bytes(raw),
                "size": len(raw),
                "uid": metadata.st_uid,
                "mode": f"{stat.S_IMODE(metadata.st_mode):04o}",
            },
        )
        require(
            metadata.st_nlink == expected_nlink,
            "PRESENTER_STAGE_LINK_UNION_INVALID",
            "presenter-staging",
            {"filename": entry.filename, "nlink": expected_nlink},
            {"nlink": metadata.st_nlink},
        )
        records.append(
            {
                "device": metadata.st_dev,
                "filename": entry.filename,
                "gid": metadata.st_gid,
                "inode": metadata.st_ino,
                "mode": stat.S_IMODE(metadata.st_mode),
                "nlink": metadata.st_nlink,
                "sha256": entry.sha256,
                "size": entry.size,
                "uid": metadata.st_uid,
            }
        )
    inode_identities = {
        (item["device"], item["inode"]) for item in records
    }
    require(
        len(inode_identities) == len(records)
        and len({item["device"] for item in records}) == 1,
        "PRESENTER_STAGE_INODE_UNION_INVALID",
        "presenter-staging",
        {"unique_inodes": len(records), "single_device": True},
        {
            "records": len(records),
            "unique_inodes": len(inode_identities),
            "devices": sorted({item["device"] for item in records}),
        },
    )
    return {
        "entry_count": len(records),
        "format": "expose-developer-presenter-staged-v2",
        "payload_bytes": sum(item["size"] for item in records),
        "records": records,
        "root": str(staged_root),
        "root_device": root_metadata.st_dev,
        "root_gid": root_metadata.st_gid,
        "root_inode": root_metadata.st_ino,
        "root_mode": "0555",
        "root_nlink": root_metadata.st_nlink,
        "root_uid": root_metadata.st_uid,
    }


def materialize_presenter_apt_cache(
    entries: Sequence[PresenterEntry],
    identities: Sequence[PackageIdentity],
    staged_root: Path,
    cache_root: Path,
    dpkg: Path,
) -> tuple[AptPolicyPaths, dict[str, Any]]:
    """Create APT's no-download view as hardlinks to the attested stage."""

    require(
        os.geteuid() == 0
        and not cache_root.exists()
        and not cache_root.is_symlink()
        and cache_root.parent.is_dir(),
        "APT_CACHE_ROOT_INVALID",
        "presenter-package-plan",
        {"effective_uid": 0, "new_root": True},
        {"effective_uid": os.geteuid(), "path": str(cache_root)},
    )
    entry_by_name = {entry.filename: entry for entry in entries}
    identity_by_name = {identity.filename: identity for identity in identities}
    require(
        len(entries) == PRESENTER_ENTRY_COUNT
        and len(identities) == PRESENTER_ENTRY_COUNT
        and len(entry_by_name) == PRESENTER_ENTRY_COUNT
        and len(identity_by_name) == PRESENTER_ENTRY_COUNT
        and set(entry_by_name) == set(identity_by_name),
        "APT_CACHE_INPUT_SET_INVALID",
        "presenter-package-plan",
        {
            "entries": PRESENTER_ENTRY_COUNT,
            "identities": PRESENTER_ENTRY_COUNT,
            "matching_unique_files": PRESENTER_ENTRY_COUNT,
        },
        {
            "entry_sequence": len(entries),
            "entries": len(entry_by_name),
            "identity_sequence": len(identities),
            "identities": len(identity_by_name),
        },
    )
    for filename, identity in identity_by_name.items():
        require(
            apt_cache_filename(identity) == filename,
            "APT_CACHE_FILENAME_MISMATCH",
            "presenter-package-plan",
            {"filename": apt_cache_filename(identity)},
            {"filename": filename},
        )

    archives = cache_root / "archives"
    policy_root = cache_root / "policy"
    lists = cache_root / "lists"
    log = cache_root / "log"
    for path in (cache_root, archives, policy_root, lists, log):
        path.mkdir(mode=0o700)
    for path in (
        policy_root / "apt.conf.d",
        policy_root / "auth.conf.d",
        policy_root / "preferences.d",
        policy_root / "sources.list.d",
    ):
        path.mkdir(mode=0o500)
    (archives / "partial").mkdir(mode=0o700)
    (lists / "partial").mkdir(mode=0o700)
    (lists / "auxfiles").mkdir(mode=0o755)

    policy = AptPolicyPaths(
        archives=archives,
        bootstrap=policy_root / "bootstrap.conf",
        config=policy_root / "apt.conf",
        config_parts=policy_root / "apt.conf.d",
        dpkg=dpkg,
        lists=lists,
        log=log,
        netrc=policy_root / "auth.conf",
        netrc_parts=policy_root / "auth.conf.d",
        preferences=policy_root / "preferences",
        preferences_parts=policy_root / "preferences.d",
        sources=policy_root / "sources.list",
        source_parts=policy_root / "sources.list.d",
    )
    for path in (
        policy.config,
        policy.netrc,
        policy.preferences,
        policy.sources,
    ):
        write_exclusive(path, b"", mode=0o400)
    write_exclusive(
        policy.bootstrap,
        apt_policy_bootstrap_bytes(policy),
        mode=0o400,
    )

    records: list[dict[str, Any]] = []
    _, archives_metadata = read_directory_with_metadata(
        archives, "private APT archive root"
    )
    for filename in sorted(entry_by_name):
        entry = entry_by_name[filename]
        source = staged_root / filename
        destination = archives / filename
        try:
            os.link(source, destination, follow_symlinks=False)
        except OSError as exc:
            fail(
                "APT_CACHE_LINK_FAILED",
                "presenter-package-plan",
                {"filename": filename, "same_inode": True},
                {"error": str(exc)[:MAX_ERROR_BYTES]},
            )
        source_metadata = regular_file_metadata(
            source, f"staged APT source {filename}"
        )
        raw, destination_metadata = read_regular_with_metadata(
            destination,
            entry.size,
            f"private APT cache {filename}",
        )
        _require_regular_locator(
            source,
            source_metadata,
            f"staged APT source {filename}",
        )
        require(
            stat.S_ISREG(source_metadata.st_mode)
            and stat.S_ISREG(destination_metadata.st_mode)
            and source_metadata.st_dev == destination_metadata.st_dev
            and source_metadata.st_ino == destination_metadata.st_ino
            and destination_metadata.st_dev == archives_metadata.st_dev
            and source_metadata.st_nlink == 2
            and destination_metadata.st_nlink == 2
            and source_metadata.st_uid == 0
            and source_metadata.st_gid == 0
            and stat.S_IMODE(source_metadata.st_mode) == 0o444
            and destination_metadata.st_uid == 0
            and destination_metadata.st_gid == 0
            and stat.S_IMODE(destination_metadata.st_mode) == 0o444
            and len(raw) == entry.size
            and sha256_bytes(raw) == entry.sha256,
            "APT_CACHE_IDENTITY_MISMATCH",
            "presenter-package-plan",
            {
                "filename": filename,
                "same_inode": True,
                "nlink": 2,
                "sha256": entry.sha256,
                "size": entry.size,
            },
            {
                "device": destination_metadata.st_dev,
                "inode": destination_metadata.st_ino,
                "nlink": destination_metadata.st_nlink,
                "sha256": sha256_bytes(raw),
                "size": len(raw),
            },
        )
        records.append(
            {
                "device": destination_metadata.st_dev,
                "filename": filename,
                "gid": destination_metadata.st_gid,
                "inode": destination_metadata.st_ino,
                "mode": stat.S_IMODE(destination_metadata.st_mode),
                "nlink": destination_metadata.st_nlink,
                "sha256": entry.sha256,
                "size": entry.size,
                "uid": destination_metadata.st_uid,
            }
        )
    require(
        len(
            {(item["device"], item["inode"]) for item in records}
        )
        == len(records),
        "APT_CACHE_INODE_UNION_INVALID",
        "presenter-package-plan",
        {"unique_inodes": len(records)},
        {
            "records": len(records),
            "unique_inodes": len(
                {(item["device"], item["inode"]) for item in records}
            ),
        },
    )

    # @ref LLP 0147#fixed-inputs — APT may consume only a fresh cache whose
    # package locators are hardlinks to the hash-attested 159-file stage.
    for path in (
        archives,
        policy_root,
        lists,
        log,
        cache_root,
    ):
        descriptor = os.open(path, directory_flags())
        try:
            os.fsync(descriptor)
        finally:
            os.close(descriptor)
    prepared = reattest_presenter_apt_cache(
        entries,
        staged_root,
        archives,
        installation_started=False,
        state="prepared",
    )
    require(
        prepared["records"] == records,
        "APT_CACHE_PREPARED_IDENTITY_CHANGED",
        "presenter-package-plan",
        {"same_records": True},
        {"same_records": False},
    )
    return policy, prepared


def reattest_presenter_apt_cache(
    entries: Sequence[PresenterEntry],
    staged_root: Path,
    archives: Path,
    *,
    installation_started: bool,
    state: str,
) -> dict[str, Any]:
    """Join every private-cache locator back to the staged inode and bytes."""

    require(
        state
        in {
            "prepared",
            "post-simulation-preinstall",
            "post-install",
        }
        and installation_started == (state == "post-install"),
        "APT_CACHE_ATTESTATION_STATE_INVALID",
        "presenter-package-plan",
        {
            "states": [
                "prepared",
                "post-simulation-preinstall",
                "post-install",
            ]
        },
        {"installation_started": installation_started, "state": state},
    )
    expected_names = sorted(entry.filename for entry in entries)
    observed_names, archives_metadata = read_directory_with_metadata(
        archives, "private APT archive root"
    )
    archive_identity = {
        "device": archives_metadata.st_dev,
        "gid": archives_metadata.st_gid,
        "inode": archives_metadata.st_ino,
        "mode": stat.S_IMODE(archives_metadata.st_mode),
        "path": str(archives),
        "uid": archives_metadata.st_uid,
    }
    require(
        stat.S_ISDIR(archives_metadata.st_mode)
        and archives_metadata.st_uid == 0
        and archives_metadata.st_gid == 0
        and stat.S_IMODE(archives_metadata.st_mode) == 0o700,
        "APT_CACHE_ROOT_CHANGED",
        "presenter-package-plan",
        {"gid": 0, "root_directory_mode": "0700", "uid": 0},
        archive_identity,
    )
    auxiliary = ["partial"]
    if installation_started:
        auxiliary.append("lock")
    require(
        observed_names == sorted([*expected_names, *auxiliary]),
        "APT_CACHE_SET_CHANGED",
        "presenter-package-plan",
        {"filenames": sorted([*expected_names, *auxiliary])},
        {"filenames": observed_names},
    )
    partial = archives / "partial"
    partial_entries, partial_metadata = read_directory_with_metadata(
        partial, "private APT partial root"
    )
    require(
        stat.S_ISDIR(partial_metadata.st_mode)
        and partial_metadata.st_uid == 0
        and partial_metadata.st_gid == 0
        and partial_metadata.st_dev == archives_metadata.st_dev
        and stat.S_IMODE(partial_metadata.st_mode) == 0o700
        and not partial_entries,
        "APT_CACHE_PARTIAL_CHANGED",
        "presenter-package-plan",
        {"empty_directory": True, "gid": 0, "mode": "0700", "uid": 0},
        {
            "gid": partial_metadata.st_gid,
            "mode": f"{stat.S_IMODE(partial_metadata.st_mode):04o}",
            "path": str(partial),
            "uid": partial_metadata.st_uid,
        },
    )
    auxiliary_records = [
        {
            "device": partial_metadata.st_dev,
            "entries": [],
            "gid": partial_metadata.st_gid,
            "inode": partial_metadata.st_ino,
            "kind": "directory",
            "mode": stat.S_IMODE(partial_metadata.st_mode),
            "name": "partial",
            "uid": partial_metadata.st_uid,
        }
    ]
    if installation_started:
        lock_raw, lock_metadata = read_regular_with_metadata(
            archives / "lock", 0, "private APT lock"
        )
        require(
            stat.S_ISREG(lock_metadata.st_mode)
            and lock_metadata.st_uid == 0
            and lock_metadata.st_gid == 0
            and lock_metadata.st_dev == archives_metadata.st_dev
            and stat.S_IMODE(lock_metadata.st_mode) == 0o640
            and lock_metadata.st_nlink == 1
            and lock_raw == b"",
            "APT_CACHE_LOCK_INVALID",
            "presenter-package-plan",
            {"root_regular_empty": True, "mode": "0640"},
            {
                "mode": f"{stat.S_IMODE(lock_metadata.st_mode):04o}",
                "size": lock_metadata.st_size,
                "gid": lock_metadata.st_gid,
                "uid": lock_metadata.st_uid,
            },
        )
        auxiliary_records.append(
            {
                "device": lock_metadata.st_dev,
                "gid": lock_metadata.st_gid,
                "inode": lock_metadata.st_ino,
                "kind": "regular",
                "mode": stat.S_IMODE(lock_metadata.st_mode),
                "name": "lock",
                "nlink": lock_metadata.st_nlink,
                "sha256": sha256_bytes(lock_raw),
                "size": lock_metadata.st_size,
                "uid": lock_metadata.st_uid,
            }
        )
    records: list[dict[str, Any]] = []
    for entry in entries:
        source = staged_root / entry.filename
        cached = archives / entry.filename
        source_metadata = regular_file_metadata(
            source, f"staged APT source {entry.filename}"
        )
        raw, cache_metadata = read_regular_with_metadata(
            cached,
            entry.size,
            f"private APT cache {entry.filename}",
        )
        _require_regular_locator(
            source,
            source_metadata,
            f"staged APT source {entry.filename}",
        )
        require(
            stat.S_ISREG(source_metadata.st_mode)
            and stat.S_ISREG(cache_metadata.st_mode)
            and source_metadata.st_dev == cache_metadata.st_dev
            and source_metadata.st_ino == cache_metadata.st_ino
            and cache_metadata.st_dev == archives_metadata.st_dev
            and source_metadata.st_nlink == 2
            and cache_metadata.st_nlink == 2
            and source_metadata.st_uid == 0
            and source_metadata.st_gid == 0
            and stat.S_IMODE(source_metadata.st_mode) == 0o444
            and cache_metadata.st_uid == 0
            and cache_metadata.st_gid == 0
            and stat.S_IMODE(cache_metadata.st_mode) == 0o444
            and len(raw) == entry.size
            and sha256_bytes(raw) == entry.sha256,
            "APT_CACHE_IDENTITY_CHANGED",
            "presenter-package-plan",
            {
                "filename": entry.filename,
                "same_inode": True,
                "nlink": 2,
                "sha256": entry.sha256,
                "size": entry.size,
            },
            {
                "device": cache_metadata.st_dev,
                "inode": cache_metadata.st_ino,
                "nlink": cache_metadata.st_nlink,
                "sha256": sha256_bytes(raw),
                "size": len(raw),
            },
        )
        records.append(
            {
                "device": cache_metadata.st_dev,
                "filename": entry.filename,
                "gid": cache_metadata.st_gid,
                "inode": cache_metadata.st_ino,
                "mode": stat.S_IMODE(cache_metadata.st_mode),
                "nlink": cache_metadata.st_nlink,
                "sha256": entry.sha256,
                "size": entry.size,
                "uid": cache_metadata.st_uid,
            }
        )
    file_identities = {
        (item["device"], item["inode"]) for item in records
    }
    auxiliary_identities = {
        (item["device"], item["inode"]) for item in auxiliary_records
    }
    require(
        len(file_identities) == len(records)
        and len(auxiliary_identities) == len(auxiliary_records)
        and file_identities.isdisjoint(auxiliary_identities)
        and (archives_metadata.st_dev, archives_metadata.st_ino)
        not in file_identities | auxiliary_identities,
        "APT_CACHE_INODE_UNION_INVALID",
        "presenter-package-plan",
        {
            "unique_package_inodes": len(records),
            "disjoint_archive_and_auxiliary": True,
        },
        {
            "package_records": len(records),
            "unique_package_inodes": len(file_identities),
            "auxiliary_records": len(auxiliary_records),
            "unique_auxiliary_inodes": len(auxiliary_identities),
        },
    )
    return {
        "archive_identity": archive_identity,
        "archives": str(archives),
        "auxiliary_entries": sorted(auxiliary),
        "auxiliary_records": sorted(
            auxiliary_records, key=lambda item: item["name"]
        ),
        "entry_count": len(records),
        "format": "expose-developer-presenter-apt-cache-v1",
        "payload_bytes": sum(item["size"] for item in records),
        "records": records,
        "stage_root": str(staged_root),
        "state": state,
    }


def presenter_package_seal_targets(
    entries: Sequence[PresenterEntry],
    staged_root: Path,
    policy: AptPolicyPaths,
) -> list[tuple[Path, bool]]:
    """Return the exact input inodes and locator directories APT may consume."""

    policy_root = policy.bootstrap.parent
    cache_root = policy.archives.parent
    return [
        *((staged_root / entry.filename, False) for entry in entries),
        (policy.bootstrap, False),
        (policy.config, False),
        (policy.netrc, False),
        (policy.preferences, False),
        (policy.sources, False),
        (policy.config_parts, True),
        (policy.netrc_parts, True),
        (policy.preferences_parts, True),
        (policy.source_parts, True),
        (policy.lists, True),
        (policy_root, True),
        (cache_root, True),
        (staged_root, True),
    ]


def cargo_metadata_argv(cargo: Path, manifest: Path) -> list[str]:
    return [
        str(cargo),
        "metadata",
        "--locked",
        "--offline",
        "--format-version",
        "1",
        "--manifest-path",
        str(manifest),
    ]


def validate_cargo_metadata_features(raw: bytes) -> dict[str, Any]:
    """Admit the integration lock's one exact serde_json resolved node."""

    def unique(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
        result: dict[str, Any] = {}
        for key, value in pairs:
            require(
                key not in result,
                "CARGO_METADATA_JSON_INVALID",
                "integration-metadata",
                {"unique_keys": True},
                {"duplicate": key},
            )
            result[key] = value
        return result

    try:
        value = json.loads(
            raw,
            object_pairs_hook=unique,
            parse_constant=lambda item: fail(
                "CARGO_METADATA_JSON_INVALID",
                "integration-metadata",
                {"finite": True},
                {"value": item},
            ),
        )
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        fail(
            "CARGO_METADATA_JSON_INVALID",
            "integration-metadata",
            {"cargo_metadata_json": True},
            {"error": str(exc)[:MAX_ERROR_BYTES]},
        )
    require(
        isinstance(value, dict),
        "CARGO_METADATA_JSON_INVALID",
        "integration-metadata",
        {"top_level_object": True},
        {"type": type(value).__name__},
    )
    resolve = value.get("resolve") if isinstance(value, dict) else None
    nodes = resolve.get("nodes") if isinstance(resolve, dict) else None
    selected = [
        node
        for node in nodes or []
        if isinstance(node, dict) and node.get("id") == SERDE_JSON_PACKAGE_ID
    ]
    expected = {
        "features": list(SERDE_JSON_FEATURES),
        "package_id": SERDE_JSON_PACKAGE_ID,
    }
    observed = (
        {
            "features": selected[0].get("features"),
            "package_id": selected[0].get("id"),
        }
        if len(selected) == 1
        else {
            "matching_nodes": len(selected),
            "package_id": SERDE_JSON_PACKAGE_ID,
        }
    )
    # @ref LLP 0150#fixed-inputs — only the resolved Expose integration lock
    # after its offline boundary may prove preserve_order for this producer.
    require(
        len(selected) == 1
        and selected[0].get("features") == list(SERDE_JSON_FEATURES),
        "CARGO_METADATA_FEATURE_AUTHORITY_INVALID",
        "integration-metadata",
        expected,
        observed,
    )
    return expected


def cargo_build_argv(cargo: Path, manifest: Path) -> list[str]:
    """Return exactly the target selection fixed by V5."""

    return [
        str(cargo),
        "build",
        "--locked",
        "--offline",
        "--manifest-path",
        str(manifest),
        "--package",
        "expose-exact-native-host-integration",
        "--bin",
        "expose-exact-native-host-gate",
    ]


def apt_cache_quote(value: str, bad: str) -> str:
    """Match APT 2.8's QuoteString for a canonical archive component."""

    require(
        bool(value)
        and all(0x21 <= ord(character) <= 0x7E for character in value),
        "APT_CACHE_COMPONENT_INVALID",
        "presenter-package-plan",
        {"printable_ascii": True},
        {"value": value[:512]},
    )
    return "".join(
        f"%{ord(character):02x}"
        if character in bad or character == "%"
        else character
        for character in value
    )


def apt_cache_filename(identity: PackageIdentity) -> str:
    """Derive the private-cache locator used by APT 2.8."""

    return (
        apt_cache_quote(identity.package, "_:")
        + "_"
        + apt_cache_quote(identity.version, "_:")
        + "_"
        + apt_cache_quote(identity.architecture, "_:.")
        + ".deb"
    )


def apt_policy_bootstrap_bytes(policy: AptPolicyPaths) -> bytes:
    """Preload path policy before APT reads any ambient configuration."""

    path_values = {
        "Dir::Bin::dpkg": str(policy.dpkg),
        "Dir::Cache::archives": f"{policy.archives}/",
        "Dir::Etc::main": str(policy.config),
        "Dir::Etc::parts": f"{policy.config_parts}/",
        "Dir::Etc::netrc": str(policy.netrc),
        "Dir::Etc::netrcparts": f"{policy.netrc_parts}/",
        "Dir::Etc::preferences": str(policy.preferences),
        "Dir::Etc::preferencesparts": f"{policy.preferences_parts}/",
        "Dir::Etc::sourcelist": str(policy.sources),
        "Dir::Etc::sourceparts": f"{policy.source_parts}/",
        "Dir::Log": f"{policy.log}/",
        "Dir::State::lists": f"{policy.lists}/",
    }
    require(
        all(
            value.startswith("/")
            and all(character not in value for character in ('"', "\n", "\r", "\0"))
            for value in path_values.values()
        ),
        "APT_POLICY_PATH_INVALID",
        "presenter-package-plan",
        {"canonical_absolute_paths": True},
        {"paths": path_values},
    )
    assignments = {
        **path_values,
        "APT::Keep-Downloaded-Packages": "true",
        "Dir::Cache::pkgcache": "",
        "Dir::Cache::srcpkgcache": "",
    }
    return "".join(
        f'{key} "{value}";\n' for key, value in sorted(assignments.items())
    ).encode("ascii")


def apt_policy_options(policy: AptPolicyPaths) -> list[str]:
    """Repeat startup policy on argv so the durable process record is explicit."""

    return [
        "-o",
        f"Dir::Bin::dpkg={policy.dpkg}",
        "-o",
        f"Dir::Etc::sourcelist={policy.sources}",
        "-o",
        f"Dir::Etc::sourceparts={policy.source_parts}/",
        "-o",
        f"Dir::Etc::main={policy.config}",
        "-o",
        f"Dir::Etc::parts={policy.config_parts}/",
        "-o",
        f"Dir::Etc::preferences={policy.preferences}",
        "-o",
        f"Dir::Etc::preferencesparts={policy.preferences_parts}/",
        "-o",
        f"Dir::Etc::netrc={policy.netrc}",
        "-o",
        f"Dir::Etc::netrcparts={policy.netrc_parts}/",
        "-o",
        f"Dir::State::lists={policy.lists}/",
        "-o",
        "Dir::Cache::pkgcache=",
        "-o",
        "Dir::Cache::srcpkgcache=",
        "-o",
        f"Dir::Cache::archives={policy.archives}/",
        "-o",
        f"Dir::Log={policy.log}/",
        "-o",
        "APT::Keep-Downloaded-Packages=true",
    ]


def apt_argv(
    apt_get: Path,
    identities: Sequence[PackageIdentity],
    deb_root: Path,
    policy: AptPolicyPaths,
    *,
    simulate: bool,
) -> list[str]:
    require(
        len(identities) == PRESENTER_ENTRY_COUNT,
        "APT_INPUT_SET_INVALID",
        "presenter-package-plan",
        {"count": PRESENTER_ENTRY_COUNT},
        {"count": len(identities)},
    )
    argv = [str(apt_get)]
    if simulate:
        argv.append("--simulate")
    else:
        argv.append("--assume-yes")
    argv.extend(
        [
            "--no-download",
            "--no-install-recommends",
            # @ref LLP 0151#routine-successor-transaction-binding — the
            # successor keeps the inherited no-download boundary, but APT's
            # real path is admitted only through a fresh inode-joined cache.
            *apt_policy_options(policy),
            "-o",
            "Acquire::Retries=0",
            "-o",
            "APT::Get::AllowUnauthenticated=false",
            "-o",
            # @ref LLP 0147#fixed-inputs — root apt stays inside the
            # NoNewPrivileges offline unit; it must not attempt an _apt uid
            # transition that systemd has deliberately made unavailable.
            "APT::Sandbox::User=root",
            "-o",
            "Dpkg::Use-Pty=0",
            "install",
        ]
    )
    argv.extend(str(deb_root / item.filename) for item in identities)
    return argv


def _apt_policy_directory_identity(
    path: Path,
    *,
    label: str,
    mode: int,
    expected_entries: Sequence[str],
) -> dict[str, Any]:
    try:
        entries, metadata = read_directory_with_metadata(path, label)
    except RunnerError as exc:
        fail(
            "APT_POLICY_DIRECTORY_UNAVAILABLE",
            "presenter-package-plan",
            {"label": label, "available": True},
            {
                "path": str(path),
                "failure": normalize_failure(exc),
            },
        )
    expected_names = sorted(expected_entries)
    require(
        stat.S_ISDIR(metadata.st_mode)
        and metadata.st_uid == 0
        and metadata.st_gid == 0
        and stat.S_IMODE(metadata.st_mode) == mode
        and entries == expected_names,
        "APT_POLICY_DIRECTORY_CHANGED",
        "presenter-package-plan",
        {
            "entries": expected_names,
            "gid": 0,
            "label": label,
            "mode": f"{mode:04o}",
            "uid": 0,
        },
        {
            "entries": entries,
            "gid": metadata.st_gid,
            "mode": f"{stat.S_IMODE(metadata.st_mode):04o}",
            "path": str(path),
            "uid": metadata.st_uid,
        },
    )
    return {
        "device": metadata.st_dev,
        "entries": entries,
        "gid": metadata.st_gid,
        "inode": metadata.st_ino,
        "kind": "directory",
        "mode": stat.S_IMODE(metadata.st_mode),
        "nlink": metadata.st_nlink,
        "path": str(path),
        "uid": metadata.st_uid,
    }


def _apt_policy_file_identity(
    path: Path,
    *,
    label: str,
    mode: int,
    expected: bytes,
) -> dict[str, Any]:
    raw, metadata = read_regular_with_metadata(
        path, MAX_ERROR_BYTES, label
    )
    require(
        stat.S_ISREG(metadata.st_mode)
        and metadata.st_uid == 0
        and metadata.st_gid == 0
        and stat.S_IMODE(metadata.st_mode) == mode
        and metadata.st_nlink == 1
        and raw == expected,
        "APT_POLICY_FILE_CHANGED",
        "presenter-package-plan",
        {
            "bytes_sha256": sha256_bytes(expected),
            "gid": 0,
            "label": label,
            "mode": f"{mode:04o}",
            "nlink": 1,
            "uid": 0,
        },
        {
            "bytes_sha256": sha256_bytes(raw),
            "gid": metadata.st_gid,
            "mode": f"{stat.S_IMODE(metadata.st_mode):04o}",
            "path": str(path),
            "uid": metadata.st_uid,
        },
    )
    return {
        "device": metadata.st_dev,
        "gid": metadata.st_gid,
        "inode": metadata.st_ino,
        "kind": "regular",
        "mode": stat.S_IMODE(metadata.st_mode),
        "nlink": metadata.st_nlink,
        "path": str(path),
        "sha256": sha256_bytes(raw),
        "size": len(raw),
        "uid": metadata.st_uid,
    }


def _apt_log_records(
    log_root: Path, names: Sequence[str]
) -> list[dict[str, Any]]:
    require(
        set(names) <= set(APT_LOG_IDENTITIES),
        "APT_LOG_SET_CHANGED",
        "presenter-package-plan",
        {"allowed": sorted(APT_LOG_IDENTITIES)},
        {"entries": sorted(names)},
    )
    records: list[dict[str, Any]] = []
    for name in sorted(names):
        path = log_root / name
        raw, metadata = read_regular_with_metadata(
            path, MAX_OUTPUT_BYTES, f"private APT log {name}"
        )
        expected_gid, expected_mode = APT_LOG_IDENTITIES[name]
        require(
            stat.S_ISREG(metadata.st_mode)
            and metadata.st_uid == 0
            and metadata.st_gid == expected_gid
            and stat.S_IMODE(metadata.st_mode) == expected_mode
            and metadata.st_nlink == 1,
            "APT_LOG_IDENTITY_INVALID",
            "presenter-package-plan",
            {
                "gid": expected_gid,
                "mode": f"{expected_mode:04o}",
                "nlink": 1,
                "root_regular": True,
            },
            {
                "gid": metadata.st_gid,
                "mode": f"{stat.S_IMODE(metadata.st_mode):04o}",
                "path": str(path),
                "uid": metadata.st_uid,
            },
        )
        records.append(
            {
                "device": metadata.st_dev,
                "gid": metadata.st_gid,
                "inode": metadata.st_ino,
                "mode": stat.S_IMODE(metadata.st_mode),
                "name": name,
                "nlink": metadata.st_nlink,
                "path": str(path),
                "sha256": sha256_bytes(raw),
                "size": len(raw),
                "uid": metadata.st_uid,
            }
        )
    return records


def validate_apt_policy(
    policy: AptPolicyPaths,
    *,
    state: str = "prepared",
) -> dict[str, Any]:
    """Attest the closed APT startup policy and its private mutable state."""

    require(
        state
        in {
            "prepared",
            "post-simulation-preinstall",
            "post-install",
        },
        "APT_POLICY_STATE_INVALID",
        "presenter-package-plan",
        {
            "states": [
                "prepared",
                "post-simulation-preinstall",
                "post-install",
            ]
        },
        {"state": state},
    )
    cache_root = policy.archives.parent
    policy_root = policy.bootstrap.parent
    log_names, initial_log_metadata = read_directory_with_metadata(
        policy.log, "private APT log"
    )
    require(
        state != "prepared" or not log_names,
        "APT_LOG_WRITTEN_BEFORE_APT",
        "presenter-package-plan",
        {"entries": []},
        {"entries": log_names, "state": state},
    )
    paths = {
        "bootstrap": _apt_policy_file_identity(
            policy.bootstrap,
            label="APT startup policy",
            mode=0o400,
            expected=apt_policy_bootstrap_bytes(policy),
        ),
        "cache_root": _apt_policy_directory_identity(
            cache_root,
            label="private APT root",
            mode=0o700,
            expected_entries=["archives", "lists", "log", "policy"],
        ),
        "config": _apt_policy_file_identity(
            policy.config,
            label="disabled APT config",
            mode=0o400,
            expected=b"",
        ),
        "config_parts": _apt_policy_directory_identity(
            policy.config_parts,
            label="disabled APT config parts",
            mode=0o500,
            expected_entries=[],
        ),
        "lists": _apt_policy_directory_identity(
            policy.lists,
            label="private APT lists",
            mode=0o700,
            expected_entries=["auxfiles", "partial"],
        ),
        "lists_auxfiles": _apt_policy_directory_identity(
            policy.lists / "auxfiles",
            label="private APT list auxfiles",
            mode=0o755,
            expected_entries=[],
        ),
        "lists_partial": _apt_policy_directory_identity(
            policy.lists / "partial",
            label="private APT list partial",
            mode=0o700,
            expected_entries=[],
        ),
        "log": _apt_policy_directory_identity(
            policy.log,
            label="private APT log",
            mode=0o700,
            expected_entries=log_names,
        ),
        "netrc": _apt_policy_file_identity(
            policy.netrc,
            label="disabled APT netrc",
            mode=0o400,
            expected=b"",
        ),
        "netrc_parts": _apt_policy_directory_identity(
            policy.netrc_parts,
            label="disabled APT netrc parts",
            mode=0o500,
            expected_entries=[],
        ),
        "policy_root": _apt_policy_directory_identity(
            policy_root,
            label="APT policy root",
            mode=0o700,
            expected_entries=[
                "apt.conf",
                "apt.conf.d",
                "auth.conf",
                "auth.conf.d",
                "bootstrap.conf",
                "preferences",
                "preferences.d",
                "sources.list",
                "sources.list.d",
            ],
        ),
        "preferences": _apt_policy_file_identity(
            policy.preferences,
            label="disabled APT preferences",
            mode=0o400,
            expected=b"",
        ),
        "preferences_parts": _apt_policy_directory_identity(
            policy.preferences_parts,
            label="disabled APT preference parts",
            mode=0o500,
            expected_entries=[],
        ),
        "sources": _apt_policy_file_identity(
            policy.sources,
            label="disabled APT sources",
            mode=0o400,
            expected=b"",
        ),
        "source_parts": _apt_policy_directory_identity(
            policy.source_parts,
            label="disabled APT source parts",
            mode=0o500,
            expected_entries=[],
        ),
    }
    log_records = _apt_log_records(policy.log, log_names)
    final_log_names, final_log_metadata = read_directory_with_metadata(
        policy.log, "private APT log final locator"
    )
    require(
        log_names == final_log_names
        and _directory_identity_tuple(initial_log_metadata)
        == _directory_identity_tuple(final_log_metadata)
        and paths["log"]["device"] == final_log_metadata.st_dev
        and paths["log"]["inode"] == final_log_metadata.st_ino,
        "APT_LOG_CHANGED_DURING_ATTESTATION",
        "presenter-package-plan",
        {"same_directory_and_entry_set": True},
        {
            "initial_entries": log_names,
            "final_entries": final_log_names,
        },
    )
    # @ref LLP 0151#routine-successor-transaction-binding — durable evidence
    # names every inode that excludes ambient APT hooks, caches, sources,
    # credentials, preferences, lists, and logs before bounded cleanup.
    return {
        "apt_config_environment": str(policy.bootstrap),
        "cache_archives": str(policy.archives),
        "format": "expose-developer-apt-policy-v2",
        "logs": log_records,
        "paths": paths,
        "state": state,
    }


def validate_presenter_install_result(
    result: BoundaryCommandResult,
) -> dict[str, Any]:
    require(
        result.returncode == 0,
        "PRESENTER_INSTALL_FAILED",
        "presenter-install",
        {"exit": 0, "maintainer_scripts": "completed"},
        {
            "exit": result.returncode,
            "stderr_sha256": sha256_bytes(result.stderr),
        },
    )
    return boundary_result_evidence(result)


def capture_presenter_install_validation(
    result: BoundaryCommandResult,
) -> tuple[dict[str, Any] | None, RunnerError | None]:
    """Capture apt's primary result without suppressing later collectors."""

    try:
        return validate_presenter_install_result(result), None
    except RunnerError as error:
        return None, error


def _apt_policy_immutable_projection(
    value: Mapping[str, Any],
) -> dict[str, Any]:
    paths = value.get("paths")
    if not isinstance(paths, dict):
        return {"invalid": True}
    projected = {
        key: item
        for key, item in paths.items()
        if key != "log"
    }
    log = paths.get("log")
    if isinstance(log, dict):
        projected["log"] = {
            key: item
            for key, item in log.items()
            if key != "entries"
        }
    return {
        "apt_config_environment": value.get("apt_config_environment"),
        "cache_archives": value.get("cache_archives"),
        "format": value.get("format"),
        "paths": projected,
    }


def collect_presenter_apt_postmutation_evidence(
    *,
    evidence: EvidenceDirectory,
    entries: Sequence[PresenterEntry],
    staged_root: Path,
    prepared_stage: Mapping[str, Any],
    policy: AptPolicyPaths,
    prepared_policy: Mapping[str, Any],
    prepared_cache: Mapping[str, Any],
    presenter_seals: Sequence[Mapping[str, Any]],
) -> tuple[list[dict[str, Any]], dict[str, Any] | None]:
    """Independently attest stage, cache, and policy after APT may mutate."""

    # @ref LLP 0151#routine-successor-transaction-binding — after the root
    # package boundary starts, each inherited-input view is collected
    # independently so one failed collector cannot suppress the others.
    failures: list[dict[str, Any]] = []
    final_cache: dict[str, Any] | None = None
    try:
        stage = reattest_staged_presenter(entries, staged_root)
        require(
            _stage_artifact_without_nlink(stage)
            == _stage_artifact_without_nlink(prepared_stage),
            "PRESENTER_STAGE_INODE_CHANGED",
            "presenter-staging",
            {"same_stage": True},
            {"same_stage": False},
        )
        evidence.write_json("presenter-stage-postinstall.v2.json", stage)
    except BaseException as collector_error:
        failures.append(
            {
                "collector": "presenter-stage-postinstall",
                "failure": normalize_failure(collector_error),
            }
        )
    try:
        final_cache = reattest_presenter_apt_cache(
            entries,
            staged_root,
            policy.archives,
            installation_started=True,
            state="post-install",
        )
        require(
            final_cache["records"] == prepared_cache.get("records")
            and final_cache["archive_identity"]
            == prepared_cache.get("archive_identity"),
            "APT_CACHE_INODE_CHANGED",
            "presenter-package-plan",
            {"same_inodes": True, "same_archive_root": True},
            {
                "same_inodes": (
                    final_cache["records"]
                    == prepared_cache.get("records")
                ),
                "same_archive_root": (
                    final_cache["archive_identity"]
                    == prepared_cache.get("archive_identity")
                ),
            },
        )
        evidence.write_json(
            "presenter-apt-cache-poststate.v1.json", final_cache
        )
    except BaseException as collector_error:
        failures.append(
            {
                "collector": "presenter-apt-cache-poststate",
                "failure": normalize_failure(collector_error),
            }
        )
    try:
        policy_poststate = validate_apt_policy(
            policy, state="post-install"
        )
        require(
            _apt_policy_immutable_projection(policy_poststate)
            == _apt_policy_immutable_projection(prepared_policy),
            "APT_POLICY_CHANGED",
            "presenter-package-plan",
            _apt_policy_immutable_projection(prepared_policy),
            _apt_policy_immutable_projection(policy_poststate),
        )
        evidence.write_json(
            "apt-policy-poststate.v2.json", policy_poststate
        )
    except BaseException as collector_error:
        failures.append(
            {
                "collector": "apt-policy-poststate",
                "failure": normalize_failure(collector_error),
            }
        )
    try:
        evidence.write_json(
            "presenter-immutable-postinstall.v2.json",
            reattest_presenter_seals(
                presenter_seals,
                phase="post-install",
            ),
        )
    except BaseException as collector_error:
        failures.append(
            {
                "collector": "presenter-immutable-postinstall",
                "failure": normalize_failure(collector_error),
            }
        )
    return failures, final_cache


def presenter_install_recovery_record(
    installation: BoundaryCommandResult,
    dpkg_audit: BoundaryCommandResult | None,
    *,
    before_count: int,
    after_count: int | None,
) -> dict[str, Any]:
    require(
        installation.returncode != 0,
        "PRESENTER_RECOVERY_RECORD_INVALID",
        "presenter-install",
        {"installation_exit": "nonzero"},
        {"installation_exit": installation.returncode},
    )
    return {
        "dirty_host_possible": True,
        "disposition": (
            "stop transaction; inspect retained dpkg poststate and audit "
            "before any manual recovery"
        ),
        "dpkg_audit_available": dpkg_audit is not None,
        "dpkg_audit_exit": (
            dpkg_audit.returncode if dpkg_audit is not None else None
        ),
        "dpkg_audit_stdout_sha256": (
            sha256_bytes(dpkg_audit.stdout)
            if dpkg_audit is not None
            else None
        ),
        "installation_exit": installation.returncode,
        "poststate_installed_count": after_count,
        "prestate_installed_count": before_count,
    }


def parse_apt_plan(
    output: bytes,
    expected: Sequence[PackageIdentity],
    *,
    expected_not_upgraded: int | None = None,
) -> ParsedAptPlan:
    try:
        lines = output.decode("utf-8").splitlines()
    except UnicodeDecodeError as exc:
        fail(
            "APT_PLAN_NOT_UTF8",
            "presenter-package-plan",
            {"utf8": True},
            {"error": str(exc)},
        )
    summaries = [APT_SUMMARY.fullmatch(line) for line in lines]
    summaries = [item for item in summaries if item is not None]
    require(
        len(summaries) == 1,
        "APT_PLAN_SUMMARY_MISSING",
        "presenter-package-plan",
        {"summary_count": 1},
        {"summary_count": len(summaries)},
    )
    summary = summaries[0]
    assert summary is not None
    require(
        tuple(int(summary.group(index)) for index in range(1, 4)) == (0, 159, 0),
        "APT_PLAN_CARDINALITY_MISMATCH",
        "presenter-package-plan",
        {"upgraded": 0, "new": 159, "removed": 0},
        {
            "upgraded": int(summary.group(1)),
            "new": int(summary.group(2)),
            "removed": int(summary.group(3)),
        },
    )
    not_upgraded = int(summary.group(4))
    if expected_not_upgraded is not None:
        require(
            not_upgraded == expected_not_upgraded,
            "APT_PLAN_PRESTATE_DRIFT",
            "presenter-package-plan",
            {"not_upgraded": expected_not_upgraded},
            {"not_upgraded": not_upgraded},
        )
    planned: list[PackageIdentity] = []
    for line in lines:
        if not line.startswith("Inst "):
            continue
        match = APT_INST.fullmatch(line)
        require(
            match is not None,
            "APT_PLAN_RECORD_INVALID",
            "presenter-package-plan",
            {"canonical_inst_record": True},
            {"line": line[:512]},
        )
        assert match is not None
        planned.append(
            PackageIdentity(
                package=match.group(1),
                version=match.group(2),
                architecture=match.group(3),
            )
        )
    expected_set = {
        (item.package, item.version, item.architecture) for item in expected
    }
    planned_set = {
        (item.package, item.version, item.architecture) for item in planned
    }
    require(
        len(planned) == PRESENTER_ENTRY_COUNT and planned_set == expected_set,
        "APT_PLAN_EXPANDED_OR_INCOMPLETE",
        "presenter-package-plan",
        {"identities": sorted(expected_set)},
        {"identities": sorted(planned_set), "record_count": len(planned)},
    )
    # The not-upgraded count is ambient host pre-state, not a package-closure
    # identity.  It is returned so the transaction must record it explicitly.
    return ParsedAptPlan(tuple(sorted(planned)), not_upgraded)


def dpkg_query_argv(dpkg_query: Path) -> list[str]:
    return [
        str(dpkg_query),
        "--show",
        "--showformat=${binary:Package}\\t${Version}\\t${Architecture}\\t${db:Status-Abbrev}\\n",
    ]


def parse_dpkg_state(raw: bytes) -> tuple[PackageIdentity, ...]:
    if raw == b"":
        return ()
    require(
        raw.endswith(b"\n") and b"\r" not in raw and b"\0" not in raw,
        "DPKG_STATE_FRAMING_INVALID",
        "presenter-package-state",
        {"terminal_lf": True, "forbidden_controls": False},
        {"terminal_lf": raw.endswith(b"\n")},
    )
    try:
        lines = raw.decode("utf-8").splitlines()
    except UnicodeDecodeError as exc:
        fail(
            "DPKG_STATE_ENCODING_INVALID",
            "presenter-package-state",
            {"encoding": "utf-8"},
            {"error": str(exc)[:MAX_ERROR_BYTES]},
        )
    result: list[PackageIdentity] = []
    seen: set[tuple[str, str]] = set()
    for line in lines:
        fields = line.split("\t")
        require(
            len(fields) == 4
            and PACKAGE_NAME.fullmatch(fields[0].split(":", 1)[0]) is not None
            and PACKAGE_VERSION.fullmatch(fields[1]) is not None
            and PACKAGE_ARCH.fullmatch(fields[2]) is not None
            and re.fullmatch(r"[a-z? ][a-z? ][a-z? ]", fields[3]) is not None,
            "DPKG_STATE_LINE_INVALID",
            "presenter-package-state",
            {"canonical_fields": 4},
            {"line": line[:512]},
        )
        key = (fields[0], fields[2])
        require(
            key not in seen,
            "DPKG_STATE_DUPLICATE",
            "presenter-package-state",
            {"unique": True},
            {"package_architecture": key},
        )
        seen.add(key)
        if fields[3].startswith("ii"):
            result.append(
                PackageIdentity(
                    package=fields[0].split(":", 1)[0],
                    version=fields[1],
                    architecture=fields[2],
                )
            )
    return tuple(sorted(result))


def require_presenter_poststate(
    before: Sequence[PackageIdentity],
    after: Sequence[PackageIdentity],
    presenter: Sequence[PackageIdentity],
) -> dict[str, Any]:
    before_keys = {
        (item.package, item.version, item.architecture) for item in before
    }
    after_keys = {
        (item.package, item.version, item.architecture) for item in after
    }
    presenter_keys = {
        (item.package, item.version, item.architecture) for item in presenter
    }
    require(
        presenter_keys <= after_keys
        and after_keys == before_keys | presenter_keys,
        "PRESENTER_POSTSTATE_MISMATCH",
        "presenter-package-state",
        {"after": sorted(before_keys | presenter_keys)},
        {"after": sorted(after_keys)},
    )
    return {
        "before_count": len(before_keys),
        "installed_count": len(presenter_keys - before_keys),
        "post_count": len(after_keys),
        "presenter_count": len(presenter_keys),
    }


def capture_presenter_installed_paths(
    presenter: Sequence[PackageIdentity],
    *,
    info_root: Path = Path("/var/lib/dpkg/info"),
) -> dict[str, Any]:
    """Bind package list-file ownership to the post-install filesystem view."""

    # @ref LLP 0147#evidence-packet — this is an exact package-declared path
    # union, not a claim that every ambient filesystem write was observed.
    ownership: dict[str, list[str]] = {}
    list_files: list[dict[str, Any]] = []
    for item in presenter:
        candidates = (
            info_root / f"{item.package}:{item.architecture}.list",
            info_root / f"{item.package}.list",
        )
        present = [
            path for path in candidates if path.exists() or path.is_symlink()
        ]
        require(
            len(present) == 1,
            "PRESENTER_LIST_FILE_MISSING_OR_AMBIGUOUS",
            "presenter-package-state",
            {"package": item.package, "list_files": 1},
            {"paths": [str(path) for path in present]},
        )
        list_path = present[0]
        raw = read_regular(
            list_path, MAX_INPUT_BYTES, f"dpkg list file for {item.package}"
        )
        try:
            lines = raw.decode("utf-8").splitlines()
        except UnicodeDecodeError as exc:
            fail(
                "PRESENTER_LIST_FILE_INVALID",
                "presenter-package-state",
                {"package": item.package, "utf8": True},
                {"error": str(exc)[:MAX_ERROR_BYTES]},
            )
        package_paths = sorted(set(lines))
        require(
            bool(package_paths)
            and len(package_paths) == len(lines)
            and all(
                path.startswith("/")
                and "\0" not in path
                and os.path.normpath(path) == path
                for path in package_paths
            ),
            "PRESENTER_LIST_FILE_INVALID",
            "presenter-package-state",
            {"package": item.package, "canonical_unique_absolute_paths": True},
            {"path_count": len(lines)},
        )
        owner = f"{item.package}:{item.architecture}={item.version}"
        for path in package_paths:
            ownership.setdefault(path, []).append(owner)
        list_files.append(
            {
                "package": owner,
                "path": str(list_path),
                "sha256": sha256_bytes(raw),
                "size": len(raw),
            }
        )
    require(
        0 < len(ownership) <= 100_000,
        "PRESENTER_PATH_UNION_OVERSIZED",
        "presenter-package-state",
        {"path_count": "1..100000"},
        {"path_count": len(ownership)},
    )
    records: list[dict[str, Any]] = []
    for raw_path, owners in sorted(ownership.items()):
        path = Path(raw_path)
        try:
            metadata = path.lstat()
        except OSError as exc:
            fail(
                "PRESENTER_INSTALLED_PATH_MISSING",
                "presenter-package-state",
                {"path": raw_path, "exists": True},
                {"error": str(exc)[:MAX_ERROR_BYTES]},
            )
        kind = (
            "regular"
            if stat.S_ISREG(metadata.st_mode)
            else "directory"
            if stat.S_ISDIR(metadata.st_mode)
            else "symlink"
            if stat.S_ISLNK(metadata.st_mode)
            else "other"
        )
        record: dict[str, Any] = {
            "device": metadata.st_dev,
            "inode": metadata.st_ino,
            "kind": kind,
            "mode": stat.S_IMODE(metadata.st_mode),
            "owners": sorted(owners),
            "path": raw_path,
        }
        if kind == "regular":
            raw = read_regular(path, MAX_INPUT_BYTES, f"installed path {raw_path}")
            record.update({"sha256": sha256_bytes(raw), "size": len(raw)})
        elif kind == "symlink":
            record["target"] = os.readlink(path)
        records.append(record)
    ambient_state = []
    for path in (
        Path("/var/cache/apt/archives"),
        Path("/var/lib/dpkg/status"),
        Path("/var/lib/dpkg/triggers"),
        Path("/var/lib/dpkg/updates"),
    ):
        metadata = path.lstat()
        record = {
            "kind": (
                "regular"
                if stat.S_ISREG(metadata.st_mode)
                else "directory"
                if stat.S_ISDIR(metadata.st_mode)
                else "other"
            ),
            "path": str(path),
        }
        if stat.S_ISREG(metadata.st_mode):
            record["sha256"] = sha256_file(path)
            record["size"] = metadata.st_size
        ambient_state.append(record)
    return {
        "ambient_transaction_state_paths": ambient_state,
        "claim_scope": "package-declared path union; not complete write observation",
        "list_files": list_files,
        "path_count": len(records),
        "records": records,
    }


def _deb_member_absolute_path(
    name: str,
    *,
    directory: bool,
    label: str,
) -> str | None:
    require(
        isinstance(name, str)
        and "\0" not in name
        and "\n" not in name
        and "\r" not in name,
        "PRESENTER_PAYLOAD_MEMBER_INVALID",
        "presenter-control-verification",
        {"member_name": "safe"},
        {"label": label, "name": name[:512] if isinstance(name, str) else None},
    )
    try:
        encoded = name.encode("utf-8")
    except UnicodeEncodeError as exc:
        fail(
            "PRESENTER_PAYLOAD_MEMBER_INVALID",
            "presenter-control-verification",
            {"member_name": "utf8"},
            {"error": str(exc)[:MAX_ERROR_BYTES], "label": label},
        )
    require(
        len(encoded) <= 4096
        and "\\" not in name
        and all(
            ord(character) >= 0x20 and ord(character) != 0x7F
            for character in name
        ),
        "PRESENTER_PAYLOAD_MEMBER_INVALID",
        "presenter-control-verification",
        {"member_name": "bounded_printable_posix"},
        {"label": label, "name": name[:512]},
    )
    if name in {".", "./"}:
        return None
    require(
        name.startswith("./"),
        "PRESENTER_PAYLOAD_MEMBER_INVALID",
        "presenter-control-verification",
        {"member_name": "./<canonical-relative-path>"},
        {"label": label, "name": name[:512]},
    )
    relative = name[2:]
    if directory and relative.endswith("/"):
        relative = relative[:-1]
    parts = relative.split("/")
    require(
        bool(parts)
        and all(
            part not in {"", ".", ".."}
            and len(part.encode("utf-8")) <= 255
            for part in parts
        )
        and PurePosixPath(relative).as_posix() == relative,
        "PRESENTER_PAYLOAD_MEMBER_INVALID",
        "presenter-control-verification",
        {"canonical_absolute_path": True},
        {"label": label, "path": name[:512]},
    )
    return "/" + relative


def _tar_header_text(
    block: bytes,
    start: int,
    end: int,
    *,
    label: str,
) -> str:
    raw = block[start:end]
    if b"\0" in raw:
        value, padding = raw.split(b"\0", 1)
        require(
            padding == b"\0" * len(padding),
            "PRESENTER_PAYLOAD_MEMBER_EXTENSION_FORBIDDEN",
            "presenter-control-verification",
            {"canonical_tar_text_field": True},
            {"label": label},
        )
    else:
        value = raw
    try:
        return value.decode("utf-8")
    except UnicodeDecodeError as exc:
        fail(
            "PRESENTER_PAYLOAD_MEMBER_EXTENSION_FORBIDDEN",
            "presenter-control-verification",
            {"tar_text_field": "utf8"},
            {"error": str(exc)[:MAX_ERROR_BYTES], "label": label},
        )


def _tar_header_octal(
    block: bytes,
    start: int,
    end: int,
    *,
    label: str,
) -> int:
    raw = block[start:end]
    require(
        bool(raw)
        and raw[0] & 0x80 == 0,
        "PRESENTER_PAYLOAD_MEMBER_EXTENSION_FORBIDDEN",
        "presenter-control-verification",
        {"tar_numeric_encoding": "bounded octal"},
        {"label": label},
    )
    digits = raw.strip(b"\0 ")
    require(
        bool(digits)
        and all(character in b"01234567" for character in digits),
        "PRESENTER_PAYLOAD_MEMBER_EXTENSION_FORBIDDEN",
        "presenter-control-verification",
        {"tar_numeric_encoding": "bounded octal"},
        {"label": label},
    )
    return int(digits, 8)


def _validate_tar_header_checksum(block: bytes, *, label: str) -> None:
    require(
        len(block) == 512,
        "PRESENTER_PAYLOAD_MEMBER_EXTENSION_FORBIDDEN",
        "presenter-control-verification",
        {"tar_header_bytes": 512},
        {"bytes": len(block), "label": label},
    )
    expected = _tar_header_octal(
        block, 148, 156, label=f"{label} checksum"
    )
    observed = sum(block[:148]) + (8 * ord(" ")) + sum(block[156:])
    require(
        expected == observed,
        "PRESENTER_PAYLOAD_MEMBER_EXTENSION_FORBIDDEN",
        "presenter-control-verification",
        {"tar_header_checksum": expected},
        {"label": label, "tar_header_checksum": observed},
    )


def prevalidate_raw_presenter_tar(
    fileobj: Any,
    *,
    filename: str,
) -> dict[str, int]:
    """Reject ambiguous raw tar framing before ``tarfile`` interprets it."""

    # @ref LLP 0151#ubuntu-r4-presenter-superset-successor — TarInfo
    # normalizes GNU extensions, path spelling, and numeric encodings. Walk
    # the same bounded backing fd first so recursive/oversized extensions and
    # aliases fail before the library can allocate or normalize them.
    try:
        fileobj.seek(0)
    except (AttributeError, OSError) as exc:
        fail(
            "PRESENTER_PAYLOAD_TAR_INVALID",
            "presenter-control-verification",
            {"raw_preparse_seek": "success"},
            {"error": str(exc)[:MAX_ERROR_BYTES], "filename": filename},
        )

    def read_exact(size: int, label: str) -> bytes:
        raw = bytearray()
        while len(raw) < size:
            try:
                chunk = fileobj.read(size - len(raw))
            except OSError as exc:
                fail(
                    "PRESENTER_PAYLOAD_TAR_INVALID",
                    "presenter-control-verification",
                    {"raw_preparse_read": label},
                    {
                        "error": str(exc)[:MAX_ERROR_BYTES],
                        "filename": filename,
                    },
                )
            require(
                bool(chunk),
                "PRESENTER_PAYLOAD_TAR_INVALID",
                "presenter-control-verification",
                {"raw_preparse_bytes": size},
                {
                    "filename": filename,
                    "label": label,
                    "read": len(raw),
                },
            )
            raw.extend(chunk)
        return bytes(raw)

    pending_name: str | None = None
    pending_link: str | None = None
    logical_members = 0
    root_seen = False
    while True:
        try:
            header_offset = fileobj.tell()
        except (AttributeError, OSError) as exc:
            fail(
                "PRESENTER_PAYLOAD_TAR_INVALID",
                "presenter-control-verification",
                {"raw_preparse_tell": "success"},
                {"error": str(exc)[:MAX_ERROR_BYTES], "filename": filename},
            )
        header = read_exact(512, "tar header")
        if header == b"\0" * 512:
            require(
                pending_name is None
                and pending_link is None
                and root_seen
                and logical_members > 1,
                "PRESENTER_PAYLOAD_TAR_INVALID",
                "presenter-control-verification",
                {"complete_logical_member_before_eoa": True},
                {
                    "filename": filename,
                    "logical_members": logical_members,
                    "pending_link": pending_link is not None,
                    "pending_name": pending_name is not None,
                },
            )
            second = read_exact(512, "second end-of-archive block")
            require(
                second == b"\0" * 512,
                "PRESENTER_PAYLOAD_TAR_TRAILER_INVALID",
                "presenter-control-verification",
                {"two_zero_eoa_blocks": True},
                {"filename": filename},
            )
            try:
                remainder = fileobj.read((64 * 1024) - 1024 + 1)
                extra = fileobj.read(1)
            except OSError as exc:
                fail(
                    "PRESENTER_PAYLOAD_TAR_INVALID",
                    "presenter-control-verification",
                    {"raw_preparse_trailer_read": "success"},
                    {
                        "error": str(exc)[:MAX_ERROR_BYTES],
                        "filename": filename,
                    },
                )
            padding_size = 1024 + len(remainder) + len(extra)
            require(
                not extra
                and padding_size <= 64 * 1024
                and remainder == b"\0" * len(remainder)
                and (header_offset + padding_size) % 512 == 0,
                "PRESENTER_PAYLOAD_TAR_TRAILER_INVALID",
                "presenter-control-verification",
                {
                    "framing": 512,
                    "nul_padding_bytes": "1024..65536",
                },
                {
                    "filename": filename,
                    "padding_bytes": padding_size,
                },
            )
            return {
                "archive_end_offset": header_offset,
                "logical_member_count": logical_members,
                "tar_size": header_offset + padding_size,
            }

        label = f"{filename} raw header at {header_offset}"
        _validate_tar_header_checksum(header, label=label)
        typeflag = header[156:157]
        name = _tar_header_text(header, 0, 100, label=f"{label} name")
        prefix = _tar_header_text(
            header, 345, 500, label=f"{label} prefix"
        )
        linkname = _tar_header_text(
            header, 157, 257, label=f"{label} link"
        )
        uname = _tar_header_text(
            header, 265, 297, label=f"{label} uname"
        )
        gname = _tar_header_text(
            header, 297, 329, label=f"{label} gname"
        )
        mode = _tar_header_octal(
            header, 100, 108, label=f"{label} mode"
        )
        uid = _tar_header_octal(
            header, 108, 116, label=f"{label} uid"
        )
        gid = _tar_header_octal(
            header, 116, 124, label=f"{label} gid"
        )
        size = _tar_header_octal(
            header, 124, 136, label=f"{label} size"
        )
        _tar_header_octal(
            header, 136, 148, label=f"{label} mtime"
        )
        require(
            header[257:265] in {b"ustar\x0000", b"ustar  \x00"}
            and typeflag
            in {b"\0", b"0", b"1", b"2", b"5", b"K", b"L"}
            and 0 <= mode <= 0o7777
            and 0 <= uid <= 0o7777777
            and 0 <= gid <= 0o7777777
            and 0 <= size <= MAX_INPUT_BYTES
            and uname in {"", "root"}
            and gname in {"", "root"},
            "PRESENTER_PAYLOAD_MEMBER_INVALID",
            "presenter-control-verification",
            {
                "canonical_ustar_header": True,
                "types": ["regular", "directory", "symlink", "hardlink",
                          "GNU-long-name", "GNU-long-link"],
            },
            {
                "filename": filename,
                "magic_version": header[257:265].hex(),
                "type": typeflag.decode("ascii", "replace"),
            },
        )
        padded_size = ((size + 511) // 512) * 512

        if typeflag in {b"K", b"L"}:
            require(
                name == "././@LongLink"
                and not prefix
                and not linkname
                and mode == 0o644
                and uid == 0
                and gid == 0
                and 1 < size <= 4_097
                and (
                    (typeflag == b"L" and pending_name is None)
                    or (typeflag == b"K" and pending_link is None)
                )
                and int(pending_name is not None)
                + int(pending_link is not None)
                < 2,
                "PRESENTER_PAYLOAD_MEMBER_EXTENSION_FORBIDDEN",
                "presenter-control-verification",
                {
                    "extension": "at most one bounded GNU K and L record",
                    "mode": 0o644,
                    "owner": "root",
                },
                {
                    "filename": filename,
                    "size": size,
                    "type": typeflag.decode("ascii", "replace"),
                },
            )
            padded_payload = read_exact(
                padded_size, "GNU extension payload"
            )
            payload = padded_payload[:size]
            require(
                payload.endswith(b"\0")
                and b"\0" not in payload[:-1]
                and padded_payload[size:]
                == b"\0" * (padded_size - size),
                "PRESENTER_PAYLOAD_MEMBER_EXTENSION_FORBIDDEN",
                "presenter-control-verification",
                {"GNU_extension_payload": "canonical nul-terminated UTF-8"},
                {"filename": filename},
            )
            try:
                decoded = payload[:-1].decode("utf-8")
            except UnicodeDecodeError as exc:
                fail(
                    "PRESENTER_PAYLOAD_MEMBER_EXTENSION_FORBIDDEN",
                    "presenter-control-verification",
                    {"GNU_extension_payload": "utf8"},
                    {
                        "error": str(exc)[:MAX_ERROR_BYTES],
                        "filename": filename,
                    },
                )
            if typeflag == b"L":
                require(
                    _deb_member_absolute_path(
                        decoded,
                        directory=decoded.endswith("/"),
                        label=f"{filename} GNU long name",
                    )
                    is not None,
                    "PRESENTER_PAYLOAD_MEMBER_EXTENSION_FORBIDDEN",
                    "presenter-control-verification",
                    {"GNU_long_name": "canonical non-root member"},
                    {"filename": filename, "name": decoded[:512]},
                )
                pending_name = decoded
            else:
                require(
                    bool(decoded)
                    and len(decoded.encode("utf-8")) <= 4_096
                    and "\0" not in decoded
                    and "\n" not in decoded
                    and "\r" not in decoded,
                    "PRESENTER_PAYLOAD_MEMBER_EXTENSION_FORBIDDEN",
                    "presenter-control-verification",
                    {"GNU_long_link": "safe nonempty target"},
                    {"filename": filename},
                )
                pending_link = decoded
            continue

        logical_members += 1
        require(
            logical_members <= 20_000,
            "PRESENTER_PAYLOAD_TAR_OVERSIZED",
            "presenter-control-verification",
            {"maximum_members": 20_000},
            {"filename": filename, "members": logical_members},
        )
        encoded_header_path = f"{prefix}/{name}" if prefix else name
        resolved_name = (
            pending_name
            if pending_name is not None
            else encoded_header_path
        )
        directory = typeflag == b"5"
        if pending_name is not None:
            require(
                not prefix
                and len(name.encode("utf-8")) == 100
                and len(pending_name.encode("utf-8")) > 100
                and pending_name.encode("utf-8").startswith(
                    name.encode("utf-8")
                ),
                "PRESENTER_PAYLOAD_MEMBER_EXTENSION_FORBIDDEN",
                "presenter-control-verification",
                {"GNU_long_name": "necessary exact 100-byte header prefix"},
                {"filename": filename, "name": pending_name[:512]},
            )
        path = _deb_member_absolute_path(
            resolved_name,
            directory=directory,
            label=f"{filename} raw logical member",
        )
        if path is None:
            require(
                not root_seen
                and resolved_name == "./"
                and typeflag == b"5"
                and size == 0
                and pending_name is None
                and pending_link is None,
                "PRESENTER_PAYLOAD_MEMBER_INVALID",
                "presenter-control-verification",
                {"raw_root_member": "exact ./ directory"},
                {
                    "filename": filename,
                    "name": resolved_name,
                    "type": typeflag.decode("ascii", "replace"),
                },
            )
            root_seen = True
        else:
            require(
                root_seen
                and (
                    (directory and resolved_name.endswith("/"))
                    or (
                        not directory
                        and not resolved_name.endswith("/")
                    )
                ),
                "PRESENTER_PAYLOAD_MEMBER_INVALID",
                "presenter-control-verification",
                {
                    "directory_spelling": "one trailing slash",
                    "root_before_payload": True,
                },
                {
                    "filename": filename,
                    "name": resolved_name,
                    "path": path,
                },
            )

        if typeflag in {b"\0", b"0"}:
            require(
                not linkname and pending_link is None,
                "PRESENTER_PAYLOAD_MEMBER_INVALID",
                "presenter-control-verification",
                {"regular_link_field": ""},
                {"filename": filename, "path": path},
            )
        elif typeflag == b"5":
            require(
                size == 0 and not linkname and pending_link is None,
                "PRESENTER_PAYLOAD_MEMBER_INVALID",
                "presenter-control-verification",
                {"directory_size": 0, "directory_link_field": ""},
                {"filename": filename, "path": path, "size": size},
            )
        elif typeflag == b"2":
            resolved_link = (
                pending_link if pending_link is not None else linkname
            )
            if pending_link is not None:
                require(
                    len(linkname.encode("utf-8")) == 100
                    and len(pending_link.encode("utf-8")) > 100
                    and pending_link.encode("utf-8").startswith(
                        linkname.encode("utf-8")
                    ),
                    "PRESENTER_PAYLOAD_MEMBER_EXTENSION_FORBIDDEN",
                    "presenter-control-verification",
                    {"GNU_long_link": "necessary exact 100-byte prefix"},
                    {"filename": filename, "path": path},
                )
            require(
                size == 0
                and bool(resolved_link)
                and len(resolved_link.encode("utf-8")) <= 4_096
                and "\0" not in resolved_link
                and "\n" not in resolved_link
                and "\r" not in resolved_link,
                "PRESENTER_PAYLOAD_MEMBER_INVALID",
                "presenter-control-verification",
                {"symlink": "zero-size safe target"},
                {"filename": filename, "path": path},
            )
        else:
            require(
                typeflag == b"1" and pending_link is None and bool(linkname),
                "PRESENTER_PAYLOAD_MEMBER_EXTENSION_FORBIDDEN",
                "presenter-control-verification",
                {"GNU_K": "symlink_only"},
                {"filename": filename, "path": path},
            )

        pending_name = None
        pending_link = None
        try:
            fileobj.seek(size, os.SEEK_CUR)
        except (AttributeError, OSError) as exc:
            fail(
                "PRESENTER_PAYLOAD_TAR_INVALID",
                "presenter-control-verification",
                {"member_data_seek": size},
                {
                    "error": str(exc)[:MAX_ERROR_BYTES],
                    "filename": filename,
                },
            )
        padding = read_exact(padded_size - size, "member padding")
        require(
            padding == b"\0" * len(padding),
            "PRESENTER_PAYLOAD_MEMBER_INVALID",
            "presenter-control-verification",
            {"member_padding": "zero"},
            {"filename": filename, "path": path},
        )


def _tar_raw_range(fileobj: Any, start: int, end: int) -> bytes:
    raw_range = getattr(fileobj, "raw_range", None)
    if callable(raw_range):
        return raw_range(start, end)
    getbuffer = getattr(fileobj, "getbuffer", None)
    if callable(getbuffer):
        buffer = getbuffer()
        require(
            0 <= start <= end <= len(buffer),
            "PRESENTER_PAYLOAD_MEMBER_EXTENSION_FORBIDDEN",
            "presenter-control-verification",
            {"raw_tar_header_range": "available"},
            {"end": end, "size": len(buffer), "start": start},
        )
        return bytes(buffer[start:end])
    fail(
        "PRESENTER_PAYLOAD_MEMBER_EXTENSION_FORBIDDEN",
        "presenter-control-verification",
        {"raw_tar_header_range": "available"},
        {"file_object": type(fileobj).__name__},
    )


def _validate_tar_member_extension_chain(
    fileobj: Any,
    member: tarfile.TarInfo,
    *,
    filename: str,
) -> None:
    """Admit only an explicitly decoded GNU long-name/link extension chain."""

    def names_equivalent(left: str, right: str) -> bool:
        if left in {".", "./"} and right in {".", "./"}:
            return True
        if member.isdir():
            return left.rstrip("/") == right.rstrip("/")
        return left == right

    raw = _tar_raw_range(fileobj, member.offset, member.offset_data)
    require(
        len(raw) >= 512
        and len(raw) % 512 == 0
        and len(raw) <= 10_752,
        "PRESENTER_PAYLOAD_MEMBER_EXTENSION_FORBIDDEN",
        "presenter-control-verification",
        {
            "extension_chain": "zero, one, or two bounded GNU long records"
        },
        {
            "bytes": len(raw),
            "filename": filename,
            "member": member.name,
        },
    )
    actual_header = raw[-512:]
    _validate_tar_header_checksum(
        actual_header, label=f"{filename} logical member"
    )
    cursor = 0
    long_name: str | None = None
    long_link: str | None = None
    while cursor < len(raw) - 512:
        header = raw[cursor : cursor + 512]
        _validate_tar_header_checksum(
            header, label=f"{filename} GNU extension"
        )
        extension_type = header[156:157]
        extension_name = _tar_header_text(
            header, 0, 100, label=f"{filename} GNU extension name"
        )
        extension_size = _tar_header_octal(
            header, 124, 136, label=f"{filename} GNU extension size"
        )
        require(
            extension_type in {b"K", b"L"}
            and extension_name == "././@LongLink"
            and 1 < extension_size <= 4_097
            and _tar_header_octal(
                header, 108, 116, label=f"{filename} GNU extension uid"
            )
            == 0
            and _tar_header_octal(
                header, 116, 124, label=f"{filename} GNU extension gid"
            )
            == 0,
            "PRESENTER_PAYLOAD_MEMBER_EXTENSION_FORBIDDEN",
            "presenter-control-verification",
            {
                "extension": "root-owned bounded GNU LongLink",
                "types": ["K", "L"],
            },
            {
                "filename": filename,
                "name": extension_name,
                "size": extension_size,
                "type": extension_type.decode("ascii", "replace"),
            },
        )
        padded_size = ((extension_size + 511) // 512) * 512
        payload_start = cursor + 512
        payload_end = payload_start + padded_size
        require(
            payload_end <= len(raw) - 512,
            "PRESENTER_PAYLOAD_MEMBER_EXTENSION_FORBIDDEN",
            "presenter-control-verification",
            {"extension_payload": "complete_before_logical_header"},
            {"filename": filename, "member": member.name},
        )
        padded_payload = raw[payload_start:payload_end]
        payload = padded_payload[:extension_size]
        require(
            payload.endswith(b"\0")
            and b"\0" not in payload[:-1]
            and padded_payload[extension_size:]
            == b"\0" * (padded_size - extension_size),
            "PRESENTER_PAYLOAD_MEMBER_EXTENSION_FORBIDDEN",
            "presenter-control-verification",
            {"extension_payload": "single nul-terminated canonical value"},
            {"filename": filename, "member": member.name},
        )
        try:
            decoded = payload[:-1].decode("utf-8")
        except UnicodeDecodeError as exc:
            fail(
                "PRESENTER_PAYLOAD_MEMBER_EXTENSION_FORBIDDEN",
                "presenter-control-verification",
                {"extension_payload": "utf8"},
                {"error": str(exc)[:MAX_ERROR_BYTES], "filename": filename},
            )
        if extension_type == b"L":
            require(
                long_name is None,
                "PRESENTER_PAYLOAD_MEMBER_EXTENSION_FORBIDDEN",
                "presenter-control-verification",
                {"GNU_long_name_records": "zero_or_one"},
                {"filename": filename, "member": member.name},
            )
            long_name = decoded
        else:
            require(
                long_link is None,
                "PRESENTER_PAYLOAD_MEMBER_EXTENSION_FORBIDDEN",
                "presenter-control-verification",
                {"GNU_long_link_records": "zero_or_one"},
                {"filename": filename, "member": member.name},
            )
            long_link = decoded
        cursor = payload_end
    require(
        cursor == len(raw) - 512
        and (
            long_name is None
            or (
                len(long_name.encode("utf-8")) > 100
                and names_equivalent(long_name, member.name)
            )
        )
        and (
            long_link is None
            or (
                member.issym()
                and len(long_link.encode("utf-8")) > 100
                and long_link == member.linkname
            )
        ),
        "PRESENTER_PAYLOAD_MEMBER_EXTENSION_FORBIDDEN",
        "presenter-control-verification",
        {"extension_values": "exact_logical_member_name_and_link"},
        {
            "filename": filename,
            "long_link": long_link,
            "long_name": long_name,
            "member": member.name,
        },
    )
    header_name = _tar_header_text(
        actual_header, 0, 100, label=f"{filename} logical header name"
    )
    header_prefix = _tar_header_text(
        actual_header, 345, 500, label=f"{filename} logical header prefix"
    )
    header_link = _tar_header_text(
        actual_header, 157, 257, label=f"{filename} logical header link"
    )
    encoded_header_path = (
        f"{header_prefix}/{header_name}" if header_prefix else header_name
    )
    require(
        actual_header[156:157] == member.type
        and (
            (
                long_name is None
                and names_equivalent(encoded_header_path, member.name)
            )
            or (
                long_name is not None
                and not header_prefix
                and len(header_name.encode("utf-8")) == 100
                and member.name.encode("utf-8").startswith(
                    header_name.encode("utf-8")
                )
            )
        )
        and (
            (long_link is None and header_link == member.linkname)
            or (
                long_link is not None
                and member.issym()
                and len(header_link.encode("utf-8")) == 100
                and member.linkname.encode("utf-8").startswith(
                    header_link.encode("utf-8")
                )
            )
        ),
        "PRESENTER_PAYLOAD_MEMBER_EXTENSION_FORBIDDEN",
        "presenter-control-verification",
        {
            "logical_header_name_and_link":
                "exact or exact 100-byte GNU prefix",
            "logical_header_type": repr(member.type),
        },
        {
            "filename": filename,
            "header_link": header_link,
            "header_name": encoded_header_path,
            "link": member.linkname,
            "member": member.name,
        },
    )


def presenter_native_payload_entries_from_tar(
    fileobj: Any,
    *,
    filename: str,
    roots: Mapping[str, Any],
) -> dict[str, Any]:
    """Read authoritative native-root identities from one data tar stream."""

    # @ref LLP 0151#ubuntu-r4-presenter-superset-successor — the live
    # post-install tree cannot authorize itself. Parse the complete reviewed
    # archive stream before APT starts and retain the exact bytes/mode/target
    # identity that a later native-root addition must match.
    records: dict[str, dict[str, Any]] = {}
    all_paths: set[str] = set()
    declared_directories: set[str] = set()
    member_count = 0
    regular_bytes = 0
    root_seen = False
    expected_header_offset = 0
    try:
        archive = tarfile.open(
            fileobj=fileobj,
            mode="r|",
            encoding="utf-8",
            errors="strict",
        )
    except (OSError, tarfile.TarError) as exc:
        fail(
            "PRESENTER_PAYLOAD_TAR_INVALID",
            "presenter-control-verification",
            {"filename": filename, "tar": "readable"},
            {"error": str(exc)[:MAX_ERROR_BYTES]},
        )
    try:
        for member in archive:
            member_count += 1
            require(
                member_count <= 20_000,
                "PRESENTER_PAYLOAD_TAR_OVERSIZED",
                "presenter-control-verification",
                {"maximum_members": 20_000},
                    {"filename": filename, "members": member_count},
                )
            require(
                not archive.pax_headers
                and not member.pax_headers,
                "PRESENTER_PAYLOAD_MEMBER_INVALID",
                "presenter-control-verification",
                {"pax_headers": []},
                {
                    "filename": filename,
                    "global_pax_headers": dict(archive.pax_headers),
                    "member": member.name,
                    "member_pax_headers": dict(member.pax_headers),
                },
            )
            require(
                member.offset == expected_header_offset,
                "PRESENTER_PAYLOAD_MEMBER_EXTENSION_FORBIDDEN",
                "presenter-control-verification",
                {"contiguous_logical_or_explicit_GNU_headers": True},
                {
                    "filename": filename,
                    "member": member.name,
                    "offset": member.offset,
                    "offset_data": member.offset_data,
                    "expected_offset": expected_header_offset,
                },
            )
            _validate_tar_member_extension_chain(
                fileobj, member, filename=filename
            )
            expected_header_offset = (
                member.offset_data
                + ((member.size + 511) // 512) * 512
            )
            path = _deb_member_absolute_path(
                member.name,
                directory=member.isdir(),
                label=f"{filename} data member",
            )
            if path is None:
                require(
                    not root_seen
                    and member.isdir()
                    and member.size == 0
                    and member.mode == 0o755
                    and member.uid == 0
                    and member.gid == 0
                    and member.uname in {"", "root"}
                    and member.gname in {"", "root"},
                    "PRESENTER_PAYLOAD_MEMBER_INVALID",
                    "presenter-control-verification",
                    {"first_root_entry": "directory"},
                    {
                        "filename": filename,
                        "member": member.name,
                        "root_seen": root_seen,
                    },
                )
                root_seen = True
                declared_directories.add("/")
                continue
            require(
                root_seen
                and path not in all_paths
                and str(PurePosixPath(path).parent) in declared_directories
                and type(member.mode) is int
                and 0 <= member.mode <= 0o7777
                and type(member.size) is int
                and member.size >= 0
                and type(member.uid) is int
                and member.uid >= 0
                and type(member.gid) is int
                and member.gid == 0
                and member.uid == 0
                and member.uname in {"", "root"}
                and member.gname in {"", "root"},
                "PRESENTER_PAYLOAD_MEMBER_INVALID",
                "presenter-control-verification",
                {
                    "parent_before_child": True,
                    "unique": True,
                    "valid_mode_and_numeric_owner": True,
                },
                {
                    "filename": filename,
                    "path": path,
                    "parent": str(PurePosixPath(path).parent),
                },
            )
            all_paths.add(path)
            if member.isdir():
                require(
                    member.size == 0,
                    "PRESENTER_PAYLOAD_MEMBER_INVALID",
                    "presenter-control-verification",
                    {"directory_size": 0},
                    {"filename": filename, "path": path, "size": member.size},
                )
                declared_directories.add(path)
            elif member.isreg():
                require(
                    member.type in {tarfile.REGTYPE, tarfile.AREGTYPE}
                    and not getattr(member, "sparse", None),
                    "PRESENTER_PAYLOAD_MEMBER_INVALID",
                    "presenter-control-verification",
                    {"regular_encoding": "nonsparse REGTYPE or AREGTYPE"},
                    {"filename": filename, "path": path},
                )
                require(
                    member.size <= MAX_INPUT_BYTES,
                    "PRESENTER_PAYLOAD_TAR_OVERSIZED",
                    "presenter-control-verification",
                    {"maximum_regular_member_bytes": MAX_INPUT_BYTES},
                    {
                        "filename": filename,
                        "path": path,
                        "size": member.size,
                    },
                )
                regular_bytes += member.size
                require(
                    regular_bytes <= MAX_INPUT_BYTES,
                    "PRESENTER_PAYLOAD_TAR_OVERSIZED",
                    "presenter-control-verification",
                    {"maximum_regular_bytes": MAX_INPUT_BYTES},
                    {
                        "filename": filename,
                        "regular_bytes": regular_bytes,
                    },
                )
            elif member.issym():
                require(
                    isinstance(member.linkname, str),
                    "PRESENTER_PAYLOAD_MEMBER_INVALID",
                    "presenter-control-verification",
                    {"symlink_target": "string"},
                    {"filename": filename, "path": path},
                )
                try:
                    encoded_target = member.linkname.encode("utf-8")
                except UnicodeEncodeError as exc:
                    fail(
                        "PRESENTER_PAYLOAD_MEMBER_INVALID",
                        "presenter-control-verification",
                        {"symlink_target": "utf8"},
                        {
                            "filename": filename,
                            "path": path,
                            "error": str(exc)[:MAX_ERROR_BYTES],
                        },
                    )
                require(
                    member.size == 0
                    and isinstance(member.linkname, str)
                    and bool(member.linkname)
                    and len(encoded_target) <= 4096
                    and "\0" not in member.linkname
                    and "\n" not in member.linkname
                    and "\r" not in member.linkname,
                    "PRESENTER_PAYLOAD_MEMBER_INVALID",
                    "presenter-control-verification",
                    {"symlink": "zero-size safe target"},
                    {"filename": filename, "path": path},
                )
            elif member.islnk():
                fail(
                    "PRESENTER_NATIVE_PAYLOAD_HARDLINK_FORBIDDEN",
                    "presenter-control-verification",
                    {"payload_hardlinks": []},
                    {
                        "filename": filename,
                        "path": path,
                        "target": member.linkname,
                    },
                )
            else:
                fail(
                    "PRESENTER_NATIVE_PAYLOAD_SPECIAL_FILE",
                    "presenter-control-verification",
                    {"types": ["directory", "regular", "symlink"]},
                    {
                        "filename": filename,
                        "path": path,
                        "tar_type": repr(member.type),
                    },
                )
            root_reference = _native_root_reference_for_path(path, roots)
            if root_reference is None:
                continue
            require(
                path not in records
                and member.uid == 0
                and member.gid == 0
                and member.uname in {"", "root"}
                and member.gname in {"", "root"},
                "PRESENTER_NATIVE_PAYLOAD_ENTRY_INVALID",
                "presenter-control-verification",
                {
                    "filename": filename,
                    "path": path,
                    "unique": True,
                    "uid": 0,
                    "gid": 0,
                },
                {
                    "duplicate": path in records,
                    "gid": member.gid,
                    "uid": member.uid,
                },
            )
            root, relative = root_reference
            common = {
                "mode": member.mode,
                "path": relative,
                "root": root,
            }
            if member.isdir():
                entry = {**common, "type": "directory"}
            elif member.isreg():
                extracted = archive.extractfile(member)
                require(
                    extracted is not None
                    and 0 <= member.size <= MAX_INPUT_BYTES,
                    "PRESENTER_NATIVE_PAYLOAD_ENTRY_INVALID",
                    "presenter-control-verification",
                    {"filename": filename, "regular_readable": True},
                    {"path": path, "size": member.size},
                )
                digest = hashlib.sha256()
                observed_size = 0
                assert extracted is not None
                with extracted:
                    while True:
                        chunk = extracted.read(READ_CHUNK)
                        if not chunk:
                            break
                        observed_size += len(chunk)
                        require(
                            observed_size <= MAX_INPUT_BYTES,
                            "PRESENTER_NATIVE_PAYLOAD_ENTRY_INVALID",
                            "presenter-control-verification",
                            {"maximum": MAX_INPUT_BYTES},
                            {"path": path, "size": observed_size},
                        )
                        digest.update(chunk)
                require(
                    observed_size == member.size,
                    "PRESENTER_NATIVE_PAYLOAD_ENTRY_INVALID",
                    "presenter-control-verification",
                    {"declared_and_read_size": member.size},
                    {"path": path, "read_size": observed_size},
                )
                entry = {
                    **common,
                    "sha256": digest.hexdigest(),
                    "size": observed_size,
                    "type": "regular",
                }
            elif member.issym():
                require(
                    isinstance(member.linkname, str)
                    and member.linkname
                    and "\0" not in member.linkname,
                    "PRESENTER_NATIVE_PAYLOAD_ENTRY_INVALID",
                    "presenter-control-verification",
                    {"symlink_target": "safe_nonempty"},
                    {"path": path, "target": member.linkname},
                )
                entry = {
                    **common,
                    "target": member.linkname,
                    "type": "symlink",
                }
            records[path] = {
                "entry": entry,
                "payload_gid": member.gid,
                "payload_uid": member.uid,
                "path": path,
            }
            require(
                len(records) <= 100_000,
                "PRESENTER_PATH_UNION_OVERSIZED",
                "presenter-control-verification",
                {"maximum_paths": 100_000},
                {"filename": filename, "paths": len(records)},
            )
    except RunnerError:
        raise
    except (
        OSError,
        RecursionError,
        UnicodeError,
        ValueError,
        tarfile.TarError,
    ) as exc:
        fail(
            "PRESENTER_PAYLOAD_TAR_INVALID",
            "presenter-control-verification",
            {"filename": filename, "tar": "complete"},
            {"error": str(exc)[:MAX_ERROR_BYTES]},
        )
    finally:
        archive_end_offset = archive.offset
        archive.close()
    require(
        root_seen and member_count > 1,
        "PRESENTER_PAYLOAD_TAR_INVALID",
        "presenter-control-verification",
        {"root_entry_and_payload": True},
        {"filename": filename, "members": member_count},
    )
    return {
        "archive_paths": sorted(all_paths),
        "archive_paths_sha256": sha256_bytes(
            canonical_bytes(sorted(all_paths))
        ),
        "entries": [records[path] for path in sorted(records)],
        "archive_end_offset": archive_end_offset,
        "member_count": member_count,
        "regular_bytes": regular_bytes,
    }


class BoundedHashingReader:
    def __init__(self, raw: Any, maximum: int) -> None:
        self.raw = raw
        self.maximum = maximum
        self.count = 0
        self.digest = hashlib.sha256()
        self.tail = bytearray()
        self.history = bytearray()
        self.history_start = 0

    def read(self, size: int = -1) -> bytes:
        remaining = self.maximum - self.count
        request = (
            remaining + 1
            if size is None or size < 0
            else min(size, remaining + 1)
        )
        chunk = self.raw.read(request)
        if not chunk:
            return b""
        self.count += len(chunk)
        require(
            self.count <= self.maximum,
            "PRESENTER_PAYLOAD_TAR_OVERSIZED",
            "presenter-control-verification",
            {"maximum_tar_bytes": self.maximum},
            {"bytes": self.count},
        )
        self.digest.update(chunk)
        self.tail.extend(chunk)
        if len(self.tail) > 64 * 1024:
            del self.tail[: len(self.tail) - 64 * 1024]
        self.history.extend(chunk)
        if len(self.history) > 256 * 1024:
            removed = len(self.history) - 256 * 1024
            del self.history[:removed]
            self.history_start += removed
        return chunk

    def raw_range(self, start: int, end: int) -> bytes:
        require(
            self.history_start <= start <= end <= self.count,
            "PRESENTER_PAYLOAD_MEMBER_EXTENSION_FORBIDDEN",
            "presenter-control-verification",
            {"raw_tar_header_range": "retained"},
            {
                "available_end": self.count,
                "available_start": self.history_start,
                "end": end,
                "start": start,
            },
        )
        relative_start = start - self.history_start
        relative_end = end - self.history_start
        return bytes(self.history[relative_start:relative_end])


def read_presenter_payload_tar(
    *,
    argv: Sequence[str],
    cwd: Path,
    filename: str,
    roots: Mapping[str, Any],
) -> tuple[dict[str, Any], int, str]:
    # @ref LLP 0151#ubuntu-r4-presenter-superset-successor — the payload
    # authority transaction is bounded as a whole: stdout, stderr, runtime,
    # process lifetime, tar framing, and terminal padding all fail closed.
    try:
        process = subprocess.Popen(
            list(argv),
            cwd=str(cwd),
            env=presenter_helper_environment(),
            stdin=subprocess.DEVNULL,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            close_fds=True,
            start_new_session=True,
        )
    except OSError as exc:
        fail(
            "PRESENTER_PAYLOAD_TAR_READ_FAILED",
            "presenter-control-verification",
            {"filename": filename, "started": True},
            {"error": str(exc)[:MAX_ERROR_BYTES]},
        )
    assert process.stdout is not None
    assert process.stderr is not None
    stderr = bytearray()
    stderr_oversized = threading.Event()
    stderr_failure: list[str] = []

    def drain_stderr() -> None:
        try:
            while True:
                chunk = process.stderr.read(64 * 1024)
                if not chunk:
                    return
                if len(stderr) < MAX_ERROR_BYTES + 1:
                    stderr.extend(
                        chunk[: MAX_ERROR_BYTES + 1 - len(stderr)]
                    )
                if len(stderr) > MAX_ERROR_BYTES:
                    stderr_oversized.set()
        except BaseException as exc:
            stderr_failure.append(repr(exc)[:MAX_ERROR_BYTES])

    stderr_thread = threading.Thread(
        target=drain_stderr,
        name="presenter-payload-stderr",
        daemon=True,
    )
    stderr_thread.start()
    timed_out = threading.Event()

    def terminate_timeout() -> None:
        timed_out.set()
        try:
            os.killpg(process.pid, signal.SIGKILL)
        except OSError:
            pass

    timer = threading.Timer(60, terminate_timeout)
    timer.daemon = True
    timer.start()
    source_reader = BoundedHashingReader(
        process.stdout, MAX_INPUT_BYTES
    )
    returncode: int | None = None
    try:
        with tempfile.TemporaryFile(
            mode="w+b", prefix="expose-presenter-payload-"
        ) as backing:
            while True:
                chunk = source_reader.read(READ_CHUNK)
                if not chunk:
                    break
                remaining = memoryview(chunk)
                while remaining:
                    written = backing.write(remaining)
                    require(
                        isinstance(written, int) and written > 0,
                        "PRESENTER_PAYLOAD_TAR_READ_FAILED",
                        "presenter-control-verification",
                        {"temporary_backing_write": "complete"},
                        {"filename": filename, "written": written},
                    )
                    remaining = remaining[written:]
            backing.flush()
            process.stdout.close()
            returncode = process.wait(timeout=30)
            timer.cancel()
            stderr_thread.join(timeout=30)
            require(
                not stderr_thread.is_alive()
                and not stderr_failure
                and not timed_out.is_set()
                and not stderr_oversized.is_set()
                and returncode == 0
                and bytes(stderr) == b"",
                "PRESENTER_PAYLOAD_TAR_READ_FAILED",
                "presenter-control-verification",
                {
                    "filename": filename,
                    "exit": 0,
                    "stderr": "",
                    "timed_out": False,
                },
                {
                    "exit": returncode,
                    "stderr_bytes": len(stderr),
                    "stderr_read_error": (
                        stderr_failure[0] if stderr_failure else None
                    ),
                    "stderr_sha256": sha256_bytes(bytes(stderr)),
                    "timed_out": timed_out.is_set(),
                },
            )
            before = os.fstat(backing.fileno())
            require(
                stat.S_ISREG(before.st_mode)
                and before.st_size == source_reader.count
                and 0 < before.st_size <= MAX_INPUT_BYTES,
                "PRESENTER_PAYLOAD_TAR_READ_FAILED",
                "presenter-control-verification",
                {
                    "same_fd_backing": "bounded complete regular file"
                },
                {
                    "filename": filename,
                    "size": before.st_size,
                    "stream_size": source_reader.count,
                },
            )
            raw_preparse = prevalidate_raw_presenter_tar(
                backing, filename=filename
            )
            backing.seek(0)
            parse_reader = BoundedHashingReader(
                backing, MAX_INPUT_BYTES
            )
            parsed = presenter_native_payload_entries_from_tar(
                parse_reader,
                filename=filename,
                roots=roots,
            )
            while parse_reader.read(READ_CHUNK):
                pass
            padding_size = (
                parse_reader.count - parsed["archive_end_offset"]
            )
            after = os.fstat(backing.fileno())
            require(
                parse_reader.count == source_reader.count
                and parse_reader.digest.hexdigest()
                == source_reader.digest.hexdigest()
                and parsed["archive_end_offset"]
                == raw_preparse["archive_end_offset"]
                and parsed["member_count"]
                == raw_preparse["logical_member_count"]
                and raw_preparse["tar_size"] == source_reader.count
                and parse_reader.count % 512 == 0
                and 1_024 <= padding_size <= 64 * 1024
                and padding_size <= len(parse_reader.tail)
                and bytes(parse_reader.tail[-padding_size:])
                == b"\0" * padding_size
                and _fd_stability_identity(before)
                == _fd_stability_identity(after),
                "PRESENTER_PAYLOAD_TAR_TRAILER_INVALID",
                "presenter-control-verification",
                {
                    "framing": 512,
                    "nul_padding_bytes": "1024..65536",
                    "raw_preparse_tarfile_same_fd": True,
                    "stream_hash_parse_hash": "exact",
                },
                {
                    "archive_end_offset":
                        parsed["archive_end_offset"],
                    "filename": filename,
                    "padding_bytes": padding_size,
                    "raw_preparse": raw_preparse,
                    "tar_bytes": parse_reader.count,
                },
            )
    except (OSError, subprocess.SubprocessError) as exc:
        try:
            os.killpg(process.pid, signal.SIGKILL)
        except OSError:
            pass
        try:
            process.wait(timeout=30)
        except BaseException:
            pass
        fail(
            "PRESENTER_PAYLOAD_TAR_READ_FAILED",
            "presenter-control-verification",
            {"filename": filename, "process_lifecycle": "bounded"},
            {
                "error": str(exc)[:MAX_ERROR_BYTES],
                "timed_out": timed_out.is_set()
                or isinstance(exc, subprocess.TimeoutExpired),
            },
        )
    except BaseException:
        try:
            os.killpg(process.pid, signal.SIGKILL)
        except OSError:
            pass
        try:
            process.wait(timeout=30)
        except BaseException:
            pass
        raise
    finally:
        timer.cancel()
        try:
            process.stdout.close()
        except OSError:
            pass
        stderr_thread.join(timeout=30)
        try:
            process.stderr.close()
        except OSError:
            pass
    return parsed, source_reader.count, source_reader.digest.hexdigest()


def presenter_native_payload_authority(
    entries: Sequence[PresenterEntry],
    deb_root: Path,
    dpkg_deb: Path,
    roots: Mapping[str, Any],
) -> dict[str, Any]:
    """Derive exact native-root payload bytes before package mutation."""

    packages: list[dict[str, Any]] = []
    union: dict[str, dict[str, Any]] = {}
    archive_paths: set[str] = set()
    total_members = 0
    total_regular_bytes = 0
    total_tar_bytes = 0
    for presenter in entries:
        argv = [
            str(dpkg_deb),
            "--fsys-tarfile",
            str(deb_root / presenter.filename),
        ]
        parsed, byte_size, tar_sha256 = read_presenter_payload_tar(
            argv=argv,
            cwd=deb_root,
            filename=presenter.filename,
            roots=roots,
        )
        total_members += parsed["member_count"]
        total_regular_bytes += parsed["regular_bytes"]
        total_tar_bytes += byte_size
        require(
            total_members <= 100_000
            and total_regular_bytes <= 1024 * 1024 * 1024
            and total_tar_bytes <= 1024 * 1024 * 1024,
            "PRESENTER_PAYLOAD_SET_OVERSIZED",
            "presenter-control-verification",
            {
                "maximum_members": 100_000,
                "maximum_regular_bytes": 1024 * 1024 * 1024,
                "maximum_tar_bytes": 1024 * 1024 * 1024,
            },
            {
                "members": total_members,
                "regular_bytes": total_regular_bytes,
                "tar_bytes": total_tar_bytes,
            },
        )
        package_entries = parsed["entries"]
        package_record = {
            "archive_path_count": len(parsed["archive_paths"]),
            "archive_paths": parsed["archive_paths"],
            "archive_paths_sha256": parsed["archive_paths_sha256"],
            "entries": package_entries,
            "entries_sha256": sha256_bytes(
                canonical_bytes(package_entries)
            ),
            "entry_count": len(package_entries),
            "filename": presenter.filename,
            "member_count": parsed["member_count"],
            "regular_bytes": parsed["regular_bytes"],
            "tar_sha256": tar_sha256,
            "tar_size": byte_size,
        }
        packages.append(package_record)
        archive_paths.update(parsed["archive_paths"])
        for record in package_entries:
            path = record["path"]
            existing = union.get(path)
            if existing is None:
                union[path] = {
                    **record,
                    "owners": [presenter.filename],
                }
                continue
            require(
                existing["entry"] == record["entry"]
                and existing["payload_uid"] == record["payload_uid"]
                and existing["payload_gid"] == record["payload_gid"]
                and existing["entry"]["type"] == "directory",
                "PRESENTER_NATIVE_PAYLOAD_CONFLICT",
                "presenter-control-verification",
                {"duplicate_declarations": "identical_directories_only"},
                {
                    "owners": existing["owners"],
                    "path": path,
                    "new_owner": presenter.filename,
                },
            )
            existing["owners"].append(presenter.filename)
    union_records = [
        {
            **union[path],
            "owners": sorted(union[path]["owners"]),
        }
        for path in sorted(union)
    ]
    return {
        "aggregate": {
            "member_count": total_members,
            "regular_bytes": total_regular_bytes,
            "tar_bytes": total_tar_bytes,
        },
        "archive_path_count": len(archive_paths),
        "archive_paths": sorted(archive_paths),
        "archive_paths_sha256": sha256_bytes(
            canonical_bytes(sorted(archive_paths))
        ),
        "entry_count": len(union_records),
        "entries": union_records,
        "entries_sha256": sha256_bytes(canonical_bytes(union_records)),
        "format": "expose-presenter-native-payload-authority-v1",
        "package_count": len(packages),
        "packages": packages,
        "roots": dict(roots),
    }


def _native_payload_record_valid(
    value: Any,
    *,
    roots: Mapping[str, Any],
) -> bool:
    if not isinstance(value, dict) or set(value) != {
        "entry",
        "path",
        "payload_gid",
        "payload_uid",
    }:
        return False
    entry = value.get("entry")
    if (
        not isinstance(entry, dict)
        or value.get("payload_gid") != 0
        or value.get("payload_uid") != 0
    ):
        return False
    entry_type = entry.get("type")
    expected_fields = {"mode", "path", "root", "type"}
    if entry_type == "regular":
        expected_fields |= {"sha256", "size"}
    elif entry_type == "symlink":
        expected_fields.add("target")
    elif entry_type != "directory":
        return False
    if (
        set(entry) != expected_fields
        or type(entry.get("mode")) is not int
        or not (0 <= entry["mode"] <= 0o7777)
        or not isinstance(entry.get("root"), str)
        or not isinstance(entry.get("path"), str)
    ):
        return False
    try:
        absolute = _native_closure_absolute_path(entry, roots)
    except RunnerError:
        return False
    if absolute != value.get("path"):
        return False
    if entry_type == "regular":
        return (
            type(entry.get("size")) is int
            and 0 <= entry["size"] <= MAX_INPUT_BYTES
            and re.fullmatch(
                r"[0-9a-f]{64}", str(entry.get("sha256"))
            )
            is not None
        )
    if entry_type == "symlink":
        return (
            isinstance(entry.get("target"), str)
            and bool(entry["target"])
            and "\0" not in entry["target"]
        )
    return True


def _presenter_archive_paths_valid(value: Any) -> bool:
    if (
        not isinstance(value, list)
        or len(value) > 100_000
        or not all(isinstance(path, str) for path in value)
        or value != sorted(value)
        or len(value) != len(set(value))
    ):
        return False
    for path in value:
        if not isinstance(path, str) or not path.startswith("/"):
            return False
        try:
            normalized = _deb_member_absolute_path(
                f".{path}",
                directory=False,
                label="presenter payload authority path",
            )
        except RunnerError:
            return False
        if normalized != path:
            return False
    return True


def validate_presenter_native_payload_authority(
    value: Any,
    entries: Sequence[PresenterEntry],
) -> dict[str, Any]:
    roots = expected_build_toolchain_static()["roots"]
    packages = value.get("packages") if isinstance(value, dict) else None
    union_records = value.get("entries") if isinstance(value, dict) else None
    archive_paths = (
        value.get("archive_paths") if isinstance(value, dict) else None
    )
    valid = (
        isinstance(value, dict)
        and set(value)
        == {
            "aggregate",
            "archive_path_count",
            "archive_paths",
            "archive_paths_sha256",
            "entry_count",
            "entries",
            "entries_sha256",
            "format",
            "package_count",
            "packages",
            "roots",
        }
        and value.get("format")
        == "expose-presenter-native-payload-authority-v1"
        and value.get("roots") == roots
        and isinstance(value.get("aggregate"), dict)
        and set(value["aggregate"])
        == {"member_count", "regular_bytes", "tar_bytes"}
        and type(value["aggregate"].get("member_count")) is int
        and 0 < value["aggregate"]["member_count"] <= 100_000
        and type(value["aggregate"].get("regular_bytes")) is int
        and 0 <= value["aggregate"]["regular_bytes"] <= 1024 * 1024 * 1024
        and type(value["aggregate"].get("tar_bytes")) is int
        and 0 < value["aggregate"]["tar_bytes"] <= 1024 * 1024 * 1024
        and _presenter_archive_paths_valid(archive_paths)
        and value.get("archive_path_count") == len(archive_paths)
        and value.get("archive_paths_sha256")
        == sha256_bytes(canonical_bytes(archive_paths))
        and value.get("package_count") == len(entries)
        and isinstance(packages, list)
        and len(packages) == len(entries)
        and isinstance(union_records, list)
        and value.get("entry_count") == len(union_records)
        and value.get("entries_sha256")
        == sha256_bytes(canonical_bytes(union_records))
    )
    reconstructed: dict[str, dict[str, Any]] = {}
    reconstructed_archive_paths: set[str] = set()
    if valid:
        assert isinstance(packages, list)
        for presenter, package in zip(entries, packages):
            package_entries = (
                package.get("entries")
                if isinstance(package, dict)
                else None
            )
            if not (
                isinstance(package, dict)
                and set(package)
                == {
                    "archive_path_count",
                    "archive_paths",
                    "archive_paths_sha256",
                    "entries",
                    "entries_sha256",
                    "entry_count",
                    "filename",
                    "member_count",
                    "regular_bytes",
                    "tar_sha256",
                    "tar_size",
                }
                and package.get("filename") == presenter.filename
                and _presenter_archive_paths_valid(
                    package.get("archive_paths")
                )
                and package.get("archive_path_count")
                == len(package["archive_paths"])
                and package.get("archive_paths_sha256")
                == sha256_bytes(canonical_bytes(package["archive_paths"]))
                and isinstance(package_entries, list)
                and package.get("entry_count") == len(package_entries)
                and package.get("entries_sha256")
                == sha256_bytes(canonical_bytes(package_entries))
                and re.fullmatch(
                    r"[0-9a-f]{64}", str(package.get("tar_sha256"))
                )
                is not None
                and type(package.get("tar_size")) is int
                and 1_024 <= package["tar_size"] <= MAX_INPUT_BYTES
                and package["tar_size"] % 512 == 0
                and type(package.get("member_count")) is int
                and 1 < package["member_count"] <= 20_000
                and package["member_count"]
                == package["archive_path_count"] + 1
                and package["tar_size"]
                >= (package["member_count"] + 2) * 512
                and type(package.get("regular_bytes")) is int
                and 0 <= package["regular_bytes"] <= MAX_INPUT_BYTES
                and all(
                    _native_payload_record_valid(record, roots=roots)
                    for record in package_entries
                )
                and [
                    record["path"] for record in package_entries
                ]
                == sorted(
                    record["path"] for record in package_entries
                )
                and all(
                    record["path"] in package["archive_paths"]
                    for record in package_entries
                )
            ):
                valid = False
                break
            reconstructed_archive_paths.update(package["archive_paths"])
            for record in package_entries:
                path = record["path"]
                existing = reconstructed.get(path)
                if existing is None:
                    reconstructed[path] = {
                        **record,
                        "owners": [presenter.filename],
                    }
                elif (
                    existing["entry"] == record["entry"]
                    and existing["payload_uid"]
                    == record["payload_uid"]
                    and existing["payload_gid"]
                    == record["payload_gid"]
                    and existing["entry"]["type"] == "directory"
                ):
                    existing["owners"].append(presenter.filename)
                else:
                    valid = False
                    break
            if not valid:
                break
    expected_union = [
        {
            **reconstructed[path],
            "owners": sorted(reconstructed[path]["owners"]),
        }
        for path in sorted(reconstructed)
    ]
    valid = (
        valid
        and union_records == expected_union
        and archive_paths == sorted(reconstructed_archive_paths)
        and all(
            isinstance(record, dict)
            and set(record)
            == {
                "entry",
                "owners",
                "path",
                "payload_gid",
                "payload_uid",
            }
            and isinstance(record.get("owners"), list)
            and record["owners"] == sorted(set(record["owners"]))
            for record in union_records or []
        )
        and value["aggregate"]
        == {
            "member_count": sum(
                package["member_count"] for package in packages or []
            ),
            "regular_bytes": sum(
                package["regular_bytes"] for package in packages or []
            ),
            "tar_bytes": sum(
                package["tar_size"] for package in packages or []
            ),
        }
    )
    if valid:
        authority_raw = canonical_bytes(value)
        valid = (
            len(authority_raw) == PRESENTER_NATIVE_PAYLOAD_AUTHORITY_SIZE
            and sha256_bytes(authority_raw)
            == PRESENTER_NATIVE_PAYLOAD_AUTHORITY_SHA256
        )
    require(
        valid,
        "PRESENTER_NATIVE_PAYLOAD_AUTHORITY_INVALID",
        "presenter-control-verification",
        {"reconstructable_native_payload_union": True},
        {
            "entry_count": (
                len(union_records)
                if isinstance(union_records, list)
                else None
            ),
            "package_count": (
                len(packages) if isinstance(packages, list) else None
            ),
        },
    )
    assert isinstance(value, dict)
    return dict(value)


def generated_native_output_policy() -> dict[str, Any]:
    rules = json.loads(json.dumps(GENERATED_NATIVE_OUTPUT_RULES))
    return {
        "format": "expose-generated-native-output-policy-v1",
        "rule_count": len(rules),
        "rules": rules,
        "rules_sha256": sha256_bytes(canonical_bytes(rules)),
    }


def validate_generated_native_output_policy(value: Any) -> dict[str, Any]:
    expected = generated_native_output_policy()
    require(
        value == expected,
        "GENERATED_NATIVE_OUTPUT_POLICY_INVALID",
        "presenter-control-verification",
        expected,
        value,
    )
    return expected


def _expected_regular_state(
    expected: Mapping[str, Any],
) -> dict[str, Any]:
    observed = filesystem_path_state(Path(str(expected["path"])))
    require(
        observed.get("exists") is True
        and observed.get("kind") == "regular"
        and observed.get("mode") == expected.get("mode")
        and observed.get("sha256") == expected.get("sha256")
        and observed.get("size") == expected.get("size")
        and observed.get("uid") == 0
        and observed.get("gid") == 0
        and observed.get("nlink") == 1,
        "GENERATED_NATIVE_OUTPUT_AUTHORITY_MISMATCH",
        "presenter-control-verification",
        {
            **dict(expected),
            "gid": 0,
            "kind": "regular",
            "nlink": 1,
            "uid": 0,
        },
        observed,
    )
    return observed


def _expected_regular_authority_state(
    expected: Mapping[str, Any],
) -> dict[str, Any]:
    """Capture reviewed bytes without claiming an unaudited inode locator."""

    observed = _expected_regular_state(expected)
    return {
        key: item
        for key, item in observed.items()
        if key not in {"device", "inode"}
    }


def _regular_state_matches_expected(
    value: Any,
    expected: Mapping[str, Any],
) -> bool:
    return (
        isinstance(value, dict)
        and set(value)
        == {
            "device",
            "exists",
            "gid",
            "inode",
            "kind",
            "mode",
            "nlink",
            "path",
            "sha256",
            "size",
            "uid",
        }
        and value.get("exists") is True
        and value.get("kind") == "regular"
        and value.get("path") == expected.get("path")
        and value.get("mode") == expected.get("mode")
        and value.get("sha256") == expected.get("sha256")
        and value.get("size") == expected.get("size")
        and value.get("uid") == 0
        and value.get("gid") == 0
        and value.get("nlink") == 1
        and _positive_integer(value.get("device"))
        and _positive_integer(value.get("inode"))
    )


def _regular_authority_state_matches_expected(
    value: Any,
    expected: Mapping[str, Any],
) -> bool:
    return (
        isinstance(value, dict)
        and set(value)
        == {
            "exists",
            "gid",
            "kind",
            "mode",
            "nlink",
            "path",
            "sha256",
            "size",
            "uid",
        }
        and value.get("exists") is True
        and value.get("kind") == "regular"
        and value.get("path") == expected.get("path")
        and value.get("mode") == expected.get("mode")
        and value.get("sha256") == expected.get("sha256")
        and value.get("size") == expected.get("size")
        and value.get("uid") == 0
        and value.get("gid") == 0
        and value.get("nlink") == 1
    )


def attest_preexisting_generated_output_authority(
    before_state: Sequence[PackageIdentity],
) -> dict[str, Any]:
    glib_rule = next(
        rule
        for rule in GENERATED_NATIVE_OUTPUT_RULES
        if rule["role"] == "gio-modules-cache"
    )
    owner = glib_rule["owner"]
    required_identity = PackageIdentity(
        package=owner["package"],
        version=owner["version"],
        architecture=owner["architecture"],
        filename="",
    )
    require(
        any(
            item.package == required_identity.package
            and item.version == required_identity.version
            and item.architecture == required_identity.architecture
            for item in before_state
        ),
        "GENERATED_OUTPUT_PREEXISTING_PACKAGE_MISMATCH",
        "presenter-package-state",
        {
            "architecture": required_identity.architecture,
            "package": required_identity.package,
            "version": required_identity.version,
        },
        {"installed": False},
    )
    records = [
        _expected_regular_authority_state(source)
        for source in (
            *glib_rule["control_files"],
            glib_rule["generator"],
        )
    ]
    return {
        "format": "expose-generated-output-preexisting-authority-v1",
        "package": dict(owner),
        "records": records,
        "records_sha256": sha256_bytes(canonical_bytes(records)),
        "status": "PASS",
    }


def validate_preexisting_generated_output_authority(
    value: Any,
    before_state: Sequence[PackageIdentity],
) -> dict[str, Any]:
    glib_rule = next(
        rule
        for rule in GENERATED_NATIVE_OUTPUT_RULES
        if rule["role"] == "gio-modules-cache"
    )
    owner = glib_rule["owner"]
    records = value.get("records") if isinstance(value, dict) else None
    expected_sources = (
        *glib_rule["control_files"],
        glib_rule["generator"],
    )
    valid = (
        isinstance(value, dict)
        and set(value)
        == {
            "format",
            "package",
            "records",
            "records_sha256",
            "status",
        }
        and value.get("format")
        == "expose-generated-output-preexisting-authority-v1"
        and value.get("package") == owner
        and value.get("status") == "PASS"
        and isinstance(records, list)
        and len(records) == len(expected_sources)
        and all(
            _regular_authority_state_matches_expected(record, expected)
            for record, expected in zip(records, expected_sources)
        )
        and value.get("records_sha256")
        == sha256_bytes(canonical_bytes(records))
        and any(
            item.package == owner["package"]
            and item.version == owner["version"]
            and item.architecture == owner["architecture"]
            for item in before_state
        )
    )
    require(
        valid,
        "GENERATED_OUTPUT_PREEXISTING_AUTHORITY_INVALID",
        "evidence-validation",
        {"exact_preexisting_generator_authority": True},
        {"value": value},
    )
    assert isinstance(value, dict)
    return dict(value)


def _generated_output_input_records(
    payload_by_path: Mapping[str, Mapping[str, Any]],
    rule: Mapping[str, Any],
) -> list[dict[str, Any]]:
    input_policy = rule["input_set"]
    input_directory = Path(input_policy["directory"])
    explicit_paths = input_policy.get("paths")
    selected = [
        payload_by_path[path]
        for path in sorted(payload_by_path)
        if (
            (
                isinstance(explicit_paths, (list, tuple))
                and path in explicit_paths
            )
            or (
                not isinstance(explicit_paths, (list, tuple))
                and Path(path).parent == input_directory
                and path.endswith(".so")
            )
        )
    ]
    require(
        all(
            isinstance(record, Mapping)
            and isinstance(record.get("entry"), Mapping)
            and record["entry"].get("type") == "regular"
            and {"mode", "path", "root", "sha256", "size", "type"}
            == set(record["entry"])
            for record in selected
        ),
        "GENERATED_OUTPUT_INPUT_TYPE_INVALID",
        "presenter-package-state",
        {"input_types": ["regular"]},
        {
            "paths": [
                record.get("path")
                for record in selected
                if isinstance(record, Mapping)
            ],
        },
    )
    return [
        {
            "mode": record["entry"]["mode"],
            "path": record["path"],
            "reviewed_owners": list(record["owners"]),
            "sha256": record["entry"]["sha256"],
            "size": record["entry"]["size"],
            "type": record["entry"]["type"],
        }
        for record in selected
    ]


def attest_generated_native_outputs(
    payload_authority: Mapping[str, Any],
    entries: Sequence[PresenterEntry],
    presenter_identities: Sequence[PackageIdentity],
) -> dict[str, Any]:
    validated_payload = validate_presenter_native_payload_authority(
        payload_authority,
        entries,
    )
    payload_by_path = {
        record["path"]: record
        for record in validated_payload["entries"]
    }
    owner_by_filename = {
        item.filename:
        f"{item.package}:{item.architecture}={item.version}"
        for item in presenter_identities
    }
    records: list[dict[str, Any]] = []
    for rule in GENERATED_NATIVE_OUTPUT_RULES:
        owner = rule["owner"]
        filename = owner.get("filename")
        if isinstance(filename, str):
            require(
                filename in owner_by_filename
                and owner_by_filename[filename]
                == (
                    f"{owner['package']}:{owner['architecture']}="
                    f"{owner['version']}"
                ),
                "GENERATED_OUTPUT_OWNER_IDENTITY_MISMATCH",
                "presenter-package-state",
                owner,
                {"filename": filename},
            )
        reviewed_input_owner = rule.get(
            "reviewed_input_owner_filename"
        )
        if isinstance(reviewed_input_owner, str):
            require(
                reviewed_input_owner in owner_by_filename,
                "GENERATED_OUTPUT_OWNER_IDENTITY_MISMATCH",
                "presenter-package-state",
                {"filename": reviewed_input_owner},
                {"reviewed": False},
            )
        control_states = [
            _expected_regular_authority_state(control)
            for control in rule["control_files"]
        ]
        generator_state = _expected_regular_state(rule["generator"])
        output_state = _expected_regular_state(rule["output"])
        input_policy = rule["input_set"]
        input_directory = Path(input_policy["directory"])
        input_records = _generated_output_input_records(
            payload_by_path, rule
        )
        require(
            len(input_records) == input_policy["count"]
            and all(record["type"] == "regular" for record in input_records)
            and sha256_bytes(canonical_bytes(input_records))
            == input_policy["sha256"],
            "GENERATED_OUTPUT_INPUT_SET_MISMATCH",
            "presenter-package-state",
            {
                "count": input_policy["count"],
                "sha256": input_policy["sha256"],
            },
            {
                "count": len(input_records),
                "sha256": sha256_bytes(canonical_bytes(input_records)),
            },
        )
        legacy = input_policy.get("legacy_directory")
        legacy_path_state = None
        if isinstance(legacy, str):
            legacy_path_state = filesystem_path_state(Path(legacy))
            require(
                legacy_path_state == {"exists": False, "path": legacy},
                "GENERATED_OUTPUT_LEGACY_PATH_PRESENT",
                "presenter-package-state",
                {"path": legacy, "exists": False},
                legacy_path_state,
            )
        with os.scandir(input_directory) as iterator:
            directory_names = sorted(entry.name for entry in iterator)
        expected_names = sorted(
            [
                Path(record["path"]).name
                for record in input_records
            ]
            + (
                [Path(rule["output"]["path"]).name]
                if Path(rule["output"]["path"]).parent == input_directory
                else []
            )
        )
        require(
            directory_names == expected_names,
            "GENERATED_OUTPUT_INPUT_DIRECTORY_EXPANDED",
            "presenter-package-state",
            {"entries": expected_names},
            {"entries": directory_names},
        )
        records.append(
            {
                "control_files": control_states,
                "generator": generator_state,
                "input_records": input_records,
                "input_records_sha256": sha256_bytes(
                    canonical_bytes(input_records)
                ),
                "input_directory_entries": directory_names,
                "legacy_path_state": legacy_path_state,
                "output": output_state,
                "role": rule["role"],
            }
        )
    return {
        "format": "expose-generated-native-output-attestation-v1",
        "records": records,
        "records_sha256": sha256_bytes(canonical_bytes(records)),
        "rule_count": len(records),
        "status": "PASS",
    }


def validate_generated_native_output_attestation(
    value: Any,
    payload_authority: Mapping[str, Any],
    entries: Sequence[PresenterEntry],
    presenter_identities: Sequence[PackageIdentity] = (),
) -> dict[str, Any]:
    payload = validate_presenter_native_payload_authority(
        payload_authority, entries
    )
    payload_by_path = {
        record["path"]: record for record in payload["entries"]
    }
    identity_by_filename = {
        item.filename: item for item in presenter_identities
    }
    presenter_filenames = {entry.filename for entry in entries}
    records = value.get("records") if isinstance(value, dict) else None
    valid = (
        isinstance(value, dict)
        and set(value)
        == {
            "format",
            "records",
            "records_sha256",
            "rule_count",
            "status",
        }
        and value.get("format")
        == "expose-generated-native-output-attestation-v1"
        and value.get("status") == "PASS"
        and isinstance(records, list)
        and value.get("rule_count") == len(GENERATED_NATIVE_OUTPUT_RULES)
        and len(records) == len(GENERATED_NATIVE_OUTPUT_RULES)
        and value.get("records_sha256")
        == sha256_bytes(canonical_bytes(records))
    )
    if valid:
        assert isinstance(records, list)
        for record, rule in zip(records, GENERATED_NATIVE_OUTPUT_RULES):
            owner = rule["owner"]
            filename = owner.get("filename")
            reviewed_input_owner = rule.get(
                "reviewed_input_owner_filename"
            )
            input_records = _generated_output_input_records(
                payload_by_path, rule
            )
            input_directory = Path(rule["input_set"]["directory"])
            expected_names = sorted(
                [
                    Path(item["path"]).name for item in input_records
                ]
                + (
                    [Path(rule["output"]["path"]).name]
                    if Path(rule["output"]["path"]).parent
                    == input_directory
                    else []
                )
            )
            legacy = rule["input_set"].get("legacy_directory")
            expected_legacy = (
                {"exists": False, "path": legacy}
                if isinstance(legacy, str)
                else None
            )
            owner_identity = (
                identity_by_filename.get(filename)
                if isinstance(filename, str)
                else None
            )
            if not (
                isinstance(record, dict)
                and set(record)
                == {
                    "control_files",
                    "generator",
                    "input_directory_entries",
                    "input_records",
                    "input_records_sha256",
                    "legacy_path_state",
                    "output",
                    "role",
                }
                and record.get("role") == rule["role"]
                and isinstance(record.get("control_files"), list)
                and len(record["control_files"])
                == len(rule["control_files"])
                and all(
                    _regular_authority_state_matches_expected(
                        observed, expected
                    )
                    for observed, expected in zip(
                        record["control_files"],
                        rule["control_files"],
                    )
                )
                and _regular_state_matches_expected(
                    record.get("generator"), rule["generator"]
                )
                and _regular_state_matches_expected(
                    record.get("output"), rule["output"]
                )
                and record.get("input_records") == input_records
                and record.get("input_records_sha256")
                == sha256_bytes(canonical_bytes(input_records))
                and len(input_records) == rule["input_set"]["count"]
                and record.get("input_records_sha256")
                == rule["input_set"]["sha256"]
                and record.get("input_directory_entries")
                == expected_names
                and record.get("legacy_path_state") == expected_legacy
                and (
                    not isinstance(filename, str)
                    or (
                        (
                            owner_identity is not None
                            and owner_identity.package == owner["package"]
                            and owner_identity.version == owner["version"]
                            and owner_identity.architecture
                            == owner["architecture"]
                        )
                        if presenter_identities
                        else filename in presenter_filenames
                    )
                )
                and (
                    not isinstance(reviewed_input_owner, str)
                    or (
                        reviewed_input_owner in identity_by_filename
                        if presenter_identities
                        else reviewed_input_owner in presenter_filenames
                    )
                )
            ):
                valid = False
                break
    require(
        valid,
        "GENERATED_NATIVE_OUTPUT_ATTESTATION_INVALID",
        "evidence-validation",
        {"exact_generated_output_attestation": True},
        {"value": value},
    )
    assert isinstance(value, dict)
    return dict(value)


def reviewed_generated_control_members(
    entries: Sequence[PresenterEntry],
    deb_root: Path,
    dpkg_deb: Path,
    executor: CommandExecutor,
) -> dict[str, Any]:
    by_filename = {entry.filename: entry for entry in entries}
    records: list[dict[str, Any]] = []
    for rule in GENERATED_NATIVE_OUTPUT_RULES:
        owner = rule["owner"]
        filename = owner.get("filename")
        if not isinstance(filename, str):
            continue
        require(
            filename in by_filename,
            "GENERATED_OUTPUT_OWNER_NOT_REVIEWED",
            "presenter-control-verification",
            {"filename": filename, "in_presenter_manifest": True},
            {"in_presenter_manifest": False},
        )
        result = executor.run(
            [
                str(dpkg_deb),
                "--ctrl-tarfile",
                str(deb_root / filename),
            ],
            environment=presenter_helper_environment(),
            cwd=deb_root,
            timeout=30,
        )
        require(
            result.returncode == 0
            and bool(result.stdout)
            and len(result.stdout) <= MAX_OUTPUT_BYTES,
            "GENERATED_OUTPUT_CONTROL_TAR_READ_FAILED",
            "presenter-control-verification",
            {"filename": filename, "exit": 0},
            {
                "exit": result.returncode,
                "stderr_sha256": sha256_bytes(result.stderr),
            },
        )
        try:
            archive = tarfile.open(
                fileobj=io.BytesIO(result.stdout), mode="r:"
            )
        except (OSError, tarfile.TarError) as exc:
            fail(
                "GENERATED_OUTPUT_CONTROL_TAR_INVALID",
                "presenter-control-verification",
                {"filename": filename, "tar": "valid"},
                {"error": str(exc)[:MAX_ERROR_BYTES]},
            )
        members: dict[str, dict[str, Any]] = {}
        try:
            for member in archive:
                name = member.name.removeprefix("./").rstrip("/")
                if name not in {"postinst", "triggers"}:
                    continue
                require(
                    name not in members and member.isreg(),
                    "GENERATED_OUTPUT_CONTROL_MEMBER_INVALID",
                    "presenter-control-verification",
                    {
                        "filename": filename,
                        "member": name,
                        "unique_regular": True,
                    },
                    {"duplicate": name in members},
                )
                stream = archive.extractfile(member)
                require(
                    stream is not None
                    and 0 <= member.size <= MAX_ERROR_BYTES,
                    "GENERATED_OUTPUT_CONTROL_MEMBER_INVALID",
                    "presenter-control-verification",
                    {"maximum": MAX_ERROR_BYTES},
                    {"filename": filename, "member": name},
                )
                assert stream is not None
                with stream:
                    raw = stream.read(MAX_ERROR_BYTES + 1)
                require(
                    len(raw) == member.size
                    and len(raw) <= MAX_ERROR_BYTES,
                    "GENERATED_OUTPUT_CONTROL_MEMBER_INVALID",
                    "presenter-control-verification",
                    {"declared_and_read_size": member.size},
                    {"filename": filename, "member": name, "size": len(raw)},
                )
                members[name] = {
                    "mode": member.mode,
                    "name": name,
                    "sha256": sha256_bytes(raw),
                    "size": len(raw),
                }
        finally:
            archive.close()
        expected_members = {
            Path(control["path"]).suffix.removeprefix("."): {
                "mode": control["mode"],
                "name": Path(control["path"]).suffix.removeprefix("."),
                "sha256": control["sha256"],
                "size": control["size"],
            }
            for control in rule["control_files"]
        }
        require(
            members == expected_members,
            "GENERATED_OUTPUT_CONTROL_MEMBER_MISMATCH",
            "presenter-control-verification",
            {"filename": filename, "members": expected_members},
            {"members": members},
        )
        records.append(
            {
                "filename": filename,
                "members": [
                    members[name] for name in sorted(members)
                ],
                "role": rule["role"],
                "tar_sha256": sha256_bytes(result.stdout),
                "tar_size": len(result.stdout),
            }
        )
    return {
        "format": "expose-reviewed-generated-control-members-v1",
        "record_count": len(records),
        "records": records,
        "records_sha256": sha256_bytes(canonical_bytes(records)),
    }


def validate_reviewed_generated_control_members(
    value: Any,
    entries: Sequence[PresenterEntry],
) -> dict[str, Any]:
    records = value.get("records") if isinstance(value, dict) else None
    expected_filenames = {entry.filename for entry in entries}
    expected_rules = [
        rule
        for rule in GENERATED_NATIVE_OUTPUT_RULES
        if isinstance(rule["owner"].get("filename"), str)
    ]
    valid = (
        isinstance(value, dict)
        and set(value)
        == {"format", "record_count", "records", "records_sha256"}
        and value.get("format")
        == "expose-reviewed-generated-control-members-v1"
        and isinstance(records, list)
        and len(records) == len(expected_rules)
        and value.get("record_count") == len(records)
        and value.get("records_sha256")
        == sha256_bytes(canonical_bytes(records))
    )
    if valid:
        assert isinstance(records, list)
        for record, rule in zip(records, expected_rules):
            filename = rule["owner"]["filename"]
            expected_members = sorted(
                (
                    {
                        "mode": control["mode"],
                        "name": Path(control["path"]).suffix.removeprefix("."),
                        "sha256": control["sha256"],
                        "size": control["size"],
                    }
                    for control in rule["control_files"]
                ),
                key=lambda item: item["name"],
            )
            if not (
                isinstance(record, dict)
                and set(record)
                == {
                    "filename",
                    "members",
                    "role",
                    "tar_sha256",
                    "tar_size",
                }
                and filename in expected_filenames
                and record.get("filename") == filename
                and record.get("role") == rule["role"]
                and record.get("members") == expected_members
                and re.fullmatch(
                    r"[0-9a-f]{64}", str(record.get("tar_sha256"))
                )
                is not None
                and type(record.get("tar_size")) is int
                and 0 < record["tar_size"] <= MAX_OUTPUT_BYTES
            ):
                valid = False
                break
    if valid:
        authority_raw = canonical_bytes(value)
        valid = (
            len(authority_raw)
            == PRESENTER_GENERATED_CONTROL_AUTHORITY_SIZE
            and sha256_bytes(authority_raw)
            == PRESENTER_GENERATED_CONTROL_AUTHORITY_SHA256
        )
    require(
        valid,
        "GENERATED_OUTPUT_CONTROL_AUTHORITY_INVALID",
        "presenter-control-verification",
        {"exact_reviewed_control_members": True},
        {"value": value},
    )
    assert isinstance(value, dict)
    return dict(value)


def validate_presenter_control_report_authority(
    value: Any,
    *,
    phase: str,
) -> dict[str, Any]:
    try:
        raw = canonical_bytes(value) if isinstance(value, dict) else b""
    except (TypeError, ValueError):
        raw = b""
    require(
        isinstance(value, dict)
        and len(raw) == PRESENTER_CONTROL_REPORT_V3_SIZE
        and sha256_bytes(raw) == PRESENTER_CONTROL_REPORT_V3_SHA256,
        "PRESENTER_CONTROL_REPORT_AUTHORITY_INVALID",
        phase,
        {
            "sha256": PRESENTER_CONTROL_REPORT_V3_SHA256,
            "size": PRESENTER_CONTROL_REPORT_V3_SIZE,
        },
        {
            "sha256": sha256_bytes(raw),
            "size": len(raw),
            "type": type(value).__name__,
        },
    )
    return dict(value)


def presenter_declared_path_inventory(
    entries: Sequence[PresenterEntry],
    deb_root: Path,
    dpkg_deb: Path,
    executor: CommandExecutor,
) -> dict[str, Any]:
    """Preparse every fixed deb into one reconstructable path universe."""

    paths: set[str] = set()
    package_records: list[dict[str, Any]] = []
    for entry in entries:
        result = executor.run(
            [str(dpkg_deb), "--contents", str(deb_root / entry.filename)],
            environment=presenter_helper_environment(),
            cwd=deb_root,
            timeout=30,
        )
        require(
            result.returncode == 0
            and result.stdout.endswith(b"\n")
            and b"\0" not in result.stdout,
            "PRESENTER_CONTENTS_READ_FAILED",
            "presenter-mutation-audit",
            {"filename": entry.filename, "exit": 0},
            {
                "exit": result.returncode,
                "stderr_sha256": sha256_bytes(result.stderr),
            },
        )
        try:
            lines = result.stdout.decode("utf-8").splitlines()
        except UnicodeDecodeError as exc:
            fail(
                "PRESENTER_CONTENTS_INVALID",
                "presenter-mutation-audit",
                {"filename": entry.filename, "utf8": True},
                {"error": str(exc)[:MAX_ERROR_BYTES]},
            )
        package_paths: set[str] = set()
        for line in lines:
            fields = line.split(maxsplit=5)
            require(
                len(fields) == 6 and fields[5].startswith("./"),
                "PRESENTER_CONTENTS_INVALID",
                "presenter-mutation-audit",
                {"filename": entry.filename, "canonical_line": True},
                {"line": line[:512]},
            )
            relative = fields[5].split(" -> ", 1)[0].rstrip("/")
            if relative in {"", "."}:
                continue
            path = "/" + relative.removeprefix("./")
            require(
                os.path.normpath(path) == path
                and "\n" not in path
                and "\r" not in path,
                "PRESENTER_CONTENTS_INVALID",
                "presenter-mutation-audit",
                {"canonical_absolute_path": True},
                {"path": path[:512]},
            )
            package_paths.add(path)
            paths.add(path)
            require(
                len(package_paths) <= 100_000 and len(paths) <= 100_000,
                "PRESENTER_PATH_UNION_OVERSIZED",
                "presenter-mutation-audit",
                {"maximum_paths": 100_000},
                {
                    "filename": entry.filename,
                    "package_paths": len(package_paths),
                    "union_paths": len(paths),
                },
            )
        canonical_package_paths = sorted(package_paths)
        package_records.append(
            {
                "filename": entry.filename,
                "path_count": len(canonical_package_paths),
                "paths": canonical_package_paths,
                "paths_sha256": sha256_bytes(
                    canonical_bytes(canonical_package_paths)
                ),
                "stdout_sha256": sha256_bytes(result.stdout),
            }
        )
    require(
        bool(paths),
        "PRESENTER_CONTENTS_INVALID",
        "presenter-mutation-audit",
        {"path_union_nonempty": True},
        {"path_union_nonempty": False},
    )
    canonical_paths = sorted(paths)
    # @ref LLP 0151#ubuntu-r4-presenter-superset-successor — the terminal
    # validator must be able to rebuild the exact pre-mutation audit universe
    # from each admitted archive, rather than trusting a free-standing union.
    return {
        "format": "expose-developer-presenter-path-inventory-v2",
        "package_count": len(package_records),
        "packages": package_records,
        "path_count": len(canonical_paths),
        "paths": canonical_paths,
        "paths_sha256": sha256_bytes(canonical_bytes(canonical_paths)),
    }


def presenter_declared_path_union(
    entries: Sequence[PresenterEntry],
    deb_root: Path,
    dpkg_deb: Path,
    executor: CommandExecutor,
) -> tuple[str, ...]:
    """Compatibility helper returning the inventory's canonical union."""

    inventory = presenter_declared_path_inventory(
        entries, deb_root, dpkg_deb, executor
    )
    return tuple(inventory["paths"])


def validate_presenter_declared_path_inventory(
    value: Any,
    entries: Sequence[PresenterEntry],
) -> tuple[str, ...]:
    packages = value.get("packages") if isinstance(value, dict) else None
    paths = value.get("paths") if isinstance(value, dict) else None
    expected_names = [entry.filename for entry in entries]
    valid = (
        isinstance(value, dict)
        and set(value)
        == {
            "format",
            "package_count",
            "packages",
            "path_count",
            "paths",
            "paths_sha256",
        }
        and value.get("format")
        == "expose-developer-presenter-path-inventory-v2"
        and value.get("package_count") == len(entries)
        and isinstance(packages, list)
        and len(packages) == len(entries)
        and isinstance(paths, list)
        and 0 < len(paths) <= 100_000
        and paths == sorted(set(paths))
        and value.get("path_count") == len(paths)
        and value.get("paths_sha256")
        == sha256_bytes(canonical_bytes(paths))
    )
    reconstructed: set[str] = set()
    if valid:
        assert isinstance(packages, list)
        for expected_name, record in zip(expected_names, packages):
            record_paths = (
                record.get("paths") if isinstance(record, dict) else None
            )
            if not (
                isinstance(record, dict)
                and set(record)
                == {
                    "filename",
                    "path_count",
                    "paths",
                    "paths_sha256",
                    "stdout_sha256",
                }
                and record.get("filename") == expected_name
                and isinstance(record_paths, list)
                and record_paths == sorted(set(record_paths))
                and 0 < len(record_paths) <= 100_000
                and record.get("path_count") == len(record_paths)
                and record.get("paths_sha256")
                == sha256_bytes(canonical_bytes(record_paths))
                and re.fullmatch(
                    r"[0-9a-f]{64}", str(record.get("stdout_sha256"))
                )
                is not None
                and all(
                    isinstance(path, str)
                    and path.startswith("/")
                    and os.path.normpath(path) == path
                    and "\n" not in path
                    and "\r" not in path
                    and "\0" not in path
                    for path in record_paths
                )
            ):
                valid = False
                break
            reconstructed.update(record_paths)
    valid = (
        valid
        and isinstance(paths, list)
        and sorted(reconstructed) == paths
    )
    if valid:
        authority_raw = canonical_bytes(value)
        valid = (
            len(authority_raw) == PRESENTER_DECLARED_PATH_AUTHORITY_SIZE
            and sha256_bytes(authority_raw)
            == PRESENTER_DECLARED_PATH_AUTHORITY_SHA256
        )
    require(
        valid,
        "PRESENTER_PATH_INVENTORY_INVALID",
        "presenter-mutation-audit",
        {
            "package_count": len(entries),
            "reconstructable_exact_union": True,
        },
        {"inventory": value},
    )
    assert isinstance(paths, list)
    return tuple(paths)


def filesystem_path_state(path: Path) -> dict[str, Any]:
    try:
        metadata = path.lstat()
    except OSError as exc:
        if exc.errno == errno.ENOENT:
            return {"exists": False, "path": str(path)}
        fail(
            "PRESENTER_PATH_SNAPSHOT_FAILED",
            "presenter-mutation-audit",
            {"path": str(path), "readable": True},
            {"error": str(exc)[:MAX_ERROR_BYTES]},
        )
    kind = (
        "regular"
        if stat.S_ISREG(metadata.st_mode)
        else "directory"
        if stat.S_ISDIR(metadata.st_mode)
        else "symlink"
        if stat.S_ISLNK(metadata.st_mode)
        else "other"
    )
    if kind == "regular":
        raw, stable_metadata = read_regular_with_metadata(
            path,
            MAX_INPUT_BYTES,
            f"presenter path snapshot {path}",
        )
        metadata = stable_metadata
    record: dict[str, Any] = {
        "device": metadata.st_dev,
        "exists": True,
        "gid": metadata.st_gid,
        "inode": metadata.st_ino,
        "kind": kind,
        "mode": stat.S_IMODE(metadata.st_mode),
        "path": str(path),
        "uid": metadata.st_uid,
    }
    if kind != "directory":
        record["nlink"] = metadata.st_nlink
    if kind == "regular":
        record.update(
            {"sha256": sha256_bytes(raw), "size": len(raw)}
        )
    elif kind == "symlink":
        try:
            target = os.readlink(path)
            after = path.lstat()
        except OSError as exc:
            fail(
                "PRESENTER_PATH_SNAPSHOT_FAILED",
                "presenter-mutation-audit",
                {"path": str(path), "stable_symlink": True},
                {"error": str(exc)[:MAX_ERROR_BYTES]},
            )
        require(
            _regular_identity_tuple(metadata)
            == _regular_identity_tuple(after)
            and stat.S_ISLNK(after.st_mode),
            "PRESENTER_PATH_SNAPSHOT_FAILED",
            "presenter-mutation-audit",
            {"path": str(path), "stable_symlink": True},
            {"path": str(path), "stable_symlink": False},
        )
        record["target"] = target
    return record


def capture_presenter_path_snapshot(
    paths: Sequence[str],
) -> dict[str, Any]:
    require(
        0 < len(paths) <= 100_000
        and list(paths) == sorted(set(paths)),
        "PRESENTER_PATH_AUDIT_SET_INVALID",
        "presenter-mutation-audit",
        {"canonical_unique_paths": True},
        {"path_count": len(paths)},
    )
    records = [filesystem_path_state(Path(path)) for path in paths]
    return {
        "claim_scope": (
            "complete package-declared plus reviewed-generated-output "
            "path union"
        ),
        "path_count": len(records),
        "records": records,
        "snapshot_sha256": sha256_bytes(canonical_bytes(records)),
    }


def presenter_path_delta(
    before: Mapping[str, Any], after: Mapping[str, Any]
) -> dict[str, Any]:
    before_records = {
        item["path"]: item for item in before.get("records", [])
    }
    after_records = {
        item["path"]: item for item in after.get("records", [])
    }
    require(
        before_records
        and set(before_records) == set(after_records)
        and len(before_records) == before.get("path_count")
        and len(after_records) == after.get("path_count"),
        "PRESENTER_PATH_DELTA_INVALID",
        "presenter-mutation-audit",
        {"same_complete_path_union": True},
        {
            "before_count": len(before_records),
            "after_count": len(after_records),
        },
    )
    delta = []
    for path in sorted(before_records):
        old = before_records[path]
        new = after_records[path]
        if old == new:
            continue
        change = (
            "added"
            if old.get("exists") is False and new.get("exists") is True
            else "removed"
            if old.get("exists") is True and new.get("exists") is False
            else "updated"
        )
        delta.append(
            {"after": new, "before": old, "change": change, "path": path}
        )
    return {
        "after_snapshot_sha256": after["snapshot_sha256"],
        "before_snapshot_sha256": before["snapshot_sha256"],
        "changed_count": len(delta),
        "changes": delta,
        "claim_scope": (
            "actual added/updated/removed delta over complete "
            "package-declared plus reviewed-generated-output path union"
        ),
        "path_count": len(before_records),
    }


def _presenter_path_record_valid(
    value: Any, *, expected_path: str
) -> bool:
    if not isinstance(value, dict) or value.get("path") != expected_path:
        return False
    if value.get("exists") is False:
        return set(value) == {"exists", "path"}
    base = {
        "device",
        "exists",
        "gid",
        "inode",
        "kind",
        "mode",
        "path",
        "uid",
    }
    kind = value.get("kind")
    extra = (
        {"nlink", "sha256", "size"}
        if kind == "regular"
        else {"nlink", "target"}
        if kind == "symlink"
        else {"nlink"}
        if kind == "other"
        else set()
    )
    return (
        value.get("exists") is True
        and isinstance(kind, str)
        and kind in {"directory", "other", "regular", "symlink"}
        and set(value) == base | extra
        and _positive_integer(value.get("device"))
        and _positive_integer(value.get("inode"))
        and type(value.get("gid")) is int
        and value["gid"] >= 0
        and type(value.get("uid")) is int
        and value["uid"] >= 0
        and type(value.get("mode")) is int
        and 0 <= value["mode"] <= 0o7777
        and (
            kind != "regular"
            or (
                value.get("nlink") == 1
                and
                type(value.get("size")) is int
                and 0 <= value["size"] <= MAX_INPUT_BYTES
                and re.fullmatch(
                    r"[0-9a-f]{64}", str(value.get("sha256"))
                )
                is not None
            )
        )
        and (
            kind != "symlink"
            or (
                value.get("nlink") == 1
                and
                isinstance(value.get("target"), str)
                and bool(value["target"])
                and "\0" not in value["target"]
            )
        )
        and (
            kind != "other"
            or _positive_integer(value.get("nlink"))
        )
    )


def validate_presenter_path_snapshot_evidence(
    value: Any,
    *,
    expected_paths: Sequence[str],
) -> dict[str, Any]:
    records = value.get("records") if isinstance(value, dict) else None
    valid = (
        isinstance(value, dict)
        and set(value)
        == {"claim_scope", "path_count", "records", "snapshot_sha256"}
        and value.get("claim_scope")
        == (
            "complete package-declared plus reviewed-generated-output "
            "path union"
        )
        and isinstance(records, list)
        and value.get("path_count") == len(expected_paths)
        and len(records) == len(expected_paths)
        and [item.get("path") for item in records if isinstance(item, dict)]
        == list(expected_paths)
        and all(
            _presenter_path_record_valid(record, expected_path=path)
            for path, record in zip(expected_paths, records)
        )
        and value.get("snapshot_sha256")
        == sha256_bytes(canonical_bytes(records))
    )
    require(
        valid,
        "PRESENTER_PATH_SNAPSHOT_EVIDENCE_INVALID",
        "evidence-validation",
        {"exact_declared_path_snapshot": True},
        {"snapshot": value},
    )
    return dict(value)


def validate_presenter_path_delta_evidence(
    value: Any,
    *,
    before: Mapping[str, Any],
    expected_paths: Sequence[str],
) -> dict[str, Any]:
    before_records = before.get("records")
    changes = value.get("changes") if isinstance(value, dict) else None
    valid = (
        isinstance(value, dict)
        and set(value)
        == {
            "after_snapshot_sha256",
            "before_snapshot_sha256",
            "changed_count",
            "changes",
            "claim_scope",
            "path_count",
        }
        and value.get("claim_scope")
        == (
            "actual added/updated/removed delta over complete "
            "package-declared plus reviewed-generated-output path union"
        )
        and value.get("before_snapshot_sha256")
        == before.get("snapshot_sha256")
        and value.get("path_count") == len(expected_paths)
        and isinstance(before_records, list)
        and isinstance(changes, list)
        and value.get("changed_count") == len(changes)
    )
    before_by_path = (
        {item["path"]: item for item in before_records}
        if isinstance(before_records, list)
        and all(
            isinstance(item, dict) and isinstance(item.get("path"), str)
            for item in before_records
        )
        else {}
    )
    after_by_path = dict(before_by_path)
    change_paths: list[str] = []
    if valid:
        assert isinstance(changes, list)
        for change in changes:
            path = change.get("path") if isinstance(change, dict) else None
            if not (
                isinstance(change, dict)
                and set(change) == {"after", "before", "change", "path"}
                and isinstance(path, str)
                and path in before_by_path
                and change.get("before") == before_by_path[path]
                and _presenter_path_record_valid(
                    change.get("after"), expected_path=path
                )
            ):
                valid = False
                break
            old = change["before"]
            new = change["after"]
            expected_change = (
                "added"
                if old.get("exists") is False
                and new.get("exists") is True
                else "removed"
                if old.get("exists") is True
                and new.get("exists") is False
                else "updated"
            )
            if (
                change.get("change") != expected_change
                or old == new
            ):
                valid = False
                break
            change_paths.append(path)
            after_by_path[path] = new
    after_records = [
        after_by_path[path]
        for path in expected_paths
        if path in after_by_path
    ]
    after_snapshot = {
        "claim_scope": (
            "complete package-declared plus reviewed-generated-output "
            "path union"
        ),
        "path_count": len(after_records),
        "records": after_records,
        "snapshot_sha256": sha256_bytes(canonical_bytes(after_records)),
    }
    if valid:
        valid = (
            change_paths == sorted(set(change_paths))
            and set(after_by_path) == set(expected_paths)
            and value.get("after_snapshot_sha256")
            == after_snapshot["snapshot_sha256"]
            and dict(value)
            == presenter_path_delta(before, after_snapshot)
        )
    require(
        valid,
        "PRESENTER_PATH_DELTA_EVIDENCE_INVALID",
        "evidence-validation",
        {"exact_before_after_delta": True},
        {"delta": value},
    )
    return dict(value)


def clean_environment(
    cargo_home: Path,
    target: Path,
    home: Path,
    toolchain: BuildToolchain,
) -> dict[str, str]:
    """Construct a build environment solely from the re-attested V5 tools."""

    paths = toolchain.paths
    roots = toolchain.roots
    environment = {
        "AR_x86_64_unknown_linux_gnu": str(paths["archiver"]),
        "CC_x86_64_unknown_linux_gnu": str(paths["c_compiler"]),
        "CXX_x86_64_unknown_linux_gnu": str(paths["cxx_compiler"]),
        "CARGO_CACHE_RUSTC_INFO": "0",
        "CARGO_HOME": str(cargo_home),
        "CARGO_NET_OFFLINE": "true",
        "CARGO_TARGET_X86_64_UNKNOWN_LINUX_GNU_LINKER": str(
            paths["c_compiler"]
        ),
        "CARGO_TARGET_DIR": str(target),
        "HOME": str(home),
        "LANG": "C",
        "LC_ALL": "C",
        # No ambient command directory is admitted. Cargo, rustc, C/C++, LLVM
        # archive tools, linker, and pkgconf are all selected by absolute path.
        "PATH": "",
        "PKG_CONFIG": str(paths["pkg_config"]),
        "RANLIB_x86_64_unknown_linux_gnu": str(paths["ranlib"]),
        "RUSTC": str(paths["rustc"]),
        "RUSTFLAGS": f"-Clink-arg=-fuse-ld={paths['linker']}",
        "TZ": "UTC",
    }
    if "pkgconfig_share" in roots and "sysroot_lib" in roots:
        environment["PKG_CONFIG_PATH"] = (
            f"{roots['sysroot_lib']}/pkgconfig:{roots['pkgconfig_share']}"
        )
    return environment


def materialize_workspace(
    expose_root: Path,
    exact_root: Path,
    cargo_closure: Path,
    workspace: Path,
    cargo_home: Path,
    target: Path,
    owner_uid: int,
    owner_gid: int,
) -> tuple[dict[str, Path], tuple[dict[str, Any], ...]]:
    """Create the external mutable roots only after explicit run admission."""

    for label, path in (
        ("workspace", workspace),
        ("Cargo home", cargo_home),
        ("target", target),
    ):
        require(
            not path.exists() and not path.is_symlink(),
            "MUTABLE_ROOT_REUSED",
            "workspace-materialization",
            {"label": label, "exists": False},
            {"path": str(path), "exists": path.exists()},
        )
        require(
            path.parent.is_dir()
            and path.parent.resolve(strict=True) == path.parent
            and not path.parent.is_symlink(),
            "MUTABLE_ROOT_PARENT_INVALID",
            "workspace-materialization",
            {"label": label, "canonical_parent": True},
            {"parent": str(path.parent)},
        )
    # @ref LLP 0147#developer-execution-boundary — each newly-created mutable
    # root is inode-recorded before population; partial construction either
    # removes that exact set or propagates an explicit no-finalize failure.
    try:
        created: list[dict[str, Any]] = []
        pending_created_path: Path | None = None
        for path in (workspace, cargo_home, target):
            path.mkdir(mode=0o700)
            pending_created_path = path
            descriptor = os.open(path, directory_flags())
            try:
                metadata = os.fstat(descriptor)
            finally:
                os.close(descriptor)
            created.append(
                {
                    "device": metadata.st_dev,
                    "inode": metadata.st_ino,
                    "path": str(path),
                }
            )
            pending_created_path = None
            os.chown(path, owner_uid, owner_gid)
            os.chmod(path, 0o700)
        template = verify_identity(
            expose_root / INPUT_ROOT / "Cargo.integration.toml.in",
            *INPUT_FILE_IDENTITIES["Cargo.integration.toml.in"],
            "integration template",
        )
        try:
            rendered = acquire.render_template(
                template, expose_root, exact_root
            )
        except Exception as exc:
            fail(
                "INTEGRATION_TEMPLATE_FAILED",
                "workspace-materialization",
                {"rendered": True},
                {"error": str(exc)[:MAX_ERROR_BYTES]},
            )
        manifest = workspace / "Cargo.toml"
        lock = workspace / "Cargo.lock"
        config = cargo_home / "config.toml"
        acquire.write_file_durable(manifest, rendered)
        acquire.write_file_durable(
            lock,
            verify_identity(
                expose_root / INPUT_ROOT / "Cargo.lock",
                *INPUT_FILE_IDENTITIES["Cargo.lock"],
                "integration lock",
            ),
        )
        vendor = cargo_closure / "vendor"
        cargo_config = (
            "[net]\noffline = true\n\n"
            "[source.crates-io]\nreplace-with = \"llp0151-r4-vendor\"\n\n"
            "[source.llp0151-r4-vendor]\n"
            f'directory = "{acquire.toml_string_fragment(str(vendor))}"\n'
        ).encode("utf-8")
        acquire.write_file_durable(config, cargo_config, mode=0o600)
        for path in (manifest, lock, config):
            os.chown(path, owner_uid, owner_gid)
        for path in (manifest, lock):
            os.chmod(path, 0o600)
        result = {
            "cargo_home": cargo_home,
            "manifest": manifest,
            "target": target,
            "vendor": vendor,
            "workspace": workspace,
        }
        identities = mutable_root_identities(
            (workspace, cargo_home, target),
            owner_uid=owner_uid,
            owner_gid=owner_gid,
        )
        return result, identities
    except BaseException as materialization_error:
        cleanup_error: BaseException | None = None
        try:
            cleanup_partial_mutable_roots(created)
        except BaseException as exc:
            cleanup_error = exc
        if pending_created_path is not None:
            cleanup_error = RunnerError(
                "MUTABLE_ROOT_POST_MKDIR_IDENTITY_UNPROVEN",
                "workspace-materialization",
                {"new_root_inode_recorded": True},
                {"path": str(pending_created_path)},
            )
        if cleanup_error is not None:
            fail(
                "MUTABLE_ROOT_MATERIALIZATION_CLEANUP_UNPROVEN",
                "workspace-materialization",
                {"all_created_roots_removed": True},
                {
                    "materialization_failure": normalize_failure(
                        materialization_error
                    ),
                    "cleanup_failure": normalize_failure(cleanup_error),
                },
            )
        raise


def cleanup_partial_mutable_roots(
    identities: Sequence[Mapping[str, Any]],
) -> None:
    """Recover only roots created and inode-recorded by materialization."""

    for expected in reversed(tuple(identities)):
        path = Path(str(expected["path"]))
        metadata = path.lstat()
        require(
            stat.S_ISDIR(metadata.st_mode)
            and not path.is_symlink()
            and metadata.st_dev == expected["device"]
            and metadata.st_ino == expected["inode"]
            and path.parent.resolve(strict=True) == path.parent,
            "MUTABLE_ROOT_PARTIAL_CLEANUP_TARGET_INVALID",
            "workspace-materialization",
            {"identity": dict(expected), "same_inode_directory": True},
            {
                "device": metadata.st_dev,
                "inode": metadata.st_ino,
                "path": str(path),
            },
        )
        shutil.rmtree(path)
        require(
            not path.exists() and not path.is_symlink(),
            "MUTABLE_ROOT_PARTIAL_CLEANUP_FAILED",
            "workspace-materialization",
            {"path": str(path), "removed": True},
            {"removed": False},
        )


def mutable_root_identities(
    roots: Sequence[Path], *, owner_uid: int, owner_gid: int
) -> tuple[dict[str, Any], ...]:
    """Capture the exact newly-created roots authorized for later cleanup."""

    records = []
    for path in roots:
        metadata = path.lstat()
        require(
            stat.S_ISDIR(metadata.st_mode)
            and not path.is_symlink()
            and metadata.st_uid == owner_uid
            and metadata.st_gid == owner_gid
            and stat.S_IMODE(metadata.st_mode) == 0o700,
            "MUTABLE_ROOT_IDENTITY_INVALID",
            "workspace-materialization",
            {
                "path": str(path),
                "uid": owner_uid,
                "gid": owner_gid,
                "mode": "0700",
            },
            {
                "uid": metadata.st_uid,
                "gid": metadata.st_gid,
                "mode": f"{stat.S_IMODE(metadata.st_mode):04o}",
            },
        )
        records.append(
            {
                "device": metadata.st_dev,
                "gid": metadata.st_gid,
                "inode": metadata.st_ino,
                "mode": stat.S_IMODE(metadata.st_mode),
                "path": str(path),
                "uid": metadata.st_uid,
            }
        )
    return tuple(records)


def cleanup_mutable_roots(
    identities: Sequence[Mapping[str, Any]],
) -> dict[str, Any]:
    """Remove only the exact per-run roots whose inode identities still join."""

    removed: list[dict[str, Any]] = []
    for expected in reversed(tuple(identities)):
        path = Path(str(expected["path"]))
        metadata = path.lstat()
        observed = {
            "device": metadata.st_dev,
            "gid": metadata.st_gid,
            "inode": metadata.st_ino,
            "mode": stat.S_IMODE(metadata.st_mode),
            "path": str(path),
            "uid": metadata.st_uid,
        }
        require(
            observed == dict(expected)
            and stat.S_ISDIR(metadata.st_mode)
            and not path.is_symlink()
            and path.is_absolute()
            and path.parent.resolve(strict=True) == path.parent,
            "MUTABLE_ROOT_CLEANUP_TARGET_INVALID",
            "teardown",
            {"identity": dict(expected), "canonical_directory": True},
            {"identity": observed},
        )
        try:
            shutil.rmtree(path)
        except OSError as exc:
            fail(
                "MUTABLE_ROOT_CLEANUP_FAILED",
                "teardown",
                {"path": str(path), "removed": True},
                {"error": str(exc)[:MAX_ERROR_BYTES]},
            )
        require(
            not path.exists() and not path.is_symlink(),
            "MUTABLE_ROOT_CLEANUP_FAILED",
            "teardown",
            {"path": str(path), "removed": True},
            {"removed": False},
        )
        removed.append({"identity": observed, "removed": True})
    return {
        "roots": removed,
        "status": "PASS",
    }


def systemd_unit_argv(
    systemd_run: Path,
    unit: str,
    command: Sequence[str],
    *,
    user: str,
    stdout_path: Path | None = None,
    stderr_path: Path | None = None,
    immutable_protection: bool = False,
) -> list[str]:
    require(
        UNIT_PATTERN.fullmatch(unit) is not None
        and type(immutable_protection) is bool,
        "UNIT_NAME_INVALID",
        "offline-boundary",
        {"canonical_unit": True, "immutable_protection": "boolean"},
        {
            "immutable_protection": immutable_protection,
            "unit": unit,
        },
    )
    argv = [
        str(systemd_run),
        "--quiet",
        "--wait",
        "--expand-environment=no",
        f"--unit={unit}",
        "--service-type=exec",
        "--property=PrivateNetwork=yes",
        "--property=PrivateTmp=no",
        "--property=RestrictAddressFamilies=AF_UNIX",
        "--property=NoNewPrivileges=yes",
        "--property=KillMode=control-group",
        "--property=StandardInput=null",
        f"--property=User={user}",
    ]
    if immutable_protection:
        # @ref LLP 0151#routine-successor-transaction-binding — a package
        # transaction cannot retain capabilities that can replace or unseal
        # the exact controller/cache inodes admitted for this fresh profile.
        # @ref LLP 0147#offline-means-offline — release remains conditional
        # on live systemd readback, not merely the requested launch argv.
        argv.extend(
            (
                "--property=CapabilityBoundingSet="
                "~CAP_SYS_ADMIN CAP_LINUX_IMMUTABLE",
                "--property=AmbientCapabilities=",
            )
        )
    if stdout_path is not None:
        argv.append(f"--property=StandardOutput=file:{stdout_path}")
    if stderr_path is not None:
        argv.append(f"--property=StandardError=file:{stderr_path}")
    return [*argv, "--", *command]


def systemctl_show_argv(
    systemctl: Path,
    unit: str,
    *,
    immutable_protection: bool = False,
) -> list[str]:
    require(
        type(immutable_protection) is bool,
        "OFFLINE_BOUNDARY_PROPERTY_MISMATCH",
        "offline-boundary",
        {"immutable_protection": "boolean"},
        {"immutable_protection": immutable_protection},
    )
    argv = [
        str(systemctl),
        "show",
        unit,
        "--property=ActiveState",
        "--property=ControlGroup",
        "--property=MainPID",
        "--property=NoNewPrivileges",
        "--property=PrivateNetwork",
        "--property=PrivateTmp",
        "--property=RestrictAddressFamilies",
        "--property=User",
    ]
    if immutable_protection:
        argv.extend(
            (
                "--property=CapabilityBoundingSet",
                "--property=AmbientCapabilities",
            )
        )
    return argv


def inherited_descriptor_probe() -> dict[str, Any]:
    descriptors: dict[str, dict[str, Any]] = {}
    for descriptor in range(3):
        metadata = os.fstat(descriptor)
        is_socket = stat.S_ISSOCK(metadata.st_mode)
        descriptors[str(descriptor)] = {
            "is_socket": is_socket,
            "mode_type": stat.S_IFMT(metadata.st_mode),
        }
        require(
            not is_socket,
            "INHERITED_STDIO_SOCKET",
            "offline-boundary",
            {"descriptor": descriptor, "socket": False},
            {"socket": True},
        )
    return descriptors


def inherited_nonstdio_probe() -> list[int]:
    """Reject every live descriptor above stderr.

    Listing ``/proc/self/fd`` briefly creates an enumeration descriptor.  It
    is closed before the liveness pass and therefore ignored only when
    ``fstat`` proves it is already EBADF.
    """

    descriptor_root = (
        Path("/proc/self/fd") if Path("/proc/self/fd").is_dir() else Path("/dev/fd")
    )
    try:
        candidates = [
            int(item.name)
            for item in descriptor_root.iterdir()
            if item.name.isdigit() and int(item.name) > 2
        ]
    except OSError as exc:
        fail(
            "DESCRIPTOR_INVENTORY_UNAVAILABLE",
            "offline-boundary",
            {"proc_fd_inventory": True},
            {"error": str(exc)[:MAX_ERROR_BYTES]},
        )
    live: list[int] = []
    for descriptor in candidates:
        try:
            os.fstat(descriptor)
        except OSError as exc:
            if exc.errno == errno.EBADF:
                continue
            raise
        live.append(descriptor)
    require(
        not live,
        "INHERITED_NONSTDIO_DESCRIPTOR",
        "offline-boundary",
        {"live_descriptors_above_2": []},
        {"live_descriptors_above_2": live},
    )
    return live


def parent_descriptor_readback(pid: int) -> dict[str, Any]:
    """Independently read a live boundary child's complete descriptor union."""

    root = Path(f"/proc/{pid}/fd")
    try:
        names = sorted(
            (item.name for item in root.iterdir() if item.name.isdigit()),
            key=int,
        )
        descriptors: dict[str, dict[str, Any]] = {}
        for name in names:
            metadata = (root / name).stat()
            descriptors[name] = {
                "is_socket": stat.S_ISSOCK(metadata.st_mode),
                "mode_type": stat.S_IFMT(metadata.st_mode),
            }
    except OSError as exc:
        fail(
            "PARENT_DESCRIPTOR_READBACK_FAILED",
            "offline-boundary",
            {"pid": pid, "readable": True},
            {"error": str(exc)[:MAX_ERROR_BYTES]},
        )
    require(
        set(descriptors) == {"0", "1", "2"}
        and all(item["is_socket"] is False for item in descriptors.values()),
        "PARENT_DESCRIPTOR_UNION_MISMATCH",
        "offline-boundary",
        {"descriptors": ["0", "1", "2"], "socket_descriptors": []},
        {"descriptors": descriptors},
    )
    return descriptors


def address_family_probe() -> dict[str, Any]:
    result: dict[str, Any] = {}
    unix = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
    left, right = socket.socketpair(socket.AF_UNIX, socket.SOCK_STREAM)
    unix.close()
    left.close()
    right.close()
    result["AF_UNIX"] = {"socket": "PASS", "socketpair": "PASS"}
    for name, family, socket_type, protocol in (
        ("AF_INET", socket.AF_INET, socket.SOCK_STREAM, 0),
        ("AF_INET6", socket.AF_INET6, socket.SOCK_STREAM, 0),
        (
            "AF_NETLINK",
            getattr(socket, "AF_NETLINK", 16),
            socket.SOCK_RAW,
            getattr(socket, "NETLINK_ROUTE", 0),
        ),
    ):
        try:
            candidate = socket.socket(family, socket_type, protocol)
        except OSError as exc:
            require(
                exc.errno in {errno.EAFNOSUPPORT, errno.EPERM, errno.EACCES},
                "NETWORK_DENIAL_UNEXPECTED",
                "offline-boundary",
                {"family": name, "denied": True},
                {"errno": exc.errno},
            )
            result[name] = {"denied": True, "errno": exc.errno}
        else:
            candidate.close()
            fail(
                "NETWORK_FAMILY_AVAILABLE",
                "offline-boundary",
                {"family": name, "denied": True},
                {"denied": False},
            )
    return result


def immutable_capability_probe(required: bool) -> dict[str, Any]:
    """Record the live child's kernel capability state before release."""

    require(
        type(required) is bool,
        "BOUNDARY_CAPABILITY_STATUS_INVALID",
        "offline-boundary",
        {"required": "boolean"},
        {"required": required},
    )
    status_path = Path("/proc/self/status")
    try:
        descriptor = os.open(
            status_path,
            os.O_RDONLY
            | getattr(os, "O_CLOEXEC", 0)
            | getattr(os, "O_NOFOLLOW", 0),
        )
    except OSError as exc:
        fail(
            "BOUNDARY_CAPABILITY_STATUS_INVALID",
            "offline-boundary",
            {"proc_status_readable": True},
            {"error": str(exc)[:MAX_ERROR_BYTES]},
        )
    try:
        chunks: list[bytes] = []
        total = 0
        while block := os.read(descriptor, READ_CHUNK):
            total += len(block)
            require(
                total <= MAX_ERROR_BYTES,
                "BOUNDARY_CAPABILITY_STATUS_INVALID",
                "offline-boundary",
                {"maximum_bytes": MAX_ERROR_BYTES},
                {"bytes": total},
            )
            chunks.append(block)
    finally:
        os.close(descriptor)
    try:
        lines = b"".join(chunks).decode("ascii").splitlines()
    except UnicodeDecodeError as exc:
        fail(
            "BOUNDARY_CAPABILITY_STATUS_INVALID",
            "offline-boundary",
            {"ascii": True},
            {"error": str(exc)[:MAX_ERROR_BYTES]},
        )
    values: dict[str, int] = {}
    wanted = {"CapAmb", "CapBnd", "CapEff", "CapPrm", "NoNewPrivs"}
    for line in lines:
        key, separator, raw_value = line.partition(":")
        if key not in wanted:
            continue
        require(
            separator == ":" and key not in values,
            "BOUNDARY_CAPABILITY_STATUS_INVALID",
            "offline-boundary",
            {"unique_status_fields": sorted(wanted)},
            {"line": line},
        )
        value = raw_value.strip()
        try:
            values[key] = int(
                value,
                10 if key == "NoNewPrivs" else 16,
            )
        except ValueError:
            fail(
                "BOUNDARY_CAPABILITY_STATUS_INVALID",
                "offline-boundary",
                {"capability_sets": "hex", "NoNewPrivs": "decimal"},
                {"line": line},
            )
    forbidden_mask = (1 << CAP_LINUX_IMMUTABLE) | (1 << CAP_SYS_ADMIN)
    required_sets = ("CapBnd", "CapEff", "CapPrm")
    absent = all(
        values.get(name, forbidden_mask) & forbidden_mask == 0
        for name in required_sets
    )
    ambient = values.get("CapAmb")
    no_new_privs = values.get("NoNewPrivs")
    require(
        all(name in values for name in required_sets)
        and (ambient is None or ambient == 0)
        and (no_new_privs is None or no_new_privs == 1)
        and (not required or absent),
        "BOUNDARY_IMMUTABILITY_CAPABILITIES_PRESENT",
        "offline-boundary",
        {
            "CapAmb": [None, 0],
            "NoNewPrivs": [None, 1],
            "required": required,
            "cap_linux_immutable": False,
            "cap_sys_admin": False,
        },
        {
            "forbidden_absent": absent,
            "sets": values,
        },
    )
    evidence = {
        "forbidden": ["CAP_LINUX_IMMUTABLE", "CAP_SYS_ADMIN"],
        "forbidden_absent": absent,
        "no_new_privs": no_new_privs,
        "required": required,
        "sets": {
            key: (
                None
                if key not in values
                else f"{values[key]:016x}"
            )
            for key in ("CapAmb", "CapBnd", "CapEff", "CapPrm")
        },
        "status": "PASS",
    }
    validate_immutable_capability_evidence(evidence, required=required)
    return evidence


def validate_immutable_capability_evidence(
    value: Any,
    *,
    required: bool,
) -> dict[str, Any]:
    """Recompute the capability verdict rather than trusting child booleans."""

    sets = value.get("sets") if isinstance(value, dict) else None
    schema_valid = (
        type(required) is bool
        and isinstance(value, dict)
        and set(value)
        == {
            "forbidden",
            "forbidden_absent",
            "no_new_privs",
            "required",
            "sets",
            "status",
        }
        and value.get("forbidden")
        == ["CAP_LINUX_IMMUTABLE", "CAP_SYS_ADMIN"]
        and type(value.get("forbidden_absent")) is bool
        and value.get("required") is required
        and value.get("status") == "PASS"
        and (
            value.get("no_new_privs") is None
            or type(value.get("no_new_privs")) is int
        )
        and isinstance(sets, dict)
        and set(sets) == {"CapAmb", "CapBnd", "CapEff", "CapPrm"}
        and all(
            isinstance(sets.get(name), str)
            and re.fullmatch(r"[0-9a-f]{16,64}", sets[name]) is not None
            for name in ("CapBnd", "CapEff", "CapPrm")
        )
        and (
            sets.get("CapAmb") is None
            or (
                isinstance(sets.get("CapAmb"), str)
                and re.fullmatch(r"[0-9a-f]{16,64}", sets["CapAmb"])
                is not None
            )
        )
    )
    parsed: dict[str, int] = {}
    if schema_valid:
        assert isinstance(sets, dict)
        parsed = {
            name: int(sets[name], 16)
            for name in ("CapBnd", "CapEff", "CapPrm")
        }
        if sets.get("CapAmb") is not None:
            parsed["CapAmb"] = int(sets["CapAmb"], 16)
    forbidden_mask = (1 << CAP_LINUX_IMMUTABLE) | (1 << CAP_SYS_ADMIN)
    absent = bool(parsed) and all(
        parsed[name] & forbidden_mask == 0
        for name in ("CapBnd", "CapEff", "CapPrm")
    )
    valid = (
        schema_valid
        and value.get("forbidden_absent") is absent
        and (not required or absent)
        and (
            "CapAmb" not in parsed
            or parsed["CapAmb"] == 0
        )
        and (
            value.get("no_new_privs") is None
            or value.get("no_new_privs") == 1
        )
    )
    require(
        valid,
        "OFFLINE_HANDSHAKE_CAPABILITY_MISMATCH",
        "offline-boundary",
        {
            "ambient_zero_if_represented": True,
            "forbidden_absent": required,
            "no_new_privs_if_represented": 1,
            "required": required,
        },
        {"capabilities": value},
    )
    return value


def validate_boundary_handshake(
    handshake: Any,
    main_pid: int,
    unit: str,
    *,
    python_identity: Mapping[str, Any],
    expected_environment_sha256: str | None = None,
    immutable_protection: bool = False,
) -> dict[str, Any]:
    stdio = handshake.get("stdio") if isinstance(handshake, dict) else None
    families = (
        handshake.get("address_families") if isinstance(handshake, dict) else None
    )
    capabilities = (
        handshake.get("immutable_capabilities")
        if isinstance(handshake, dict)
        else None
    )
    validate_immutable_capability_evidence(
        capabilities,
        required=immutable_protection,
    )
    network_names = ("AF_INET", "AF_INET6", "AF_NETLINK")
    # @ref LLP 0147#offline-means-offline — terminal evidence must reproduce
    # the exact nested records emitted by the live descriptor and socket
    # probes; truthy lookalikes and schema supersets are not equivalent.
    valid = (
        isinstance(handshake, dict)
        and set(handshake)
        == {
            "address_families",
            "cgroup_path",
            "executable",
            "executable_device",
            "executable_inode",
            "executable_sha256",
            "environment_sha256",
            "format",
            "immutable_capabilities",
            "network_namespace",
            "nonstdio_descriptors",
            "pid",
            "process_group",
            "start_ticks",
            "stdio",
            "unit",
        }
        and handshake.get("pid") == main_pid
        and handshake.get("format")
        == "expose-offline-boundary-handshake-v2"
        and handshake.get("unit") == unit
        and handshake.get("executable") == python_identity.get("path")
        and handshake.get("executable_sha256") == python_identity.get("sha256")
        and handshake.get("executable_device") == python_identity.get("device")
        and handshake.get("executable_inode") == python_identity.get("inode")
        and re.fullmatch(
            r"[0-9a-f]{64}", handshake.get("environment_sha256", "")
        )
        is not None
        and (
            expected_environment_sha256 is None
            or handshake.get("environment_sha256")
            == expected_environment_sha256
        )
        and _positive_integer(handshake.get("executable_device"))
        and _positive_integer(handshake.get("executable_inode"))
        and isinstance(handshake.get("network_namespace"), str)
        and re.fullmatch(
            r"net:\[[0-9]+\]", handshake["network_namespace"]
        )
        is not None
        and _positive_integer(handshake.get("process_group"))
        and _positive_integer(handshake.get("start_ticks"))
        and handshake.get("cgroup_path")
        == f"/system.slice/{unit}.service"
        and isinstance(stdio, dict)
        and set(stdio) == {"0", "1", "2"}
        and all(
            isinstance(item, dict)
            and set(item) == {"is_socket", "mode_type"}
            and item.get("is_socket") is False
            and type(item.get("mode_type")) is int
            for item in stdio.values()
        )
        and handshake.get("nonstdio_descriptors") == []
        and isinstance(families, dict)
        and set(families) == {"AF_INET", "AF_INET6", "AF_NETLINK", "AF_UNIX"}
        and families.get("AF_UNIX") == {"socket": "PASS", "socketpair": "PASS"}
        and all(
            isinstance(families.get(name), dict)
            and set(families[name]) == {"denied", "errno"}
            and families[name].get("denied") is True
            and type(families[name].get("errno")) is int
            and families[name].get("errno")
            in {errno.EAFNOSUPPORT, errno.EPERM, errno.EACCES}
            for name in network_names
        )
    )
    require(
        valid,
        "OFFLINE_HANDSHAKE_MISMATCH",
        "offline-boundary",
        {
            "address_families": [
                "AF_INET",
                "AF_INET6",
                "AF_NETLINK",
                "AF_UNIX",
            ],
            "pid": main_pid,
            "python_identity": dict(python_identity),
            "stdio": ["0", "1", "2"],
            "stdio_sockets": False,
            "unit": unit,
        },
        {"handshake": handshake},
    )
    return handshake


def boundary_receipt_v1_projection(
    handshake: Mapping[str, Any],
) -> dict[str, Any]:
    """Preserve the frozen receipt-v1 nested boundary projection."""

    return {
        key: value
        for key, value in handshake.items()
        if key
        not in {
            "environment_sha256",
            "format",
            "immutable_capabilities",
        }
    }


def validate_active_systemd_property_map(
    fields: Any,
    expected_user: str,
    expected_unit: str,
    *,
    immutable_protection: bool = False,
) -> dict[str, str]:
    """Validate the exact active-unit readback retained by the runner."""

    expected = {
        **UNIT_PROPERTIES,
        "ActiveState": "active",
        "ControlGroup": f"/system.slice/{expected_unit}.service",
        "User": expected_user,
    }
    capability_keys = (
        {"AmbientCapabilities", "CapabilityBoundingSet"}
        if immutable_protection
        else set()
    )
    bounding_tokens: list[str] = []
    if isinstance(fields, dict) and immutable_protection:
        raw_bounding = fields.get("CapabilityBoundingSet")
        if isinstance(raw_bounding, str):
            bounding_tokens = raw_bounding.split()
    forbidden = {"cap_linux_immutable", "cap_sys_admin"}
    capability_readback_valid = (
        not immutable_protection
        or (
            isinstance(fields, dict)
            and fields.get("AmbientCapabilities") == ""
            and len(bounding_tokens) == len(set(bounding_tokens))
            and all(
                re.fullmatch(r"cap_[a-z0-9_]+", token) is not None
                for token in bounding_tokens
            )
            and forbidden.isdisjoint(bounding_tokens)
        )
    )
    # @ref LLP 0151#routine-successor-transaction-binding — package
    # boundaries join the R4 launch request to systemd's positive live
    # capability set before the child can execute admitted bytes.
    # @ref LLP 0147#offline-means-offline — requested properties alone never
    # satisfy the pre-release systemd admission readback.
    valid = (
        type(immutable_protection) is bool
        and isinstance(fields, dict)
        and set(fields) == {*expected, "MainPID", *capability_keys}
        and all(
            isinstance(key, str) and isinstance(value, str)
            for key, value in fields.items()
        )
        and all(fields.get(key) == value for key, value in expected.items())
        and fields.get("MainPID", "").isdigit()
        and int(fields["MainPID"]) > 1
        and capability_readback_valid
    )
    require(
        valid,
        "OFFLINE_BOUNDARY_PROPERTY_MISMATCH",
        "offline-boundary",
        {
            **expected,
            "AmbientCapabilities": (
                "" if immutable_protection else "not requested"
            ),
            "CapabilityBoundingSet": (
                "positive set without cap_linux_immutable or cap_sys_admin"
                if immutable_protection
                else "not requested"
            ),
            "MainPID": "integer > 1",
            "immutable_protection": immutable_protection,
        },
        fields if isinstance(fields, dict) else {"properties": fields},
    )
    return fields


def parse_systemd_properties(
    raw: bytes,
    expected_user: str,
    expected_unit: str,
    *,
    immutable_protection: bool = False,
) -> dict[str, Any]:
    try:
        lines = raw.decode("ascii").splitlines()
    except UnicodeDecodeError as exc:
        fail(
            "UNIT_PROPERTIES_INVALID",
            "offline-boundary",
            {"ascii": True},
            {"error": str(exc)},
        )
    fields: dict[str, str] = {}
    for line in lines:
        require(
            line.count("=") == 1,
            "UNIT_PROPERTIES_INVALID",
            "offline-boundary",
            {"key_value": True},
            {"line": line},
        )
        key, value = line.split("=", 1)
        require(
            key not in fields,
            "UNIT_PROPERTIES_DUPLICATE",
            "offline-boundary",
            {"unique": True},
            {"key": key},
        )
        fields[key] = value
    return validate_active_systemd_property_map(
        fields,
        expected_user,
        expected_unit,
        immutable_protection=immutable_protection,
    )


def cgroup_descendant_members(root: Path) -> dict[str, list[int]]:
    """Enumerate every cgroup.procs file in one bounded subtree."""

    require(
        root.is_absolute() and root.is_dir() and not root.is_symlink(),
        "CGROUP_ROOT_INVALID",
        "offline-boundary-teardown",
        {"directory": True, "symlink": False},
        {"root": str(root)},
    )
    pending = [root]
    members: dict[str, list[int]] = {}
    visited = 0
    while pending:
        directory = pending.pop()
        visited += 1
        require(
            visited <= 10_000,
            "CGROUP_SUBTREE_OVERSIZED",
            "offline-boundary-teardown",
            {"maximum_directories": 10_000},
            {"directories": visited},
        )
        raw = read_regular(
            directory / "cgroup.procs",
            MAX_INPUT_BYTES,
            "offline unit cgroup membership",
        )
        try:
            values = [int(line) for line in raw.decode("ascii").splitlines()]
        except (UnicodeDecodeError, ValueError) as exc:
            fail(
                "OFFLINE_UNIT_CGROUP_INVALID",
                "offline-boundary-teardown",
                {"integer_members": True},
                {"error": str(exc)[:MAX_ERROR_BYTES]},
            )
        relative = directory.relative_to(root).as_posix()
        members["." if relative == "." else relative] = values
        try:
            children = [
                Path(item.path)
                for item in os.scandir(directory)
                if item.is_dir(follow_symlinks=False)
            ]
        except OSError as exc:
            fail(
                "OFFLINE_UNIT_CGROUP_ENUMERATION_FAILED",
                "offline-boundary-teardown",
                {"complete_subtree": True},
                {"error": str(exc)[:MAX_ERROR_BYTES]},
            )
        pending.extend(sorted(children, reverse=True))
    return dict(sorted(members.items()))


def snapshot_cgroup_members(
    root: Path, *, attempts: int = 3
) -> tuple[bool, dict[str, list[int]]]:
    """Take one coherent bounded snapshot across systemd cgroup GC."""

    # @ref LLP 0147#evidence-packet — disappearance is a coherent empty
    # terminal disposition, while unreadable or repeatedly unstable state
    # cannot be reported as absence.
    require(
        root.is_absolute() and 1 <= attempts <= 10,
        "CGROUP_SNAPSHOT_REQUEST_INVALID",
        "offline-boundary-teardown",
        {"absolute_path": True, "attempts": "1..10"},
        {"root": str(root), "attempts": attempts},
    )
    last_error: BaseException | None = None
    for attempt in range(attempts):
        try:
            before = root.lstat()
        except FileNotFoundError:
            return False, {}
        except OSError as exc:
            fail(
                "CGROUP_SNAPSHOT_UNREADABLE",
                "offline-boundary-teardown",
                {"path_state": "absent or readable directory"},
                {"error": str(exc)[:MAX_ERROR_BYTES]},
            )
        require(
            stat.S_ISDIR(before.st_mode) and not root.is_symlink(),
            "CGROUP_ROOT_INVALID",
            "offline-boundary-teardown",
            {"directory": True, "symlink": False},
            {"root": str(root)},
        )
        try:
            members = cgroup_descendant_members(root)
            after = root.lstat()
        except FileNotFoundError:
            return False, {}
        except RunnerError as exc:
            last_error = exc
            try:
                root.lstat()
            except FileNotFoundError:
                return False, {}
            except OSError as state_error:
                fail(
                    "CGROUP_SNAPSHOT_UNREADABLE",
                    "offline-boundary-teardown",
                    {"path_state": "absent or readable directory"},
                    {"error": str(state_error)[:MAX_ERROR_BYTES]},
                )
            if attempt + 1 < attempts:
                continue
            raise
        except OSError as exc:
            last_error = exc
            if attempt + 1 < attempts:
                continue
            fail(
                "CGROUP_SNAPSHOT_UNREADABLE",
                "offline-boundary-teardown",
                {"stable_readable_subtree": True},
                {"error": str(exc)[:MAX_ERROR_BYTES]},
            )
        if (
            before.st_dev == after.st_dev
            and before.st_ino == after.st_ino
        ):
            return True, members
        last_error = OSError("cgroup root identity changed during snapshot")
        if attempt + 1 < attempts:
            continue
    fail(
        "CGROUP_SNAPSHOT_UNSTABLE",
        "offline-boundary-teardown",
        {"stable_or_absent": True},
        {"error": repr(last_error)[:MAX_ERROR_BYTES]},
    )


def fixed_integration_argv(
    binary: Path, mode: str, *, run_nonce: str | None = None
) -> list[str]:
    """Return one of the reviewed integration command shapes."""

    require(
        mode in {"automated", "self-checks", "window"},
        "INTEGRATION_MODE_INVALID",
        "integration-execution",
        {"mode": ["automated", "self-checks", "window"]},
        {"mode": mode},
    )
    if mode in {"automated", "self-checks"}:
        require(
            run_nonce is None,
            "INTEGRATION_NONCE_UNEXPECTED",
            "integration-execution",
            {"run_nonce": None},
            {"run_nonce": run_nonce},
        )
        return [
            str(binary),
            "--automated" if mode == "automated" else "--self-checks",
        ]
    require(
        isinstance(run_nonce, str)
        and re.fullmatch(r"[0-9a-f]{64}", run_nonce) is not None,
        "RUN_NONCE_INVALID",
        "integration-execution",
        {"run_nonce": "64 lowercase hexadecimal characters"},
        {"run_nonce": run_nonce},
    )
    return [
        str(binary),
        "--window",
        "--run-nonce",
        run_nonce,
    ]


def validate_self_checks(raw: bytes) -> dict[str, Any]:
    """Admit only the fixed producer-carried negative corpus report."""

    # @ref LLP 0150#required-producer-parity-and-adversarial-fixtures — the
    # selected binary must report the exact ordered 33-check corpus before
    # either automated or attended execution.
    value = parse_json(raw, "integration self-check report")
    required_keys = {
        "checks",
        "complete_exec_set_observed",
        "complete_read_set_observed",
        "evidence_class",
        "format",
        "human_readability_observed",
        "llp_0143_credited_admission",
        "pinned_real_producer_host_credit",
        "retroactive_credit_permitted",
        "status",
    }
    require(
        isinstance(value, dict)
        and set(value) == required_keys
        and value.get("format") == SELF_CHECK_FORMAT
        and value.get("evidence_class") == EVIDENCE_CLASS
        and value.get("status") == "passed"
        and value.get("checks") == list(SELF_CHECKS)
        and value.get("human_readability_observed") is False
        and all(
            value.get(name) is expected
            for name, expected in NONCREDIT_FIELDS.items()
        ),
        "SELF_CHECK_REPORT_INVALID",
        "integration-self-checks",
        {
            "checks": list(SELF_CHECKS),
            "evidence_class": EVIDENCE_CLASS,
            "format": SELF_CHECK_FORMAT,
            "human_readability_observed": False,
            **NONCREDIT_FIELDS,
            "status": "passed",
        },
        {"report": value},
    )
    reject_credit_labels(value)
    return value


def boundary_result_evidence(result: BoundaryCommandResult) -> dict[str, Any]:
    return {
        "argv": list(result.argv),
        "boundary": result.boundary,
        "returncode": result.returncode,
        "stderr": result.stderr.decode("utf-8", "replace"),
        "stderr_sha256": sha256_bytes(result.stderr),
        "stdout": result.stdout.decode("utf-8", "replace"),
        "stdout_sha256": sha256_bytes(result.stdout),
        "unit": result.unit,
        "unit_properties": result.unit_properties,
    }


def _canonical_cgroup_member_key(value: Any) -> bool:
    return (
        value == "."
        or (
            isinstance(value, str)
            and bool(value)
            and "\0" not in value
            and not value.startswith("/")
            and not value.endswith("/")
            and all(
                segment not in {"", ".", ".."}
                for segment in value.split("/")
            )
        )
    )


def _empty_recursive_cgroup_members(value: Any) -> bool:
    return (
        isinstance(value, dict)
        and all(
            _canonical_cgroup_member_key(path)
            and isinstance(members, list)
            and all(_positive_integer(pid) for pid in members)
            and not members
            for path, members in value.items()
        )
    )


def validate_offline_unit_teardown_record(
    value: Any, *, unit: str
) -> dict[str, Any]:
    """Validate the complete teardown readback for one boundary unit."""

    expected_cgroup = f"/system.slice/{unit}.service"
    expected_cgroup_path = f"/sys/fs/cgroup{expected_cgroup}"
    properties = value.get("properties") if isinstance(value, dict) else None
    pre_reset = (
        value.get("pre_reset_properties")
        if isinstance(value, dict)
        else None
    )
    pre_reset_valid = (
        isinstance(pre_reset, dict)
        and set(pre_reset)
        == {
            "ActiveState",
            "ControlGroup",
            "LoadState",
            "MainPID",
            "SubState",
        }
        and pre_reset.get("LoadState") in {"loaded", "not-found"}
        and pre_reset.get("ActiveState") in {"inactive", "failed"}
        and pre_reset.get("ControlGroup") in {"", expected_cgroup}
        and pre_reset.get("MainPID") == "0"
        and isinstance(pre_reset.get("SubState"), str)
        and bool(pre_reset["SubState"])
        and (
            pre_reset["LoadState"] != "not-found"
            or pre_reset
            == {
                "ActiveState": "inactive",
                "ControlGroup": "",
                "LoadState": "not-found",
                "MainPID": "0",
                "SubState": "dead",
            }
        )
    )
    valid = (
        isinstance(value, dict)
        and set(value)
        == {
            "cgroup_path",
            "cgroup_path_present",
            "fallback",
            "launcher_reaped",
            "pre_reset_properties",
            "properties",
            "reset_disposition",
            "reset_exit",
            "status",
            "stop_disposition",
            "stop_exit",
            "stop_stderr",
        }
        and value.get("fallback") == []
        and value.get("launcher_reaped") is True
        and value.get("status") == "PASS"
        and isinstance(value.get("stop_stderr"), str)
        and len(value["stop_stderr"]) <= MAX_ERROR_BYTES
        and value.get("cgroup_path") == expected_cgroup_path
        and isinstance(value.get("cgroup_path_present"), bool)
        and pre_reset_valid
        and (
            (
                type(value.get("stop_exit")) is int
                and value.get("stop_exit") == 0
                and value.get("stop_disposition") == "stopped"
            )
            or (
                type(value.get("stop_exit")) is int
                and value["stop_exit"] != 0
                and value.get("stop_disposition") == "already-unloaded"
                and pre_reset
                == {
                    "ActiveState": "inactive",
                    "ControlGroup": "",
                    "LoadState": "not-found",
                    "MainPID": "0",
                    "SubState": "dead",
                }
            )
        )
        and (
            (
                pre_reset["LoadState"] == "not-found"
                and value.get("reset_disposition") == "already-unloaded"
                and value.get("reset_exit") is None
            )
            or (
                pre_reset["LoadState"] == "loaded"
                and value.get("reset_disposition") == "loaded-unit-reset"
                and type(value.get("reset_exit")) is int
                and value.get("reset_exit") == 0
            )
        )
        and isinstance(properties, dict)
        and set(properties)
        == {
            "ActiveState",
            "CGroupMembers",
            "ControlGroup",
            "LoadState",
            "MainPID",
            "SubState",
        }
        and properties.get("ActiveState") == "inactive"
        and properties.get("ControlGroup") == ""
        and properties.get("LoadState") == "not-found"
        and properties.get("MainPID") == "0"
        and properties.get("SubState") == "dead"
        and _empty_recursive_cgroup_members(properties.get("CGroupMembers"))
        and (
            (
                value["cgroup_path_present"] is False
                and properties.get("CGroupMembers") == {}
            )
            or (
                value["cgroup_path_present"] is True
                and "." in properties.get("CGroupMembers", {})
            )
        )
    )
    require(
        valid,
        "SUCCESS_OFFLINE_UNIT_TEARDOWN_INVALID",
        "evidence-validation",
        {
            "unit": unit,
            "control_group": expected_cgroup,
            "inactive_main_pid_zero_recursive_cgroup_empty": True,
        },
        {"teardown": value},
    )
    return value


def validate_offline_unit_cgroup_lifecycle(
    process: Any, teardown: Any, *, unit: str
) -> None:
    """Join the live systemd/proc identity to the released cgroup proof."""

    expected = f"/system.slice/{unit}.service"
    expected_path = f"/sys/fs/cgroup{expected}"
    boundary = process.get("boundary") if isinstance(process, dict) else None
    properties = (
        process.get("unit_properties") if isinstance(process, dict) else None
    )
    require(
        isinstance(boundary, dict)
        and boundary.get("cgroup_path") == expected
        and isinstance(properties, dict)
        and properties.get("ControlGroup") == expected
        and isinstance(teardown, dict)
        and teardown.get("cgroup_path") == expected_path,
        "SUCCESS_OFFLINE_UNIT_CGROUP_LIFECYCLE_INVALID",
        "evidence-validation",
        {
            "active_systemd": expected,
            "active_child": expected,
            "teardown_path": expected_path,
        },
        {
            "boundary": boundary,
            "systemd": (
                properties.get("ControlGroup")
                if isinstance(properties, dict)
                else None
            ),
            "teardown_path": (
                teardown.get("cgroup_path")
                if isinstance(teardown, dict)
                else None
            ),
        },
    )


def validate_offline_boundary_evidence(
    process: Any,
    *,
    unit: str,
    controller_python: Any,
    expected_argv: Sequence[str],
    expected_unit_user: str,
    expected_returncode: int = 0,
    expected_environment: Mapping[str, str] | None = None,
    immutable_protection: bool = False,
) -> dict[str, Any]:
    """Reconstruct one complete active-to-terminal offline boundary."""

    # @ref LLP 0147#evidence-packet — the success validator rebuilds the same
    # full active proof that gated execution, then joins its exact cgroup to
    # the terminal snapshot.
    boundary = process.get("boundary") if isinstance(process, dict) else None
    properties = (
        process.get("unit_properties") if isinstance(process, dict) else None
    )
    python_identity = (
        properties.get("boundary_python_identity")
        if isinstance(properties, dict)
        else None
    )
    parent_descriptors = (
        properties.get("parent_descriptor_readback")
        if isinstance(properties, dict)
        else None
    )
    stdout_value = process.get("stdout") if isinstance(process, dict) else None
    stderr_value = process.get("stderr") if isinstance(process, dict) else None
    active_keys = {
        "ActiveState",
        "ControlGroup",
        "MainPID",
        "NoNewPrivileges",
        "PrivateNetwork",
        "PrivateTmp",
        "RestrictAddressFamilies",
        "User",
    }
    if immutable_protection:
        active_keys.update(
            {"AmbientCapabilities", "CapabilityBoundingSet"}
        )
    valid = (
        isinstance(process, dict)
        and set(process)
        == {
            "argv",
            "boundary",
            "returncode",
            "stderr",
            "stderr_sha256",
            "stdout",
            "stdout_sha256",
            "unit",
            "unit_properties",
        }
        and process.get("unit") == unit
        and process.get("argv") == list(expected_argv)
        and type(process.get("returncode")) is int
        and process.get("returncode") == expected_returncode
        and isinstance(stdout_value, str)
        and isinstance(stderr_value, str)
        and process.get("stdout_sha256")
        == sha256_bytes(stdout_value.encode("utf-8"))
        and process.get("stderr_sha256")
        == sha256_bytes(stderr_value.encode("utf-8"))
        and isinstance(properties, dict)
        and set(properties)
        == {
            *active_keys,
            "boundary_python_identity",
            "host_network_namespace",
            "parent_descriptor_readback",
            "teardown",
        }
        and isinstance(controller_python, dict)
        and set(controller_python) == {"path", "sha256", "size"}
        and isinstance(controller_python.get("path"), str)
        and Path(controller_python["path"]).is_absolute()
        and isinstance(controller_python.get("sha256"), str)
        and re.fullmatch(
            r"[0-9a-f]{64}", controller_python["sha256"]
        )
        is not None
        and _positive_integer(controller_python.get("size"))
        and isinstance(python_identity, dict)
        and set(python_identity)
        == {"device", "inode", "path", "sha256"}
        and python_identity.get("path") == controller_python.get("path")
        and python_identity.get("sha256")
        == controller_python.get("sha256")
        and _positive_integer(python_identity.get("device"))
        and _positive_integer(python_identity.get("inode"))
        and isinstance(boundary, dict)
        and isinstance(parent_descriptors, dict)
        and parent_descriptors == boundary.get("stdio")
        and isinstance(properties.get("host_network_namespace"), str)
        and re.fullmatch(
            r"net:\[[0-9]+\]",
            properties["host_network_namespace"],
        )
        is not None
        and properties.get("host_network_namespace")
        != boundary.get("network_namespace")
    )
    require(
        valid,
        "SUCCESS_OFFLINE_BOUNDARY_EVIDENCE_INVALID",
        "evidence-validation",
        {
            "unit": unit,
            "exact_process_active_property_and_identity_schema": True,
        },
        {
            "process": process,
            "controller_python": controller_python,
        },
    )
    active_properties = {
        key: properties[key] for key in active_keys
    }
    validate_active_systemd_property_map(
        active_properties,
        expected_unit_user,
        unit,
        immutable_protection=immutable_protection,
    )
    main_pid = int(active_properties["MainPID"])
    validate_boundary_handshake(
        boundary,
        main_pid,
        unit,
        python_identity=python_identity,
        expected_environment_sha256=(
            sha256_bytes(
                canonical_bytes(
                    boundary_command_environment(expected_environment, unit)
                )
            )
            if expected_environment is not None
            else None
        ),
        immutable_protection=immutable_protection,
    )
    teardown = properties["teardown"]
    validate_offline_unit_teardown_record(teardown, unit=unit)
    validate_offline_unit_cgroup_lifecycle(
        process, teardown, unit=unit
    )
    return process


def validate_presenter_unit_teardown_record(
    value: Any, *, unit: str
) -> dict[str, Any]:
    """Validate the exact stopped Xfce/Xvnc systemd identity."""

    expected_control_group = f"/system.slice/{unit}.service"
    expected_cgroup_path = (
        f"/sys/fs/cgroup{expected_control_group}"
    )
    fields = value.get("fields") if isinstance(value, dict) else None
    valid = (
        isinstance(value, dict)
        and set(value)
        == {
            "cgroup_members",
            "cgroup_path",
            "cgroup_path_present",
            "control_errors",
            "fields",
            "kill_fallback",
            "status",
            "targeted_term_exit",
            "unit",
        }
        and value.get("unit") == unit
        and value.get("status") == "PASS"
        and value.get("cgroup_path") == expected_cgroup_path
        and isinstance(value.get("cgroup_path_present"), bool)
        and isinstance(value.get("control_errors"), list)
        and isinstance(value.get("kill_fallback"), bool)
        and (
            value.get("targeted_term_exit") is None
            or type(value.get("targeted_term_exit")) is int
        )
        and isinstance(fields, dict)
        and set(fields)
        == {"ActiveState", "ControlGroup", "MainPID", "SubState"}
        and fields.get("ActiveState") in {"inactive", "failed"}
        and fields.get("ControlGroup") in {"", expected_control_group}
        and fields.get("MainPID") == "0"
        and isinstance(fields.get("SubState"), str)
        and bool(fields["SubState"])
        and _empty_recursive_cgroup_members(value.get("cgroup_members"))
        and (
            (
                value["cgroup_path_present"] is False
                and value.get("cgroup_members") == {}
            )
            or (
                value["cgroup_path_present"] is True
                and "." in value.get("cgroup_members", {})
            )
        )
    )
    require(
        valid,
        "SUCCESS_PRESENTER_UNIT_TEARDOWN_INVALID",
        "evidence-validation",
        {
            "unit": unit,
            "control_group": expected_control_group,
            "inactive_main_pid_zero_recursive_cgroup_empty": True,
        },
        {"teardown": value},
    )
    return value


def presenter_process_identity_valid(
    value: Any,
    *,
    unit: str,
    main_pid: Any,
    control_group: str,
    installed_records: Any,
) -> bool:
    """Check one complete live presenter process against installed bytes."""

    # @ref LLP 0147#attended-ubuntu-pixel-observation — a presenter start
    # record is credible only when its live /proc identity names installed,
    # re-attested bytes in the exact unit that is later proven empty.
    installed_matches = (
        [
            item
            for item in installed_records
            if isinstance(item, dict)
            and isinstance(value, dict)
            and item.get("path") == value.get("executable")
            and item.get("sha256") == value.get("executable_sha256")
            and item.get("kind") == "regular"
        ]
        if isinstance(installed_records, list)
        else []
    )
    return (
        isinstance(value, dict)
        and set(value)
        == {
            "cgroup_path",
            "executable",
            "executable_device",
            "executable_inode",
            "executable_sha256",
            "pid",
            "proc_start_ticks",
            "process_group",
            "unit",
        }
        and _positive_integer(main_pid)
        and value.get("pid") == main_pid
        and value.get("unit") == unit
        and value.get("cgroup_path") == control_group
        and isinstance(value.get("executable"), str)
        and Path(value["executable"]).is_absolute()
        and isinstance(value.get("executable_sha256"), str)
        and re.fullmatch(r"[0-9a-f]{64}", value["executable_sha256"])
        is not None
        and _positive_integer(value.get("executable_device"))
        and _positive_integer(value.get("executable_inode"))
        and _positive_integer(value.get("proc_start_ticks"))
        and _positive_integer(value.get("process_group"))
        and len(installed_matches) == 1
    )


def validate_terminal_process_teardown_records(
    values: Any,
    *,
    session_a: Mapping[str, Any],
    session_b: Mapping[str, Any],
) -> tuple[dict[str, Any], ...]:
    """Join both sessions' host/worker absence to terminal identities."""

    by_key = (
        {
            (item.get("session"), item.get("role")): item
            for item in values
            if isinstance(item, dict)
        }
        if isinstance(values, list)
        else {}
    )
    valid = (
        isinstance(values, list)
        and len(values) == 4
        and set(by_key)
        == {
            ("session-a", "host"),
            ("session-a", "worker"),
            ("session-b", "host"),
            ("session-b", "worker"),
        }
    )
    if valid:
        for session_name, session in (
            ("session-a", session_a),
            ("session-b", session_b),
        ):
            for role in ("host", "worker"):
                process = session.get(f"{role}_process")
                record = by_key[(session_name, role)]
                allowed = {
                    "gone",
                    "pid",
                    "recorded_start_ticks",
                    "role",
                    "session",
                }
                if "pid_reused_with_start_ticks" in record:
                    allowed.add("pid_reused_with_start_ticks")
                reused_start_ticks = record.get(
                    "pid_reused_with_start_ticks"
                )
                valid = (
                    valid
                    and isinstance(process, dict)
                    and set(record) == allowed
                    and record.get("gone") is True
                    and record.get("pid") == process.get("pid")
                    and record.get("recorded_start_ticks")
                    == process.get("proc_start_ticks")
                    and (
                        "pid_reused_with_start_ticks" not in record
                        or (
                            _positive_integer(reused_start_ticks)
                            and reused_start_ticks
                            != record.get("recorded_start_ticks")
                        )
                    )
                )
    require(
        valid,
        "SUCCESS_SESSION_PROCESS_TEARDOWN_INVALID",
        "evidence-validation",
        {
            "sessions": ["session-a", "session-b"],
            "roles": ["host", "worker"],
            "terminal_identity_join": True,
        },
        {"records": values},
    )
    return tuple(
        by_key[(session_name, role)]
        for session_name in ("session-a", "session-b")
        for role in ("host", "worker")
    )


def _positive_integer(value: Any) -> bool:
    return isinstance(value, int) and not isinstance(value, bool) and value > 0


def is_canonical_json_string(value: Any) -> bool:
    if not isinstance(value, str):
        return False
    try:
        parsed = json.loads(
            value,
            parse_constant=lambda item: (_ for _ in ()).throw(
                ValueError(f"non-finite {item}")
            ),
        )
    except (ValueError, json.JSONDecodeError):
        return False
    return canonical_bytes(parsed)[:-1].decode("utf-8") == value


def validate_session_process(
    value: Any,
    *,
    binary: Mapping[str, Any],
    unit: str,
) -> bool:
    keys = {
        "cgroup_path",
        "executable",
        "executable_device",
        "executable_inode",
        "executable_sha256",
        "pid",
        "proc_start_ticks",
        "process_group",
        "transient_unit",
    }
    return (
        isinstance(value, dict)
        and set(value) == keys
        and all(
            _positive_integer(value.get(name))
            for name in (
                "executable_device",
                "executable_inode",
                "pid",
                "proc_start_ticks",
                "process_group",
            )
        )
        and value.get("executable") == binary.get("path")
        and value.get("executable_sha256") == binary.get("sha256")
        and value.get("executable_device") == binary.get("device")
        and value.get("executable_inode") == binary.get("inode")
        and value.get("transient_unit") == unit
        and isinstance(value.get("cgroup_path"), str)
        and value["cgroup_path"].endswith(f"/{unit}.service")
    )


def validate_projection(
    value: Any,
    *,
    stage: str,
    state: str,
    exact_semantics: str,
    generation: int,
) -> bool:
    keys = {
        "acknowledged_host_sequence",
        "fixture_id",
        "generation",
        "handlers",
        "observation_producer_sequence",
        "producer",
        "protocol_frames",
        "root_id",
        "semantics_sha256",
        "stage",
        "state",
        "terminal_producer_sequence",
    }
    frame_keys = {
        "acknowledged_host_sequence",
        "generation",
        "kind",
        "payload_bytes",
        "payload_schema",
        "payload_sha256",
        "producer_sequence",
    }
    handler_keys = {"generation", "handler_id", "root_id", "test_id"}
    if not isinstance(value, dict) or set(value) != keys:
        return False
    frames = value["protocol_frames"]
    handlers = value["handlers"]
    if (
        value.get("fixture_id") != "rust-native-counter-v0"
        or value.get("producer") != "rust-native"
        or value.get("generation") != generation
        or value.get("stage") != stage
        or value.get("state") != state
        or value.get("root_id") != "exact.native.counter"
        or value.get("semantics_sha256")
        != sha256_bytes(exact_semantics.encode("utf-8"))
        or not isinstance(frames, list)
        or not frames
        or not isinstance(handlers, list)
        or len(handlers) != 1
    ):
        return False
    for frame in frames:
        if (
            not isinstance(frame, dict)
            or set(frame) != frame_keys
            or frame.get("generation") != generation
            or frame.get("kind") not in {"full-snapshot", "incremental"}
            or not _positive_integer(frame.get("producer_sequence"))
            or not isinstance(frame.get("acknowledged_host_sequence"), int)
            or frame["acknowledged_host_sequence"] < 0
            or not _positive_integer(frame.get("payload_bytes"))
            or frame.get("payload_schema")
            != (
                "pkg:m2/protocol-frame#sha256:"
                "46542756e962c0215b2d2ed2885047ca27a741e3f35ed8f4c75431dba5d8b217"
            )
            or re.fullmatch(r"[0-9a-f]{64}", frame.get("payload_sha256", ""))
            is None
        ):
            return False
    handler = handlers[0]
    return (
        isinstance(handler, dict)
        and set(handler) == handler_keys
        and handler.get("generation") == generation
        and handler.get("root_id") == value["root_id"]
        and _positive_integer(handler.get("handler_id"))
        and isinstance(handler.get("test_id"), str)
        and bool(handler["test_id"])
        and isinstance(value.get("acknowledged_host_sequence"), int)
        and value["acknowledged_host_sequence"] >= 0
        and _positive_integer(value.get("observation_producer_sequence"))
        and _positive_integer(value.get("terminal_producer_sequence"))
        and value["terminal_producer_sequence"]
        >= value["observation_producer_sequence"]
        and max(frame["producer_sequence"] for frame in frames)
        < value["observation_producer_sequence"]
    )


def validate_session_a(
    raw: bytes,
    binary: Mapping[str, Any],
    unit: str,
) -> dict[str, Any]:
    """Validate the one canonical automated DeveloperExactRoundTrip report."""

    value = parse_json(raw, "Session A report")
    session = value.get("session") if isinstance(value, dict) else None
    action = session.get("action_receipt") if isinstance(session, dict) else None
    initial_semantics = (
        session.get("initial_semantics") if isinstance(session, dict) else None
    )
    update_semantics = (
        session.get("update_semantics") if isinstance(session, dict) else None
    )
    initial_exact_semantics = (
        session.get("initial_exact_semantics")
        if isinstance(session, dict)
        else None
    )
    update_exact_semantics = (
        session.get("update_exact_semantics")
        if isinstance(session, dict)
        else None
    )
    initial = (
        session.get("initial_projection") if isinstance(session, dict) else None
    )
    update = (
        session.get("update_projection") if isinstance(session, dict) else None
    )
    teardown = session.get("teardown") if isinstance(session, dict) else None
    process_keys_valid = (
        validate_session_process(
            session.get("host_process") if isinstance(session, dict) else None,
            binary=binary,
            unit=unit,
        )
        and validate_session_process(
            session.get("worker_process") if isinstance(session, dict) else None,
            binary=binary,
            unit=unit,
        )
    )
    action_keys = {
        "acknowledged_host_sequence",
        "correlation_id",
        "generation",
        "handler_id",
        "handler_projection_ordinal",
        "host_sequence",
        "input_sequence",
        "observation_producer_sequence",
        "ownership",
        "root_id",
        "source",
        "terminal_producer_sequence",
        "test_id",
    }
    ownership_keys = {"app_owner_id", "generation", "root_id", "surface_id"}
    teardown_keys = {
        "acknowledged_host_sequence",
        "close_authenticated",
        "close_producer_sequence",
        "eof_observed",
        "exit_success",
        "final_handler_count",
        "final_replay_frames",
        "final_semantic_node_count",
        "final_surface_count",
        "owner_removed",
        "shutdown_acknowledged",
        "shutdown_host_sequence",
        "worker_reaped",
    }
    exact_session_keys = {
        "action_receipt",
        "executable",
        "host_process",
        "initial_frame_sha256",
        "initial_exact_semantics",
        "initial_expose_semantics_sha256",
        "initial_projection",
        "initial_semantics",
        "name",
        "teardown",
        "update_frame_sha256",
        "update_exact_semantics",
        "update_expose_semantics_sha256",
        "update_projection",
        "update_semantics",
        "window_backend_parity",
        "worker_process",
    }
    require(
        isinstance(value, dict)
        and set(value)
        == {
            "complete_exec_set_observed",
            "complete_read_set_observed",
            "evidence_class",
            "format",
            "llp_0143_credited_admission",
            "pinned_real_producer_host_credit",
            "retroactive_credit_permitted",
            "session",
            "status",
        }
        and value.get("format") == FORMAT_RECEIPT
        and value.get("evidence_class") == EVIDENCE_CLASS
        and value.get("status") == "passed"
        and all(value.get(name) is False for name in NONCREDIT_FIELDS)
        and isinstance(session, dict)
        and set(session) == exact_session_keys
        and session.get("name") == "DeveloperExactRoundTrip"
        and session.get("executable") == binary.get("path")
        and session.get("window_backend_parity") is True
        and re.fullmatch(r"[0-9a-f]{64}", session.get("initial_frame_sha256", ""))
        is not None
        and re.fullmatch(r"[0-9a-f]{64}", session.get("update_frame_sha256", ""))
        is not None
        and session.get("initial_frame_sha256")
        != session.get("update_frame_sha256")
        and isinstance(initial_semantics, str)
        and "Count: 0" in initial_semantics
        and isinstance(update_semantics, str)
        and "Count: 1" in update_semantics
        and initial_semantics != update_semantics
        and is_canonical_json_string(initial_exact_semantics)
        and "Count: 0" in initial_exact_semantics
        and is_canonical_json_string(update_exact_semantics)
        and "Count: 1" in update_exact_semantics
        and initial_exact_semantics != update_exact_semantics
        and session.get("initial_expose_semantics_sha256")
        == sha256_bytes(initial_semantics.encode("utf-8"))
        and session.get("update_expose_semantics_sha256")
        == sha256_bytes(update_semantics.encode("utf-8"))
        and validate_projection(
            initial,
            stage="ready",
            state="count-0",
            exact_semantics=initial_exact_semantics,
            generation=1,
        )
        and validate_projection(
            update,
            stage="interactive",
            state="count-1",
            exact_semantics=update_exact_semantics,
            generation=1,
        )
        and initial["root_id"] == update["root_id"]
        and initial["handlers"] == update["handlers"]
        and initial["observation_producer_sequence"]
        < update["observation_producer_sequence"]
        and initial["terminal_producer_sequence"]
        < update["terminal_producer_sequence"]
        and process_keys_valid
        and session["host_process"]["pid"] != session["worker_process"]["pid"]
        and session["host_process"]["cgroup_path"]
        == session["worker_process"]["cgroup_path"]
        and isinstance(action, dict)
        and set(action) == action_keys
        and isinstance(action.get("ownership"), dict)
        and set(action["ownership"]) == ownership_keys
        and action["ownership"]
        == {
            "app_owner_id": 0x4558_504F_5345,
            "generation": 1,
            "root_id": 0x4558_4143_5401,
            "surface_id": 0x4558_5355_5246,
        }
        and action.get("source") == "pointer"
        and all(
            _positive_integer(action.get(name))
            for name in (
                "input_sequence",
                "generation",
                "handler_id",
                "handler_projection_ordinal",
                "host_sequence",
                "acknowledged_host_sequence",
                "observation_producer_sequence",
                "terminal_producer_sequence",
            )
        )
        and action["generation"] == 1
        and action["root_id"] == "exact.native.counter"
        and action["handler_id"] == update["handlers"][0]["handler_id"]
        and action["test_id"] == update["handlers"][0]["test_id"]
        and action.get("correlation_id")
        == (
            "expose:"
            f"{action['ownership']['app_owner_id']:016x}:"
            f"{action['ownership']['root_id']:016x}:"
            f"{action['ownership']['surface_id']:016x}:"
            f"{action['ownership']['generation']:016x}:"
            f"{action['input_sequence']:016x}:"
            f"{action['handler_id']:08x}:"
            f"{action['handler_projection_ordinal']:016x}"
        )
        and action["acknowledged_host_sequence"] >= action["host_sequence"]
        and action["acknowledged_host_sequence"]
        == update["acknowledged_host_sequence"]
        and action["observation_producer_sequence"]
        == update["observation_producer_sequence"]
        and action["terminal_producer_sequence"]
        == update["terminal_producer_sequence"]
        and isinstance(teardown, dict)
        and set(teardown) == teardown_keys
        and all(
            teardown.get(name) is True
            for name in (
                "close_authenticated",
                "eof_observed",
                "exit_success",
                "owner_removed",
                "shutdown_acknowledged",
                "worker_reaped",
            )
        )
        and all(
            teardown.get(name) == 0
            for name in (
                "final_handler_count",
                "final_replay_frames",
                "final_semantic_node_count",
                "final_surface_count",
            )
        )
        and all(
            _positive_integer(teardown.get(name))
            for name in (
                "acknowledged_host_sequence",
                "close_producer_sequence",
                "shutdown_host_sequence",
            )
        )
        and teardown["acknowledged_host_sequence"]
        >= teardown["shutdown_host_sequence"],
        "SESSION_A_REPORT_INVALID",
        "automated-session",
        {
            "name": "DeveloperExactRoundTrip",
            "noncredit": True,
            "parity": True,
            "teardown": True,
        },
        {"report": value},
    )
    return value


def validate_session_b(
    raw: bytes,
    binary: Mapping[str, Any],
    unit: str,
    run_nonce: str,
) -> dict[str, Any]:
    """Validate the terminal attended report without weakening Session A."""

    value = parse_json(raw, "Session B report")
    session = value.get("session") if isinstance(value, dict) else None
    exact_keys = {
        "action_receipt",
        "host_process",
        "human_readability_observed",
        "initial_exact_semantics",
        "initial_expose_semantics_sha256",
        "initial_frame_sha256",
        "initial_projection",
        "initial_semantics",
        "name",
        "native_pointer_activation",
        "run_nonce",
        "teardown",
        "update_exact_semantics",
        "update_expose_semantics_sha256",
        "update_frame_sha256",
        "update_projection",
        "update_semantics",
        "worker_process",
    }
    teardown = session.get("teardown") if isinstance(session, dict) else None
    require(
        isinstance(value, dict)
        and isinstance(session, dict)
        and set(session) == exact_keys
        and session.get("name") == OBSERVATION_NAME
        and session.get("run_nonce") == run_nonce
        and session.get("native_pointer_activation") is True
        and session.get("human_readability_observed") is False
        and isinstance(teardown, dict)
        and teardown.get("window_closed") is True
        and teardown.get("window_closed_after_update") is True,
        "SESSION_B_REPORT_INVALID",
        "attended-session",
        {
            "name": OBSERVATION_NAME,
            "nonce": run_nonce,
            "native_pointer_activation": True,
            "window_closed_after_update": True,
        },
        {"report": value},
    )
    action = session.get("action_receipt")
    b_ownership = {
        "app_owner_id": 0x4558_504F_5346,
        "generation": 2,
        "root_id": 0x4558_4143_5402,
        "surface_id": 0x4558_5355_5247,
    }
    original_projections = (
        session.get("initial_projection"),
        session.get("update_projection"),
    )
    original_b_identity = (
        all(isinstance(projection, dict) for projection in original_projections)
        and all(
            projection.get("generation") == 2
            and all(
                frame.get("generation") == 2
                for frame in projection.get("protocol_frames", [])
            )
            and all(
                handler.get("generation") == 2
                for handler in projection.get("handlers", [])
            )
            for projection in original_projections
        )
        and isinstance(action, dict)
        and action.get("generation") == 2
        and action.get("ownership") == b_ownership
        and action.get("correlation_id")
        == (
            "expose:"
            f"{b_ownership['app_owner_id']:016x}:"
            f"{b_ownership['root_id']:016x}:"
            f"{b_ownership['surface_id']:016x}:"
            f"{b_ownership['generation']:016x}:"
            f"{action.get('input_sequence', 0):016x}:"
            f"{action.get('handler_id', 0):08x}:"
            f"{action.get('handler_projection_ordinal', 0):016x}"
        )
    )
    require(
        original_b_identity,
        "SESSION_B_OWNERSHIP_INVALID",
        "attended-session",
        {"generation": 2, "ownership": b_ownership},
        {"action": action},
    )
    # Session B's producer and teardown joins are identical to Session A
    # except for owner generation, action correlation owner, and two explicit
    # attended-window terminal fields. Validate the shared shape after a
    # mechanical owner-preserving normalization.
    normalized = json.loads(json.dumps(value))
    normalized_session = normalized["session"]
    normalized_session["name"] = "DeveloperExactRoundTrip"
    normalized_session["executable"] = session["host_process"]["executable"]
    normalized_session["window_backend_parity"] = True
    for key in (
        "human_readability_observed",
        "native_pointer_activation",
        "run_nonce",
    ):
        normalized_session.pop(key)
    normalized_session["teardown"].pop("window_closed")
    normalized_session["teardown"].pop("window_closed_after_update")

    # The common validator intentionally fixes Session A generation/ownership.
    # Normalize only those fixed owner fields; every causal sequence, hash,
    # process identity, handler, and teardown fact remains original.
    for projection_name in ("initial_projection", "update_projection"):
        projection = normalized_session[projection_name]
        projection["generation"] = 1
        for frame in projection["protocol_frames"]:
            frame["generation"] = 1
        for handler in projection["handlers"]:
            handler["generation"] = 1
    action = normalized_session["action_receipt"]
    action["generation"] = 1
    action["ownership"]["generation"] = 1
    action["ownership"]["app_owner_id"] = 0x4558_504F_5345
    action["ownership"]["root_id"] = 0x4558_4143_5401
    action["ownership"]["surface_id"] = 0x4558_5355_5246
    action["correlation_id"] = (
        "expose:"
        f"{action['ownership']['app_owner_id']:016x}:"
        f"{action['ownership']['root_id']:016x}:"
        f"{action['ownership']['surface_id']:016x}:"
        f"{action['ownership']['generation']:016x}:"
        f"{action['input_sequence']:016x}:"
        f"{action['handler_id']:08x}:"
        f"{action['handler_projection_ordinal']:016x}"
    )
    validate_session_a(canonical_bytes(normalized), binary, unit)
    reject_credit_labels(value)
    return value


def validate_session_b_checkpoint_join(
    initial: Mapping[str, Any],
    updated: Mapping[str, Any],
    report: Mapping[str, Any],
) -> dict[str, Any]:
    session = report.get("session")
    valid = (
        isinstance(session, dict)
        and initial.get("frame_sha256") == session.get("initial_frame_sha256")
        and updated.get("frame_sha256") == session.get("update_frame_sha256")
        and initial.get("projection") == session.get("initial_projection")
        and updated.get("projection") == session.get("update_projection")
        and updated.get("action_receipt") == session.get("action_receipt")
        and initial.get("host_process") == session.get("host_process")
        and updated.get("host_process") == session.get("host_process")
        and initial.get("worker_process") == session.get("worker_process")
        and updated.get("worker_process") == session.get("worker_process")
        and initial.get("run_nonce") == session.get("run_nonce")
        and updated.get("run_nonce") == session.get("run_nonce")
    )
    require(
        valid,
        "SESSION_B_CHECKPOINT_JOIN_INVALID",
        "attended-session",
        {"checkpoints_join_terminal_report": True},
        {"joined": False},
    )
    return {"status": "PASS"}


def checkpoint_authority_record(
    initial: Mapping[str, Any],
    updated: Mapping[str, Any],
    *,
    expected_expose_commit: str,
    run_nonce: str,
    unit: str,
) -> dict[str, Any]:
    """Bind unchanged producer checkpoints to this successor transaction."""

    return {
        "authority": authority_identity(expected_expose_commit),
        "format": FORMAT_CHECKPOINT_AUTHORITY,
        "initial_checkpoint_sha256": sha256_bytes(canonical_bytes(initial)),
        "run_nonce": run_nonce,
        "unit": unit,
        "updated_checkpoint_sha256": sha256_bytes(canonical_bytes(updated)),
    }


def validate_checkpoint_authority_record(
    value: Any,
    initial: Mapping[str, Any],
    updated: Mapping[str, Any],
    *,
    expected_expose_commit: str,
    run_nonce: str,
    unit: str,
    terminal_authority: Any,
) -> dict[str, Any]:
    # @ref LLP 0151#routine-successor-transaction-binding — retain the raw
    # producer checkpoint schema while exact-binding both bytes to profile,
    # source commit, nonce, unit, and terminal evidence.
    expected = checkpoint_authority_record(
        initial,
        updated,
        expected_expose_commit=expected_expose_commit,
        run_nonce=run_nonce,
        unit=unit,
    )
    require(
        value == expected and terminal_authority == expected["authority"],
        "CHECKPOINT_AUTHORITY_BINDING_INVALID",
        "evidence-validation",
        {**expected, "terminal_authority_join": True},
        {
            "record": value,
            "terminal_authority": terminal_authority,
        },
    )
    return expected


def validate_x11_preflight(
    display: str,
    xauthority: Path,
    socket_root: Path = Path("/tmp/.X11-unix"),
) -> dict[str, Any]:
    match = DISPLAY_PATTERN.fullmatch(display)
    require(
        match is not None,
        "DISPLAY_INVALID",
        "x11-preflight",
        {"display": ":N, N > 0"},
        {"display": display},
    )
    assert match is not None
    x_socket = socket_root / f"X{match.group(1)}"
    try:
        socket_metadata = x_socket.lstat()
        authority_metadata = xauthority.lstat()
    except OSError as exc:
        fail(
            "X11_AUTHORITY_OR_SOCKET_MISSING",
            "x11-preflight",
            {"socket": str(x_socket), "xauthority": str(xauthority)},
            {"error": str(exc)[:MAX_ERROR_BYTES]},
        )
    require(
        stat.S_ISSOCK(socket_metadata.st_mode)
        and stat.S_ISREG(authority_metadata.st_mode)
        and not xauthority.is_symlink()
        and not (stat.S_IMODE(authority_metadata.st_mode) & 0o022),
        "X11_AUTHORITY_OR_SOCKET_UNSAFE",
        "x11-preflight",
        {"filesystem_socket": True, "authority_regular_private": True},
        {
            "socket_mode": stat.S_IFMT(socket_metadata.st_mode),
            "authority_mode": stat.S_IMODE(authority_metadata.st_mode),
        },
    )
    return {
        "display": display,
        "filesystem_socket": str(x_socket),
        "xauthority": str(xauthority),
        "xauthority_inode": authority_metadata.st_ino,
        "xauthority_mode": stat.S_IMODE(authority_metadata.st_mode),
        "xauthority_size": authority_metadata.st_size,
    }


def x11_boundary_probe_argv(xdpyinfo: Path, display: str) -> list[str]:
    return [str(xdpyinfo), "-display", display]


def presenter_unit_argv(
    systemd_run: Path,
    unit: str,
    command: Sequence[str],
    *,
    user: str,
    environment: Mapping[str, str],
) -> list[str]:
    """Start one named, teardown-addressable presenter service."""

    require(
        UNIT_PATTERN.fullmatch(unit) is not None
        and command
        and all(
            re.fullmatch(r"[A-Z][A-Z0-9_]*", key) is not None
            and "\0" not in value
            for key, value in environment.items()
        ),
        "PRESENTER_UNIT_REQUEST_INVALID",
        "display-preflight",
        {"canonical_unit_command_environment": True},
        {
            "unit": unit,
            "command": list(command),
            "environment_keys": sorted(environment),
        },
    )
    return [
        str(systemd_run),
        "--quiet",
        f"--unit={unit}",
        "--service-type=exec",
        "--property=KillMode=control-group",
        "--property=PrivateTmp=no",
        f"--property=User={user}",
        *[
            f"--setenv={key}={value}"
            for key, value in sorted(environment.items())
        ],
        "--",
        *command,
    ]


def start_presenter_unit(
    executor: CommandExecutor,
    *,
    systemd_run: Path,
    systemctl: Path,
    unit: str,
    command: Sequence[str],
    environment: Mapping[str, str],
    cwd: Path,
) -> dict[str, Any]:
    launch = executor.run(
        presenter_unit_argv(
            systemd_run,
            unit,
            command,
            user=BUILD_USER,
            environment=environment,
        ),
        environment={"LANG": "C", "LC_ALL": "C", "PATH": ""},
        cwd=cwd,
        timeout=30,
    )
    require(
        launch.returncode == 0,
        "PRESENTER_UNIT_START_FAILED",
        "display-preflight",
        {"unit": unit, "launcher_exit": 0},
        {
            "unit": unit,
            "exit": launch.returncode,
            "stderr": launch.stderr.decode("utf-8", "replace")[:MAX_ERROR_BYTES],
        },
    )
    deadline = time.monotonic() + 30
    while True:
        show = executor.run(
            [
                str(systemctl),
                "show",
                unit,
                "--property=ActiveState",
                "--property=ControlGroup",
                "--property=MainPID",
                "--property=SubState",
                "--property=User",
            ],
            environment={"LANG": "C", "LC_ALL": "C", "PATH": ""},
            cwd=cwd,
            timeout=10,
        )
        fields = (
            dict(
                line.split("=", 1)
                for line in show.stdout.decode("ascii").splitlines()
                if "=" in line
            )
            if show.returncode == 0
            else {}
        )
        if (
            fields.get("ActiveState") == "active"
            and fields.get("SubState") == "running"
            and fields.get("User") == BUILD_USER
            and fields.get("ControlGroup")
            == f"/system.slice/{unit}.service"
            and fields.get("MainPID", "").isdigit()
            and int(fields["MainPID"]) > 1
        ):
            return {
                "argv": list(command),
                "control_group": fields["ControlGroup"],
                "main_pid": int(fields["MainPID"]),
                "status": "active",
                "unit": unit,
            }
        require(
            time.monotonic() < deadline,
            "PRESENTER_UNIT_NOT_ACTIVE",
            "display-preflight",
            {"unit": unit, "active_running": True},
            {"fields": fields},
        )
        time.sleep(0.05)


def stop_presenter_unit(
    executor: CommandExecutor,
    *,
    systemctl: Path,
    unit: str,
    cwd: Path,
) -> dict[str, Any]:
    def show_unit() -> tuple[BoundaryCommandResult, dict[str, str]]:
        result = executor.run(
            [
                str(systemctl),
                "show",
                unit,
                "--property=ActiveState",
                "--property=ControlGroup",
                "--property=MainPID",
                "--property=SubState",
            ],
            environment={"LANG": "C", "LC_ALL": "C", "PATH": ""},
            cwd=cwd,
            timeout=30,
        )
        fields = (
            dict(
                line.split("=", 1)
                for line in result.stdout.decode("ascii").splitlines()
                if "=" in line
            )
            if result.returncode == 0
            else {}
        )
        return result, fields

    expected_control_group = f"/system.slice/{unit}.service"
    initial_show, initial = show_unit()
    require(
        initial_show.returncode == 0
        and initial.get("ControlGroup") == expected_control_group,
        "PRESENTER_UNIT_IDENTITY_UNAVAILABLE",
        "teardown",
        {"unit": unit, "exact_control_group": True},
        {
            "show_exit": initial_show.returncode,
            "fields": initial,
        },
    )
    cgroup_path = (
        Path("/sys/fs/cgroup")
        / expected_control_group.removeprefix("/")
    )
    control_errors: list[dict[str, Any]] = []

    def wait_empty() -> tuple[
        BoundaryCommandResult | None,
        dict[str, str],
        dict[str, list[int]],
        bool,
    ]:
        last_result: BoundaryCommandResult | None = None
        last_fields: dict[str, str] = {}
        last_members: dict[str, list[int]] = {}
        last_path_present = False
        for attempt in range(3):
            try:
                last_result, last_fields = show_unit()
            except BaseException as show_error:
                control_errors.append(
                    {
                        "operation": "show",
                        "failure": normalize_failure(show_error),
                    }
                )
                last_result = None
                last_fields = {}
            (
                last_path_present,
                last_members,
            ) = snapshot_cgroup_members(
                cgroup_path
            )
            if (
                last_result is not None
                and last_result.returncode == 0
                and last_fields.get("ActiveState") in {"inactive", "failed"}
                and last_fields.get("MainPID") == "0"
                and all(not values for values in last_members.values())
            ):
                break
            if attempt < 2:
                time.sleep(0.05)
        return last_result, last_fields, last_members, last_path_present

    # @ref LLP 0147#attended-ubuntu-pixel-observation — request the exact unit's
    # graceful stop first; only a bounded failure to empty its cgroup admits
    # targeted TERM and then KILL fallback.
    graceful_stop: BoundaryCommandResult | None = None
    try:
        graceful_stop = executor.run(
            [str(systemctl), "stop", unit],
            environment={"LANG": "C", "LC_ALL": "C", "PATH": ""},
            cwd=cwd,
            timeout=30,
        )
    except BaseException as stop_error:
        control_errors.append(
            {
                "operation": "graceful-stop",
                "failure": normalize_failure(stop_error),
            }
        )
    (
        graceful_show,
        graceful_fields,
        graceful_members,
        graceful_path_present,
    ) = wait_empty()
    terminated: BoundaryCommandResult | None = None
    killed: BoundaryCommandResult | None = None
    final_stop: BoundaryCommandResult | None = None
    kill_fallback_attempted = False
    fields = graceful_fields
    members = graceful_members
    cgroup_path_present = graceful_path_present
    final_show = graceful_show
    if not (
        graceful_stop is not None
        and graceful_stop.returncode == 0
        and graceful_show is not None
        and graceful_show.returncode == 0
        and graceful_fields.get("ActiveState") in {"inactive", "failed"}
        and graceful_fields.get("MainPID") == "0"
        and all(not values for values in graceful_members.values())
    ):
        try:
            terminated = executor.run(
                [
                    str(systemctl),
                    "kill",
                    "--kill-whom=all",
                    "--signal=TERM",
                    unit,
                ],
                environment={"LANG": "C", "LC_ALL": "C", "PATH": ""},
                cwd=cwd,
                timeout=30,
            )
        except BaseException as term_error:
            control_errors.append(
                {
                    "operation": "targeted-term",
                    "failure": normalize_failure(term_error),
                }
            )
        final_show, fields, members, cgroup_path_present = wait_empty()
        if not (
            terminated is not None
            and terminated.returncode == 0
            and final_show is not None
            and final_show.returncode == 0
            and fields.get("ActiveState") in {"inactive", "failed"}
            and fields.get("MainPID") == "0"
            and all(not values for values in members.values())
        ):
            kill_fallback_attempted = True
            try:
                killed = executor.run(
                    [
                        str(systemctl),
                        "kill",
                        "--kill-whom=all",
                        "--signal=KILL",
                        unit,
                    ],
                    environment={"LANG": "C", "LC_ALL": "C", "PATH": ""},
                    cwd=cwd,
                    timeout=30,
                )
            except BaseException as kill_error:
                control_errors.append(
                    {
                        "operation": "targeted-kill",
                        "failure": normalize_failure(kill_error),
                    }
                )
            try:
                final_stop = executor.run(
                    [str(systemctl), "stop", unit],
                    environment={"LANG": "C", "LC_ALL": "C", "PATH": ""},
                    cwd=cwd,
                    timeout=30,
                )
            except BaseException as stop_error:
                control_errors.append(
                    {
                        "operation": "final-stop",
                        "failure": normalize_failure(stop_error),
                    }
                )
            final_show, fields, members, cgroup_path_present = wait_empty()
    require(
        final_show is not None
        and final_show.returncode == 0
        and (
            not kill_fallback_attempted
            or (killed is not None and killed.returncode == 0)
        )
        and (
            not kill_fallback_attempted
            or (final_stop is not None and final_stop.returncode == 0)
        )
        and fields.get("ActiveState") in {"inactive", "failed"}
        and fields.get("MainPID") == "0"
        and fields.get("ControlGroup") in {"", expected_control_group}
        and all(not values for values in members.values()),
        "PRESENTER_UNIT_TEARDOWN_FAILED",
        "teardown",
        {
            "unit": unit,
            "targeted_term_then_kill_fallback": True,
            "inactive": True,
            "main_pid": 0,
            "cgroup_members": [],
        },
        {
            "graceful_stop_exit": (
                graceful_stop.returncode
                if graceful_stop is not None
                else None
            ),
            "term_exit": (
                terminated.returncode if terminated is not None else None
            ),
            "kill_exit": killed.returncode if killed is not None else None,
            "final_stop_exit": (
                final_stop.returncode if final_stop is not None else None
            ),
            "show_exit": final_show.returncode,
            "fields": fields,
            "members": members,
            "control_errors": control_errors,
        },
    )
    return {
        "cgroup_members": members,
        "cgroup_path": str(cgroup_path),
        "cgroup_path_present": cgroup_path_present,
        "control_errors": control_errors,
        "fields": fields,
        "kill_fallback": kill_fallback_attempted,
        "status": "PASS",
        "targeted_term_exit": (
            terminated.returncode if terminated is not None else None
        ),
        "unit": unit,
    }


def parse_xdotool_geometry(raw: bytes, window_id: int) -> dict[str, int]:
    try:
        lines = raw.decode("ascii").splitlines()
    except UnicodeDecodeError as exc:
        fail(
            "X11_WINDOW_GEOMETRY_INVALID",
            "attended-session",
            {"ascii": True},
            {"error": str(exc)[:MAX_ERROR_BYTES]},
        )
    fields: dict[str, int] = {}
    for line in lines:
        if "=" not in line:
            continue
        key, value = line.split("=", 1)
        if key in {"WINDOW", "X", "Y", "WIDTH", "HEIGHT", "SCREEN"}:
            require(
                key not in fields and re.fullmatch(r"-?[0-9]+", value) is not None,
                "X11_WINDOW_GEOMETRY_INVALID",
                "attended-session",
                {"unique_integer_fields": True},
                {"line": line},
            )
            fields[key] = int(value)
    require(
        set(fields) == {"WINDOW", "X", "Y", "WIDTH", "HEIGHT", "SCREEN"}
        and fields["WINDOW"] == window_id
        and fields["X"] >= 0
        and fields["Y"] >= 0
        and fields["WIDTH"] > 0
        and fields["HEIGHT"] > 0,
        "X11_WINDOW_GEOMETRY_INVALID",
        "attended-session",
        {"window": window_id, "positive_bounded_geometry": True},
        {"geometry": fields},
    )
    return fields


def parse_live_json_lines(raw: bytes, label: str) -> list[dict[str, Any]]:
    """Parse only complete canonical JSON lines from a live append-only sink."""

    complete = raw.split(b"\n")
    if complete and complete[-1]:
        complete.pop()
    values: list[dict[str, Any]] = []
    for index, line in enumerate(complete):
        if not line:
            continue
        value = parse_json(line + b"\n", f"{label} line {index + 1}")
        require(
            isinstance(value, dict),
            "LIVE_OUTPUT_SCHEMA_INVALID",
            "attended-session",
            {"objects": True},
            {"line": index + 1, "type": type(value).__name__},
        )
        values.append(value)
    return values


def wait_for_window_checkpoint(
    stdout_path: Path,
    *,
    checkpoint: str,
    future: concurrent.futures.Future[BoundaryCommandResult],
    timeout: int = 600,
) -> dict[str, Any]:
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if stdout_path.exists():
            raw = read_regular(
                stdout_path, MAX_OUTPUT_BYTES, "live Session B stdout"
            )
            matches = [
                value
                for value in parse_live_json_lines(raw, "live Session B")
                if value.get("checkpoint") == checkpoint
            ]
            require(
                len(matches) <= 1,
                "WINDOW_CHECKPOINT_DUPLICATE",
                "attended-session",
                {"checkpoint": checkpoint, "count": "<=1"},
                {"count": len(matches)},
            )
            if matches:
                return matches[0]
        require(
            not future.done(),
            "SESSION_B_EARLY_EXIT",
            "attended-session",
            {"checkpoint": checkpoint, "process_live": True},
            {"checkpoint": checkpoint},
        )
        time.sleep(0.05)
    fail(
        "WINDOW_CHECKPOINT_TIMEOUT",
        "attended-session",
        {"checkpoint": checkpoint, "observed": True},
        {"observed": False},
    )


def locate_exact_window(
    executor: CommandExecutor,
    *,
    xdotool: Path,
    title: str,
    environment: Mapping[str, str],
    cwd: Path,
) -> tuple[int, dict[str, int], int]:
    deadline = time.monotonic() + 10
    ids: list[int] = []
    while True:
        searched = executor.run(
            [
                str(xdotool),
                "search",
                "--onlyvisible",
                "--name",
                f"^{re.escape(title)}$",
            ],
            environment=environment,
            cwd=cwd,
            timeout=30,
        )
        try:
            ids = [
                int(line)
                for line in searched.stdout.decode("ascii").splitlines()
                if line
            ]
        except (UnicodeDecodeError, ValueError) as exc:
            fail(
                "X11_WINDOW_ID_INVALID",
                "attended-session",
                {"single_integer_id": True},
                {"error": str(exc)[:MAX_ERROR_BYTES]},
            )
        if searched.returncode == 0 and len(ids) == 1 and ids[0] > 0:
            break
        if time.monotonic() >= deadline:
            break
        time.sleep(0.05)
    require(
        searched.returncode == 0 and len(ids) == 1 and ids[0] > 0,
        "X11_WINDOW_ID_INVALID",
        "attended-session",
        {"single_visible_window": title},
        {
            "exit": searched.returncode,
            "ids": ids,
            "stderr": searched.stderr.decode("utf-8", "replace")[:MAX_ERROR_BYTES],
        },
    )
    geometry_result = executor.run(
        [str(xdotool), "getwindowgeometry", "--shell", str(ids[0])],
        environment=environment,
        cwd=cwd,
        timeout=30,
    )
    require(
        geometry_result.returncode == 0,
        "X11_WINDOW_GEOMETRY_INVALID",
        "attended-session",
        {"exit": 0},
        {"exit": geometry_result.returncode},
    )
    pid_result = executor.run(
        [str(xdotool), "getwindowpid", str(ids[0])],
        environment=environment,
        cwd=cwd,
        timeout=30,
    )
    try:
        pid = int(pid_result.stdout.decode("ascii").strip())
    except (UnicodeDecodeError, ValueError) as exc:
        fail(
            "X11_WINDOW_PID_INVALID",
            "attended-session",
            {"positive_pid": True},
            {"error": str(exc)[:MAX_ERROR_BYTES]},
        )
    require(
        pid_result.returncode == 0 and pid > 1,
        "X11_WINDOW_PID_INVALID",
        "attended-session",
        {"positive_pid": True},
        {"exit": pid_result.returncode, "pid": pid},
    )
    return ids[0], parse_xdotool_geometry(geometry_result.stdout, ids[0]), pid


def process_start_utc(pid: int, start_ticks: int) -> str:
    raw = read_regular(Path("/proc/stat"), MAX_INPUT_BYTES, "kernel process epoch")
    boot_lines = [
        line for line in raw.decode("ascii").splitlines() if line.startswith("btime ")
    ]
    require(
        len(boot_lines) == 1
        and boot_lines[0].split()[1].isdigit()
        and start_ticks > 0,
        "PROCESS_START_TIME_INVALID",
        "process-identity",
        {"boot_epoch_and_ticks": True},
        {"boot_lines": boot_lines, "start_ticks": start_ticks},
    )
    seconds = int(boot_lines[0].split()[1]) + start_ticks / os.sysconf(
        "SC_CLK_TCK"
    )
    return datetime.fromtimestamp(seconds, timezone.utc).isoformat(
        timespec="microseconds"
    ).replace("+00:00", "Z")


def attest_process_record_gone(process: Mapping[str, Any]) -> dict[str, Any]:
    pid = process.get("pid")
    start_ticks = process.get("proc_start_ticks")
    require(
        _positive_integer(pid) and _positive_integer(start_ticks),
        "PROCESS_TEARDOWN_IDENTITY_INVALID",
        "teardown",
        {"pid_and_start_ticks": "positive"},
        {"process": dict(process)},
    )
    path = Path(f"/proc/{pid}/stat")
    if not path.exists():
        return {"pid": pid, "recorded_start_ticks": start_ticks, "gone": True}
    try:
        raw = path.read_text(encoding="ascii")
    except OSError:
        return {"pid": pid, "recorded_start_ticks": start_ticks, "gone": True}
    closing = raw.rfind(")")
    fields = raw[closing + 2 :].split()
    observed = int(fields[19]) if closing > 0 and len(fields) >= 20 else None
    require(
        observed != start_ticks,
        "RECORDED_PROCESS_SURVIVED",
        "teardown",
        {"pid": pid, "recorded_start_ticks": start_ticks, "gone": True},
        {"observed_start_ticks": observed},
    )
    return {
        "pid": pid,
        "recorded_start_ticks": start_ticks,
        "gone": True,
        "pid_reused_with_start_ticks": observed,
    }


def attest_loopback_listener(pid: int, port: int) -> dict[str, Any]:
    """Join the selected RFB listener inode to the exact Xvnc process."""

    port_hex = f"{port:04X}"
    loopback = {
        "0100007F",
        "00000000000000000000000001000000",
        "0000000000000000FFFF00000100007F",
    }
    listeners: list[dict[str, Any]] = []
    for table in ("tcp", "tcp6"):
        raw = read_regular(
            Path(f"/proc/{pid}/net/{table}"),
            MAX_INPUT_BYTES,
            f"Xvnc {table} listeners",
        )
        for line in raw.decode("ascii").splitlines()[1:]:
            fields = line.split()
            if len(fields) < 10:
                continue
            address, observed_port = fields[1].rsplit(":", 1)
            if observed_port == port_hex and fields[3] == "0A":
                listeners.append(
                    {
                        "address": address,
                        "inode": fields[9],
                        "port": port,
                        "table": table,
                    }
                )
    require(
        bool(listeners)
        and all(item["address"] in loopback for item in listeners)
        and len({item["inode"] for item in listeners}) == len(listeners),
        "VNC_LISTENER_NOT_LOOPBACK_ONLY",
        "display-preflight",
        {"port": port, "all_addresses": "loopback", "listeners": "nonempty"},
        {"listeners": listeners},
    )
    try:
        descriptor_targets = {
            entry.name: os.readlink(entry.path)
            for entry in os.scandir(f"/proc/{pid}/fd")
        }
    except OSError as exc:
        fail(
            "VNC_LISTENER_PROCESS_JOIN_FAILED",
            "display-preflight",
            {"pid": pid, "all_listener_inodes_owned": True},
            {"error": str(exc)[:MAX_ERROR_BYTES]},
        )
    for listener in listeners:
        owners = sorted(
            descriptor
            for descriptor, target in descriptor_targets.items()
            if target == f"socket:[{listener['inode']}]"
        )
        require(
            bool(owners),
            "VNC_LISTENER_PROCESS_JOIN_FAILED",
            "display-preflight",
            {"pid": pid, "inode": listener["inode"], "owned": True},
            {"owners": owners},
        )
        listener["process_descriptors"] = owners
    return {"listeners": listeners, "pid": pid, "port": port}


def port_listener_inventory(port: int) -> list[dict[str, str]]:
    port_hex = f"{port:04X}"
    records: list[dict[str, str]] = []
    for table in ("tcp", "tcp6"):
        raw = read_regular(
            Path(f"/proc/net/{table}"),
            MAX_INPUT_BYTES,
            f"host {table} listener inventory",
        )
        for line in raw.decode("ascii").splitlines()[1:]:
            fields = line.split()
            if len(fields) >= 10:
                address, observed_port = fields[1].rsplit(":", 1)
                if observed_port == port_hex and fields[3] == "0A":
                    records.append(
                        {
                            "address": address,
                            "inode": fields[9],
                            "table": table,
                        }
                    )
    return records


def x11_unix_socket_inventory(display: str) -> list[str]:
    target = f"/tmp/.X11-unix/X{display[1:]}"
    raw = read_regular(
        Path("/proc/net/unix"), MAX_INPUT_BYTES, "Unix socket inventory"
    )
    return sorted(
        line
        for line in raw.decode("ascii").splitlines()[1:]
        if target in line
    )


def capture_window_by_id(
    executor: CommandExecutor,
    *,
    scrot: Path,
    scrot_identity: Mapping[str, Any],
    window_id: int,
    output: Path,
    environment: Mapping[str, str],
    cwd: Path,
) -> dict[str, Any]:
    argv = [
        str(scrot),
        "--overwrite",
        "--silent",
        "--window",
        str(window_id),
        str(output),
    ]
    require(
        scrot_identity.get("path") == str(scrot)
        and re.fullmatch(r"[0-9a-f]{64}", scrot_identity.get("sha256", ""))
        is not None,
        "CAPTURE_TOOL_IDENTITY_INVALID",
        "attended-session",
        {"path": str(scrot), "sha256": "lowercase hex"},
        {"identity": dict(scrot_identity)},
    )
    captured = executor.run(
        argv,
        environment=environment,
        cwd=cwd,
        timeout=30,
    )
    require(
        captured.returncode == 0,
        "WINDOW_CAPTURE_FAILED",
        "attended-session",
        {"exit": 0, "window_id": window_id},
        {
            "exit": captured.returncode,
            "stderr": captured.stderr.decode("utf-8", "replace")[:MAX_ERROR_BYTES],
        },
    )
    raw = read_regular(output, MAX_OUTPUT_BYTES, "window-only capture")
    require(
        raw.startswith(b"\x89PNG\r\n\x1a\n"),
        "WINDOW_CAPTURE_INVALID",
        "attended-session",
        {"png": True},
        {"prefix": raw[:8].hex()},
    )
    return {
        "captured_monotonic_ns": time.monotonic_ns(),
        "capture_argv": argv,
        "capture_tool_sha256": scrot_identity["sha256"],
        "path": str(output),
        "sha256": sha256_bytes(raw),
        "size": len(raw),
        "window_id": window_id,
        "window_only": True,
    }


def operator_confirmation(
    prompt: str,
    expected: str,
    *,
    failure_code: str = "OPERATOR_ATTESTATION_REJECTED",
) -> dict[str, Any]:
    print(prompt, flush=True)
    try:
        response = input().strip()
    except EOFError:
        response = ""
    require(
        response == expected,
        failure_code,
        "operator-attestation",
        {"response": expected},
        {"response": response},
    )
    return {
        "expected": expected,
        "observed_at": utc_now(),
        "response": response,
    }


def canonical_stdin_record(prompt: str, label: str) -> dict[str, Any]:
    print(prompt, flush=True)
    raw = sys.stdin.readline()
    require(
        raw.endswith("\n") and raw.count("\n") == 1,
        "EXTERNAL_PROOF_FRAMING_INVALID",
        "external-transport",
        {"label": label, "one_terminated_line": True},
        {"terminated": raw.endswith("\n")},
    )
    value = parse_json(raw.encode("utf-8"), label)
    require(
        isinstance(value, dict)
        and canonical_bytes(value).decode("utf-8") == raw,
        "EXTERNAL_PROOF_NOT_CANONICAL",
        "external-transport",
        {"label": label, "canonical_json": True},
        {"canonical_json": False},
    )
    return value


def valid_utc_timestamp(value: Any) -> bool:
    if not isinstance(value, str) or not value.endswith("Z"):
        return False
    try:
        datetime.fromisoformat(value.removesuffix("Z") + "+00:00")
    except ValueError:
        return False
    return True


def validate_transport_start(
    value: Any,
    *,
    nonce: str,
    remote_port: int,
) -> dict[str, Any]:
    process_keys = {
        "executable",
        "executable_device",
        "executable_inode",
        "executable_sha256",
        "pid",
        "popen_owned",
        "process_group",
        "start_monotonic_ns",
    }
    listener_keys = {
        "address",
        "family",
        "port",
        "protocol",
        "process_descriptors",
        "process_pid",
    }
    keys = {
        "format",
        "identity_agent",
        "known_hosts_sha256",
        "listener",
        "lsof_identity",
        "local_host",
        "local_port",
        "nonce",
        "process",
        "proof_producer",
        "remote_host",
        "remote_port",
        "sanitized_argv",
        "started_at",
        "transport_host",
    }
    process = value.get("process") if isinstance(value, dict) else None
    listener = value.get("listener") if isinstance(value, dict) else None
    local_port = value.get("local_port") if isinstance(value, dict) else None
    expected_mapping = (
        f"127.0.0.1:{local_port}:127.0.0.1:{remote_port}"
        if isinstance(local_port, int)
        else ""
    )
    valid = (
        isinstance(value, dict)
        and set(value) == keys
        and value.get("format")
        == "exact-developer-external-transport-start-v1"
        and value.get("known_hosts_sha256")
        == INPUT_FILE_IDENTITIES["known_hosts.expo-build-1000"][1]
        and value.get("nonce") == nonce
        and value.get("transport_host") == "expo-build-1000"
        and value.get("remote_host") == "127.0.0.1"
        and value.get("remote_port") == remote_port
        and value.get("local_host") == "127.0.0.1"
        and isinstance(local_port, int)
        and 1024 <= local_port <= 65535
        and local_port != remote_port
        and valid_utc_timestamp(value.get("started_at"))
        and isinstance(process, dict)
        and set(process) == process_keys
        and all(
            _positive_integer(process.get(name))
            for name in (
                "executable_device",
                "executable_inode",
                "pid",
                "process_group",
                "start_monotonic_ns",
            )
        )
        and process.get("popen_owned") is True
        and isinstance(process.get("executable"), str)
        and process["executable"].startswith("/")
        and re.fullmatch(
            r"[0-9a-f]{64}", process.get("executable_sha256", "")
        )
        is not None
        and value.get("proof_producer") == "developer-runner-tunnel-v1"
        and isinstance(value.get("identity_agent"), dict)
        and set(value["identity_agent"])
        == {"device", "inode", "mode", "path", "unix_socket"}
        and value["identity_agent"].get("path") == "<ssh-agent-socket>"
        and value["identity_agent"].get("unix_socket") is True
        and _positive_integer(value["identity_agent"].get("device"))
        and _positive_integer(value["identity_agent"].get("inode"))
        and isinstance(value["identity_agent"].get("mode"), int)
        and isinstance(value.get("lsof_identity"), dict)
        and set(value["lsof_identity"]) == {"path", "sha256", "size"}
        and value["lsof_identity"].get("path") == "/usr/sbin/lsof"
        and re.fullmatch(
            r"[0-9a-f]{64}", value["lsof_identity"].get("sha256", "")
        )
        is not None
        and _positive_integer(value["lsof_identity"].get("size"))
        and value.get("sanitized_argv")
        == [
            process["executable"],
            "-F",
            "/dev/null",
            "-o",
            "BatchMode=yes",
            "-o",
            "IdentitiesOnly=yes",
            "-o",
            "IdentityAgent=<ssh-agent-socket>",
            "-o",
            "StrictHostKeyChecking=yes",
            "-o",
            "UserKnownHostsFile=<pinned-known-hosts>",
            "-o",
            "GlobalKnownHostsFile=/dev/null",
            "-o",
            "NumberOfPasswordPrompts=0",
            "-o",
            "KbdInteractiveAuthentication=no",
            "-o",
            "PasswordAuthentication=no",
            "-o",
            "ExitOnForwardFailure=yes",
            "-o",
            "ServerAliveInterval=15",
            "-o",
            "ServerAliveCountMax=3",
            "-o",
            "ConnectTimeout=15",
            "-o",
            "LogLevel=ERROR",
            "-N",
            "-T",
            "-L",
            expected_mapping,
            "ccheever@100.65.137.99",
        ]
        and isinstance(listener, dict)
        and set(listener) == listener_keys
        and listener.get("address") == "127.0.0.1"
        and listener.get("family") == "IPv4"
        and listener.get("port") == local_port
        and listener.get("protocol") == "TCP"
        and listener.get("process_pid") == process["pid"]
        and isinstance(listener.get("process_descriptors"), list)
        and bool(listener["process_descriptors"])
        and all(
            isinstance(descriptor, str) and descriptor.isdigit()
            for descriptor in listener["process_descriptors"]
        )
    )
    require(
        valid,
        "EXTERNAL_TRANSPORT_START_INVALID",
        "external-transport",
        {
            "nonce": nonce,
            "remote_port": remote_port,
            "loopback_listener_process_join": True,
        },
        {"proof": value},
    )
    return value


def validate_transport_close(
    value: Any,
    *,
    start: Mapping[str, Any],
) -> dict[str, Any]:
    keys = {
        "closed_at",
        "format",
        "listener_absent_tcp",
        "listener_absent_tcp6",
        "local_host",
        "local_port",
        "nonce",
        "process",
        "reaped",
        "targeted_stop",
    }
    valid = (
        isinstance(value, dict)
        and set(value) == keys
        and value.get("format")
        == "exact-developer-external-transport-close-v1"
        and value.get("nonce") == start.get("nonce")
        and value.get("local_host") == start.get("local_host")
        and value.get("local_port") == start.get("local_port")
        and value.get("process") == start.get("process")
        and value.get("targeted_stop") is True
        and value.get("reaped") is True
        and value.get("listener_absent_tcp") is True
        and value.get("listener_absent_tcp6") is True
        and valid_utc_timestamp(value.get("closed_at"))
    )
    if valid:
        started_at = datetime.fromisoformat(
            str(start["started_at"]).removesuffix("Z") + "+00:00"
        )
        closed_at = datetime.fromisoformat(
            value["closed_at"].removesuffix("Z") + "+00:00"
        )
        valid = closed_at >= started_at
    require(
        valid,
        "EXTERNAL_TRANSPORT_CLOSE_INVALID",
        "external-transport",
        {
            "same_nonce_process_listener": True,
            "targeted_stop_reap_and_absence": True,
        },
        {"proof": value},
    )
    return value


def require_failure_transport_closed(
    start: Mapping[str, Any] | None,
    close: Mapping[str, Any] | None,
) -> None:
    """Keep a post-start failure from finalizing without joined close proof."""

    # @ref LLP 0147#attended-ubuntu-pixel-observation — once the remote side
    # admits a tunnel-start record, even a failed transaction must receive and
    # validate the exact process teardown before its blocker is finalized.
    if start is None:
        return
    require(
        close is not None,
        "EXTERNAL_TRANSPORT_FAILURE_CLOSE_MISSING",
        "external-transport",
        {"joined_close_proof": True},
        {"joined_close_proof": False},
    )
    validate_transport_close(close, start=start)


def require_transport_attempt_resolved(
    *,
    pending: bool,
    start: Mapping[str, Any] | None,
    close: Mapping[str, Any] | None,
) -> None:
    """Forbid finalization while a possibly-live helper lacks a joined close."""

    require(
        not (pending and start is None),
        "EXTERNAL_TRANSPORT_ATTEMPT_UNJOINED",
        "external-transport",
        {"parsed_start_or_no_attempt": True},
        {
            "parsed_start": False,
            "disposition": (
                "target-stop/reap the local helper manually and retain its "
                "close output; the malformed start cannot authenticate it"
            ),
        },
    )
    require_failure_transport_closed(start, close)


def validate_window_checkpoint(
    value: Any,
    *,
    checkpoint: str,
    run_nonce: str,
    title: str,
    binary: Mapping[str, Any],
    unit: str,
) -> dict[str, Any]:
    """Validate one flushed producer checkpoint while its window is live."""

    keys = {
        "action_receipt",
        "checkpoint",
        "complete_exec_set_observed",
        "complete_read_set_observed",
        "evidence_class",
        "format",
        "frame_sha256",
        "host_process",
        "human_readability_observed",
        "llp_0143_credited_admission",
        "pinned_real_producer_host_credit",
        "projection",
        "retroactive_credit_permitted",
        "run_nonce",
        "window_title",
        "worker_process",
    }
    initial = checkpoint == "initial-count-0-visible"
    projection = value.get("projection") if isinstance(value, dict) else None
    action = value.get("action_receipt") if isinstance(value, dict) else None
    valid = (
        isinstance(value, dict)
        and set(value) == keys
        and value.get("format")
        == "exact-developer-pixel-proof-checkpoint-v1"
        and value.get("evidence_class") == EVIDENCE_CLASS
        and value.get("checkpoint") == checkpoint
        and value.get("run_nonce") == run_nonce
        and value.get("window_title") == title
        and value.get("human_readability_observed") is False
        and all(value.get(name) is False for name in NONCREDIT_FIELDS)
        and re.fullmatch(r"[0-9a-f]{64}", value.get("frame_sha256", ""))
        is not None
        and validate_session_process(value.get("host_process"), binary=binary, unit=unit)
        and validate_session_process(
            value.get("worker_process"), binary=binary, unit=unit
        )
        and value["host_process"]["pid"] != value["worker_process"]["pid"]
    )
    # Checkpoints carry only the Exact semantics digest. Its canonical source
    # is joined in the terminal Session B report, so validate the rest of the
    # projection here without inventing semantics.
    if isinstance(projection, dict):
        placeholder = dict(projection)
        placeholder["semantics_sha256"] = sha256_bytes(
            b'{"placeholder":"checkpoint semantics are hash-bound only"}'
        )
        valid = valid and validate_projection(
            placeholder,
            stage="ready" if initial else "interactive",
            state="count-0" if initial else "count-1",
            exact_semantics='{"placeholder":"checkpoint semantics are hash-bound only"}',
            generation=2,
        )
    if initial:
        valid = valid and action is None
    else:
        valid = (
            valid
            and isinstance(action, dict)
            and action.get("source") == "pointer"
            and action.get("generation") == 2
            and action.get("root_id") == "exact.native.counter"
            and action.get("acknowledged_host_sequence")
            == projection.get("acknowledged_host_sequence")
        )
    require(
        valid,
        "WINDOW_CHECKPOINT_INVALID",
        "attended-session",
        {"checkpoint": checkpoint, "nonce": run_nonce, "unit": unit},
        {"checkpoint": value},
    )
    reject_credit_labels(value)
    return value


def validate_xauthority_proof(value: Any) -> dict[str, Any]:
    valid = (
        isinstance(value, dict)
        and set(value)
        == {"correct_authority", "format", "wrong_authority"}
        and value.get("format") == "expose-developer-xauthority-proof-v1"
        and isinstance(value.get("correct_authority"), dict)
        and set(value["correct_authority"]) == {"exit", "stdout_sha256"}
        and value["correct_authority"].get("exit") == 0
        and re.fullmatch(
            r"[0-9a-f]{64}",
            value["correct_authority"].get("stdout_sha256", ""),
        )
        is not None
        and isinstance(value.get("wrong_authority"), dict)
        and set(value["wrong_authority"]) == {"exit", "stderr_sha256"}
        and isinstance(value["wrong_authority"].get("exit"), int)
        and value["wrong_authority"]["exit"] != 0
        and re.fullmatch(
            r"[0-9a-f]{64}",
            value["wrong_authority"].get("stderr_sha256", ""),
        )
        is not None
    )
    require(
        valid,
        "XAUTHORITY_PROOF_INVALID",
        "x11-preflight",
        {"wrong_rejected": True, "correct_admitted": True, "exact_schema": True},
        {"proof": value},
    )
    return value


def xi2_device_inventory(
    display: str,
    xauthority: Path,
    libx11_path: Path,
    libxi_path: Path,
) -> dict[str, Any]:
    """Query the complete XIAllDevices set through the attested libraries."""

    # @ref LLP 0147#attended-ubuntu-pixel-observation — physical-origin scope
    # is bounded by complete XI2 inventory plus the nonce-bound operator
    # attestation; no ambient xinput or synthetic click is used.
    class XIDeviceInfo(ctypes.Structure):
        _fields_ = [
            ("deviceid", ctypes.c_int),
            ("name", ctypes.c_char_p),
            ("use", ctypes.c_int),
            ("attachment", ctypes.c_int),
            ("enabled", ctypes.c_int),
            ("num_classes", ctypes.c_int),
            ("classes", ctypes.c_void_p),
        ]

    libx11 = ctypes.CDLL(str(libx11_path))
    libxi = ctypes.CDLL(str(libxi_path))
    libx11.XOpenDisplay.argtypes = [ctypes.c_char_p]
    libx11.XOpenDisplay.restype = ctypes.c_void_p
    libx11.XCloseDisplay.argtypes = [ctypes.c_void_p]
    libx11.XCloseDisplay.restype = ctypes.c_int
    libxi.XIQueryDevice.argtypes = [
        ctypes.c_void_p,
        ctypes.c_int,
        ctypes.POINTER(ctypes.c_int),
    ]
    libxi.XIQueryDevice.restype = ctypes.POINTER(XIDeviceInfo)
    libxi.XIQueryVersion.argtypes = [
        ctypes.c_void_p,
        ctypes.POINTER(ctypes.c_int),
        ctypes.POINTER(ctypes.c_int),
    ]
    libxi.XIQueryVersion.restype = ctypes.c_int
    libxi.XIFreeDeviceInfo.argtypes = [ctypes.POINTER(XIDeviceInfo)]
    prior_display = os.environ.get("DISPLAY")
    prior_authority = os.environ.get("XAUTHORITY")
    os.environ["DISPLAY"] = display
    os.environ["XAUTHORITY"] = str(xauthority)
    connection = libx11.XOpenDisplay(display.encode("ascii"))
    devices_pointer: ctypes.POINTER(XIDeviceInfo) | None = None
    try:
        require(
            bool(connection),
            "XI2_DISPLAY_OPEN_FAILED",
            "input-evidence",
            {"display_open": True},
            {"display": display},
        )
        major = ctypes.c_int(2)
        minor = ctypes.c_int(0)
        version_status = libxi.XIQueryVersion(
            connection, ctypes.byref(major), ctypes.byref(minor)
        )
        require(
            version_status == 0 and major.value >= 2,
            "XI2_VERSION_UNAVAILABLE",
            "input-evidence",
            {"major": ">=2", "status": 0},
            {
                "major": major.value,
                "minor": minor.value,
                "status": version_status,
            },
        )
        count = ctypes.c_int(0)
        devices_pointer = libxi.XIQueryDevice(connection, 0, ctypes.byref(count))
        require(
            bool(devices_pointer) and 0 < count.value <= 1024,
            "XI2_DEVICE_QUERY_FAILED",
            "input-evidence",
            {"device_count": "1..1024"},
            {"device_count": count.value},
        )
        devices = []
        for index in range(count.value):
            item = devices_pointer[index]
            devices.append(
                {
                    "attachment": item.attachment,
                    "class_count": item.num_classes,
                    "device_id": item.deviceid,
                    "enabled": bool(item.enabled),
                    "name": (
                        item.name.decode("utf-8", "strict") if item.name else ""
                    ),
                    "use": item.use,
                }
            )
        require(
            len({item["device_id"] for item in devices}) == len(devices)
            and all(item["name"] for item in devices),
            "XI2_DEVICE_QUERY_FAILED",
            "input-evidence",
            {"unique_ids_and_names": True},
            {"devices": devices},
        )
        return {
            "devices": sorted(devices, key=lambda item: item["device_id"]),
            "source_observed": False,
            "version": {"major": major.value, "minor": minor.value},
        }
    finally:
        if devices_pointer:
            libxi.XIFreeDeviceInfo(devices_pointer)
        if connection:
            libx11.XCloseDisplay(connection)
        if prior_display is None:
            os.environ.pop("DISPLAY", None)
        else:
            os.environ["DISPLAY"] = prior_display
        if prior_authority is None:
            os.environ.pop("XAUTHORITY", None)
        else:
            os.environ["XAUTHORITY"] = prior_authority


def capture_kernel_input_inventory(
    *,
    proc_devices: Path = Path("/proc/bus/input/devices"),
    dev_input: Path = Path("/dev/input"),
) -> tuple[str, list[str], bool]:
    """Read the complete kernel-visible fallback inventory fail closed."""

    raw = read_regular(proc_devices, MAX_INPUT_BYTES, "kernel input inventory")
    try:
        proc_text = raw.decode("utf-8")
    except UnicodeDecodeError as exc:
        fail(
            "INPUT_INVENTORY_ENCODING_INVALID",
            "input-evidence",
            {"encoding": "utf-8"},
            {"error": str(exc)[:MAX_ERROR_BYTES]},
        )
    try:
        root_metadata = dev_input.lstat()
    except OSError as exc:
        if exc.errno == errno.ENOENT:
            return proc_text, [], False
        fail(
            "INPUT_INVENTORY_UNAVAILABLE",
            "input-evidence",
            {"proc_devices": True, "dev_input": "present-or-absent"},
            {"error": str(exc)[:MAX_ERROR_BYTES]},
        )
    require(
        stat.S_ISDIR(root_metadata.st_mode) and not dev_input.is_symlink(),
        "INPUT_INVENTORY_ROOT_UNSAFE",
        "input-evidence",
        {"directory": True, "symlink": False},
        {"path": str(dev_input)},
    )
    entries: list[str] = []

    def walk(directory: Path, prefix: str) -> None:
        try:
            scanned = sorted(os.scandir(directory), key=lambda item: item.name)
        except OSError as exc:
            fail(
                "INPUT_INVENTORY_UNAVAILABLE",
                "input-evidence",
                {"directory": str(directory), "enumerated": True},
                {"error": str(exc)[:MAX_ERROR_BYTES]},
            )
        for entry in scanned:
            metadata = entry.stat(follow_symlinks=False)
            relative = f"{prefix}/{entry.name}" if prefix else entry.name
            kind = (
                "character"
                if stat.S_ISCHR(metadata.st_mode)
                else "directory"
                if stat.S_ISDIR(metadata.st_mode)
                else "symlink"
                if stat.S_ISLNK(metadata.st_mode)
                else "other"
            )
            suffix = f"|{os.readlink(entry.path)}" if kind == "symlink" else ""
            entries.append(
                f"{relative}|{kind}|{stat.S_IMODE(metadata.st_mode):04o}|"
                f"{metadata.st_rdev}{suffix}"
            )
            require(
                len(entries) <= 10_000,
                "INPUT_INVENTORY_OVERSIZED",
                "input-evidence",
                {"maximum_entries": 10_000},
                {"entries": len(entries)},
            )
            if kind == "directory":
                walk(Path(entry.path), relative)

    walk(dev_input, "")
    require(
        bool(proc_text),
        "INPUT_INVENTORY_INCOMPLETE",
        "input-evidence",
        {"proc_devices_nonempty": True},
        {"proc_devices_nonempty": bool(proc_text), "dev_input_entries": len(entries)},
    )
    return proc_text, entries, True


def input_inventory(
    *,
    xinput_available: bool,
    xinput_list: str | None,
    proc_bus_input_devices: str,
    dev_input_entries: Sequence[str],
    dev_input_inventory_complete: bool,
    xi2_source_device: str | None,
    xi2_devices_complete: bool = False,
) -> dict[str, Any]:
    complete_fallback = (
        dev_input_inventory_complete
        and bool(proc_bus_input_devices)
        and bool(dev_input_entries)
        and list(dev_input_entries) == sorted(set(dev_input_entries))
    )
    require(
        xi2_devices_complete
        or (xinput_available and bool(xinput_list))
        or (not xinput_available and complete_fallback),
        "INPUT_INVENTORY_INCOMPLETE",
        "input-evidence",
        {"xinput_or_complete_fallback": True},
        {
            "xinput_available": xinput_available,
            "xinput_list": bool(xinput_list),
            "fallback": complete_fallback,
            "xi2_devices_complete": xi2_devices_complete,
        },
    )
    return {
        "claim_scope": (
            "xi2-source-device-and-nonce-bound-operator-attestation"
            if xi2_source_device
            else "nonce-bound-operator-attestation; no XI2 source identity exposed"
        ),
        "dev_input_entries": list(dev_input_entries),
        "dev_input_inventory_complete": dev_input_inventory_complete,
        "proc_bus_input_devices": proc_bus_input_devices,
        "xinput_available": xinput_available,
        "xinput_list": xinput_list,
        "xi2_source_device": xi2_source_device,
        "xi2_source_observed": xi2_source_device is not None,
    }


@dataclass(frozen=True)
class ProcessIdentity:
    pid: int
    start_ticks: int
    cgroup_path: str
    executable: str
    executable_device: int
    executable_inode: int
    executable_sha256: str
    process_group: int
    unit: str


def process_identity_evidence(identity: ProcessIdentity) -> dict[str, Any]:
    """Serialize every field used to bind a live process to its unit."""

    return {
        "cgroup_path": identity.cgroup_path,
        "executable": identity.executable,
        "executable_device": identity.executable_device,
        "executable_inode": identity.executable_inode,
        "executable_sha256": identity.executable_sha256,
        "pid": identity.pid,
        "proc_start_ticks": identity.start_ticks,
        "process_group": identity.process_group,
        "unit": identity.unit,
    }


def read_process_identity(pid: int, unit: str) -> ProcessIdentity:
    require(
        pid > 1 and UNIT_PATTERN.fullmatch(unit) is not None,
        "PROCESS_IDENTITY_REQUEST_INVALID",
        "process-identity",
        {"pid": ">1", "unit": "canonical"},
        {"pid": pid, "unit": unit},
    )
    descriptor = -1
    try:
        raw_stat = Path(f"/proc/{pid}/stat").read_text(encoding="ascii")
        cgroup_raw = Path(f"/proc/{pid}/cgroup").read_text(encoding="ascii")
        executable = os.readlink(f"/proc/{pid}/exe")
        descriptor = os.open(
            f"/proc/{pid}/exe",
            os.O_RDONLY | getattr(os, "O_CLOEXEC", 0),
        )
        executable_metadata = os.fstat(descriptor)
        digest = hashlib.sha256()
        while block := os.read(descriptor, READ_CHUNK):
            digest.update(block)
    except OSError as exc:
        fail(
            "PROCESS_IDENTITY_UNAVAILABLE",
            "process-identity",
            {"pid": pid, "alive": True},
            {"error": str(exc)[:MAX_ERROR_BYTES]},
        )
    finally:
        if descriptor >= 0:
            os.close(descriptor)
    closing = raw_stat.rfind(")")
    fields = raw_stat[closing + 2 :].split()
    require(
        closing > 0 and len(fields) >= 20,
        "PROCESS_STAT_INVALID",
        "process-identity",
        {"valid": True},
        {"stat": raw_stat[:512]},
    )
    cgroup_paths = [
        line.split(":", 2)[2]
        for line in cgroup_raw.splitlines()
        if line.count(":") >= 2
        and f"/{unit}.service" in line.split(":", 2)[2]
    ]
    require(
        len(cgroup_paths) == 1
        and cgroup_paths[0].endswith(f"/{unit}.service"),
        "PROCESS_UNIT_BINDING_MISMATCH",
        "process-identity",
        {"unit": unit, "exact_cgroup_suffix": f"/{unit}.service"},
        {"cgroup_paths": cgroup_paths},
    )
    return ProcessIdentity(
        pid=pid,
        start_ticks=int(fields[19]),
        cgroup_path=cgroup_paths[0],
        executable=executable,
        executable_device=executable_metadata.st_dev,
        executable_inode=executable_metadata.st_ino,
        executable_sha256=digest.hexdigest(),
        process_group=int(fields[2]),
        unit=unit,
    )


def process_identity_matches(identity: ProcessIdentity) -> bool:
    try:
        current = read_process_identity(identity.pid, identity.unit)
    except RunnerError:
        return False
    return current == identity


def targeted_teardown(
    identity: ProcessIdentity,
    *,
    grace_seconds: float = 2.0,
    kill_fn: Callable[[int, int], None] = os.killpg,
) -> dict[str, Any]:
    """Stop only the recorded PID/start-time/process-group identity."""

    if not process_identity_matches(identity):
        return {"identity_match": False, "signal": "none", "surviving": False}
    kill_fn(identity.process_group, signal.SIGTERM)
    deadline = time.monotonic() + grace_seconds
    while time.monotonic() < deadline:
        if not process_identity_matches(identity):
            return {"identity_match": True, "signal": "TERM", "surviving": False}
        time.sleep(0.02)
    require(
        process_identity_matches(identity),
        "PROCESS_IDENTITY_CHANGED_DURING_TEARDOWN",
        "teardown",
        {"identity_unchanged": True},
        {"identity_unchanged": False},
    )
    kill_fn(identity.process_group, signal.SIGKILL)
    deadline = time.monotonic() + grace_seconds
    while time.monotonic() < deadline:
        if not process_identity_matches(identity):
            return {"identity_match": True, "signal": "KILL", "surviving": False}
        time.sleep(0.02)
    fail(
        "PROCESS_SURVIVED_KILL",
        "teardown",
        {"surviving": False},
        {"pid": identity.pid, "surviving": True},
    )


def reject_credit_labels(value: Any, *, path: str = "$") -> None:
    if isinstance(value, dict):
        for key, child in value.items():
            require(
                isinstance(key, str),
                "EVIDENCE_KEY_INVALID",
                "evidence-validation",
                {"string_key": True},
                {"path": path},
            )
            # The explicit false field is the non-credit barrier, not a credit
            # claim.  Other uses of the credited-admission spelling remain
            # forbidden.
            if key != "llp_0143_credited_admission":
                reject_credit_labels(key, path=f"{path}.<key>")
            reject_credit_labels(child, path=f"{path}.{key}")
    elif isinstance(value, list):
        for index, child in enumerate(value):
            reject_credit_labels(child, path=f"{path}[{index}]")
    elif isinstance(value, str):
        folded = value.casefold()
        forbidden = [
            marker
            for marker in FORBIDDEN_CREDIT_TEXT
            if marker.casefold() in folded
        ]
        require(
            not forbidden,
            "CREDIT_LABEL_REJECTED",
            "evidence-validation",
            {"forbidden": []},
            {"path": path, "forbidden": forbidden},
        )


def read_canonical_receipt_artifact(
    root: Path, name: str
) -> dict[str, Any]:
    raw = read_regular(
        root / name, MAX_OUTPUT_BYTES, f"receipt artifact {name}"
    )
    parsed = parse_json(raw, name)
    require(
        isinstance(parsed, dict) and canonical_bytes(parsed) == raw,
        "SUCCESS_ARTIFACT_NONCANONICAL",
        "evidence-validation",
        {"name": name, "canonical_object": True},
        {"name": name},
    )
    return parsed


def validate_recorded_build_context(
    artifact_root: Path,
) -> tuple[
    dict[str, Any],
    dict[str, Any],
    dict[str, Any],
    dict[str, str],
    dict[str, Any],
]:
    """Reconstruct the workspace, toolchain, owner, and clean environment."""

    workspace = read_canonical_receipt_artifact(
        artifact_root, "workspace.v1.json"
    )
    build_environment = read_canonical_receipt_artifact(
        artifact_root, "build-environment.v1.json"
    )
    paths = workspace.get("paths")
    owner = build_environment.get("owner")
    environment = build_environment.get("environment")
    toolchain = build_environment.get("toolchain")
    tool_paths = toolchain.get("paths") if isinstance(toolchain, dict) else None
    tool_roots = toolchain.get("roots") if isinstance(toolchain, dict) else None
    identities = (
        toolchain.get("identities") if isinstance(toolchain, dict) else None
    )
    expected_toolchain = expected_build_toolchain_static()
    expected_identity_keys = {
        "declared_path",
        "resolved_entry",
        "sha256",
        "version_output",
    }
    optional_physical_keys = {"resolved_path", "size"}
    workspace_paths_valid = (
        isinstance(paths, dict)
        and set(paths)
        == {"cargo_home", "manifest", "target", "vendor", "workspace"}
        and all(
            isinstance(value, str)
            and Path(value).is_absolute()
            and Path(os.path.normpath(value)) == Path(value)
            for value in paths.values()
        )
        and Path(paths["manifest"]).parent == Path(paths["workspace"])
        and Path(paths["manifest"]).name == "Cargo.toml"
    )
    toolchain_valid = (
        isinstance(toolchain, dict)
        and set(toolchain) == {"identities", "paths", "roots"}
        and tool_paths == expected_toolchain["paths"]
        and tool_roots == expected_toolchain["roots"]
        and isinstance(identities, dict)
        and set(identities) == set(expected_toolchain["identities"])
        and all(
            isinstance(record, dict)
            and expected_identity_keys <= set(record)
            and set(record) <= expected_identity_keys | optional_physical_keys
            and {
                key: record.get(key) for key in expected_identity_keys
            }
            == expected_toolchain["identities"][name]
            and (
                "resolved_path" not in record
                or (
                    isinstance(record["resolved_path"], str)
                    and Path(record["resolved_path"]).is_absolute()
                    and Path(os.path.normpath(record["resolved_path"]))
                    == Path(record["resolved_path"])
                )
            )
            and (
                "size" not in record
                or (
                    type(record["size"]) is int
                    and record["size"] > 0
                )
            )
            for name, record in identities.items()
        )
    )
    owner_valid = (
        isinstance(owner, dict)
        and set(owner) == {"gid", "uid", "user"}
        and owner.get("user") == BUILD_USER
        and type(owner.get("uid")) is int
        and type(owner.get("gid")) is int
        and owner["uid"] >= 0
        and owner["gid"] >= 0
    )
    expected_environment: dict[str, str] | None = None
    if workspace_paths_valid and toolchain_valid:
        assert isinstance(paths, dict)
        assert isinstance(tool_paths, dict)
        assert isinstance(tool_roots, dict)
        assert isinstance(identities, dict)
        recorded_toolchain = BuildToolchain(
            paths={
                name: Path(value) for name, value in tool_paths.items()
            },
            roots={
                name: Path(value) for name, value in tool_roots.items()
            },
            identities=identities,
        )
        expected_environment = clean_environment(
            Path(paths["cargo_home"]),
            Path(paths["target"]),
            Path(paths["workspace"]),
            recorded_toolchain,
        )
    valid = (
        workspace_paths_valid
        and toolchain_valid
        and owner_valid
        and isinstance(environment, dict)
        and all(
            isinstance(key, str) and isinstance(value, str)
            for key, value in environment.items()
        )
        and environment == expected_environment
    )
    require(
        valid,
        "RECORDED_BUILD_CONTEXT_INVALID",
        "evidence-validation",
        {
            "clean_environment": True,
            "fixed_toolchain": expected_toolchain,
            "workspace_paths": "canonical",
        },
        {
            "environment": environment,
            "owner": owner,
            "toolchain": toolchain,
            "workspace_paths": paths,
        },
    )
    assert isinstance(paths, dict)
    assert isinstance(owner, dict)
    assert isinstance(toolchain, dict)
    assert isinstance(environment, dict)
    return workspace, paths, owner, environment, toolchain


def build_input_locator_evidence(
    *,
    expose_root: Path,
    exact_root: Path,
    cargo_cas_root: Path,
    native_cas_root: Path,
    git: Path,
    expected_expose_commit: str,
) -> dict[str, str]:
    """Record the exact canonical locators passed to the access probe."""

    return {
        "cargo_cas_root": str(cargo_cas_root),
        "exact_root": str(exact_root),
        "expected_expose_commit": expected_expose_commit,
        "expose_root": str(expose_root),
        "format": "expose-developer-build-input-locators-v1",
        "git": str(git),
        "native_cas_root": str(native_cas_root),
    }


def validate_build_input_locator_value(
    value: Mapping[str, Any],
    *,
    expected_expose_commit: str,
) -> dict[str, str]:
    """Validate one exact transaction input-locator record."""

    expected_keys = {
        "cargo_cas_root",
        "exact_root",
        "expected_expose_commit",
        "expose_root",
        "format",
        "git",
        "native_cas_root",
    }
    path_keys = expected_keys - {"expected_expose_commit", "format"}
    valid = (
        set(value) == expected_keys
        and value.get("format")
        == "expose-developer-build-input-locators-v1"
        and value.get("expected_expose_commit") == expected_expose_commit
        and value.get("expose_root") == str(REPOSITORY_ROOT)
        and all(
            isinstance(value.get(name), str)
            and Path(str(value[name])).is_absolute()
            and Path(os.path.normpath(str(value[name])))
            == Path(str(value[name]))
            for name in path_keys
        )
    )
    require(
        valid,
        "BUILD_INPUT_LOCATORS_INVALID",
        "evidence-validation",
        {
            "exact_schema": sorted(expected_keys),
            "expected_expose_commit": expected_expose_commit,
            "expose_root": str(REPOSITORY_ROOT),
            "paths": "absolute-normalized",
        },
        {"locators": value},
    )
    return {name: str(value[name]) for name in sorted(expected_keys)}


def validate_build_input_locators(
    artifact_root: Path,
    *,
    expected_expose_commit: str,
) -> dict[str, str]:
    """Return the transaction-recorded locators used by the access probe."""

    return validate_build_input_locator_value(
        read_canonical_receipt_artifact(
            artifact_root, "build-input-locators.v1.json"
        ),
        expected_expose_commit=expected_expose_commit,
    )


def validate_success_build_process_artifacts(
    artifact_root: Path,
    controller: Mapping[str, Any],
    *,
    expected_expose_commit: str,
    transaction: str,
) -> None:
    """Reconstruct the unprivileged admission probe and exact Cargo build."""

    access = read_canonical_receipt_artifact(
        artifact_root, "build-user-access.v2.json"
    )
    access_raw = read_canonical_receipt_artifact(
        artifact_root, "build-user-access.raw.v2.json"
    )
    build = read_canonical_receipt_artifact(
        artifact_root, "cargo-build.v2.json"
    )
    (
        _,
        paths,
        owner,
        environment,
        toolchain,
    ) = validate_recorded_build_context(
        artifact_root
    )
    locators = validate_build_input_locators(
        artifact_root,
        expected_expose_commit=expected_expose_commit,
    )
    tool_paths = toolchain["paths"]
    controller_python = controller.get("python")
    controller_git = controller.get("git")
    process = access.get("process")
    report = access.get("report")
    access_unit = process.get("unit") if isinstance(process, dict) else None
    access_argv = process.get("argv") if isinstance(process, dict) else None
    expected_access_argv = (
        [
            controller_python["path"],
            "-I",
            str(SCRIPT_PATH),
            "_build-user-probe",
            "--expose-root",
            locators["expose_root"],
            "--exact-root",
            locators["exact_root"],
            "--cargo-cas-root",
            locators["cargo_cas_root"],
            "--native-cas-root",
            locators["native_cas_root"],
            "--git",
            locators["git"],
            "--expected-expose-commit",
            locators["expected_expose_commit"],
        ]
        if isinstance(controller_python, dict)
        and isinstance(controller_python.get("path"), str)
        else None
    )
    valid_access = (
        isinstance(process, dict)
        and access_raw == process
        and isinstance(report, dict)
        and isinstance(paths.get("workspace"), str)
        and isinstance(controller_python, dict)
        and isinstance(controller_python.get("path"), str)
        and isinstance(controller_git, dict)
        and locators["git"] == controller_git.get("path")
        and isinstance(access_argv, list)
        and access_argv == expected_access_argv
        and report
        == {
            "effective_gid": owner["gid"],
            "effective_uid": owner["uid"],
            "format": "exact-developer-build-user-access-v1",
            "status": "PASS",
            "toolchain": toolchain,
        }
        and process.get("returncode") == 0
        and str(process.get("stdout", "")).encode("utf-8")
        == canonical_bytes(report)
        and access_unit == transaction_unit(transaction, "access")
    )
    require(
        valid_access,
        "SUCCESS_BUILD_USER_ACCESS_INVALID",
        "evidence-validation",
        {
            "exact_transaction_role": "access",
            "input_locator_join": True,
            "fixed_probe_argv": True,
            "raw_wrapper_join": True,
            "report_owner_toolchain_join": True,
        },
        {
            "argv": access_argv,
            "report": report,
            "unit": access_unit,
        },
    )
    assert isinstance(process, dict)
    assert isinstance(access_unit, str)
    assert isinstance(controller_python, dict)
    validate_offline_boundary_evidence(
        process,
        unit=access_unit,
        controller_python=controller_python,
        expected_argv=expected_access_argv,
        expected_unit_user=BUILD_USER,
        expected_environment={
            "GIT_CONFIG_GLOBAL": "/dev/null",
            "GIT_CONFIG_NOSYSTEM": "1",
            "HOME": paths["workspace"],
            "LANG": "C",
            "LC_ALL": "C",
            "PATH": "",
            "PYTHONDONTWRITEBYTECODE": "1",
            "TZ": "UTC",
        },
    )

    build_unit = build.get("unit")
    valid_build = (
        isinstance(paths.get("manifest"), str)
        and isinstance(tool_paths.get("cargo"), str)
        and isinstance(build_unit, str)
        and build_unit == transaction_unit(transaction, "build")
        and build.get("returncode") == 0
    )
    require(
        valid_build,
        "SUCCESS_CARGO_BUILD_ARTIFACT_INVALID",
        "evidence-validation",
        {"exact_transaction_role": "build", "returncode": 0},
        {"unit": build_unit, "returncode": build.get("returncode")},
    )
    assert isinstance(build_unit, str)
    validate_offline_boundary_evidence(
        build,
        unit=build_unit,
        controller_python=controller_python,
        expected_argv=cargo_build_argv(
            Path(str(tool_paths["cargo"])),
            Path(str(paths["manifest"])),
        ),
        expected_unit_user=BUILD_USER,
        expected_environment=environment,
    )


def validate_success_self_check_artifacts(
    receipt: Mapping[str, Any],
    artifact_root: Path,
    controller_python: Any,
    *,
    expected_expose_commit: str,
    transaction: str,
) -> None:
    """Exact-join the existing v1 self-check evidence at success credit."""

    report = read_canonical_receipt_artifact(
        artifact_root, "self-checks-report.v1.json"
    )
    process = read_canonical_receipt_artifact(
        artifact_root, "self-checks-process.v2.json"
    )
    reattestation = read_canonical_receipt_artifact(
        artifact_root, "reattest-after-self-checks.v1.json"
    )
    workspace = read_canonical_receipt_artifact(
        artifact_root, "workspace.v1.json"
    )
    workspace_paths = workspace.get("paths")
    admitted_report = validate_self_checks(canonical_bytes(report))
    process_stdout = str(process.get("stdout", "")).encode("utf-8")
    process_stderr = str(process.get("stderr", "")).encode("utf-8")
    process_report = validate_self_checks(process_stdout)
    unit = process.get("unit")
    binary = receipt.get("binary")
    expected_authority = authority_identity(expected_expose_commit)
    expected_exact = {
        "commit": acquire.EXACT_COMMIT,
        "tree": acquire.EXACT_TREE,
    }
    valid = (
        admitted_report == report
        and process_report == report
        and isinstance(unit, str)
        and UNIT_PATTERN.fullmatch(unit) is not None
        and unit == transaction_unit(transaction, "self-checks")
        and isinstance(binary, dict)
        and isinstance(binary.get("path"), str)
        and isinstance(workspace_paths, dict)
        and isinstance(workspace_paths.get("workspace"), str)
        and process.get("returncode") == 0
        and process.get("stdout_sha256") == sha256_bytes(process_stdout)
        and process.get("stderr_sha256") == sha256_bytes(process_stderr)
        and reattestation.get("authority") == expected_authority
        and reattestation.get("authority") == receipt.get("authority")
        and isinstance(reattestation.get("Expose"), dict)
        and reattestation["Expose"].get("commit") == expected_expose_commit
        and reattestation.get("Exact") == expected_exact
        and reattestation.get("integration_lock") == INTEGRATION_LOCK_IDENTITY
        and reattestation.get("ordering_proof_sources")
        == ORDERING_PROOF_IDENTITIES
    )
    # @ref LLP 0150#evidence-and-outcomes — SHA256SUMS presence alone cannot
    # credit the 33 checks; report, process, unit teardown, pins, and authority
    # must reconstruct one exact boundary.
    require(
        valid,
        "SUCCESS_SELF_CHECK_ARTIFACT_INVALID",
        "evidence-validation",
        {
            "authority": expected_authority,
            "checks": list(SELF_CHECKS),
            "integration_lock": INTEGRATION_LOCK_IDENTITY,
            "ordering_proof_sources": ORDERING_PROOF_IDENTITIES,
            "process_report_join": True,
            "transaction_role": "self-checks",
        },
        {
            "process_unit": unit,
            "reattest_authority": reattestation.get("authority"),
            "report_join": process_report == report,
        },
    )
    assert isinstance(unit, str)
    assert isinstance(binary, dict)
    validate_offline_boundary_evidence(
        process,
        unit=unit,
        controller_python=controller_python,
        expected_argv=fixed_integration_argv(
            Path(str(binary["path"])), "self-checks"
        ),
        expected_unit_user=BUILD_USER,
        expected_environment={
            "HOME": str(workspace_paths["workspace"]),
            "LANG": "C",
            "LC_ALL": "C",
            "PATH": "",
            "TZ": "UTC",
        },
    )


def validate_success_cargo_metadata_artifact(
    artifact_root: Path,
    controller_python: Any,
    *,
    transaction: str,
) -> None:
    """Reconstruct the offline metadata process and its exact feature node."""

    process = read_canonical_receipt_artifact(
        artifact_root, "cargo-metadata.v2.json"
    )
    workspace = read_canonical_receipt_artifact(
        artifact_root, "workspace.v1.json"
    )
    build_environment = read_canonical_receipt_artifact(
        artifact_root, "build-environment.v1.json"
    )
    paths = workspace.get("paths")
    toolchain = build_environment.get("toolchain")
    tool_paths = toolchain.get("paths") if isinstance(toolchain, dict) else None
    environment = build_environment.get("environment")
    unit = process.get("unit")
    stdout = str(process.get("stdout", "")).encode("utf-8")
    stderr = str(process.get("stderr", "")).encode("utf-8")
    valid = (
        isinstance(paths, dict)
        and isinstance(paths.get("manifest"), str)
        and isinstance(tool_paths, dict)
        and isinstance(tool_paths.get("cargo"), str)
        and isinstance(environment, dict)
        and isinstance(unit, str)
        and UNIT_PATTERN.fullmatch(unit) is not None
        and unit == transaction_unit(transaction, "metadata")
        and process.get("returncode") == 0
        and process.get("stdout_sha256") == sha256_bytes(stdout)
        and process.get("stderr_sha256") == sha256_bytes(stderr)
    )
    require(
        valid,
        "SUCCESS_CARGO_METADATA_ARTIFACT_INVALID",
        "evidence-validation",
        {"offline_metadata_process_join": True},
        {"unit": unit},
    )
    validate_cargo_metadata_features(stdout)
    assert isinstance(paths, dict)
    assert isinstance(tool_paths, dict)
    assert isinstance(unit, str)
    validate_offline_boundary_evidence(
        process,
        unit=unit,
        controller_python=controller_python,
        expected_argv=cargo_metadata_argv(
            Path(str(tool_paths["cargo"])),
            Path(str(paths["manifest"])),
        ),
        expected_unit_user=BUILD_USER,
        expected_environment=environment,
    )


def validate_presenter_stage_evidence(
    value: Mapping[str, Any],
    entries: Sequence[PresenterEntry],
    *,
    expected_nlink: int,
) -> dict[str, Any]:
    entry_by_name = {entry.filename: entry for entry in entries}
    records = value.get("records")
    by_name = (
        {
            item.get("filename"): item
            for item in records
            if isinstance(item, dict)
        }
        if isinstance(records, list)
        else {}
    )
    valid = (
        set(value)
        == {
            "entry_count",
            "format",
            "payload_bytes",
            "records",
            "root",
            "root_device",
            "root_gid",
            "root_inode",
            "root_mode",
            "root_nlink",
            "root_uid",
        }
        and value.get("format")
        == "expose-developer-presenter-staged-v2"
        and value.get("entry_count") == PRESENTER_ENTRY_COUNT
        and value.get("payload_bytes") == PRESENTER_PAYLOAD_BYTES
        and value.get("root_mode") == "0555"
        and value.get("root_uid") == 0
        and value.get("root_gid") == 0
        and _positive_integer(value.get("root_device"))
        and _positive_integer(value.get("root_inode"))
        and _positive_integer(value.get("root_nlink"))
        and isinstance(records, list)
        and len(records) == PRESENTER_ENTRY_COUNT
        and len(by_name) == PRESENTER_ENTRY_COUNT
        and set(by_name) == set(entry_by_name)
        and PRESENTER_STAGE_PATH_PATTERN.fullmatch(
            str(value.get("root"))
        )
        is not None
        and all(
            set(record)
            == {
                "device",
                "filename",
                "gid",
                "inode",
                "mode",
                "nlink",
                "sha256",
                "size",
                "uid",
            }
            and _positive_integer(record.get("device"))
            and _positive_integer(record.get("inode"))
            and record.get("uid") == 0
            and record.get("gid") == 0
            and record.get("mode") == 0o444
            and record.get("nlink") == expected_nlink
            and record.get("sha256") == entry_by_name[name].sha256
            and record.get("size") == entry_by_name[name].size
            for name, record in by_name.items()
        )
        and len(
            {
                (record.get("device"), record.get("inode"))
                for record in by_name.values()
            }
        )
        == PRESENTER_ENTRY_COUNT
        and len({record.get("device") for record in by_name.values()})
        == 1
        and {
            record.get("device") for record in by_name.values()
        }
        == {value.get("root_device")}
    )
    require(
        valid,
        "PRESENTER_STAGE_EVIDENCE_INVALID",
        "evidence-validation",
        {"exact_manifest_stage": True},
        {"stage": value},
    )
    return dict(value)


def _stage_artifact_without_nlink(
    value: Mapping[str, Any],
) -> dict[str, Any]:
    projected = dict(value)
    records = value.get("records")
    projected["records"] = [
        {
            key: item
            for key, item in record.items()
            if key != "nlink"
        }
        for record in records
        if isinstance(record, dict)
    ] if isinstance(records, list) else records
    return projected


def validate_presenter_controller_stage_evidence(
    value: Mapping[str, Any],
    *,
    root_control: Path,
    controller: Mapping[str, Any],
) -> dict[str, Path]:
    filenames = {
        "apt_get": "apt-get",
        "dpkg": "dpkg",
        "dpkg_deb": "dpkg-deb",
        "dpkg_query": "dpkg-query",
    }
    records = value.get("controllers")
    root_identity = value.get("root_identity")
    valid = (
        set(value) == {"controllers", "format", "root", "root_identity"}
        and value.get("format")
        == "expose-developer-presenter-controllers-v2"
        and value.get("root") == str(root_control / "controllers")
        and isinstance(records, dict)
        and set(records) == set(filenames)
        and isinstance(root_identity, dict)
        and set(root_identity)
        == {
            "device",
            "gid",
            "inode",
            "kind",
            "mode",
            "nlink",
            "path",
            "uid",
        }
        and root_identity.get("path") == str(root_control / "controllers")
        and root_identity.get("kind") == "directory"
        and root_identity.get("uid") == 0
        and root_identity.get("gid") == 0
        and root_identity.get("mode") == 0o555
        and _positive_integer(root_identity.get("device"))
        and _positive_integer(root_identity.get("inode"))
        and _positive_integer(root_identity.get("nlink"))
    )
    staged_paths: dict[str, Path] = {}
    staged_identities: list[tuple[int, int]] = []
    if valid:
        assert isinstance(records, dict)
        for name, filename in filenames.items():
            record = records.get(name)
            source = record.get("source") if isinstance(record, dict) else None
            staged = record.get("staged") if isinstance(record, dict) else None
            expected_profile = PINNED_PRESENTER_CONTROLLERS[name]
            expected_controller = {
                key: expected_profile[key]
                for key in ("path", "sha256", "size")
            }
            expected_staged_path = root_control / "controllers" / filename
            if not (
                isinstance(record, dict)
                and set(record) == {"source", "staged", "version"}
                and record.get("version") == expected_profile["version"]
                and isinstance(source, dict)
                and set(source)
                == {
                    "device",
                    "gid",
                    "inode",
                    "mode",
                    "nlink",
                    "path",
                    "sha256",
                    "size",
                    "uid",
                }
                and {
                    key: source.get(key)
                    for key in ("path", "sha256", "size")
                }
                == expected_controller
                and controller.get(name) == expected_controller
                and _positive_integer(source.get("device"))
                and _positive_integer(source.get("inode"))
                and _positive_integer(source.get("nlink"))
                and source.get("uid") == 0
                and source.get("gid") == 0
                and source.get("mode") == 0o755
                and isinstance(staged, dict)
                and set(staged)
                == {
                    "device",
                    "gid",
                    "inode",
                    "mode",
                    "nlink",
                    "path",
                    "sha256",
                    "size",
                    "uid",
                }
                and staged.get("path") == str(expected_staged_path)
                and staged.get("sha256") == expected_profile["sha256"]
                and staged.get("size") == expected_profile["size"]
                and staged.get("uid") == 0
                and staged.get("gid") == 0
                and staged.get("mode") == 0o555
                and staged.get("nlink") == 1
                and _positive_integer(staged.get("device"))
                and _positive_integer(staged.get("inode"))
            ):
                valid = False
                break
            staged_paths[name] = expected_staged_path
            staged_identities.append(
                (int(staged["device"]), int(staged["inode"]))
            )
    valid = (
        valid
        and len(staged_paths) == len(filenames)
        and len(set(staged_identities)) == len(staged_identities)
        and len({device for device, _ in staged_identities}) == 1
        and {
            device for device, _ in staged_identities
        }
        == {root_identity.get("device")}
    )
    require(
        valid,
        "PRESENTER_CONTROLLER_STAGE_EVIDENCE_INVALID",
        "evidence-validation",
        {
            "exact_profile_controllers": sorted(filenames),
            "unique_staged_inodes": True,
        },
        {"stage": value, "controller": controller},
    )
    return staged_paths


def _immutable_identity_projection(
    value: Mapping[str, Any],
) -> dict[str, Any]:
    return {
        key: value.get(key)
        for key in (
            "device",
            "gid",
            "inode",
            "kind",
            "mode",
            "nlink",
            "path",
            "uid",
        )
    }


def validate_presenter_seal_evidence(
    value: Any,
    *,
    label: str,
    expected_identities: Mapping[str, Mapping[str, Any]],
) -> dict[str, Any]:
    records = value.get("records") if isinstance(value, dict) else None
    by_path = (
        {
            item.get("path"): item
            for item in records
            if isinstance(item, dict)
            and isinstance(item.get("path"), str)
        }
        if isinstance(records, list)
        else {}
    )
    valid = (
        isinstance(value, dict)
        and set(value) == {"format", "label", "records", "status"}
        and value.get("format")
        == "expose-developer-presenter-immutable-seal-v2"
        and value.get("label") == label
        and value.get("status") == "SEALED"
        and isinstance(records, list)
        and len(records) == len(expected_identities)
        and len(by_path) == len(expected_identities)
        and set(by_path) == set(expected_identities)
        and all(
            set(record)
            == {
                "device",
                "flags",
                "gid",
                "immutable",
                "inode",
                "kind",
                "mode",
                "nlink",
                "path",
                "uid",
            }
            and record.get("immutable") is True
            and type(record.get("flags")) is int
            and bool(record["flags"] & FS_IMMUTABLE_FL)
            and _immutable_identity_projection(record)
            == dict(expected_identities[path])
            for path, record in by_path.items()
        )
        and len(
            {
                (record.get("device"), record.get("inode"))
                for record in by_path.values()
            }
        )
        == len(by_path)
    )
    require(
        valid,
        "PRESENTER_IMMUTABLE_SEAL_EVIDENCE_INVALID",
        "evidence-validation",
        {"label": label, "exact_immutable_inode_union": True},
        {"seal": value},
    )
    return dict(value)


def validate_presenter_immutable_artifacts(
    artifact_root: Path,
    *,
    controller_stage: Mapping[str, Any],
    stage_preinstall: Mapping[str, Any],
    policy_prepared: Mapping[str, Any],
) -> None:
    """Join immutable lifetime admission, re-attestation, and teardown."""

    controller_records = controller_stage.get("controllers")
    controller_root = controller_stage.get("root_identity")
    stage_records = stage_preinstall.get("records")
    policy_paths = policy_prepared.get("paths")
    require(
        isinstance(controller_records, dict)
        and isinstance(controller_root, dict)
        and isinstance(stage_records, list)
        and isinstance(policy_paths, dict),
        "PRESENTER_IMMUTABLE_CONTEXT_INVALID",
        "evidence-validation",
        {"identity_sources": True},
        {
            "controller_records": type(controller_records).__name__,
            "stage_records": type(stage_records).__name__,
            "policy_paths": type(policy_paths).__name__,
        },
    )
    assert isinstance(controller_records, dict)
    assert isinstance(controller_root, dict)
    assert isinstance(stage_records, list)
    assert isinstance(policy_paths, dict)
    controller_expected: dict[str, dict[str, Any]] = {}
    for record in controller_records.values():
        staged = record.get("staged") if isinstance(record, dict) else None
        require(
            isinstance(staged, dict),
            "PRESENTER_IMMUTABLE_CONTEXT_INVALID",
            "evidence-validation",
            {"staged_controller_identity": True},
            {"record": record},
        )
        assert isinstance(staged, dict)
        projection = dict(staged)
        projection.pop("sha256", None)
        projection.pop("size", None)
        projection["kind"] = "regular"
        controller_expected[str(staged["path"])] = projection
    controller_expected[str(controller_root["path"])] = dict(
        controller_root
    )

    stage_root = str(stage_preinstall["root"])
    package_expected: dict[str, dict[str, Any]] = {}
    for record in stage_records:
        require(
            isinstance(record, dict)
            and isinstance(record.get("filename"), str),
            "PRESENTER_IMMUTABLE_CONTEXT_INVALID",
            "evidence-validation",
            {"stage_record": True},
            {"record": record},
        )
        assert isinstance(record, dict)
        path = str(Path(stage_root) / str(record["filename"]))
        package_expected[path] = {
            "device": record["device"],
            "gid": record["gid"],
            "inode": record["inode"],
            "kind": "regular",
            "mode": record["mode"],
            "nlink": record["nlink"],
            "path": path,
            "uid": record["uid"],
        }
    package_expected[stage_root] = {
        "device": stage_preinstall["root_device"],
        "gid": stage_preinstall["root_gid"],
        "inode": stage_preinstall["root_inode"],
        "kind": "directory",
        "mode": int(str(stage_preinstall["root_mode"]), 8),
        "nlink": stage_preinstall["root_nlink"],
        "path": stage_root,
        "uid": stage_preinstall["root_uid"],
    }
    sealed_policy_labels = {
        "bootstrap",
        "cache_root",
        "config",
        "config_parts",
        "lists",
        "netrc",
        "netrc_parts",
        "policy_root",
        "preferences",
        "preferences_parts",
        "source_parts",
        "sources",
    }
    require(
        sealed_policy_labels <= set(policy_paths),
        "PRESENTER_IMMUTABLE_CONTEXT_INVALID",
        "evidence-validation",
        {"sealed_policy_labels": sorted(sealed_policy_labels)},
        {"policy_labels": sorted(policy_paths)},
    )
    for name in sealed_policy_labels:
        identity = policy_paths[name]
        require(
            isinstance(identity, dict)
            and isinstance(identity.get("path"), str),
            "PRESENTER_IMMUTABLE_CONTEXT_INVALID",
            "evidence-validation",
            {"policy_identity": name},
            {"identity": identity},
        )
        assert isinstance(identity, dict)
        projection = {
            key: identity[key]
            for key in (
                "device",
                "gid",
                "inode",
                "kind",
                "mode",
                "nlink",
                "path",
                "uid",
            )
        }
        package_expected[str(identity["path"])] = projection

    controller_seal = validate_presenter_seal_evidence(
        read_canonical_receipt_artifact(
            artifact_root, "presenter-controller-seal.v2.json"
        ),
        label="presenter-controllers",
        expected_identities=controller_expected,
    )
    package_seal = validate_presenter_seal_evidence(
        read_canonical_receipt_artifact(
            artifact_root, "presenter-package-seal.v2.json"
        ),
        label="presenter-packages-and-policy",
        expected_identities=package_expected,
    )
    seals = [controller_seal, package_seal]
    for name, phase in (
        (
            "presenter-immutable-preinstall.v2.json",
            "post-simulation-preinstall",
        ),
        ("presenter-immutable-postinstall.v2.json", "post-install"),
    ):
        reattested = read_canonical_receipt_artifact(
            artifact_root, name
        )
        require(
            reattested
            == {
                "format": "expose-developer-presenter-seal-set-v2",
                "phase": phase,
                "seals": seals,
                "status": "SEALED",
            },
            "PRESENTER_IMMUTABLE_REATTEST_INVALID",
            "evidence-validation",
            {"phase": phase, "same_seals": True},
            {"reattestation": reattested},
        )

    unseal = read_canonical_receipt_artifact(
        artifact_root, "presenter-immutable-unseal.v2.json"
    )
    unsealed_records = (
        unseal.get("records") if isinstance(unseal, dict) else None
    )
    expected_order = [
        *reversed(package_seal["records"]),
        *reversed(controller_seal["records"]),
    ]
    valid_unseal = (
        isinstance(unseal, dict)
        and set(unseal) == {"format", "records", "status"}
        and unseal.get("format")
        == "expose-developer-presenter-immutable-unseal-v2"
        and unseal.get("status") == "UNSEALED"
        and isinstance(unsealed_records, list)
        and len(unsealed_records) == len(expected_order)
    )
    if valid_unseal:
        assert isinstance(unsealed_records, list)
        for observed, sealed in zip(unsealed_records, expected_order):
            if not (
                isinstance(observed, dict)
                and set(observed) == set(sealed)
                and _immutable_identity_projection(observed)
                == _immutable_identity_projection(sealed)
                and observed.get("immutable") is False
                and observed.get("flags")
                == (sealed.get("flags") & ~FS_IMMUTABLE_FL)
            ):
                valid_unseal = False
                break
    require(
        valid_unseal,
        "PRESENTER_IMMUTABLE_UNSEAL_INVALID",
        "evidence-validation",
        {"exact_inode_union_unsealed": True},
        {"unseal": unseal},
    )


def _cache_artifact_without_state(
    value: Mapping[str, Any],
) -> dict[str, Any]:
    return {key: item for key, item in value.items() if key != "state"}


def _apt_cache_immutable_projection(
    value: Mapping[str, Any],
) -> dict[str, Any]:
    """Project package bytes/inodes, excluding APT's permitted lock file."""

    return {
        key: value.get(key)
        for key in (
            "archive_identity",
            "archives",
            "entry_count",
            "format",
            "payload_bytes",
            "records",
            "stage_root",
        )
    }


def validate_success_apt_cache_artifact(
    value: Mapping[str, Any],
    *,
    stage: Mapping[str, Any],
    entries: Sequence[PresenterEntry],
    archive_path: Path,
    state: str,
) -> dict[str, Any]:
    stage_records = stage.get("records")
    stage_by_name = (
        {
            item.get("filename"): item
            for item in stage_records
            if isinstance(item, dict)
        }
        if isinstance(stage_records, list)
        else {}
    )
    records = value.get("records")
    by_name = (
        {
            item.get("filename"): item
            for item in records
            if isinstance(item, dict)
        }
        if isinstance(records, list)
        else {}
    )
    archive_identity = value.get("archive_identity")
    auxiliary = value.get("auxiliary_records")
    auxiliary_by_name = (
        {
            item.get("name"): item
            for item in auxiliary
            if isinstance(item, dict)
        }
        if isinstance(auxiliary, list)
        else {}
    )
    expected_auxiliary = (
        ["lock", "partial"] if state == "post-install" else ["partial"]
    )
    partial = auxiliary_by_name.get("partial")
    lock = auxiliary_by_name.get("lock")
    entry_by_name = {entry.filename: entry for entry in entries}
    valid = (
        set(value)
        == {
            "archive_identity",
            "archives",
            "auxiliary_entries",
            "auxiliary_records",
            "entry_count",
            "format",
            "payload_bytes",
            "records",
            "stage_root",
            "state",
        }
        and value.get("format")
        == "expose-developer-presenter-apt-cache-v1"
        and value.get("state") == state
        and value.get("entry_count") == PRESENTER_ENTRY_COUNT
        and value.get("payload_bytes") == PRESENTER_PAYLOAD_BYTES
        and value.get("stage_root") == stage.get("root")
        and value.get("archives") == str(archive_path)
        and isinstance(archive_identity, dict)
        and set(archive_identity)
        == {"device", "gid", "inode", "mode", "path", "uid"}
        and archive_identity.get("path") == str(archive_path)
        and archive_identity.get("uid") == 0
        and archive_identity.get("gid") == 0
        and archive_identity.get("mode") == 0o700
        and _positive_integer(archive_identity.get("device"))
        and _positive_integer(archive_identity.get("inode"))
        and isinstance(records, list)
        and len(records) == PRESENTER_ENTRY_COUNT
        and len(by_name) == PRESENTER_ENTRY_COUNT
        and set(by_name) == set(entry_by_name) == set(stage_by_name)
        and all(
            set(record)
            == {
                "device",
                "filename",
                "gid",
                "inode",
                "mode",
                "nlink",
                "sha256",
                "size",
                "uid",
            }
            and record.get("uid") == 0
            and record.get("gid") == 0
            and record.get("mode") == 0o444
            and record.get("nlink") == 2
            and record.get("device") == archive_identity.get("device")
            and record.get("device") == stage_by_name[name].get("device")
            and record.get("inode") == stage_by_name[name].get("inode")
            and record.get("sha256") == entry_by_name[name].sha256
            and record.get("size") == entry_by_name[name].size
            for name, record in by_name.items()
        )
        and value.get("auxiliary_entries") == expected_auxiliary
        and isinstance(auxiliary, list)
        and len(auxiliary) == len(expected_auxiliary)
        and set(auxiliary_by_name) == set(expected_auxiliary)
        and isinstance(partial, dict)
        and set(partial)
        == {
            "device",
            "entries",
            "gid",
            "inode",
            "kind",
            "mode",
            "name",
            "uid",
        }
        and partial.get("kind") == "directory"
        and partial.get("entries") == []
        and partial.get("uid") == 0
        and partial.get("gid") == 0
        and partial.get("mode") == 0o700
        and partial.get("device") == archive_identity.get("device")
        and _positive_integer(partial.get("device"))
        and _positive_integer(partial.get("inode"))
        and (
            state != "post-install"
            or (
                isinstance(lock, dict)
                and set(lock)
                == {
                    "device",
                    "gid",
                    "inode",
                    "kind",
                    "mode",
                    "name",
                    "nlink",
                    "sha256",
                    "size",
                    "uid",
                }
                and lock.get("kind") == "regular"
                and lock.get("uid") == 0
                and lock.get("gid") == 0
                and lock.get("mode") == 0o640
                and lock.get("nlink") == 1
                and lock.get("device") == archive_identity.get("device")
                and lock.get("size") == 0
                and lock.get("sha256") == sha256_bytes(b"")
                and _positive_integer(lock.get("device"))
                and _positive_integer(lock.get("inode"))
            )
        )
    )
    require(
        valid,
        "SUCCESS_PRESENTER_APT_CACHE_INVALID",
        "evidence-validation",
        {
            "exact_same_inode_cache": PRESENTER_ENTRY_COUNT,
            "state": state,
        },
        {"cache": value},
    )
    return dict(value)


def validate_success_apt_policy_artifact(
    value: Mapping[str, Any],
    *,
    policy: AptPolicyPaths,
    state: str,
) -> dict[str, Any]:
    cache_root = policy.archives.parent
    policy_root = policy.bootstrap.parent
    path_expectations: dict[str, tuple[Path, str, int, Any]] = {
        "bootstrap": (
            policy.bootstrap,
            "regular",
            0o400,
            apt_policy_bootstrap_bytes(policy),
        ),
        "cache_root": (
            cache_root,
            "directory",
            0o700,
            ["archives", "lists", "log", "policy"],
        ),
        "config": (policy.config, "regular", 0o400, b""),
        "config_parts": (
            policy.config_parts,
            "directory",
            0o500,
            [],
        ),
        "lists": (
            policy.lists,
            "directory",
            0o700,
            ["auxfiles", "partial"],
        ),
        "lists_auxfiles": (
            policy.lists / "auxfiles",
            "directory",
            0o755,
            [],
        ),
        "lists_partial": (
            policy.lists / "partial",
            "directory",
            0o700,
            [],
        ),
        "log": (policy.log, "directory", 0o700, None),
        "netrc": (policy.netrc, "regular", 0o400, b""),
        "netrc_parts": (
            policy.netrc_parts,
            "directory",
            0o500,
            [],
        ),
        "policy_root": (
            policy_root,
            "directory",
            0o700,
            [
                "apt.conf",
                "apt.conf.d",
                "auth.conf",
                "auth.conf.d",
                "bootstrap.conf",
                "preferences",
                "preferences.d",
                "sources.list",
                "sources.list.d",
            ],
        ),
        "preferences": (
            policy.preferences,
            "regular",
            0o400,
            b"",
        ),
        "preferences_parts": (
            policy.preferences_parts,
            "directory",
            0o500,
            [],
        ),
        "sources": (policy.sources, "regular", 0o400, b""),
        "source_parts": (
            policy.source_parts,
            "directory",
            0o500,
            [],
        ),
    }
    paths = value.get("paths")
    logs = value.get("logs")
    log_names = (
        [item.get("name") for item in logs if isinstance(item, dict)]
        if isinstance(logs, list)
        else []
    )
    valid = (
        set(value)
        == {
            "apt_config_environment",
            "cache_archives",
            "format",
            "logs",
            "paths",
            "state",
        }
        and value.get("apt_config_environment") == str(policy.bootstrap)
        and value.get("cache_archives") == str(policy.archives)
        and value.get("format") == "expose-developer-apt-policy-v2"
        and value.get("state") == state
        and isinstance(paths, dict)
        and set(paths) == set(path_expectations)
        and isinstance(logs, list)
        and len(log_names) == len(set(log_names))
        and set(log_names) <= set(APT_LOG_IDENTITIES)
        and (state != "prepared" or log_names == [])
    )
    if valid:
        assert isinstance(paths, dict)
        for label, (expected_path, kind, mode, content) in (
            path_expectations.items()
        ):
            identity = paths.get(label)
            if not isinstance(identity, dict):
                valid = False
                break
            common = (
                identity.get("device"),
                identity.get("inode"),
                identity.get("uid"),
                identity.get("gid"),
                identity.get("mode"),
                identity.get("path"),
                identity.get("kind"),
            )
            if not (
                _positive_integer(common[0])
                and _positive_integer(common[1])
                and common[2:] == (
                    0,
                    0,
                    mode,
                    str(expected_path),
                    kind,
                )
            ):
                valid = False
                break
            if kind == "regular":
                assert isinstance(content, bytes)
                if not (
                    set(identity)
                    == {
                        "device",
                        "gid",
                        "inode",
                        "kind",
                        "mode",
                        "nlink",
                        "path",
                        "sha256",
                        "size",
                        "uid",
                    }
                    and identity.get("size") == len(content)
                    and identity.get("sha256") == sha256_bytes(content)
                    and identity.get("nlink") == 1
                ):
                    valid = False
                    break
            else:
                expected_entries = (
                    sorted(log_names) if label == "log" else content
                )
                if not (
                    set(identity)
                    == {
                        "device",
                        "entries",
                        "gid",
                        "inode",
                        "kind",
                        "mode",
                        "nlink",
                        "path",
                        "uid",
                    }
                    and identity.get("entries")
                    == sorted(expected_entries)
                    and _positive_integer(identity.get("nlink"))
                ):
                    valid = False
                    break
    if valid:
        assert isinstance(paths, dict)
        path_identities = [
            (item.get("device"), item.get("inode"))
            for item in paths.values()
            if isinstance(item, dict)
        ]
        valid = (
            len(path_identities) == len(path_expectations)
            and len(set(path_identities)) == len(path_identities)
            and len({device for device, _ in path_identities}) == 1
        )
    if valid:
        assert isinstance(logs, list)
        for record in logs:
            if not isinstance(record, dict):
                valid = False
                break
            name = record.get("name")
            if not (
                set(record)
                == {
                    "device",
                    "gid",
                    "inode",
                    "mode",
                    "name",
                    "nlink",
                    "path",
                    "sha256",
                    "size",
                    "uid",
                }
                and isinstance(name, str)
                and record.get("path") == str(policy.log / name)
                and record.get("uid") == 0
                and name in APT_LOG_IDENTITIES
                and record.get("gid")
                == APT_LOG_IDENTITIES[name][0]
                and record.get("device")
                == paths["log"].get("device")
                and type(record.get("mode")) is int
                and record["mode"] == APT_LOG_IDENTITIES[name][1]
                and record.get("nlink") == 1
                and _positive_integer(record.get("device"))
                and _positive_integer(record.get("inode"))
                and type(record.get("size")) is int
                and 0 <= record["size"] <= MAX_OUTPUT_BYTES
                and re.fullmatch(
                    r"[0-9a-f]{64}", str(record.get("sha256"))
                )
                is not None
            ):
                valid = False
                break
    require(
        valid,
        "SUCCESS_APT_POLICY_INVALID",
        "evidence-validation",
        {"closed_private_policy": True, "state": state},
        {"policy": value},
    )
    return dict(value)


def validate_success_native_presenter_artifacts(
    artifact_root: Path,
    *,
    entries: Sequence[PresenterEntry],
    identities: Sequence[PackageIdentity],
    before_state: Sequence[PackageIdentity],
    report: Mapping[str, Any],
    path_inventory: Mapping[str, Any],
) -> None:
    """Reconstruct all R4 physical native-root claims from durable evidence."""

    payload = validate_presenter_native_payload_authority(
        read_canonical_receipt_artifact(
            artifact_root, "presenter-native-payload-authority.v1.json"
        ),
        entries,
    )
    generated_controls = validate_reviewed_generated_control_members(
        read_canonical_receipt_artifact(
            artifact_root,
            "presenter-generated-control-authority.v1.json",
        ),
        entries,
    )
    require(
        payload == report.get("native_payload_authority")
        and generated_controls == report.get("generated_control_members"),
        "SUCCESS_PRESENTER_DERIVED_AUTHORITY_JOIN_INVALID",
        "evidence-validation",
        {"standalone_equals_control_report": True},
        {
            "payload_join":
                payload == report.get("native_payload_authority"),
            "control_join":
                generated_controls
                == report.get("generated_control_members"),
        },
    )
    generated_policy = validate_generated_native_output_policy(
        read_canonical_receipt_artifact(
            artifact_root,
            "presenter-generated-output-policy.v1.json",
        )
    )
    validate_preexisting_generated_output_authority(
        read_canonical_receipt_artifact(
            artifact_root,
            "presenter-generated-preexisting-authority.v1.json",
        ),
        before_state,
    )
    generated_attestation = (
        validate_generated_native_output_attestation(
            read_canonical_receipt_artifact(
                artifact_root,
                "presenter-generated-output-attestation.v1.json",
            ),
            payload,
            entries,
            identities,
        )
    )
    archive_paths = tuple(payload["archive_paths"])
    inventory_paths = tuple(path_inventory.get("paths", ()))
    generated_paths = tuple(
        sorted(
            rule["output"]["path"]
            for rule in generated_policy["rules"]
        )
    )
    audit_paths = tuple(
        sorted(set(archive_paths) | set(generated_paths))
    )
    require(
        archive_paths == inventory_paths,
        "SUCCESS_PRESENTER_PATH_AUTHORITY_JOIN_INVALID",
        "evidence-validation",
        {"tar_and_contents_path_unions": "exact"},
        {
            "tar_sha256": sha256_bytes(canonical_bytes(archive_paths)),
            "contents_sha256": sha256_bytes(
                canonical_bytes(inventory_paths)
            ),
        },
    )
    prestate = validate_presenter_path_snapshot_evidence(
        read_canonical_receipt_artifact(
            artifact_root, "presenter-path-prestate.v1.json"
        ),
        expected_paths=audit_paths,
    )
    delta = validate_presenter_path_delta_evidence(
        read_canonical_receipt_artifact(
            artifact_root, "presenter-path-delta.v1.json"
        ),
        before=prestate,
        expected_paths=audit_paths,
    )
    baseline = validate_native_strong_scan_record(
        read_canonical_receipt_artifact(
            artifact_root, "native-prepresenter-baseline.v1.json"
        ),
        expected_phase="pre-presenter",
    )
    companions: list[dict[str, Any]] = []
    for companion_name, immutable_name in (
        SUCCESS_NATIVE_SUPERSET_ARTIFACT_PAIRS
    ):
        immutable = read_canonical_receipt_artifact(
            artifact_root, immutable_name
        )
        companion = validate_native_presenter_superset_evidence(
            read_canonical_receipt_artifact(
                artifact_root, companion_name
            ),
            immutable_union=immutable,
            baseline_record=baseline,
            archive_declared_paths=archive_paths,
            audit_paths=audit_paths,
            path_prestate=prestate,
            path_delta=delta,
            presenter_entries=entries,
            presenter_identities=identities,
            payload_authority=payload,
            generated_attestation=generated_attestation,
        )
        companions.append(companion)
    stable = native_presenter_superset_stable_projection(companions[0])
    require(
        all(
            native_presenter_superset_stable_projection(companion)
            == stable
            for companion in companions[1:]
        ),
        "SUCCESS_NATIVE_PRESENTER_PHASE_JOIN_INVALID",
        "evidence-validation",
        {"three_phase_superset_projections": "exact"},
        {
            "projection_sha256s": [
                sha256_bytes(
                    canonical_bytes(
                        native_presenter_superset_stable_projection(
                            companion
                        )
                    )
                )
                for companion in companions
            ],
        },
    )


def validate_success_presenter_install_artifacts(
    receipt: Mapping[str, Any],
    artifact_root: Path,
    controller: Mapping[str, Any],
    *,
    root_control: Path,
    transaction: str,
) -> None:
    """Reconstruct the exact staged-inode/private-cache APT transaction."""

    manifest_raw = verify_identity(
        REPOSITORY_ROOT / PRESENTER_MANIFEST,
        PRESENTER_MANIFEST_SIZE,
        PRESENTER_MANIFEST_SHA256,
        "presenter manifest",
    )
    _, entries = parse_presenter_manifest(manifest_raw)
    entry_by_name = {entry.filename: entry for entry in entries}
    stage = read_canonical_receipt_artifact(
        artifact_root, "presenter-stage.v2.json"
    )
    stage_preinstall = read_canonical_receipt_artifact(
        artifact_root, "presenter-stage-preinstall.v2.json"
    )
    stage_postinstall = read_canonical_receipt_artifact(
        artifact_root, "presenter-stage-postinstall.v2.json"
    )
    control = read_canonical_receipt_artifact(
        artifact_root, "presenter-control.v2.json"
    )
    control_raw = read_canonical_receipt_artifact(
        artifact_root, "presenter-control-process.raw.v2.json"
    )
    prepared_cache = read_canonical_receipt_artifact(
        artifact_root, "presenter-apt-cache.v1.json"
    )
    preinstall_cache = read_canonical_receipt_artifact(
        artifact_root, "presenter-apt-cache-preinstall.v1.json"
    )
    final_cache = read_canonical_receipt_artifact(
        artifact_root, "presenter-apt-cache-poststate.v1.json"
    )
    policy_evidence = read_canonical_receipt_artifact(
        artifact_root, "apt-policy.v2.json"
    )
    policy_preinstall = read_canonical_receipt_artifact(
        artifact_root, "apt-policy-preinstall.v2.json"
    )
    policy_poststate = read_canonical_receipt_artifact(
        artifact_root, "apt-policy-poststate.v2.json"
    )
    environment_evidence = read_canonical_receipt_artifact(
        artifact_root, "presenter-environment.v2.json"
    )
    simulation_raw = read_canonical_receipt_artifact(
        artifact_root, "apt-simulation.raw.v2.json"
    )
    simulation = read_canonical_receipt_artifact(
        artifact_root, "apt-simulation.v2.json"
    )
    installation_attempt = read_canonical_receipt_artifact(
        artifact_root, "apt-install-attempt.v2.json"
    )
    installation_raw = read_canonical_receipt_artifact(
        artifact_root, "apt-install.raw.v2.json"
    )
    installation = read_canonical_receipt_artifact(
        artifact_root, "apt-install.v2.json"
    )
    dpkg_prestate_raw = read_canonical_receipt_artifact(
        artifact_root, "dpkg-prestate.raw.v2.json"
    )
    dpkg_prestate = read_canonical_receipt_artifact(
        artifact_root, "dpkg-prestate.v2.json"
    )
    dpkg_poststate_raw = read_canonical_receipt_artifact(
        artifact_root, "dpkg-poststate.raw.v2.json"
    )
    dpkg_poststate = read_canonical_receipt_artifact(
        artifact_root, "dpkg-poststate.v1.json"
    )
    dpkg_audit_raw = read_canonical_receipt_artifact(
        artifact_root, "dpkg-audit.raw.v2.json"
    )
    presenter_poststate = read_canonical_receipt_artifact(
        artifact_root, "presenter-poststate.v2.json"
    )

    stage = validate_presenter_stage_evidence(
        stage, entries, expected_nlink=1
    )
    stage_preinstall = validate_presenter_stage_evidence(
        stage_preinstall, entries, expected_nlink=2
    )
    stage_postinstall = validate_presenter_stage_evidence(
        stage_postinstall, entries, expected_nlink=2
    )
    stage_root_control = (
        Path(stage["root"]).parent
        if isinstance(stage.get("root"), str)
        else Path("/")
    )
    require(
        stage_root_control == root_control
        and transaction_from_root_control(str(stage_root_control))
        == transaction,
        "SUCCESS_PRESENTER_TRANSACTION_ROOT_INVALID",
        "evidence-validation",
        {
            "root_control": str(root_control),
            "transaction": transaction,
        },
        {
            "stage_root_control": str(stage_root_control),
        },
    )
    controller_stage = read_canonical_receipt_artifact(
        artifact_root, "presenter-controllers.v2.json"
    )
    staged_controller_paths = (
        validate_presenter_controller_stage_evidence(
            controller_stage,
            root_control=root_control,
            controller=controller,
        )
    )
    valid_stage = (
        _stage_artifact_without_nlink(stage_preinstall)
        == _stage_artifact_without_nlink(stage)
        and stage_postinstall == stage_preinstall
    )
    require(
        valid_stage,
        "SUCCESS_PRESENTER_STAGE_INVALID",
        "evidence-validation",
        {
            "exact_manifest_stage": True,
            "preinstall_and_postinstall_same": True,
        },
        {
            "stage": stage,
            "preinstall_same_except_nlink": (
                _stage_artifact_without_nlink(stage_preinstall)
                == _stage_artifact_without_nlink(stage)
            ),
            "postinstall_same": (
                stage_postinstall == stage_preinstall
            ),
        },
    )

    report = validate_presenter_control_report_authority(
        control.get("report") if isinstance(control, dict) else None,
        phase="evidence-validation",
    )
    identity_values = (
        report.get("identities") if isinstance(report, dict) else None
    )
    identities = (
        tuple(
            sorted(
                PackageIdentity(
                    package=item["package"],
                    version=item["version"],
                    architecture=item["architecture"],
                    filename=item["filename"],
                )
                for item in identity_values
                if isinstance(item, dict)
                and set(item)
                == {"architecture", "filename", "package", "version"}
            )
        )
        if isinstance(identity_values, list)
        else ()
    )
    valid_control = (
        isinstance(report, dict)
        and set(report)
        == {
            "declared_path_inventory",
            "format",
            "generated_control_members",
            "helper_environment",
            "identities",
            "native_payload_authority",
            "status",
        }
        and report.get("format")
        == "expose-developer-presenter-control-identities-v3"
        and report.get("status") == "PASS"
        and report.get("helper_environment")
        == {
            "environment": presenter_helper_environment(),
            "helper_path_class": "ambient Ubuntu developer-control",
            **NONCREDIT_FIELDS,
        }
        and len(identities) == PRESENTER_ENTRY_COUNT
        and len({item.filename for item in identities})
        == PRESENTER_ENTRY_COUNT
        and {item.filename for item in identities} == set(entry_by_name)
        and len({item.package for item in identities})
        == PRESENTER_ENTRY_COUNT
        and all(
            PACKAGE_NAME.fullmatch(item.package) is not None
            and PACKAGE_VERSION.fullmatch(item.version) is not None
            and PACKAGE_ARCH.fullmatch(item.architecture) is not None
            and apt_cache_filename(item) == item.filename
            for item in identities
        )
        and (
            validate_presenter_native_payload_authority(
                report.get("native_payload_authority"), entries
            )
            == report.get("native_payload_authority")
        )
        and (
            validate_reviewed_generated_control_members(
                report.get("generated_control_members"), entries
            )
            == report.get("generated_control_members")
        )
    )
    declared_paths = validate_presenter_declared_path_inventory(
        report.get("declared_path_inventory")
        if isinstance(report, dict)
        else None,
        entries,
    )
    path_inventory = read_canonical_receipt_artifact(
        artifact_root, "presenter-path-inventory.v2.json"
    )
    require(
        valid_control
        and path_inventory
        == report.get("declared_path_inventory")
        and tuple(path_inventory.get("paths", ())) == declared_paths,
        "SUCCESS_PRESENTER_CONTROL_INVALID",
        "evidence-validation",
        {"exact_unique_control_identities": PRESENTER_ENTRY_COUNT},
        {"report": report},
    )
    workspace = read_canonical_receipt_artifact(
        artifact_root, "workspace.v1.json"
    )
    workspace_paths = workspace.get("paths")
    control_process = control.get("process")
    control_unit = (
        control_process.get("unit")
        if isinstance(control_process, dict)
        else None
    )
    control_stdout = (
        str(control_process.get("stdout", "")).encode("utf-8")
        if isinstance(control_process, dict)
        else b""
    )
    controller_python = controller.get("python")
    require(
        isinstance(control_process, dict)
        and control_raw == control_process
        and isinstance(control_unit, str)
        and UNIT_PATTERN.fullmatch(control_unit) is not None
        and control_unit.endswith("-deb-control")
        and control_process.get("returncode") == 0
        and control_stdout == canonical_bytes(report)
        and isinstance(workspace_paths, dict)
        and isinstance(workspace_paths.get("workspace"), str)
        and isinstance(controller_python, dict)
        and isinstance(controller_python.get("path"), str)
        and control_unit
        == transaction_unit(transaction, "deb-control"),
        "SUCCESS_PRESENTER_CONTROL_PROCESS_INVALID",
        "evidence-validation",
        {"exact_control_boundary": True},
        {"unit": control_unit},
    )
    assert isinstance(control_process, dict)
    assert isinstance(control_unit, str)
    assert isinstance(workspace_paths, dict)
    assert isinstance(controller_python, dict)
    validate_offline_boundary_evidence(
        control_process,
        unit=control_unit,
        controller_python=controller_python,
        expected_argv=[
            str(controller_python["path"]),
            "-I",
            str(SCRIPT_PATH),
            "_presenter-control-probe",
            "--expose-root",
            str(REPOSITORY_ROOT),
            "--staged-root",
            str(stage["root"]),
            "--dpkg-deb",
            str(staged_controller_paths["dpkg_deb"]),
        ],
        expected_unit_user=BUILD_USER,
        expected_environment={
            "HOME": str(workspace_paths["workspace"]),
            "LANG": "C",
            "LC_ALL": "C",
            "PATH": "",
            "PYTHONDONTWRITEBYTECODE": "1",
            "TZ": "UTC",
        },
        immutable_protection=True,
    )

    archive_identity = prepared_cache.get("archive_identity")
    archive_path = (
        Path(archive_identity["path"])
        if isinstance(archive_identity, dict)
        and isinstance(archive_identity.get("path"), str)
        else Path("/")
    )
    require(
        archive_path == root_control / "apt-cache" / "archives",
        "SUCCESS_PRESENTER_APT_CACHE_PATH_INVALID",
        "evidence-validation",
        {"archive_path": str(root_control / "apt-cache" / "archives")},
        {"archive_path": str(archive_path)},
    )
    prepared_cache = validate_success_apt_cache_artifact(
        prepared_cache,
        stage=stage,
        entries=entries,
        archive_path=archive_path,
        state="prepared",
    )
    preinstall_cache = validate_success_apt_cache_artifact(
        preinstall_cache,
        stage=stage,
        entries=entries,
        archive_path=archive_path,
        state="post-simulation-preinstall",
    )
    final_cache = validate_success_apt_cache_artifact(
        final_cache,
        stage=stage,
        entries=entries,
        archive_path=archive_path,
        state="post-install",
    )
    prepared_cache_projection = _cache_artifact_without_state(
        prepared_cache
    )
    require(
        _cache_artifact_without_state(preinstall_cache)
        == prepared_cache_projection
        and final_cache.get("archive_identity")
        == prepared_cache.get("archive_identity")
        and final_cache.get("records") == prepared_cache.get("records")
        and (
            final_cache.get("auxiliary_records", [None])[-1]
            == prepared_cache.get("auxiliary_records", [None])[-1]
        ),
        "SUCCESS_PRESENTER_APT_CACHE_PHASE_JOIN_INVALID",
        "evidence-validation",
        {
            "prepared_preinstall_identical": True,
            "postinstall_main_records_identical": True,
            "partial_identity_identical": True,
        },
        {
            "prepared_preinstall_identical": (
                _cache_artifact_without_state(preinstall_cache)
                == prepared_cache_projection
            ),
            "postinstall_main_records_identical": (
                final_cache.get("records")
                == prepared_cache.get("records")
            ),
        },
    )

    cache_root = root_control / "apt-cache"
    expected_policy = AptPolicyPaths(
        archives=cache_root / "archives",
        bootstrap=cache_root / "policy" / "bootstrap.conf",
        config=cache_root / "policy" / "apt.conf",
        config_parts=cache_root / "policy" / "apt.conf.d",
        dpkg=staged_controller_paths["dpkg"],
        lists=cache_root / "lists",
        log=cache_root / "log",
        netrc=cache_root / "policy" / "auth.conf",
        netrc_parts=cache_root / "policy" / "auth.conf.d",
        preferences=cache_root / "policy" / "preferences",
        preferences_parts=cache_root / "policy" / "preferences.d",
        sources=cache_root / "policy" / "sources.list",
        source_parts=cache_root / "policy" / "sources.list.d",
    )
    policy_evidence = validate_success_apt_policy_artifact(
        policy_evidence,
        policy=expected_policy,
        state="prepared",
    )
    policy_preinstall = validate_success_apt_policy_artifact(
        policy_preinstall,
        policy=expected_policy,
        state="post-simulation-preinstall",
    )
    policy_poststate = validate_success_apt_policy_artifact(
        policy_poststate,
        policy=expected_policy,
        state="post-install",
    )
    require(
        _apt_policy_immutable_projection(policy_preinstall)
        == _apt_policy_immutable_projection(policy_evidence)
        and _apt_policy_immutable_projection(policy_poststate)
        == _apt_policy_immutable_projection(policy_evidence)
        and policy_evidence.get("logs") == []
        and {
            item.get("name")
            for item in policy_preinstall.get("logs", [])
            if isinstance(item, dict)
        }
        <= {
            item.get("name")
            for item in policy_poststate.get("logs", [])
            if isinstance(item, dict)
        },
        "SUCCESS_APT_POLICY_PHASE_JOIN_INVALID",
        "evidence-validation",
        {
            "immutable_policy_same_all_phases": True,
            "preinstall_logs_retained_postinstall": True,
        },
        {
            "prepared_preinstall": (
                _apt_policy_immutable_projection(policy_preinstall)
                == _apt_policy_immutable_projection(policy_evidence)
            ),
            "prepared_postinstall": (
                _apt_policy_immutable_projection(policy_poststate)
                == _apt_policy_immutable_projection(policy_evidence)
            ),
            "preinstall_logs": policy_preinstall.get("logs"),
            "postinstall_logs": policy_poststate.get("logs"),
        },
    )
    validate_presenter_immutable_artifacts(
        artifact_root,
        controller_stage=controller_stage,
        stage_preinstall=stage_preinstall,
        policy_prepared=policy_evidence,
    )
    package_environment = presenter_package_environment()
    apt_environment = {
        **package_environment,
        "APT_CONFIG": str(expected_policy.bootstrap),
    }
    require(
        environment_evidence
        == {
            "apt_environment": apt_environment,
            "complete_exec_set_observed": False,
            "environment": package_environment,
            "maintainer_script_path_class": "ambient Ubuntu developer-control",
        },
        "SUCCESS_APT_ENVIRONMENT_INVALID",
        "evidence-validation",
        {"effective_apt_config": str(expected_policy.bootstrap)},
        environment_evidence,
    )

    simulation_unit = simulation_raw.get("unit")
    install_unit = installation_raw.get("unit")
    require(
        isinstance(simulation_unit, str)
        and isinstance(install_unit, str)
        and UNIT_PATTERN.fullmatch(simulation_unit) is not None
        and UNIT_PATTERN.fullmatch(install_unit) is not None
        and simulation_unit
        == transaction_unit(transaction, "apt-simulate")
        and install_unit == transaction_unit(transaction, "apt-install"),
        "SUCCESS_APT_UNIT_INVALID",
        "evidence-validation",
        {"canonical_simulation_and_install_units": True},
        {"simulation": simulation_unit, "install": install_unit},
    )
    assert isinstance(simulation_unit, str)
    assert isinstance(install_unit, str)
    expected_simulation_argv = apt_argv(
        staged_controller_paths["apt_get"],
        identities,
        Path(str(stage["root"])),
        expected_policy,
        simulate=True,
    )
    expected_install_argv = apt_argv(
        staged_controller_paths["apt_get"],
        identities,
        Path(str(stage["root"])),
        expected_policy,
        simulate=False,
    )
    require(
        installation_attempt
        == {
            "argv": expected_install_argv,
            "environment_sha256": sha256_bytes(
                canonical_bytes(
                    boundary_command_environment(
                        apt_environment, install_unit
                    )
                )
            ),
            "format": "expose-developer-apt-install-attempt-v2",
            "state": "ARMED_PRE_EXECUTE",
            "unit": install_unit,
        },
        "SUCCESS_APT_INSTALL_ATTEMPT_INVALID",
        "evidence-validation",
        {"exact_pre_execute_attempt": True},
        {"attempt": installation_attempt},
    )
    validate_offline_boundary_evidence(
        simulation_raw,
        unit=simulation_unit,
        controller_python=controller_python,
        expected_argv=expected_simulation_argv,
        expected_unit_user="root",
        expected_environment=apt_environment,
        immutable_protection=True,
    )
    validate_offline_boundary_evidence(
        installation_raw,
        unit=install_unit,
        controller_python=controller_python,
        expected_argv=expected_install_argv,
        expected_unit_user="root",
        expected_environment=apt_environment,
        immutable_protection=True,
    )
    simulation_stdout = str(simulation_raw.get("stdout", "")).encode("utf-8")
    parsed_plan = parse_apt_plan(simulation_stdout, identities)
    require(
        simulation.get("process") == simulation_raw
        and simulation.get("planned_count") == PRESENTER_ENTRY_COUNT
        and simulation.get("not_upgraded") == parsed_plan.not_upgraded
        and installation == installation_raw,
        "SUCCESS_APT_PROCESS_JOIN_INVALID",
        "evidence-validation",
        {"simulation_install_process_join": True},
        {"simulation": simulation, "installation": installation},
    )
    pre_unit = dpkg_prestate_raw.get("unit")
    post_unit = dpkg_poststate_raw.get("unit")
    audit_unit = dpkg_audit_raw.get("unit")
    require(
        isinstance(pre_unit, str)
        and pre_unit == transaction_unit(transaction, "dpkg-before")
        and UNIT_PATTERN.fullmatch(pre_unit) is not None
        and isinstance(post_unit, str)
        and post_unit == transaction_unit(transaction, "dpkg-after")
        and UNIT_PATTERN.fullmatch(post_unit) is not None
        and isinstance(audit_unit, str)
        and audit_unit == transaction_unit(transaction, "dpkg-audit")
        and UNIT_PATTERN.fullmatch(audit_unit) is not None,
        "SUCCESS_DPKG_PROCESS_ROLE_INVALID",
        "evidence-validation",
        {"canonical_dpkg_roles": True},
        {
            "audit": audit_unit,
            "poststate": post_unit,
            "prestate": pre_unit,
        },
    )
    assert isinstance(pre_unit, str)
    assert isinstance(post_unit, str)
    assert isinstance(audit_unit, str)
    for process, unit, expected_argv in (
        (
            dpkg_prestate_raw,
            pre_unit,
            dpkg_query_argv(staged_controller_paths["dpkg_query"]),
        ),
        (
            dpkg_poststate_raw,
            post_unit,
            dpkg_query_argv(staged_controller_paths["dpkg_query"]),
        ),
        (
            dpkg_audit_raw,
            audit_unit,
            [str(staged_controller_paths["dpkg"]), "--audit"],
        ),
    ):
        validate_offline_boundary_evidence(
            process,
            unit=unit,
            controller_python=controller_python,
            expected_argv=expected_argv,
            expected_unit_user="root",
            expected_environment=package_environment,
            immutable_protection=True,
        )
    before_state = parse_dpkg_state(
        str(dpkg_prestate_raw.get("stdout", "")).encode("utf-8")
    )
    after_state = parse_dpkg_state(
        str(dpkg_poststate_raw.get("stdout", "")).encode("utf-8")
    )
    expected_installed = [
        {
            "architecture": item.architecture,
            "package": item.package,
            "version": item.version,
        }
        for item in after_state
    ]
    exact_poststate = require_presenter_poststate(
        before_state,
        after_state,
        identities,
    )
    require(
        dpkg_prestate
        == {
            "installed_count": len(before_state),
            "process": dpkg_prestate_raw,
        }
        and dpkg_poststate
        == {
            "installed": expected_installed,
            "installed_count": len(after_state),
        }
        and dpkg_audit_raw.get("returncode") == 0
        and dpkg_audit_raw.get("stdout") == ""
        and presenter_poststate.get("dpkg_audit") == dpkg_audit_raw
        and presenter_poststate.get("dpkg_poststate")
        == dpkg_poststate_raw
        and exact_poststate.get("installed_count")
        == PRESENTER_ENTRY_COUNT,
        "SUCCESS_DPKG_ARTIFACT_JOIN_INVALID",
        "evidence-validation",
        {"prestate_poststate_audit_join": True},
        {
            "audit_join": (
                presenter_poststate.get("dpkg_audit")
                == dpkg_audit_raw
            ),
            "poststate_join": (
                presenter_poststate.get("dpkg_poststate")
                == dpkg_poststate_raw
            ),
        },
    )
    expected_receipt_presenter = receipt.get("presenter")
    require(
        isinstance(expected_receipt_presenter, dict)
        and expected_receipt_presenter.get("poststate")
        == exact_poststate
        and expected_receipt_presenter.get("installed_count")
        == PRESENTER_ENTRY_COUNT
        and expected_receipt_presenter.get("stage")
        == stage_postinstall
        and presenter_poststate
        == {
            **expected_receipt_presenter,
            "dpkg_audit": dpkg_audit_raw,
            "dpkg_poststate": dpkg_poststate_raw,
        },
        "SUCCESS_PRESENTER_POSTSTATE_JOIN_INVALID",
        "evidence-validation",
        {
            "after_equals_before_union_exact_presenter": True,
            "receipt_stage_poststate_join": True,
        },
        {"poststate": presenter_poststate},
    )
    validate_success_native_presenter_artifacts(
        artifact_root,
        entries=entries,
        identities=identities,
        before_state=before_state,
        report=report,
        path_inventory=path_inventory,
    )


def validate_session_b_receipt_artifacts(
    receipt: Mapping[str, Any],
    artifact_root: Path,
    *,
    expected_expose_commit: str,
) -> None:
    """Revalidate Session B from its terminal, live, and presenter artifacts."""

    # @ref LLP 0147#evidence-packet — success is reconstructed from canonical
    # artifacts and cross-joins, never blessed by receipt-local PASS fields.

    session_b = receipt["session_b"]
    binary = receipt["binary"]
    binary_artifact = read_canonical_receipt_artifact(
        artifact_root, "binary.v1.json"
    )
    controller = read_canonical_receipt_artifact(
        artifact_root, "controller-identities.v1.json"
    )
    controller_python = (
        controller.get("python")
        if isinstance(controller, dict)
        else None
    )
    root_control_identity_artifact = read_canonical_receipt_artifact(
        artifact_root, "root-control-namespace.v1.json"
    )
    root_control, transaction = validate_root_control_namespace_evidence(
        root_control_identity_artifact
    )
    workspace_success = read_canonical_receipt_artifact(
        artifact_root, "workspace.v1.json"
    )
    workspace_success_paths = workspace_success.get("paths")
    require(
        isinstance(workspace_success_paths, dict)
        and isinstance(workspace_success_paths.get("workspace"), str),
        "SUCCESS_WORKSPACE_PATH_INVALID",
        "evidence-validation",
        {"workspace_path": True},
        {"workspace": workspace_success_paths},
    )
    assert isinstance(workspace_success_paths, dict)
    workspace_home = str(workspace_success_paths["workspace"])
    validate_success_build_process_artifacts(
        artifact_root,
        controller,
        expected_expose_commit=expected_expose_commit,
        transaction=transaction,
    )
    validate_success_cargo_metadata_artifact(
        artifact_root,
        controller_python,
        transaction=transaction,
    )
    validate_success_self_check_artifacts(
        receipt,
        artifact_root,
        controller_python,
        expected_expose_commit=expected_expose_commit,
        transaction=transaction,
    )
    validate_success_presenter_install_artifacts(
        receipt,
        artifact_root,
        controller,
        root_control=root_control,
        transaction=transaction,
    )
    require(
        binary_artifact == binary,
        "SUCCESS_BINARY_ARTIFACT_INVALID",
        "evidence-validation",
        {"binary_artifact_equals_receipt": True},
        {"joined": binary_artifact == binary},
    )
    session_a = receipt["session_a"]
    session_a_report = read_canonical_receipt_artifact(
        artifact_root, "session-a-report.v1.json"
    )
    session_a_session = session_a_report.get("session")
    session_a_host = (
        session_a_session.get("host_process")
        if isinstance(session_a_session, dict)
        else None
    )
    require(
        session_a_report == session_a.get("report")
        and session_a.get("report_sha256")
        == sha256_bytes(canonical_bytes(session_a_report))
        and isinstance(session_a_host, dict)
        and isinstance(session_a_host.get("transient_unit"), str)
        and UNIT_PATTERN.fullmatch(session_a_host["transient_unit"])
        is not None
        and session_a_host["transient_unit"]
        == transaction_unit(transaction, "session-a"),
        "SUCCESS_SESSION_A_REPORT_ARTIFACT_INVALID",
        "evidence-validation",
        {"report_hash_unit_join": True},
        {"joined": session_a_report == session_a.get("report")},
    )
    session_a_unit = session_a_host["transient_unit"]
    validate_session_a(
        canonical_bytes(session_a_report), binary, session_a_unit
    )
    require(
        all(
            session_a_session[f"{role}_process"].get("cgroup_path")
            == f"/system.slice/{session_a_unit}.service"
            for role in ("host", "worker")
        ),
        "SUCCESS_SESSION_A_CGROUP_JOIN_INVALID",
        "evidence-validation",
        {
            "unit": session_a_unit,
            "control_group": f"/system.slice/{session_a_unit}.service",
        },
        {"session": session_a_session},
    )
    session_a_process = read_canonical_receipt_artifact(
        artifact_root, "session-a-process.v2.json"
    )
    session_a_stdout = str(session_a_process.get("stdout", ""))
    session_a_stderr = str(session_a_process.get("stderr", ""))
    session_a_process_teardown = (
        session_a_process.get("unit_properties", {}).get("teardown")
        if isinstance(session_a_process.get("unit_properties"), dict)
        else None
    )
    require(
        session_a_process.get("returncode") == 0
        and session_a_process.get("unit") == session_a_unit
        and boundary_receipt_v1_projection(
            session_a_process.get("boundary", {})
        )
        == receipt["offline_boundary"].get("session_a")
        and parse_json(
            session_a_stdout.encode("utf-8"),
            "receipt Session A process stdout",
        )
        == session_a_report
        and session_a_process.get("stdout_sha256")
        == sha256_bytes(session_a_stdout.encode("utf-8"))
        and session_a_process.get("stderr_sha256")
        == sha256_bytes(session_a_stderr.encode("utf-8"))
        and isinstance(session_a_process_teardown, dict)
        and session_a_process_teardown.get("status") == "PASS",
        "SUCCESS_SESSION_A_PROCESS_ARTIFACT_INVALID",
        "evidence-validation",
        {"process_report_boundary_teardown_join": True},
        {"unit": session_a_process.get("unit")},
    )
    validate_offline_boundary_evidence(
        session_a_process,
        unit=session_a_unit,
        controller_python=controller_python,
        expected_argv=fixed_integration_argv(
            Path(binary["path"]), "automated"
        ),
        expected_unit_user=BUILD_USER,
        expected_environment={
            "HOME": workspace_home,
            "LANG": "C",
            "LC_ALL": "C",
            "PATH": "",
            "TZ": "UTC",
        },
    )
    terminal = read_canonical_receipt_artifact(
        artifact_root, "session-b-terminal.v1.json"
    )
    require(
        terminal == session_b.get("report")
        and session_b.get("report_sha256")
        == sha256_bytes(canonical_bytes(terminal)),
        "SUCCESS_SESSION_B_TERMINAL_ARTIFACT_INVALID",
        "evidence-validation",
        {"receipt_terminal_join": True},
        {"joined": terminal == session_b.get("report")},
    )
    session = terminal.get("session")
    host_process = (
        session.get("host_process") if isinstance(session, dict) else None
    )
    require(
        isinstance(host_process, dict)
        and isinstance(host_process.get("transient_unit"), str)
        and UNIT_PATTERN.fullmatch(host_process["transient_unit"])
        is not None
        and host_process["transient_unit"]
        == transaction_unit(transaction, "session-b"),
        "SUCCESS_SESSION_B_UNIT_INVALID",
        "evidence-validation",
        {"terminal_unit": "canonical"},
        {"host_process": host_process},
    )
    unit = host_process["transient_unit"]
    nonce = session.get("run_nonce")
    title = receipt["x11"].get("title")
    require(
        isinstance(nonce, str)
        and isinstance(title, str)
        and bool(title)
        and unit != session_a_unit,
        "SUCCESS_SESSION_B_IDENTITY_INVALID",
        "evidence-validation",
        {"nonce_and_title": True},
        {"nonce": nonce, "title": title},
    )
    validate_session_b(
        canonical_bytes(terminal), binary, unit, nonce
    )
    require(
        all(
            session[f"{role}_process"].get("cgroup_path")
            == f"/system.slice/{unit}.service"
            for role in ("host", "worker")
        ),
        "SUCCESS_SESSION_B_CGROUP_JOIN_INVALID",
        "evidence-validation",
        {
            "unit": unit,
            "control_group": f"/system.slice/{unit}.service",
        },
        {"session": session},
    )
    initial = read_canonical_receipt_artifact(
        artifact_root, "session-b-initial-checkpoint.v1.json"
    )
    updated = read_canonical_receipt_artifact(
        artifact_root, "session-b-updated-checkpoint.v1.json"
    )
    validate_window_checkpoint(
        initial,
        checkpoint="initial-count-0-visible",
        run_nonce=nonce,
        title=title,
        binary=binary,
        unit=unit,
    )
    validate_window_checkpoint(
        updated,
        checkpoint="updated-count-1-visible",
        run_nonce=nonce,
        title=title,
        binary=binary,
        unit=unit,
    )
    validate_session_b_checkpoint_join(initial, updated, terminal)
    checkpoint_authority = read_canonical_receipt_artifact(
        artifact_root, "session-b-checkpoint-authority.v1.json"
    )
    validate_checkpoint_authority_record(
        checkpoint_authority,
        initial,
        updated,
        expected_expose_commit=expected_expose_commit,
        run_nonce=nonce,
        unit=unit,
        terminal_authority=receipt.get("authority"),
    )
    captures = read_canonical_receipt_artifact(
        artifact_root, "window-captures.v1.json"
    )
    for label, checkpoint in (
        ("initial", initial),
        ("updated", updated),
    ):
        capture = captures.get(label)
        image_name = f"{label}-window.png"
        image_raw = read_regular(
            artifact_root / image_name,
            MAX_OUTPUT_BYTES,
            f"receipt {label} window capture",
        )
        require(
            isinstance(capture, dict)
            and image_raw.startswith(b"\x89PNG\r\n\x1a\n")
            and capture.get("sha256") == sha256_bytes(image_raw)
            and capture.get("frame_sha256")
            == checkpoint.get("frame_sha256")
            and capture.get("projection_sha256")
            == sha256_bytes(canonical_bytes(checkpoint.get("projection")))
            and capture.get("window_id")
            == receipt["x11"].get("window_id"),
            "SUCCESS_SESSION_B_CAPTURE_JOIN_INVALID",
            "evidence-validation",
            {"label": label, "checkpoint_png_window_join": True},
            {"label": label, "capture": capture},
        )

    tools = read_canonical_receipt_artifact(
        artifact_root, "presenter-tool-identities.v1.json"
    )
    process = read_canonical_receipt_artifact(
        artifact_root, "session-b-process.v2.json"
    )
    process_lines = parse_live_json_lines(
        str(process.get("stdout", "")).encode("utf-8"),
        "receipt Session B process stdout",
    )
    xauthority_proof = read_canonical_receipt_artifact(
        artifact_root, "xauthority-proof.v1.json"
    )
    authority_lines = [
        item
        for item in process_lines
        if item.get("format") == "expose-developer-xauthority-proof-v1"
    ]
    terminal_lines = [
        item for item in process_lines if item.get("format") == FORMAT_RECEIPT
    ]
    initial_lines = [
        item
        for item in process_lines
        if item.get("format")
        == "exact-developer-pixel-proof-checkpoint-v1"
        and item.get("checkpoint") == "initial-count-0-visible"
    ]
    updated_lines = [
        item
        for item in process_lines
        if item.get("format")
        == "exact-developer-pixel-proof-checkpoint-v1"
        and item.get("checkpoint") == "updated-count-1-visible"
    ]
    process_teardown = (
        process.get("unit_properties", {}).get("teardown")
        if isinstance(process.get("unit_properties"), dict)
        else None
    )
    require(
        process.get("returncode") == 0
        and process.get("unit") == unit
        and boundary_receipt_v1_projection(
            process.get("boundary", {})
        )
        == receipt["offline_boundary"].get("session_b")
        and terminal_lines == [terminal]
        and initial_lines == [initial]
        and updated_lines == [updated]
        and authority_lines == [xauthority_proof]
        and validate_xauthority_proof(xauthority_proof)
        == xauthority_proof
        and isinstance(process_teardown, dict)
        and process_teardown.get("status") == "PASS"
        and process.get("stdout_sha256")
        == sha256_bytes(str(process.get("stdout", "")).encode("utf-8"))
        and process.get("stderr_sha256")
        == sha256_bytes(str(process.get("stderr", "")).encode("utf-8")),
        "SUCCESS_SESSION_B_PROCESS_ARTIFACT_INVALID",
        "evidence-validation",
        {"process_terminal_boundary_teardown_join": True},
        {
            "unit": process.get("unit"),
            "terminal_count": len(terminal_lines),
            "initial_count": len(initial_lines),
            "updated_count": len(updated_lines),
        },
    )
    require(
        isinstance(controller_python, dict)
        and isinstance(controller_python.get("path"), str)
        and isinstance(tools.get("xdpyinfo"), dict)
        and isinstance(tools["xdpyinfo"].get("path"), str),
        "SUCCESS_SESSION_B_CONTROLLER_CONTEXT_INVALID",
        "evidence-validation",
        {"python_and_xdpyinfo": True},
        {
            "controller_python": controller_python,
            "xdpyinfo": tools.get("xdpyinfo"),
        },
    )
    assert isinstance(controller_python, dict)
    validate_offline_boundary_evidence(
        process,
        unit=unit,
        controller_python=controller_python,
        expected_argv=[
            str(controller_python["path"]),
            "-I",
            str(SCRIPT_PATH),
            "_session-b-child",
            "--binary",
            str(binary["path"]),
            "--display",
            str(receipt["x11"]["display"]),
            "--home",
            workspace_home,
            "--run-nonce",
            str(nonce),
            "--xdpyinfo",
            str(tools["xdpyinfo"]["path"]),
            "--xauthority",
            str(root_control / "Xauthority"),
            "--wrong-xauthority",
            str(root_control / "wrong-Xauthority"),
        ],
        expected_unit_user=BUILD_USER,
        expected_environment={
            "DISPLAY": str(receipt["x11"]["display"]),
            "HOME": workspace_home,
            "LANG": "C",
            "LC_ALL": "C",
            "PATH": "",
            "TZ": "UTC",
            "XAUTHORITY": str(root_control / "Xauthority"),
        },
    )

    tool_reattest = read_canonical_receipt_artifact(
        artifact_root, "presenter-tool-reattest.v1.json"
    )
    installed_paths = read_canonical_receipt_artifact(
        artifact_root, "presenter-installed-paths.v1.json"
    )
    listener = read_canonical_receipt_artifact(
        artifact_root, "vnc-listener.v1.json"
    )
    teardown = read_canonical_receipt_artifact(
        artifact_root, "teardown.v1.json"
    )
    workspace_artifact = read_canonical_receipt_artifact(
        artifact_root, "workspace.v1.json"
    )
    mutable_cleanup = read_canonical_receipt_artifact(
        artifact_root, "mutable-root-cleanup.v1.json"
    )
    root_control_cleanup = read_canonical_receipt_artifact(
        artifact_root, "root-control-cleanup.v1.json"
    )
    x11 = receipt["x11"]
    xvnc = x11.get("xvnc")
    xfce = x11.get("xfce")
    xvnc_tool = tools.get("xvnc")
    startxfce4_tool = tools.get("startxfce4")
    xvnc_process = (
        xvnc.get("process") if isinstance(xvnc, dict) else None
    )
    xfce_process = (
        xfce.get("process") if isinstance(xfce, dict) else None
    )
    rfb_port = x11.get("rfb_port")
    listeners = listener.get("listeners")
    loopback = {
        "0100007F",
        "00000000000000000000000001000000",
        "0000000000000000FFFF00000100007F",
    }
    valid_listeners = (
        isinstance(listeners, list)
        and bool(listeners)
        and all(
            isinstance(item, dict)
            and item.get("address") in loopback
            and item.get("port") == rfb_port
            and item.get("table") in {"tcp", "tcp6"}
            and isinstance(item.get("inode"), str)
            and bool(item["inode"])
            and isinstance(item.get("process_descriptors"), list)
            and bool(item["process_descriptors"])
            for item in listeners
        )
    )
    argv = xvnc.get("argv") if isinstance(xvnc, dict) else None
    port_index = (
        argv.index("-rfbport")
        if isinstance(argv, list) and "-rfbport" in argv
        else -1
    )
    unit_teardowns = teardown.get("units")
    installed_records = (
        installed_paths.get("records")
        if isinstance(installed_paths, dict)
        else None
    )
    installed_xvnc = [
        item
        for item in installed_records or []
        if isinstance(item, dict)
        and isinstance(xvnc_tool, dict)
        and item.get("path") == xvnc_tool.get("path")
    ]
    installed_startxfce4 = [
        item
        for item in installed_records or []
        if isinstance(item, dict)
        and isinstance(startxfce4_tool, dict)
        and item.get("path") == startxfce4_tool.get("path")
    ]
    xvnc_unit = xvnc.get("unit") if isinstance(xvnc, dict) else None
    xfce_unit = xfce.get("unit") if isinstance(xfce, dict) else None
    require(
        xvnc_unit == transaction_unit(transaction, "xvnc")
        and xfce_unit == transaction_unit(transaction, "xfce"),
        "SUCCESS_PRESENTER_TRANSACTION_UNIT_INVALID",
        "evidence-validation",
        {
            "xvnc": transaction_unit(transaction, "xvnc"),
            "xfce": transaction_unit(transaction, "xfce"),
        },
        {"xvnc": xvnc_unit, "xfce": xfce_unit},
    )
    expected_presenter_units = {xvnc_unit, xfce_unit}
    presenter_teardown_by_unit = (
        {
            item.get("unit"): item
            for item in unit_teardowns
            if isinstance(item, dict)
        }
        if isinstance(unit_teardowns, list)
        else {}
    )
    surviving_units = teardown.get("surviving_units")
    surviving_unit_by_name = (
        {
            item.get("unit"): item
            for item in surviving_units
            if isinstance(item, dict)
        }
        if isinstance(surviving_units, list)
        else {}
    )
    expected_all_units = {
        session_a_unit,
        unit,
        xvnc_unit,
        xfce_unit,
    }
    unit_sets_exact = (
        all(
            isinstance(name, str)
            and UNIT_PATTERN.fullmatch(name) is not None
            for name in expected_all_units
        )
        and len(expected_all_units) == 4
        and isinstance(unit_teardowns, list)
        and len(unit_teardowns) == 2
        and len(presenter_teardown_by_unit) == 2
        and set(presenter_teardown_by_unit)
        == expected_presenter_units
        and isinstance(surviving_units, list)
        and len(surviving_units) == 4
        and len(surviving_unit_by_name) == 4
        and set(surviving_unit_by_name) == expected_all_units
    )
    require(
        unit_sets_exact,
        "SUCCESS_TEARDOWN_UNIT_SET_INVALID",
        "evidence-validation",
        {
            "offline": sorted([session_a_unit, unit]),
            "presenter": sorted(
                name
                for name in expected_presenter_units
                if isinstance(name, str)
            ),
        },
        {
            "units": (
                [
                    item.get("unit")
                    for item in surviving_units
                    if isinstance(item, dict)
                ]
                if isinstance(surviving_units, list)
                else surviving_units
            )
        },
    )
    for offline_unit, offline_teardown in (
        (session_a_unit, session_a_process_teardown),
        (unit, process_teardown),
    ):
        wrapper = surviving_unit_by_name[offline_unit]
        require(
            isinstance(wrapper, dict)
            and set(wrapper) == {"status", "teardown", "unit"}
            and wrapper.get("status") == "PASS"
            and wrapper.get("teardown") == offline_teardown,
            "SUCCESS_OFFLINE_UNIT_TEARDOWN_JOIN_INVALID",
            "evidence-validation",
            {"unit": offline_unit, "process_artifact_join": True},
            {"proof": wrapper},
        )
        validate_offline_unit_teardown_record(
            wrapper["teardown"], unit=offline_unit
        )
    for presenter_unit in sorted(expected_presenter_units):
        proof = presenter_teardown_by_unit[presenter_unit]
        require(
            surviving_unit_by_name[presenter_unit] == proof,
            "SUCCESS_PRESENTER_UNIT_TEARDOWN_JOIN_INVALID",
            "evidence-validation",
            {"unit": presenter_unit, "teardown_artifact_join": True},
            {
                "unit_record": proof,
                "surviving_unit_record":
                    surviving_unit_by_name[presenter_unit],
            },
        )
        validate_presenter_unit_teardown_record(
            proof, unit=presenter_unit
        )
    require(
        isinstance(xvnc, dict)
        and isinstance(xfce, dict)
        and xvnc.get("control_group")
        == f"/system.slice/{xvnc_unit}.service"
        and xfce.get("control_group")
        == f"/system.slice/{xfce_unit}.service"
        and presenter_teardown_by_unit[xvnc_unit].get("cgroup_path")
        == f"/sys/fs/cgroup{xvnc['control_group']}"
        and presenter_teardown_by_unit[xfce_unit].get("cgroup_path")
        == f"/sys/fs/cgroup{xfce['control_group']}",
        "SUCCESS_PRESENTER_START_TEARDOWN_IDENTITY_INVALID",
        "evidence-validation",
        {"exact_start_control_groups": True},
        {"xvnc": xvnc, "xfce": xfce},
    )
    validate_terminal_process_teardown_records(
        teardown.get("surviving_processes"),
        session_a=session_a_session,
        session_b=session,
    )
    workspace_identities = workspace_artifact.get("identities")
    workspace_paths = workspace_artifact.get("paths")
    cleanup_roots = mutable_cleanup.get("roots")
    cleanup_identities = (
        [
            item.get("identity")
            for item in cleanup_roots
            if isinstance(item, dict) and item.get("removed") is True
        ]
        if isinstance(cleanup_roots, list)
        else []
    )
    require(
        set(workspace_artifact) == {"identities", "paths"}
        and isinstance(workspace_identities, list)
        and len(workspace_identities) == 3
        and all(
            isinstance(item, dict)
            and set(item)
            == {"device", "gid", "inode", "mode", "path", "uid"}
            for item in workspace_identities
        )
        and len(
            {canonical_bytes(item) for item in workspace_identities}
        )
        == len(workspace_identities)
        and isinstance(workspace_paths, dict)
        and set(workspace_paths)
        == {"cargo_home", "manifest", "target", "vendor", "workspace"}
        and all(
            isinstance(path, str) and Path(path).is_absolute()
            for path in workspace_paths.values()
        )
        and {
            item["path"] for item in workspace_identities
        }
        == {
            workspace_paths["workspace"],
            workspace_paths["cargo_home"],
            workspace_paths["target"],
        }
        and mutable_cleanup.get("status") == "PASS"
        and set(mutable_cleanup) == {"roots", "status"}
        and isinstance(cleanup_roots, list)
        and all(
            isinstance(item, dict)
            and set(item) == {"identity", "removed"}
            and item.get("removed") is True
            and isinstance(item.get("identity"), dict)
            for item in cleanup_roots
        )
        and len(cleanup_roots) == len(workspace_identities)
        and len(cleanup_identities) == len(workspace_identities)
        and sorted(
            canonical_bytes(item) for item in cleanup_identities
        )
        == sorted(
            canonical_bytes(item) for item in workspace_identities
        ),
        "SUCCESS_MUTABLE_ROOT_CLEANUP_JOIN_INVALID",
        "evidence-validation",
        {"workspace_identities_removed_exactly_once": True},
        {
            "workspace_identities": workspace_identities,
            "cleanup_roots": cleanup_roots,
        },
    )
    root_control_path = root_control_identity_artifact.get("path")
    require(
        set(root_control_identity_artifact)
        == {"device", "inode", "mode", "path", "uid"}
        and _positive_integer(
            root_control_identity_artifact.get("device")
        )
        and _positive_integer(
            root_control_identity_artifact.get("inode")
        )
        and type(root_control_identity_artifact.get("mode")) is int
        and root_control_identity_artifact.get("mode") == 0o711
        and type(root_control_identity_artifact.get("uid")) is int
        and root_control_identity_artifact.get("uid") == 0
        and isinstance(root_control_path, str)
        and ROOT_CONTROL_PATH_PATTERN.fullmatch(root_control_path) is not None
        and set(root_control_cleanup)
        == {"identity", "path", "removed"}
        and root_control_cleanup.get("identity")
        == root_control_identity_artifact
        and root_control_cleanup.get("path")
        == root_control_path
        and root_control_cleanup.get("removed") is True,
        "SUCCESS_ROOT_CONTROL_CLEANUP_JOIN_INVALID",
        "evidence-validation",
        {"creation_identity_removed": True},
        {
            "creation": root_control_identity_artifact,
            "cleanup": root_control_cleanup,
        },
    )
    require(
        teardown == receipt["teardown"]
        and isinstance(xvnc, dict)
        and set(xvnc)
        == {
            "argv",
            "control_group",
            "main_pid",
            "process",
            "status",
            "unit",
        }
        and xvnc.get("status") == "active"
        and _positive_integer(xvnc.get("main_pid"))
        and isinstance(xfce, dict)
        and set(xfce)
        == {
            "argv",
            "control_group",
            "main_pid",
            "process",
            "status",
            "unit",
        }
        and xfce.get("status") == "active"
        and _positive_integer(xfce.get("main_pid"))
        and isinstance(xvnc_tool, dict)
        and set(xvnc_tool) == {"path", "sha256", "size"}
        and isinstance(startxfce4_tool, dict)
        and set(startxfce4_tool) == {"path", "sha256", "size"}
        and tool_reattest.get("status") == "PASS"
        and tool_reattest.get("identities") == tools
        and len(installed_xvnc) == 1
        and installed_xvnc[0].get("kind") == "regular"
        and installed_xvnc[0].get("sha256")
        == xvnc_tool.get("sha256")
        and len(installed_startxfce4) == 1
        and installed_startxfce4[0].get("kind") == "regular"
        and installed_startxfce4[0].get("sha256")
        == startxfce4_tool.get("sha256")
        and isinstance(tools.get("scrot"), dict)
        and captures["initial"].get("capture_tool_sha256")
        == tools["scrot"].get("sha256")
        and captures["updated"].get("capture_tool_sha256")
        == tools["scrot"].get("sha256")
        and presenter_process_identity_valid(
            xvnc_process,
            unit=xvnc_unit,
            main_pid=xvnc.get("main_pid"),
            control_group=xvnc.get("control_group"),
            installed_records=installed_records,
        )
        and xvnc_process.get("executable") == xvnc_tool.get("path")
        and xvnc_process.get("executable_sha256")
        == xvnc_tool.get("sha256")
        and xfce.get("argv") == [startxfce4_tool.get("path")]
        and presenter_process_identity_valid(
            xfce_process,
            unit=xfce_unit,
            main_pid=xfce.get("main_pid"),
            control_group=xfce.get("control_group"),
            installed_records=installed_records,
        )
        and listener.get("pid") == xvnc.get("main_pid")
        and listener.get("port") == rfb_port
        and listener.get("loopback_connect") == "PASS"
        and isinstance(listener.get("x11_unix_sockets"), list)
        and bool(listener["x11_unix_sockets"])
        and valid_listeners
        and port_index >= 0
        and len(argv) > port_index + 1
        and argv[port_index + 1] == str(rfb_port)
        and argv[0] == xvnc_tool.get("path")
        and len(argv) > 1
        and argv[1] == x11.get("display")
        and "-localhost" in argv
        and argv[argv.index("-localhost") + 1] == "yes"
        and "-SecurityTypes" in argv
        and argv[argv.index("-SecurityTypes") + 1] == "VncAuth"
        and "-nolisten" in argv
        and argv[argv.index("-nolisten") + 1] == "tcp",
        "SUCCESS_PRESENTER_ARTIFACT_JOIN_INVALID",
        "evidence-validation",
        {
            "xvnc_tool_process_listener_rfb_and_teardown_join": True,
            "session_unit_process_teardown_join": True,
        },
        {
            "xvnc": xvnc,
            "xfce": xfce,
            "listener": listener,
            "presenter_teardowns": presenter_teardown_by_unit,
        },
    )


def validate_receipt(
    value: Any,
    *,
    artifact_root: Path | None = None,
    expected_expose_commit: str,
) -> dict[str, Any]:
    require(
        isinstance(value, dict),
        "RECEIPT_SCHEMA_INVALID",
        "evidence-validation",
        {"object": True},
        {"type": type(value).__name__},
    )
    reject_credit_labels(value)
    require(
        value.get("format") == FORMAT_RECEIPT
        and value.get("evidence_class") == EVIDENCE_CLASS
        and all(value.get(key) is expected for key, expected in NONCREDIT_FIELDS.items()),
        "RECEIPT_NONCREDIT_BARRIER_INVALID",
        "evidence-validation",
        {
            "format": FORMAT_RECEIPT,
            "evidence_class": EVIDENCE_CLASS,
            **NONCREDIT_FIELDS,
        },
        {
            "format": value.get("format"),
            "evidence_class": value.get("evidence_class"),
            **{key: value.get(key) for key in NONCREDIT_FIELDS},
        },
    )
    validate_authority_identity(
        value.get("authority"),
        expected_expose_commit=expected_expose_commit,
        phase="evidence-validation",
    )
    require(
        value.get("observation_name") in {OBSERVATION_NAME, "not applicable"},
        "RECEIPT_OBSERVATION_NAME_INVALID",
        "evidence-validation",
        {"observation_name": OBSERVATION_NAME},
        {"observation_name": value.get("observation_name")},
    )
    outcome = value.get("outcome")
    require(
        outcome
        in {
            "Developer pixel round trip",
            "Reproducible blocker",
            "Ceiling stop",
        },
        "RECEIPT_OUTCOME_INVALID",
        "evidence-validation",
        {
            "outcomes": [
                "Ceiling stop",
                "Developer pixel round trip",
                "Reproducible blocker",
            ]
        },
        {"outcome": outcome},
    )
    if outcome == "Developer pixel round trip":
        required_objects = (
            "artifacts",
            "authority",
            "binary",
            "external_transport",
            "input_inventory",
            "native_input_disposition",
            "offline_boundary",
            "operator_attestation",
            "presenter",
            "session_a",
            "session_b",
            "teardown",
            "x11",
        )
        missing = [
            name
            for name in required_objects
            if not isinstance(value.get(name), dict) or not value.get(name)
        ]
        require(
            not missing
            and value["session_a"].get("status") == "PASS"
            and value["session_b"].get("status") == "PASS"
            and value["teardown"].get("status") == "PASS"
            and isinstance(
                value["teardown"].get("surviving_processes"), list
            )
            and bool(value["teardown"]["surviving_processes"])
            and all(
                isinstance(item, dict) and item.get("gone") is True
                for item in value["teardown"]["surviving_processes"]
            )
            and isinstance(value["teardown"].get("surviving_units"), list)
            and bool(value["teardown"]["surviving_units"])
            and all(
                isinstance(item, dict) and item.get("status") == "PASS"
                for item in value["teardown"]["surviving_units"]
            )
            and value["teardown"].get("display_socket_gone") is True
            and value["teardown"].get("listener_gone") is True
            and value["teardown"].get("mutable_roots_removed") is True
            and value["teardown"].get("root_control_removed") is True
            and value["teardown"].get("x11_window_gone") is True
            and value["presenter"].get("plan_exact") is True
            and value["presenter"].get("installed_count") == PRESENTER_ENTRY_COUNT
            and value["offline_boundary"].get("verified") is True
            and value["artifacts"].get("sha256sums_finalized") is True
            and value["operator_attestation"].get("observed_initial") is True
            and value["operator_attestation"].get("observed_update") is True
            and value["operator_attestation"].get("native_pointer") is True
            and value["operator_attestation"].get("closed") is True,
            "SUCCESS_RECEIPT_INCOMPLETE",
            "evidence-validation",
            {"complete_success_evidence": True},
            {"missing_objects": missing},
        )
        require(
            value.get("native_input_disposition")
            == {
                "exact_v5_physical_last_phase": "session-a",
                "new_native_build_inputs_admitted": False,
                "post_presenter_state": (
                    "unchanged-v5-plus-attributed-presenter-state"
                ),
            },
            "SUCCESS_NATIVE_INPUT_DISPOSITION_INVALID",
            "evidence-validation",
            {
                "exact_v5_physical_last_phase": "session-a",
                "new_native_build_inputs_admitted": False,
                "post_presenter_state": (
                    "unchanged-v5-plus-attributed-presenter-state"
                ),
            },
            {"value": value.get("native_input_disposition")},
        )
        require(
            value.get("observation_name") == OBSERVATION_NAME,
            "SUCCESS_OBSERVATION_NAME_INVALID",
            "evidence-validation",
            {"observation_name": OBSERVATION_NAME},
            {"observation_name": value.get("observation_name")},
        )
        external = value["external_transport"]
        require(
            set(external) == {"close", "start", "status"}
            and external.get("status") == "PASS"
            and isinstance(external.get("start"), dict)
            and isinstance(external.get("close"), dict),
            "SUCCESS_TRANSPORT_INVALID",
            "evidence-validation",
            {"exact_start_close_join": True},
            {"external_transport": external},
        )
        start = external["start"]
        session_b_report = value["session_b"].get("report")
        session_b_session = (
            session_b_report.get("session")
            if isinstance(session_b_report, dict)
            else None
        )
        receipt_nonce = (
            session_b_session.get("run_nonce")
            if isinstance(session_b_session, dict)
            else None
        )
        receipt_rfb_port = value["x11"].get("rfb_port")
        require(
            isinstance(receipt_nonce, str)
            and re.fullmatch(r"[0-9a-f]{64}", receipt_nonce) is not None
            and isinstance(receipt_rfb_port, int)
            and start.get("nonce") == receipt_nonce
            and start.get("remote_port") == receipt_rfb_port,
            "SUCCESS_TRANSPORT_SESSION_JOIN_INVALID",
            "evidence-validation",
            {
                "start_nonce_equals_session_b_nonce": True,
                "start_remote_port_equals_presenter_rfb_port": True,
            },
            {
                "session_b_nonce": receipt_nonce,
                "start_nonce": start.get("nonce"),
                "presenter_rfb_port": receipt_rfb_port,
                "start_remote_port": start.get("remote_port"),
            },
        )
        admitted_start = validate_transport_start(
            start,
            nonce=start.get("nonce", ""),
            remote_port=start.get("remote_port", -1),
        )
        admitted_close = validate_transport_close(
            external["close"], start=admitted_start
        )
        require(
            artifact_root is not None,
            "SUCCESS_TRANSPORT_ARTIFACT_ROOT_MISSING",
            "evidence-validation",
            {"artifact_root": True},
            {"artifact_root": False},
        )
        assert artifact_root is not None
        artifact_values: dict[str, Any] = {}
        for name, expected in (
            ("external-transport-start.v1.json", admitted_start),
            ("external-transport-close.v1.json", admitted_close),
        ):
            raw = read_regular(
                artifact_root / name,
                MAX_INPUT_BYTES,
                f"success transport artifact {name}",
            )
            parsed = parse_json(raw, name)
            require(
                canonical_bytes(parsed) == raw and parsed == expected,
                "SUCCESS_TRANSPORT_ARTIFACT_INVALID",
                "evidence-validation",
                {"name": name, "canonical_and_receipt_equal": True},
                {
                    "name": name,
                    "canonical": canonical_bytes(parsed) == raw,
                    "receipt_equal": parsed == expected,
                },
            )
            artifact_values[name] = parsed
        validate_session_b_receipt_artifacts(
            value,
            artifact_root,
            expected_expose_commit=expected_expose_commit,
        )
    elif outcome == "Reproducible blocker":
        blocker = value.get("blocker")
        require(
            isinstance(blocker, dict)
            and set(blocker)
            >= {
                "code",
                "expected",
                "next_experiment",
                "observed",
                "phase",
                "retained_log",
            }
            and all(
                blocker.get(name)
                for name in ("code", "next_experiment", "phase", "retained_log")
            ),
            "BLOCKER_RECEIPT_INCOMPLETE",
            "evidence-validation",
            {
                "blocker_fields": [
                    "code",
                    "expected",
                    "next_experiment",
                    "observed",
                    "phase",
                    "retained_log",
                ]
            },
            {"blocker": blocker},
        )
    else:
        ceiling = value.get("ceiling")
        require(
            isinstance(ceiling, dict)
            and set(ceiling)
            >= {"charged_person_hours", "earliest_unmet", "last_satisfied"},
            "CEILING_RECEIPT_INCOMPLETE",
            "evidence-validation",
            {
                "ceiling_fields": [
                    "charged_person_hours",
                    "earliest_unmet",
                    "last_satisfied",
                ]
            },
            {"ceiling": ceiling},
        )
    return value


def base_receipt(
    outcome: str, *, expected_expose_commit: str
) -> dict[str, Any]:
    return {
        "authority": authority_identity(expected_expose_commit),
        "evidence_class": EVIDENCE_CLASS,
        "format": FORMAT_RECEIPT,
        **NONCREDIT_FIELDS,
        "observation_name": (
            OBSERVATION_NAME if outcome == "Developer pixel round trip" else "not applicable"
        ),
        "outcome": outcome,
    }


def directory_flags() -> int:
    return os.O_RDONLY | getattr(os, "O_DIRECTORY", 0) | getattr(os, "O_NOFOLLOW", 0)


def write_exclusive(path: Path, raw: bytes, mode: int = 0o600) -> None:
    descriptor = os.open(
        path,
        os.O_WRONLY | os.O_CREAT | os.O_EXCL | getattr(os, "O_NOFOLLOW", 0),
        mode,
    )
    try:
        os.fchmod(descriptor, mode)
        with os.fdopen(descriptor, "wb", closefd=False) as destination:
            destination.write(raw)
            destination.flush()
            os.fsync(destination.fileno())
    finally:
        os.close(descriptor)
    parent = os.open(path.parent, directory_flags())
    try:
        os.fsync(parent)
    finally:
        os.close(parent)


def expected_target_selection() -> dict[str, Any]:
    """Return the complete reviewed Cargo target projection."""

    return {
        **acquire.fixed_target_selection(),
        "declared_non_build_target_count": (
            TARGET_SELECTION_DECLARED_NON_BUILD_COUNT
        ),
        "identity_sha256": TARGET_SELECTION_IDENTITY,
        "selected_target_count": TARGET_SELECTION_SELECTED_COUNT,
    }


def expected_native_binding() -> dict[str, Any]:
    """Return the exact Ubuntu native closure binding from the V5 input."""

    host_manifest = (
        "native-toolchains/"
        f"{UBUNTU_HOST_ID}.v1.json"
    )
    host_size, host_sha256 = INPUT_FILE_IDENTITIES[host_manifest]
    return {
        "closure": {
            "byte_size": 2_513_608,
            "format": "exact-native-toolchain-closure-v1",
            "sha256": NATIVE_CLOSURE_SHA256,
            "storage_pointer": (
                "cas://native-toolchain/sha256/"
                f"{NATIVE_CLOSURE_SHA256}"
            ),
        },
        "host_id": UBUNTU_HOST_ID,
        "host_manifest_sha256": host_sha256,
        "host_manifest_size": host_size,
        "target_triple": UBUNTU_TARGET,
    }


def cargo_closure_identity() -> dict[str, str]:
    """Return identity bytes, excluding the environment-specific CAS locator."""

    return {"sha256": CARGO_CLOSURE_SHA256}


def expected_build_toolchain_static() -> dict[str, Any]:
    """Return static build-tool identities from the pinned host manifest."""

    relative = (
        "native-toolchains/"
        f"{UBUNTU_HOST_ID}.v1.json"
    )
    raw = verify_identity(
        REPOSITORY_ROOT / INPUT_ROOT / relative,
        *INPUT_FILE_IDENTITIES[relative],
        "Ubuntu native host manifest",
    )
    host = parse_json(raw, "Ubuntu native host manifest")
    records = host.get("tools") if isinstance(host, dict) else None
    roots = host.get("roots") if isinstance(host, dict) else None
    require(
        isinstance(records, list)
        and isinstance(roots, dict)
        and all(
            isinstance(record, dict)
            and isinstance(record.get("name"), str)
            for record in records
        ),
        "BUILD_TOOLCHAIN_MANIFEST_INVALID",
        "evidence-validation",
        {"tools": "records", "roots": "mapping"},
        {"host_manifest": host},
    )
    assert isinstance(records, list)
    assert isinstance(roots, dict)
    return {
        "identities": {
            record["name"]: {
                "declared_path": record.get("declared_path"),
                "resolved_entry": record.get("resolved_entry"),
                "sha256": record.get("sha256"),
                "version_output": record.get("version_output"),
            }
            for record in records
        },
        "paths": {
            record["name"]: record.get("declared_path")
            for record in records
        },
        "roots": roots,
    }


def immutable_build_toolchain_identity(
    toolchain: BuildToolchain,
) -> dict[str, Any]:
    """Project physical admission onto its independently pinned identity."""

    # @ref LLP 0151#routine-successor-transaction-binding — dynamic resolved
    # locators and file sizes remain physical observations in build-environment
    # evidence; the immutable union contains only independently reconstructable
    # identity fields so coherent packet rewrites cannot self-authorize.
    evidence = toolchain.evidence()
    observed = {
        "identities": {
            name: {
                key: record.get(key)
                for key in (
                    "declared_path",
                    "resolved_entry",
                    "sha256",
                    "version_output",
                )
            }
            for name, record in evidence["identities"].items()
        },
        "paths": evidence["paths"],
        "roots": evidence["roots"],
    }
    expected = expected_build_toolchain_static()
    require(
        observed == expected,
        "BUILD_TOOLCHAIN_IMMUTABLE_IDENTITY_MISMATCH",
        "native-toolchain-verification",
        expected,
        observed,
    )
    return expected


def validate_immutable_union_record(
    value: Any,
    *,
    expected_expose_commit: str,
    expected_expose_tree: str,
    expected_implementation_sources: Mapping[str, Any],
    phase: str,
    reattestation: bool,
) -> Mapping[str, Any]:
    """Validate one complete immutable-union record before exact joins."""

    expected_keys = set(IMMUTABLE_UNION_KEYS)
    if reattestation:
        expected_keys.add("reattested_at")
    exact = value.get("Exact") if isinstance(value, dict) else None
    expose = value.get("Expose") if isinstance(value, dict) else None
    toolchain = (
        value.get("build_toolchain") if isinstance(value, dict) else None
    )
    identities = (
        toolchain.get("identities")
        if isinstance(toolchain, dict)
        else None
    )
    paths = toolchain.get("paths") if isinstance(toolchain, dict) else None
    roots = toolchain.get("roots") if isinstance(toolchain, dict) else None
    expected_toolchain = expected_build_toolchain_static()
    required_tools = {
        "archiver",
        "c_compiler",
        "cargo",
        "cxx_compiler",
        "linker",
        "pkg_config",
        "ranlib",
        "rustc",
    }
    required_roots = {
        "gcc_crt",
        "gcc_libexec",
        "llvm_18",
        "pkgconf",
        "pkgconfig_share",
        "python_link_target",
        "rust_1_93_1",
        "sysroot_include",
        "sysroot_lib",
    }
    cargo_closure = (
        value.get("cargo_closure") if isinstance(value, dict) else None
    )
    input_locators = (
        value.get("build_input_locators")
        if isinstance(value, dict)
        else None
    )
    validated_input_locators = (
        validate_build_input_locator_value(
            input_locators,
            expected_expose_commit=expected_expose_commit,
        )
        if isinstance(input_locators, dict)
        else None
    )
    toolchain_valid = (
        isinstance(toolchain, dict)
        and set(toolchain) == {"identities", "paths", "roots"}
        and isinstance(identities, dict)
        and isinstance(paths, dict)
        and isinstance(roots, dict)
        and set(identities) == required_tools
        and set(paths) == required_tools
        and set(roots) == required_roots
        and paths == expected_toolchain["paths"]
        and roots == expected_toolchain["roots"]
        and all(
            isinstance(paths[name], str)
            and Path(paths[name]).is_absolute()
            and Path(os.path.normpath(paths[name])) == Path(paths[name])
            and isinstance(identities[name], dict)
            and set(identities[name])
            == {
                "declared_path",
                "resolved_entry",
                "sha256",
                "version_output",
            }
            and identities[name].get("declared_path") == paths[name]
            and {
                key: identities[name].get(key)
                for key in (
                    "declared_path",
                    "resolved_entry",
                    "sha256",
                    "version_output",
                )
            }
            == expected_toolchain["identities"][name]
            and isinstance(identities[name].get("resolved_entry"), str)
            and re.fullmatch(
                r"[0-9a-f]{64}", identities[name].get("sha256", "")
            )
            is not None
            and isinstance(identities[name].get("version_output"), str)
            for name in required_tools
        )
        and all(
            isinstance(roots[name], str)
            and Path(roots[name]).is_absolute()
            and Path(os.path.normpath(roots[name])) == Path(roots[name])
            for name in required_roots
        )
    )
    cargo_valid = cargo_closure == cargo_closure_identity()
    # @ref LLP 0151#routine-successor-transaction-binding — absence on both
    # sides is not an immutable join.  Every field must first pass its closed
    # schema and static identities, then later compare exactly at boundaries.
    valid = (
        isinstance(value, dict)
        and set(value) == expected_keys
        and exact
        == {"commit": acquire.EXACT_COMMIT, "tree": acquire.EXACT_TREE}
        and isinstance(expose, dict)
        and set(expose) == {"commit", "tree"}
        and expose.get("commit") == expected_expose_commit
        and expose.get("tree") == expected_expose_tree
        and value.get("authority")
        == authority_identity(expected_expose_commit)
        and validated_input_locators == input_locators
        and toolchain_valid
        and cargo_valid
        and value.get("implementation_sources")
        == dict(expected_implementation_sources)
        and value.get("integration_lock") == INTEGRATION_LOCK_IDENTITY
        and value.get("native") == expected_native_binding()
        and value.get("ordering_proof_sources")
        == ORDERING_PROOF_IDENTITIES
        and value.get("presenter_entries") == PRESENTER_ENTRY_COUNT
        and value.get("target_selection") == expected_target_selection()
        and (
            not reattestation
            or (
                isinstance(value.get("reattested_at"), str)
                and bool(value["reattested_at"])
            )
        )
    )
    require(
        valid,
        "IMMUTABLE_UNION_SCHEMA_INVALID",
        phase,
        {
            "keys": sorted(expected_keys),
            "Exact": {
                "commit": acquire.EXACT_COMMIT,
                "tree": acquire.EXACT_TREE,
            },
            "Expose": {
                "commit": expected_expose_commit,
                "tree": expected_expose_tree,
            },
            "build_input_locators": "closed transaction record",
            "native": expected_native_binding(),
            "presenter_entries": PRESENTER_ENTRY_COUNT,
            "target_selection": expected_target_selection(),
        },
        {
            "keys": sorted(value) if isinstance(value, dict) else None,
            "Exact": exact,
            "Expose": expose,
            "build_toolchain_schema": toolchain_valid,
            "build_input_locators": input_locators,
            "cargo_closure_schema": cargo_valid,
            "native": (
                value.get("native") if isinstance(value, dict) else None
            ),
            "presenter_entries": (
                value.get("presenter_entries")
                if isinstance(value, dict)
                else None
            ),
            "target_selection": (
                value.get("target_selection")
                if isinstance(value, dict)
                else None
            ),
        },
    )
    assert isinstance(value, dict)
    return value


def validate_started_execution_binding(
    value: Any,
    *,
    expected_build_input_locators: Mapping[str, str],
    expected_expose_commit: str,
    expected_expose_tree: str,
    expected_implementation_sources: Mapping[str, Any],
    phase: str,
) -> None:
    """Join start evidence to caller-supplied admitted source identities."""

    validate_authority_identity(
        value.get("authority") if isinstance(value, dict) else None,
        expected_expose_commit=expected_expose_commit,
        phase=phase,
    )
    preflight = value.get("preflight") if isinstance(value, dict) else None
    preflight_expose = (
        preflight.get("Expose") if isinstance(preflight, dict) else None
    )
    validated_expected_locators = validate_build_input_locator_value(
        expected_build_input_locators,
        expected_expose_commit=expected_expose_commit,
    )
    require(
        isinstance(preflight, dict)
        and isinstance(preflight_expose, dict)
        and preflight_expose.get("commit") == expected_expose_commit
        and preflight.get("authority")
        == authority_identity(expected_expose_commit)
        and preflight.get("implementation_sources")
        == dict(expected_implementation_sources)
        and preflight.get("build_input_locators")
        == validated_expected_locators,
        "EVIDENCE_AUTHORITY_JOIN_INVALID",
        phase,
        {
            "preflight": {
                "Expose": {"commit": expected_expose_commit},
                "authority": authority_identity(expected_expose_commit),
                "build_input_locators": validated_expected_locators,
                "implementation_sources": dict(
                    expected_implementation_sources
                ),
            }
        },
        {"preflight": preflight},
    )
    validate_immutable_union_record(
        preflight,
        expected_expose_commit=expected_expose_commit,
        expected_expose_tree=expected_expose_tree,
        expected_implementation_sources=expected_implementation_sources,
        phase=phase,
        reattestation=False,
    )


class EvidenceDirectory:
    def __init__(
        self,
        path: Path,
        expected_build_input_locators: Mapping[str, str],
        expected_expose_commit: str,
        expected_expose_tree: str,
        expected_implementation_sources: Mapping[str, Any],
    ) -> None:
        self.path = path
        self.expected_build_input_locators = json.loads(
            json.dumps(expected_build_input_locators)
        )
        self.expected_expose_commit = expected_expose_commit
        self.expected_expose_tree = expected_expose_tree
        self.expected_implementation_sources = json.loads(
            json.dumps(expected_implementation_sources)
        )
        self.metadata = path.lstat()

    @classmethod
    def create(
        cls,
        path: Path,
        started: Mapping[str, Any],
        *,
        expected_build_input_locators: Mapping[str, str],
        expected_expose_commit: str,
        expected_expose_tree: str,
        expected_implementation_sources: Mapping[str, Any],
    ) -> "EvidenceDirectory":
        validate_started_execution_binding(
            started,
            expected_build_input_locators=expected_build_input_locators,
            expected_expose_commit=expected_expose_commit,
            expected_expose_tree=expected_expose_tree,
            expected_implementation_sources=expected_implementation_sources,
            phase="evidence-start",
        )
        require(
            path.is_absolute()
            and Path(os.path.normpath(str(path))) == path
            and path.parent.resolve(strict=True) == path.parent
            and path.parent.is_dir()
            and not path.parent.is_symlink()
            and not path.exists()
            and not path.is_symlink(),
            "EVIDENCE_ROOT_INVALID",
            "evidence-start",
            {"exclusive_canonical_root": True},
            {"path": str(path)},
        )
        path.mkdir(mode=0o700)
        evidence = cls(
            path,
            expected_build_input_locators,
            expected_expose_commit,
            expected_expose_tree,
            expected_implementation_sources,
        )
        evidence.write_json("started.v1.json", started)
        # @ref LLP 0151#routine-successor-transaction-binding — every packet
        # declares its mixed legacy-v1/successor-v2 schema before any optional
        # phase artifact can be written.
        evidence.write_json(
            "evidence-schema-profile.v2.json",
            EVIDENCE_SCHEMA_PROFILE,
        )
        return evidence

    def verify(self) -> None:
        current = self.path.lstat()
        require(
            stat.S_ISDIR(current.st_mode)
            and (current.st_dev, current.st_ino)
            == (self.metadata.st_dev, self.metadata.st_ino),
            "EVIDENCE_ROOT_CHANGED",
            "evidence-write",
            {"same_inode": True},
            {"path": str(self.path)},
        )

    def write_json(self, name: str, value: Any) -> None:
        self.verify()
        require(
            name not in {"", ".", ".."} and "/" not in name,
            "EVIDENCE_NAME_INVALID",
            "evidence-write",
            {"single_component": True},
            {"name": name},
        )
        write_exclusive(self.path / name, canonical_bytes(value))
        self.verify()

    def write_bytes(self, name: str, raw: bytes) -> None:
        self.verify()
        require(
            name not in {"", ".", ".."}
            and "/" not in name
            and len(raw) <= MAX_OUTPUT_BYTES,
            "EVIDENCE_NAME_INVALID",
            "evidence-write",
            {"single_component_bounded": True},
            {"name": name, "bytes": len(raw)},
        )
        write_exclusive(self.path / name, raw)
        self.verify()

    def finalize(self, receipt: Mapping[str, Any]) -> None:
        validate_started_execution_binding(
            read_canonical_receipt_artifact(
                self.path, "started.v1.json"
            ),
            expected_build_input_locators=(
                self.expected_build_input_locators
            ),
            expected_expose_commit=self.expected_expose_commit,
            expected_expose_tree=self.expected_expose_tree,
            expected_implementation_sources=(
                self.expected_implementation_sources
            ),
            phase="evidence-finalization",
        )
        validated = validate_receipt(
            dict(receipt),
            artifact_root=self.path,
            expected_expose_commit=self.expected_expose_commit,
        )
        self.write_json("receipt.v1.json", validated)
        self.write_json(
            "run-complete",
            {"completed_at": utc_now(), "format": FORMAT_COMPLETE},
        )
        records: list[str] = []
        for entry in sorted(os.scandir(self.path), key=lambda item: item.name):
            if entry.name == "SHA256SUMS":
                continue
            metadata = entry.stat(follow_symlinks=False)
            require(
                stat.S_ISREG(metadata.st_mode),
                "EVIDENCE_ARTIFACT_NOT_REGULAR",
                "evidence-finalization",
                {"regular": True},
                {"name": entry.name},
            )
            records.append(f"{sha256_file(Path(entry.path))}  {entry.name}\n")
        write_exclusive(self.path / "SHA256SUMS", "".join(records).encode("ascii"))
        finalized = validate_evidence_directory(
            self.path,
            expected_build_input_locators=(
                self.expected_build_input_locators
            ),
            expected_expose_commit=self.expected_expose_commit,
            expected_expose_tree=self.expected_expose_tree,
            expected_implementation_sources=(
                self.expected_implementation_sources
            ),
        )
        require(
            finalized == validated,
            "EVIDENCE_FINALIZATION_RECEIPT_MISMATCH",
            "evidence-finalization",
            {"receipt": validated},
            {"receipt": finalized},
        )


def _failure_exit_stderr_pairs(value: Any) -> list[tuple[int, str]]:
    pairs: list[tuple[int, str]] = []
    if isinstance(value, dict):
        exit_code = value.get("exit")
        stderr_sha256 = value.get("stderr_sha256")
        if (
            type(exit_code) is int
            and isinstance(stderr_sha256, str)
            and re.fullmatch(r"[0-9a-f]{64}", stderr_sha256) is not None
        ):
            pairs.append((exit_code, stderr_sha256))
        for child in value.values():
            pairs.extend(_failure_exit_stderr_pairs(child))
    elif isinstance(value, list):
        for child in value:
            pairs.extend(_failure_exit_stderr_pairs(child))
    return pairs


def _boundary_process_from_artifact(value: Any) -> Mapping[str, Any] | None:
    if isinstance(value, dict) and {
        "argv",
        "returncode",
        "stderr",
        "stderr_sha256",
        "stdout",
        "stdout_sha256",
        "unit",
        "unit_properties",
    }.issubset(value):
        return value
    nested = value.get("process") if isinstance(value, dict) else None
    if isinstance(nested, dict):
        return _boundary_process_from_artifact(nested)
    return None


FAILURE_PROCESS_ARTIFACT_ROLES = {
    "apt-install.raw.v2.json": ("apt-install", "root", True),
    "apt-install.v2.json": ("apt-install", "root", True),
    "apt-simulation.raw.v2.json": ("apt-simulate", "root", True),
    "apt-simulation.v2.json": ("apt-simulate", "root", True),
    "build-user-access.raw.v2.json": ("access", BUILD_USER, False),
    "build-user-access.v2.json": ("access", BUILD_USER, False),
    "cargo-build.v2.json": ("build", BUILD_USER, False),
    "cargo-metadata.v2.json": ("metadata", BUILD_USER, False),
    "dpkg-audit.raw.v2.json": ("dpkg-audit", "root", True),
    "dpkg-poststate.raw.v2.json": ("dpkg-after", "root", True),
    "dpkg-prestate.raw.v2.json": ("dpkg-before", "root", True),
    "dpkg-prestate.v2.json": ("dpkg-before", "root", True),
    "presenter-control-process.raw.v2.json": (
        "deb-control",
        BUILD_USER,
        True,
    ),
    "presenter-control.v2.json": ("deb-control", BUILD_USER, True),
    "self-checks-process.v2.json": ("self-checks", BUILD_USER, False),
    "session-a-process.v2.json": ("session-a", BUILD_USER, False),
    "session-b-process.v2.json": ("session-b", BUILD_USER, False),
}

# Direct process outcomes have one closed code/phase-to-artifact route.  Codes
# raised while parsing a successful process are included so a coherent blocker
# cannot substitute a different role whose exit/hash happens to match.
# @ref LLP 0151#routine-successor-transaction-binding — failure evidence has
# the same exact transaction authority requirements as the success boundary.
FAILURE_PRIMARY_PROCESS_ROUTES = {
    ("BUILD_USER_ACCESS_FAILED", "build-user-access"):
        "build-user-access.raw.v2.json",
    ("BUILD_USER_ACCESS_REPORT_INVALID", "build-user-access"):
        "build-user-access.raw.v2.json",
    ("CARGO_BUILD_FAILED", "integration-build"):
        "cargo-build.v2.json",
    ("CARGO_METADATA_FAILED", "integration-build"):
        "cargo-metadata.v2.json",
    ("CARGO_METADATA_FEATURE_AUTHORITY_INVALID", "integration-metadata"):
        "cargo-metadata.v2.json",
    ("CARGO_METADATA_JSON_INVALID", "integration-metadata"):
        "cargo-metadata.v2.json",
    ("DPKG_PRESTATE_FAILED", "presenter-package-state"):
        "dpkg-prestate.raw.v2.json",
    ("DPKG_PRESTATE_REPORT_INVALID", "presenter-package-state"):
        "dpkg-prestate.raw.v2.json",
    ("PRESENTER_CONTROL_PROBE_FAILED", "presenter-control-verification"):
        "presenter-control-process.raw.v2.json",
    ("PRESENTER_CONTROL_REPORT_INVALID", "presenter-control-verification"):
        "presenter-control-process.raw.v2.json",
    (
        "PRESENTER_CONTROL_PATH_INVENTORY_INVALID",
        "presenter-control-verification",
    ): "presenter-control-process.raw.v2.json",
    ("PRESENTER_INSTALL_FAILED", "presenter-install"):
        "apt-install.raw.v2.json",
    ("PRESENTER_SIMULATION_FAILED", "presenter-package-plan"):
        "apt-simulation.raw.v2.json",
    ("PRESENTER_SIMULATION_REPORT_INVALID", "presenter-package-plan"):
        "apt-simulation.raw.v2.json",
    ("SELF_CHECKS_FAILED", "integration-self-checks"):
        "self-checks-process.v2.json",
    ("SELF_CHECK_REPORT_INVALID", "integration-self-checks"):
        "self-checks-process.v2.json",
    ("SESSION_A_FAILED", "automated-session"):
        "session-a-process.v2.json",
    ("SESSION_A_REPORT_INVALID", "automated-session"):
        "session-a-process.v2.json",
    ("SESSION_B_FAILED", "attended-session"):
        "session-b-process.v2.json",
    ("SESSION_B_INTERACTION_FAILED", "attended-session"):
        "session-b-process.v2.json",
    ("SESSION_B_REPORT_INVALID", "attended-session"):
        "session-b-process.v2.json",
}

# These errors occur only after a Session B result has been durably written,
# but their nested observations may describe a helper command rather than the
# Session B process exit. Require the exact role as causal context without
# falsely joining an unrelated nested exit pair.
# @ref LLP 0151#routine-successor-transaction-binding — post-result blockers
# retain their producer role even when the immediate failing observation is a
# window, Xauthority, teardown, or presenter-tool check.
FAILURE_REQUIRED_PROCESS_CONTEXT_ROUTES = {
    ("DISPLAY_SOCKET_SURVIVED", "teardown"):
        "session-b-process.v2.json",
    ("PRESENTER_LISTENER_SURVIVED", "teardown"):
        "session-b-process.v2.json",
    ("PRESENTER_TOOL_IDENTITY_CHANGED", "input-verification"):
        "session-b-process.v2.json",
    ("SESSION_B_CHECKPOINT_JOIN_INVALID", "attended-session"):
        "session-b-process.v2.json",
    ("SESSION_B_CLOSED_ATTESTATION_REJECTED", "operator-attestation"):
        "session-b-process.v2.json",
    ("SESSION_UNIT_TEARDOWN_INVALID", "teardown"):
        "session-b-process.v2.json",
    ("TEARDOWN_UNIT_SET_INVALID", "teardown"):
        "session-b-process.v2.json",
    ("VNC_LISTENER_SURVIVED", "teardown"):
        "session-b-process.v2.json",
    ("X11_WINDOW_SURVIVED", "teardown"):
        "session-b-process.v2.json",
    ("XAUTHORITY_PROOF_CHANGED", "x11-preflight"):
        "session-b-process.v2.json",
    ("XAUTHORITY_PROOF_INVALID", "x11-preflight"):
        "session-b-process.v2.json",
}


MUTATION_ONLY_FAILURE_ARTIFACTS = {
    "apt-install-attempt.v2.json",
    "apt-install.raw.v2.json",
    "apt-install.v2.json",
    "apt-policy-poststate.v2.json",
    "dpkg-audit.raw.v2.json",
    "dpkg-poststate.raw.v2.json",
    "dpkg-poststate.v1.json",
    "presenter-apt-cache-poststate.v1.json",
    "presenter-dirty-host-state.v1.json",
    "presenter-generated-output-attestation.v1.json",
    "presenter-install-recovery.v1.json",
    "presenter-path-delta.v1.json",
    "presenter-stage-postinstall.v2.json",
    "presenter-immutable-postinstall.v2.json",
    "native-postpresenter-superset-after-mutation.v1.json",
    "reattest-after-presenter-mutation.v1.json",
}

APT_INSTALL_PRE_RESULT_FAILURE_CODES = {
    "BOUNDARY_CAPABILITY_STATUS_INVALID",
    "BOUNDARY_CONTROL_REUSED",
    "BOUNDARY_ENVIRONMENT_RESERVED_KEY",
    "BOUNDARY_IMMUTABILITY_CAPABILITIES_PRESENT",
    "CGROUP_ROOT_INVALID",
    "CGROUP_SNAPSHOT_REQUEST_INVALID",
    "CGROUP_SNAPSHOT_UNREADABLE",
    "CGROUP_SNAPSHOT_UNSTABLE",
    "CGROUP_SUBTREE_OVERSIZED",
    "INPUT_READ_FAILED",
    "JSON_DUPLICATE_KEY",
    "JSON_INVALID",
    "JSON_NONCANONICAL",
    "JSON_NONFINITE",
    "OFFLINE_BOUNDARY_CGROUP_MISMATCH",
    "OFFLINE_BOUNDARY_PIPE_FORBIDDEN",
    "OFFLINE_BOUNDARY_PROPERTY_MISMATCH",
    "OFFLINE_COMMAND_RESULT_INCOMPLETE",
    "OFFLINE_COMMAND_RESULT_MISMATCH",
    "OFFLINE_COMMAND_TIMEOUT",
    "OFFLINE_HANDSHAKE_CAPABILITY_MISMATCH",
    "OFFLINE_HANDSHAKE_MISMATCH",
    "OFFLINE_NAMESPACE_NOT_PRIVATE",
    "OFFLINE_OUTPUT_SINK_UNAVAILABLE",
    "OFFLINE_OUTPUT_SINK_UNSAFE",
    "OFFLINE_UNIT_CGROUP_ENUMERATION_FAILED",
    "OFFLINE_UNIT_CGROUP_INVALID",
    "OFFLINE_UNIT_CGROUP_NOT_EMPTY",
    "OFFLINE_UNIT_EARLY_EXIT",
    "OFFLINE_UNIT_NOT_EMPTY",
    "OFFLINE_UNIT_NOT_UNLOADED",
    "OFFLINE_UNIT_OPERATION_UNEXPECTED",
    "OFFLINE_UNIT_READBACK_FAILED",
    "OFFLINE_UNIT_READY_TIMEOUT",
    "OFFLINE_UNIT_REQUIRED_FALLBACK_TEARDOWN",
    "OFFLINE_UNIT_RESET_FAILED",
    "OFFLINE_UNIT_START_FAILED",
    "OFFLINE_UNIT_TEARDOWN_FAILED",
    "OFFLINE_UNIT_TEARDOWN_READBACK_FAILED",
    "OFFLINE_UNIT_TEARDOWN_READBACK_INVALID",
    "ROOT_ORCHESTRATOR_REQUIRED",
    "UNIT_PROPERTIES_DUPLICATE",
    "UNIT_PROPERTIES_INVALID",
}


def validate_mutation_failure_closure(
    *,
    artifact_root: Path,
    names: set[str],
    failure: Mapping[str, Any],
    controller: Mapping[str, Any],
    root_control: Path,
    transaction: str,
    apt_context: Mapping[str, Any],
) -> None:
    """Require a complete, reconstructable post-APT blocker packet."""

    required = {
        "apt-install-attempt.v2.json",
        "apt-policy-poststate.v2.json",
        "apt-policy-preinstall.v2.json",
        "apt-policy.v2.json",
        "apt-simulation.raw.v2.json",
        "apt-simulation.v2.json",
        "controller-identities.v1.json",
        "dpkg-audit.raw.v2.json",
        "dpkg-poststate.raw.v2.json",
        "dpkg-poststate.v1.json",
        "dpkg-prestate.raw.v2.json",
        "dpkg-prestate.v2.json",
        "mutable-root-cleanup.v1.json",
        "native-prepresenter-baseline.v1.json",
        "presenter-apt-cache-poststate.v1.json",
        "presenter-apt-cache-preinstall.v1.json",
        "presenter-apt-cache.v1.json",
        "presenter-controller-seal.v2.json",
        "presenter-controllers.v2.json",
        "presenter-control-process.raw.v2.json",
        "presenter-control.v2.json",
        "presenter-dirty-host-state.v1.json",
        "presenter-environment.v2.json",
        "presenter-generated-control-authority.v1.json",
        "presenter-generated-output-policy.v1.json",
        "presenter-generated-preexisting-authority.v1.json",
        "presenter-helper-environment.v1.json",
        "presenter-immutable-postinstall.v2.json",
        "presenter-immutable-preinstall.v2.json",
        "presenter-immutable-unseal.v2.json",
        "presenter-package-seal.v2.json",
        "presenter-native-payload-authority.v1.json",
        "presenter-path-delta.v1.json",
        "presenter-path-inventory.v2.json",
        "presenter-path-prestate.v1.json",
        "presenter-stage-postinstall.v2.json",
        "presenter-stage-preinstall.v2.json",
        "presenter-stage.v2.json",
        "root-control-cleanup.v1.json",
        "root-control-namespace.v1.json",
        "workspace.v1.json",
    }
    require(
        required <= names,
        "FAILURE_MUTATION_CLOSURE_INCOMPLETE",
        "evidence-validation",
        {"required_artifacts": sorted(required)},
        {"missing": sorted(required - names)},
    )

    entries = apt_context.get("entries")
    identities = apt_context.get("identities")
    policy = apt_context.get("policy")
    prepared_stage = apt_context.get("prepared_stage")
    prepared_cache = apt_context.get("prepared_cache")
    prepared_policy = apt_context.get("prepared_policy")
    controller_stage = apt_context.get("controller_stage")
    staged_controller_paths = apt_context.get("staged_controller_paths")
    payload_authority = apt_context.get("payload_authority")
    generated_policy = apt_context.get("generated_policy")
    require(
        isinstance(entries, tuple)
        and isinstance(identities, tuple)
        and isinstance(policy, AptPolicyPaths)
        and isinstance(prepared_stage, dict)
        and isinstance(prepared_cache, dict)
        and isinstance(prepared_policy, dict)
        and isinstance(controller_stage, dict)
        and isinstance(staged_controller_paths, dict)
        and isinstance(payload_authority, dict)
        and isinstance(generated_policy, dict),
        "FAILURE_MUTATION_CONTEXT_INVALID",
        "evidence-validation",
        {"complete_context": True},
        {"context_keys": sorted(apt_context)},
    )
    assert isinstance(entries, tuple)
    assert isinstance(identities, tuple)
    assert isinstance(policy, AptPolicyPaths)
    assert isinstance(prepared_stage, dict)
    assert isinstance(prepared_cache, dict)
    assert isinstance(prepared_policy, dict)
    assert isinstance(controller_stage, dict)
    assert isinstance(staged_controller_paths, dict)
    assert isinstance(payload_authority, dict)
    assert isinstance(generated_policy, dict)

    pre_stage = validate_presenter_stage_evidence(
        read_canonical_receipt_artifact(
            artifact_root, "presenter-stage-preinstall.v2.json"
        ),
        entries,
        expected_nlink=2,
    )
    post_stage = validate_presenter_stage_evidence(
        read_canonical_receipt_artifact(
            artifact_root, "presenter-stage-postinstall.v2.json"
        ),
        entries,
        expected_nlink=2,
    )
    pre_cache = validate_success_apt_cache_artifact(
        read_canonical_receipt_artifact(
            artifact_root, "presenter-apt-cache-preinstall.v1.json"
        ),
        stage=prepared_stage,
        entries=entries,
        archive_path=policy.archives,
        state="post-simulation-preinstall",
    )
    post_cache = validate_success_apt_cache_artifact(
        read_canonical_receipt_artifact(
            artifact_root, "presenter-apt-cache-poststate.v1.json"
        ),
        stage=prepared_stage,
        entries=entries,
        archive_path=policy.archives,
        state="post-install",
    )
    pre_policy = validate_success_apt_policy_artifact(
        read_canonical_receipt_artifact(
            artifact_root, "apt-policy-preinstall.v2.json"
        ),
        policy=policy,
        state="post-simulation-preinstall",
    )
    post_policy = validate_success_apt_policy_artifact(
        read_canonical_receipt_artifact(
            artifact_root, "apt-policy-poststate.v2.json"
        ),
        policy=policy,
        state="post-install",
    )
    require(
        _stage_artifact_without_nlink(pre_stage)
        == _stage_artifact_without_nlink(prepared_stage)
        and post_stage == pre_stage
        and _cache_artifact_without_state(pre_cache)
        == _cache_artifact_without_state(prepared_cache)
        # @ref LLP 0151#routine-successor-transaction-binding — APT may add
        # its empty lock after an attempted install; the payload inode/hash
        # union, not that bounded auxiliary entry, is the immutable join.
        and _apt_cache_immutable_projection(post_cache)
        == _apt_cache_immutable_projection(prepared_cache)
        and _apt_policy_immutable_projection(pre_policy)
        == _apt_policy_immutable_projection(prepared_policy)
        and _apt_policy_immutable_projection(post_policy)
        == _apt_policy_immutable_projection(prepared_policy),
        "FAILURE_MUTATION_INPUT_REATTEST_INVALID",
        "evidence-validation",
        {"stage_cache_policy_unchanged": True},
        {"stage_cache_policy_unchanged": False},
    )
    validate_presenter_immutable_artifacts(
        artifact_root,
        controller_stage=controller_stage,
        stage_preinstall=pre_stage,
        policy_prepared=prepared_policy,
    )

    helper_environment = read_canonical_receipt_artifact(
        artifact_root, "presenter-helper-environment.v1.json"
    )
    require(
        helper_environment
        == {
            "environment": presenter_helper_environment(),
            "format":
                "expose-developer-presenter-helper-environment-v1",
            "helper_path_class": "ambient Ubuntu developer-control",
            **NONCREDIT_FIELDS,
        },
        "FAILURE_PRESENTER_HELPER_ENVIRONMENT_INVALID",
        "evidence-validation",
        {"exact_helper_environment": True},
        {"helper_environment": helper_environment},
    )

    control = read_canonical_receipt_artifact(
        artifact_root, "presenter-control.v2.json"
    )
    control_raw = read_canonical_receipt_artifact(
        artifact_root, "presenter-control-process.raw.v2.json"
    )
    require(
        control.get("process") == control_raw,
        "FAILURE_PRESENTER_CONTROL_PROCESS_JOIN_INVALID",
        "evidence-validation",
        {"raw_wrapper_equal": True},
        {"raw_wrapper_equal": False},
    )

    simulation_raw = read_canonical_receipt_artifact(
        artifact_root, "apt-simulation.raw.v2.json"
    )
    simulation = read_canonical_receipt_artifact(
        artifact_root, "apt-simulation.v2.json"
    )
    simulation_plan = parse_apt_plan(
        str(simulation_raw.get("stdout", "")).encode("utf-8"),
        identities,
    )
    require(
        simulation_raw.get("returncode") == 0
        and simulation
        == {
            "not_upgraded": simulation_plan.not_upgraded,
            "planned_count": len(simulation_plan.identities),
            "process": simulation_raw,
        },
        "FAILURE_APT_SIMULATION_JOIN_INVALID",
        "evidence-validation",
        {"raw_plan_wrapper_join": True},
        {"simulation": simulation},
    )

    dpkg_pre_raw = read_canonical_receipt_artifact(
        artifact_root, "dpkg-prestate.raw.v2.json"
    )
    dpkg_pre = read_canonical_receipt_artifact(
        artifact_root, "dpkg-prestate.v2.json"
    )
    before_state = parse_dpkg_state(
        str(dpkg_pre_raw.get("stdout", "")).encode("utf-8")
    )
    require(
        dpkg_pre_raw.get("returncode") == 0
        and dpkg_pre
        == {
            "installed_count": len(before_state),
            "process": dpkg_pre_raw,
        },
        "FAILURE_DPKG_PRESTATE_JOIN_INVALID",
        "evidence-validation",
        {"raw_parsed_wrapper_join": True},
        {"prestate": dpkg_pre},
    )
    validate_preexisting_generated_output_authority(
        read_canonical_receipt_artifact(
            artifact_root,
            "presenter-generated-preexisting-authority.v1.json",
        ),
        before_state,
    )
    dpkg_post_raw = read_canonical_receipt_artifact(
        artifact_root, "dpkg-poststate.raw.v2.json"
    )
    dpkg_post = read_canonical_receipt_artifact(
        artifact_root, "dpkg-poststate.v1.json"
    )
    after_state = parse_dpkg_state(
        str(dpkg_post_raw.get("stdout", "")).encode("utf-8")
    )
    expected_installed = [
        {
            "architecture": item.architecture,
            "package": item.package,
            "version": item.version,
        }
        for item in after_state
    ]
    dpkg_audit = read_canonical_receipt_artifact(
        artifact_root, "dpkg-audit.raw.v2.json"
    )
    require(
        dpkg_post_raw.get("returncode") == 0
        and dpkg_post
        == {
            "installed": expected_installed,
            "installed_count": len(after_state),
        }
        and dpkg_audit.get("returncode") == 0
        and dpkg_audit.get("stdout") == "",
        "FAILURE_DPKG_POSTMUTATION_JOIN_INVALID",
        "evidence-validation",
        {"poststate_parsed": True, "audit_clean": True},
        {"poststate": dpkg_post, "audit": dpkg_audit},
    )

    inventory = read_canonical_receipt_artifact(
        artifact_root, "presenter-path-inventory.v2.json"
    )
    declared_paths = tuple(inventory.get("paths", ()))
    require(
        declared_paths == tuple(payload_authority["archive_paths"]),
        "FAILURE_PRESENTER_PATH_AUTHORITY_JOIN_INVALID",
        "evidence-validation",
        {"tar_and_contents_path_unions": "exact"},
        {
            "tar_sha256": sha256_bytes(
                canonical_bytes(payload_authority["archive_paths"])
            ),
            "contents_sha256": sha256_bytes(
                canonical_bytes(declared_paths)
            ),
        },
    )
    generated_paths = tuple(
        sorted(
            rule["output"]["path"]
            for rule in generated_policy["rules"]
        )
    )
    audit_paths = tuple(sorted(set(declared_paths) | set(generated_paths)))
    pre_snapshot = validate_presenter_path_snapshot_evidence(
        read_canonical_receipt_artifact(
            artifact_root, "presenter-path-prestate.v1.json"
        ),
        expected_paths=audit_paths,
    )
    path_delta = validate_presenter_path_delta_evidence(
        read_canonical_receipt_artifact(
            artifact_root, "presenter-path-delta.v1.json"
        ),
        before=pre_snapshot,
        expected_paths=audit_paths,
    )
    baseline = validate_native_strong_scan_record(
        read_canonical_receipt_artifact(
            artifact_root, "native-prepresenter-baseline.v1.json"
        ),
        expected_phase="pre-presenter",
    )

    apt_raw_name = "apt-install.raw.v2.json"
    apt_valid_name = "apt-install.v2.json"
    recovery_name = "presenter-install-recovery.v1.json"
    apt_attempt = read_canonical_receipt_artifact(
        artifact_root, "apt-install-attempt.v2.json"
    )
    apt_unit = transaction_unit(transaction, "apt-install")
    apt_command = apt_argv(
        staged_controller_paths["apt_get"],
        identities,
        Path(str(prepared_stage["root"])),
        policy,
        simulate=False,
    )
    apt_environment = apt_context.get("apt_environment")
    require(
        isinstance(apt_environment, dict)
        and apt_attempt
        == {
            "argv": apt_command,
            "environment_sha256": sha256_bytes(
                canonical_bytes(
                    boundary_command_environment(
                        apt_environment, apt_unit
                    )
                )
            ),
            "format": "expose-developer-apt-install-attempt-v2",
            "state": "ARMED_PRE_EXECUTE",
            "unit": apt_unit,
        },
        "FAILURE_APT_INSTALL_ATTEMPT_INVALID",
        "evidence-validation",
        {"exact_pre_execute_attempt": True},
        {"attempt": apt_attempt},
    )
    if apt_raw_name not in names:
        tri_state_valid = (
            apt_valid_name not in names
            and recovery_name not in names
            and failure.get("code") in APT_INSTALL_PRE_RESULT_FAILURE_CODES
        )
    else:
        apt_raw = read_canonical_receipt_artifact(
            artifact_root, apt_raw_name
        )
        apt_exit = apt_raw.get("returncode")
        if apt_exit == 0:
            tri_state_valid = (
                apt_valid_name in names
                and recovery_name not in names
                and read_canonical_receipt_artifact(
                    artifact_root, apt_valid_name
                )
                == apt_raw
            )
        else:
            recovery = (
                read_canonical_receipt_artifact(
                    artifact_root, recovery_name
                )
                if recovery_name in names
                else None
            )
            tri_state_valid = (
                type(apt_exit) is int
                and apt_exit != 0
                and apt_valid_name not in names
                and recovery
                == {
                    "dirty_host_possible": True,
                    "disposition": (
                        "stop transaction; inspect retained dpkg poststate "
                        "and audit before any manual recovery"
                    ),
                    "dpkg_audit_available": True,
                    "dpkg_audit_exit": 0,
                    "dpkg_audit_stdout_sha256": sha256_bytes(b""),
                    "installation_exit": apt_exit,
                    "poststate_installed_count": len(after_state),
                    "prestate_installed_count": len(before_state),
                }
            )
    require(
        tri_state_valid,
        "FAILURE_APT_INSTALL_TRI_STATE_INVALID",
        "evidence-validation",
        {
            "states": [
                "no-result",
                "nonzero-result-with-recovery",
                "zero-result-with-identical-validation",
            ]
        },
        {
            "apt_raw": apt_raw_name in names,
            "apt_validated": apt_valid_name in names,
            "recovery": recovery_name in names,
        },
    )

    dirty = read_canonical_receipt_artifact(
        artifact_root, "presenter-dirty-host-state.v1.json"
    )
    post_presenter_union_reattested = (
        dirty.get("post_presenter_union_reattested")
        if isinstance(dirty, dict)
        else None
    )
    require(
        dirty
        == {
            "changed_path_evidence_complete": True,
            "collection_failures": [],
            "dirty_host_possible": True,
            "dpkg_audit_complete": True,
            "dpkg_poststate_complete": True,
            "disposition": (
                "presenter packages may remain installed or partially "
                "configured; preserve host for bounded recovery"
            ),
            "original_failure": dict(failure),
            "post_presenter_union_reattested":
                post_presenter_union_reattested,
            "v5_immutable_union_reattested": False,
        },
        "FAILURE_DIRTY_HOST_STATE_INVALID",
        "evidence-validation",
        {"complete_collectors_and_primary_join": True},
        {"dirty": dirty},
    )
    proof_names = {
        "native-postpresenter-superset-after-mutation.v1.json",
        "reattest-after-presenter-mutation.v1.json",
    }
    expected_proof_names = (
        proof_names if post_presenter_union_reattested else set()
    )
    require(
        type(post_presenter_union_reattested) is bool
        and names & proof_names == expected_proof_names,
        "FAILURE_POST_PRESENTER_REATTEST_SET_INVALID",
        "evidence-validation",
        {
            "post_presenter_union_reattested":
                post_presenter_union_reattested,
        },
        {
            "native_superset": (
                "native-postpresenter-superset-after-mutation.v1.json"
                in names
            ),
            "reattest": (
                "reattest-after-presenter-mutation.v1.json" in names
            ),
        },
    )
    generated_attestation = None
    if "presenter-generated-output-attestation.v1.json" in names:
        generated_attestation = (
            validate_generated_native_output_attestation(
                read_canonical_receipt_artifact(
                    artifact_root,
                    "presenter-generated-output-attestation.v1.json",
                ),
                payload_authority,
                entries,
                identities,
            )
        )
    require(
        not post_presenter_union_reattested
        or generated_attestation is not None,
        "FAILURE_POST_PRESENTER_GENERATED_ATTESTATION_MISSING",
        "evidence-validation",
        {"generated_attestation": post_presenter_union_reattested},
        {"generated_attestation": generated_attestation is not None},
    )
    if post_presenter_union_reattested:
        assert generated_attestation is not None
        validate_native_presenter_superset_evidence(
            read_canonical_receipt_artifact(
                artifact_root,
                "native-postpresenter-superset-after-mutation.v1.json",
            ),
            immutable_union=read_canonical_receipt_artifact(
                artifact_root,
                "reattest-after-presenter-mutation.v1.json",
            ),
            baseline_record=baseline,
            archive_declared_paths=declared_paths,
            audit_paths=audit_paths,
            path_prestate=pre_snapshot,
            path_delta=path_delta,
            presenter_entries=entries,
            presenter_identities=identities,
            payload_authority=payload_authority,
            generated_attestation=generated_attestation,
        )

    root_identity = read_canonical_receipt_artifact(
        artifact_root, "root-control-namespace.v1.json"
    )
    root_cleanup = read_canonical_receipt_artifact(
        artifact_root, "root-control-cleanup.v1.json"
    )
    require(
        root_identity.get("path") == str(root_control)
        and transaction_from_root_control(str(root_control)) == transaction
        and root_cleanup
        == {
            "identity": root_identity,
            "path": str(root_control),
            "removed": True,
        },
        "FAILURE_ROOT_CONTROL_CLEANUP_INVALID",
        "evidence-validation",
        {"creation_identity_removed": True},
        {"cleanup": root_cleanup},
    )
    workspace = read_canonical_receipt_artifact(
        artifact_root, "workspace.v1.json"
    )
    workspace_identities = workspace.get("identities")
    mutable_cleanup = read_canonical_receipt_artifact(
        artifact_root, "mutable-root-cleanup.v1.json"
    )
    cleanup_roots = mutable_cleanup.get("roots")
    require(
        isinstance(workspace_identities, list)
        and isinstance(cleanup_roots, list)
        and mutable_cleanup.get("status") == "PASS"
        and set(mutable_cleanup) == {"roots", "status"}
        and len(cleanup_roots) == len(workspace_identities)
        and all(
            isinstance(item, dict)
            and set(item) == {"identity", "removed"}
            and item.get("removed") is True
            for item in cleanup_roots
        )
        and sorted(
            canonical_bytes(item["identity"]) for item in cleanup_roots
        )
        == sorted(
            canonical_bytes(item) for item in workspace_identities
        ),
        "FAILURE_MUTABLE_ROOT_CLEANUP_INVALID",
        "evidence-validation",
        {"workspace_identities_removed_exactly_once": True},
        {"cleanup": mutable_cleanup},
    )


def validate_failure_artifact_joins(
    receipt: Mapping[str, Any],
    started: Mapping[str, Any],
    artifact_root: Path,
    artifact_names: Iterable[str],
    *,
    expected_expose_commit: str,
) -> None:
    """Bind a v1 blocker and any partial checkpoints without schema drift."""

    names = set(artifact_names)
    blocker = receipt.get("blocker")
    require(
        isinstance(blocker, dict)
        and blocker.get("retained_log") == "failure.v1.json"
        and "failure.v1.json" in names,
        "FAILURE_LOG_JOIN_INVALID",
        "evidence-validation",
        {"retained_log": "failure.v1.json"},
        {
            "blocker": blocker,
            "failure_log_present": "failure.v1.json" in names,
        },
    )
    assert isinstance(blocker, dict)
    failure = read_canonical_receipt_artifact(
        artifact_root, "failure.v1.json"
    )
    expected_failure = {
        key: blocker.get(key)
        for key in ("code", "expected", "observed", "phase")
    }
    expected_authority = authority_identity(expected_expose_commit)
    require(
        failure == expected_failure
        and started.get("authority") == expected_authority
        and receipt.get("authority") == expected_authority,
        "FAILURE_LOG_JOIN_INVALID",
        "evidence-validation",
        {
            "failure": expected_failure,
            "started_terminal_authority": expected_authority,
        },
        {
            "failure": failure,
            "started_authority": started.get("authority"),
            "terminal_authority": receipt.get("authority"),
        },
    )

    process_pairs = set(_failure_exit_stderr_pairs(failure["observed"]))
    process_artifacts: dict[str, Mapping[str, Any]] = {}
    for name in sorted(names):
        if not name.endswith(".json") or name in {
            "failure.v1.json",
            "receipt.v1.json",
            "started.v1.json",
        }:
            continue
        value = read_canonical_receipt_artifact(artifact_root, name)
        process = _boundary_process_from_artifact(value)
        if process is None:
            continue
        # @ref LLP 0151#routine-successor-transaction-binding — no ad-hoc
        # JSON envelope may smuggle a process around the closed role table.
        require(
            name in FAILURE_PROCESS_ARTIFACT_ROLES,
            "FAILURE_PROCESS_JOIN_INVALID",
            "evidence-validation",
            {"closed_process_artifact": sorted(FAILURE_PROCESS_ARTIFACT_ROLES)},
            {"artifact": name},
        )
        process_artifacts[name] = process
    primary_name = FAILURE_PRIMARY_PROCESS_ROUTES.get(
        (str(failure.get("code")), str(failure.get("phase")))
    )
    required_context_name = (
        FAILURE_REQUIRED_PROCESS_CONTEXT_ROUTES.get(
            (str(failure.get("code")), str(failure.get("phase")))
        )
    )
    if required_context_name is not None:
        require(
            required_context_name in process_artifacts,
            "FAILURE_PROCESS_JOIN_INVALID",
            "evidence-validation",
            {
                "code": failure.get("code"),
                "phase": failure.get("phase"),
                "required_process_context": required_context_name,
            },
            {"process_artifacts": sorted(process_artifacts)},
        )
    if primary_name is not None:
        primary_process = process_artifacts.get(primary_name)
        observed = failure.get("observed")
        observed_exit = (
            observed.get("exit") if isinstance(observed, dict) else None
        )
        observed_stderr = (
            observed.get("stderr_sha256")
            if isinstance(observed, dict)
            else None
        )
        primary_valid = (
            primary_process is not None
            and (
                type(observed_exit) is not int
                or primary_process.get("returncode") == observed_exit
            )
            and (
                not isinstance(observed_stderr, str)
                or primary_process.get("stderr_sha256")
                == observed_stderr
            )
        )
        require(
            primary_valid,
            "FAILURE_PROCESS_JOIN_INVALID",
            "evidence-validation",
            {
                "code": failure.get("code"),
                "phase": failure.get("phase"),
                "primary_artifact": primary_name,
                "primary_exit_stderr_join": True,
            },
            {
                "artifact_present": primary_process is not None,
                "observed_exit": observed_exit,
                "observed_stderr_sha256": observed_stderr,
                "process_exit": (
                    primary_process.get("returncode")
                    if primary_process is not None
                    else None
                ),
                "process_stderr_sha256": (
                    primary_process.get("stderr_sha256")
                    if primary_process is not None
                    else None
                ),
            },
        )
    elif (
        required_context_name is None
        and process_pairs
        and process_artifacts
    ):
        fail(
            "FAILURE_PROCESS_ROUTE_MISSING",
            "evidence-validation",
            {
                "explicit_code_phase_route": True,
                "code": failure.get("code"),
                "phase": failure.get("phase"),
            },
            {
                "process_artifacts": sorted(process_artifacts),
                "exit_stderr_pairs": sorted(process_pairs),
            },
        )
    matched_processes = [
        (name, process)
        for name, process in sorted(process_artifacts.items())
        if (
            process.get("returncode"),
            process.get("stderr_sha256"),
        )
        in process_pairs
    ]
    require(
        primary_name is None
        or not process_pairs
        or any(name == primary_name for name, _ in matched_processes),
        "FAILURE_PROCESS_JOIN_INVALID",
        "evidence-validation",
        {
            "exit_stderr_pairs": sorted(process_pairs),
            "primary_matching_process": primary_name,
        },
        {"matching_artifacts": [name for name, _ in matched_processes]},
    )
    processes_to_validate = sorted(process_artifacts.items())
    controller: Mapping[str, Any] | None = None
    root_control: Path | None = None
    transaction: str | None = None
    apt_context: dict[str, Any] | None = None
    control_context: dict[str, Any] | None = None
    if processes_to_validate:
        require(
            {
                "controller-identities.v1.json",
                "root-control-namespace.v1.json",
            }
            <= names,
            "FAILURE_PROCESS_JOIN_INVALID",
            "evidence-validation",
            {
                "controller_identity_present": True,
                "transaction_root_present": True,
            },
            {"artifacts": sorted(names)},
        )
        controller = read_canonical_receipt_artifact(
            artifact_root, "controller-identities.v1.json"
        )
        controller_python = controller.get("python")
        root_control, transaction = validate_root_control_namespace_evidence(
            read_canonical_receipt_artifact(
                artifact_root, "root-control-namespace.v1.json"
            )
        )
        control_process_present = any(
            name.startswith("presenter-control")
            for name, _ in processes_to_validate
        )
        if control_process_present:
            control_required = {
                "presenter-controllers.v2.json",
                "presenter-stage.v2.json",
                "workspace.v1.json",
            }
            require(
                control_required <= names,
                "FAILURE_CONTROL_CONTEXT_INCOMPLETE",
                "evidence-validation",
                {"required_artifacts": sorted(control_required)},
                {"missing": sorted(control_required - names)},
            )
            control_manifest_raw = verify_identity(
                REPOSITORY_ROOT / PRESENTER_MANIFEST,
                PRESENTER_MANIFEST_SIZE,
                PRESENTER_MANIFEST_SHA256,
                "presenter manifest",
            )
            _, control_entries = parse_presenter_manifest(
                control_manifest_raw
            )
            control_stage = validate_presenter_stage_evidence(
                read_canonical_receipt_artifact(
                    artifact_root, "presenter-stage.v2.json"
                ),
                control_entries,
                expected_nlink=1,
            )
            require(
                Path(str(control_stage["root"])).parent == root_control,
                "FAILURE_CONTROL_TRANSACTION_ROOT_INVALID",
                "evidence-validation",
                {"root_control": str(root_control)},
                {"stage_root": control_stage.get("root")},
            )
            control_stage_evidence = read_canonical_receipt_artifact(
                artifact_root, "presenter-controllers.v2.json"
            )
            control_paths = validate_presenter_controller_stage_evidence(
                control_stage_evidence,
                root_control=root_control,
                controller=controller,
            )
            control_workspace = read_canonical_receipt_artifact(
                artifact_root, "workspace.v1.json"
            ).get("paths")
            require(
                isinstance(control_workspace, dict)
                and isinstance(control_workspace.get("workspace"), str),
                "FAILURE_CONTROL_CONTEXT_INCOMPLETE",
                "evidence-validation",
                {"workspace_path": True},
                {"workspace": control_workspace},
            )
            control_context = {
                "controller_paths": control_paths,
                "stage_root": Path(str(control_stage["root"])),
                "workspace": Path(str(control_workspace["workspace"])),
            }
        package_process_present = any(
            name.startswith(("apt-", "dpkg-"))
            for name, _ in processes_to_validate
        )
        if package_process_present:
            # @ref LLP 0151#routine-successor-transaction-binding — a blocker
            # cannot self-authorize from apt's recorded argv: reconstruct the
            # manifest, inode cache, startup policy, and child environment.
            required = {
                "apt-policy.v2.json",
                "presenter-apt-cache.v1.json",
                "presenter-control.v2.json",
                "presenter-controllers.v2.json",
                "presenter-environment.v2.json",
                "presenter-path-inventory.v2.json",
                "presenter-stage.v2.json",
                "workspace.v1.json",
            }
            require(
                required <= names,
                "FAILURE_APT_CONTEXT_INCOMPLETE",
                "evidence-validation",
                {"required_artifacts": sorted(required)},
                {"missing": sorted(required - names)},
            )
            manifest_raw = verify_identity(
                REPOSITORY_ROOT / PRESENTER_MANIFEST,
                PRESENTER_MANIFEST_SIZE,
                PRESENTER_MANIFEST_SHA256,
                "presenter manifest",
            )
            _, entries = parse_presenter_manifest(manifest_raw)
            stage = validate_presenter_stage_evidence(
                read_canonical_receipt_artifact(
                    artifact_root, "presenter-stage.v2.json"
                ),
                entries,
                expected_nlink=1,
            )
            stage_root_control = Path(str(stage["root"])).parent
            require(
                stage_root_control == root_control,
                "FAILURE_APT_TRANSACTION_ROOT_INVALID",
                "evidence-validation",
                {"root_control": str(root_control)},
                {"stage_root_control": str(stage_root_control)},
            )
            cache_root = root_control / "apt-cache"
            controller_stage = read_canonical_receipt_artifact(
                artifact_root, "presenter-controllers.v2.json"
            )
            staged_controller_paths = (
                validate_presenter_controller_stage_evidence(
                    controller_stage,
                    root_control=root_control,
                    controller=controller,
                )
            )
            policy = AptPolicyPaths(
                archives=cache_root / "archives",
                bootstrap=cache_root / "policy" / "bootstrap.conf",
                config=cache_root / "policy" / "apt.conf",
                config_parts=cache_root / "policy" / "apt.conf.d",
                dpkg=staged_controller_paths["dpkg"],
                lists=cache_root / "lists",
                log=cache_root / "log",
                netrc=cache_root / "policy" / "auth.conf",
                netrc_parts=cache_root / "policy" / "auth.conf.d",
                preferences=cache_root / "policy" / "preferences",
                preferences_parts=cache_root / "policy" / "preferences.d",
                sources=cache_root / "policy" / "sources.list",
                source_parts=cache_root / "policy" / "sources.list.d",
            )
            prepared_cache = validate_success_apt_cache_artifact(
                read_canonical_receipt_artifact(
                    artifact_root, "presenter-apt-cache.v1.json"
                ),
                stage=stage,
                entries=entries,
                archive_path=policy.archives,
                state="prepared",
            )
            prepared_policy = validate_success_apt_policy_artifact(
                read_canonical_receipt_artifact(
                    artifact_root, "apt-policy.v2.json"
                ),
                policy=policy,
                state="prepared",
            )
            control = read_canonical_receipt_artifact(
                artifact_root, "presenter-control.v2.json"
            )
            report = validate_presenter_control_report_authority(
                control.get("report"),
                phase="evidence-validation",
            )
            raw_identities = (
                report.get("identities")
                if isinstance(report, dict)
                else None
            )
            identities = (
                tuple(
                    sorted(
                        PackageIdentity(
                            package=item["package"],
                            version=item["version"],
                            architecture=item["architecture"],
                            filename=item["filename"],
                        )
                        for item in raw_identities
                        if isinstance(item, dict)
                        and set(item)
                        == {
                            "architecture",
                            "filename",
                            "package",
                            "version",
                        }
                    )
                )
                if isinstance(raw_identities, list)
                else ()
            )
            entry_names = {entry.filename for entry in entries}
            payload_authority = (
                validate_presenter_native_payload_authority(
                    report.get("native_payload_authority")
                    if isinstance(report, dict)
                    else None,
                    entries,
                )
            )
            generated_control_authority = (
                validate_reviewed_generated_control_members(
                    report.get("generated_control_members")
                    if isinstance(report, dict)
                    else None,
                    entries,
                )
            )
            require(
                isinstance(report, dict)
                and set(report)
                == {
                    "declared_path_inventory",
                    "format",
                    "generated_control_members",
                    "helper_environment",
                    "identities",
                    "native_payload_authority",
                    "status",
                }
                and report.get("format")
                == "expose-developer-presenter-control-identities-v3"
                and report.get("status") == "PASS"
                and report.get("helper_environment")
                == {
                    "environment": presenter_helper_environment(),
                    "helper_path_class":
                        "ambient Ubuntu developer-control",
                    **NONCREDIT_FIELDS,
                }
                and len(identities) == PRESENTER_ENTRY_COUNT
                and {item.filename for item in identities} == entry_names
                and len({item.package for item in identities})
                == PRESENTER_ENTRY_COUNT
                and all(
                    apt_cache_filename(item) == item.filename
                    for item in identities
                )
                and payload_authority
                == report.get("native_payload_authority")
                and generated_control_authority
                == report.get("generated_control_members"),
                "FAILURE_APT_CONTROL_INVALID",
                "evidence-validation",
                {"fixed_control_identities": PRESENTER_ENTRY_COUNT},
                {"identities": len(identities)},
            )
            declared_paths = validate_presenter_declared_path_inventory(
                report.get("declared_path_inventory")
                if isinstance(report, dict)
                else None,
                entries,
            )
            require(
                read_canonical_receipt_artifact(
                    artifact_root, "presenter-path-inventory.v2.json"
                )
                == report.get("declared_path_inventory")
                and tuple(
                    report["declared_path_inventory"].get("paths", ())
                )
                == declared_paths,
                "FAILURE_APT_CONTROL_INVALID",
                "evidence-validation",
                {"declared_path_inventory_join": True},
                {"declared_path_inventory_join": False},
            )
            standalone_payload = (
                validate_presenter_native_payload_authority(
                    read_canonical_receipt_artifact(
                        artifact_root,
                        "presenter-native-payload-authority.v1.json",
                    ),
                    entries,
                )
            )
            standalone_controls = (
                validate_reviewed_generated_control_members(
                    read_canonical_receipt_artifact(
                        artifact_root,
                        "presenter-generated-control-authority.v1.json",
                    ),
                    entries,
                )
            )
            generated_policy = validate_generated_native_output_policy(
                read_canonical_receipt_artifact(
                    artifact_root,
                    "presenter-generated-output-policy.v1.json",
                )
            )
            require(
                standalone_payload == payload_authority
                and standalone_controls == generated_control_authority
                and tuple(payload_authority["archive_paths"])
                == declared_paths,
                "FAILURE_PRESENTER_AUTHORITY_JOIN_INVALID",
                "evidence-validation",
                {
                    "standalone_control_authorities": "exact",
                    "tar_and_contents_path_unions": "exact",
                },
                {
                    "payload_join":
                        standalone_payload == payload_authority,
                    "control_join":
                        standalone_controls == generated_control_authority,
                    "path_join": (
                        tuple(payload_authority["archive_paths"])
                        == declared_paths
                    ),
                },
            )
            package_environment = presenter_package_environment()
            apt_environment = {
                **package_environment,
                "APT_CONFIG": str(policy.bootstrap),
            }
            environment_evidence = read_canonical_receipt_artifact(
                artifact_root, "presenter-environment.v2.json"
            )
            workspace_evidence = read_canonical_receipt_artifact(
                artifact_root, "workspace.v1.json"
            )
            workspace_paths = workspace_evidence.get("paths")
            require(
                environment_evidence
                == {
                    "apt_environment": apt_environment,
                    "complete_exec_set_observed": False,
                    "environment": package_environment,
                    "maintainer_script_path_class":
                        "ambient Ubuntu developer-control",
                }
                and isinstance(workspace_paths, dict)
                and isinstance(workspace_paths.get("workspace"), str),
                "FAILURE_APT_ENVIRONMENT_INVALID",
                "evidence-validation",
                {"apt_environment": apt_environment},
                {"environment": environment_evidence},
            )
            install_present = any(
                name.startswith("apt-install")
                for name, _ in processes_to_validate
            )
            if install_present:
                pre_required = {
                    "apt-policy-preinstall.v2.json",
                    "presenter-apt-cache-preinstall.v1.json",
                    "presenter-stage-preinstall.v2.json",
                }
                require(
                    pre_required <= names,
                    "FAILURE_APT_CONTEXT_INCOMPLETE",
                    "evidence-validation",
                    {"required_artifacts": sorted(pre_required)},
                    {"missing": sorted(pre_required - names)},
                )
                pre_stage = validate_presenter_stage_evidence(
                    read_canonical_receipt_artifact(
                        artifact_root,
                        "presenter-stage-preinstall.v2.json",
                    ),
                    entries,
                    expected_nlink=2,
                )
                pre_cache = validate_success_apt_cache_artifact(
                    read_canonical_receipt_artifact(
                        artifact_root,
                        "presenter-apt-cache-preinstall.v1.json",
                    ),
                    stage=stage,
                    entries=entries,
                    archive_path=policy.archives,
                    state="post-simulation-preinstall",
                )
                pre_policy = validate_success_apt_policy_artifact(
                    read_canonical_receipt_artifact(
                        artifact_root, "apt-policy-preinstall.v2.json"
                    ),
                    policy=policy,
                    state="post-simulation-preinstall",
                )
                require(
                    _stage_artifact_without_nlink(pre_stage)
                    == _stage_artifact_without_nlink(stage)
                    and _cache_artifact_without_state(pre_cache)
                    == _cache_artifact_without_state(prepared_cache)
                    and _apt_policy_immutable_projection(pre_policy)
                    == _apt_policy_immutable_projection(prepared_policy),
                    "FAILURE_APT_PREINSTALL_JOIN_INVALID",
                    "evidence-validation",
                    {"unchanged_preinstall_inputs": True},
                    {"unchanged_preinstall_inputs": False},
                )
                if "presenter-stage-postinstall.v2.json" in names:
                    post_stage = validate_presenter_stage_evidence(
                        read_canonical_receipt_artifact(
                            artifact_root,
                            "presenter-stage-postinstall.v2.json",
                        ),
                        entries,
                        expected_nlink=2,
                    )
                    require(
                        post_stage == pre_stage,
                        "FAILURE_APT_POSTINSTALL_JOIN_INVALID",
                        "evidence-validation",
                        {"stage_unchanged": True},
                        {"stage_unchanged": False},
                    )
                if "presenter-apt-cache-poststate.v1.json" in names:
                    post_cache = validate_success_apt_cache_artifact(
                        read_canonical_receipt_artifact(
                            artifact_root,
                            "presenter-apt-cache-poststate.v1.json",
                        ),
                        stage=stage,
                        entries=entries,
                        archive_path=policy.archives,
                        state="post-install",
                    )
                    require(
                        post_cache.get("archive_identity")
                        == prepared_cache.get("archive_identity")
                        and post_cache.get("records")
                        == prepared_cache.get("records"),
                        "FAILURE_APT_POSTINSTALL_JOIN_INVALID",
                        "evidence-validation",
                        {"cache_unchanged": True},
                        {"cache_unchanged": False},
                    )
                if "apt-policy-poststate.v2.json" in names:
                    post_policy = validate_success_apt_policy_artifact(
                        read_canonical_receipt_artifact(
                            artifact_root,
                            "apt-policy-poststate.v2.json",
                        ),
                        policy=policy,
                        state="post-install",
                    )
                    require(
                        _apt_policy_immutable_projection(post_policy)
                        == _apt_policy_immutable_projection(
                            prepared_policy
                        ),
                        "FAILURE_APT_POSTINSTALL_JOIN_INVALID",
                        "evidence-validation",
                        {"policy_unchanged": True},
                        {"policy_unchanged": False},
                    )
            apt_context = {
                "controller_stage": controller_stage,
                "entries": entries,
                "apt_environment": apt_environment,
                "identities": identities,
                "generated_policy": generated_policy,
                "package_environment": package_environment,
                "payload_authority": payload_authority,
                "policy": policy,
                "prepared_cache": prepared_cache,
                "prepared_policy": prepared_policy,
                "prepared_stage": stage,
                "stage_root": Path(str(stage["root"])),
                "staged_controller_paths": staged_controller_paths,
                "workspace": Path(str(workspace_paths["workspace"])),
            }
            control_context = {
                "controller_paths": staged_controller_paths,
                "stage_root": Path(str(stage["root"])),
                "workspace": Path(str(workspace_paths["workspace"])),
            }
        build_role_artifacts = {
            "build-user-access.raw.v2.json",
            "build-user-access.v2.json",
            "cargo-build.v2.json",
            "cargo-metadata.v2.json",
            "self-checks-process.v2.json",
            "session-a-process.v2.json",
            "session-b-process.v2.json",
        }
        build_paths: dict[str, Any] | None = None
        build_owner: dict[str, Any] | None = None
        build_environment: dict[str, str] | None = None
        build_toolchain: dict[str, Any] | None = None
        build_input_locators: dict[str, str] | None = None
        if set(process_artifacts) & build_role_artifacts:
            require(
                {"build-environment.v1.json", "workspace.v1.json"} <= names,
                "FAILURE_BUILD_CONTEXT_INCOMPLETE",
                "evidence-validation",
                {
                    "required_artifacts": [
                        "build-environment.v1.json",
                        "workspace.v1.json",
                    ]
                },
                {
                    "missing": sorted(
                        {
                            "build-environment.v1.json",
                            "workspace.v1.json",
                        }
                        - names
                    )
                },
            )
            (
                _,
                build_paths,
                build_owner,
                build_environment,
                build_toolchain,
            ) = validate_recorded_build_context(artifact_root)
        if set(process_artifacts) & {
            "build-user-access.raw.v2.json",
            "build-user-access.v2.json",
        }:
            require(
                "build-input-locators.v1.json" in names,
                "FAILURE_BUILD_CONTEXT_INCOMPLETE",
                "evidence-validation",
                {"build-input-locators.v1.json": True},
                {"build-input-locators.v1.json": False},
            )
            build_input_locators = validate_build_input_locators(
                artifact_root,
                expected_expose_commit=expected_expose_commit,
            )
        binary_context: dict[str, Any] | None = None
        if set(process_artifacts) & {
            "self-checks-process.v2.json",
            "session-a-process.v2.json",
            "session-b-process.v2.json",
        }:
            require(
                "binary.v1.json" in names,
                "FAILURE_BINARY_CONTEXT_INCOMPLETE",
                "evidence-validation",
                {"binary.v1.json": True},
                {"binary.v1.json": False},
            )
            binary_context = read_canonical_receipt_artifact(
                artifact_root, "binary.v1.json"
            )
        presenter_tools_context: dict[str, Any] | None = None
        if "session-b-process.v2.json" in process_artifacts:
            require(
                "presenter-tool-identities.v1.json" in names,
                "FAILURE_SESSION_B_CONTEXT_INCOMPLETE",
                "evidence-validation",
                {"presenter-tool-identities.v1.json": True},
                {"presenter-tool-identities.v1.json": False},
            )
            presenter_tools_context = read_canonical_receipt_artifact(
                artifact_root, "presenter-tool-identities.v1.json"
            )
        for name, process in processes_to_validate:
            unit = process.get("unit")
            argv = process.get("argv")
            returncode = process.get("returncode")
            stdout = str(process.get("stdout", "")).encode("utf-8")
            stderr = str(process.get("stderr", "")).encode("utf-8")
            require(
                isinstance(unit, str)
                and UNIT_PATTERN.fullmatch(unit) is not None
                and isinstance(argv, list)
                and type(returncode) is int
                and process.get("stdout_sha256") == sha256_bytes(stdout)
                and process.get("stderr_sha256") == sha256_bytes(stderr),
                "FAILURE_PROCESS_JOIN_INVALID",
                "evidence-validation",
                {"artifact": name, "process_hash_unit_join": True},
                {"artifact": name, "unit": unit},
            )
            assert isinstance(unit, str)
            assert isinstance(argv, list)
            assert isinstance(returncode, int)
            role = FAILURE_PROCESS_ARTIFACT_ROLES.get(name)
            # @ref LLP 0151#routine-successor-transaction-binding — blocker
            # process roles derive from one root token and a closed role table;
            # a canonical-looking suffix from another transaction is fatal.
            require(
                role is not None
                and unit == transaction_unit(transaction, role[0]),
                "FAILURE_PROCESS_JOIN_INVALID",
                "evidence-validation",
                {
                    "artifact": name,
                    "closed_process_role": True,
                },
                {
                    "artifact": name,
                    "unit": unit,
                },
            )
            assert role is not None
            expected_argv: list[str] | None = None
            expected_environment: Mapping[str, str] | None = None
            if name.startswith("build-user-access"):
                require(
                    isinstance(build_paths, dict)
                    and isinstance(build_owner, dict)
                    and isinstance(build_toolchain, dict)
                    and isinstance(build_input_locators, dict)
                    and isinstance(controller_python, dict)
                    and isinstance(controller_python.get("path"), str),
                    "FAILURE_BUILD_CONTEXT_INCOMPLETE",
                    "evidence-validation",
                    {"access_context": True},
                    {"access_context": False},
                )
                assert isinstance(build_paths, dict)
                assert isinstance(build_owner, dict)
                assert isinstance(build_toolchain, dict)
                assert isinstance(build_input_locators, dict)
                assert isinstance(controller_python, dict)
                controller_git = (
                    controller.get("git")
                    if isinstance(controller, Mapping)
                    else None
                )
                require(
                    isinstance(controller_git, dict)
                    and build_input_locators["git"]
                    == controller_git.get("path"),
                    "FAILURE_BUILD_CONTEXT_INCOMPLETE",
                    "evidence-validation",
                    {"git_locator_controller_join": True},
                    {
                        "git_locator": build_input_locators["git"],
                        "git_controller": controller_git,
                    },
                )
                expected_argv = [
                    str(controller_python["path"]),
                    "-I",
                    str(SCRIPT_PATH),
                    "_build-user-probe",
                    "--expose-root",
                    build_input_locators["expose_root"],
                    "--exact-root",
                    build_input_locators["exact_root"],
                    "--cargo-cas-root",
                    build_input_locators["cargo_cas_root"],
                    "--native-cas-root",
                    build_input_locators["native_cas_root"],
                    "--git",
                    build_input_locators["git"],
                    "--expected-expose-commit",
                    build_input_locators["expected_expose_commit"],
                ]
                expected_environment = {
                    "GIT_CONFIG_GLOBAL": "/dev/null",
                    "GIT_CONFIG_NOSYSTEM": "1",
                    "HOME": str(build_paths["workspace"]),
                    "LANG": "C",
                    "LC_ALL": "C",
                    "PATH": "",
                    "PYTHONDONTWRITEBYTECODE": "1",
                    "TZ": "UTC",
                }
                if name == "build-user-access.v2.json":
                    wrapper = read_canonical_receipt_artifact(
                        artifact_root, name
                    )
                    report = wrapper.get("report")
                    require(
                        wrapper.get("process") == process
                        and report
                        == {
                            "effective_gid": build_owner["gid"],
                            "effective_uid": build_owner["uid"],
                            "format":
                                "exact-developer-build-user-access-v1",
                            "status": "PASS",
                            "toolchain": build_toolchain,
                        }
                        and process.get("returncode") == 0
                        and str(process.get("stdout", "")).encode("utf-8")
                        == canonical_bytes(report),
                        "FAILURE_BUILD_USER_ACCESS_WRAPPER_INVALID",
                        "evidence-validation",
                        {"raw_report_owner_toolchain_join": True},
                        {"wrapper": wrapper},
                    )
            elif name == "cargo-metadata.v2.json":
                require(
                    isinstance(build_paths, dict)
                    and isinstance(build_environment, dict)
                    and isinstance(build_toolchain, dict)
                    and isinstance(build_toolchain.get("paths"), dict),
                    "FAILURE_BUILD_CONTEXT_INCOMPLETE",
                    "evidence-validation",
                    {"metadata_context": True},
                    {"metadata_context": False},
                )
                expected_argv = cargo_metadata_argv(
                    Path(str(build_toolchain["paths"]["cargo"])),
                    Path(str(build_paths["manifest"])),
                )
                expected_environment = build_environment
            elif name == "cargo-build.v2.json":
                require(
                    isinstance(build_paths, dict)
                    and isinstance(build_environment, dict)
                    and isinstance(build_toolchain, dict)
                    and isinstance(build_toolchain.get("paths"), dict),
                    "FAILURE_BUILD_CONTEXT_INCOMPLETE",
                    "evidence-validation",
                    {"build_context": True},
                    {"build_context": False},
                )
                expected_argv = cargo_build_argv(
                    Path(str(build_toolchain["paths"]["cargo"])),
                    Path(str(build_paths["manifest"])),
                )
                expected_environment = build_environment
            elif name == "self-checks-process.v2.json":
                require(
                    isinstance(build_paths, dict)
                    and isinstance(binary_context, dict)
                    and isinstance(binary_context.get("path"), str),
                    "FAILURE_BINARY_CONTEXT_INCOMPLETE",
                    "evidence-validation",
                    {"self_check_context": True},
                    {"self_check_context": False},
                )
                expected_argv = fixed_integration_argv(
                    Path(str(binary_context["path"])), "self-checks"
                )
                expected_environment = {
                    "HOME": str(build_paths["workspace"]),
                    "LANG": "C",
                    "LC_ALL": "C",
                    "PATH": "",
                    "TZ": "UTC",
                }
            elif name == "session-a-process.v2.json":
                require(
                    isinstance(build_paths, dict)
                    and isinstance(binary_context, dict)
                    and isinstance(binary_context.get("path"), str),
                    "FAILURE_BINARY_CONTEXT_INCOMPLETE",
                    "evidence-validation",
                    {"session_a_context": True},
                    {"session_a_context": False},
                )
                expected_argv = fixed_integration_argv(
                    Path(str(binary_context["path"])), "automated"
                )
                expected_environment = {
                    "HOME": str(build_paths["workspace"]),
                    "LANG": "C",
                    "LC_ALL": "C",
                    "PATH": "",
                    "TZ": "UTC",
                }
            elif name == "session-b-process.v2.json":
                require(
                    isinstance(build_paths, dict)
                    and isinstance(binary_context, dict)
                    and isinstance(binary_context.get("path"), str)
                    and isinstance(presenter_tools_context, dict)
                    and isinstance(
                        presenter_tools_context.get("xdpyinfo"), dict
                    )
                    and isinstance(
                        presenter_tools_context["xdpyinfo"].get("path"), str
                    )
                    and isinstance(controller_python, dict)
                    and isinstance(controller_python.get("path"), str)
                    and isinstance(root_control, Path),
                    "FAILURE_SESSION_B_CONTEXT_INCOMPLETE",
                    "evidence-validation",
                    {"session_b_context": True},
                    {"session_b_context": False},
                )
                session_b_shape = (
                    len(argv) == 18
                    and argv[:4]
                    == [
                        str(controller_python["path"]),
                        "-I",
                        str(SCRIPT_PATH),
                        "_session-b-child",
                    ]
                    and argv[4::2]
                    == [
                        "--binary",
                        "--display",
                        "--home",
                        "--run-nonce",
                        "--xdpyinfo",
                        "--xauthority",
                        "--wrong-xauthority",
                    ]
                )
                display = argv[7] if session_b_shape else None
                nonce = argv[11] if session_b_shape else None
                expected_argv = (
                    [
                        str(controller_python["path"]),
                        "-I",
                        str(SCRIPT_PATH),
                        "_session-b-child",
                        "--binary",
                        str(binary_context["path"]),
                        "--display",
                        str(display),
                        "--home",
                        str(build_paths["workspace"]),
                        "--run-nonce",
                        str(nonce),
                        "--xdpyinfo",
                        str(presenter_tools_context["xdpyinfo"]["path"]),
                        "--xauthority",
                        str(root_control / "Xauthority"),
                        "--wrong-xauthority",
                        str(root_control / "wrong-Xauthority"),
                    ]
                    if session_b_shape
                    else []
                )
                require(
                    session_b_shape
                    and isinstance(display, str)
                    and DISPLAY_PATTERN.fullmatch(display) is not None
                    and isinstance(nonce, str)
                    and re.fullmatch(r"[0-9a-f]{64}", nonce) is not None
                    and argv == expected_argv,
                    "FAILURE_PROCESS_JOIN_INVALID",
                    "evidence-validation",
                    {"artifact": name, "fixed_session_b_child": True},
                    {"argv": argv},
                )
                expected_environment = {
                    "DISPLAY": str(display),
                    "HOME": str(build_paths["workspace"]),
                    "LANG": "C",
                    "LC_ALL": "C",
                    "PATH": "",
                    "TZ": "UTC",
                    "XAUTHORITY": str(root_control / "Xauthority"),
                }
            elif name.startswith("apt-"):
                require(
                    apt_context is not None
                    and isinstance(
                        apt_context.get("staged_controller_paths"), dict
                    ),
                    "FAILURE_APT_CONTEXT_INCOMPLETE",
                    "evidence-validation",
                    {"apt_context": True},
                    {"apt_context": apt_context is not None},
                )
                assert apt_context is not None
                expected_argv = apt_argv(
                    apt_context["staged_controller_paths"]["apt_get"],
                    apt_context["identities"],
                    apt_context["stage_root"],
                    apt_context["policy"],
                    simulate=name.startswith("apt-simulation"),
                )
                expected_environment = apt_context["apt_environment"]
            elif name.startswith("dpkg-prestate"):
                require(
                    apt_context is not None,
                    "FAILURE_APT_CONTEXT_INCOMPLETE",
                    "evidence-validation",
                    {"apt_context": True},
                    {"apt_context": False},
                )
                assert apt_context is not None
                expected_argv = dpkg_query_argv(
                    apt_context["staged_controller_paths"]["dpkg_query"]
                )
                expected_environment = apt_context["package_environment"]
            elif name.startswith("dpkg-poststate"):
                require(
                    apt_context is not None,
                    "FAILURE_APT_CONTEXT_INCOMPLETE",
                    "evidence-validation",
                    {"apt_context": True},
                    {"apt_context": False},
                )
                assert apt_context is not None
                expected_argv = dpkg_query_argv(
                    apt_context["staged_controller_paths"]["dpkg_query"]
                )
                expected_environment = apt_context["package_environment"]
            elif name.startswith("dpkg-audit"):
                require(
                    apt_context is not None,
                    "FAILURE_APT_CONTEXT_INCOMPLETE",
                    "evidence-validation",
                    {"apt_context": True},
                    {"apt_context": False},
                )
                assert apt_context is not None
                expected_argv = [
                    str(apt_context["staged_controller_paths"]["dpkg"]),
                    "--audit",
                ]
                expected_environment = apt_context["package_environment"]
            elif name.startswith("presenter-control"):
                require(
                    control_context is not None
                    and isinstance(controller_python, dict)
                    and isinstance(controller_python.get("path"), str),
                    "FAILURE_APT_CONTEXT_INCOMPLETE",
                    "evidence-validation",
                    {"control_context": True, "controller_python": True},
                    {"control_context": control_context is not None},
                )
                assert control_context is not None
                assert isinstance(controller_python, dict)
                expected_argv = [
                    str(controller_python["path"]),
                    "-I",
                    str(SCRIPT_PATH),
                    "_presenter-control-probe",
                    "--expose-root",
                    str(REPOSITORY_ROOT),
                    "--staged-root",
                    str(control_context["stage_root"]),
                    "--dpkg-deb",
                    str(
                        control_context["controller_paths"]["dpkg_deb"]
                    ),
                ]
                expected_environment = {
                    "HOME": str(control_context["workspace"]),
                    "LANG": "C",
                    "LC_ALL": "C",
                    "PATH": "",
                    "PYTHONDONTWRITEBYTECODE": "1",
                    "TZ": "UTC",
                }
            require(
                expected_argv is not None
                and expected_environment is not None,
                "FAILURE_PROCESS_JOIN_INVALID",
                "evidence-validation",
                {"artifact": name, "exact_argv_environment_route": True},
                {
                    "artifact": name,
                    "argv_route": expected_argv is not None,
                    "environment_route": expected_environment is not None,
                },
            )
            assert expected_argv is not None
            assert expected_environment is not None
            validate_offline_boundary_evidence(
                process,
                unit=unit,
                controller_python=controller_python,
                expected_argv=expected_argv,
                expected_returncode=returncode,
                expected_unit_user=role[1],
                expected_environment=expected_environment,
                immutable_protection=role[2],
            )
    mutation_armed = "presenter-path-prestate.v1.json" in names
    if mutation_armed:
        require(
            isinstance(controller, Mapping)
            and isinstance(root_control, Path)
            and isinstance(transaction, str)
            and isinstance(apt_context, dict),
            "FAILURE_MUTATION_CONTEXT_INVALID",
            "evidence-validation",
            {"process_and_package_context": True},
            {
                "controller": controller is not None,
                "root_control": root_control is not None,
                "transaction": transaction,
                "apt_context": apt_context is not None,
            },
        )
        assert controller is not None
        assert root_control is not None
        assert transaction is not None
        assert apt_context is not None
        validate_mutation_failure_closure(
            artifact_root=artifact_root,
            names=names,
            failure=failure,
            controller=controller,
            root_control=root_control,
            transaction=transaction,
            apt_context=apt_context,
        )
    else:
        unexpected_mutation = sorted(
            MUTATION_ONLY_FAILURE_ARTIFACTS & names
        )
        require(
            not unexpected_mutation,
            "FAILURE_MUTATION_PRESTATE_MISSING",
            "evidence-validation",
            {"mutation_only_artifacts": []},
            {"mutation_only_artifacts": unexpected_mutation},
        )
    if blocker.get("code") in {
        "SELF_CHECKS_FAILED",
        "SELF_CHECK_REPORT_INVALID",
    }:
        self_check_matches = (
            [process_artifacts["self-checks-process.v2.json"]]
            if "self-checks-process.v2.json" in process_artifacts
            else []
        )
        require(
            len(self_check_matches) == 1
            and "binary.v1.json" in names
            and "controller-identities.v1.json" in names
            and "self-checks-report.v1.json" not in names
            and "reattest-after-self-checks.v1.json" not in names,
            "FAILURE_PROCESS_JOIN_INVALID",
            "evidence-validation",
            {
                "artifact": "self-checks-process.v2.json",
                "binary_and_controller": True,
                "completed_report_or_post_success_reattest": False,
            },
            {
                "artifacts": sorted(names),
                "matching_artifacts": [name for name, _ in matched_processes],
            },
        )
        binary = read_canonical_receipt_artifact(
            artifact_root, "binary.v1.json"
        )
        self_check_process = self_check_matches[0]
        self_check_unit = self_check_process.get("unit")
        require(
            isinstance(self_check_unit, str)
            and isinstance(transaction, str)
            and self_check_unit
            == transaction_unit(transaction, "self-checks")
            and self_check_process.get("argv")
            == fixed_integration_argv(
                Path(str(binary.get("path"))), "self-checks"
            ),
            "FAILURE_PROCESS_JOIN_INVALID",
            "evidence-validation",
            {
                "argv": fixed_integration_argv(
                    Path(str(binary.get("path"))), "self-checks"
                ),
                "transaction_role": "self-checks",
            },
            {
                "argv": self_check_process.get("argv"),
                "unit": self_check_unit,
            },
        )

    checkpoint_names = (
        "session-b-initial-checkpoint.v1.json",
        "session-b-updated-checkpoint.v1.json",
    )
    present_checkpoints = [name for name in checkpoint_names if name in names]
    if not present_checkpoints:
        return
    require(
        "session-b-process.v2.json" in names
        and "binary.v1.json" in names
        and "controller-identities.v1.json" in names,
        "PARTIAL_CHECKPOINT_JOIN_INVALID",
        "evidence-validation",
        {
            "process_binary_controller": True,
            "partial_checkpoints": present_checkpoints,
        },
        {"artifacts": sorted(names)},
    )
    binary = read_canonical_receipt_artifact(artifact_root, "binary.v1.json")
    process_value = read_canonical_receipt_artifact(
        artifact_root, "session-b-process.v2.json"
    )
    controller = read_canonical_receipt_artifact(
        artifact_root, "controller-identities.v1.json"
    )
    controller_python = controller.get("python")
    checkpoints = [
        read_canonical_receipt_artifact(artifact_root, name)
        for name in present_checkpoints
    ]
    first = checkpoints[0]
    nonce = first.get("run_nonce")
    title = first.get("window_title")
    host_process = first.get("host_process")
    unit = (
        host_process.get("transient_unit")
        if isinstance(host_process, dict)
        else None
    )
    require(
        isinstance(nonce, str)
        and re.fullmatch(r"[0-9a-f]{64}", nonce) is not None
        and isinstance(title, str)
        and isinstance(unit, str)
        and UNIT_PATTERN.fullmatch(unit) is not None,
        "PARTIAL_CHECKPOINT_JOIN_INVALID",
        "evidence-validation",
        {"nonce_title_unit": True},
        {"nonce": nonce, "title": title, "unit": unit},
    )
    assert isinstance(nonce, str)
    assert isinstance(title, str)
    assert isinstance(unit, str)
    for name, checkpoint in zip(present_checkpoints, checkpoints):
        expected_checkpoint = (
            "initial-count-0-visible"
            if name == checkpoint_names[0]
            else "updated-count-1-visible"
        )
        validate_window_checkpoint(
            checkpoint,
            checkpoint=expected_checkpoint,
            run_nonce=nonce,
            title=title,
            binary=binary,
            unit=unit,
        )
    stdout = str(process_value.get("stdout", "")).encode("utf-8")
    stderr = str(process_value.get("stderr", "")).encode("utf-8")
    lines = parse_live_json_lines(stdout, "failure Session B process stdout")
    argv = process_value.get("argv")
    process_returncode = process_value.get("returncode")
    binary_index = (
        argv.index("--binary")
        if isinstance(argv, list) and argv.count("--binary") == 1
        else -1
    )
    nonce_index = (
        argv.index("--run-nonce")
        if isinstance(argv, list) and argv.count("--run-nonce") == 1
        else -1
    )
    valid_argv = (
        isinstance(argv, list)
        and argv.count("_session-b-child") == 1
        and 0 <= binary_index < len(argv) - 1
        and 0 <= nonce_index < len(argv) - 1
        and argv[binary_index + 1] == binary.get("path")
        and argv[nonce_index + 1] == nonce
    )
    checkpoints_in_process = all(
        sum(line == checkpoint for line in lines) == 1
        for checkpoint in checkpoints
    )
    require(
        process_value.get("unit") == unit
        and type(process_returncode) is int
        and process_value.get("stdout_sha256") == sha256_bytes(stdout)
        and process_value.get("stderr_sha256") == sha256_bytes(stderr)
        and valid_argv
        and checkpoints_in_process,
        "PARTIAL_CHECKPOINT_JOIN_INVALID",
        "evidence-validation",
        {
            "checkpoint_process_nonce_unit_join": True,
            "partial_checkpoints": present_checkpoints,
        },
        {
            "argv": argv,
            "process_unit": process_value.get("unit"),
            "process_checkpoint_join": checkpoints_in_process,
        },
    )
    assert isinstance(argv, list)
    assert isinstance(process_returncode, int)
    validate_offline_boundary_evidence(
        process_value,
        unit=unit,
        controller_python=controller_python,
        expected_argv=argv,
        expected_returncode=process_returncode,
        expected_unit_user=BUILD_USER,
    )
    sidecar_name = "session-b-checkpoint-authority.v1.json"
    if sidecar_name in names:
        require(
            len(checkpoints) == 2,
            "PARTIAL_CHECKPOINT_JOIN_INVALID",
            "evidence-validation",
            {"authority_sidecar_requires_complete_checkpoint_set": True},
            {"checkpoint_count": len(checkpoints)},
        )
        sidecar = read_canonical_receipt_artifact(
            artifact_root, sidecar_name
        )
        validate_checkpoint_authority_record(
            sidecar,
            checkpoints[0],
            checkpoints[1],
            expected_expose_commit=expected_expose_commit,
            run_nonce=nonce,
            unit=unit,
            terminal_authority=receipt.get("authority"),
        )


def validate_evidence_directory(
    path: Path,
    *,
    expected_build_input_locators: Mapping[str, str],
    expected_expose_commit: str,
    expected_expose_tree: str,
    expected_implementation_sources: Mapping[str, Any],
) -> dict[str, Any]:
    require(
        path.is_dir() and not path.is_symlink(),
        "EVIDENCE_DIRECTORY_INVALID",
        "evidence-validation",
        {"directory": True},
        {"path": str(path)},
    )
    receipt_raw = read_regular(path / "receipt.v1.json", MAX_INPUT_BYTES, "receipt")
    receipt = validate_receipt(
        parse_json(receipt_raw, "receipt"),
        artifact_root=path,
        expected_expose_commit=expected_expose_commit,
    )
    started = parse_json(
        read_regular(path / "started.v1.json", MAX_INPUT_BYTES, "started record"),
        "started record",
    )
    schema_profile = read_canonical_receipt_artifact(
        path, "evidence-schema-profile.v2.json"
    )
    require(
        schema_profile == EVIDENCE_SCHEMA_PROFILE,
        "EVIDENCE_SCHEMA_PROFILE_INVALID",
        "evidence-validation",
        EVIDENCE_SCHEMA_PROFILE,
        schema_profile,
    )
    require(
        isinstance(started, dict)
        and started.get("format") == FORMAT_STARTED
        and started.get("evidence_class") == EVIDENCE_CLASS
        and all(started.get(name) is expected for name, expected in NONCREDIT_FIELDS.items())
        and isinstance(started.get("started_at"), str),
        "STARTED_RECORD_INVALID",
        "evidence-validation",
        {"format": FORMAT_STARTED, "noncredit": True},
        {"started": started},
    )
    validate_started_execution_binding(
        started,
        expected_build_input_locators=expected_build_input_locators,
        expected_expose_commit=expected_expose_commit,
        expected_expose_tree=expected_expose_tree,
        expected_implementation_sources=expected_implementation_sources,
        phase="evidence-validation",
    )
    started_preflight = started.get("preflight")
    locator_path = path / "build-input-locators.v1.json"
    if locator_path.exists() or locator_path.is_symlink():
        recorded_locators = validate_build_input_locators(
            path,
            expected_expose_commit=expected_expose_commit,
        )
        started_locators = (
            started_preflight.get("build_input_locators")
            if isinstance(started_preflight, dict)
            else None
        )
        # @ref LLP 0151#routine-successor-transaction-binding — access argv
        # locators are start-boundary inputs, not values authorized by the
        # process artifact that later repeats them.
        require(
            recorded_locators == started_locators
            and recorded_locators
            == dict(expected_build_input_locators),
            "BUILD_INPUT_LOCATOR_START_JOIN_INVALID",
            "evidence-validation",
            {
                "artifact_equals_started_preflight": True,
                "artifact_equals_external_expectation": True,
            },
            {
                "artifact": recorded_locators,
                "external_expectation": dict(
                    expected_build_input_locators
                ),
                "started_preflight": started_locators,
            },
        )
    started_preflight_authority = (
        started_preflight.get("authority")
        if isinstance(started_preflight, dict)
        else None
    )
    started_preflight_expose = (
        started_preflight.get("Expose")
        if isinstance(started_preflight, dict)
        else None
    )
    expected_authority = authority_identity(expected_expose_commit)
    require(
        started.get("authority") == expected_authority
        and receipt.get("authority") == expected_authority
        and isinstance(started_preflight_expose, dict)
        and started_preflight_expose.get("commit") == expected_expose_commit
        and started_preflight_authority == expected_authority
        and started_preflight.get("implementation_sources")
        == dict(expected_implementation_sources),
        "EVIDENCE_AUTHORITY_JOIN_INVALID",
        "evidence-validation",
        {
            "started": expected_authority,
            "terminal": expected_authority,
            "preflight": {
                "Expose": {"commit": expected_expose_commit},
                "authority": expected_authority,
                "implementation_sources": dict(
                    expected_implementation_sources
                ),
            },
        },
        {
            "started": started.get("authority"),
            "terminal": receipt.get("authority"),
            "preflight": started_preflight_authority,
            "preflight_expose": started_preflight_expose,
            "preflight_implementation_sources": (
                started_preflight.get("implementation_sources")
                if isinstance(started_preflight, dict)
                else None
            ),
        },
    )
    if receipt["outcome"] == "Developer pixel round trip":
        post_self_checks = read_canonical_receipt_artifact(
            path, "reattest-after-self-checks.v1.json"
        )
        validate_immutable_union_record(
            post_self_checks,
            expected_expose_commit=expected_expose_commit,
            expected_expose_tree=expected_expose_tree,
            expected_implementation_sources=expected_implementation_sources,
            phase="evidence-validation",
            reattestation=True,
        )
        assert isinstance(started_preflight, dict)
        require(
            all(
                started_preflight[key] == post_self_checks[key]
                for key in IMMUTABLE_UNION_KEYS
            )
            and started_preflight.get("integration_lock")
            == INTEGRATION_LOCK_IDENTITY
            and started_preflight.get("ordering_proof_sources")
            == ORDERING_PROOF_IDENTITIES,
            "SUCCESS_SELF_CHECK_REATTESTATION_JOIN_INVALID",
            "evidence-validation",
            {
                "immutable_keys": list(IMMUTABLE_UNION_KEYS),
                "integration_lock": INTEGRATION_LOCK_IDENTITY,
                "ordering_proof_sources": ORDERING_PROOF_IDENTITIES,
            },
            {
                "started_preflight": (
                    {
                        key: started_preflight.get(key)
                        for key in IMMUTABLE_UNION_KEYS
                    }
                    if isinstance(started_preflight, dict)
                    else None
                ),
                "post_self_checks": {
                    key: post_self_checks.get(key)
                    for key in IMMUTABLE_UNION_KEYS
                },
            },
        )
    complete = parse_json(
        read_regular(path / "run-complete", MAX_INPUT_BYTES, "completion marker"),
        "completion marker",
    )
    require(
        isinstance(complete, dict)
        and set(complete) == {"completed_at", "format"}
        and complete.get("format") == FORMAT_COMPLETE
        and isinstance(complete.get("completed_at"), str),
        "RUN_COMPLETE_INVALID",
        "evidence-validation",
        {"format": FORMAT_COMPLETE},
        {"run_complete": complete},
    )
    sums_raw = read_regular(path / "SHA256SUMS", MAX_INPUT_BYTES, "SHA256SUMS")
    try:
        require(
            sums_raw.endswith(b"\n") and b"\r" not in sums_raw and b"\0" not in sums_raw,
            "SHA256SUMS_INVALID",
            "evidence-validation",
            {"terminal_lf": True, "forbidden_controls": False},
            {"terminal_lf": sums_raw.endswith(b"\n")},
        )
        lines = sums_raw.decode("ascii").splitlines()
    except UnicodeDecodeError as exc:
        fail(
            "SHA256SUMS_INVALID",
            "evidence-validation",
            {"ascii": True},
            {"error": str(exc)},
        )
    scanned = list(os.scandir(path))
    nonregular = sorted(
        item.name for item in scanned if not item.is_file(follow_symlinks=False)
    )
    require(
        not nonregular,
        "EVIDENCE_NONREGULAR_ENTRY",
        "evidence-validation",
        {"nonregular_entries": []},
        {"nonregular_entries": nonregular},
    )
    expected_names = sorted(
        item.name for item in scanned if item.name != "SHA256SUMS"
    )
    observed: dict[str, str] = {}
    for line in lines:
        require(
            re.fullmatch(r"[0-9a-f]{64}  [^/]+", line) is not None,
            "SHA256SUMS_INVALID",
            "evidence-validation",
            {"canonical_line": True},
            {"line": line[:256]},
        )
        digest, name = line.split("  ", 1)
        require(
            name not in observed,
            "SHA256SUMS_DUPLICATE",
            "evidence-validation",
            {"unique": True},
            {"name": name},
        )
        observed[name] = digest
    require(
        sorted(observed) == expected_names
        and all(sha256_file(path / name) == digest for name, digest in observed.items()),
        "EVIDENCE_HASH_MISMATCH",
        "evidence-validation",
        {"names": expected_names, "hashes_match": True},
        {"names": sorted(observed)},
    )
    canonical_lines = [
        f"{sha256_file(path / name)}  {name}" for name in expected_names
    ]
    require(
        lines == canonical_lines,
        "SHA256SUMS_NONCANONICAL",
        "evidence-validation",
        {"sorted_exact_lines": canonical_lines},
        {"lines": lines},
    )
    reattestation_names = sorted(
        name
        for name in observed
        if name.startswith("reattest-") and name.endswith(".v1.json")
    )
    if receipt["outcome"] == "Developer pixel round trip":
        require(
            reattestation_names == list(SUCCESS_REATTESTATION_ARTIFACTS),
            "SUCCESS_REATTESTATION_SET_INVALID",
            "evidence-validation",
            {"artifacts": list(SUCCESS_REATTESTATION_ARTIFACTS)},
            {"artifacts": reattestation_names},
        )
    started_implementation_sources = dict(expected_implementation_sources)
    require(
        bool(started_implementation_sources),
        "IMPLEMENTATION_SOURCE_EVIDENCE_INVALID",
        "evidence-validation",
        {"started_implementation_sources": "nonempty object"},
        {"started_implementation_sources": started_implementation_sources},
    )
    for name in reattestation_names:
        reattestation = read_canonical_receipt_artifact(path, name)
        validate_immutable_union_record(
            reattestation,
            expected_expose_commit=expected_expose_commit,
            expected_expose_tree=expected_expose_tree,
            expected_implementation_sources=expected_implementation_sources,
            phase="evidence-validation",
            reattestation=True,
        )
        assert isinstance(started_preflight, dict)
        require(
            reattestation.get("authority") == expected_authority
            and reattestation.get("authority") == receipt.get("authority")
            and isinstance(reattestation.get("Expose"), dict)
            and reattestation["Expose"].get("commit")
            == expected_expose_commit
            and reattestation.get("integration_lock")
            == INTEGRATION_LOCK_IDENTITY
            and reattestation.get("ordering_proof_sources")
            == ORDERING_PROOF_IDENTITIES
            and reattestation.get("implementation_sources")
            == started_implementation_sources
            and all(
                reattestation[key] == started_preflight[key]
                for key in IMMUTABLE_UNION_KEYS
            ),
            "REATTESTATION_AUTHORITY_JOIN_INVALID",
            "evidence-validation",
            {
                "artifact": name,
                "authority": expected_authority,
                "Expose": {"commit": expected_expose_commit},
                "integration_lock": INTEGRATION_LOCK_IDENTITY,
                "implementation_sources": started_implementation_sources,
                "ordering_proof_sources": ORDERING_PROOF_IDENTITIES,
                "terminal_join": True,
                "immutable_union_keys": list(IMMUTABLE_UNION_KEYS),
            },
            {
                "artifact": name,
                "authority": reattestation.get("authority"),
                "Expose": reattestation.get("Expose"),
                "integration_lock": reattestation.get("integration_lock"),
                "implementation_sources": reattestation.get(
                    "implementation_sources"
                ),
                "ordering_proof_sources": reattestation.get(
                    "ordering_proof_sources"
                ),
                "immutable_union": {
                    key: reattestation.get(key)
                    for key in IMMUTABLE_UNION_KEYS
                },
            },
        )
    if receipt["outcome"] == "Reproducible blocker":
        validate_failure_artifact_joins(
            receipt,
            started,
            path,
            observed,
            expected_expose_commit=expected_expose_commit,
        )
    return receipt


def run_with_teardown(
    operation: Callable[[], Any],
    teardown: Callable[[], Any],
) -> Any:
    """Evidence/operation failure never bypasses targeted teardown."""

    try:
        result = operation()
    except BaseException as operation_error:
        try:
            teardown()
        except BaseException as teardown_error:
            fail(
                "TEARDOWN_FAILED_AFTER_OPERATION_FAILURE",
                "teardown",
                {"teardown": "PASS"},
                {
                    "operation_error": repr(operation_error)[:MAX_ERROR_BYTES],
                    "teardown_error": repr(teardown_error)[:MAX_ERROR_BYTES],
                },
            )
        raise
    teardown()
    return result


def static_preflight(options: argparse.Namespace, *, physical_native: bool) -> dict[str, Any]:
    roots = {
        "Expose": canonical_root(options.expose_root, "Expose", existing=True),
        "Exact": canonical_root(options.exact_root, "Exact", existing=True),
        "Cargo CAS": canonical_root(options.cargo_cas_root, "Cargo CAS", existing=True),
        "native CAS": canonical_root(
            options.native_cas_root, "native CAS", existing=True
        ),
        "workspace": canonical_root(options.workspace, "workspace", existing=False),
        "Cargo home": canonical_root(options.cargo_home, "Cargo home", existing=False),
        "target": canonical_root(options.target, "target", existing=False),
        "evidence": canonical_root(options.evidence, "evidence", existing=False),
    }
    admit_nonoverlap(roots)
    reject_injection_environment(os.environ)
    git_identity = admit_controller_executable(
        options.git, "Git controller"
    )
    git_path = Path(str(git_identity["path"]))
    expose, exact = admit_sources(
        roots["Expose"],
        roots["Exact"],
        git_path,
        options.expected_expose_commit,
    )
    authority = verify_authority(
        expose, expected_expose_commit=options.expected_expose_commit
    )
    ordering_proof_sources = verify_ordering_proof_sources(exact)
    input_lock, graph, integration_lock = load_fixed_inputs(expose)
    verify_dependency_manifests(input_lock, expose, exact)
    verify_cargo_closure(input_lock, roots["Cargo CAS"])
    native = verify_native_closure(
        input_lock,
        expose.root,
        roots["native CAS"],
        physical=physical_native,
    )
    build_toolchain = admit_build_toolchain(
        expose.root, physical=physical_native
    )
    presenter_raw = verify_identity(
        expose.root / PRESENTER_MANIFEST,
        PRESENTER_MANIFEST_SIZE,
        PRESENTER_MANIFEST_SHA256,
        "presenter manifest",
    )
    require(
        expose.blob_id(PRESENTER_MANIFEST.as_posix()) == PRESENTER_MANIFEST_BLOB,
        "PRESENTER_MANIFEST_BLOB_MISMATCH",
        "presenter-manifest-verification",
        {"git_blob": PRESENTER_MANIFEST_BLOB},
        {"git_blob": expose.blob_id(PRESENTER_MANIFEST.as_posix())},
    )
    _, presenter = parse_presenter_manifest(presenter_raw)
    return {
        "Exact": {"commit": exact.commit, "tree": exact.tree},
        "Expose": {"commit": expose.commit, "tree": expose.tree},
        "authority": authority,
        "build_input_locators": build_input_locator_evidence(
            expose_root=roots["Expose"],
            exact_root=roots["Exact"],
            cargo_cas_root=roots["Cargo CAS"],
            native_cas_root=roots["native CAS"],
            git=git_path,
            expected_expose_commit=options.expected_expose_commit,
        ),
        "build_toolchain": immutable_build_toolchain_identity(
            build_toolchain
        ),
        "cargo_closure": cargo_closure_identity(),
        "implementation_sources": implementation_identities(expose),
        "integration_lock": integration_lock,
        "native": native,
        "ordering_proof_sources": ordering_proof_sources,
        "presenter_entries": len(presenter),
        "target_selection": graph["target_selection"],
    }


def _reattest_immutable_union(
    options: argparse.Namespace,
    *,
    physical_native: bool,
    reattested_at: str,
) -> dict[str, Any]:
    """Re-admit source and all applicable V5/presenter bytes after a phase."""

    expose_root = canonical_root(options.expose_root, "Expose", existing=True)
    exact_root = canonical_root(options.exact_root, "Exact", existing=True)
    cargo_cas = canonical_root(
        options.cargo_cas_root, "Cargo CAS", existing=True
    )
    native_cas = canonical_root(
        options.native_cas_root, "native CAS", existing=True
    )
    git_identity = admit_controller_executable(
        options.git, "Git controller"
    )
    git_path = Path(str(git_identity["path"]))
    expose, exact = admit_sources(
        expose_root,
        exact_root,
        git_path,
        options.expected_expose_commit,
    )
    authority = verify_authority(
        expose, expected_expose_commit=options.expected_expose_commit
    )
    ordering_proof_sources = verify_ordering_proof_sources(exact)
    input_lock, graph, integration_lock = load_fixed_inputs(expose)
    verify_dependency_manifests(input_lock, expose, exact)
    verify_cargo_closure(input_lock, cargo_cas)
    native = verify_native_closure(
        input_lock,
        expose.root,
        native_cas,
        physical=physical_native,
    )
    toolchain = admit_build_toolchain(expose.root, physical=True)
    presenter_raw = verify_identity(
        expose.root / PRESENTER_MANIFEST,
        PRESENTER_MANIFEST_SIZE,
        PRESENTER_MANIFEST_SHA256,
        "presenter manifest",
    )
    require(
        expose.blob_id(PRESENTER_MANIFEST.as_posix()) == PRESENTER_MANIFEST_BLOB,
        "PRESENTER_MANIFEST_BLOB_MISMATCH",
        "presenter-manifest-verification",
        {"git_blob": PRESENTER_MANIFEST_BLOB},
        {"git_blob": expose.blob_id(PRESENTER_MANIFEST.as_posix())},
    )
    _, presenter = parse_presenter_manifest(presenter_raw)
    return {
        "Exact": {"commit": exact.commit, "tree": exact.tree},
        "Expose": {"commit": expose.commit, "tree": expose.tree},
        "authority": authority,
        "build_input_locators": build_input_locator_evidence(
            expose_root=expose_root,
            exact_root=exact_root,
            cargo_cas_root=cargo_cas,
            native_cas_root=native_cas,
            git=git_path,
            expected_expose_commit=options.expected_expose_commit,
        ),
        "build_toolchain": immutable_build_toolchain_identity(toolchain),
        "cargo_closure": cargo_closure_identity(),
        "implementation_sources": implementation_identities(expose),
        "integration_lock": integration_lock,
        "native": native,
        "ordering_proof_sources": ordering_proof_sources,
        "presenter_entries": len(presenter),
        "target_selection": graph["target_selection"],
        "reattested_at": reattested_at,
    }


def reattest_immutable_union(options: argparse.Namespace) -> dict[str, Any]:
    """Strict whole-root V5 re-attestation before presenter mutation."""

    return _reattest_immutable_union(
        options,
        physical_native=True,
        reattested_at=utc_now(),
    )


def reattest_immutable_union_after_presenter(
    options: argparse.Namespace,
    *,
    archive_declared_paths: Sequence[str],
    audit_paths: Sequence[str],
    path_prestate: Mapping[str, Any],
    path_delta: Mapping[str, Any],
    presenter_entries: Sequence[PresenterEntry],
    presenter_identities: Sequence[PackageIdentity],
    payload_authority: Mapping[str, Any],
    generated_attestation: Mapping[str, Any],
    baseline_strong_scan: Mapping[str, Any],
) -> tuple[dict[str, Any], dict[str, Any]]:
    """Return legacy-shaped union plus its explicit physical superset proof."""

    reattested_at = utc_now()
    expose_root = canonical_root(
        options.expose_root, "Expose", existing=True
    )
    exact_root = canonical_root(
        options.exact_root, "Exact", existing=True
    )
    native_cas = canonical_root(
        options.native_cas_root, "native CAS", existing=True
    )
    git_identity = admit_controller_executable(
        options.git, "Git controller"
    )
    expose, _ = admit_sources(
        expose_root,
        exact_root,
        Path(str(git_identity["path"])),
        options.expected_expose_commit,
    )
    input_lock, _, _ = load_fixed_inputs(expose)
    native, attestation = verify_native_closure_after_presenter(
        input_lock,
        expose_root,
        native_cas,
        archive_declared_paths=archive_declared_paths,
        audit_paths=audit_paths,
        path_prestate=path_prestate,
        path_delta=path_delta,
        presenter_entries=presenter_entries,
        presenter_identities=presenter_identities,
        payload_authority=payload_authority,
        generated_attestation=generated_attestation,
        baseline_strong_scan=baseline_strong_scan,
        scratch_parent=options.workspace / "native-presenter-attestation",
        reattested_at=reattested_at,
    )
    immutable = _reattest_immutable_union(
        options,
        physical_native=False,
        reattested_at=reattested_at,
    )
    require(
        immutable["native"] == native,
        "NATIVE_PRESENTER_IMMUTABLE_JOIN_INVALID",
        "native-closure-verification",
        {"same_native_binding": True},
        {"same_native_binding": False},
    )
    attestation["immutable_union_sha256"] = sha256_bytes(
        canonical_bytes(immutable)
    )
    validated_attestation = validate_native_presenter_superset_evidence(
        attestation,
        immutable_union=immutable,
        baseline_record=baseline_strong_scan,
        archive_declared_paths=archive_declared_paths,
        audit_paths=audit_paths,
        path_prestate=path_prestate,
        path_delta=path_delta,
        presenter_entries=presenter_entries,
        presenter_identities=presenter_identities,
        payload_authority=payload_authority,
        generated_attestation=generated_attestation,
    )
    return immutable, validated_attestation


def execute_preflight(options: argparse.Namespace) -> int:
    value = static_preflight(options, physical_native=False)
    print(canonical_bytes({"status": "PREFLIGHT_PASS", **value}).decode(), end="")
    return 0


def execute_validate(options: argparse.Namespace) -> int:
    expose = admit_validation_expose_source(
        options.expose_root,
        options.git,
        options.expected_expose_commit,
    )
    git_identity = admit_controller_executable(
        options.git, "Git controller"
    )
    expected_build_input_locators = build_input_locator_evidence(
        expose_root=expose.root,
        exact_root=canonical_root(
            options.exact_root, "Exact", existing=True
        ),
        cargo_cas_root=canonical_root(
            options.cargo_cas_root, "Cargo CAS", existing=True
        ),
        native_cas_root=canonical_root(
            options.native_cas_root, "native CAS", existing=True
        ),
        git=Path(str(git_identity["path"])),
        expected_expose_commit=options.expected_expose_commit,
    )
    expected_implementations = implementation_identities(expose)
    receipt = validate_evidence_directory(
        options.evidence,
        expected_build_input_locators=expected_build_input_locators,
        expected_expose_commit=options.expected_expose_commit,
        expected_expose_tree=expose.tree,
        expected_implementation_sources=expected_implementations,
    )
    print(
        canonical_bytes(
            {"receipt": receipt, "status": "EVIDENCE_VALID"}
        ).decode(),
        end="",
    )
    return 0


def execute_build_user_probe(options: argparse.Namespace) -> int:
    """Re-run immutable admission as the exact unprivileged build user."""

    reject_injection_environment(os.environ)
    expose_root = canonical_root(options.expose_root, "Expose", existing=True)
    exact_root = canonical_root(options.exact_root, "Exact", existing=True)
    cargo_cas = canonical_root(
        options.cargo_cas_root, "Cargo CAS", existing=True
    )
    native_cas = canonical_root(
        options.native_cas_root, "native CAS", existing=True
    )
    admit_nonoverlap(
        {
            "Cargo CAS": cargo_cas,
            "Exact": exact_root,
            "Expose": expose_root,
            "native CAS": native_cas,
        }
    )
    expose, exact = admit_sources(
        expose_root,
        exact_root,
        options.git,
        options.expected_expose_commit,
    )
    verify_authority(
        expose, expected_expose_commit=options.expected_expose_commit
    )
    input_lock, _, _ = load_fixed_inputs(expose)
    verify_dependency_manifests(input_lock, expose, exact)
    verify_cargo_closure(input_lock, cargo_cas)
    verify_native_closure(input_lock, expose.root, native_cas, physical=True)
    toolchain = admit_build_toolchain(expose.root, physical=True)
    value = {
        "effective_gid": os.getegid(),
        "effective_uid": os.geteuid(),
        "format": "exact-developer-build-user-access-v1",
        "status": "PASS",
        "toolchain": toolchain.evidence(),
    }
    print(canonical_bytes(value).decode(), end="")
    return 0


def execute_presenter_control_probe(options: argparse.Namespace) -> int:
    manifest_raw = verify_identity(
        options.expose_root / PRESENTER_MANIFEST,
        PRESENTER_MANIFEST_SIZE,
        PRESENTER_MANIFEST_SHA256,
        "presenter manifest",
    )
    _, entries = parse_presenter_manifest(manifest_raw)
    identities = verify_presenter_payload(
        entries,
        options.staged_root,
        options.dpkg_deb,
        CommandExecutor(),
    )
    declared_path_inventory = presenter_declared_path_inventory(
        entries,
        options.staged_root,
        options.dpkg_deb,
        CommandExecutor(),
    )
    native_payload_authority = presenter_native_payload_authority(
        entries,
        options.staged_root,
        options.dpkg_deb,
        expected_build_toolchain_static()["roots"],
    )
    generated_control_members = reviewed_generated_control_members(
        entries,
        options.staged_root,
        options.dpkg_deb,
        CommandExecutor(),
    )
    value = {
        "declared_path_inventory": declared_path_inventory,
        "format": "expose-developer-presenter-control-identities-v3",
        "generated_control_members": generated_control_members,
        "helper_environment": {
            "environment": presenter_helper_environment(),
            "helper_path_class": "ambient Ubuntu developer-control",
            **NONCREDIT_FIELDS,
        },
        "identities": [
            {
                "architecture": item.architecture,
                "filename": item.filename,
                "package": item.package,
                "version": item.version,
            }
            for item in identities
        ],
        "native_payload_authority": native_payload_authority,
        "status": "PASS",
    }
    print(canonical_bytes(value).decode(), end="")
    return 0


def execute_session_b_child(options: argparse.Namespace) -> int:
    """Run the two Xauthority probes, then the fixed attended binary."""

    environment = {
        "DISPLAY": options.display,
        "HOME": str(options.home),
        "LANG": "C",
        "LC_ALL": "C",
        "PATH": "",
        "TZ": "UTC",
        "XAUTHORITY": str(options.wrong_xauthority),
    }
    executor = CommandExecutor()
    wrong = executor.run(
        x11_boundary_probe_argv(options.xdpyinfo, options.display),
        environment=environment,
        cwd=options.home,
        timeout=30,
    )
    require(
        wrong.returncode != 0,
        "WRONG_XAUTHORITY_UNEXPECTEDLY_ADMITTED",
        "x11-preflight",
        {"wrong_authority_exit": "nonzero"},
        {"exit": wrong.returncode},
    )
    environment["XAUTHORITY"] = str(options.xauthority)
    correct = executor.run(
        x11_boundary_probe_argv(options.xdpyinfo, options.display),
        environment=environment,
        cwd=options.home,
        timeout=30,
    )
    require(
        correct.returncode == 0,
        "CORRECT_XAUTHORITY_REJECTED",
        "x11-preflight",
        {"correct_authority_exit": 0},
        {
            "exit": correct.returncode,
            "stderr_sha256": sha256_bytes(correct.stderr),
        },
    )
    proof = {
        "correct_authority": {
            "exit": correct.returncode,
            "stdout_sha256": sha256_bytes(correct.stdout),
        },
        "format": "expose-developer-xauthority-proof-v1",
        "wrong_authority": {
            "exit": wrong.returncode,
            "stderr_sha256": sha256_bytes(wrong.stderr),
        },
    }
    os.write(1, canonical_bytes(proof))
    argv = fixed_integration_argv(
        options.binary, "window", run_nonce=options.run_nonce
    )
    try:
        process = subprocess.Popen(
            argv,
            cwd=str(options.home),
            env=environment,
            stdin=subprocess.DEVNULL,
            close_fds=True,
        )
        return process.wait(timeout=3600)
    except (OSError, subprocess.TimeoutExpired) as exc:
        fail(
            "SESSION_B_EXECUTION_FAILED",
            "attended-session",
            {"completed": True},
            {"error": str(exc)[:MAX_ERROR_BYTES]},
        )


def parse_lsof_listener(
    raw: bytes, *, pid: int, port: int
) -> dict[str, Any]:
    try:
        lines = raw.decode("utf-8").splitlines()
    except UnicodeDecodeError as exc:
        fail(
            "TUNNEL_LISTENER_PROOF_INVALID",
            "external-transport",
            {"utf8": True},
            {"error": str(exc)[:MAX_ERROR_BYTES]},
        )
    pid_lines = [line for line in lines if line == f"p{pid}"]
    descriptors = sorted(
        line[1:] for line in lines if re.fullmatch(r"f[0-9]+", line)
    )
    families = sorted(
        line[1:] for line in lines if line in {"tIPv4", "tIPv6"}
    )
    protocols = sorted(
        line[1:] for line in lines if line in {"PTCP"}
    )
    endpoints = [
        line[1:]
        for line in lines
        if line.startswith("n") and f"127.0.0.1:{port}" in line
    ]
    require(
        len(pid_lines) == 1
        and bool(descriptors)
        and bool(endpoints)
        and families == ["IPv4"]
        and protocols == ["TCP"]
        and "TST=LISTEN" in lines,
        "TUNNEL_LISTENER_PROOF_INVALID",
        "external-transport",
        {"pid": pid, "loopback_port": port, "family": "IPv4", "protocol": "TCP"},
        {
            "descriptors": descriptors,
            "endpoints": endpoints,
            "families": families,
            "protocols": protocols,
            "pid_lines": pid_lines,
        },
    )
    return {
        "address": "127.0.0.1",
        "family": "IPv4",
        "port": port,
        "protocol": "TCP",
        "process_descriptors": descriptors,
        "process_pid": pid,
    }


def require_lsof_listener_absent(
    result: subprocess.CompletedProcess[bytes], *, phase: str
) -> None:
    """Distinguish lsof's no-match exit from an invocation/parse failure."""

    require(
        result.returncode == 1
        and result.stdout == b""
        and result.stderr == b"",
        "TUNNEL_LISTENER_ABSENCE_INVALID",
        "external-transport",
        {"phase": phase, "lsof_exit": 1, "stdout": "", "stderr": ""},
        {
            "phase": phase,
            "exit": result.returncode,
            "stdout": result.stdout.decode("utf-8", "replace")[:MAX_ERROR_BYTES],
            "stderr": result.stderr.decode("utf-8", "replace")[:MAX_ERROR_BYTES],
        },
    )


def execute_tunnel(options: argparse.Namespace) -> int:
    """Own one local Mac SSH tunnel and emit joined canonical proofs."""

    require(
        re.fullmatch(r"[0-9a-f]{64}", options.nonce) is not None
        and 1024 <= options.local_port <= 65535
        and 10000 <= options.remote_port <= 65535
        and options.local_port != options.remote_port,
        "TUNNEL_REQUEST_INVALID",
        "external-transport",
        {"canonical_nonce_and_distinct_ports": True},
        {
            "nonce": options.nonce,
            "local_port": options.local_port,
            "remote_port": options.remote_port,
        },
    )
    ssh = admit_controller_executable(options.ssh, "local SSH")
    lsof = admit_controller_executable(options.lsof, "local lsof")
    require(
        ssh["path"] == "/usr/bin/ssh" and lsof["path"] == "/usr/sbin/lsof",
        "TUNNEL_TOOL_PATH_INVALID",
        "external-transport",
        {"ssh": "/usr/bin/ssh", "lsof": "/usr/sbin/lsof"},
        {"ssh": ssh["path"], "lsof": lsof["path"]},
    )
    known_hosts = verify_identity(
        options.known_hosts,
        *INPUT_FILE_IDENTITIES["known_hosts.expo-build-1000"],
        "pinned expo-build-1000 known hosts",
    )
    agent_raw = os.environ.get("SSH_AUTH_SOCK", "")
    agent_path = Path(agent_raw)
    try:
        agent_metadata = agent_path.lstat()
        resolved_agent_path = agent_path.resolve(strict=True)
    except OSError as exc:
        fail(
            "SSH_AGENT_SOCKET_INVALID",
            "external-transport",
            {"absolute_canonical_unix_socket": True},
            {"error": str(exc)[:MAX_ERROR_BYTES]},
        )
    require(
        agent_path.is_absolute()
        and Path(os.path.normpath(agent_raw)) == agent_path
        and resolved_agent_path == agent_path
        and not agent_path.is_symlink()
        and stat.S_ISSOCK(agent_metadata.st_mode),
        "SSH_AGENT_SOCKET_INVALID",
        "external-transport",
        {"absolute_canonical_unix_socket": True},
        {
            "path": "<ssh-agent-socket>",
            "mode": stat.S_IFMT(agent_metadata.st_mode),
        },
    )
    agent_identity = {
        "device": agent_metadata.st_dev,
        "inode": agent_metadata.st_ino,
        "mode": stat.S_IMODE(agent_metadata.st_mode),
        "path": "<ssh-agent-socket>",
        "unix_socket": True,
    }
    mapping = (
        f"127.0.0.1:{options.local_port}:"
        f"127.0.0.1:{options.remote_port}"
    )
    actual_argv = [
        ssh["path"],
        "-F",
        "/dev/null",
        "-o",
        "BatchMode=yes",
        "-o",
        "IdentitiesOnly=yes",
        "-o",
        f"IdentityAgent={agent_path}",
        "-o",
        "StrictHostKeyChecking=yes",
        "-o",
        f"UserKnownHostsFile={options.known_hosts}",
        "-o",
        "GlobalKnownHostsFile=/dev/null",
        "-o",
        "NumberOfPasswordPrompts=0",
        "-o",
        "KbdInteractiveAuthentication=no",
        "-o",
        "PasswordAuthentication=no",
        "-o",
        "ExitOnForwardFailure=yes",
        "-o",
        "ServerAliveInterval=15",
        "-o",
        "ServerAliveCountMax=3",
        "-o",
        "ConnectTimeout=15",
        "-o",
        "LogLevel=ERROR",
        "-N",
        "-T",
        "-L",
        mapping,
        "ccheever@100.65.137.99",
    ]
    sanitized_argv = [
        (
            "UserKnownHostsFile=<pinned-known-hosts>"
            if item.startswith("UserKnownHostsFile=")
            else "IdentityAgent=<ssh-agent-socket>"
            if item.startswith("IdentityAgent=")
            else item
        )
        for item in actual_argv
    ]
    executor = CommandExecutor()
    pre = executor.run(
        [
            lsof["path"],
            "-nP",
            f"-iTCP:{options.local_port}",
            "-sTCP:LISTEN",
            "-FpftnPT",
        ],
        environment={"LANG": "C", "LC_ALL": "C", "PATH": ""},
        cwd=Path.cwd(),
        timeout=30,
    )
    require_lsof_listener_absent(pre, phase="before-start")
    started_at = utc_now()
    started_monotonic = time.monotonic_ns()
    try:
        process = subprocess.Popen(
            actual_argv,
            cwd=str(Path.cwd()),
            env={
                "HOME": os.environ.get("HOME", ""),
                "LANG": "C",
                "LC_ALL": "C",
                "PATH": "",
                **(
                    {"SSH_AUTH_SOCK": os.environ["SSH_AUTH_SOCK"]}
                    if "SSH_AUTH_SOCK" in os.environ
                    else {}
                ),
            },
            stdin=subprocess.DEVNULL,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.PIPE,
            close_fds=True,
            start_new_session=True,
        )
    except OSError as exc:
        fail(
            "TUNNEL_START_FAILED",
            "external-transport",
            {"started": True},
            {"error": str(exc)[:MAX_ERROR_BYTES]},
        )
    process_identity = {
        "executable": ssh["path"],
        "executable_device": Path(ssh["path"]).stat().st_dev,
        "executable_inode": Path(ssh["path"]).stat().st_ino,
        "executable_sha256": ssh["sha256"],
        "pid": process.pid,
        "popen_owned": True,
        "process_group": os.getpgid(process.pid),
        "start_monotonic_ns": started_monotonic,
    }
    require(
        process_identity["process_group"] == process.pid,
        "TUNNEL_PROCESS_GROUP_INVALID",
        "external-transport",
        {"process_group_equals_pid": True},
        {"process": process_identity},
    )
    try:
        deadline = time.monotonic() + 30
        listener_result: subprocess.CompletedProcess[bytes] | None = None
        while time.monotonic() < deadline:
            require(
                process.poll() is None,
                "TUNNEL_EARLY_EXIT",
                "external-transport",
                {"running": True},
                {"exit": process.returncode},
            )
            listener_result = executor.run(
                [
                    lsof["path"],
                    "-nP",
                    "-a",
                    "-p",
                    str(process.pid),
                    f"-iTCP@127.0.0.1:{options.local_port}",
                    "-sTCP:LISTEN",
                    "-FpftnPT",
                ],
                environment={"LANG": "C", "LC_ALL": "C", "PATH": ""},
                cwd=Path.cwd(),
                timeout=10,
            )
            require(
                listener_result.returncode in {0, 1},
                "TUNNEL_LISTENER_QUERY_FAILED",
                "external-transport",
                {"lsof_exit": [0, 1]},
                {
                    "exit": listener_result.returncode,
                    "stderr": listener_result.stderr.decode(
                        "utf-8", "replace"
                    )[:MAX_ERROR_BYTES],
                },
            )
            if listener_result.stdout:
                break
            time.sleep(0.05)
        require(
            listener_result is not None and bool(listener_result.stdout),
            "TUNNEL_LISTENER_TIMEOUT",
            "external-transport",
            {"listener_ready": True},
            {"listener_ready": False},
        )
        listener = parse_lsof_listener(
            listener_result.stdout,
            pid=process.pid,
            port=options.local_port,
        )
        start = {
            "format": "exact-developer-external-transport-start-v1",
            "identity_agent": agent_identity,
            "known_hosts_sha256": sha256_bytes(known_hosts),
            "listener": listener,
            "local_host": "127.0.0.1",
            "local_port": options.local_port,
            "lsof_identity": lsof,
            "nonce": options.nonce,
            "process": process_identity,
            "proof_producer": "developer-runner-tunnel-v1",
            "remote_host": "127.0.0.1",
            "remote_port": options.remote_port,
            "sanitized_argv": sanitized_argv,
            "started_at": started_at,
            "transport_host": "expo-build-1000",
        }
        validate_transport_start(
            start, nonce=options.nonce, remote_port=options.remote_port
        )
        print(canonical_bytes(start).decode(), end="", flush=True)
        command = sys.stdin.readline()
        close_command_valid = command == f"CLOSE {options.nonce}\n"
        # @ref LLP 0147#attended-ubuntu-pixel-observation — after start has been
        # emitted, EOF or a malformed controller command cannot bypass exact
        # tunnel teardown and the independently verified close record.
        os.killpg(process_identity["process_group"], signal.SIGTERM)
        try:
            process.wait(timeout=30)
        except subprocess.TimeoutExpired:
            os.killpg(process_identity["process_group"], signal.SIGKILL)
            process.wait(timeout=30)
        post = executor.run(
            [
                lsof["path"],
                "-nP",
                f"-iTCP:{options.local_port}",
                "-sTCP:LISTEN",
                "-FpftnPT",
            ],
            environment={"LANG": "C", "LC_ALL": "C", "PATH": ""},
            cwd=Path.cwd(),
            timeout=30,
        )
        require_lsof_listener_absent(post, phase="after-stop")
        close = {
            "closed_at": utc_now(),
            "format": "exact-developer-external-transport-close-v1",
            "listener_absent_tcp": True,
            "listener_absent_tcp6": True,
            "local_host": "127.0.0.1",
            "local_port": options.local_port,
            "nonce": options.nonce,
            "process": process_identity,
            "reaped": process.poll() is not None,
            "targeted_stop": True,
        }
        validate_transport_close(close, start=start)
        print(canonical_bytes(close).decode(), end="", flush=True)
        require(
            close_command_valid,
            "TUNNEL_CLOSE_COMMAND_INVALID",
            "external-transport",
            {"command": f"CLOSE {options.nonce}"},
            {"command": command.rstrip("\n")},
        )
        return 0
    finally:
        if process.poll() is None:
            os.killpg(process_identity["process_group"], signal.SIGTERM)
            try:
                process.wait(timeout=5)
            except subprocess.TimeoutExpired:
                os.killpg(process_identity["process_group"], signal.SIGKILL)
                process.wait(timeout=30)


def admit_controller_executable(path: Path, label: str) -> dict[str, Any]:
    """Admit and record a controller byte without treating it as a build tool."""

    try:
        executable = acquire.canonical_existing_file(path, label, executable=True)
    except Exception as exc:
        fail(
            "CONTROLLER_EXECUTABLE_UNAVAILABLE",
            "controller-admission",
            {"label": label, "available": True},
            {"path": str(path), "error": str(exc)[:MAX_ERROR_BYTES]},
        )
    raw = read_regular(executable, MAX_INPUT_BYTES, label)
    return {
        "path": str(executable),
        "sha256": sha256_bytes(raw),
        "size": len(raw),
    }


def admit_pinned_presenter_controller(
    path: Path,
    name: str,
) -> dict[str, Any]:
    expected_profile = PINNED_PRESENTER_CONTROLLERS[name]
    expected = {
        key: expected_profile[key] for key in ("path", "sha256", "size")
    }
    observed = admit_controller_executable(path, name.replace("_", "-"))
    require(
        observed == expected,
        "PRESENTER_CONTROLLER_IDENTITY_MISMATCH",
        "controller-admission",
        {"name": name, **expected},
        {"name": name, **observed},
    )
    return observed


def reattest_tool_identities(
    identities: Mapping[str, Mapping[str, Any]]
) -> dict[str, Any]:
    records: dict[str, Any] = {}
    for label, identity in sorted(identities.items()):
        path = Path(identity["path"])
        raw = read_regular(path, MAX_INPUT_BYTES, f"tool reattestation {label}")
        observed = {
            "path": str(path.resolve(strict=True)),
            "sha256": sha256_bytes(raw),
            "size": len(raw),
        }
        require(
            observed == dict(identity),
            "PRESENTER_TOOL_IDENTITY_CHANGED",
            "input-verification",
            dict(identity),
            observed,
        )
        records[label] = observed
    return {"identities": records, "status": "PASS"}


def normalize_failure(error: BaseException) -> dict[str, Any]:
    if isinstance(error, RunnerError):
        return {
            "code": error.code,
            "expected": error.expected,
            "observed": error.observed,
            "phase": error.phase,
        }
    return {
        "code": "UNEXPECTED_TRANSACTION_FAILURE",
        "expected": {"transaction": "completed through a named boundary"},
        "observed": {
            "error": repr(error)[:MAX_ERROR_BYTES],
            "type": type(error).__name__,
        },
        "phase": "transaction",
    }


def finalize_transaction_failure(
    *,
    evidence: EvidenceDirectory | None,
    evidence_path: Path,
    error: BaseException,
    expected_expose_commit: str,
    finalization_permitted: bool = True,
    cleanup_failures: Sequence[Mapping[str, Any]] = (),
) -> tuple[int, dict[str, Any]]:
    """Durably record every failure after transaction mutation begins."""

    failure = normalize_failure(error)
    receipt = base_receipt(
        "Reproducible blocker",
        expected_expose_commit=expected_expose_commit,
    )
    receipt["blocker"] = {
        **failure,
        "next_experiment": (
            f"repeat exactly phase {failure['phase']} after correcting only "
            f"blocker {failure['code']}"
        ),
        "retained_log": "failure.v1.json",
    }
    sink_error: BaseException | None = None
    if evidence is not None and finalization_permitted:
        try:
            evidence.write_json("failure.v1.json", failure)
            started = read_canonical_receipt_artifact(
                evidence.path, "started.v1.json"
            )
            validate_failure_artifact_joins(
                receipt,
                started,
                evidence.path,
                (entry.name for entry in os.scandir(evidence.path)),
                expected_expose_commit=expected_expose_commit,
            )
            evidence.finalize(receipt)
            return 3, receipt
        except BaseException as exc:
            sink_error = exc
    emergency = {
        "authority": authority_identity(expected_expose_commit),
        "evidence_class": EVIDENCE_CLASS,
        "failure": failure,
        "format": "exact-developer-pixel-proof-emergency-failure-v1",
        **NONCREDIT_FIELDS,
        "outcome_claimed": False,
        "transaction_finalized": False,
        "cleanup_failures": [
            dict(item) for item in cleanup_failures
        ],
        "primary_sink_error": (
            repr(sink_error)[:MAX_ERROR_BYTES]
            if sink_error is not None
            else (
                "transaction finalization deliberately withheld because "
                "required teardown proof is absent or invalid"
                if not finalization_permitted
                else "evidence directory creation failed"
            )
        ),
        "recorded_at": utc_now(),
    }
    emergency_path = evidence_path.parent / (
        f"{evidence_path.name}.emergency-failure.v1.json"
    )
    try:
        write_exclusive(emergency_path, canonical_bytes(emergency))
    except BaseException as emergency_error:
        emergency["emergency_sink_error"] = repr(emergency_error)[:MAX_ERROR_BYTES]
        return 4, emergency
    emergency["emergency_path"] = str(emergency_path)
    return 4, emergency


def finalize_execute_run_failure(
    *,
    evidence: EvidenceDirectory | None,
    evidence_path: Path,
    error: BaseException,
    expected_expose_commit: str,
    cleanup_failures: Sequence[Mapping[str, Any]],
) -> tuple[int, dict[str, Any]]:
    """Apply execute_run's teardown-proof gate to its only failure finalizer."""

    return finalize_transaction_failure(
        evidence=evidence,
        evidence_path=evidence_path,
        error=error,
        expected_expose_commit=expected_expose_commit,
        finalization_permitted=not cleanup_failures,
        cleanup_failures=cleanup_failures,
    )


@dataclass(frozen=True)
class DpkgPostMutationCollection:
    poststate_result: BoundaryCommandResult | None
    after_state: tuple[PackageIdentity, ...] | None
    audit_result: BoundaryCommandResult | None
    poststate_complete: bool
    audit_complete: bool
    failures: tuple[dict[str, Any], ...]


def collect_dpkg_postmutation_evidence(
    *,
    evidence: EvidenceDirectory,
    unit_executor: OfflineUnitExecutor,
    transaction: str,
    controller_paths: Mapping[str, Path],
    package_environment: Mapping[str, str],
    workspace: Path,
) -> DpkgPostMutationCollection:
    """Independently retain dpkg poststate and audit after apt may mutate."""

    failures: list[dict[str, Any]] = []
    poststate_result: BoundaryCommandResult | None = None
    after_state: tuple[PackageIdentity, ...] | None = None
    poststate_complete = False
    try:
        poststate_result = unit_executor.execute(
            unit=transaction_unit(transaction, "dpkg-after"),
            command=dpkg_query_argv(
                controller_paths["dpkg_query"]
            ),
            environment=package_environment,
            cwd=workspace,
            user="root",
            control_root=workspace / "boundary-dpkg-after",
            immutable_protection=True,
        )
    except BaseException as collector_error:
        failures.append(
            {
                "collector": "dpkg-poststate-execution",
                "failure": normalize_failure(collector_error),
            }
        )
    if poststate_result is not None:
        raw_written = False
        parsed_written = False
        try:
            evidence.write_json(
                "dpkg-poststate.raw.v2.json",
                boundary_result_evidence(poststate_result),
            )
            raw_written = True
        except BaseException as collector_error:
            failures.append(
                {
                    "collector": "dpkg-poststate-raw-evidence",
                    "failure": normalize_failure(collector_error),
                }
            )
        if poststate_result.returncode != 0:
            failures.append(
                {
                    "collector": "dpkg-poststate-command",
                    "exit": poststate_result.returncode,
                }
            )
        else:
            try:
                after_state = parse_dpkg_state(poststate_result.stdout)
                evidence.write_json(
                    "dpkg-poststate.v1.json",
                    {
                        "installed": [
                            {
                                "architecture": item.architecture,
                                "package": item.package,
                                "version": item.version,
                            }
                            for item in after_state
                        ],
                        "installed_count": len(after_state),
                    },
                )
                parsed_written = True
            except BaseException as collector_error:
                failures.append(
                    {
                        "collector": "dpkg-poststate-parse-evidence",
                        "failure": normalize_failure(collector_error),
                    }
                )
        poststate_complete = (
            raw_written and parsed_written and after_state is not None
        )

    # @ref LLP 0147#fixed-inputs — audit is intentionally outside
    # the poststate try path: command, framing, parse, or evidence failure in
    # one mandatory collector must never suppress the other.
    audit_result: BoundaryCommandResult | None = None
    audit_complete = False
    try:
        audit_result = unit_executor.execute(
            unit=transaction_unit(transaction, "dpkg-audit"),
            command=[str(controller_paths["dpkg"]), "--audit"],
            environment=package_environment,
            cwd=workspace,
            user="root",
            control_root=workspace / "boundary-dpkg-audit",
            immutable_protection=True,
        )
    except BaseException as collector_error:
        failures.append(
            {
                "collector": "dpkg-audit-execution",
                "failure": normalize_failure(collector_error),
            }
        )
    if audit_result is not None:
        raw_written = False
        try:
            evidence.write_json(
                "dpkg-audit.raw.v2.json",
                boundary_result_evidence(audit_result),
            )
            raw_written = True
        except BaseException as collector_error:
            failures.append(
                {
                    "collector": "dpkg-audit-raw-evidence",
                    "failure": normalize_failure(collector_error),
                }
            )
        audit_clean = (
            audit_result.returncode == 0 and audit_result.stdout == b""
        )
        if not audit_clean:
            failures.append(
                {
                    "collector": "dpkg-audit-command",
                    "exit": audit_result.returncode,
                    "stdout_sha256": sha256_bytes(audit_result.stdout),
                }
            )
        audit_complete = raw_written and audit_clean
    return DpkgPostMutationCollection(
        poststate_result=poststate_result,
        after_state=after_state,
        audit_result=audit_result,
        poststate_complete=poststate_complete,
        audit_complete=audit_complete,
        failures=tuple(failures),
    )


def collect_presenter_mutation_failure_evidence(
    *,
    evidence: EvidenceDirectory,
    options: argparse.Namespace,
    original_error: BaseException,
    declared_paths: Sequence[str],
    path_prestate: Mapping[str, Any],
    path_delta_recorded: bool,
    immutable_reattest_recorded: bool,
    dpkg_poststate_complete: bool = True,
    dpkg_audit_complete: bool = True,
    mandated_collector_failures: Sequence[Mapping[str, Any]] = (),
) -> tuple[bool, bool, list[dict[str, Any]]]:
    """Attempt both post-mutation collectors without replacing the cause."""

    failures = [dict(item) for item in mandated_collector_failures]
    if not path_delta_recorded:
        try:
            after = capture_presenter_path_snapshot(declared_paths)
            evidence.write_json(
                "presenter-path-delta.v1.json",
                presenter_path_delta(path_prestate, after),
            )
            path_delta_recorded = True
        except BaseException as evidence_error:
            failures.append(
                {
                    "collector": "presenter-path-delta",
                    "error": repr(evidence_error)[:MAX_ERROR_BYTES],
                }
            )
    dirty_state = {
        "changed_path_evidence_complete": path_delta_recorded,
        "collection_failures": list(failures),
        "dirty_host_possible": True,
        "dpkg_audit_complete": dpkg_audit_complete,
        "dpkg_poststate_complete": dpkg_poststate_complete,
        "disposition": (
            "presenter packages may remain installed or partially "
            "configured; preserve host for bounded recovery"
        ),
        "original_failure": normalize_failure(original_error),
        "post_presenter_union_reattested":
            immutable_reattest_recorded,
        "v5_immutable_union_reattested": False,
    }
    try:
        evidence.write_json(
            "presenter-dirty-host-state.v1.json", dirty_state
        )
    except BaseException as evidence_error:
        failures.append(
            {
                "collector": "dirty-host-state",
                "error": repr(evidence_error)[:MAX_ERROR_BYTES],
            }
        )
    return path_delta_recorded, immutable_reattest_recorded, failures


def execute_run(options: argparse.Namespace) -> int:
    # @ref LLP 0147#developer-execution-boundary — no mutation occurs before
    # authority, source, path, Cargo closure, and physical native admission.
    preflight = static_preflight(options, physical_native=True)
    require(
        os.geteuid() == 0,
        "ROOT_ORCHESTRATOR_REQUIRED",
        "run-start",
        {"effective_uid": 0},
        {"effective_uid": os.geteuid()},
    )
    try:
        account = pwd.getpwnam(BUILD_USER)
    except KeyError:
        fail(
            "BUILD_USER_UNAVAILABLE",
            "run-start",
            {"user": BUILD_USER, "available": True},
            {"available": False},
        )
    started = {
        "authority": authority_identity(options.expected_expose_commit),
        "evidence_class": EVIDENCE_CLASS,
        "format": FORMAT_STARTED,
        **NONCREDIT_FIELDS,
        "preflight": preflight,
        "started_at": utc_now(),
    }
    evidence: EvidenceDirectory | None = None
    live_presenter_units: list[str] = []
    session_a_process_observations: tuple[dict[str, Any], ...] = ()
    presenter_executor = CommandExecutor()
    root_control: Path | None = None
    root_control_before: dict[str, Any] | None = None
    transport_start: dict[str, Any] | None = None
    transport_close: dict[str, Any] | None = None
    transport_attempt_pending = False
    mutable_identities: tuple[dict[str, Any], ...] = ()
    apt_mutation_started = False
    presenter_declared_paths: tuple[str, ...] = ()
    presenter_audit_paths: tuple[str, ...] = ()
    presenter_native_payload: dict[str, Any] | None = None
    native_strong_baseline: dict[str, Any] | None = None
    generated_native_attestation: dict[str, Any] | None = None
    presenter_path_delta_value: dict[str, Any] | None = None
    presenter_path_prestate: dict[str, Any] | None = None
    presenter_path_delta_recorded = False
    post_mutation_reattest_recorded = False
    dpkg_collection_attempted = False
    dpkg_collection: DpkgPostMutationCollection | None = None
    apt_postmutation_collection_attempted = False
    post_mutation_secondary_failures: list[dict[str, Any]] = []
    mutation_failure_evidence_recorded = False
    recorded_mutation_evidence_failures: list[dict[str, Any]] = []
    presenter_controller_paths: dict[str, Path] = {}
    presenter_seals: list[dict[str, Any]] = []
    presenter_seals_created = 0
    presenter_seal_artifacts_recorded = 0
    presenter_unseal_completed = False
    presenter_unseal_recorded = False
    try:
        presenter_source = canonical_root(
            options.presenter_deb_root,
            "presenter payload",
            existing=True,
        )
        admit_nonoverlap(
            {
                "Cargo CAS": options.cargo_cas_root,
                "Cargo home": options.cargo_home,
                "Exact": options.exact_root,
                "Expose": options.expose_root,
                "evidence": options.evidence,
                "native CAS": options.native_cas_root,
                "presenter payload": presenter_source,
                "target": options.target,
                "workspace": options.workspace,
            }
        )
        evidence = EvidenceDirectory.create(
            options.evidence,
            started,
            expected_build_input_locators=preflight[
                "build_input_locators"
            ],
            expected_expose_commit=options.expected_expose_commit,
            expected_expose_tree=preflight["Expose"]["tree"],
            expected_implementation_sources=preflight[
                "implementation_sources"
            ],
        )
        controller = {
            "apt_get": admit_pinned_presenter_controller(
                options.apt_get, "apt_get"
            ),
            "dpkg": admit_pinned_presenter_controller(
                options.dpkg, "dpkg"
            ),
            "dpkg_deb": admit_pinned_presenter_controller(
                options.dpkg_deb, "dpkg_deb"
            ),
            "dpkg_query": admit_pinned_presenter_controller(
                options.dpkg_query, "dpkg_query"
            ),
            "git": admit_controller_executable(
                options.git, "Git controller"
            ),
            "python": admit_controller_executable(options.python, "Python controller"),
            "systemctl": admit_controller_executable(
                options.systemctl, "systemctl controller"
            ),
            "systemd_run": admit_controller_executable(
                options.systemd_run, "systemd-run controller"
            ),
        }
        evidence.write_json("controller-identities.v1.json", controller)
        # @ref LLP 0151#routine-successor-transaction-binding — capture the
        # admitted transaction locators before the access process returns so
        # neither success nor blocker validation learns argv from that process.
        build_input_locators = build_input_locator_evidence(
            expose_root=options.expose_root,
            exact_root=options.exact_root,
            cargo_cas_root=options.cargo_cas_root,
            native_cas_root=options.native_cas_root,
            git=Path(str(controller["git"]["path"])),
            expected_expose_commit=options.expected_expose_commit,
        )
        evidence.write_json(
            "build-input-locators.v1.json", build_input_locators
        )
        evidence.write_json(
            "presenter-helper-environment.v1.json",
            {
                "environment": presenter_helper_environment(),
                "format": "expose-developer-presenter-helper-environment-v1",
                "helper_path_class": "ambient Ubuntu developer-control",
                **NONCREDIT_FIELDS,
            },
        )
        cargo_closure = (
            options.cargo_cas_root
            / "cargo"
            / "sha256"
            / CARGO_CLOSURE_SHA256
        )
        workspace, mutable_identities = materialize_workspace(
            options.expose_root,
            options.exact_root,
            cargo_closure,
            options.workspace,
            options.cargo_home,
            options.target,
            account.pw_uid,
            account.pw_gid,
        )
        evidence.write_json(
            "workspace.v1.json",
            {
                "identities": list(mutable_identities),
                "paths": {
                    key: str(value)
                    for key, value in sorted(workspace.items())
                },
            },
        )
        toolchain = admit_build_toolchain(options.expose_root, physical=True)
        environment = clean_environment(
            options.cargo_home,
            options.target,
            options.workspace,
            toolchain,
        )
        evidence.write_json(
            "build-environment.v1.json",
            {
                "environment": environment,
                "owner": {
                    "gid": account.pw_gid,
                    "uid": account.pw_uid,
                    "user": BUILD_USER,
                },
                "toolchain": toolchain.evidence(),
            },
        )
        unit_executor = OfflineUnitExecutor(
            systemd_run=Path(controller["systemd_run"]["path"]),
            systemctl=Path(controller["systemctl"]["path"]),
            python=Path(controller["python"]["path"]),
        )
        transaction = os.urandom(8).hex()
        root_control_parent_identity()
        root_control = (
            ROOT_CONTROL_PARENT
            / f"{ROOT_CONTROL_PREFIX}{transaction}"
        )
        require(
            not root_control.exists() and not root_control.is_symlink(),
            "ROOT_CONTROL_NAMESPACE_REUSED",
            "presenter-staging",
            {"exists": False},
            {"path": str(root_control)},
        )
        root_control.mkdir(mode=0o711)
        root_control_before = root_control_identity(root_control)
        evidence.write_json(
            "root-control-namespace.v1.json", root_control_before
        )
        (
            presenter_controller_paths,
            presenter_controller_stage,
        ) = stage_pinned_presenter_controllers(
            controller,
            root_control / "controllers",
        )
        evidence.write_json(
            "presenter-controllers.v2.json",
            presenter_controller_stage,
        )
        controller_seal = seal_presenter_paths(
            [
                *(
                    (presenter_controller_paths[name], False)
                    for name in sorted(presenter_controller_paths)
                ),
                (root_control / "controllers", True),
            ],
            label="presenter-controllers",
        )
        presenter_seals.append(controller_seal)
        presenter_seals_created += 1
        evidence.write_json(
            "presenter-controller-seal.v2.json",
            controller_seal,
        )
        presenter_seal_artifacts_recorded += 1
        access_probe = unit_executor.execute(
            unit=transaction_unit(transaction, "access"),
            command=[
                str(Path(controller["python"]["path"])),
                "-I",
                str(SCRIPT_PATH),
                "_build-user-probe",
                "--expose-root",
                build_input_locators["expose_root"],
                "--exact-root",
                build_input_locators["exact_root"],
                "--cargo-cas-root",
                build_input_locators["cargo_cas_root"],
                "--native-cas-root",
                build_input_locators["native_cas_root"],
                "--git",
                build_input_locators["git"],
                "--expected-expose-commit",
                build_input_locators["expected_expose_commit"],
            ],
            environment={
                "GIT_CONFIG_GLOBAL": "/dev/null",
                "GIT_CONFIG_NOSYSTEM": "1",
                "HOME": str(options.workspace),
                "LANG": "C",
                "LC_ALL": "C",
                "PATH": "",
                "PYTHONDONTWRITEBYTECODE": "1",
                "TZ": "UTC",
            },
            cwd=options.workspace,
            user=BUILD_USER,
            control_root=options.workspace / "boundary-access",
        )
        # @ref LLP 0151#routine-successor-transaction-binding — retain the
        # returned boundary result before its exit or report can fail, so the
        # causal access role cannot be substituted during blocker validation.
        evidence.write_json(
            "build-user-access.raw.v2.json",
            boundary_result_evidence(access_probe),
        )
        require(
            access_probe.returncode == 0,
            "BUILD_USER_ACCESS_FAILED",
            "build-user-access",
            {"exit": 0, "uid": account.pw_uid, "gid": account.pw_gid},
            {
                "exit": access_probe.returncode,
                "stderr_sha256": sha256_bytes(access_probe.stderr),
            },
        )
        try:
            access_report = parse_json(
                access_probe.stdout, "build-user access report"
            )
        except RunnerError as report_error:
            fail(
                "BUILD_USER_ACCESS_REPORT_INVALID",
                "build-user-access",
                {"canonical_access_report": True},
                {"cause": normalize_failure(report_error)},
            )
        require(
            isinstance(access_report, dict)
            and access_report.get("format")
            == "exact-developer-build-user-access-v1"
            and access_report.get("status") == "PASS"
            and access_report.get("effective_uid") == account.pw_uid
            and access_report.get("effective_gid") == account.pw_gid,
            "BUILD_USER_ACCESS_REPORT_INVALID",
            "build-user-access",
            {"uid": account.pw_uid, "gid": account.pw_gid, "status": "PASS"},
            {"report": access_report},
        )
        evidence.write_json(
            "build-user-access.v2.json",
            {
                "process": boundary_result_evidence(access_probe),
                "report": access_report,
            },
        )
        metadata = unit_executor.execute(
            unit=transaction_unit(transaction, "metadata"),
            command=cargo_metadata_argv(
                toolchain.paths["cargo"], workspace["manifest"]
            ),
            environment=environment,
            cwd=options.workspace,
            user=BUILD_USER,
            control_root=options.workspace / "boundary-metadata",
        )
        evidence.write_json(
            "cargo-metadata.v2.json", boundary_result_evidence(metadata)
        )
        require(
            metadata.returncode == 0,
            "CARGO_METADATA_FAILED",
            "integration-build",
            {"exit": 0},
            {
                "exit": metadata.returncode,
                "stderr_sha256": sha256_bytes(metadata.stderr),
            },
        )
        # @ref LLP 0150#execution — OfflineUnitExecutor has already admitted
        # the live metadata boundary and terminal teardown before features can
        # authorize the build.
        validate_cargo_metadata_features(metadata.stdout)
        build = unit_executor.execute(
            unit=transaction_unit(transaction, "build"),
            command=cargo_build_argv(
                toolchain.paths["cargo"], workspace["manifest"]
            ),
            environment=environment,
            cwd=options.workspace,
            user=BUILD_USER,
            control_root=options.workspace / "boundary-build",
        )
        evidence.write_json("cargo-build.v2.json", boundary_result_evidence(build))
        require(
            build.returncode == 0,
            "CARGO_BUILD_FAILED",
            "integration-build",
            {"exit": 0},
            {
                "exit": build.returncode,
                "stderr_sha256": sha256_bytes(build.stderr),
            },
        )
        binary = (
            options.target / "debug" / "expose-exact-native-host-gate"
        )
        binary_raw = read_regular(binary, MAX_INPUT_BYTES, "integration binary")
        metadata_binary = binary.stat()
        require(
            stat.S_ISREG(metadata_binary.st_mode)
            and not binary.is_symlink()
            and bool(metadata_binary.st_mode & 0o111),
            "INTEGRATION_BINARY_UNSAFE",
            "integration-build",
            {"regular_executable": True},
            {"path": str(binary), "mode": stat.S_IMODE(metadata_binary.st_mode)},
        )
        binary_identity = {
            "device": metadata_binary.st_dev,
            "inode": metadata_binary.st_ino,
            "path": str(binary),
            "sha256": sha256_bytes(binary_raw),
            "size": len(binary_raw),
        }
        evidence.write_json("binary.v1.json", binary_identity)
        evidence.write_json(
            "reattest-after-build.v1.json", reattest_immutable_union(options)
        )
        self_checks = unit_executor.execute(
            unit=transaction_unit(transaction, "self-checks"),
            command=fixed_integration_argv(binary, "self-checks"),
            environment={
                "HOME": str(options.workspace),
                "LANG": "C",
                "LC_ALL": "C",
                "PATH": "",
                "TZ": "UTC",
            },
            cwd=options.workspace,
            user=BUILD_USER,
            control_root=options.workspace / "boundary-self-checks",
        )
        evidence.write_json(
            "self-checks-process.v2.json",
            boundary_result_evidence(self_checks),
        )
        require(
            self_checks.returncode == 0,
            "SELF_CHECKS_FAILED",
            "integration-self-checks",
            {"exit": 0},
            {
                "exit": self_checks.returncode,
                "stderr_sha256": sha256_bytes(self_checks.stderr),
            },
        )
        try:
            self_check_report = validate_self_checks(self_checks.stdout)
        except RunnerError as report_error:
            fail(
                "SELF_CHECK_REPORT_INVALID",
                "integration-self-checks",
                {"fixed_self_check_report": True},
                {"cause": normalize_failure(report_error)},
            )
        evidence.write_json(
            "self-checks-report.v1.json", self_check_report
        )
        evidence.write_json(
            "reattest-after-self-checks.v1.json",
            reattest_immutable_union(options),
        )
        session_a = unit_executor.execute(
            unit=transaction_unit(transaction, "session-a"),
            command=fixed_integration_argv(binary, "automated"),
            environment={
                "HOME": str(options.workspace),
                "LANG": "C",
                "LC_ALL": "C",
                "PATH": "",
                "TZ": "UTC",
            },
            cwd=options.workspace,
            user=BUILD_USER,
            control_root=options.workspace / "boundary-session-a",
        )
        evidence.write_json(
            "session-a-process.v2.json", boundary_result_evidence(session_a)
        )
        require(
            session_a.returncode == 0,
            "SESSION_A_FAILED",
            "automated-session",
            {"exit": 0},
            {
                "exit": session_a.returncode,
                "stderr_sha256": sha256_bytes(session_a.stderr),
            },
        )
        try:
            session_a_report = validate_session_a(
                session_a.stdout,
                binary_identity,
                session_a.unit,
            )
        except RunnerError as report_error:
            fail(
                "SESSION_A_REPORT_INVALID",
                "automated-session",
                {"fixed_session_a_report": True},
                {"cause": normalize_failure(report_error)},
            )
        session_a_process_observations = tuple(
            {
                "role": role,
                "session": "session-a",
                **attest_process_record_gone(
                    session_a_report["session"][f"{role}_process"]
                ),
            }
            for role in ("host", "worker")
        )
        evidence.write_json("session-a-report.v1.json", session_a_report)
        evidence.write_json(
            "reattest-after-session-a.v1.json",
            reattest_immutable_union(options),
        )
        presenter_manifest_raw = verify_identity(
            options.expose_root / PRESENTER_MANIFEST,
            PRESENTER_MANIFEST_SIZE,
            PRESENTER_MANIFEST_SHA256,
            "presenter manifest",
        )
        _, presenter_entries = parse_presenter_manifest(presenter_manifest_raw)
        staged_presenter_root = root_control / "presenter-debs"
        staged_presenter = stage_presenter_payload(
            presenter_entries,
            presenter_source,
            staged_presenter_root,
        )
        evidence.write_json("presenter-stage.v2.json", staged_presenter)
        presenter_control = unit_executor.execute(
            unit=transaction_unit(transaction, "deb-control"),
            command=[
                str(Path(controller["python"]["path"])),
                "-I",
                str(SCRIPT_PATH),
                "_presenter-control-probe",
                "--expose-root",
                str(options.expose_root),
                "--staged-root",
                str(staged_presenter_root),
                "--dpkg-deb",
                str(presenter_controller_paths["dpkg_deb"]),
            ],
            environment={
                "HOME": str(options.workspace),
                "LANG": "C",
                "LC_ALL": "C",
                "PATH": "",
                "PYTHONDONTWRITEBYTECODE": "1",
                "TZ": "UTC",
            },
            cwd=options.workspace,
            user=BUILD_USER,
            control_root=options.workspace / "boundary-deb-control",
            immutable_protection=True,
        )
        evidence.write_json(
            "presenter-control-process.raw.v2.json",
            boundary_result_evidence(presenter_control),
        )
        require(
            presenter_control.returncode == 0,
            "PRESENTER_CONTROL_PROBE_FAILED",
            "presenter-control-verification",
            {"exit": 0},
            {
                "exit": presenter_control.returncode,
                "stderr_sha256": sha256_bytes(presenter_control.stderr),
            },
        )
        try:
            control_report = parse_json(
                presenter_control.stdout, "presenter control report"
            )
        except RunnerError as report_error:
            fail(
                "PRESENTER_CONTROL_REPORT_INVALID",
                "presenter-control-verification",
                {"canonical_control_report": True},
                {"cause": normalize_failure(report_error)},
            )
        control_report = validate_presenter_control_report_authority(
            control_report,
            phase="presenter-control-verification",
        )
        require(
            isinstance(control_report, dict)
            and set(control_report)
            == {
                "declared_path_inventory",
                "format",
                "generated_control_members",
                "helper_environment",
                "identities",
                "native_payload_authority",
                "status",
            }
            and control_report.get("format")
            == "expose-developer-presenter-control-identities-v3"
            and control_report.get("status") == "PASS"
            and control_report.get("helper_environment")
            == {
                "environment": presenter_helper_environment(),
                "helper_path_class": "ambient Ubuntu developer-control",
                **NONCREDIT_FIELDS,
            }
            and isinstance(control_report.get("identities"), list)
            and len(control_report["identities"]) == PRESENTER_ENTRY_COUNT,
            "PRESENTER_CONTROL_REPORT_INVALID",
            "presenter-control-verification",
            {
                "fixed_ambient_helper_environment": True,
                "identity_count": PRESENTER_ENTRY_COUNT,
                "status": "PASS",
            },
            {"report": control_report},
        )
        presenter_identities = tuple(
            sorted(
                PackageIdentity(
                    package=item["package"],
                    version=item["version"],
                    architecture=item["architecture"],
                    filename=item["filename"],
                )
                for item in control_report["identities"]
            )
        )
        try:
            presenter_declared_paths = (
                validate_presenter_declared_path_inventory(
                    control_report.get("declared_path_inventory"),
                    presenter_entries,
                )
            )
        except RunnerError as inventory_error:
            fail(
                "PRESENTER_CONTROL_PATH_INVENTORY_INVALID",
                "presenter-control-verification",
                {"fixed_declared_path_inventory": True},
                {"cause": normalize_failure(inventory_error)},
            )
        evidence.write_json(
            "presenter-path-inventory.v2.json",
            control_report["declared_path_inventory"],
        )
        presenter_native_payload = (
            validate_presenter_native_payload_authority(
                control_report.get("native_payload_authority"),
                presenter_entries,
            )
        )
        archive_declared_paths = tuple(
            presenter_native_payload["archive_paths"]
        )
        require(
            presenter_declared_paths == archive_declared_paths,
            "PRESENTER_PATH_AUTHORITIES_DISAGREE",
            "presenter-control-verification",
            {
                "tar_and_contents_path_unions": "exact",
                "path_count": len(archive_declared_paths),
            },
            {
                "contents_path_count": len(presenter_declared_paths),
                "contents_sha256": sha256_bytes(
                    canonical_bytes(presenter_declared_paths)
                ),
                "tar_path_count": len(archive_declared_paths),
                "tar_sha256": sha256_bytes(
                    canonical_bytes(archive_declared_paths)
                ),
            },
        )
        presenter_declared_paths = archive_declared_paths
        reviewed_generated_controls = (
            validate_reviewed_generated_control_members(
                control_report.get("generated_control_members"),
                presenter_entries,
            )
        )
        presenter_audit_paths = tuple(
            sorted(
                set(presenter_declared_paths)
                | {
                    rule["output"]["path"]
                    for rule in GENERATED_NATIVE_OUTPUT_RULES
                }
            )
        )
        evidence.write_json(
            "presenter-native-payload-authority.v1.json",
            presenter_native_payload,
        )
        evidence.write_json(
            "presenter-generated-control-authority.v1.json",
            reviewed_generated_controls,
        )
        evidence.write_json(
            "presenter-generated-output-policy.v1.json",
            generated_native_output_policy(),
        )
        evidence.write_json(
            "presenter-control.v2.json",
            {
                "process": boundary_result_evidence(presenter_control),
                "report": control_report,
            },
        )
        package_environment = presenter_package_environment()
        apt_policy, presenter_apt_cache = materialize_presenter_apt_cache(
            presenter_entries,
            presenter_identities,
            staged_presenter_root,
            root_control / "apt-cache",
            presenter_controller_paths["dpkg"],
        )
        evidence.write_json(
            "presenter-apt-cache.v1.json", presenter_apt_cache
        )
        apt_policy_evidence = validate_apt_policy(
            apt_policy, state="prepared"
        )
        evidence.write_json("apt-policy.v2.json", apt_policy_evidence)
        package_seal = seal_presenter_paths(
            presenter_package_seal_targets(
                presenter_entries,
                staged_presenter_root,
                apt_policy,
            ),
            label="presenter-packages-and-policy",
        )
        presenter_seals.append(package_seal)
        presenter_seals_created += 1
        evidence.write_json(
            "presenter-package-seal.v2.json",
            package_seal,
        )
        presenter_seal_artifacts_recorded += 1
        apt_environment = {
            **package_environment,
            # APT reads APT_CONFIG before its parts/main configuration.  The
            # equivalent argv overrides arrive too late to exclude ambient
            # hooks, preferences, and caches.
            # @ref LLP 0151#routine-successor-transaction-binding — inherited
            # presenter inputs are re-bound through this fresh policy.
            "APT_CONFIG": str(apt_policy.bootstrap),
        }
        evidence.write_json(
            "presenter-environment.v2.json",
            {
                "complete_exec_set_observed": False,
                "environment": package_environment,
                "apt_environment": apt_environment,
                "maintainer_script_path_class": "ambient Ubuntu developer-control",
            },
        )
        dpkg_before = unit_executor.execute(
            unit=transaction_unit(transaction, "dpkg-before"),
            command=dpkg_query_argv(
                presenter_controller_paths["dpkg_query"]
            ),
            environment=package_environment,
            cwd=options.workspace,
            user="root",
            control_root=options.workspace / "boundary-dpkg-before",
            immutable_protection=True,
        )
        evidence.write_json(
            "dpkg-prestate.raw.v2.json",
            boundary_result_evidence(dpkg_before),
        )
        require(
            dpkg_before.returncode == 0,
            "DPKG_PRESTATE_FAILED",
            "presenter-package-state",
            {"exit": 0},
            {"exit": dpkg_before.returncode},
        )
        try:
            before_state = parse_dpkg_state(dpkg_before.stdout)
        except RunnerError as state_error:
            fail(
                "DPKG_PRESTATE_REPORT_INVALID",
                "presenter-package-state",
                {"canonical_dpkg_prestate": True},
                {"cause": normalize_failure(state_error)},
            )
        evidence.write_json(
            "dpkg-prestate.v2.json",
            {
                "installed_count": len(before_state),
                "process": boundary_result_evidence(dpkg_before),
            },
        )
        evidence.write_json(
            "presenter-generated-preexisting-authority.v1.json",
            attest_preexisting_generated_output_authority(before_state),
        )
        # @ref LLP 0147#fixed-inputs — whole-payload path preparation must
        # finish before even the non-mutating apt simulation. A missing
        # dpkg-deb helper or malformed archive therefore cannot reach apt.
        simulation = unit_executor.execute(
            unit=transaction_unit(transaction, "apt-simulate"),
            command=apt_argv(
                presenter_controller_paths["apt_get"],
                presenter_identities,
                staged_presenter_root,
                apt_policy,
                simulate=True,
            ),
            environment=apt_environment,
            cwd=options.workspace,
            user="root",
            control_root=options.workspace / "boundary-apt-simulate",
            immutable_protection=True,
        )
        evidence.write_json(
            "apt-simulation.raw.v2.json",
            boundary_result_evidence(simulation),
        )
        require(
            simulation.returncode == 0,
            "PRESENTER_SIMULATION_FAILED",
            "presenter-package-plan",
            {"exit": 0},
            {
                "exit": simulation.returncode,
                "stderr_sha256": sha256_bytes(simulation.stderr),
            },
        )
        try:
            parsed_plan = parse_apt_plan(
                simulation.stdout, presenter_identities
            )
        except RunnerError as plan_error:
            fail(
                "PRESENTER_SIMULATION_REPORT_INVALID",
                "presenter-package-plan",
                {"exact_simulation_plan": True},
                {"cause": normalize_failure(plan_error)},
            )
        evidence.write_json(
            "apt-simulation.v2.json",
            {
                "not_upgraded": parsed_plan.not_upgraded,
                "planned_count": len(parsed_plan.identities),
                "process": boundary_result_evidence(simulation),
            },
        )
        presenter_stage_before_install = reattest_staged_presenter(
            presenter_entries, staged_presenter_root
        )
        require(
            _stage_artifact_without_nlink(presenter_stage_before_install)
            == _stage_artifact_without_nlink(staged_presenter),
            "PRESENTER_STAGE_INODE_CHANGED",
            "presenter-staging",
            {"same_stage": True},
            {"same_stage": False},
        )
        evidence.write_json(
            "presenter-stage-preinstall.v2.json",
            presenter_stage_before_install,
        )
        presenter_apt_cache_before_install = reattest_presenter_apt_cache(
            presenter_entries,
            staged_presenter_root,
            apt_policy.archives,
            installation_started=False,
            state="post-simulation-preinstall",
        )
        require(
            presenter_apt_cache_before_install["records"]
            == presenter_apt_cache["records"]
            and presenter_apt_cache_before_install["archive_identity"]
            == presenter_apt_cache["archive_identity"],
            "APT_CACHE_INODE_CHANGED",
            "presenter-package-plan",
            {"same_inodes": True, "same_archive_root": True},
            {
                "same_inodes": (
                    presenter_apt_cache_before_install["records"]
                    == presenter_apt_cache["records"]
                ),
                "same_archive_root": (
                    presenter_apt_cache_before_install["archive_identity"]
                    == presenter_apt_cache["archive_identity"]
                ),
            },
        )
        evidence.write_json(
            "presenter-apt-cache-preinstall.v1.json",
            presenter_apt_cache_before_install,
        )
        apt_policy_before_install = validate_apt_policy(
            apt_policy, state="post-simulation-preinstall"
        )
        require(
            _apt_policy_immutable_projection(apt_policy_before_install)
            == _apt_policy_immutable_projection(apt_policy_evidence),
            "APT_POLICY_CHANGED",
            "presenter-package-plan",
            _apt_policy_immutable_projection(apt_policy_evidence),
            _apt_policy_immutable_projection(apt_policy_before_install),
        )
        evidence.write_json(
            "apt-policy-preinstall.v2.json",
            apt_policy_before_install,
        )
        evidence.write_json(
            "presenter-immutable-preinstall.v2.json",
            reattest_presenter_seals(
                presenter_seals,
                phase="post-simulation-preinstall",
            ),
        )
        require(
            root_control_identity(root_control) == root_control_before,
            "ROOT_CONTROL_NAMESPACE_CHANGED",
            "presenter-staging",
            root_control_before,
            root_control_identity(root_control),
        )
        native_strong_baseline = capture_native_strong_baseline(
            options.expose_root,
            options.native_cas_root,
        )
        evidence.write_json(
            "native-prepresenter-baseline.v1.json",
            native_strong_baseline,
        )
        presenter_path_prestate = capture_presenter_path_snapshot(
            presenter_audit_paths
        )
        evidence.write_json(
            "presenter-path-prestate.v1.json",
            presenter_path_prestate,
        )
        installation_unit = transaction_unit(transaction, "apt-install")
        installation_command = apt_argv(
            presenter_controller_paths["apt_get"],
            presenter_identities,
            staged_presenter_root,
            apt_policy,
            simulate=False,
        )
        # @ref LLP 0151#routine-successor-transaction-binding — this exact
        # marker distinguishes a boundary failure before a result exists from
        # a fabricated post-mutation packet that simply omits APT's result.
        evidence.write_json(
            "apt-install-attempt.v2.json",
            {
                "argv": installation_command,
                "environment_sha256": sha256_bytes(
                    canonical_bytes(
                        boundary_command_environment(
                            apt_environment, installation_unit
                        )
                    )
                ),
                "format": "expose-developer-apt-install-attempt-v2",
                "state": "ARMED_PRE_EXECUTE",
                "unit": installation_unit,
            },
        )
        # @ref LLP 0147#fixed-inputs — from this assignment onward
        # apt/maintainer code may have mutated the host, so every exit must run
        # the independent delta and immutable-input evidence epilogue.
        apt_mutation_started = True
        installation = unit_executor.execute(
            unit=installation_unit,
            command=installation_command,
            environment=apt_environment,
            cwd=options.workspace,
            user="root",
            control_root=options.workspace / "boundary-apt-install",
            timeout=3600,
            immutable_protection=True,
        )
        # @ref LLP 0147#fixed-inputs — apt/maintainer failure is the
        # primary transaction cause.  Capture it before independently running
        # every post-mutation collector, then raise it only after their durable
        # evidence attempts have completed.
        installation_evidence, installation_failure = (
            capture_presenter_install_validation(installation)
        )
        (
            apt_postmutation_failures,
            _,
        ) = collect_presenter_apt_postmutation_evidence(
            evidence=evidence,
            entries=presenter_entries,
            staged_root=staged_presenter_root,
            prepared_stage=staged_presenter,
            policy=apt_policy,
            prepared_policy=apt_policy_evidence,
            prepared_cache=presenter_apt_cache,
            presenter_seals=presenter_seals,
        )
        apt_postmutation_collection_attempted = True
        post_mutation_secondary_failures.extend(
            apt_postmutation_failures
        )
        try:
            evidence.write_json(
                "apt-install.raw.v2.json",
                boundary_result_evidence(installation),
            )
        except BaseException as collector_error:
            post_mutation_secondary_failures.append(
                {
                    "collector": "apt-install-raw-evidence",
                    "failure": normalize_failure(collector_error),
                }
            )
            if installation_failure is None:
                raise
        assert presenter_path_prestate is not None
        try:
            presenter_path_after = capture_presenter_path_snapshot(
                presenter_audit_paths
            )
            presenter_path_delta_value = presenter_path_delta(
                presenter_path_prestate, presenter_path_after
            )
            evidence.write_json(
                "presenter-path-delta.v1.json",
                presenter_path_delta_value,
            )
            presenter_path_delta_recorded = True
        except BaseException as collector_error:
            post_mutation_secondary_failures.append(
                {
                    "collector": "presenter-path-delta",
                    "failure": normalize_failure(collector_error),
                }
            )
        try:
            dpkg_collection = collect_dpkg_postmutation_evidence(
                evidence=evidence,
                unit_executor=unit_executor,
                transaction=transaction,
                controller_paths=presenter_controller_paths,
                package_environment=package_environment,
                workspace=options.workspace,
            )
        except BaseException as collector_error:
            dpkg_collection = DpkgPostMutationCollection(
                poststate_result=None,
                after_state=None,
                audit_result=None,
                poststate_complete=False,
                audit_complete=False,
                failures=(
                    {
                        "collector": "dpkg-collector-orchestrator",
                        "failure": normalize_failure(collector_error),
                    },
                ),
            )
        dpkg_collection_attempted = True
        if installation_failure is not None:
            try:
                evidence.write_json(
                    "presenter-install-recovery.v1.json",
                    presenter_install_recovery_record(
                        installation,
                        dpkg_collection.audit_result,
                        before_count=len(before_state),
                        after_count=(
                            len(dpkg_collection.after_state)
                            if dpkg_collection.after_state is not None
                            else None
                        ),
                    ),
                )
            except BaseException as collector_error:
                post_mutation_secondary_failures.append(
                    {
                        "collector": "presenter-install-recovery",
                        "failure": normalize_failure(collector_error),
                    }
                )
            (
                presenter_path_delta_recorded,
                post_mutation_reattest_recorded,
                recorded_mutation_evidence_failures,
            ) = collect_presenter_mutation_failure_evidence(
                evidence=evidence,
                options=options,
                original_error=installation_failure,
                declared_paths=presenter_audit_paths,
                path_prestate=presenter_path_prestate,
                path_delta_recorded=presenter_path_delta_recorded,
                immutable_reattest_recorded=
                    post_mutation_reattest_recorded,
                dpkg_poststate_complete=
                    dpkg_collection.poststate_complete,
                dpkg_audit_complete=dpkg_collection.audit_complete,
                mandated_collector_failures=(
                    *post_mutation_secondary_failures,
                    *dpkg_collection.failures,
                ),
            )
            mutation_failure_evidence_recorded = True
            raise installation_failure
        require(
            not post_mutation_secondary_failures
            and not dpkg_collection.failures
            and dpkg_collection.poststate_complete
            and dpkg_collection.audit_complete,
            "POST_MUTATION_DPKG_COLLECTOR_INCOMPLETE",
            "presenter-package-state",
            {
                "dpkg_poststate_complete": True,
                "dpkg_audit_complete": True,
            },
            {
                "failures": [
                    *post_mutation_secondary_failures,
                    *dpkg_collection.failures,
                ]
            },
        )
        assert dpkg_collection.poststate_result is not None
        assert dpkg_collection.audit_result is not None
        assert dpkg_collection.after_state is not None
        dpkg_after = dpkg_collection.poststate_result
        dpkg_audit = dpkg_collection.audit_result
        after_state = dpkg_collection.after_state
        staged_after = reattest_staged_presenter(
            presenter_entries, staged_presenter_root
        )
        require(
            root_control_identity(root_control) == root_control_before,
            "ROOT_CONTROL_NAMESPACE_CHANGED",
            "presenter-staging",
            root_control_before,
            root_control_identity(root_control),
        )
        require(
            _stage_artifact_without_nlink(staged_after)
            == _stage_artifact_without_nlink(staged_presenter),
            "PRESENTER_STAGE_INODE_CHANGED",
            "presenter-staging",
            {"same_inodes": True},
            {"same_inodes": False},
        )
        assert installation_evidence is not None
        evidence.write_json(
            "apt-install.v2.json",
            installation_evidence,
        )
        poststate = require_presenter_poststate(
            before_state, after_state, presenter_identities
        )
        require(
            poststate["installed_count"] == PRESENTER_ENTRY_COUNT,
            "PRESENTER_PREINSTALLED_PACKAGE",
            "presenter-package-state",
            {"newly_installed": PRESENTER_ENTRY_COUNT},
            {"newly_installed": poststate["installed_count"]},
        )
        assert presenter_native_payload is not None
        assert native_strong_baseline is not None
        assert presenter_path_delta_value is not None
        generated_native_attestation = attest_generated_native_outputs(
            presenter_native_payload,
            presenter_entries,
            presenter_identities,
        )
        evidence.write_json(
            "presenter-generated-output-attestation.v1.json",
            generated_native_attestation,
        )
        (
            post_mutation_immutable,
            post_mutation_native,
        ) = reattest_immutable_union_after_presenter(
            options,
            archive_declared_paths=presenter_declared_paths,
            audit_paths=presenter_audit_paths,
            path_prestate=presenter_path_prestate,
            path_delta=presenter_path_delta_value,
            presenter_entries=presenter_entries,
            presenter_identities=presenter_identities,
            payload_authority=presenter_native_payload,
            generated_attestation=generated_native_attestation,
            baseline_strong_scan=native_strong_baseline,
        )
        evidence.write_json(
            "native-postpresenter-superset-after-mutation.v1.json",
            post_mutation_native,
        )
        evidence.write_json(
            "reattest-after-presenter-mutation.v1.json",
            post_mutation_immutable,
        )
        post_mutation_reattest_recorded = True
        installed_paths = capture_presenter_installed_paths(
            presenter_identities
        )
        evidence.write_json(
            "presenter-installed-paths.v1.json", installed_paths
        )
        presenter_evidence = {
            "disposition": "installed packages remain installed",
            "installed_count": PRESENTER_ENTRY_COUNT,
            "manifest_sha256": PRESENTER_MANIFEST_SHA256,
            "plan_exact": True,
            "poststate": poststate,
            "installed_path_count": installed_paths["path_count"],
            "stage": staged_after,
        }
        evidence.write_json(
            "presenter-poststate.v2.json",
            {
                **presenter_evidence,
                "dpkg_audit": boundary_result_evidence(dpkg_audit),
                "dpkg_poststate": boundary_result_evidence(dpkg_after),
            },
        )
        (
            post_presenter_immutable,
            post_presenter_native,
        ) = reattest_immutable_union_after_presenter(
            options,
            archive_declared_paths=presenter_declared_paths,
            audit_paths=presenter_audit_paths,
            path_prestate=presenter_path_prestate,
            path_delta=presenter_path_delta_value,
            presenter_entries=presenter_entries,
            presenter_identities=presenter_identities,
            payload_authority=presenter_native_payload,
            generated_attestation=generated_native_attestation,
            baseline_strong_scan=native_strong_baseline,
        )
        evidence.write_json(
            "native-postpresenter-superset-after-presenter.v1.json",
            post_presenter_native,
        )
        require(
            native_presenter_superset_stable_projection(
                post_presenter_native
            )
            == native_presenter_superset_stable_projection(
                post_mutation_native
            ),
            "NATIVE_PRESENTER_STATE_CHANGED_AFTER_MUTATION",
            "native-closure-verification",
            {"same_post_presenter_state": True},
            {"same_post_presenter_state": False},
        )
        evidence.write_json(
            "reattest-after-presenter.v1.json",
            post_presenter_immutable,
        )
        presenter_tools = {
            "scrot": admit_controller_executable(options.scrot, "scrot"),
            "startxfce4": admit_controller_executable(
                options.startxfce4, "startxfce4"
            ),
            "vncpasswd": admit_controller_executable(
                options.vncpasswd, "tigervncpasswd"
            ),
            "xauth": admit_controller_executable(options.xauth, "xauth"),
            "xdotool": admit_controller_executable(
                options.xdotool, "xdotool"
            ),
            "xdpyinfo": admit_controller_executable(
                options.xdpyinfo, "xdpyinfo"
            ),
            "xprop": admit_controller_executable(options.xprop, "xprop"),
            "xvnc": admit_controller_executable(options.xvnc, "Xtigervnc"),
        }
        for label, library in (
            ("lib_x11", options.lib_x11),
            ("lib_xi", options.lib_xi),
        ):
            resolved_library = library.resolve(strict=True)
            raw = read_regular(
                resolved_library, MAX_INPUT_BYTES, label
            )
            presenter_tools[label] = {
                "path": str(resolved_library),
                "sha256": sha256_bytes(raw),
                "size": len(raw),
            }
        evidence.write_json(
            "presenter-tool-identities.v1.json", presenter_tools
        )
        require(
            DISPLAY_PATTERN.fullmatch(options.display) is not None
            and RFB_PORT_PATTERN.fullmatch(str(options.rfb_port)) is not None,
            "DISPLAY_SELECTION_INVALID",
            "display-preflight",
            {"display": ":N", "rfb_port": "10000..65535"},
            {"display": options.display, "rfb_port": options.rfb_port},
        )
        vnc_plaintext = os.urandom(4).hex()
        vnc_password_result = presenter_executor.run(
            [presenter_tools["vncpasswd"]["path"], "-f"],
            environment={
                "HOME": str(options.workspace),
                "LANG": "C",
                "LC_ALL": "C",
                "PATH": "",
            },
            cwd=options.workspace,
            timeout=30,
            input_bytes=(vnc_plaintext + "\n").encode("ascii"),
        )
        password_raw = vnc_password_result.stdout
        require(
            vnc_password_result.returncode == 0
            and
            bool(password_raw)
            and len(password_raw) == 8,
            "VNC_PASSWORD_FILE_UNSAFE",
            "display-preflight",
            {"generator_exit": 0, "output_bytes": 8},
            {
                "exit": vnc_password_result.returncode,
                "bytes": len(password_raw),
            },
        )
        staged_vnc_password = root_control / "vnc-password"
        write_exclusive(staged_vnc_password, password_raw, mode=0o400)
        os.chown(staged_vnc_password, account.pw_uid, account.pw_gid)
        require(
            read_regular(
                staged_vnc_password, 8, "staged VNC password verifier"
            )
            == password_raw,
            "VNC_PASSWORD_STAGE_MISMATCH",
            "display-preflight",
            {"same_bytes_in_memory": True},
            {"same_bytes_in_memory": False},
        )
        evidence.write_json(
            "vnc-password-stage.v1.json",
            {
                "mode": stat.S_IMODE(staged_vnc_password.stat().st_mode),
                "inode": staged_vnc_password.stat().st_ino,
                "secret_hash_recorded": False,
                "size": len(password_raw),
                "staged_path": str(staged_vnc_password),
            },
        )
        print(
            f"Per-run loopback VNC password: {vnc_plaintext}",
            flush=True,
        )
        display_number = int(options.display[1:])
        display_socket = Path("/tmp/.X11-unix") / f"X{display_number}"
        require(
            not display_socket.exists() and not display_socket.is_symlink(),
            "DISPLAY_ALREADY_IN_USE",
            "display-preflight",
            {"socket_exists": False},
            {"socket": str(display_socket)},
        )
        require(
            port_listener_inventory(options.rfb_port) == [],
            "VNC_PORT_ALREADY_IN_USE",
            "display-preflight",
            {"listeners": []},
            {"listeners": port_listener_inventory(options.rfb_port)},
        )
        xauthority = root_control / "Xauthority"
        wrong_xauthority = root_control / "wrong-Xauthority"
        write_exclusive(wrong_xauthority, b"", mode=0o444)
        cookie = os.urandom(16).hex()
        xauth_result = presenter_executor.run(
            [
                presenter_tools["xauth"]["path"],
                "-f",
                str(xauthority),
            ],
            environment={"HOME": str(options.workspace), "LANG": "C", "LC_ALL": "C", "PATH": ""},
            cwd=options.workspace,
            timeout=30,
            input_bytes=(
                f"add {options.display} MIT-MAGIC-COOKIE-1 {cookie}\n"
            ).encode("ascii"),
        )
        require(
            xauth_result.returncode == 0,
            "XAUTHORITY_CREATION_FAILED",
            "display-preflight",
            {"exit": 0},
            {"exit": xauth_result.returncode},
        )
        os.chown(xauthority, account.pw_uid, account.pw_gid)
        os.chmod(xauthority, 0o400)
        x11_preflight = validate_x11_preflight(
            options.display, xauthority
        ) if display_socket.exists() else {
            "display": options.display,
            "xauthority": str(xauthority),
            "xauthority_inode": xauthority.stat().st_ino,
            "xauthority_mode": stat.S_IMODE(xauthority.stat().st_mode),
            "xauthority_size": xauthority.stat().st_size,
        }
        xvnc_unit = transaction_unit(transaction, "xvnc")
        live_presenter_units.append(xvnc_unit)
        xvnc_record = start_presenter_unit(
            presenter_executor,
            systemd_run=Path(controller["systemd_run"]["path"]),
            systemctl=Path(controller["systemctl"]["path"]),
            unit=xvnc_unit,
            command=[
                presenter_tools["xvnc"]["path"],
                options.display,
                "-localhost",
                "yes",
                "-rfbport",
                str(options.rfb_port),
                "-SecurityTypes",
                "VncAuth",
                "-PasswordFile",
                str(staged_vnc_password),
                "-auth",
                str(xauthority),
                "-geometry",
                "1280x800",
                "-depth",
                "24",
                "-nolisten",
                "tcp",
            ],
            environment={
                "HOME": str(options.workspace),
                "LANG": "C",
                "LC_ALL": "C",
                "PATH": MAINTAINER_SCRIPT_PATH,
                "TZ": "UTC",
                "XAUTHORITY": str(xauthority),
            },
            cwd=options.workspace,
        )
        xvnc_process = read_process_identity(
            xvnc_record["main_pid"], xvnc_unit
        )
        require(
            xvnc_process.executable == presenter_tools["xvnc"]["path"]
            and xvnc_process.executable_sha256
            == presenter_tools["xvnc"]["sha256"],
            "XVNC_PROCESS_IDENTITY_MISMATCH",
            "display-preflight",
            {
                "path": presenter_tools["xvnc"]["path"],
                "sha256": presenter_tools["xvnc"]["sha256"],
            },
            {
                "path": xvnc_process.executable,
                "sha256": xvnc_process.executable_sha256,
            },
        )
        xvnc_record["process"] = process_identity_evidence(xvnc_process)
        deadline = time.monotonic() + 30
        while not display_socket.exists() and time.monotonic() < deadline:
            time.sleep(0.05)
        x11_preflight = validate_x11_preflight(options.display, xauthority)
        listener_evidence = attest_loopback_listener(
            xvnc_record["main_pid"], options.rfb_port
        )
        try:
            with socket.create_connection(
                ("127.0.0.1", options.rfb_port), timeout=2
            ):
                listener_evidence["loopback_connect"] = "PASS"
        except OSError as exc:
            fail(
                "VNC_LOOPBACK_CONNECT_FAILED",
                "display-preflight",
                {"loopback_connect": "PASS"},
                {"error": str(exc)[:MAX_ERROR_BYTES]},
            )
        listener_evidence["x11_unix_sockets"] = x11_unix_socket_inventory(
            options.display
        )
        require(
            bool(listener_evidence["x11_unix_sockets"]),
            "X11_UNIX_SOCKET_UNAVAILABLE",
            "display-preflight",
            {"filesystem_or_abstract_socket": True},
            {"sockets": listener_evidence["x11_unix_sockets"]},
        )
        evidence.write_json("vnc-listener.v1.json", listener_evidence)
        xfce_unit = transaction_unit(transaction, "xfce")
        live_presenter_units.append(xfce_unit)
        xfce_record = start_presenter_unit(
            presenter_executor,
            systemd_run=Path(controller["systemd_run"]["path"]),
            systemctl=Path(controller["systemctl"]["path"]),
            unit=xfce_unit,
            command=[presenter_tools["startxfce4"]["path"]],
            environment={
                "DISPLAY": options.display,
                "HOME": str(options.workspace),
                "LANG": "C",
                "LC_ALL": "C",
                "PATH": MAINTAINER_SCRIPT_PATH,
                "TZ": "UTC",
                "XAUTHORITY": str(xauthority),
            },
            cwd=options.workspace,
        )
        x11_environment = {
            "DISPLAY": options.display,
            "HOME": str(options.workspace),
            "LANG": "C",
            "LC_ALL": "C",
            "PATH": "",
            "TZ": "UTC",
            "XAUTHORITY": str(xauthority),
        }
        run_nonce = os.urandom(32).hex()
        wm_deadline = time.monotonic() + 30
        wm_output = b""
        while time.monotonic() < wm_deadline:
            wm_probe = presenter_executor.run(
                [
                    presenter_tools["xprop"]["path"],
                    "-root",
                    "_NET_SUPPORTING_WM_CHECK",
                ],
                environment=x11_environment,
                cwd=options.workspace,
                timeout=10,
            )
            wm_output = wm_probe.stdout
            if (
                wm_probe.returncode == 0
                and b"_NET_SUPPORTING_WM_CHECK(WINDOW): window id #" in wm_output
            ):
                break
            time.sleep(0.05)
        require(
            b"_NET_SUPPORTING_WM_CHECK(WINDOW): window id #" in wm_output,
            "WINDOW_MANAGER_NOT_READY",
            "display-preflight",
            {"ewmh_window_manager": True},
            {"stdout": wm_output.decode("utf-8", "replace")},
        )
        xfce_process = read_process_identity(
            xfce_record["main_pid"], xfce_unit
        )
        xfce_record["process"] = process_identity_evidence(xfce_process)
        # The external helper may be live before its pasted proof can be
        # parsed. Mark that uncertainty before reading so malformed framing
        # cannot fall through to an ordinary finalized blocker.
        transport_attempt_pending = True
        transport_start = validate_transport_start(
            canonical_stdin_record(
                (
                    "Provide the canonical one-line external SSH transport "
                    f"start proof for nonce {run_nonce}."
                ),
                "external transport start proof",
            ),
            nonce=run_nonce,
            remote_port=options.rfb_port,
        )
        evidence.write_json(
            "external-transport-start.v1.json", transport_start
        )
        viewer_ready = operator_confirmation(
            (
                f"Presenter ready for nonce {run_nonce} on loopback RFB port "
                f"{options.rfb_port}. The external transport start is now "
                f"durably admitted; connect its viewer, then enter "
                f"READY {run_nonce} YES"
            ),
            f"READY {run_nonce} YES",
        )
        proc_devices, dev_entries, dev_input_present = (
            capture_kernel_input_inventory()
        )
        xi2_inventory = xi2_device_inventory(
            options.display,
            xauthority,
            Path(presenter_tools["lib_x11"]["path"]),
            Path(presenter_tools["lib_xi"]["path"]),
        )
        input_evidence = input_inventory(
            xinput_available=False,
            xinput_list=None,
            proc_bus_input_devices=proc_devices,
            dev_input_entries=dev_entries,
            dev_input_inventory_complete=dev_input_present,
            xi2_source_device=None,
            xi2_devices_complete=True,
        )
        input_evidence["dev_input_present"] = dev_input_present
        input_evidence["xi2"] = xi2_inventory
        evidence.write_json("input-inventory.v1.json", input_evidence)
        title = f"Expose · Exact Developer Pixel Proof · {run_nonce}"
        session_b_unit = transaction_unit(transaction, "session-b")
        session_b_control = options.workspace / "boundary-session-b"
        session_b_command = [
            controller["python"]["path"],
            "-I",
            str(SCRIPT_PATH),
            "_session-b-child",
            "--binary",
            str(binary),
            "--display",
            options.display,
            "--home",
            str(options.workspace),
            "--run-nonce",
            run_nonce,
            "--xdpyinfo",
            presenter_tools["xdpyinfo"]["path"],
            "--xauthority",
            str(xauthority),
            "--wrong-xauthority",
            str(wrong_xauthority),
        ]
        pool = concurrent.futures.ThreadPoolExecutor(max_workers=1)
        session_future = pool.submit(
            unit_executor.execute,
            unit=session_b_unit,
            command=session_b_command,
            environment={
                "DISPLAY": options.display,
                "HOME": str(options.workspace),
                "LANG": "C",
                "LC_ALL": "C",
                "PATH": "",
                "TZ": "UTC",
                "XAUTHORITY": str(xauthority),
            },
            cwd=options.workspace,
            user=BUILD_USER,
            control_root=session_b_control,
            timeout=3600,
        )
        try:
            initial_checkpoint = wait_for_window_checkpoint(
                session_b_control / "unit.stdout",
                checkpoint="initial-count-0-visible",
                future=session_future,
            )
            initial_live_lines = parse_live_json_lines(
                read_regular(
                    session_b_control / "unit.stdout",
                    MAX_OUTPUT_BYTES,
                    "live Session B stdout",
                ),
                "live Session B",
            )
            initial_authority_proofs = [
                value
                for value in initial_live_lines
                if value.get("format")
                == "expose-developer-xauthority-proof-v1"
            ]
            require(
                len(initial_authority_proofs) == 1,
                "XAUTHORITY_PROOF_INVALID",
                "x11-preflight",
                {"proof_count": 1},
                {"proof_count": len(initial_authority_proofs)},
            )
            authority_proof_initial = validate_xauthority_proof(
                initial_authority_proofs[0]
            )
            validate_window_checkpoint(
                initial_checkpoint,
                checkpoint="initial-count-0-visible",
                run_nonce=run_nonce,
                title=title,
                binary=binary_identity,
                unit=session_b_unit,
            )
            evidence.write_json(
                "session-b-initial-checkpoint.v1.json",
                initial_checkpoint,
            )
            window_id, geometry, window_pid = locate_exact_window(
                presenter_executor,
                xdotool=Path(presenter_tools["xdotool"]["path"]),
                title=title,
                environment=x11_environment,
                cwd=options.workspace,
            )
            require(
                window_pid == initial_checkpoint["host_process"]["pid"],
                "X11_WINDOW_PROCESS_MISMATCH",
                "attended-session",
                {"pid": initial_checkpoint["host_process"]["pid"]},
                {"pid": window_pid},
            )
            window_process_started_at = process_start_utc(
                window_pid,
                initial_checkpoint["host_process"]["proc_start_ticks"],
            )
            initial_capture_path = root_control / "initial-window.png"
            initial_capture = capture_window_by_id(
                presenter_executor,
                scrot=Path(presenter_tools["scrot"]["path"]),
                scrot_identity=presenter_tools["scrot"],
                window_id=window_id,
                output=initial_capture_path,
                environment=x11_environment,
                cwd=options.workspace,
            )
            initial_capture.update(
                {
                    "frame_sha256": initial_checkpoint["frame_sha256"],
                    "projection_sha256": sha256_bytes(
                        canonical_bytes(initial_checkpoint["projection"])
                    ),
                    "window_id": window_id,
                }
            )
            evidence.write_bytes(
                "initial-window.png",
                read_regular(initial_capture_path, MAX_OUTPUT_BYTES, "initial capture"),
            )
            initial_checkpoint_id = sha256_bytes(
                canonical_bytes(initial_checkpoint)
            )
            initial_operator = operator_confirmation(
                (
                    f"Nonce {run_nonce}; checkpoint {initial_checkpoint_id}. "
                    "Confirm readable Count: 0 and Increment by entering "
                    f"INITIAL {run_nonce} YES"
                ),
                f"INITIAL {run_nonce} YES",
            )
            print(
                "Now use the physical/native pointer in the shared Ubuntu "
                "desktop to click Increment once. Do not use xdotool.",
                flush=True,
            )
            update_checkpoint = wait_for_window_checkpoint(
                session_b_control / "unit.stdout",
                checkpoint="updated-count-1-visible",
                future=session_future,
            )
            validate_window_checkpoint(
                update_checkpoint,
                checkpoint="updated-count-1-visible",
                run_nonce=run_nonce,
                title=title,
                binary=binary_identity,
                unit=session_b_unit,
            )
            evidence.write_json(
                "session-b-updated-checkpoint.v1.json",
                update_checkpoint,
            )
            same_window_id, update_geometry, update_window_pid = locate_exact_window(
                presenter_executor,
                xdotool=Path(presenter_tools["xdotool"]["path"]),
                title=title,
                environment=x11_environment,
                cwd=options.workspace,
            )
            require(
                same_window_id == window_id and update_window_pid == window_pid,
                "X11_WINDOW_ID_CHANGED",
                "attended-session",
                {"window_id": window_id},
                {"window_id": same_window_id, "pid": update_window_pid},
            )
            update_capture_path = root_control / "updated-window.png"
            update_capture = capture_window_by_id(
                presenter_executor,
                scrot=Path(presenter_tools["scrot"]["path"]),
                scrot_identity=presenter_tools["scrot"],
                window_id=window_id,
                output=update_capture_path,
                environment=x11_environment,
                cwd=options.workspace,
            )
            update_capture.update(
                {
                    "frame_sha256": update_checkpoint["frame_sha256"],
                    "projection_sha256": sha256_bytes(
                        canonical_bytes(update_checkpoint["projection"])
                    ),
                    "window_id": window_id,
                }
            )
            require(
                update_capture["sha256"] != initial_capture["sha256"],
                "WINDOW_CAPTURE_DID_NOT_CHANGE",
                "attended-session",
                {"different_content_hashes": True},
                {
                    "initial": initial_capture["sha256"],
                    "update": update_capture["sha256"],
                },
            )
            evidence.write_bytes(
                "updated-window.png",
                read_regular(update_capture_path, MAX_OUTPUT_BYTES, "updated capture"),
            )
            update_checkpoint_id = sha256_bytes(
                canonical_bytes(update_checkpoint)
            )
            update_operator = operator_confirmation(
                (
                    f"Nonce {run_nonce}; checkpoint {update_checkpoint_id}. "
                    "Confirm readable Count: 1 and the reported authenticated "
                    f"update by entering UPDATE {run_nonce} YES"
                ),
                f"UPDATE {run_nonce} YES",
            )
            print(
                "Press Escape or close the Exact proof window now.",
                flush=True,
            )
            session_b = session_future.result(timeout=600)
        except BaseException as interaction_error:
            presenter_executor.run(
                [controller["systemctl"]["path"], "stop", session_b_unit],
                environment={"LANG": "C", "LC_ALL": "C", "PATH": ""},
                cwd=options.workspace,
                timeout=30,
            )
            # @ref LLP 0150#required-producer-parity-and-adversarial-fixtures —
            # a retained partial checkpoint has no stand-alone observation
            # authority; harvest the exact stopped unit result and teardown so
            # terminal validation can bind the partial bytes fail-closed.
            failed_session_b = session_future.result(timeout=600)
            evidence.write_json(
                "session-b-process.v2.json",
                boundary_result_evidence(failed_session_b),
            )
            # @ref LLP 0151#routine-successor-transaction-binding — once an
            # interaction failure has yielded a stopped boundary result, use
            # one unambiguous causal role. The nested cause may itself contain
            # tool exit pairs (for example the wrong-Xauthority proof), which
            # are not the Session B process outcome.
            fail(
                "SESSION_B_INTERACTION_FAILED",
                "attended-session",
                {"interaction": "completed"},
                {
                    "cause": normalize_failure(interaction_error),
                    "exit": failed_session_b.returncode,
                    "stderr_sha256": sha256_bytes(
                        failed_session_b.stderr
                    ),
                },
            )
        finally:
            pool.shutdown(wait=True, cancel_futures=True)
        evidence.write_json(
            "session-b-process.v2.json", boundary_result_evidence(session_b)
        )
        require(
            session_b.returncode == 0,
            "SESSION_B_FAILED",
            "attended-session",
            {"exit": 0},
            {
                "exit": session_b.returncode,
                "stderr_sha256": sha256_bytes(session_b.stderr),
            },
        )
        try:
            live_lines = parse_live_json_lines(
                session_b.stdout, "Session B"
            )
        except RunnerError as report_error:
            fail(
                "SESSION_B_REPORT_INVALID",
                "attended-session",
                {"one_canonical_terminal_report": True},
                {"cause": normalize_failure(report_error)},
            )
        reports = [
            value for value in live_lines if value.get("format") == FORMAT_RECEIPT
        ]
        require(
            len(reports) == 1,
            "SESSION_B_REPORT_INVALID",
            "attended-session",
            {"terminal_reports": 1},
            {"terminal_reports": len(reports)},
        )
        try:
            session_b_report = validate_session_b(
                canonical_bytes(reports[0]),
                binary_identity,
                session_b_unit,
                run_nonce,
            )
        except RunnerError as report_error:
            fail(
                "SESSION_B_REPORT_INVALID",
                "attended-session",
                {"fixed_session_b_report": True},
                {"cause": normalize_failure(report_error)},
            )
        evidence.write_json(
            "session-b-terminal.v1.json", session_b_report
        )
        session_b_join = validate_session_b_checkpoint_join(
            initial_checkpoint,
            update_checkpoint,
            session_b_report,
        )
        evidence.write_json(
            "session-b-checkpoint-authority.v1.json",
            checkpoint_authority_record(
                initial_checkpoint,
                update_checkpoint,
                expected_expose_commit=options.expected_expose_commit,
                run_nonce=run_nonce,
                unit=session_b_unit,
            ),
        )
        evidence.write_json(
            "session-b-checkpoint-join.v1.json", session_b_join
        )
        closed_operator = operator_confirmation(
            (
                f"Nonce {run_nonce}. Confirm the Exact proof window closed by "
                f"entering CLOSED {run_nonce} YES"
            ),
            f"CLOSED {run_nonce} YES",
            failure_code="SESSION_B_CLOSED_ATTESTATION_REJECTED",
        )
        authority_proofs = [
            value
            for value in live_lines
            if value.get("format") == "expose-developer-xauthority-proof-v1"
        ]
        require(
            len(authority_proofs) == 1,
            "XAUTHORITY_PROOF_INVALID",
            "x11-preflight",
            {"proof_count": 1},
            {"proof_count": len(authority_proofs)},
        )
        authority_proof_value = authority_proofs[0]
        require(
            validate_xauthority_proof(authority_proof_value)
            == authority_proof_initial,
            "XAUTHORITY_PROOF_CHANGED",
            "x11-preflight",
            {"same_proof": True},
            {"same_proof": False},
        )
        evidence.write_json("xauthority-proof.v1.json", authority_proof_value)
        operator_evidence = {
            "closed": True,
            "closed_response": closed_operator,
            "native_pointer": True,
            "nonce": run_nonce,
            "observed_initial": True,
            "observed_update": True,
            "initial_response": initial_operator,
            "update_response": update_operator,
            "viewer_ready_response": viewer_ready,
            "viewer_transport_scope": "externally tracked SSH tunnel/viewer",
        }
        evidence.write_json("operator-attestation.v1.json", operator_evidence)
        evidence.write_json(
            "window-captures.v1.json",
            {"initial": initial_capture, "updated": update_capture},
        )
        searched_after = presenter_executor.run(
            [
                presenter_tools["xdotool"]["path"],
                "search",
                "--onlyvisible",
                "--name",
                f"^{re.escape(title)}$",
            ],
            environment=x11_environment,
            cwd=options.workspace,
            timeout=30,
        )
        require(
            searched_after.returncode != 0 and searched_after.stdout == b"",
            "X11_WINDOW_SURVIVED",
            "teardown",
            {"window_gone_before_presenter_stop": True},
            {
                "exit": searched_after.returncode,
                "stdout": searched_after.stdout.decode("ascii", "replace"),
            },
        )
        teardown_units: list[dict[str, Any]] = []
        for unit in reversed(live_presenter_units):
            teardown_units.append(
                stop_presenter_unit(
                    presenter_executor,
                    systemctl=Path(controller["systemctl"]["path"]),
                    unit=unit,
                    cwd=options.workspace,
                )
            )
        live_presenter_units.clear()
        session_unit_teardown = session_b.unit_properties.get("teardown")
        session_a_unit_teardown = session_a.unit_properties.get("teardown")
        require(
            isinstance(session_unit_teardown, dict)
            and isinstance(session_a_unit_teardown, dict),
            "SESSION_UNIT_TEARDOWN_INVALID",
            "teardown",
            {"session_a_and_b": True},
            {
                "session_a": session_a_unit_teardown,
                "session_b": session_unit_teardown,
            },
        )
        validate_offline_unit_teardown_record(
            session_a_unit_teardown, unit=session_a.unit
        )
        validate_offline_unit_teardown_record(
            session_unit_teardown, unit=session_b.unit
        )
        process_observations = [
            *session_a_process_observations,
            *(
                {
                    "role": role,
                    "session": "session-b",
                    **attest_process_record_gone(
                        session_b_report["session"][f"{role}_process"]
                    ),
                }
                for role in ("host", "worker")
            ),
        ]
        validate_terminal_process_teardown_records(
            process_observations,
            session_a=session_a_report["session"],
            session_b=session_b_report["session"],
        )
        unit_observations = [
            {
                "status": "PASS",
                "teardown": session_a_unit_teardown,
                "unit": session_a.unit,
            },
            {
                "status": "PASS",
                "teardown": session_unit_teardown,
                "unit": session_b.unit,
            },
            *teardown_units,
        ]
        expected_presenter_units = {xvnc_unit, xfce_unit}
        require(
            len(teardown_units) == 2
            and {item.get("unit") for item in teardown_units}
            == expected_presenter_units
            and len(unit_observations) == 4
            and {item.get("unit") for item in unit_observations}
            == {
                session_a.unit,
                session_b.unit,
                *expected_presenter_units,
            },
            "TEARDOWN_UNIT_SET_INVALID",
            "teardown",
            {
                "offline_units": [session_a.unit, session_b.unit],
                "presenter_units": sorted(expected_presenter_units),
            },
            {
                "units": [
                    item.get("unit") for item in unit_observations
                ]
            },
        )
        for item in teardown_units:
            validate_presenter_unit_teardown_record(
                item, unit=item["unit"]
            )
        require(
            not display_socket.exists(),
            "DISPLAY_SOCKET_SURVIVED",
            "teardown",
            {"socket_gone": True},
            {"socket": str(display_socket)},
        )
        require(
            port_listener_inventory(options.rfb_port) == []
            and x11_unix_socket_inventory(options.display) == [],
            "PRESENTER_LISTENER_SURVIVED",
            "teardown",
            {"tcp_tcp6_and_unix_listeners": []},
            {
                "rfb": port_listener_inventory(options.rfb_port),
                "x11": x11_unix_socket_inventory(options.display),
            },
        )
        listener_gone = False
        try:
            with socket.create_connection(("127.0.0.1", options.rfb_port), timeout=1):
                listener_gone = False
        except OSError:
            listener_gone = True
        require(
            listener_gone,
            "VNC_LISTENER_SURVIVED",
            "teardown",
            {"listener_gone": True},
            {"listener_gone": False},
        )
        transport_close = validate_transport_close(
            canonical_stdin_record(
                (
                    "Target-stop and reap the exact external SSH tunnel, prove "
                    "its local tcp/tcp6 listener absent, then provide the "
                    f"canonical one-line close proof for nonce {run_nonce}."
                ),
                "external transport close proof",
            ),
            start=transport_start,
        )
        evidence.write_json(
            "external-transport-close.v1.json", transport_close
        )
        transport_attempt_pending = False
        teardown_evidence = {
            "display_socket_gone": True,
            "listener_gone": True,
            "status": "PASS",
            "surviving_processes": process_observations,
            "surviving_units": unit_observations,
            "units": teardown_units,
            "x11_window_gone": True,
        }
        evidence.write_json(
            "presenter-tool-reattest.v1.json",
            reattest_tool_identities(presenter_tools),
        )
        assert generated_native_attestation is not None
        assert presenter_native_payload is not None
        assert native_strong_baseline is not None
        assert presenter_path_prestate is not None
        assert presenter_path_delta_value is not None
        (
            post_session_b_immutable,
            post_session_b_native,
        ) = reattest_immutable_union_after_presenter(
            options,
            archive_declared_paths=presenter_declared_paths,
            audit_paths=presenter_audit_paths,
            path_prestate=presenter_path_prestate,
            path_delta=presenter_path_delta_value,
            presenter_entries=presenter_entries,
            presenter_identities=presenter_identities,
            payload_authority=presenter_native_payload,
            generated_attestation=generated_native_attestation,
            baseline_strong_scan=native_strong_baseline,
        )
        require(
            native_presenter_superset_stable_projection(
                post_session_b_native
            )
            == native_presenter_superset_stable_projection(
                post_mutation_native
            ),
            "NATIVE_PRESENTER_STATE_CHANGED_DURING_SESSION_B",
            "native-closure-verification",
            {"same_post_presenter_state": True},
            {"same_post_presenter_state": False},
        )
        evidence.write_json(
            "native-postpresenter-superset-after-session-b.v1.json",
            post_session_b_native,
        )
        evidence.write_json(
            "reattest-after-session-b.v1.json",
            post_session_b_immutable,
        )
        assert root_control is not None and root_control_before is not None
        presenter_unseal = unseal_presenter_paths(presenter_seals)
        presenter_unseal_completed = True
        presenter_seals.clear()
        evidence.write_json(
            "presenter-immutable-unseal.v2.json",
            presenter_unseal,
        )
        presenter_unseal_recorded = True
        root_cleanup = remove_root_control(
            root_control, root_control_before
        )
        evidence.write_json(
            "root-control-cleanup.v1.json", root_cleanup
        )
        teardown_evidence["root_control_removed"] = True
        mutable_cleanup = cleanup_mutable_roots(mutable_identities)
        mutable_identities = ()
        evidence.write_json(
            "mutable-root-cleanup.v1.json", mutable_cleanup
        )
        teardown_evidence["mutable_roots_removed"] = True
        evidence.write_json("teardown.v1.json", teardown_evidence)
        receipt = base_receipt(
            "Developer pixel round trip",
            expected_expose_commit=options.expected_expose_commit,
        )
        receipt.update(
            {
                "artifacts": {"sha256sums_finalized": True},
                "authority": authority_identity(
                    options.expected_expose_commit
                ),
                "binary": binary_identity,
                "input_inventory": input_evidence,
                "native_input_disposition": {
                    "exact_v5_physical_last_phase": "session-a",
                    "new_native_build_inputs_admitted": False,
                    "post_presenter_state": (
                        "unchanged-v5-plus-attributed-presenter-state"
                    ),
                },
                "external_transport": {
                    "close": transport_close,
                    "start": transport_start,
                    "status": "PASS",
                },
                "offline_boundary": {
                    "session_a": boundary_receipt_v1_projection(
                        session_a.boundary
                    ),
                    "session_b": boundary_receipt_v1_projection(
                        session_b.boundary
                    ),
                    "verified": True,
                },
                "operator_attestation": operator_evidence,
                "presenter": presenter_evidence,
                "session_a": {
                    "report": session_a_report,
                    "report_sha256": sha256_bytes(
                        canonical_bytes(session_a_report)
                    ),
                    "status": "PASS",
                },
                "session_b": {
                    "report": session_b_report,
                    "report_sha256": sha256_bytes(
                        canonical_bytes(session_b_report)
                    ),
                    "status": "PASS",
                },
                "teardown": teardown_evidence,
                "x11": {
                    **x11_preflight,
                    "geometry": geometry,
                    "rfb_port": options.rfb_port,
                    "title": title,
                    "window_id": window_id,
                    "window_pid": window_pid,
                    "window_process_started_at": window_process_started_at,
                    "xfce": xfce_record,
                    "xvnc": xvnc_record,
                },
            }
        )
        evidence.finalize(receipt)
        print(canonical_bytes(receipt).decode(), end="")
        return 0
    except BaseException as exc:
        # @ref LLP 0147#timebox-and-outcomes — after the evidence root exists,
        # named failures retain expected/observed data and finalize a blocker.
        cleanup_failures: list[dict[str, Any]] = []
        if (
            isinstance(exc, RunnerError)
            and exc.code
            == "MUTABLE_ROOT_MATERIALIZATION_CLEANUP_UNPROVEN"
        ):
            cleanup_failures.append(
                {"mutable_root_cleanup_unproven": True}
            )
        if apt_mutation_started:
            assert evidence is not None
            assert presenter_path_prestate is not None
            if not apt_postmutation_collection_attempted:
                (
                    apt_postmutation_failures,
                    _,
                ) = collect_presenter_apt_postmutation_evidence(
                    evidence=evidence,
                    entries=presenter_entries,
                    staged_root=staged_presenter_root,
                    prepared_stage=staged_presenter,
                    policy=apt_policy,
                    prepared_policy=apt_policy_evidence,
                    prepared_cache=presenter_apt_cache,
                    presenter_seals=presenter_seals,
                )
                apt_postmutation_collection_attempted = True
                post_mutation_secondary_failures.extend(
                    apt_postmutation_failures
                )
            if not dpkg_collection_attempted:
                try:
                    dpkg_collection = collect_dpkg_postmutation_evidence(
                        evidence=evidence,
                        unit_executor=unit_executor,
                        transaction=transaction,
                        controller_paths=presenter_controller_paths,
                        package_environment=package_environment,
                        workspace=options.workspace,
                    )
                except BaseException as collector_error:
                    dpkg_collection = DpkgPostMutationCollection(
                        poststate_result=None,
                        after_state=None,
                        audit_result=None,
                        poststate_complete=False,
                        audit_complete=False,
                        failures=(
                            {
                                "collector": "dpkg-collector-orchestrator",
                                "failure": normalize_failure(
                                    collector_error
                                ),
                            },
                        ),
                    )
                dpkg_collection_attempted = True
            assert dpkg_collection is not None
            if mutation_failure_evidence_recorded:
                mutation_evidence_failures = (
                    recorded_mutation_evidence_failures
                )
            else:
                (
                    presenter_path_delta_recorded,
                    post_mutation_reattest_recorded,
                    mutation_evidence_failures,
                ) = collect_presenter_mutation_failure_evidence(
                    evidence=evidence,
                    options=options,
                    original_error=exc,
                    declared_paths=presenter_audit_paths,
                    path_prestate=presenter_path_prestate,
                    path_delta_recorded=presenter_path_delta_recorded,
                    immutable_reattest_recorded=
                        post_mutation_reattest_recorded,
                    dpkg_poststate_complete=
                        dpkg_collection.poststate_complete,
                    dpkg_audit_complete=dpkg_collection.audit_complete,
                    mandated_collector_failures=(
                        *post_mutation_secondary_failures,
                        *dpkg_collection.failures,
                    ),
                )
            cleanup_failures.extend(mutation_evidence_failures)
        for unit in reversed(live_presenter_units):
            try:
                stop_presenter_unit(
                    presenter_executor,
                    systemctl=Path(controller["systemctl"]["path"]),
                    unit=unit,
                    cwd=options.workspace,
                )
            except BaseException as cleanup_error:
                cleanup_failures.append(
                    {
                        "error": repr(cleanup_error)[:MAX_ERROR_BYTES],
                        "unit": unit,
                    }
                )
        if presenter_seals:
            try:
                presenter_unseal = unseal_presenter_paths(
                    presenter_seals
                )
                presenter_unseal_completed = True
                presenter_seals.clear()
                if evidence is not None:
                    evidence.write_json(
                        "presenter-immutable-unseal.v2.json",
                        presenter_unseal,
                    )
                    presenter_unseal_recorded = True
            except BaseException as cleanup_error:
                cleanup_failures.append(
                    {
                        "error": repr(cleanup_error)[:MAX_ERROR_BYTES],
                        "presenter_unseal_required": True,
                    }
                )
        if (
            presenter_seals_created != presenter_seal_artifacts_recorded
            or (
                presenter_seals_created > 0
                and (
                    not presenter_unseal_completed
                    or not presenter_unseal_recorded
                )
            )
        ):
            cleanup_failures.append(
                {
                    "presenter_immutable_evidence_complete": False,
                    "seal_artifacts_recorded":
                        presenter_seal_artifacts_recorded,
                    "seals_created": presenter_seals_created,
                    "unseal_completed": presenter_unseal_completed,
                    "unseal_recorded": presenter_unseal_recorded,
                }
            )
        root_cleanup: dict[str, Any] | None = None
        if (
            root_control is not None
            and root_control_before is not None
            and (root_control.exists() or root_control.is_symlink())
        ):
            try:
                root_cleanup = remove_root_control(
                    root_control, root_control_before
                )
                if evidence is not None:
                    evidence.write_json(
                        "root-control-cleanup.v1.json",
                        root_cleanup,
                    )
            except BaseException as cleanup_error:
                cleanup_failures.append(
                    {
                        "error": repr(cleanup_error)[:MAX_ERROR_BYTES],
                        "path": str(root_control),
                    }
                )
        if mutable_identities:
            try:
                mutable_cleanup = cleanup_mutable_roots(
                    mutable_identities
                )
                mutable_identities = ()
                if evidence is not None:
                    evidence.write_json(
                        "mutable-root-cleanup.v1.json",
                        mutable_cleanup,
                    )
            except BaseException as cleanup_error:
                cleanup_failures.append(
                    {
                        "error": repr(cleanup_error)[:MAX_ERROR_BYTES],
                        "mutable_root_cleanup_required": True,
                    }
                )
        if transport_start is not None and transport_close is None:
            try:
                transport_close = validate_transport_close(
                    canonical_stdin_record(
                        (
                            "The remote transaction failed after external "
                            "transport start. Target-stop/reap the exact SSH "
                            "tunnel and provide its canonical close proof now."
                        ),
                        "external transport failure-path close proof",
                    ),
                    start=transport_start,
                )
                if evidence is not None:
                    evidence.write_json(
                        "external-transport-close.v1.json",
                        transport_close,
                    )
                transport_attempt_pending = False
            except BaseException as cleanup_error:
                cleanup_failures.append(
                    {
                        "error": repr(cleanup_error)[:MAX_ERROR_BYTES],
                        "transport_close_required": True,
                    }
                )
        try:
            require_transport_attempt_resolved(
                pending=transport_attempt_pending,
                start=transport_start,
                close=transport_close,
            )
        except BaseException as cleanup_error:
            cleanup_failures.append(
                {
                    "error": repr(cleanup_error)[:MAX_ERROR_BYTES],
                    "failure": normalize_failure(cleanup_error),
                    "transport_close_required": True,
                }
            )
        # @ref LLP 0151#routine-successor-transaction-binding — the primary
        # failure is immutable once post-mutation collection starts. Cleanup
        # evidence is independent; rewriting ``exc.observed`` here would break
        # its exact join to presenter-dirty-host-state.v1.json.
        # @ref LLP 0147#timebox-and-outcomes — an admitted transport start or presenter
        # process without joined teardown proof leaves only an explicitly
        # unfinalized emergency record.  It must not mint a blocker receipt,
        # completion marker, or SHA256SUMS.
        status, record = finalize_execute_run_failure(
            evidence=evidence,
            evidence_path=options.evidence,
            error=exc,
            expected_expose_commit=options.expected_expose_commit,
            cleanup_failures=cleanup_failures,
        )
        stream = sys.stdout if status == 3 else sys.stderr
        print(canonical_bytes(record).decode(), end="", file=stream)
        return status


def parser() -> argparse.ArgumentParser:
    root = argparse.ArgumentParser(description=__doc__)
    commands = root.add_subparsers(dest="command", required=True)

    def common(command: argparse.ArgumentParser) -> None:
        command.add_argument("--expose-root", type=Path, required=True)
        command.add_argument("--exact-root", type=Path, required=True)
        command.add_argument("--cargo-cas-root", type=Path, required=True)
        command.add_argument("--native-cas-root", type=Path, required=True)
        command.add_argument("--workspace", type=Path, required=True)
        command.add_argument("--cargo-home", type=Path, required=True)
        command.add_argument("--target", type=Path, required=True)
        command.add_argument("--evidence", type=Path, required=True)
        command.add_argument("--git", type=Path, required=True)
        command.add_argument("--expected-expose-commit", required=True)

    preflight = commands.add_parser("preflight")
    common(preflight)
    preflight.set_defaults(handler=execute_preflight)

    run = commands.add_parser("run")
    common(run)
    run.add_argument("--python", type=Path, required=True)
    run.add_argument("--systemctl", type=Path, required=True)
    run.add_argument("--systemd-run", type=Path, required=True)
    run.add_argument("--presenter-deb-root", type=Path, required=True)
    run.add_argument("--apt-get", type=Path, required=True)
    run.add_argument("--dpkg", type=Path, required=True)
    run.add_argument("--dpkg-deb", type=Path, required=True)
    run.add_argument("--dpkg-query", type=Path, required=True)
    run.add_argument("--display", required=True)
    run.add_argument("--rfb-port", type=int, required=True)
    run.add_argument("--vncpasswd", type=Path, required=True)
    run.add_argument("--xvnc", type=Path, required=True)
    run.add_argument("--startxfce4", type=Path, required=True)
    run.add_argument("--xauth", type=Path, required=True)
    run.add_argument("--xdpyinfo", type=Path, required=True)
    run.add_argument("--xprop", type=Path, required=True)
    run.add_argument("--xdotool", type=Path, required=True)
    run.add_argument("--scrot", type=Path, required=True)
    run.add_argument("--lib-x11", type=Path, required=True)
    run.add_argument("--lib-xi", type=Path, required=True)
    run.set_defaults(handler=execute_run)

    boundary_child = commands.add_parser("_boundary-child")
    boundary_child.add_argument("--control-root", type=Path, required=True)
    boundary_child.set_defaults(handler=execute_boundary_child)

    build_user_probe = commands.add_parser("_build-user-probe")
    build_user_probe.add_argument("--expose-root", type=Path, required=True)
    build_user_probe.add_argument("--exact-root", type=Path, required=True)
    build_user_probe.add_argument("--cargo-cas-root", type=Path, required=True)
    build_user_probe.add_argument("--native-cas-root", type=Path, required=True)
    build_user_probe.add_argument("--git", type=Path, required=True)
    build_user_probe.add_argument("--expected-expose-commit", required=True)
    build_user_probe.set_defaults(handler=execute_build_user_probe)

    presenter_control = commands.add_parser("_presenter-control-probe")
    presenter_control.add_argument("--expose-root", type=Path, required=True)
    presenter_control.add_argument("--staged-root", type=Path, required=True)
    presenter_control.add_argument("--dpkg-deb", type=Path, required=True)
    presenter_control.set_defaults(handler=execute_presenter_control_probe)

    session_b_child = commands.add_parser("_session-b-child")
    session_b_child.add_argument("--binary", type=Path, required=True)
    session_b_child.add_argument("--display", required=True)
    session_b_child.add_argument("--home", type=Path, required=True)
    session_b_child.add_argument("--run-nonce", required=True)
    session_b_child.add_argument("--xdpyinfo", type=Path, required=True)
    session_b_child.add_argument("--xauthority", type=Path, required=True)
    session_b_child.add_argument(
        "--wrong-xauthority", type=Path, required=True
    )
    session_b_child.set_defaults(handler=execute_session_b_child)

    tunnel = commands.add_parser("tunnel")
    tunnel.add_argument("--ssh", type=Path, required=True)
    tunnel.add_argument("--lsof", type=Path, required=True)
    tunnel.add_argument("--known-hosts", type=Path, required=True)
    tunnel.add_argument("--local-port", type=int, required=True)
    tunnel.add_argument("--remote-port", type=int, required=True)
    tunnel.add_argument("--nonce", required=True)
    tunnel.set_defaults(handler=execute_tunnel)

    validate = commands.add_parser("validate")
    validate.add_argument("--evidence", type=Path, required=True)
    validate.add_argument("--expose-root", type=Path, required=True)
    validate.add_argument("--exact-root", type=Path, required=True)
    validate.add_argument("--cargo-cas-root", type=Path, required=True)
    validate.add_argument("--native-cas-root", type=Path, required=True)
    validate.add_argument("--git", type=Path, required=True)
    validate.add_argument("--expected-expose-commit", required=True)
    validate.set_defaults(handler=execute_validate)
    return root


def main(arguments: Sequence[str] | None = None) -> int:
    options = parser().parse_args(arguments)
    try:
        return int(options.handler(options))
    except RunnerError as exc:
        value = {
            "code": exc.code,
            "expected": exc.expected,
            "observed": exc.observed,
            "phase": exc.phase,
            "status": "DEVELOPER_PIXEL_PROOF_FAILED",
        }
        print(canonical_bytes(value).decode(), end="", file=sys.stderr)
        return 2
    except BaseException as exc:
        value = {
            "code": "UNEXPECTED_PREFLIGHT_FAILURE",
            "expected": {"named_failure": True},
            "observed": {
                "error": repr(exc)[:MAX_ERROR_BYTES],
                "type": type(exc).__name__,
            },
            "phase": "preflight",
            "status": "DEVELOPER_PIXEL_PROOF_FAILED",
        }
        print(canonical_bytes(value).decode(), end="", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
