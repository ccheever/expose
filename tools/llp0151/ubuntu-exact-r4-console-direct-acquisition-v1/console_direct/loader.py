"""Deterministic renderer for the separately reviewed console loader."""

from __future__ import annotations

from dataclasses import dataclass
import shlex
from typing import Any, Mapping

from .common import PROFILE, UNCOMMISSIONED, canonical_bytes, require, sha256_bytes
from .schema import validate_run_config


# @ref LLP 0151#routine-successor-transaction-binding — The rendered command
# binds the exact fresh profile rather than reopening a predecessor.
# @ref LLP 0152#sealed-loader-contract — Config and source are separate sealed
# memfds; their independent argv pins select the bytes.
LOADER_SOURCE = r'''import sys
BUILD_DISABLED=True
if BUILD_DISABLED:
    raise SystemExit("HARD_DISABLED_HOST_STATIC_CANDIDATE_DO_NOT_EXECUTE")

import fcntl
import hashlib
import json
import os
import socket
import struct

FRAME_MAGIC=b"LLP0151R4FRAMEV1"
PAYLOAD_MAGIC=b"LLP0151R4SOURCE1"
PROFILE="llp0151-r4-console-direct-read-only-acquisition-a1-v1"
SEALS=(
    fcntl.F_SEAL_WRITE
    | fcntl.F_SEAL_GROW
    | fcntl.F_SEAL_SHRINK
    | fcntl.F_SEAL_SEAL
)

def fail(message):
    raise SystemExit("LOADER_FAIL:"+message)

def exact(sock,count):
    if type(count) is not int or count < 0:
        fail("count")
    parts=[]
    left=count
    while left:
        block=sock.recv(left)
        if not block:
            fail("short")
        parts.append(block)
        left-=len(block)
    return b"".join(parts)

def canonical(value):
    return json.dumps(
        value,
        allow_nan=False,
        ensure_ascii=True,
        separators=(",",":"),
        sort_keys=True,
    ).encode("ascii")

def frame(channel,kind,sequence,value):
    body=canonical(value)
    return FRAME_MAGIC+bytes((channel,kind))+struct.pack(">IQ",sequence,len(body))+body

def receive_frame(sock,channel,kind,sequence,maximum):
    header=exact(sock,30)
    if (
        header[:16] != FRAME_MAGIC
        or header[16] != channel
        or header[17] != kind
        or struct.unpack(">I",header[18:22])[0] != sequence
    ):
        fail("frame")
    length=struct.unpack(">Q",header[22:30])[0]
    if length < 1 or length > maximum:
        fail("frame-size")
    raw=exact(sock,length)
    try:
        value=json.loads(raw.decode("ascii"))
    except Exception:
        fail("frame-json")
    if canonical(value) != raw:
        fail("frame-canonical")
    return value

def sealed(name,raw):
    fd=os.memfd_create(name,os.MFD_CLOEXEC|os.MFD_ALLOW_SEALING)
    offset=0
    while offset < len(raw):
        wrote=os.write(fd,raw[offset:])
        if wrote <= 0:
            fail("memfd-write")
        offset+=wrote
    if os.lseek(fd,0,os.SEEK_SET) != 0:
        fail("memfd-seek")
    fcntl.fcntl(fd,fcntl.F_ADD_SEALS,SEALS)
    if fcntl.fcntl(fd,fcntl.F_GET_SEALS) != SEALS:
        fail("memfd-seals")
    observed=b""
    while len(observed) < len(raw):
        block=os.read(fd,len(raw)-len(observed))
        if not block:
            fail("memfd-read")
        observed+=block
    if os.read(fd,1) != b"":
        fail("memfd-trailing")
    return fd,observed

argv=sys.argv
if len(argv) != 14 or argv[1] != "--":
    fail("argv")
(
    marker,profile,run_label,address,port_text,nonce,bearer,
    config_size_text,config_sha,source_size_text,source_sha
)=argv[2:13]
if (
    marker != "LLP0151-R4-CONSOLE-DIRECT-LOADER-V1"
    or profile != PROFILE
    or "UNCOMMISSIONED_" in " ".join(argv)
):
    fail("commissioning")
try:
    port=int(port_text,10)
    config_size=int(config_size_text,10)
    source_size=int(source_size_text,10)
except ValueError:
    fail("decimal")
if not (1 <= port <= 65535 and config_size > 0 and source_size > 0):
    fail("bounds")

sock=socket.socket(socket.AF_INET,socket.SOCK_STREAM|socket.SOCK_CLOEXEC)
sock.settimeout(60.0)
sock.connect((address,port))
if sock.getpeername() != (address,port):
    fail("peer")
hello={
    "profile":profile,
    "run_label":run_label,
    "source_channel_bearer":bearer,
    "source_channel_nonce":nonce,
}
sock.sendall(frame(1,1,1,hello))
sock.shutdown(socket.SHUT_WR)
accepted=receive_frame(sock,1,2,1,4096)
if accepted != {"hello_identity":hashlib.sha256(canonical(hello)).hexdigest()}:
    fail("hello-ack")
if exact(sock,16) != PAYLOAD_MAGIC:
    fail("payload-magic")
config_raw=exact(sock,config_size)
source_raw=exact(sock,source_size)
if sock.recv(1) != b"":
    fail("payload-trailing")
sock.close()

config_fd,config_same_fd=sealed("llp0152-run-config-v1",config_raw)
source_fd,source_same_fd=sealed("llp0152-verifier-source-v1",source_raw)
if hashlib.sha256(config_same_fd).hexdigest() != config_sha:
    fail("config-hash")
if hashlib.sha256(source_same_fd).hexdigest() != source_sha:
    fail("source-hash")
try:
    config=json.loads(config_same_fd.decode("ascii"))
except Exception:
    fail("config-json")
if canonical(config)+b"\n" != config_same_fd:
    fail("config-canonical")
code=compile(
    source_same_fd,
    "<llp0152-sealed-verifier-source>",
    "exec",
    flags=0,
    dont_inherit=True,
    optimize=2,
)
namespace={
    "__builtins__":__builtins__,
    "__name__":"__llp0152_console_verifier__",
    "RUN_CONFIG":config,
    "RUN_CONFIG_RAW":config_same_fd,
    "RUN_CONFIG_FD":config_fd,
    "VERIFIER_SOURCE_FD":source_fd,
    "VERIFIER_SOURCE_RAW":source_same_fd,
}
exec(code,namespace,namespace)
'''


@dataclass(frozen=True)
class LoaderRender:
    argv: tuple[str, ...]
    argv_nul_sha256: str
    displayed_command: str
    displayed_command_sha256: str
    loader_source_sha256: str
    loader_source_size: int
    mode: str

    def record(self) -> dict[str, Any]:
        return {
            "argv_nul_sha256": self.argv_nul_sha256,
            "displayed_command_sha256": self.displayed_command_sha256,
            "loader_source_sha256": self.loader_source_sha256,
            "loader_source_size": self.loader_source_size,
            "mode": self.mode,
        }


def render_static_preview(config: Mapping[str, Any], run_label: str) -> LoaderRender:
    """Render an exact, visibly uncommissioned command that cannot execute."""

    validate_run_config(config, commissioned=False)
    require(
        isinstance(run_label, str)
        and run_label.startswith(f"{UNCOMMISSIONED}_RUN_")
        and len(run_label) <= 256,
        "static run label differs",
    )
    source_endpoint = config["channel_endpoints_and_deadlines"]["channels"]["source"]
    runtime = config["loader_and_runtime_contract"]
    argv = (
        "/usr/bin/python3.12",
        "-B",
        "-I",
        "-S",
        "-X",
        "dev",
        "-W",
        "error",
        "-c",
        LOADER_SOURCE,
        "--",
        "LLP0151-R4-CONSOLE-DIRECT-LOADER-V1",
        PROFILE,
        run_label,
        source_endpoint["address"],
        str(source_endpoint["port"]),
        source_endpoint["nonce"],
        source_endpoint["bearer"],
        str(runtime["config_pin"]["size"]),
        runtime["config_pin"]["sha256"],
        str(runtime["source_pin"]["size"]),
        runtime["source_pin"]["sha256"],
    )
    displayed = shlex.join(argv)
    argv_nul = b"\x00".join(item.encode("utf-8") for item in argv)
    loader_raw = LOADER_SOURCE.encode("utf-8")
    return LoaderRender(
        argv=argv,
        argv_nul_sha256=sha256_bytes(argv_nul),
        displayed_command=displayed,
        displayed_command_sha256=sha256_bytes(displayed.encode("utf-8")),
        loader_source_sha256=sha256_bytes(loader_raw),
        loader_source_size=len(loader_raw),
        mode="NON_EXECUTABLE_STATIC_PREVIEW_WITH_SENTINELS",
    )


def renderer_identity() -> dict[str, Any]:
    raw = LOADER_SOURCE.encode("utf-8")
    return {
        "loader_source": {"sha256": sha256_bytes(raw), "size": len(raw)},
        "profile": PROFILE,
        "schema": "llp0152-loader-template-identity-v1",
        "source_literal_hard_disabled": "BUILD_DISABLED=True" in LOADER_SOURCE,
        "source_template_shape_sha256": sha256_bytes(
            canonical_bytes(
                {
                    "argv_prefix": [
                        "/usr/bin/python3.12",
                        "-B",
                        "-I",
                        "-S",
                        "-X",
                        "dev",
                        "-W",
                        "error",
                        "-c",
                    ],
                    "marker": "LLP0151-R4-CONSOLE-DIRECT-LOADER-V1",
                    "profile": PROFILE,
                }
            )
        ),
    }
