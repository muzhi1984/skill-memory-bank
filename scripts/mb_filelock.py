"""File locks that import on Windows, where CPython has no ``fcntl``.

POSIX keeps ``flock``. Windows uses ``msvcrt.locking`` on a regular file.
Shared locks become exclusive there. A non-blocking conflict is raised as
``BlockingIOError`` so existing callers still map it to "writer busy".
Any other ``OSError`` (a directory handle, for example) propagates unchanged.
"""

from __future__ import annotations

import os

try:
    import fcntl as _fcntl
except ImportError:  # Windows CPython
    _fcntl = None

if _fcntl is not None:
    LOCK_SH = _fcntl.LOCK_SH
    LOCK_EX = _fcntl.LOCK_EX
    LOCK_NB = _fcntl.LOCK_NB
    LOCK_UN = _fcntl.LOCK_UN

    def flock(fd: int, operation: int) -> None:
        _fcntl.flock(fd, operation)

else:
    import msvcrt

    LOCK_SH = 1
    LOCK_EX = 2
    LOCK_NB = 4
    LOCK_UN = 8
    _HELD = 1
    # Non-blocking denial. EINVAL and other errors stay OSError.
    _BUSY = {13, 16, 33, 36}

    def flock(fd: int, operation: int) -> None:
        if operation & LOCK_UN:
            mode = msvcrt.LK_UNLCK
        elif operation & LOCK_NB:
            mode = msvcrt.LK_NBLCK
        else:
            mode = msvcrt.LK_LOCK
        try:
            os.lseek(fd, 0, os.SEEK_SET)
        except OSError:
            pass
        try:
            msvcrt.locking(fd, mode, _HELD)
        except OSError as exc:
            if operation & LOCK_NB and exc.errno in _BUSY:
                raise BlockingIOError(exc.errno or 0, "file lock unavailable") from exc
            raise
