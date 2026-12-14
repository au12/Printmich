"""Keeping Printmich's memory flat between prints.

Rendering a 13×19 at 600 dpi touches hundreds of megabytes for a few seconds. None of it
needs to stay afterwards, but two things kept it anyway:

* libvips' operation cache holds up to 100 MB of recent pixel buffers. Printmich never
  repeats an operation on the same image, so the cache only ever costs memory.
* glibc's malloc gives each of libvips' worker threads its own arena and rarely hands freed
  memory back to the system, so the container kept its biggest render's footprint forever
  and crept up with every print.

The Docker image loads jemalloc, which returns freed memory on its own within seconds;
:func:`release` also purges it explicitly after each job. Elsewhere (running from source on
glibc) :func:`release` asks glibc to trim instead.
"""
from __future__ import annotations

import ctypes
import ctypes.util
import logging
import os

log = logging.getLogger("printmich.memory")

# libvips sizes its thread pool to the CPU count. A 32-thread Unraid box gets 32 render
# threads, each with its own buffers, for no real speed-up on one photo at a time.
DEFAULT_VIPS_THREADS = 4


def configure() -> None:
    """Call once before rendering anything."""
    import pyvips

    pyvips.cache_set_max(0)
    pyvips.cache_set_max_mem(0)
    if _mallctl is not None:
        # jemalloc's purging thread. Started here rather than through MALLOC_CONF, which would
        # start it in the entrypoint's setpriv (as root) and make that abort on the uid switch.
        on = ctypes.c_bool(True)
        if _mallctl(b"background_thread", None, None, ctypes.byref(on), ctypes.sizeof(on)) != 0:
            log.debug("memory: couldn't start jemalloc's background thread")
    if not os.environ.get("VIPS_CONCURRENCY"):
        threads = min(DEFAULT_VIPS_THREADS, os.cpu_count() or DEFAULT_VIPS_THREADS)
        try:
            pyvips.vips_lib.vips_concurrency_set(threads)
        except AttributeError:  # pragma: no cover - very old libvips
            pass
    log.info("memory: %s allocator, %s libvips threads, libvips cache off", allocator(), vips_threads())


def vips_threads() -> int | None:
    import pyvips

    try:
        return int(pyvips.vips_lib.vips_concurrency_get())
    except AttributeError:  # pragma: no cover
        return None


def _detect_allocator() -> str:
    try:
        with open("/proc/self/maps") as fh:
            if "jemalloc" in fh.read():
                return "jemalloc"
    except OSError:
        pass
    return "system"


_ALLOCATOR = _detect_allocator()


def allocator() -> str:
    return _ALLOCATOR


_trim = None
_mallctl = None
# MALLCTL_ARENAS_ALL: "every arena" in jemalloc's mallctl names
_PURGE_ALL = b"arena.4096.purge"
if _ALLOCATOR == "jemalloc":
    try:
        _mallctl = ctypes.CDLL(None).mallctl
        _mallctl.argtypes = [ctypes.c_char_p, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_size_t]
        _mallctl.restype = ctypes.c_int
    except (OSError, AttributeError):
        _mallctl = None
elif _ALLOCATOR == "system":
    try:
        _libc = ctypes.CDLL(ctypes.util.find_library("c") or "libc.so.6")
        _trim = _libc.malloc_trim
        _trim.argtypes = [ctypes.c_size_t]
    except (OSError, AttributeError):  # not glibc (musl, macOS): nothing to trim
        _trim = None


def release() -> None:
    """Hand memory freed by a render back to the system."""
    if _mallctl is not None:
        _mallctl(_PURGE_ALL, None, None, None, 0)
    elif _trim is not None:
        _trim(0)


def rss_mb() -> float | None:
    """Resident memory of this process, for the diagnostics page."""
    try:
        with open("/proc/self/status") as fh:
            for line in fh:
                if line.startswith("VmRSS:"):
                    return round(int(line.split()[1]) / 1024, 1)
    except OSError:
        pass
    return None
