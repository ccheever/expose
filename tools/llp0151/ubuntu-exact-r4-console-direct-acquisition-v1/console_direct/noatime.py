"""Mandatory no-atime, no-follow fd traversal for credited roots."""

from __future__ import annotations

import ctypes
import errno
import fcntl
import os
from pathlib import PurePosixPath
import stat
import sys
from dataclasses import dataclass
from typing import Any, Protocol

from .common import CandidateError, require, sha256_bytes


O_NOATIME = getattr(os, "O_NOATIME", 0)
O_CLOEXEC = getattr(os, "O_CLOEXEC", 0)
O_DIRECTORY = getattr(os, "O_DIRECTORY", 0)
O_NOFOLLOW = getattr(os, "O_NOFOLLOW", 0)
RESOLVE_NO_XDEV = 0x01
RESOLVE_NO_MAGICLINKS = 0x02
RESOLVE_BENEATH = 0x08
REQUIRED_RESOLVE = RESOLVE_BENEATH | RESOLVE_NO_MAGICLINKS | RESOLVE_NO_XDEV
SYS_OPENAT2 = 437


class TraversalError(CandidateError):
    """A root, read, atime, mount, or resource invariant differed."""


def _need(condition: bool, message: str) -> None:
    if not condition:
        raise TraversalError(message)


@dataclass(frozen=True)
class EntryMetadata:
    dev: int
    ino: int
    mode: int
    nlink: int
    uid: int
    gid: int
    rdev: int
    size: int
    atime_ns: int
    mtime_ns: int
    ctime_ns: int

    @classmethod
    def from_stat(cls, value: os.stat_result) -> "EntryMetadata":
        return cls(
            dev=value.st_dev,
            ino=value.st_ino,
            mode=value.st_mode,
            nlink=value.st_nlink,
            uid=value.st_uid,
            gid=value.st_gid,
            rdev=value.st_rdev,
            size=value.st_size,
            atime_ns=value.st_atime_ns,
            mtime_ns=value.st_mtime_ns,
            ctime_ns=value.st_ctime_ns,
        )

    def record(self) -> dict[str, int]:
        return {
            "atime_ns": self.atime_ns,
            "ctime_ns": self.ctime_ns,
            "dev": self.dev,
            "gid": self.gid,
            "ino": self.ino,
            "mode": self.mode,
            "mtime_ns": self.mtime_ns,
            "nlink": self.nlink,
            "rdev": self.rdev,
            "size": self.size,
            "uid": self.uid,
        }


class TraversalBackend(Protocol):
    def open_root(self, absolute_path: str) -> int:
        ...

    def close(self, descriptor: int) -> None:
        ...

    def metadata(self, descriptor: int) -> EntryMetadata:
        ...

    def list_names(self, directory_fd: int) -> tuple[str, ...]:
        ...

    def child_metadata(self, directory_fd: int, name: str) -> EntryMetadata:
        ...

    def open_child_directory(self, directory_fd: int, name: str) -> int:
        ...

    def read_regular(
        self,
        directory_fd: int,
        name: str,
        maximum: int,
    ) -> tuple[bytes, EntryMetadata]:
        ...

    def xattr_names(self, directory_fd: int, name: str) -> tuple[str, ...]:
        ...


class _OpenHow(ctypes.Structure):
    _fields_ = [
        ("flags", ctypes.c_uint64),
        ("mode", ctypes.c_uint64),
        ("resolve", ctypes.c_uint64),
    ]


class LinuxNoAtimeBackend:
    """Linux implementation; it never enumerates a directory by path."""

    def __init__(self) -> None:
        _need(sys.platform.startswith("linux"), "Linux openat2 is unavailable")
        _need(O_NOATIME != 0 and O_DIRECTORY != 0, "required open flags unavailable")
        self._libc = ctypes.CDLL(None, use_errno=True)

    def _openat2(self, directory_fd: int, name: str, flags: int) -> int:
        _need(
            isinstance(name, str)
            and name not in {"", ".", ".."}
            and "/" not in name
            and "\x00" not in name,
            "openat2 child name differs",
        )
        encoded = os.fsencode(name)
        how = _OpenHow(flags=flags, mode=0, resolve=REQUIRED_RESOLVE)
        result = self._libc.syscall(
            ctypes.c_long(SYS_OPENAT2),
            ctypes.c_int(directory_fd),
            ctypes.c_char_p(encoded),
            ctypes.byref(how),
            ctypes.sizeof(how),
        )
        if result < 0:
            error = ctypes.get_errno()
            raise TraversalError(
                f"openat2 failed for child ({errno.errorcode.get(error, error)})"
            )
        descriptor = int(result)
        self._require_noatime(descriptor)
        return descriptor

    @staticmethod
    def _require_noatime(descriptor: int) -> None:
        flags = fcntl.fcntl(descriptor, fcntl.F_GETFL)
        _need(flags & O_NOATIME == O_NOATIME, "O_NOATIME was cleared")
        _need(flags & O_NOFOLLOW == O_NOFOLLOW, "O_NOFOLLOW was cleared")

    def open_root(self, absolute_path: str) -> int:
        # @ref LLP 0152#no-atime-observation — The absolute locator is reduced
        # to no-follow dirfd steps; credited enumeration never reuses its path.
        path = PurePosixPath(absolute_path)
        _need(
            path.is_absolute()
            and str(path) == absolute_path
            and path.parts not in {(), ("/",)},
            "credited root path differs",
        )
        parent_flags = os.O_RDONLY | O_DIRECTORY | O_NOFOLLOW | O_CLOEXEC | O_NOATIME
        descriptor = os.open("/", parent_flags)
        self._require_noatime(descriptor)
        try:
            for component in path.parts[1:]:
                child = self._openat2(descriptor, component, parent_flags)
                os.close(descriptor)
                descriptor = child
            metadata = os.fstat(descriptor)
            _need(stat.S_ISDIR(metadata.st_mode), "credited root is not a directory")
            return descriptor
        except BaseException:
            os.close(descriptor)
            raise

    def close(self, descriptor: int) -> None:
        os.close(descriptor)

    def metadata(self, descriptor: int) -> EntryMetadata:
        return EntryMetadata.from_stat(os.fstat(descriptor))

    def list_names(self, directory_fd: int) -> tuple[str, ...]:
        before = self.metadata(directory_fd)
        duplicate = os.dup(directory_fd)
        try:
            self._require_noatime(duplicate)
            with os.scandir(duplicate) as iterator:
                names = [entry.name for entry in iterator]
        finally:
            os.close(duplicate)
        after = self.metadata(directory_fd)
        _need(before == after, "directory identity/atime changed during enumeration")
        _validate_names(names)
        return tuple(sorted(names))

    def child_metadata(self, directory_fd: int, name: str) -> EntryMetadata:
        _validate_names([name])
        return EntryMetadata.from_stat(
            os.stat(name, dir_fd=directory_fd, follow_symlinks=False)
        )

    def open_child_directory(self, directory_fd: int, name: str) -> int:
        flags = os.O_RDONLY | O_DIRECTORY | O_NOFOLLOW | O_CLOEXEC | O_NOATIME
        descriptor = self._openat2(directory_fd, name, flags)
        metadata = os.fstat(descriptor)
        _need(stat.S_ISDIR(metadata.st_mode), "child directory type differs")
        return descriptor

    def read_regular(
        self,
        directory_fd: int,
        name: str,
        maximum: int,
    ) -> tuple[bytes, EntryMetadata]:
        _need(type(maximum) is int and maximum >= 0, "file bound differs")
        flags = os.O_RDONLY | O_NOFOLLOW | O_CLOEXEC | O_NOATIME
        descriptor = self._openat2(directory_fd, name, flags)
        try:
            before = EntryMetadata.from_stat(os.fstat(descriptor))
            _need(stat.S_ISREG(before.mode), "opened child is not regular")
            _need(before.size <= maximum, "file size exceeds bound")
            chunks: list[bytes] = []
            remaining = maximum + 1
            while remaining:
                block = os.read(descriptor, min(65_536, remaining))
                if not block:
                    break
                chunks.append(block)
                remaining -= len(block)
            raw = b"".join(chunks)
            after = EntryMetadata.from_stat(os.fstat(descriptor))
            _need(
                len(raw) == before.size
                and len(raw) <= maximum
                and before == after,
                "same-fd file identity/atime changed",
            )
            return raw, before
        finally:
            os.close(descriptor)

    def xattr_names(self, directory_fd: int, name: str) -> tuple[str, ...]:
        # Open the object no-follow/no-atime and use the fd form. A symlink's
        # xattrs are not credited post-authority by this first tranche.
        metadata = self.child_metadata(directory_fd, name)
        _need(not stat.S_ISLNK(metadata.mode), "post-authority symlink xattr read")
        flags = os.O_RDONLY | O_NOFOLLOW | O_CLOEXEC | O_NOATIME
        if stat.S_ISDIR(metadata.mode):
            flags |= O_DIRECTORY
        descriptor = self._openat2(directory_fd, name, flags)
        try:
            values = os.listxattr(descriptor)
            _validate_names(values, allow_dots=True)
            return tuple(sorted(values))
        finally:
            os.close(descriptor)


def _validate_names(names: list[str], *, allow_dots: bool = False) -> None:
    _need(len(names) == len(set(names)), "directory names are not unique")
    for name in names:
        _need(isinstance(name, str), "directory name type differs")
        try:
            name.encode("ascii")
        except UnicodeEncodeError as exc:
            raise TraversalError("directory name is not ASCII") from exc
        _need(
            name not in {"", ".", ".."}
            and "/" not in name
            and "\x00" not in name
            and (allow_dots or name not in {".", ".."}),
            "directory name differs",
        )


@dataclass(frozen=True)
class TreeBounds:
    maximum_entries: int
    maximum_file_bytes: int
    maximum_total_bytes: int

    def validate(self) -> None:
        _need(type(self.maximum_entries) is int and self.maximum_entries >= 1, "entry cap")
        _need(type(self.maximum_file_bytes) is int and self.maximum_file_bytes >= 0, "file cap")
        _need(type(self.maximum_total_bytes) is int and self.maximum_total_bytes >= 0, "tree cap")


class NoAtimeTreeWalker:
    """Backend-neutral traversal used by both Linux and adversarial fakes."""

    def __init__(self, backend: TraversalBackend, bounds: TreeBounds) -> None:
        bounds.validate()
        self.backend = backend
        self.bounds = bounds
        self.entries = 0
        self.total_bytes = 0

    def snapshot(self, absolute_root: str) -> dict[str, Any]:
        self.entries = 0
        self.total_bytes = 0
        root_fd = self.backend.open_root(absolute_root)
        try:
            root_before = self.backend.metadata(root_fd)
            _need(stat.S_ISDIR(root_before.mode), "root type differs")
            records: list[dict[str, Any]] = []
            self._visit_directory(root_fd, "", records)
            root_after = self.backend.metadata(root_fd)
            _need(root_before == root_after, "root identity/atime changed")
        finally:
            self.backend.close(root_fd)
        return {
            "entries": self.entries,
            "records": records,
            "root": absolute_root,
            "root_metadata": root_before.record(),
            "total_file_bytes": self.total_bytes,
        }

    def _count(self, size: int = 0) -> None:
        self.entries += 1
        self.total_bytes += size
        _need(self.entries <= self.bounds.maximum_entries, "tree entry cap exceeded")
        _need(self.total_bytes <= self.bounds.maximum_total_bytes, "tree byte cap exceeded")

    def _visit_directory(
        self,
        directory_fd: int,
        relative: str,
        records: list[dict[str, Any]],
    ) -> None:
        before = self.backend.metadata(directory_fd)
        names_first = self.backend.list_names(directory_fd)
        for name in names_first:
            metadata = self.backend.child_metadata(directory_fd, name)
            child_relative = f"{relative}/{name}" if relative else name
            if stat.S_ISDIR(metadata.mode):
                self._count()
                child_fd = self.backend.open_child_directory(directory_fd, name)
                try:
                    opened = self.backend.metadata(child_fd)
                    _need(opened == metadata, "directory locator/open identity changed")
                    records.append(
                        {
                            "metadata": metadata.record(),
                            "path": child_relative,
                            "type": "directory",
                            "xattr_names": list(
                                self.backend.xattr_names(directory_fd, name)
                            ),
                        }
                    )
                    self._visit_directory(child_fd, child_relative, records)
                finally:
                    self.backend.close(child_fd)
            elif stat.S_ISREG(metadata.mode):
                raw, opened = self.backend.read_regular(
                    directory_fd,
                    name,
                    self.bounds.maximum_file_bytes,
                )
                _need(opened == metadata, "file locator/open identity changed")
                self._count(len(raw))
                records.append(
                    {
                        "metadata": metadata.record(),
                        "path": child_relative,
                        "sha256": sha256_bytes(raw),
                        "type": "regular",
                        "xattr_names": list(
                            self.backend.xattr_names(directory_fd, name)
                        ),
                    }
                )
            elif stat.S_ISLNK(metadata.mode):
                self._count()
                records.append(
                    {
                        "claim": "METADATA_ONLY_PREBOUNDARY_TARGET_NOT_REREAD",
                        "metadata": metadata.record(),
                        "path": child_relative,
                        "type": "symlink",
                    }
                )
            else:
                raise TraversalError("unsupported object type in credited tree")
        names_second = self.backend.list_names(directory_fd)
        after = self.backend.metadata(directory_fd)
        _need(names_first == names_second, "directory names changed between enumerations")
        _need(before == after, "directory identity/atime changed")
