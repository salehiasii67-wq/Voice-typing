# -*- coding: utf-8 -*-
"""تایپ صوتی فارسی برای ویندوز - Ctrl+Alt+Space روشن/خاموش"""
import threading, queue, time, os, asyncio, tempfile, ctypes, re
import tkinter as tk
from tkinter import filedialog, ttk
import numpy as np, sounddevice as sd, keyboard, pyperclip
from faster_whisper import WhisperModel
import pystray
from PIL import Image, ImageDraw
from textproc import Proc, load_dict, render

HOTKEY = "ctrl+alt+space"
MODEL = "small"        # tiny / base / small / medium  (کوچکتر=سریع‌تر)
SR = 16000
TTS_VOICE = "fa-IR-DilaraNeural"   # یا fa-IR-FaridNeural

DICT_PATH = os.path.join(os.environ.get("APPDATA", "."), "FarsiVoice", "words.json")
PROMPT = "سلام. TP و SL را بگذار. stop loss, take profit, mitigation, entry, Python, Excel."

def make_icon(on):
    im = Image.new("RGBA", (64, 64), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.ellipse((4, 4, 60, 60), fill=(220, 40, 40) if on else (90, 90, 90))
    d.rounded_rectangle((25, 14, 39, 38), 7, fill="white"); d.arc((19, 24, 45, 46), 0, 180, fill="white", width=3)
    d.line((32, 46, 32, 53), fill="white", width=3)
    return im

class App:
    def __init__(s):
        s.on = False; s.q = queue.Queue(); s.last = " "; s.model = None; s.hist = []
        s.proc = Proc(load_dict(DICT_PATH))
        s.root = tk.Tk(); s.root.title("تایپ صوتی فارسی"); s.root.geometry("520x420")
        s.live = tk.BooleanVar(master=s.root, value=True)
        s.root.attributes("-topmost", True)
        s.st = tk.Label(s.root, text="در حال بارگذاری مدل...", font=("Tahoma", 13)); s.st.pack(pady=6)
        ttk.Button(s.root, text=f"روشن/خاموش میکروفون ({HOTKEY})", command=s.toggle).pack(pady=3)
        ttk.Button(s.root, text="تبدیل فایل صوتی (ویس) به متن", command=s.file_stt).pack(pady=3)
        s.box = tk.Text(s.root, height=12, font=("Tahoma", 12), wrap="word"); s.box.pack(fill="both", expand=True, padx=8)
        s.box.tag_configure("r", justify="right")
        f = tk.Frame(s.root); f.pack(pady=4)
        ttk.Button(f, text="تبدیل متن به صدا", command=s.speak).pack(side="left", padx=4)
        ttk.Button(f, text="ذخیره صدا (MP3)", command=lambda: s.speak(True)).pack(side="left", padx=4)
        tk.Checkbutton(s.root, text="تایپ لحظه‌ای (هر ~۱.۵ ثانیه)", variable=s.live).pack()
        ttk.Button(s.root, text="ویرایش دیکشنری کلمات انگلیسی", command=lambda: os.startfile(DICT_PATH)).pack(pady=2)
        s.root.protocol("WM_DELETE_WINDOW", s.root.withdraw)
        s.tray = pystray.Icon("FarsiVoice", make_icon(False), "تایپ صوتی فارسی", pystray.Menu(
            pystray.MenuItem("روشن/خاموش", lambda: s.toggle(), default=True),
            pystray.MenuItem("نمایش پنجره", lambda: s.root.after(0, s.root.deiconify)),
            pystray.MenuItem("خروج", lambda: (s.tray.stop(), s.root.after(0, s.root.destroy)))))
        s.tray.run_detached()
        keyboard.add_hotkey(HOTKEY, s.toggle)
        threading.Thread(target=s.load, daemon=True).start()
        threading.Thread(target=s.worker, daemon=True).start()
        s.root.mainloop()

    def status(s, t): s.root.after(0, lambda: s.st.config(text=t))
    def load(s):
        s.model = WhisperModel(MODEL, device="auto", compute_type="int8")
        s.status("آماده ✔ - کلید میانبر: " + HOTKEY)

    def toggle(s):
        if not s.model: return
        s.on = not s.on
        if s.on: threading.Thread(target=s.listen, daemon=True).start()
        s.status("🎤 در حال گوش دادن..." if s.on else "خاموش ⏸")
        s.tray.icon = make_icon(s.on)
        try: ctypes.windll.user32.MessageBeep(0 if s.on else 16)
        except: pass

    def listen(s):  # تشخیص ساده سکوت و ارسال هر جمله
        buf, speech, silent, thr = [], False, 0, 0.012
        blk = int(SR * 0.1)
        with sd.InputStream(samplerate=SR, channels=1, dtype="float32", blocksize=blk) as st:
            while s.on:
                d, _ = st.read(blk); d = d[:, 0]
                loud = np.sqrt(np.mean(d**2)) > thr
                if loud: speech, silent = True, 0
                elif speech: silent += 1
                if speech: buf.append(d)
                if speech and (silent >= 4 or len(buf) > (15 if s.live.get() else 250)):
                    if len(buf) > 3: s.q.put(np.concatenate(buf))
                    buf, speech, silent = [], False, 0
            if speech and len(buf) > 3: s.q.put(np.concatenate(buf))

    def stt(s, audio):
        segs, _ = s.model.transcribe(audio, language="fa", beam_size=1, vad_filter=True,
                                     condition_on_previous_text=False, initial_prompt=PROMPT)
        return " ".join(x.text.strip() for x in segs).strip()

    def worker(s):
        while True:
            a = s.q.get()
            try:
                t = s.stt(a)
                if t: s.insert(t)
            except Exception as e: s.status("خطا: %s" % e)

    def insert(s, text):
        res, keys = render(s.proc.tokens(text), s.last)
        if res:
            try: old = pyperclip.paste()
            except: old = ""
            pyperclip.copy(res); time.sleep(0.03)
            keyboard.send("ctrl+v"); time.sleep(0.12)
            pyperclip.copy(old)
            s.last = res[-1]; s.hist.append(len(res))
        for k in keys:
            if k == "DEL_LAST":
                n = s.hist.pop() if s.hist else 0
                for _ in range(n): keyboard.send("backspace")
                s.last = " "
            else:
                keyboard.send(k); s.hist.clear()
                if k == "enter": s.last = "\n"

    def file_stt(s):
        p = filedialog.askopenfilename(filetypes=[("Audio", "*.ogg *.opus *.mp3 *.wav *.m4a *.aac *.mp4 *.flac *.oga")])
        if not p or not s.model: return
        def run():
            s.status("در حال تبدیل ویس...")
            segs, _ = s.model.transcribe(p, language="fa", vad_filter=True)
            t = "\n".join(x.text.strip() for x in segs)
            def show(): s.box.delete("1.0", "end"); s.box.insert("1.0", t, "r"); pyperclip.copy(t)
            s.root.after(0, show); s.status("انجام شد؛ متن کپی شد ✔")
        threading.Thread(target=run, daemon=True).start()

    def speak(s, save=False):
        t = s.box.get("1.0", "end").strip()
        if not t: return
        path = filedialog.asksaveasfilename(defaultextension=".mp3") if save else os.path.join(tempfile.gettempdir(), "fv.mp3")
        if not path: return
        def run():
            import edge_tts
            s.status("در حال ساخت صدا...")
            asyncio.run(edge_tts.Communicate(t, TTS_VOICE).save(path))
            s.status("آماده ✔")
            if not save:
                m = ctypes.windll.winmm.mciSendStringW
                m("close fv", None, 0, 0); m(f'open "{path}" type mpegvideo alias fv', None, 0, 0); m("play fv", None, 0, 0)
        threading.Thread(target=run, daemon=True).start()

def _main():
    import sys, traceback
    base = os.path.dirname(sys.executable if getattr(sys, "frozen", False) else os.path.abspath(__file__))
    try:
        App()
    except BaseException:
        err = traceback.format_exc()
        try: open(os.path.join(base, "log.txt"), "w", encoding="utf-8").write(err)
        except Exception: pass
        try: ctypes.windll.user32.MessageBoxW(0, err[-1500:], "FarsiVoice - خطا", 0x10)
        except Exception: pass

if __name__ == "__main__": _main()
