#!/usr/bin/env python3
"""Host fixtures for the offline Hermes/Fabric dependency verifier.

@ref LLP 0138#bounded-hermesfabric-gate — the bounded proof must stop
reproducibly at unresolved dependency inputs.
"""

from __future__ import annotations

import importlib.util
import hashlib
import io
import json
import os
import subprocess
import sys
import tarfile
import tempfile
import unittest
import zipfile
from pathlib import Path
from unittest import mock


ROOT = Path(__file__).resolve().parent
TOOL = ROOT / "verify.py"
LOCK = ROOT / "input.lock"

SPEC = importlib.util.spec_from_file_location("hermes_fabric_verify", TOOL)
if SPEC is None or SPEC.loader is None:
    raise RuntimeError("could not load verifier")
VERIFY = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(VERIFY)


class VerifyTests(unittest.TestCase):
    def run_tool(self, *arguments: str, cmake_version: str = "") -> subprocess.CompletedProcess:
        environment = os.environ.copy()
        if cmake_version:
            environment["CMAKE_VERSION"] = cmake_version
        else:
            environment.pop("CMAKE_VERSION", None)
        return subprocess.run(
            [sys.executable, str(TOOL)] + list(arguments),
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            universal_newlines=True,
            check=False,
            env=environment,
        )

    def rewrite_lock(self, root: Path, old: str, new: str) -> Path:
        text = LOCK.read_text(encoding="ascii")
        self.assertIn(old, text)
        output = root / "input.lock"
        output.write_text(text.replace(old, new), encoding="ascii")
        return output

    def test_static_lock_passes_offline(self) -> None:
        result = self.run_tool("--phase", "static")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("hermes_fabric_gate_verifier=PASS\n", result.stdout)
        self.assertIn("phase=static\n", result.stdout)
        self.assertIn("react_native_source=not-provided\n", result.stdout)
        self.assertEqual(result.stderr, "")

    def test_build_ready_names_every_unset_blocker(self) -> None:
        result = self.run_tool("--phase", "build-ready")
        self.assertEqual(result.returncode, 2)
        self.assertEqual(
            [
                line
                for line in result.stdout.splitlines()
                if line.startswith("error=")
            ],
            [
                "error=build-ready blocker: derived_build_image_digest=UNSET",
                "error=build-ready blocker: derived_toolchain_probe_sha256=UNSET",
                "error=build-ready blocker: gradle_verification_metadata_sha256=UNSET",
                "error=build-ready blocker: native_tarball_manifest_sha256=UNSET",
            ],
        )
        self.assertEqual(result.stderr, "")

    def test_unreviewed_dynamic_digest_strings_are_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            lock = Path(temporary) / "input.lock"
            text = LOCK.read_text(encoding="ascii")
            text = text.replace(
                "derived_build_image_digest=UNSET",
                "derived_build_image_digest=sha256:" + ("a" * 64),
            )
            text = text.replace(
                "derived_toolchain_probe_sha256=UNSET",
                "derived_toolchain_probe_sha256=" + ("d" * 64),
            )
            text = text.replace(
                "gradle_verification_metadata_sha256=UNSET",
                "gradle_verification_metadata_sha256=" + ("b" * 64),
            )
            text = text.replace(
                "native_tarball_manifest_sha256=UNSET",
                "native_tarball_manifest_sha256=" + ("c" * 64),
            )
            lock.write_text(text, encoding="ascii")
            result = self.run_tool(
                "--lock", str(lock), "--phase", "build-ready"
            )
        self.assertEqual(result.returncode, 2)
        self.assertIn(
            "input lock: derived_build_image_digest differs from reviewed dynamic pin",
            result.stdout,
        )

    def test_resolved_pins_still_hit_the_unimplemented_activation_fence(self) -> None:
        values = dict(VERIFY.parse_lock(LOCK))
        values["derived_build_image_digest"] = "sha256:" + ("a" * 64)
        values["derived_toolchain_probe_sha256"] = "b" * 64
        values["gradle_verification_metadata_sha256"] = "c" * 64
        values["native_tarball_manifest_sha256"] = "d" * 64
        supplied = Path("/reviewed-but-not-yet-activated")
        with self.assertRaises(VERIFY.VerificationError) as caught:
            VERIFY.require_build_ready(
                values,
                supplied,
                supplied,
                supplied,
                supplied,
                supplied,
                supplied,
                supplied,
                supplied,
                supplied,
                supplied,
                supplied,
            )
        self.assertIn(
            "image-executed probe, source-derived dependency allowlists",
            str(caught.exception),
        )

    def test_fixed_pin_cannot_be_rewritten(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            lock = self.rewrite_lock(
                Path(temporary),
                "react_native_commit=a632f9efe24bac8b3a113c78469948f55bde0f5d",
                "react_native_commit=" + ("0" * 40),
            )
            result = self.run_tool("--lock", str(lock))
        self.assertEqual(result.returncode, 2)
        self.assertIn("react_native_commit mismatch", result.stdout)

    def test_duplicate_key_is_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            lock = Path(temporary) / "input.lock"
            lock.write_bytes(
                LOCK.read_bytes() + b"react_native_tag=v0.86.0\n"
            )
            result = self.run_tool("--lock", str(lock))
        self.assertEqual(result.returncode, 2)
        self.assertIn("duplicate key react_native_tag", result.stdout)

    def test_malformed_resolved_blocker_is_rejected_in_static_phase(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            lock = self.rewrite_lock(
                Path(temporary),
                "derived_build_image_digest=UNSET",
                "derived_build_image_digest=sha256:not-a-digest",
            )
            result = self.run_tool("--lock", str(lock), "--phase", "static")
        self.assertEqual(result.returncode, 2)
        self.assertIn(
            "derived_build_image_digest must be UNSET or sha256:<64 lowercase hex>",
            result.stdout,
        )

    def test_cmake_override_must_match_pin(self) -> None:
        result = self.run_tool("--phase", "static", cmake_version="3.29.0")
        self.assertEqual(result.returncode, 2)
        self.assertIn(
            "CMAKE_VERSION mismatch: expected '3.30.5', observed '3.29.0'",
            result.stdout,
        )

    def test_optional_missing_source_is_rejected(self) -> None:
        result = self.run_tool(
            "--phase", "static", "--react-native-source", "/missing/rn-source"
        )
        self.assertEqual(result.returncode, 2)
        self.assertIn("source checkout: missing directory", result.stdout)

    def test_static_phase_rejects_unverified_build_artifact_options(self) -> None:
        result = self.run_tool(
            "--phase",
            "static",
            "--base-image-index",
            "/missing/registry-index.json",
            "--derived-toolchain-probe",
            "/missing/toolchain-probe.json",
        )
        self.assertEqual(result.returncode, 2)
        self.assertIn(
            "static phase: build-only option --base-image-index is forbidden",
            result.stdout,
        )
        self.assertIn(
            "static phase: build-only option --derived-toolchain-probe is forbidden",
            result.stdout,
        )
        self.assertNotIn("base_image_index=verified", result.stdout)

    def write_fake_react_native_source(self, root: Path) -> None:
        files = {
            "yarn.lock": "fixture\n",
            "gradle/wrapper/gradle-wrapper.properties": "fixture\n",
            "package.json": json.dumps({"packageManager": "yarn@1.22.22"}),
            "packages/react-native/package.json": json.dumps(
                {
                    "version": "0.86.0",
                    "dependencies": {"hermes-compiler": "250829098.0.14"},
                    "peerDependencies": {"react": "^19.2.3"},
                }
            ),
            "packages/react-native/sdks/.hermesv1version": (
                "hermes-v250829098.0.14"
            ),
            "gradle.properties": "hermesV1Enabled=true\n",
            "packages/react-native/gradle/libs.versions.toml": "\n".join(
                (
                    'targetSdk = "36"',
                    'compileSdk = "36"',
                    'buildTools = "36.0.0"',
                    'ndkVersion = "27.1.12297006"',
                    'agp = "8.12.0"',
                    "",
                )
            ),
            "private/react-native-fantom/build.gradle.kts": (
                'val cmakeVersion = System.getenv("CMAKE_VERSION") ?: "3.30.5"\n'
            ),
            ".github/actions/setup-node/action.yml": (
                "inputs:\n  node-version:\n    default: '22.14.0'\n"
            ),
        }
        for relative, content in files.items():
            path = root / relative
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(content, encoding="ascii")

    def write_fake_hermes_source(self, root: Path) -> None:
        path = root / "npm" / "hermes-compiler" / "package.json"
        path.parent.mkdir(parents=True)
        path.write_text(
            json.dumps(
                {"name": "hermes-compiler", "version": "250829098.0.14"}
            ),
            encoding="ascii",
        )
        version = root / "include" / "hermes" / "BCGen" / "HBC" / "BytecodeVersion.h"
        version.parent.mkdir(parents=True)
        version.write_text(
            "const static uint32_t BYTECODE_VERSION = 98;\n",
            encoding="ascii",
        )

    def tar_layer(self, name: str, content: bytes) -> bytes:
        output = io.BytesIO()
        with tarfile.open(fileobj=output, mode="w") as archive:
            member = tarfile.TarInfo(name)
            member.size = len(content)
            member.mode = 0o644
            member.mtime = 0
            archive.addfile(member, io.BytesIO(content))
        return output.getvalue()

    def write_oci_layout(
        self,
        root: Path,
        layers: list[bytes],
        labels: dict[str, str],
        forced_manifest_digest: str = "",
    ) -> str:
        blobs = root / "blobs" / "sha256"
        blobs.mkdir(parents=True)
        (root / "oci-layout").write_text(
            '{"imageLayoutVersion":"1.0.0"}',
            encoding="ascii",
        )

        layer_descriptors = []
        diff_ids = []
        for layer in layers:
            layer_digest = hashlib.sha256(layer).hexdigest()
            (blobs / layer_digest).write_bytes(layer)
            layer_descriptors.append(
                {
                    "digest": "sha256:" + layer_digest,
                    "mediaType": "application/vnd.oci.image.layer.v1.tar",
                    "size": len(layer),
                }
            )
            diff_ids.append("sha256:" + layer_digest)

        config = json.dumps(
            {
                "architecture": "amd64",
                "config": {"Labels": labels},
                "os": "linux",
                "rootfs": {"diff_ids": diff_ids, "type": "layers"},
            },
            sort_keys=True,
            separators=(",", ":"),
        ).encode("ascii")
        config_digest = hashlib.sha256(config).hexdigest()
        (blobs / config_digest).write_bytes(config)

        manifest = json.dumps(
            {
                "config": {
                    "digest": "sha256:" + config_digest,
                    "mediaType": "application/vnd.oci.image.config.v1+json",
                    "size": len(config),
                },
                "layers": layer_descriptors,
                "mediaType": "application/vnd.oci.image.manifest.v1+json",
                "schemaVersion": 2,
            },
            sort_keys=True,
            separators=(",", ":"),
        ).encode("ascii")
        actual_manifest_digest = hashlib.sha256(manifest).hexdigest()
        manifest_digest = (
            forced_manifest_digest.removeprefix("sha256:")
            if forced_manifest_digest
            else actual_manifest_digest
        )
        (blobs / manifest_digest).write_bytes(manifest)

        index = {
            "manifests": [
                {
                    "digest": "sha256:" + manifest_digest,
                    "mediaType": "application/vnd.oci.image.manifest.v1+json",
                    "platform": {"architecture": "amd64", "os": "linux"},
                    "size": len(manifest),
                }
            ],
            "schemaVersion": 2,
        }
        (root / "index.json").write_text(
            json.dumps(index, sort_keys=True, separators=(",", ":")),
            encoding="ascii",
        )
        return "sha256:" + manifest_digest

    def write_base_index(self, path: Path, manifest_digest: str) -> None:
        value = {
            "manifests": [
                {
                    "digest": manifest_digest,
                    "mediaType": "application/vnd.oci.image.manifest.v1+json",
                    "platform": {"architecture": "amd64", "os": "linux"},
                    "size": 1,
                }
            ],
            "schemaVersion": 2,
        }
        path.write_text(
            json.dumps(value, sort_keys=True, separators=(",", ":")),
            encoding="ascii",
        )

    def write_gradle_distribution(self, path: Path) -> None:
        with zipfile.ZipFile(path, "w") as archive:
            archive.writestr("gradle-9.3.1/bin/gradle", "#!/bin/sh\n")
            archive.writestr(
                "gradle-9.3.1/lib/gradle-core-9.3.1.jar", b"fixture jar"
            )

    def write_gradle_metadata(self, path: Path, cache: Path) -> None:
        cache.mkdir()
        artifact = b"fixture Gradle artifact"
        artifact_sha = hashlib.sha256(artifact).hexdigest()
        (cache / artifact_sha).write_bytes(artifact)
        path.write_text(
            """<?xml version="1.0" encoding="UTF-8"?>
<verification-metadata xmlns="https://schema.gradle.org/dependency-verification">
  <configuration>
    <verify-metadata>true</verify-metadata>
    <verify-signatures>false</verify-signatures>
  </configuration>
  <components>
    <component group="fixture" name="artifact" version="1.0">
      <artifact name="artifact-1.0.jar">
        <sha256 value="{artifact_sha}"/>
      </artifact>
    </component>
  </components>
</verification-metadata>
""".format(artifact_sha=artifact_sha),
            encoding="ascii",
        )

    def write_native_manifest(self, path: Path, cache: Path) -> None:
        cache.mkdir()
        entries = []
        for name in sorted(VERIFY.NATIVE_TARBALL_NAMES):
            filename = "{}.tar".format(name)
            archive = self.tar_layer("{}/README".format(name), name.encode("ascii"))
            (cache / filename).write_bytes(archive)
            entries.append(
                {
                    "filename": filename,
                    "name": name,
                    "sha256": hashlib.sha256(archive).hexdigest(),
                    "size": len(archive),
                    "url": "https://fixtures.invalid/{}".format(filename),
                }
            )
        path.write_text(
            json.dumps(
                {
                    "entries": entries,
                    "format": "hermes-fabric-native-tarballs-v1",
                },
                sort_keys=True,
                separators=(",", ":"),
            ),
            encoding="ascii",
        )

    def write_toolchain_probe(
        self, path: Path, values: dict[str, str], image_digest: str
    ) -> None:
        probe_values = dict(values)
        probe_values["derived_build_image_digest"] = image_digest
        expected = {
            "format": "hermes-fabric-derived-toolchain-probe-v1",
            "derived_build_image_digest": image_digest,
            "os": "linux",
            "architecture": "amd64",
            "cc_present": True,
            "cxx_present": True,
            "java_present": True,
            "javac_present": True,
            "ninja_present": True,
            "cmake": probe_values["cmake"],
            "node": probe_values["node"],
            "yarn": probe_values["yarn"],
            "android_compile_sdk": probe_values["android_compile_sdk"],
            "android_build_tools": probe_values["android_build_tools"],
            "android_ndk": probe_values["android_ndk"],
        }
        path.write_text(
            json.dumps(expected, sort_keys=True, separators=(",", ":")),
            encoding="ascii",
        )

    def resolved_lock(
        self,
        root: Path,
        image_digest: str,
        toolchain_probe: Path,
        gradle_metadata: Path,
        native_manifest: Path,
    ) -> Path:
        text = LOCK.read_text(encoding="ascii")
        text = text.replace(
            "derived_build_image_digest=UNSET",
            "derived_build_image_digest=" + image_digest,
        )
        text = text.replace(
            "derived_toolchain_probe_sha256=UNSET",
            "derived_toolchain_probe_sha256="
            + hashlib.sha256(toolchain_probe.read_bytes()).hexdigest(),
        )
        text = text.replace(
            "gradle_verification_metadata_sha256=UNSET",
            "gradle_verification_metadata_sha256="
            + hashlib.sha256(gradle_metadata.read_bytes()).hexdigest(),
        )
        text = text.replace(
            "native_tarball_manifest_sha256=UNSET",
            "native_tarball_manifest_sha256="
            + hashlib.sha256(native_manifest.read_bytes()).hexdigest(),
        )
        lock = root / "resolved.lock"
        lock.write_text(text, encoding="ascii")
        return lock

    def source_sha256_fixture(self, values: dict):
        real_sha256 = VERIFY.sha256_file

        def fake_sha256(path: Path) -> str:
            if path.name == "yarn.lock":
                return values["rn_yarn_lock_sha256"]
            if path.name == "gradle-wrapper.properties":
                return values["gradle_wrapper_properties_sha256"]
            if path.name == "base-index.json":
                return values["linux_build_image_index"].removeprefix("sha256:")
            if path.name == values["linux_amd64_manifest"].removeprefix("sha256:"):
                return values["linux_amd64_manifest"].removeprefix("sha256:")
            if path.name == "gradle-9.3.1-bin.zip":
                return values["gradle_distribution_sha256"]
            return real_sha256(path)

        return fake_sha256

    def test_optional_exact_source_checks_pass(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            temporary_root = Path(temporary)
            rn = temporary_root / "react-native"
            hermes = temporary_root / "hermes"
            rn.mkdir()
            hermes.mkdir()
            self.write_fake_react_native_source(rn)
            self.write_fake_hermes_source(hermes)

            values = VERIFY.parse_lock(LOCK)
            fake_sha256 = self.source_sha256_fixture(values)

            with mock.patch.object(VERIFY, "verify_clean_checkout"):
                with mock.patch.object(VERIFY, "sha256_file", side_effect=fake_sha256):
                    result = VERIFY.verify_inputs(
                        LOCK,
                        "static",
                        react_native_source=rn,
                        hermes_source=hermes,
                    )
            self.assertEqual(result["react_native_source"], "verified")
            self.assertEqual(result["hermes_source"], "verified")

    def test_resolved_artifact_verifiers_require_complete_local_closures(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            rn = root / "react-native"
            hermes = root / "hermes"
            base_oci = root / "base-oci"
            derived_oci = root / "derived-oci"
            base_index = root / "base-index.json"
            rn.mkdir()
            hermes.mkdir()
            self.write_fake_react_native_source(rn)
            self.write_fake_hermes_source(hermes)
            static_values = VERIFY.parse_lock(LOCK)
            base_layer = self.tar_layer("base/tool", b"base")
            self.write_oci_layout(
                base_oci,
                [base_layer],
                {},
                forced_manifest_digest=static_values["linux_amd64_manifest"],
            )
            self.write_base_index(
                base_index, static_values["linux_amd64_manifest"]
            )
            image_digest = self.write_oci_layout(
                derived_oci,
                [base_layer, self.tar_layer("derived/tool", b"derived")],
                VERIFY.derived_image_labels(static_values),
            )
            gradle_distribution = root / "gradle-9.3.1-bin.zip"
            gradle_metadata = root / "verification-metadata.xml"
            gradle_cache = root / "gradle-cache"
            native_manifest = root / "native-tarballs.json"
            native_cache = root / "native-cache"
            toolchain_probe = root / "derived-toolchain-probe.json"
            self.write_gradle_distribution(gradle_distribution)
            self.write_gradle_metadata(gradle_metadata, gradle_cache)
            self.write_native_manifest(native_manifest, native_cache)
            self.write_toolchain_probe(
                toolchain_probe, static_values, image_digest
            )
            lock = self.resolved_lock(
                root,
                image_digest,
                toolchain_probe,
                gradle_metadata,
                native_manifest,
            )
            values = VERIFY.parse_lock(lock)
            fake_sha256 = self.source_sha256_fixture(values)

            with mock.patch.object(VERIFY, "verify_clean_checkout"):
                with mock.patch.object(VERIFY, "sha256_file", side_effect=fake_sha256):
                    VERIFY.verify_react_native_source(rn, values)
                    VERIFY.verify_hermes_source(hermes, values)
                    VERIFY.verify_derived_oci_layout(
                        base_index, base_oci, derived_oci, values
                    )
                    VERIFY.verify_derived_toolchain_probe(
                        toolchain_probe,
                        values["derived_toolchain_probe_sha256"],
                        values,
                    )
                    VERIFY.verify_gradle_distribution(gradle_distribution, values)
                    VERIFY.verify_gradle_metadata(
                        gradle_metadata,
                        values["gradle_verification_metadata_sha256"],
                        gradle_cache,
                    )
                    VERIFY.verify_native_tarball_manifest(
                        native_manifest,
                        values["native_tarball_manifest_sha256"],
                        native_cache,
                    )

    def test_build_ready_rejects_tampered_hashed_artifact(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            artifact = root / "native-tarballs.lock"
            artifact.write_text("reviewed\n", encoding="ascii")
            expected = hashlib.sha256(artifact.read_bytes()).hexdigest()
            artifact.write_text("tampered\n", encoding="ascii")
            with self.assertRaises(VERIFY.VerificationError) as caught:
                VERIFY.verify_hashed_file(
                    artifact, expected, "native tarball manifest"
                )
        self.assertIn("SHA-256 mismatch", str(caught.exception))

    def test_hashed_artifact_symlink_is_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            target = root / "target"
            link = root / "artifact"
            target.write_bytes(b"reviewed\n")
            link.symlink_to(target)
            expected = hashlib.sha256(target.read_bytes()).hexdigest()
            with self.assertRaises(VERIFY.VerificationError) as caught:
                VERIFY.verify_hashed_file(link, expected, "fixture artifact")
        self.assertIn("missing non-symlink regular file", str(caught.exception))

    def test_placeholder_dependency_manifests_are_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            gradle = root / "verification-metadata.xml"
            native = root / "native-tarballs.json"
            gradle.write_text("<verification-metadata/>\n", encoding="ascii")
            native.write_text(
                '{"format":"hermes-fabric-native-tarballs-v1","entries":[]}',
                encoding="ascii",
            )
            gradle_sha = hashlib.sha256(gradle.read_bytes()).hexdigest()
            native_sha = hashlib.sha256(native.read_bytes()).hexdigest()
            with self.assertRaises(VERIFY.VerificationError) as gradle_error:
                VERIFY.verify_gradle_metadata(gradle, gradle_sha, root)
            with self.assertRaises(VERIFY.VerificationError) as native_error:
                VERIFY.verify_native_tarball_manifest(native, native_sha, root)
        self.assertIn("wrong root namespace/name", str(gradle_error.exception))
        self.assertIn("expected exact audited dependency set", str(native_error.exception))

    def test_gradle_trusted_artifact_bypass_is_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            metadata = root / "verification-metadata.xml"
            cache = root / "gradle-cache"
            self.write_gradle_metadata(metadata, cache)
            text = metadata.read_text(encoding="ascii").replace(
                "    <verify-signatures>false</verify-signatures>\n",
                (
                    "    <verify-signatures>false</verify-signatures>\n"
                    "    <trusted-artifacts>\n"
                    '      <trust group="unreviewed" name=".*"/>\n'
                    "    </trusted-artifacts>\n"
                ),
            )
            metadata.write_text(text, encoding="ascii")
            expected = hashlib.sha256(metadata.read_bytes()).hexdigest()
            with self.assertRaises(VERIFY.VerificationError) as caught:
                VERIFY.verify_gradle_metadata(metadata, expected, cache)
        self.assertIn("trusted-artifacts bypass is forbidden", str(caught.exception))

    def test_non_tar_oci_layer_is_rejected_even_when_digests_match(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            digest = self.write_oci_layout(root, [b"not a tar"], {})
            with self.assertRaises(VERIFY.VerificationError) as caught:
                VERIFY.verify_image_layout(root, digest, "fixture OCI")
        self.assertIn("invalid tar layer", str(caught.exception))

    def test_wrong_source_head_is_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            with mock.patch.object(
                VERIFY,
                "git_output",
                side_effect=("true", str(root), "0" * 40),
            ):
                with self.assertRaises(VERIFY.VerificationError) as caught:
                    VERIFY.verify_clean_checkout(
                        root,
                        VERIFY.FIXED_PINS["react_native_commit"],
                        {},
                    )
        self.assertIn("HEAD mismatch", str(caught.exception))

    def test_index_bypass_flags_are_rejected(self) -> None:
        for flag in ("--assume-unchanged", "--skip-worktree"):
            with self.subTest(flag=flag):
                with tempfile.TemporaryDirectory() as temporary:
                    root = Path(temporary)
                    subprocess.run(
                        ["git", "init", "--quiet", str(root)],
                        check=True,
                    )
                    subprocess.run(
                        ["git", "-C", str(root), "config", "user.name", "Fixture"],
                        check=True,
                    )
                    subprocess.run(
                        [
                            "git",
                            "-C",
                            str(root),
                            "config",
                            "user.email",
                            "fixture@example.invalid",
                        ],
                        check=True,
                    )
                    tracked = root / "tracked.txt"
                    (root / ".gitignore").write_text(
                        "ignored.out\n", encoding="ascii"
                    )
                    tracked.write_text("reviewed\n", encoding="ascii")
                    subprocess.run(
                        [
                            "git",
                            "-C",
                            str(root),
                            "add",
                            ".gitignore",
                            "tracked.txt",
                        ],
                        check=True,
                    )
                    subprocess.run(
                        [
                            "git",
                            "-C",
                            str(root),
                            "commit",
                            "--quiet",
                            "-m",
                            "fixture",
                        ],
                        check=True,
                    )
                    commit = subprocess.run(
                        ["git", "-C", str(root), "rev-parse", "HEAD"],
                        check=True,
                        stdout=subprocess.PIPE,
                        text=True,
                    ).stdout.strip()
                    VERIFY.verify_clean_checkout(root, commit, {})
                    ignored = root / "ignored.out"
                    ignored.write_text("must not be hidden\n", encoding="ascii")
                    with self.assertRaises(VERIFY.VerificationError) as ignored_error:
                        VERIFY.verify_clean_checkout(root, commit, {})
                    self.assertIn(
                        "untracked or ignored worktree state",
                        str(ignored_error.exception),
                    )
                    ignored.unlink()
                    tracked.chmod(0o755)
                    with self.assertRaises(VERIFY.VerificationError) as mode_error:
                        VERIFY.verify_clean_checkout(root, commit, {})
                    self.assertIn(
                        "executable mode differs from the index",
                        str(mode_error.exception),
                    )
                    tracked.chmod(0o644)
                    subprocess.run(
                        [
                            "git",
                            "-C",
                            str(root),
                            "update-index",
                            flag,
                            "tracked.txt",
                        ],
                        check=True,
                    )
                    tracked.write_text("hidden modification\n", encoding="ascii")
                    with self.assertRaises(VERIFY.VerificationError) as caught:
                        VERIFY.verify_clean_checkout(root, commit, {})
                self.assertIn("forbidden index state", str(caught.exception))

    def test_nested_inherited_git_tree_is_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            subprocess.run(["git", "init", "--quiet", str(root)], check=True)
            subprocess.run(
                ["git", "-C", str(root), "config", "user.name", "Fixture"],
                check=True,
            )
            subprocess.run(
                [
                    "git",
                    "-C",
                    str(root),
                    "config",
                    "user.email",
                    "fixture@example.invalid",
                ],
                check=True,
            )
            nested = root / "nested"
            nested.mkdir()
            (nested / "tracked.txt").write_text("reviewed\n", encoding="ascii")
            subprocess.run(
                ["git", "-C", str(root), "add", "nested/tracked.txt"],
                check=True,
            )
            subprocess.run(
                ["git", "-C", str(root), "commit", "--quiet", "-m", "fixture"],
                check=True,
            )
            commit = subprocess.run(
                ["git", "-C", str(root), "rev-parse", "HEAD"],
                check=True,
                stdout=subprocess.PIPE,
                text=True,
            ).stdout.strip()
            with self.assertRaises(VERIFY.VerificationError) as caught:
                VERIFY.verify_clean_checkout(nested, commit, {})
        self.assertIn("source path is not the exact Git top level", str(caught.exception))

    def test_source_gitlinks_require_an_explicit_closure(self) -> None:
        gitlink = b"160000 " + (b"a" * 40) + b" 0\tvendor/submodule\0"
        with mock.patch.object(
            VERIFY,
            "git_bytes_output",
            side_effect=(b"H vendor/submodule\0", gitlink),
        ):
            with self.assertRaises(VERIFY.VerificationError) as caught:
                VERIFY.verify_tracked_worktree_bytes(Path("/fixture/source"))
        self.assertIn("gitlinks/submodules require", str(caught.exception))

    def test_source_symlinks_require_an_explicit_closure(self) -> None:
        symlink = b"120000 " + (b"a" * 40) + b" 0\tlinked-source\0"
        with mock.patch.object(
            VERIFY,
            "git_bytes_output",
            side_effect=(b"H linked-source\0", symlink),
        ):
            with self.assertRaises(VERIFY.VerificationError) as caught:
                VERIFY.verify_tracked_worktree_bytes(Path("/fixture/source"))
        self.assertIn("symlinks and gitlinks/submodules require", str(caught.exception))

    def test_clean_filter_cannot_normalize_modified_worktree_bytes(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            subprocess.run(["git", "init", "--quiet", str(root)], check=True)
            for key, value in (
                ("user.name", "Fixture"),
                ("user.email", "fixture@example.invalid"),
                ("filter.mask.clean", "sed s/SECRET/reviewed/g"),
                ("filter.mask.smudge", "cat"),
            ):
                subprocess.run(
                    ["git", "-C", str(root), "config", key, value],
                    check=True,
                )
            (root / ".gitattributes").write_text(
                "tracked.txt filter=mask\n", encoding="ascii"
            )
            tracked = root / "tracked.txt"
            tracked.write_text("reviewed\n", encoding="ascii")
            subprocess.run(["git", "-C", str(root), "add", "."], check=True)
            subprocess.run(
                ["git", "-C", str(root), "commit", "--quiet", "-m", "fixture"],
                check=True,
            )
            commit = subprocess.run(
                ["git", "-C", str(root), "rev-parse", "HEAD"],
                check=True,
                stdout=subprocess.PIPE,
                text=True,
            ).stdout.strip()
            tracked.write_text("SECRET\n", encoding="ascii")
            with self.assertRaises(VERIFY.VerificationError) as caught:
                VERIFY.verify_clean_checkout(root, commit, {})
        self.assertIn("tracked bytes differ from the index", str(caught.exception))


if __name__ == "__main__":
    unittest.main()
