"""fable-strategy-3 research lab."""
import os as _os
import sys as _sys


def _be_polite() -> None:
    """Research processes run below normal priority: live trading engines share this machine.

    Set FS3_PRIORITY=normal to switch this off.
    """
    if _os.environ.get("FS3_PRIORITY", "below") != "below":
        return
    try:
        if _sys.platform == "win32":
            import ctypes
            k = ctypes.windll.kernel32
            k.GetCurrentProcess.restype = ctypes.c_void_p
            k.SetPriorityClass.argtypes = [ctypes.c_void_p, ctypes.c_uint32]
            k.SetPriorityClass(k.GetCurrentProcess(), 0x00004000)      # BELOW_NORMAL_PRIORITY_CLASS
        else:
            _os.nice(5)
    except Exception:
        pass


_be_polite()
