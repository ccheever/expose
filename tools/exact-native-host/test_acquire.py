#!/usr/bin/env python3
"""Offline fixtures for the LLP 0143 one-shot acquisition producer."""

from __future__ import annotations

import ast
import contextlib
import copy
import importlib.util
import io
import json
import os
import stat
import subprocess
import sys
import tempfile
import unittest
from unittest import mock
from pathlib import Path
from types import SimpleNamespace


ROOT = Path(__file__).resolve().parent
SPEC = importlib.util.spec_from_file_location("llp0143_acquire", ROOT / "acquire.py")
assert SPEC is not None and SPEC.loader is not None
acquire = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(acquire)


def executable_script(path: Path, body: str) -> Path:
    path.write_text(f"#!{sys.executable}\n{body}", encoding="utf-8")
    path.chmod(0o755)
    return path.resolve(strict=True)


class FakeRepository:
    def __init__(self, root: Path, name: str) -> None:
        self.root = root
        self.commit = "a" * 40 if name == "Expose" else acquire.EXACT_COMMIT
        self.tree = "b" * 40 if name == "Expose" else acquire.EXACT_TREE
        self.gitlinks: list[dict[str, str]] = []
        self.tracked: dict[str, tuple[str, str]] = {}
        self.name = name
        self.label = name

    def blob_id(self, relative: str) -> str:
        return acquire.git_blob_sha1((self.root / relative).read_bytes())


class AcquisitionUnitTests(unittest.TestCase):
    def test_git_environment_admits_only_the_exact_repository_root(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory).resolve(strict=True) / "exact-admitted-root"
            root.mkdir()
            with mock.patch.dict(
                os.environ,
                {
                    "GIT_CONFIG_COUNT": "9",
                    "GIT_CONFIG_KEY_0": "include.path",
                    "GIT_CONFIG_VALUE_0": "/tmp/ambient",
                    "GIT_CONFIG_GLOBAL": "/tmp/ambient-global",
                    "GIT_CONFIG_SYSTEM": "/tmp/ambient-system",
                },
            ):
                environment = acquire.closed_git_environment(root)
            self.assertEqual(
                environment,
                {
                    "GIT_CONFIG_COUNT": "1",
                    "GIT_CONFIG_KEY_0": "safe.directory",
                    "GIT_CONFIG_VALUE_0": str(root),
                    "GIT_CONFIG_NOSYSTEM": "1",
                    "GIT_CONFIG_GLOBAL": "/dev/null",
                    "HOME": "/nonexistent",
                    "LANG": "C",
                    "LC_ALL": "C",
                    "PATH": "",
                    "TZ": "UTC",
                },
            )
            self.assertNotIn("*", environment.values())
            for rejected in (Path("relative"), Path("*"), Path("/tmp/*")):
                with self.subTest(rejected=rejected), self.assertRaisesRegex(
                    acquire.AcquisitionError, "one exact absolute path"
                ):
                    acquire.closed_git_environment(rejected)
            alias = root.parent / "alias"
            os.symlink(root, alias)
            with self.assertRaisesRegex(
                acquire.AcquisitionError, "one canonical directory"
            ):
                acquire.closed_git_environment(alias)

    def test_git_repository_scopes_safe_directory_per_command(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            base = Path(directory).resolve(strict=True)
            roots = (base / "exact-repo-a", base / "exact-repo-b")
            for root in roots:
                root.mkdir()
            with mock.patch.object(
                acquire, "run_checked", return_value=b"admitted"
            ) as checked:
                outputs = [
                    acquire.GitRepository(
                        Path("/usr/bin/git"), root, f"fixture-{index}"
                    ).command("rev-parse", "HEAD")
                    for index, root in enumerate(roots)
                ]
            self.assertEqual(outputs, [b"admitted", b"admitted"])
            self.assertEqual(len(checked.call_args_list), 2)
            for call, root, sibling in zip(
                checked.call_args_list, roots, reversed(roots)
            ):
                self.assertEqual(
                    call.args[0],
                    ["/usr/bin/git", "-C", str(root), "rev-parse", "HEAD"],
                )
                self.assertEqual(call.kwargs["cwd"], root)
                environment = call.kwargs["environment"]
                self.assertEqual(environment["GIT_CONFIG_COUNT"], "1")
                self.assertEqual(
                    environment["GIT_CONFIG_KEY_0"], "safe.directory"
                )
                self.assertEqual(environment["GIT_CONFIG_VALUE_0"], str(root))
                self.assertNotIn(str(sibling), environment.values())

    def test_acquire_source_has_no_duplicate_literal_dict_keys(self) -> None:
        tree = ast.parse((ROOT / "acquire.py").read_text(encoding="utf-8"))
        duplicates: list[str] = []
        for node in ast.walk(tree):
            if not isinstance(node, ast.Dict):
                continue
            keys = [
                key.value
                for key in node.keys
                if isinstance(key, ast.Constant) and isinstance(key.value, str)
            ]
            repeated = sorted({key for key in keys if keys.count(key) > 1})
            duplicates.extend(f"line {node.lineno}: {key}" for key in repeated)
        self.assertEqual(duplicates, [])

    def test_normative_exact_identities_are_fixed(self) -> None:
        self.assertEqual(
            acquire.EXACT_LOCK_SHA256,
            "ec48cfd16127ace3b26941df636e4989a74d123723ddea64071ffffd45117b6f",
        )
        self.assertEqual(acquire.EXACT_COMMIT, "fc8775a9a5abed8cbcb9a64b2d4803f8cfe8ff4f")
        self.assertEqual(acquire.EXACT_TREE, "f900cd86e9e8c70bef8492fb87b2315133ec6b77")
        self.assertEqual(acquire.TAFFY_TREE, "27e0fb66d1710e895e9fe730d0bda9b8868a1a45")

    def test_cli_failure_places_reason_on_stderr(self) -> None:
        stdout = io.StringIO()
        stderr = io.StringIO()
        options = SimpleNamespace()
        with (
            mock.patch.object(
                acquire, "acquire", side_effect=acquire.AcquisitionError("fixture reason")
            ),
            mock.patch.object(acquire, "parser") as parser,
            contextlib.redirect_stdout(stdout),
            contextlib.redirect_stderr(stderr),
        ):
            parser.return_value.parse_args.return_value = options
            self.assertEqual(acquire.main([]), 2)
        self.assertEqual(stdout.getvalue(), "status=ACQUISITION_FAILED\n")
        self.assertEqual(stderr.getvalue(), "error=fixture reason\n")

    def test_cargo_allowlist_and_forbidden_verbs_never_execute(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            workspace = root / "workspace"
            target = root / "target"
            vendor = root / "vendor"
            workspace.mkdir()
            target.mkdir()
            manifest = workspace / "Cargo.toml"
            manifest.write_text("[package]\nname='fixture'\nversion='0.1.0'\n", encoding="ascii")
            log = root / "cargo-log.jsonl"
            fake = executable_script(
                root / "fake-cargo",
                """
import json, os, pathlib, sys
log = pathlib.Path(os.environ["FAKE_CARGO_LOG"])
with log.open("a", encoding="utf-8") as stream:
    stream.write(
        json.dumps(
            {
                "argv": sys.argv[1:],
                "cargo_cache_rustc_info": os.environ.get("CARGO_CACHE_RUSTC_INFO"),
            }
        )
        + "\\n"
    )
args = sys.argv[1:]
manifest = pathlib.Path(args[args.index("--manifest-path") + 1])
target = pathlib.Path(os.environ["CARGO_TARGET_DIR"])
if os.environ.get("CARGO_CACHE_RUSTC_INFO") != "0":
    (target / ".rustc_info.json").write_text("query cache", encoding="utf-8")
if args[0] == "generate-lockfile":
    (manifest.parent / "Cargo.lock").write_text("version = 4\\n", encoding="ascii")
elif args[0] == "vendor":
    pathlib.Path(args[-1]).mkdir(parents=True)
elif args[0] == "metadata":
    print('{"packages":[],"resolve":{"nodes":[],"root":"fixture"}}')
""",
            )
            runner = acquire.CargoRunner(
                fake,
                workspace,
                manifest,
                vendor,
                {
                    "FAKE_CARGO_LOG": str(log),
                    "CARGO_CACHE_RUSTC_INFO": "1",
                    "CARGO_TARGET_DIR": str(target),
                    "HOME": str(root / "home"),
                    "PATH": "",
                },
                target,
            )
            runner.generate_lockfile()
            runner.vendor_dependencies()
            runner.metadata()
            before = log.read_text(encoding="utf-8")
            for forbidden in (
                ["build"],
                ["check"],
                ["test"],
                ["run"],
                ["rustc"],
                ["fetch"],
                ["vendor", "--versioned-dirs", "--manifest-path", str(manifest), str(vendor)],
                ["metadata", "--locked", "--format-version", "1", "--manifest-path", str(manifest)],
            ):
                with self.assertRaises(acquire.AcquisitionError):
                    runner.invoke(forbidden)
            self.assertEqual(log.read_text(encoding="utf-8"), before)
            records = [json.loads(line) for line in before.splitlines()]
            self.assertEqual(
                [record["cargo_cache_rustc_info"] for record in records],
                ["0", "0", "0"],
            )
            commands = [record["argv"] for record in records]
            self.assertEqual([command[0] for command in commands], [
                "generate-lockfile",
                "vendor",
                "metadata",
            ])
            self.assertIn("--locked", commands[1])
            self.assertIn("--versioned-dirs", commands[1])
            self.assertIn("--locked", commands[2])
            self.assertIn("--offline", commands[2])

    def test_cargo_target_artifact_fails_closed_even_when_cache_is_disabled(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            workspace = root / "workspace"
            target = root / "target"
            vendor = root / "vendor"
            workspace.mkdir()
            target.mkdir()
            manifest = workspace / "Cargo.toml"
            manifest.write_text("[workspace]\n", encoding="ascii")
            fake = executable_script(
                root / "fake-cargo",
                """
import os, pathlib, sys
manifest = pathlib.Path(sys.argv[sys.argv.index("--manifest-path") + 1])
(manifest.parent / "Cargo.lock").write_text("version = 4\\n", encoding="ascii")
(pathlib.Path(os.environ["CARGO_TARGET_DIR"]) / ".rustc_info.json").write_text(
    "forbidden target artifact",
    encoding="utf-8",
)
""",
            )
            runner = acquire.CargoRunner(
                fake,
                workspace,
                manifest,
                vendor,
                {
                    "CARGO_TARGET_DIR": str(target),
                    "HOME": str(root / "home"),
                    "PATH": "",
                },
                target,
            )
            with self.assertRaisesRegex(
                acquire.AcquisitionError, "Cargo target: directory is not empty"
            ):
                runner.generate_lockfile()

    def test_canonical_paths_reject_symlink_alias_and_prefix_collision(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            base = Path(directory).resolve(strict=True)
            root = base / "source"
            sibling = base / "source-lookalike"
            root.mkdir()
            sibling.mkdir()
            alias = base / "alias"
            os.symlink(root, alias)
            with self.assertRaises(acquire.AcquisitionError):
                acquire.canonical_existing_dir(alias, "alias")
            file = sibling / "Cargo.toml"
            file.write_text("", encoding="ascii")
            with self.assertRaises(acquire.AcquisitionError):
                acquire.map_canonical_path(file, [("<SOURCE>", root)], "manifest")

    def test_generated_query_wrapper_uses_fixed_interpreter_with_empty_path(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory).resolve(strict=True)
            source = (ROOT / "rustc_query_wrapper.py").read_bytes()
            generated = root / "wrapper"
            generated.write_bytes(
                acquire.render_fixed_interpreter_script(
                    source, Path(sys.executable).resolve(strict=True)
                )
            )
            self.assertEqual(
                generated.read_bytes().splitlines()[0],
                b"#!" + os.fsencode(Path(sys.executable).resolve(strict=True)) + b" -I",
            )
            generated.chmod(0o755)
            poison = root / "poison"
            poison.mkdir()
            (poison / "sitecustomize.py").write_text(
                "raise SystemExit(91)\n", encoding="ascii"
            )
            fake_rustc = executable_script(
                root / "rustc",
                "import sys\nprint(' '.join(sys.argv[1:]))\n",
            )
            completed = subprocess.run(
                [str(generated), str(fake_rustc), "-vV"],
                check=False,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
                env={
                    "HOME": str(root),
                    "LANG": "C",
                    "LC_ALL": "C",
                    "PATH": "",
                    "PYTHONDONTWRITEBYTECODE": "1",
                    "PYTHONPATH": str(poison),
                    "TZ": "UTC",
                },
            )
            self.assertEqual(completed.returncode, 0, completed.stderr)
            self.assertEqual(completed.stdout, "-vV\n")

    def test_dynamic_capture_verifier_import_never_writes_source_bytecode(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory).resolve(strict=True)
            (root / "acquire.py").write_text("# fixture\n", encoding="ascii")
            (root / "capture_toolchain.py").write_bytes(
                (ROOT / "capture_toolchain.py").read_bytes()
            )
            previous = sys.dont_write_bytecode
            sys.dont_write_bytecode = False
            try:
                with mock.patch.object(acquire, "__file__", str(root / "acquire.py")):
                    module = acquire.capture_toolchain_module()
                self.assertEqual(module.FORMAT_HOST, acquire.FORMAT_NATIVE_HOST)
                self.assertFalse((root / "__pycache__").exists())
            finally:
                sys.dont_write_bytecode = previous

    def test_template_rendering_is_single_pass_and_complete(self) -> None:
        template = (
            b'path = "{{EXPOSE_ROOT}}/product/x"\n'
            b'other = "{{EXACT_ROOT}}/kernel"\n'
        )
        rendered = acquire.render_template(
            template,
            Path('/tmp/expose "quoted"'),
            Path("/tmp/exact"),
        )
        self.assertNotIn(b"{{", rendered)
        self.assertIn(b'expose \\"quoted\\"', rendered)
        with self.assertRaises(acquire.AcquisitionError):
            acquire.render_template(b'path="{{EXPOSE_ROOT}}"\n', Path("/a"), Path("/b"))

    def test_registry_closure_detects_tamper_and_nonregular_entry(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            vendor = Path(directory) / "vendor"
            package = vendor / "fixture-1.0.0"
            package.mkdir(parents=True)
            source = package / "src.rs"
            source.write_text("one\n", encoding="ascii")
            expected = acquire.scan_registry_closure(vendor, "a" * 64, "b" * 64)
            acquire.verify_registry_closure(vendor, expected)
            source.write_text("two\n", encoding="ascii")
            with self.assertRaises(acquire.AcquisitionError):
                acquire.verify_registry_closure(vendor, expected)
            source.write_text("one\n", encoding="ascii")
            os.symlink("src.rs", package / "alias")
            with self.assertRaises(acquire.AcquisitionError):
                acquire.scan_registry_closure(vendor, "a" * 64, "b" * 64)

    def test_registry_closure_canonicalizes_only_the_executable_mode_bit(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            vendor = Path(directory) / "vendor"
            package = vendor / "fixture-1.0.0"
            package.mkdir(parents=True)
            source = package / "src.rs"
            source.write_text("fixture\n", encoding="ascii")
            source.chmod(0o644)
            first = acquire.scan_registry_closure(vendor, "a" * 64, "b" * 64)
            entry = next(item for item in first["entries"] if item["path"].endswith("src.rs"))
            self.assertEqual(
                set(entry), {"executable", "path", "sha256", "size"}
            )
            self.assertFalse(entry["executable"])
            source.chmod(0o600)
            second = acquire.scan_registry_closure(vendor, "a" * 64, "b" * 64)
            self.assertEqual(acquire.canonical_bytes(first), acquire.canonical_bytes(second))
            source.chmod(0o700)
            third = acquire.scan_registry_closure(vendor, "a" * 64, "b" * 64)
            self.assertNotEqual(acquire.canonical_bytes(first), acquire.canonical_bytes(third))

    def test_output_publication_rolls_back_after_late_failure(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory).resolve(strict=True)
            real_replace = os.replace
            calls = 0

            def fail_second(source: object, destination: object) -> None:
                nonlocal calls
                calls += 1
                if calls == 2:
                    raise OSError("fixture late publication failure")
                real_replace(source, destination)

            with mock.patch.object(acquire.os, "replace", side_effect=fail_second):
                with self.assertRaises(OSError):
                    acquire.publish_files(
                        output,
                        {
                            "Cargo.lock": b"lock\n",
                            "input.lock": b"status\n",
                            "resolved-graph.v1.json": b"graph\n",
                        },
                    )
            self.assertFalse((output / "Cargo.lock").exists())
            self.assertFalse((output / "input.lock").exists())
            self.assertFalse((output / "resolved-graph.v1.json").exists())

    def test_vendor_checksum_requires_exact_regular_file_set(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            vendor = Path(directory)
            package = vendor / "fixture-1.2.3"
            package.mkdir()
            cargo_toml = package / "Cargo.toml"
            cargo_toml.write_text("[package]\nname='fixture'\nversion='1.2.3'\n", encoding="ascii")
            package_checksum = "c" * 64
            checksum = {
                "files": {"Cargo.toml": acquire.sha256_file(cargo_toml)},
                "package": package_checksum,
            }
            (package / ".cargo-checksum.json").write_text(
                json.dumps(checksum, separators=(",", ":"), sort_keys=True),
                encoding="utf-8",
            )
            metadata = {
                "packages": [
                    {
                        # Cargo metadata format 1 may omit this field.  The
                        # dedicated lock remains the checksum authority.
                        "name": "fixture",
                        "source": "registry+https://github.com/rust-lang/crates.io-index",
                        "version": "1.2.3",
                    }
                ]
            }
            locked = {
                (
                    "fixture",
                    "1.2.3",
                    "registry+https://github.com/rust-lang/crates.io-index",
                ): package_checksum
            }
            acquire.verify_vendor_packages(metadata, vendor, locked)
            wrong_record = dict(checksum, package="d" * 64)
            (package / ".cargo-checksum.json").write_text(
                json.dumps(wrong_record, separators=(",", ":"), sort_keys=True),
                encoding="utf-8",
            )
            with self.assertRaisesRegex(acquire.AcquisitionError, "package checksum mismatch"):
                acquire.verify_vendor_packages(metadata, vendor, locked)
            (package / ".cargo-checksum.json").write_text(
                json.dumps(checksum, separators=(",", ":"), sort_keys=True),
                encoding="utf-8",
            )
            duplicate_top_key = (
                '{"files":{"Cargo.toml":"'
                + checksum["files"]["Cargo.toml"]
                + '"},"package":"'
                + package_checksum
                + '","package":"'
                + package_checksum
                + '"}'
            )
            (package / ".cargo-checksum.json").write_text(
                duplicate_top_key, encoding="utf-8"
            )
            with self.assertRaisesRegex(acquire.AcquisitionError, "duplicate.*package"):
                acquire.verify_vendor_packages(metadata, vendor, locked)

            duplicate_file_key = (
                '{"files":{"Cargo.toml":"'
                + checksum["files"]["Cargo.toml"]
                + '","Cargo.toml":"'
                + checksum["files"]["Cargo.toml"]
                + '"},"package":"'
                + package_checksum
                + '"}'
            )
            (package / ".cargo-checksum.json").write_text(
                duplicate_file_key, encoding="utf-8"
            )
            with self.assertRaisesRegex(acquire.AcquisitionError, "duplicate.*Cargo.toml"):
                acquire.verify_vendor_packages(metadata, vendor, locked)

            extra_top_key = dict(checksum, unexpected=True)
            (package / ".cargo-checksum.json").write_text(
                json.dumps(extra_top_key, separators=(",", ":"), sort_keys=True),
                encoding="utf-8",
            )
            with self.assertRaisesRegex(acquire.AcquisitionError, "keys differ"):
                acquire.verify_vendor_packages(metadata, vendor, locked)

            (package / ".cargo-checksum.json").write_text(
                json.dumps(checksum, separators=(",", ":"), sort_keys=True),
                encoding="utf-8",
            )
            (package / "unmanifested").write_text("x", encoding="ascii")
            with self.assertRaises(acquire.AcquisitionError):
                acquire.verify_vendor_packages(metadata, vendor, locked)
            (package / "unmanifested").unlink()

            extra_directory = vendor / "extra-9.9.9"
            extra_directory.mkdir()
            with self.assertRaisesRegex(
                acquire.AcquisitionError, "top-level package set differs"
            ):
                acquire.verify_vendor_packages(metadata, vendor, locked)
            extra_directory.rmdir()

            extra_file = vendor / "not-a-package"
            extra_file.write_text("fixture\n", encoding="ascii")
            with self.assertRaisesRegex(
                acquire.AcquisitionError, "top-level entry is not a directory"
            ):
                acquire.verify_vendor_packages(metadata, vendor, locked)
            extra_file.unlink()

            other_source = "registry+https://example.invalid/index"
            duplicate_metadata = copy.deepcopy(metadata)
            duplicate_metadata["packages"].append(
                {
                    "name": "fixture",
                    "source": other_source,
                    "version": "1.2.3",
                }
            )
            duplicate_locked = {
                **locked,
                ("fixture", "1.2.3", other_source): package_checksum,
            }
            with self.assertRaisesRegex(
                acquire.AcquisitionError, "duplicate vendor directory identity"
            ):
                acquire.verify_vendor_packages(
                    duplicate_metadata, vendor, duplicate_locked
                )

            case_metadata = copy.deepcopy(metadata)
            case_metadata["packages"].append(
                {
                    "name": "Fixture",
                    "source": other_source,
                    "version": "1.2.3",
                }
            )
            case_locked = {
                **locked,
                ("Fixture", "1.2.3", other_source): package_checksum,
            }
            with self.assertRaisesRegex(
                acquire.AcquisitionError, "case-folded vendor directory collision"
            ):
                acquire.verify_vendor_packages(case_metadata, vendor, case_locked)

    def test_cargo_lock_registry_checksums_are_strict_and_authoritative(self) -> None:
        source = "registry+https://github.com/rust-lang/crates.io-index"
        checksum = "c" * 64
        lock = (
            "# This file is automatically @generated by Cargo.\n"
            "version = 4\n"
            "\n"
            "[[package]]\n"
            'name = "local"\n'
            'version = "0.1.0"\n'
            "\n"
            "[[package]]\n"
            'name = "fixture"\n'
            'version = "1.2.3"\n'
            f'source = "{source}"\n'
            f'checksum = "{checksum}"\n'
            "dependencies = [\n"
            ' \"local\",\n'
            "]\n"
        ).encode("ascii")
        expected = {("fixture", "1.2.3", source): checksum}
        self.assertEqual(acquire.parse_registry_lock_checksums(lock), expected)

        # Missing Cargo metadata checksum is the observed Cargo v1 behavior.
        metadata = {
            "packages": [
                {"name": "local", "source": None, "version": "0.1.0"},
                {"name": "fixture", "source": source, "version": "1.2.3"},
            ]
        }
        self.assertEqual(
            acquire.reconcile_registry_package_checksums(metadata, expected),
            expected,
        )

        mismatched = copy.deepcopy(metadata)
        mismatched["packages"][1]["checksum"] = "d" * 64
        with self.assertRaisesRegex(acquire.AcquisitionError, "differs from Cargo.lock"):
            acquire.reconcile_registry_package_checksums(mismatched, expected)

        duplicate_metadata = copy.deepcopy(metadata)
        duplicate_metadata["packages"].append(copy.deepcopy(metadata["packages"][1]))
        with self.assertRaisesRegex(acquire.AcquisitionError, "duplicate registry package"):
            acquire.reconcile_registry_package_checksums(duplicate_metadata, expected)

        malformed = lock.replace(
            f'checksum = "{checksum}"'.encode("ascii"),
            b'checksum = "not-a-checksum"',
        )
        with self.assertRaisesRegex(acquire.AcquisitionError, "malformed checksum"):
            acquire.parse_registry_lock_checksums(malformed)

        duplicate = lock + (
            "\n[[package]]\n"
            'name = "fixture"\n'
            'version = "1.2.3"\n'
            f'source = "{source}"\n'
            f'checksum = "{checksum}"\n'
        ).encode("ascii")
        with self.assertRaisesRegex(acquire.AcquisitionError, "duplicate registry package"):
            acquire.parse_registry_lock_checksums(duplicate)

        duplicate_path = lock + (
            "\n[[package]]\n"
            'name = "local"\n'
            'version = "0.1.0"\n'
        ).encode("ascii")
        with self.assertRaisesRegex(acquire.AcquisitionError, "duplicate path package"):
            acquire.parse_registry_lock_checksums(duplicate_path)

        malformed_assignment = lock.replace(
            b'name = "fixture"', b'name="fixture"'
        )
        with self.assertRaisesRegex(
            acquire.AcquisitionError, "malformed package identity assignment"
        ):
            acquire.parse_registry_lock_checksums(malformed_assignment)

        git_source = lock.replace(
            f'source = "{source}"'.encode("ascii"),
            b'source = "git+https://example.invalid/repository"',
        ).replace(f'checksum = "{checksum}"\n'.encode("ascii"), b"")
        with self.assertRaisesRegex(acquire.AcquisitionError, "unknown source is forbidden"):
            acquire.parse_registry_lock_checksums(git_source)

        absent_from_lock = copy.deepcopy(metadata)
        with self.assertRaisesRegex(acquire.AcquisitionError, "absent from Cargo.lock"):
            acquire.reconcile_registry_package_checksums(absent_from_lock, {})

        lock_only_package = {
            **expected,
            ("unused", "9.9.9", source): "e" * 64,
        }
        self.assertEqual(
            acquire.reconcile_registry_package_checksums(metadata, lock_only_package),
            expected,
        )

        unterminated = lock[:-1]
        with self.assertRaisesRegex(acquire.AcquisitionError, "unterminated final line"):
            acquire.parse_registry_lock_checksums(unterminated)

    def test_taffy_registry_or_wrong_path_is_rejected(self) -> None:
        base = {
            "manifest_path": "<EXACT>/vendor/taffy/Cargo.toml",
            "name": "taffy",
            "source": None,
            "version": "0.9.2",
        }
        proof = acquire.prove_taffy([base])
        self.assertEqual(proof["tree"], acquire.TAFFY_TREE)
        registry = dict(base, source="registry+https://github.com/rust-lang/crates.io-index")
        wrong_path = dict(base, manifest_path="<CLOSURE>/taffy-0.9.2/Cargo.toml")
        for package in (registry, wrong_path):
            with self.assertRaises(acquire.AcquisitionError):
                acquire.prove_taffy([package])

    def test_native_host_manifest_uses_closed_stable_schema(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory).resolve(strict=True)
            cas = root / "cas"
            cas.mkdir()
            tool_sha = "a" * 64
            regular = {
                "mode": 0o755,
                "path": "tool",
                "root": "toolchain",
                "sha256": tool_sha,
                "size": 7,
                "type": "regular",
            }
            closure = {
                "allowed_cross_root_symlinks": [],
                "deployment_target": "fixture-deployment",
                "entries": [
                    {
                        "mode": 0o755,
                        "path": ".",
                        "root": "toolchain",
                        "type": "directory",
                    },
                    regular,
                ],
                "format": acquire.FORMAT_NATIVE_CLOSURE,
                "host_id": "fixture-host",
                "roots": {"toolchain": "/fixture/toolchain"},
                "target_triple": "fixture-unknown-linux-gnu",
            }
            closure_raw = acquire.canonical_bytes(closure)
            closure_sha = acquire.sha256_bytes(closure_raw)
            closure_path = (
                cas
                / "native-toolchain"
                / "sha256"
                / closure_sha
                / "manifest.v1.json"
            )
            closure_path.parent.mkdir(parents=True)
            closure_path.write_bytes(closure_raw)
            tools = []
            for name in sorted(acquire.REQUIRED_NATIVE_TOOL_ROLES):
                version_output = f"{name} fixture"
                if name in {"cargo", "rustc"}:
                    version_output = (
                        f"{name} 1.93.1 (fixture 2026-01-01)\nrelease: 1.93.1"
                    )
                tools.append(
                    {
                        "declared_entry": "toolchain:tool",
                        "declared_path": "/fixture/toolchain/tool",
                        "name": name,
                        "resolved_entry": "toolchain:tool",
                        "sha256": tool_sha,
                        "version_args": ["--version"],
                        "version_exit": 0,
                        "version_output": version_output,
                    }
                )
            identity = {
                "entry": "toolchain:tool",
                "mode": 0o755,
                "sha256": tool_sha,
                "size": 7,
                "type": "regular",
            }
            spec_value = {
                "allowed_cross_root_symlinks": [],
                "deployment_target": "fixture-deployment",
                "format": "exact-native-toolchain-capture-spec-v1",
                "host_id": "fixture-host",
                "native_link_inputs": ["toolchain:tool"],
                "roots": [{"name": "toolchain", "path": "/fixture/toolchain"}],
                "target_triple": "fixture-unknown-linux-gnu",
                "tools": [
                    {
                        "name": name,
                        "path": "/fixture/toolchain/tool",
                        "version_args": ["--version"],
                    }
                    for name in sorted(acquire.REQUIRED_NATIVE_TOOL_ROLES)
                ],
            }
            spec_path = root / "spec.json"
            spec_path.write_text(json.dumps(spec_value), encoding="utf-8")
            host = {
                "capture_program_sha256": "b" * 64,
                "capture_spec_sha256": acquire.sha256_file(spec_path),
                "closure": {
                    "byte_size": len(closure_raw),
                    "format": acquire.FORMAT_NATIVE_CLOSURE,
                    "sha256": closure_sha,
                    "storage_pointer": f"cas://native-toolchain/sha256/{closure_sha}",
                },
                "deployment_target": "fixture-deployment",
                "format": acquire.FORMAT_NATIVE_HOST,
                "host_id": "fixture-host",
                "native_link_inputs": [
                    {
                        "declared_entry": "toolchain:tool",
                        "identities": [identity],
                        "resolved_entry": "toolchain:tool",
                    }
                ],
                "roots": {"toolchain": "/fixture/toolchain"},
                "target_triple": "fixture-unknown-linux-gnu",
                "tools": tools,
            }
            host_path = root / "host.json"
            host_path.write_bytes(acquire.canonical_bytes(host))
            bound, _ = acquire.consume_bound_host_manifest(
                host_path, cas, spec_path, "b" * 64
            )
            self.assertEqual(bound["native_link_inputs"][0]["identities"], [identity])
            acquire.require_pinned_rust_release(bound)
            wrong_release = copy.deepcopy(bound)
            next(
                item for item in wrong_release["tools"] if item["name"] == "rustc"
            )["version_output"] = "rustc 1.93.0 (fixture)\nrelease: 1.93.0"
            with self.assertRaisesRegex(acquire.AcquisitionError, "pinned release"):
                acquire.require_pinned_rust_release(wrong_release)

            wrong_spec = copy.deepcopy(spec_value)
            wrong_spec["tools"][0]["path"] = "/fixture/toolchain/other"
            spec_path.write_text(json.dumps(wrong_spec), encoding="utf-8")
            host["capture_spec_sha256"] = acquire.sha256_file(spec_path)
            host_path.write_bytes(acquire.canonical_bytes(host))
            with self.assertRaisesRegex(acquire.AcquisitionError, "exact capture spec"):
                acquire.consume_bound_host_manifest(host_path, cas, spec_path, "b" * 64)

            spec_path.write_text(json.dumps(spec_value), encoding="utf-8")
            host["capture_spec_sha256"] = acquire.sha256_file(spec_path)
            host["unknown"] = True
            host_path.write_bytes(acquire.canonical_bytes(host))
            with self.assertRaises(acquire.AcquisitionError):
                acquire.consume_bound_host_manifest(
                    host_path, cas, spec_path, "b" * 64
                )

    def test_graph_is_path_normalized_and_order_independent(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            base = Path(directory).resolve(strict=True)
            expose_root = base / "expose"
            exact_root = base / "exact"
            integration_root = base / "integration"
            closure_root = base / "closure"
            for path in (expose_root, exact_root, integration_root, closure_root):
                path.mkdir()
            expose_manifest = expose_root / "product" / "scene" / "Cargo.toml"
            exact_manifest = exact_root / "vendor" / "taffy" / "Cargo.toml"
            integration_manifest = integration_root / "Cargo.toml"
            registry_manifest = closure_root / "fixture-1.0.0" / "Cargo.toml"
            for path in (
                expose_manifest,
                exact_manifest,
                integration_manifest,
                registry_manifest,
            ):
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text("[package]\n", encoding="ascii")
            target_sources = {
                "integration": integration_root / "src" / "main.rs",
                "scene": expose_manifest.parent / "src" / "lib.rs",
                "scene_build": expose_manifest.parent / "build.rs",
                "scene_bin": expose_manifest.parent / "src" / "bin" / "tool.rs",
                "taffy": exact_manifest.parent / "src" / "lib.rs",
                "fixture": registry_manifest.parent / "src" / "lib.rs",
            }
            for path in target_sources.values():
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text("pub fn fixture() {}\n", encoding="ascii")
            ids = {
                "integration": "path+file:///volatile#integration@0.1.0",
                "scene": "path+file:///volatile#scene@0.1.0",
                "taffy": "path+file:///volatile#taffy@0.9.2",
                "fixture": "registry+index#fixture@1.0.0",
            }
            packages = [
                {
                    "checksum": None,
                    "id": ids["integration"],
                    "manifest_path": str(integration_manifest),
                    "name": acquire.INTEGRATION_PACKAGE_NAME,
                    "source": None,
                    "targets": [
                        {
                            "crate_types": ["bin"],
                            "kind": ["bin"],
                            "name": acquire.INTEGRATION_BIN_NAME,
                            "src_path": str(target_sources["integration"]),
                        }
                    ],
                    "version": "0.1.0",
                },
                {
                    "checksum": None,
                    "id": ids["scene"],
                    "manifest_path": str(expose_manifest),
                    "name": "expose-scene",
                    "source": None,
                    "targets": [
                        {
                            "crate_types": ["lib"],
                            "kind": ["lib"],
                            "name": "expose_scene",
                            "src_path": str(target_sources["scene"]),
                        },
                        {
                            "crate_types": ["bin"],
                            "kind": ["custom-build"],
                            "name": "build-script-build",
                            "src_path": str(target_sources["scene_build"]),
                        },
                        {
                            "crate_types": ["bin"],
                            "kind": ["bin"],
                            "name": "scene-tool",
                            "required-features": ["cli"],
                            "src_path": str(target_sources["scene_bin"]),
                        },
                        {
                            "crate_types": ["bin"],
                            "kind": ["example"],
                            "name": "missing-scene-example",
                            "src_path": str(
                                expose_manifest.parent / "examples" / "missing.rs"
                            ),
                        },
                    ],
                    "version": "0.1.0",
                },
                {
                    "checksum": None,
                    "id": ids["taffy"],
                    "manifest_path": str(exact_manifest),
                    "name": "taffy",
                    "source": None,
                    "targets": [
                        {
                            "crate_types": ["lib"],
                            "kind": ["lib"],
                            "name": "taffy",
                            "src_path": str(target_sources["taffy"]),
                        },
                        *[
                            {
                                "crate_types": ["bin"],
                                "kind": ["example"],
                                "name": example,
                                "src_path": str(
                                    exact_manifest.parent / "examples" / f"{example}.rs"
                                ),
                            }
                            for example in (
                                "basic",
                                "custom_tree_owned_partial",
                                "custom_tree_owned_unsafe",
                                "custom_tree_vec",
                                "flexbox_gap",
                                "grid_holy_grail",
                                "measure",
                                "nested",
                            )
                        ],
                    ],
                    "version": "0.9.2",
                },
                {
                    "id": ids["fixture"],
                    "manifest_path": str(registry_manifest),
                    "name": "fixture",
                    "source": "registry+https://github.com/rust-lang/crates.io-index",
                    "targets": [
                        {
                            "crate_types": ["lib"],
                            "kind": ["lib"],
                            "name": "fixture",
                            "src_path": str(target_sources["fixture"]),
                        }
                    ],
                    "version": "1.0.0",
                },
            ]
            nodes = [
                {
                    "deps": [
                        {
                            "dep_kinds": [{"kind": None, "target": None}],
                            "name": "scene",
                            "pkg": ids["scene"],
                        },
                        {
                            "dep_kinds": [{"kind": "build", "target": "cfg(unix)"}],
                            "name": "fixture_build",
                            "pkg": ids["fixture"],
                        },
                        {
                            "dep_kinds": [{"kind": None, "target": None}],
                            "name": "taffy",
                            "pkg": ids["taffy"],
                        },
                    ],
                    "features": [],
                    "id": ids["integration"],
                },
                {"deps": [], "features": [], "id": ids["scene"]},
                {"deps": [], "features": ["std"], "id": ids["taffy"]},
                {"deps": [], "features": [], "id": ids["fixture"]},
            ]
            metadata = {
                "packages": packages,
                "resolve": {"nodes": nodes, "root": ids["integration"]},
            }
            roots = [
                ("<EXPOSE>", expose_root),
                ("<EXACT>", exact_root),
                ("<INTEGRATION>", integration_root),
                ("<CLOSURE>", closure_root),
            ]
            expose_repository = FakeRepository(expose_root, "Expose")
            exact_repository = FakeRepository(exact_root, "Exact")
            exact_repository.gitlinks = [
                {"object": "1" * 40, "path": "vendor/ibex"}
            ]
            kwargs = {
                "registry_checksums": {
                    (
                        "fixture",
                        "1.0.0",
                        "registry+https://github.com/rust-lang/crates.io-index",
                    ): "d" * 64
                },
                "roots": roots,
                "expose_repository": expose_repository,
                "exact_repository": exact_repository,
                "integration_manifest": integration_manifest,
                "template_blob": "e" * 40,
                "template_sha256": "f" * 64,
            }
            first = acquire.canonical_resolved_graph(metadata, **kwargs)
            shuffled = copy.deepcopy(metadata)
            shuffled["packages"].reverse()
            for package in shuffled["packages"]:
                package["targets"].reverse()
            shuffled["resolve"]["nodes"].reverse()
            shuffled["resolve"]["nodes"][-1]["deps"].reverse()
            second = acquire.canonical_resolved_graph(shuffled, **kwargs)
            self.assertEqual(acquire.canonical_bytes(first), acquire.canonical_bytes(second))
            encoded = acquire.canonical_bytes(first)
            self.assertNotIn(str(base).encode(), encoded)
            self.assertIn(b"<EXACT>/vendor/taffy/Cargo.toml", encoded)
            fixture = next(
                item for item in first["packages"] if item["name"] == "fixture"
            )
            self.assertEqual(fixture["checksum"], "d" * 64)
            edge = next(item for item in first["edges"] if item["name"] == "fixture_build")
            self.assertEqual(edge["kinds"], [{"kind": "build", "target": "cfg(unix)"}])
            self.assertEqual(first["target_selection"]["selected_target_count"], 5)
            self.assertEqual(
                first["target_selection"]["declared_non_build_target_count"], 10
            )
            self.assertEqual(
                first["target_selection"]["format"], acquire.FORMAT_TARGET_SELECTION
            )
            scene = next(
                item for item in first["packages"] if item["name"] == "expose-scene"
            )
            self.assertEqual(
                [
                    (item["name"], item["source_present"])
                    for item in scene["declared_non_build_targets"]
                ],
                [("missing-scene-example", False), ("scene-tool", True)],
            )
            taffy = next(item for item in first["packages"] if item["name"] == "taffy")
            self.assertEqual(len(taffy["targets"]), 1)
            self.assertEqual(len(taffy["declared_non_build_targets"]), 8)
            self.assertTrue(
                all(
                    not target["source_present"]
                    for target in taffy["declared_non_build_targets"]
                )
            )
            proof = first["unreachable_gitlinks"][0]
            self.assertEqual(proof["checked_selected_targets"], 5)
            self.assertEqual(proof["checked_declared_non_build_targets"], 10)
            self.assertEqual(
                proof["target_selection_identity_sha256"],
                first["target_selection"]["identity_sha256"],
            )
            self.assertEqual(
                proof["proof"],
                "uninitialized-empty-gitlink-and-no-resolved-manifest-selected-or-"
                "declared-non-build-target-tracked-build-source-token-or-literal-"
                "include-path-reaches-it",
            )
            self.assertEqual(
                first["target_selection"]["cargo_arguments"],
                [
                    "build",
                    "--locked",
                    "--offline",
                    "--manifest-path",
                    "<INTEGRATION>/Cargo.toml",
                    "--package",
                    acquire.INTEGRATION_PACKAGE_NAME,
                    "--bin",
                    acquire.INTEGRATION_BIN_NAME,
                ],
            )
            self.assertEqual(
                first["target_selection"]["identity_sha256"],
                acquire.sha256_bytes(
                    acquire.canonical_bytes(acquire.fixed_target_selection())
                ),
            )

            root_package = metadata["packages"][0]
            scene_package = metadata["packages"][1]
            taffy_package = metadata["packages"][2]

            for injected_kind in ("lib", "custom-build", "example", "test"):
                injected_root_target = {
                    "crate_types": ["lib" if injected_kind == "lib" else "bin"],
                    "kind": [injected_kind],
                    "name": f"injected-{injected_kind}",
                    "src_path": str(target_sources["integration"]),
                }
                root_package["targets"].append(injected_root_target)
                with self.assertRaisesRegex(
                    acquire.AcquisitionError,
                    "root target surface differs from the fixed template",
                ):
                    acquire.canonical_resolved_graph(metadata, **kwargs)
                root_package["targets"].pop()

            for selected_path, expected in (
                (target_sources["integration"], "selected target"),
                (target_sources["scene"], "selected target"),
                (target_sources["scene_build"], "selected target"),
            ):
                original = selected_path.read_bytes()
                selected_path.unlink()
                with self.assertRaisesRegex(acquire.AcquisitionError, expected):
                    acquire.canonical_resolved_graph(metadata, **kwargs)
                selected_path.write_bytes(original)

            original_kind = root_package["targets"][0]["kind"]
            root_package["targets"][0]["kind"] = ["example"]
            with self.assertRaisesRegex(
                acquire.AcquisitionError, "root bin is missing or reclassified"
            ):
                acquire.canonical_resolved_graph(metadata, **kwargs)
            root_package["targets"][0]["kind"] = original_kind

            original_kind = scene_package["targets"][0]["kind"]
            scene_package["targets"][0]["kind"] = ["example"]
            with self.assertRaisesRegex(
                acquire.AcquisitionError, "exactly one selected library"
            ):
                acquire.canonical_resolved_graph(metadata, **kwargs)
            scene_package["targets"][0]["kind"] = original_kind

            original_kind = scene_package["targets"][1]["kind"]
            scene_package["targets"][1]["kind"] = ["bin"]
            with self.assertRaisesRegex(
                acquire.AcquisitionError, "build-script target is reclassified"
            ):
                acquire.canonical_resolved_graph(metadata, **kwargs)
            scene_package["targets"][1]["kind"] = original_kind

            original_kind = taffy_package["targets"][0]["kind"]
            taffy_package["targets"][0]["kind"] = ["future-library"]
            with self.assertRaisesRegex(acquire.AcquisitionError, "unknown kind"):
                acquire.canonical_resolved_graph(metadata, **kwargs)
            taffy_package["targets"][0]["kind"] = ["lib", "example"]
            with self.assertRaisesRegex(
                acquire.AcquisitionError, "mixes active and inactive"
            ):
                acquire.canonical_resolved_graph(metadata, **kwargs)
            taffy_package["targets"][0]["kind"] = ["lib", "rlib"]
            taffy_package["targets"][0]["crate_types"] = ["lib", "rlib"]
            acquire.canonical_resolved_graph(metadata, **kwargs)
            taffy_package["targets"][0]["kind"] = original_kind
            taffy_package["targets"][0]["crate_types"] = ["lib"]

            original_bin_name = scene_package["targets"][2]["name"]
            scene_package["targets"][2]["name"] = scene_package["targets"][0]["name"]
            acquire.canonical_resolved_graph(metadata, **kwargs)
            scene_package["targets"][2]["name"] = original_bin_name

            duplicate_target = copy.deepcopy(scene_package["targets"][2])
            duplicate_target["crate_types"] = ["cdylib"]
            duplicate_target["src_path"] = str(
                expose_manifest.parent / "src" / "bin" / "other.rs"
            )
            scene_package["targets"].append(duplicate_target)
            with self.assertRaisesRegex(acquire.AcquisitionError, "duplicate Cargo target"):
                acquire.canonical_resolved_graph(metadata, **kwargs)
            scene_package["targets"].pop()

            scene_package["dependencies"] = [
                {"artifact": ["bin"], "bindep_target": None}
            ]
            with self.assertRaisesRegex(
                acquire.AcquisitionError, "artifact dependency"
            ):
                acquire.canonical_resolved_graph(metadata, **kwargs)
            del scene_package["dependencies"]

            excluded_example = taffy_package["targets"][1]
            original_excluded_path = excluded_example["src_path"]
            excluded_example["src_path"] = str(
                exact_manifest.parent / "examples" / ".." / "outside.rs"
            )
            with self.assertRaisesRegex(
                acquire.AcquisitionError, "src_path is noncanonical"
            ):
                acquire.canonical_resolved_graph(metadata, **kwargs)
            excluded_example["src_path"] = (
                str(exact_manifest.parent) + "/examples\\basic.rs"
            )
            with self.assertRaisesRegex(acquire.AcquisitionError, "src_path is noncanonical"):
                acquire.canonical_resolved_graph(metadata, **kwargs)
            excluded_example["src_path"] = (
                str(exact_manifest.parent) + "/examples/\nbasic.rs"
            )
            with self.assertRaisesRegex(acquire.AcquisitionError, "src_path is noncanonical"):
                acquire.canonical_resolved_graph(metadata, **kwargs)
            excluded_example["src_path"] = original_excluded_path

            outside_examples = base / "outside-examples"
            outside_examples.mkdir()
            (outside_examples / "basic.rs").write_text(
                "fn main() {}\n", encoding="ascii"
            )
            examples_alias = exact_manifest.parent / "examples"
            os.symlink(outside_examples, examples_alias)
            with self.assertRaisesRegex(acquire.AcquisitionError, "symlink component"):
                acquire.canonical_resolved_graph(metadata, **kwargs)
            examples_alias.unlink()

            gitlink_relative = "vendor/taffy/examples/gitlinked"
            exact_repository.gitlinks.append(
                {"object": "2" * 40, "path": gitlink_relative}
            )
            excluded_example["src_path"] = str(
                exact_root / gitlink_relative / "basic.rs"
            )
            with self.assertRaisesRegex(
                acquire.AcquisitionError, "declared target reaches gitlink"
            ):
                acquire.canonical_resolved_graph(metadata, **kwargs)
            excluded_example["src_path"] = original_excluded_path
            exact_repository.gitlinks.pop()

            registry_package = next(
                item for item in metadata["packages"] if item["name"] == "fixture"
            )
            wrong_manifest = registry_manifest.parent / "NotCargo.toml"
            wrong_manifest.write_text("[package]\n", encoding="ascii")
            registry_package["manifest_path"] = str(wrong_manifest)
            with self.assertRaisesRegex(
                acquire.AcquisitionError, "manifest path differs from vendor identity"
            ):
                acquire.canonical_resolved_graph(metadata, **kwargs)
            registry_package["manifest_path"] = str(registry_manifest)

            outside_target = closure_root / "outside.rs"
            outside_target.write_text("pub fn outside() {}\n", encoding="ascii")
            lexical_escape = registry_manifest.parent / ".." / "outside.rs"
            registry_package["targets"][0]["src_path"] = str(lexical_escape)
            with self.assertRaisesRegex(
                acquire.AcquisitionError, "src_path is noncanonical"
            ):
                acquire.canonical_resolved_graph(metadata, **kwargs)
            registry_package["targets"][0]["src_path"] = str(target_sources["fixture"])

            outside_directory = closure_root / "outside"
            outside_directory.mkdir()
            (outside_directory / "aliased.rs").write_text(
                "pub fn outside() {}\n", encoding="ascii"
            )
            alias_directory = registry_manifest.parent / "alias"
            os.symlink(outside_directory, alias_directory)
            registry_package["targets"][0]["src_path"] = str(
                alias_directory / "aliased.rs"
            )
            with self.assertRaisesRegex(
                acquire.AcquisitionError, "path is not canonical"
            ):
                acquire.canonical_resolved_graph(metadata, **kwargs)
            registry_package["targets"][0]["src_path"] = str(target_sources["fixture"])

            target_sources["taffy"].write_text(
                'const BAD: &str = include_str!("../../ibex/Cargo.toml");\n',
                encoding="ascii",
            )
            with self.assertRaisesRegex(acquire.AcquisitionError, "literal source path"):
                acquire.canonical_resolved_graph(metadata, **kwargs)
            target_sources["taffy"].write_text("pub fn fixture() {}\n", encoding="ascii")
            ibex_target = exact_root / "vendor" / "ibex" / "src" / "lib.rs"
            ibex_target.parent.mkdir(parents=True)
            ibex_target.write_text("pub fn forbidden() {}\n", encoding="ascii")
            metadata["packages"][2]["targets"][0]["src_path"] = str(ibex_target)
            with self.assertRaisesRegex(
                acquire.AcquisitionError, "manifest or declared target reaches gitlink"
            ):
                acquire.canonical_resolved_graph(metadata, **kwargs)

    def make_fake_git(
        self,
        directory: Path,
        root: Path,
        *,
        status: bytes = b"",
        flags: bytes = b"H Cargo.toml\0",
        index: bytes | None = None,
        head: bytes | None = None,
        attribute_output: bytes | None = None,
        blobs: dict[str, bytes] | None = None,
    ) -> Path:
        if index is None:
            object_id = acquire.git_blob_sha1((root / "Cargo.toml").read_bytes()).encode()
            index = b"100644 " + object_id + b" 0\tCargo.toml\0"
        if head is None:
            records: list[bytes] = []
            for record in index.split(b"\0"):
                if not record:
                    continue
                header, path = record.split(b"\t", 1)
                mode, object_id, stage = header.split(b" ")
                self.assertEqual(stage, b"0")
                object_type = b"commit" if mode == b"160000" else b"blob"
                records.append(mode + b" " + object_type + b" " + object_id + b"\t" + path)
            head = b"\0".join(records) + b"\0"
        responses = {
            "rev-parse --show-toplevel": str(root).encode(),
            "rev-parse HEAD": b"2" * 40,
            "rev-parse HEAD^{tree}": b"3" * 40,
            "status --porcelain=v2 -z --untracked-files=all --ignored=matching --ignore-submodules=all": status,
            "ls-files -v -z": flags,
            "ls-files -s -z": index,
            "ls-tree -r -z --full-tree HEAD": head,
        }
        if attribute_output is None:
            attribute_output = b"".join(
                b"Cargo.toml\0" + name + b"\0unspecified\0"
                for name in (
                    b"filter",
                    b"working-tree-encoding",
                    b"ident",
                    b"crlf",
                    b"text",
                    b"eol",
                )
            )
        responses[
            (
                "check-attr -z --source=HEAD filter working-tree-encoding "
                "ident crlf text eol -- Cargo.toml"
            )
        ] = attribute_output
        for object_id, value in (blobs or {}).items():
            responses[f"cat-file blob {object_id}"] = value
        encoded = {key: list(value) for key, value in responses.items()}
        return executable_script(
            directory / "fake-git",
            f"""
import json, sys
responses = json.loads({json.dumps(json.dumps(encoded))})
args = sys.argv[3:]
key = " ".join(args)
if key not in responses:
    print("unexpected fake-git command: " + key, file=sys.stderr)
    sys.exit(9)
sys.stdout.buffer.write(bytes(responses[key]))
""",
        )

    def test_fake_git_rejects_status_and_index_hiding_flags(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            base = Path(directory).resolve(strict=True)
            root = base / "repo"
            root.mkdir()
            (root / "Cargo.toml").write_text("", encoding="ascii")
            dirty_git = self.make_fake_git(base, root, status=b"? untracked\0")
            with self.assertRaises(acquire.AcquisitionError):
                acquire.GitRepository(dirty_git, root, "fixture").admit()
            dirty_git.unlink()
            hidden_git = self.make_fake_git(base, root, flags=b"h Cargo.toml\0")
            with self.assertRaises(acquire.AcquisitionError):
                acquire.GitRepository(hidden_git, root, "fixture").admit()

    def test_fake_git_rehashes_worktree_and_compares_complete_head_tree(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            base = Path(directory).resolve(strict=True)
            root = base / "repo"
            root.mkdir()
            manifest = root / "Cargo.toml"
            manifest.write_text("one\n", encoding="ascii")
            fake = self.make_fake_git(base, root)
            manifest.write_text("two\n", encoding="ascii")
            with self.assertRaisesRegex(acquire.AcquisitionError, "bytes differ from HEAD"):
                acquire.GitRepository(fake, root, "fixture").admit()

            fake.unlink()
            manifest.write_text("one\n", encoding="ascii")
            object_id = acquire.git_blob_sha1(manifest.read_bytes()).encode()
            index = b"100644 " + object_id + b" 0\tCargo.toml\0"
            other = b"9" * 40
            head = b"100644 blob " + other + b"\tCargo.toml\0"
            fake = self.make_fake_git(base, root, index=index, head=head)
            with self.assertRaisesRegex(acquire.AcquisitionError, "index entries differ"):
                acquire.GitRepository(fake, root, "fixture").admit()

    def test_fake_git_admits_only_exact_head_declared_crlf_checkout(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            base = Path(directory).resolve(strict=True)
            root = base / "repo"
            root.mkdir()
            manifest = root / "Cargo.toml"
            blob = b"[package]\nname = \"fixture\"\n"
            manifest.write_bytes(blob.replace(b"\n", b"\r\n"))
            object_id = acquire.git_blob_sha1(blob)
            index = f"100644 {object_id} 0\tCargo.toml\0".encode()
            attributes = b"".join(
                b"Cargo.toml\0" + name + b"\0" + value + b"\0"
                for name, value in (
                    (b"filter", b"unspecified"),
                    (b"working-tree-encoding", b"unspecified"),
                    (b"ident", b"unspecified"),
                    (b"crlf", b"unspecified"),
                    (b"text", b"set"),
                    (b"eol", b"crlf"),
                )
            )
            fake = self.make_fake_git(
                base,
                root,
                index=index,
                attribute_output=attributes,
                blobs={object_id: blob},
            )
            acquire.GitRepository(fake, root, "fixture").admit()

            manifest.write_bytes(b"[package]\r\nname = \"changed\"\r\n")
            with self.assertRaisesRegex(acquire.AcquisitionError, "bytes differ from HEAD"):
                acquire.GitRepository(fake, root, "fixture").admit()

            manifest.write_bytes(blob.replace(b"\n", b"\r\n"))
            filtered_attributes = attributes.replace(
                b"filter\0unspecified\0", b"filter\0set\0", 1
            )
            fake = self.make_fake_git(
                base,
                root,
                index=index,
                attribute_output=filtered_attributes,
                blobs={object_id: blob},
            )
            with self.assertRaisesRegex(acquire.AcquisitionError, "bytes differ from HEAD"):
                acquire.GitRepository(fake, root, "fixture").admit()

    def test_fake_git_requires_unreachable_gitlink_to_be_absent_or_empty(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            base = Path(directory).resolve(strict=True)
            root = base / "repo"
            root.mkdir()
            manifest = root / "Cargo.toml"
            manifest.write_text("", encoding="ascii")
            gitlink = root / "vendor" / "ibex"
            gitlink.mkdir(parents=True)
            (gitlink / "Cargo.toml").write_text("[package]\n", encoding="ascii")
            manifest_id = acquire.git_blob_sha1(manifest.read_bytes()).encode()
            gitlink_id = b"4" * 40
            index = (
                b"100644 "
                + manifest_id
                + b" 0\tCargo.toml\0"
                + b"160000 "
                + gitlink_id
                + b" 0\tvendor/ibex\0"
            )
            fake = self.make_fake_git(
                base,
                root,
                flags=b"H Cargo.toml\0H vendor/ibex\0",
                index=index,
            )
            repository = acquire.GitRepository(fake, root, "fixture")
            with self.assertRaisesRegex(acquire.AcquisitionError, "absent or empty"):
                repository.admit(allowed_gitlinks={"vendor/ibex"})

            (gitlink / "Cargo.toml").unlink()
            repository.admit(allowed_gitlinks={"vendor/ibex"})

    def test_fake_git_admits_safe_symlink_and_rejects_escape(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            base = Path(directory).resolve(strict=True)
            root = base / "repo"
            root.mkdir()
            (root / "Cargo.toml").write_text("", encoding="ascii")
            os.symlink("Cargo.toml", root / "safe")
            cargo_id = acquire.git_blob_sha1((root / "Cargo.toml").read_bytes()).encode()
            safe_id = acquire.git_blob_sha1(os.fsencode("Cargo.toml")).encode()
            index = (
                b"100644 " + cargo_id + b" 0\tCargo.toml\0"
                + b"120000 " + safe_id + b" 0\tsafe\0"
            )
            fake = self.make_fake_git(
                base,
                root,
                flags=b"H Cargo.toml\0H safe\0",
                index=index,
            )
            acquire.GitRepository(fake, root, "fixture").admit()
            fake.unlink()
            (root / "safe").unlink()
            outside = base / "outside"
            outside.write_text("outside", encoding="ascii")
            os.symlink("../outside", root / "safe")
            escape_id = acquire.git_blob_sha1(os.fsencode("../outside")).encode()
            escape_index = (
                b"100644 " + cargo_id + b" 0\tCargo.toml\0"
                + b"120000 " + escape_id + b" 0\tsafe\0"
            )
            fake = self.make_fake_git(
                base,
                root,
                flags=b"H Cargo.toml\0H safe\0",
                index=escape_index,
            )
            with self.assertRaises(acquire.AcquisitionError):
                acquire.GitRepository(fake, root, "fixture").admit()

    def test_fake_git_rejects_symlink_alias_of_gitlink_ancestor(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            base = Path(directory).resolve(strict=True)
            root = base / "repo"
            root.mkdir()
            manifest = root / "Cargo.toml"
            manifest.write_text("", encoding="ascii")
            (root / "vendor" / "ibex").mkdir(parents=True)
            os.symlink("vendor", root / "vendor-alias")
            manifest_id = acquire.git_blob_sha1(manifest.read_bytes()).encode()
            link_id = acquire.git_blob_sha1(os.fsencode("vendor")).encode()
            gitlink_id = b"4" * 40
            index = (
                b"100644 "
                + manifest_id
                + b" 0\tCargo.toml\0"
                + b"160000 "
                + gitlink_id
                + b" 0\tvendor/ibex\0"
                + b"120000 "
                + link_id
                + b" 0\tvendor-alias\0"
            )
            fake = self.make_fake_git(
                base,
                root,
                flags=b"H Cargo.toml\0H vendor/ibex\0H vendor-alias\0",
                index=index,
            )
            with self.assertRaisesRegex(acquire.AcquisitionError, "gitlink ancestor"):
                acquire.GitRepository(fake, root, "fixture").admit(
                    allowed_gitlinks={"vendor/ibex"}
                )

    def test_ambient_injection_is_rejected(self) -> None:
        acquire.reject_injection_environment({"PATH": "/bin", "LANG": "C"})
        for name in (
            "RUSTFLAGS",
            "CARGO_CACHE_RUSTC_INFO",
            "CARGO_TARGET_X86_64_LINKER",
            "SDKROOT",
            "PKG_CONFIG_PATH",
        ):
            with self.assertRaises(acquire.AcquisitionError):
                acquire.reject_injection_environment({name: "injected"})
        with self.assertRaisesRegex(
            acquire.AcquisitionError,
            "ambient build-injection environment is set: CPATH, LIBRARY_PATH, SDKROOT",
        ):
            acquire.reject_injection_environment(
                {
                    "CPATH": "/usr/local/include",
                    "LIBRARY_PATH": "/usr/local/lib",
                    "SDKROOT": "/xcode/MacOSX.sdk",
                }
            )


if __name__ == "__main__":
    unittest.main()
