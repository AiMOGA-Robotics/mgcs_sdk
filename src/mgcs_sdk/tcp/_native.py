"""ctypes 封装 libmgcs_proto.so（组包 / 拆包 / 粘包切帧 / AES-GCM）。"""

from __future__ import annotations

import ctypes
import json
import platform
import sys
from pathlib import Path
from typing import Any, Optional

from mgcs_sdk.exceptions import MGCSProtocolError

MGCS_OK = 0
MGCS_ERR_BUF = -2


class _MgcsCodec(ctypes.Structure):
    pass


class _MgcsFrameBuf(ctypes.Structure):
    pass


_lib: Optional[ctypes.CDLL] = None


def _native_plat_tag() -> Optional[str]:
    """sys.platform + machine → linux-x86_64 / linux-aarch64（其它返回 None）。"""
    if sys.platform.startswith("linux"):
        mach = platform.machine().lower()
        if mach in ("x86_64", "amd64"):
            return "linux-x86_64"
        if mach in ("aarch64", "arm64"):
            return "linux-aarch64"
    return None


def _candidate_paths() -> list[Path]:
    here = Path(__file__).resolve().parent
    lib_root = here / "lib"
    names = ("libmgcs_proto.so", "libmgcs_proto.dylib", "mgcs_proto.dll")
    paths: list[Path] = []
    plat = _native_plat_tag()
    # 优先：tcp/lib/<plat>/；兼容旧布局：tcp/lib/ 扁平路径
    for name in names:
        if plat is not None:
            paths.append(lib_root / plat / name)
        paths.append(lib_root / name)
        paths.append(here / name)
    repo_root = here.parents[3]
    for build_dir_name in (
        f"build-{plat}" if plat else None,
        "build",
    ):
        if not build_dir_name:
            continue
        repo_native = repo_root / "native" / build_dir_name
        if repo_native.is_dir():
            paths.extend(sorted(repo_native.glob("libmgcs_proto.so*")))
    return paths


def _load_lib() -> ctypes.CDLL:
    global _lib
    if _lib is not None:
        return _lib

    last_err: Optional[BaseException] = None
    lib: Optional[ctypes.CDLL] = None
    for path in _candidate_paths():
        if not path.is_file():
            continue
        try:
            lib = ctypes.CDLL(str(path))
            break
        except OSError as e:
            last_err = e
            continue
    if lib is None:
        plat = _native_plat_tag() or f"{sys.platform}/{platform.machine()}"
        native_dir = Path(__file__).resolve().parents[3] / "native"
        hint = (
            f"libmgcs_proto.so not found for platform '{plat}'. "
            f"Host build: `bash {native_dir / 'build.sh'}`; "
            f"ARM via Docker: `bash {native_dir / 'docker_build.sh'}`"
        )
        raise MGCSProtocolError(hint) from last_err

    lib.mgcs_codec_create.restype = ctypes.POINTER(_MgcsCodec)
    lib.mgcs_codec_create.argtypes = []
    lib.mgcs_codec_destroy.restype = None
    lib.mgcs_codec_destroy.argtypes = [ctypes.POINTER(_MgcsCodec)]
    lib.mgcs_proto_version.restype = ctypes.c_char_p
    lib.mgcs_proto_version.argtypes = []

    lib.mgcs_pack.restype = ctypes.c_int
    lib.mgcs_pack.argtypes = [
        ctypes.POINTER(_MgcsCodec),
        ctypes.c_char_p,
        ctypes.c_int,
        ctypes.c_char_p,
        ctypes.POINTER(ctypes.c_uint8),
        ctypes.c_size_t,
        ctypes.POINTER(ctypes.c_size_t),
    ]

    lib.mgcs_unpack.restype = ctypes.c_int
    lib.mgcs_unpack.argtypes = [
        ctypes.POINTER(_MgcsCodec),
        ctypes.POINTER(ctypes.c_uint8),
        ctypes.c_size_t,
        ctypes.c_char_p,
        ctypes.c_size_t,
        ctypes.POINTER(ctypes.c_size_t),
    ]

    lib.mgcs_validate.restype = ctypes.c_int
    lib.mgcs_validate.argtypes = [ctypes.POINTER(ctypes.c_uint8), ctypes.c_size_t]

    lib.mgcs_framebuf_create.restype = ctypes.POINTER(_MgcsFrameBuf)
    lib.mgcs_framebuf_create.argtypes = []
    lib.mgcs_framebuf_destroy.restype = None
    lib.mgcs_framebuf_destroy.argtypes = [ctypes.POINTER(_MgcsFrameBuf)]
    lib.mgcs_framebuf_feed.restype = ctypes.c_int
    lib.mgcs_framebuf_feed.argtypes = [
        ctypes.POINTER(_MgcsFrameBuf),
        ctypes.POINTER(ctypes.c_uint8),
        ctypes.c_size_t,
    ]
    lib.mgcs_framebuf_pop.restype = ctypes.c_int
    lib.mgcs_framebuf_pop.argtypes = [
        ctypes.POINTER(_MgcsFrameBuf),
        ctypes.POINTER(ctypes.c_uint8),
        ctypes.c_size_t,
        ctypes.POINTER(ctypes.c_size_t),
    ]

    _lib = lib
    return lib


def native_version() -> str:
    lib = _load_lib()
    v = lib.mgcs_proto_version()
    return v.decode("utf-8") if v else ""


class NativeCodec:
    """对 libmgcs_proto 编解码的薄封装。"""

    def __init__(self) -> None:
        self._lib = _load_lib()
        self._codec = self._lib.mgcs_codec_create()
        if not self._codec:
            raise MGCSProtocolError("mgcs_codec_create failed")

    def close(self) -> None:
        if getattr(self, "_codec", None):
            self._lib.mgcs_codec_destroy(self._codec)
            self._codec = None

    def __del__(self) -> None:
        try:
            self.close()
        except Exception:
            pass

    def pack(self, payload: dict[str, Any], *, device_id: str = "sdk", message_type: int = 0) -> bytes:
        raw_json = json.dumps(payload, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
        cap = len(raw_json) + 256
        buf = (ctypes.c_uint8 * cap)()
        out_len = ctypes.c_size_t(0)
        rc = self._lib.mgcs_pack(
            self._codec,
            raw_json,
            int(message_type),
            device_id.encode("utf-8"),
            buf,
            cap,
            ctypes.byref(out_len),
        )
        if rc == MGCS_ERR_BUF:
            cap = max(out_len.value + 64, cap * 2)
            buf = (ctypes.c_uint8 * cap)()
            out_len = ctypes.c_size_t(0)
            rc = self._lib.mgcs_pack(
                self._codec,
                raw_json,
                int(message_type),
                device_id.encode("utf-8"),
                buf,
                cap,
                ctypes.byref(out_len),
            )
        if rc != MGCS_OK:
            raise MGCSProtocolError(f"mgcs_pack failed: code={rc}")
        return bytes(buf[: out_len.value])

    def unpack(self, frame: bytes) -> dict[str, Any]:
        if not frame:
            raise MGCSProtocolError("empty frame")
        arr = (ctypes.c_uint8 * len(frame)).from_buffer_copy(frame)
        json_cap = max(len(frame), 256)
        json_buf = ctypes.create_string_buffer(json_cap)
        json_len = ctypes.c_size_t(0)
        rc = self._lib.mgcs_unpack(
            self._codec,
            arr,
            len(frame),
            json_buf,
            json_cap,
            ctypes.byref(json_len),
        )
        if rc == MGCS_ERR_BUF:
            json_cap = len(frame) + 4096
            json_buf = ctypes.create_string_buffer(json_cap)
            json_len = ctypes.c_size_t(0)
            rc = self._lib.mgcs_unpack(
                self._codec,
                arr,
                len(frame),
                json_buf,
                json_cap,
                ctypes.byref(json_len),
            )
        if rc != MGCS_OK:
            raise MGCSProtocolError(f"mgcs_unpack failed: code={rc}")
        text = json_buf.raw[: json_len.value].decode("utf-8")
        try:
            return json.loads(text)
        except json.JSONDecodeError as e:
            raise MGCSProtocolError(f"invalid json payload: {e}") from e

    def validate(self, frame: bytes) -> bool:
        if not frame:
            return False
        arr = (ctypes.c_uint8 * len(frame)).from_buffer_copy(frame)
        return bool(self._lib.mgcs_validate(arr, len(frame)))


class NativeFrameBuffer:
    """粘包切帧（逻辑在 so 内）。"""

    def __init__(self) -> None:
        self._lib = _load_lib()
        self._fb = self._lib.mgcs_framebuf_create()
        if not self._fb:
            raise MGCSProtocolError("mgcs_framebuf_create failed")

    def close(self) -> None:
        if getattr(self, "_fb", None):
            self._lib.mgcs_framebuf_destroy(self._fb)
            self._fb = None

    def __del__(self) -> None:
        try:
            self.close()
        except Exception:
            pass

    def feed(self, data: bytes) -> list[bytes]:
        if not data:
            return []
        arr = (ctypes.c_uint8 * len(data)).from_buffer_copy(data)
        rc = self._lib.mgcs_framebuf_feed(self._fb, arr, len(data))
        if rc != MGCS_OK:
            raise MGCSProtocolError(f"mgcs_framebuf_feed failed: code={rc}")

        frames: list[bytes] = []
        cap = 65536
        while True:
            buf = (ctypes.c_uint8 * cap)()
            out_len = ctypes.c_size_t(0)
            prc = self._lib.mgcs_framebuf_pop(self._fb, buf, cap, ctypes.byref(out_len))
            if prc == 0:
                break
            if prc == MGCS_ERR_BUF:
                cap = max(out_len.value + 64, cap * 2)
                continue
            if prc < 0:
                raise MGCSProtocolError(f"mgcs_framebuf_pop failed: code={prc}")
            frames.append(bytes(buf[: out_len.value]))
        return frames
