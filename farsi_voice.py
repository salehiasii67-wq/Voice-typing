# -*- coding: utf-8 -*-
"""پردازش متن: دیکشنری انگلیسی، حروف انگلیسی، علائم و دستورها"""
import re, json, os

# ---------- علائم ----------
SYMBOLS = {
 "نقطه ویرگول": "؛", "علامت سوال": "؟", "علامت سؤال": "؟", "علامت تعجب": "!",
 "سه نقطه": "…", "دو نقطه": ":", "نقطه": ".", "ویرگول": "،", "کاما": "،",
 "پرانتز باز": "(", "پرانتز بسته": ")", "گیومه باز": "«", "گیومه بسته": "»",
 "براکت باز": "[", "براکت بسته": "]", "خط تیره": "-", "اسلش": "/", "ستاره": "*",
 "مساوی": "=", "مثبت": "+", "درصد": "%", "آت ساین": "@", "هشتگ": "#", "آندرلاین": "_",
 "خط جدید": "\n", "پاراگراف جدید": "\n\n", "تب": "\t",
}
# ---------- دستورها (کلید) ----------
ACTIONS = {
 "اینتر": "enter", "انتر": "enter", "پاک کن": "DEL_LAST", "حذف کن": "DEL_LAST",
 "کلمه قبل را پاک کن": "ctrl+backspace", "برگردان": "ctrl+z", "انتخاب همه": "ctrl+a",
 "کپی کن": "ctrl+c", "پیست کن": "ctrl+v", "بک اسپیس": "backspace", "اسپیس": "space",
 "ذخیره کن": "ctrl+s",
}
# ---------- حروف انگلیسی ----------
LETTERS = {
 "ایی": "A", "بی": "B", "سی": "C", "دی": "D", "ای": "E", "اف": "F", "جی": "G",
 "اچ": "H", "آی": "I", "جی ام": None, "کی": "K", "ال": "L", "ام": "M", "ان": "N",
 "او": "O", "پی": "P", "کیو": "Q", "آر": "R", "اس": "S", "تی": "T", "یو": "U",
 "وی": "V", "دبلیو": "W", "اکس": "X", "وای": "Y", "زد": "Z", "جی‌ای": "J",
}
LETTERS = {k: v for k, v in LETTERS.items() if v}

DEFAULT_DICT = {
 "استاپ لاس": "stop loss", "استاپ لس": "stop loss", "تیک پروفیت": "take profit",
 "میتیگیشن": "mitigation", "ایتری": "entry", "اینتری": "entry", "ریسک به ریوارد": "risk to reward",
 "اوردر بلاک": "order block", "فیر ولیو گپ": "fair value gap", "لیکوییدیتی": "liquidity",
 "ساپورت": "support", "رزیستنس": "resistance", "ترند": "trend", "بریک اوت": "breakout",
 "کندل": "candle", "لانگ": "long", "شورت": "short", "فاندینگ": "funding",
 "پایتون": "Python", "ویندوز": "Windows", "اکسل": "Excel", "ورد": "Word",
 "گیت هاب": "GitHub", "گوگل": "Google", "تلگرام": "Telegram", "اوکی": "OK",
}

def load_dict(path):
    if not os.path.exists(path):
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8") as f:
            json.dump(DEFAULT_DICT, f, ensure_ascii=False, indent=1)
    try:
        with open(path, encoding="utf-8") as f: return json.load(f)
    except Exception: return dict(DEFAULT_DICT)

def _norm(t):
    t = t.replace("ي", "ی").replace("ك", "ک").replace("\u200c", " ")
    return re.sub(r"\s+", " ", t).strip()

def _alt(d): return "|".join(re.escape(k) for k in sorted(d, key=len, reverse=True))
B = r"(?<![\w\u0600-\u06FF])(?:%s)(?![\w\u0600-\u06FF])"


# ---------- اعداد ----------
DIGIT_STYLE = "en"   # "en" => 123    "fa" => ۱۲۳
UNITS = {"صفر":0,"یک":1,"دو":2,"سه":3,"چهار":4,"پنج":5,"شش":6,"شیش":6,"هفت":7,"هشت":8,"نه":9,
 "ده":10,"یازده":11,"دوازده":12,"سیزده":13,"چهارده":14,"پانزده":15,"پونزده":15,"شانزده":16,
 "شونزده":16,"هفده":17,"هجده":18,"نوزده":19}
TENS = {"بیست":20,"سی":30,"چهل":40,"پنجاه":50,"شصت":60,"هفتاد":70,"هشتاد":80,"نود":90}
HUND = {"صد":100,"یکصد":100,"دویست":200,"سیصد":300,"چهارصد":400,"پانصد":500,"پانصد":500,
 "ششصد":600,"شیشصد":600,"هفتصد":700,"هشتصد":800,"نهصد":900}
SCALE = {"هزار":10**3,"میلیون":10**6,"میلیارد":10**9,"بیلیون":10**9,"تریلیون":10**12}
NUMW = {**UNITS, **TENS, **HUND, **SCALE}

def _fa(n):
    return n.translate(str.maketrans("0123456789.", "۰۱۲۳۴۵۶۷۸۹٫")) if DIGIT_STYLE == "fa" else n

def _parse_int(ws):
    total = cur = 0
    for w in ws:
        if w in SCALE:
            total += (cur or 1) * SCALE[w]; cur = 0
        else: cur += NUMW[w]
    return total + cur

def numbers(text):
    """کلمات عددی فارسی را به رقم تبدیل می‌کند"""
    toks = text.split(" "); out = []; i = 0
    while i < len(toks):
        if toks[i] not in NUMW:
            out.append(toks[i]); i += 1; continue
        j = i; run = []
        while j < len(toks):
            if toks[j] in NUMW: run.append(toks[j]); j += 1
            elif toks[j] == "و" and j + 1 < len(toks) and toks[j+1] in NUMW and run: j += 1
            else: break
        txt = str(_parse_int(run))
        if j + 1 < len(toks) and toks[j] == "ممیز" and toks[j+1] in NUMW:   # اعشار
            k = j + 1; frac = []
            while k < len(toks) and toks[k] in NUMW: frac.append(toks[k]); k += 1
            txt += "." + str(_parse_int(frac)); j = k
        out.append(_fa(txt)); i = j
    return " ".join(out)

_PROT = re.compile("(\x01[^\x02]*\x02)")
def numbers_safe(text):
    parts = _PROT.split(text)
    return "".join(p if p.startswith("\x01") else numbers(p) for p in parts)

class Proc:
    def __init__(s, words):
        s.words = {_norm(k): v for k, v in words.items()}
        s.re_words = re.compile(B % _alt(s.words)) if s.words else None
        s.re_sym = re.compile(B % _alt(SYMBOLS))
        s.re_act = re.compile(B % _alt(ACTIONS))
        L = _alt(LETTERS)
        s.re_let = re.compile(r"(?<![\w\u0600-\u06FF])((?:%s)(?: (?:%s))+)(?![\w\u0600-\u06FF])" % (L, L))

    def tokens(s, text):
        """خروجی: لیست ("t", متن) یا ("k", دستور)"""
        text = _norm(text)
        text = s.re_let.sub(lambda m: "\x01" + "".join(
            LETTERS[x] for x in re.findall(_alt(LETTERS), m.group(1))) + "\x02", text)
        if s.re_words: text = s.re_words.sub(lambda m: "\x01" + s.words[m.group()] + "\x02", text)
        text = numbers_safe(text)
        out, pos = [], 0
        pat = re.compile("(%s)|(%s)|(\x01[^\x02]*\x02)" % (B % _alt(ACTIONS), B % _alt(SYMBOLS)))
        for m in pat.finditer(text):
            if m.start() > pos: out.append(("t", text[pos:m.start()].strip()))
            g = m.group()
            if m.group(1): out.append(("k", ACTIONS[g]))
            elif m.group(2): out.append(("t", SYMBOLS[g]))
            else: out.append(("t", g.strip("\x01\x02")))
            pos = m.end()
        out.append(("t", text[pos:].strip()))
        return [(a, b) for a, b in out if b]

NOSP_BEFORE = set(".،؛؟!…:)»]%\n\t")
NOSP_AFTER = set("([«\n\t")

def render(tokens, last=" "):
    """متن + دستورهای انتهایی. last: آخرین نویسه تایپ‌شده قبلی"""
    res, keys = "", []
    for k, v in tokens:
        if k == "k": keys.append(v); continue
        prev = res[-1] if res else last
        if v[0] not in NOSP_BEFORE and prev not in NOSP_AFTER and prev != " " and (res or prev not in "\n\t"):
            res += " "
        res += v
    return res, keys
