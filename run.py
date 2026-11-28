import sys, os, traceback, ctypes
base = os.path.dirname(sys.executable if getattr(sys, "frozen", False) else os.path.abspath(__file__))
try:
    import farsi_voice
    farsi_voice._main()
except BaseException:
    err = traceback.format_exc()
    try: open(os.path.join(base, "log.txt"), "w", encoding="utf-8").write(err)
    except Exception: pass
    try: ctypes.windll.user32.MessageBoxW(0, err[-1500:], "FarsiVoice - error", 0x10)
    except Exception: pass
