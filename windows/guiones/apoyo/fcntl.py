"""fcntl.flock para Windows (los guiones de la colección lo usan solo como candado entre procesos)."""
import msvcrt
import time

LOCK_SH, LOCK_EX, LOCK_NB, LOCK_UN = 1, 2, 4, 8


def flock(f, que):
    d = f if isinstance(f, int) else f.fileno()
    if que & LOCK_UN:
        msvcrt.locking(d, msvcrt.LK_UNLCK, 1)
        return
    while True:
        try:
            msvcrt.locking(d, msvcrt.LK_NBLCK, 1)
            return
        except OSError:
            if que & LOCK_NB:
                raise BlockingIOError("ocupado") from None
            time.sleep(0.05)
