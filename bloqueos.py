"""Bloqueos interproceso portables para Windows, Linux y macOS."""
from contextlib import contextmanager
import errno
import os
import time


@contextmanager
def bloqueo_archivo(handle, timeout=None, poll_interval=0.1):
    """Bloquea un archivo. timeout=None espera; timeout=0 intenta una vez."""
    if os.name == "nt":
        import msvcrt

        # msvcrt.locking bloquea un rango de bytes: garantiza que exista el byte 0.
        handle.seek(0, os.SEEK_END)
        if handle.tell() == 0:
            handle.write(b"\0")
            handle.flush()
        handle.seek(0)
        inicio = time.monotonic()
        while True:
            handle.seek(0)
            try:
                msvcrt.locking(handle.fileno(), msvcrt.LK_NBLCK, 1)
                break
            except OSError as exc:
                contencion = {
                    errno.EACCES,
                    errno.EAGAIN,
                    getattr(errno, "EDEADLK", errno.EACCES),
                    getattr(errno, "EWOULDBLOCK", errno.EAGAIN),
                }
                if exc.errno not in contencion:
                    raise
                if timeout is not None and time.monotonic() - inicio >= timeout:
                    raise BlockingIOError(errno.EACCES, "El archivo está bloqueado por otro proceso.") from exc
                time.sleep(poll_interval)
        try:
            yield
        finally:
            handle.seek(0)
            msvcrt.locking(handle.fileno(), msvcrt.LK_UNLCK, 1)
        return

    import fcntl

    inicio = time.monotonic()
    while True:
        try:
            operacion = fcntl.LOCK_EX
            if timeout is not None:
                operacion |= fcntl.LOCK_NB
            fcntl.flock(handle.fileno(), operacion)
            break
        except BlockingIOError:
            if timeout is not None and time.monotonic() - inicio >= timeout:
                raise
            time.sleep(poll_interval)
    try:
        yield
    finally:
        fcntl.flock(handle.fileno(), fcntl.LOCK_UN)
