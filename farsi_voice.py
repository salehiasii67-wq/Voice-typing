# -*- coding: utf-8 -*-
"""تایپ صوتی فارسی برای ویندوز - Ctrl+Alt+Space روشن/خاموش"""
import threading, queue, time, os, asyncio, tempfile, ctypes, re
import tkinter as tk
from tkinter import filedialog, ttk
import numpy as np, sounddevice as sd, keyboard, pyperclip
from faster_whisper import WhisperModel

HOTKEY = "ctrl+alt+space"
MODEL = "small"        # tiny / base / small / medium  (کوچکتر=سریع‌تر)
SR = 16000
TTS_VOICE = "fa-IR-DilaraNeural"   # یا fa-IR-FaridNeural

# دستورهای صوتی -> نماد  (طولانی‌ترها اول)
CMDS = {
 "نقطه ویرگول": "؛", "علامت سوال": "؟", "علامت سؤال": "؟", "علامت تعجب": "!",
 "سه نقطه": "…", "دو نقطه": ":", "دونقطه": ":", "نقطه": ".", "ویرگول": "،", "کاما": "،",
 "پرانتز باز": "(", "باز پرانتز": "(", "پرانتز بسته": ")", "بستن پرانتز": ")",
 "گیومه باز": "«", "گیومه بسته": "»", "براکت باز": "[", "براکت بسته": "]",
 "خط تیره": "-", "اسلش": "/", "ستاره": "*", "مساوی": "=", "مثبت": "+",
 "درصد": "%", "علامت ایمیل": "@", "آت ساین": "@", "هشتگ": "#", "اندرلاین": "_",
 "خط جدید": "\n", "برو خط بعد": "\n", "پاراگراف جدید": "\n\n", "تب": "\t",
}
NOSPACE_BEFORE = set(".،؛؟!…:)»]")
NOSPACE_AFTER = set("([«\n\t")
PAT = re.compile("|".join(re.escape(k) for k in sorted(CMDS, key=len, reverse=True)))

def to_parts(text):
    out, pos = [], 0
    for m in PAT.finditer(text):
        if m.start() > pos: out.append(text[pos:m.start()].strip())
        out.append(CMDS[m.group()]); pos = m.end()
    out.append(text[pos:].strip())
    return [p for p in out if p]

class App:
    def __init__(s):
        s.on = False; s.q = queue.Queue(); s.last = "\n"; s.model = None
        s.root = tk.Tk(); s.root.title("تایپ صوتی فارسی"); s.root.geometry("520x420")
        s.root.attributes("-topmost", True)
        s.st = tk.Label(s.root, text="در حال بارگذاری مدل...", font=("Tahoma", 13)); s.st.pack(pady=6)
        ttk.Button(s.root, text=f"روشن/خاموش میکروفون ({HOTKEY})", command=s.toggle).pack(pady=3)
        ttk.Button(s.root, text="تبدیل فایل صوتی (ویس) به متن", command=s.file_stt).pack(pady=3)
        s.box = tk.Text(s.root, height=12, font=("Tahoma", 12), wrap="word"); s.box.pack(fill="both", expand=True, padx=8)
        s.box.tag_configure("r", justify="right")
        f = tk.Frame(s.root); f.pack(pady=4)
        ttk.Button(f, text="تبدیل متن به صدا", command=s.speak).pack(side="left", padx=4)
        ttk.Button(f, text="ذخیره صدا (MP3)", command=lambda: s.speak(True)).pack(side="left", padx=4)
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
                if speech and (silent >= 6 or len(buf) > 250):
                    if len(buf) > 5: s.q.put(np.concatenate(buf))
                    buf, speech, silent = [], False, 0
            if speech and len(buf) > 5: s.q.put(np.concatenate(buf))

    def stt(s, audio):
        segs, _ = s.model.transcribe(audio, language="fa", beam_size=1, vad_filter=True,
                                     condition_on_previous_text=False)
        return " ".join(x.text.strip() for x in segs).strip()

    def worker(s):
        while True:
            a = s.q.get()
            try:
                t = s.stt(a)
                if t: s.insert(t)
            except Exception as e: s.status("خطا: %s" % e)

    def insert(s, text):
        res = ""
        for p in to_parts(text):
            if res and p[0] not in NOSPACE_BEFORE and res[-1] not in NOSPACE_AFTER and p[0] not in "\n\t": res += " "
            elif not res and s.last not in NOSPACE_AFTER and p[0] not in NOSPACE_BEFORE and p[0] not in "\n\t": res = " "
            res += p
        if not res: return
        s.last = res[-1]
        try: old = pyperclip.paste()
        except: old = ""
        pyperclip.copy(res); time.sleep(0.03)
        keyboard.send("ctrl+v"); time.sleep(0.15)
        pyperclip.copy(old)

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

if __name__ == "__main__": App()
