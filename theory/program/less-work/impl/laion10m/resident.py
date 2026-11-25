#!/usr/bin/env python3
# How much of each index's files is in the page cache now (mincore over a read-only mapping; reads nothing, changes
# nothing). Light. usage: python3 -I resident.py INDEX [INDEX ...]   (a directory, or a name under /home/user/liminal-data/idx)
# Prints per index: vectors.bin, the codes (code*.bin, scal*.bin) and the rest, resident GB / total GB.
import ctypes
import ctypes.util
import mmap
import os
import sys

import numpy as np

IDX = "/home/user/liminal-data/idx"
PAGE = os.sysconf("SC_PAGE_SIZE")
_libc = ctypes.CDLL(ctypes.util.find_library("c"), use_errno=True)
_libc.mmap.restype = ctypes.c_void_p
_libc.mmap.argtypes = [ctypes.c_void_p, ctypes.c_size_t, ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_long]
_libc.munmap.argtypes = [ctypes.c_void_p, ctypes.c_size_t]
_libc.mincore.argtypes = [ctypes.c_void_p, ctypes.c_size_t, ctypes.c_void_p]


def resident_bytes(path):
    """(resident bytes, size) of a file."""
    size = os.path.getsize(path)
    if size == 0:
        return 0, 0
    fd = os.open(path, os.O_RDONLY)
    try:
        addr = _libc.mmap(None, size, mmap.PROT_READ, mmap.MAP_SHARED, fd, 0)
        if addr in (None, ctypes.c_void_p(-1).value):
            raise OSError(ctypes.get_errno(), f"mmap {path}")
        try:
            pages = (size + PAGE - 1) // PAGE
            vec = (ctypes.c_ubyte * pages)()
            if _libc.mincore(addr, size, vec) != 0:
                raise OSError(ctypes.get_errno(), f"mincore {path}")
            res = int((np.frombuffer(vec, np.uint8) & 1).sum())
        finally:
            _libc.munmap(addr, size)
    finally:
        os.close(fd)
    return min(res * PAGE, size), size


def report(index):
    d = index if os.path.isabs(index) else os.path.join(IDX, index)
    e = os.path.join(d, "encoded")
    acc = {"vectors": [0, 0], "codes": [0, 0], "rest": [0, 0]}
    for f in sorted(os.listdir(e)):
        r, s = resident_bytes(os.path.join(e, f))
        k = "vectors" if f == "vectors.bin" else "codes" if f.startswith(("code", "scal")) else "rest"
        acc[k][0] += r
        acc[k][1] += s
    return {k: (round(r / 1e9, 3), round(s / 1e9, 3)) for k, (r, s) in acc.items()}


if __name__ == "__main__":
    for ix in sys.argv[1:]:
        print(ix, " ".join(f"{k} {r:.2f}/{s:.2f} GB" for k, (r, s) in report(ix).items()))
