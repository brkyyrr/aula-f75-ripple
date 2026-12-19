# SPDX-License-Identifier: GPL-2.0-or-later
# Klavye protokolu ve LED numaralari OpenRGB projesindeki SinowealthKeyboard10c
# surucusunden (Rodrigo Tavares ve katkicilar, GPL-2.0-or-later) alinmistir.
"""AULA F75 (kablolu, 258A:010C) icin su dalgasi efekti.

Yalniz gecici "direct" paketini (0x08) gonderir; klavyenin kalici ayarina veya
yazilimina dokunmaz. Program durunca klavye kendi isigina doner.
Basilan tuslar kaydedilmez, yalniz dalganin merkezi olarak kullanilir.

  python dalga.py --kontrol   klavyeyi tanir, isiga dokunmaz
  python dalga.py --test      5 sn boyunca ornek dalgalar gosterir
  python dalga.py             efekti calistirir
  python dalga.py --durdur    calisan efekti durdurur
"""
import colorsys
import ctypes as C
import json
import math
import os
import sys
import threading
import time
from ctypes import wintypes as W

HERE = os.path.dirname(os.path.abspath(__file__))
VID, PID, MODEL_F75 = 0x258A, 0x010C, 0xCD
REPORT_LEN = 520
FRAME_GAP = 0.046      # klavyenin kabul ettigi en kisa kare araligi
KEEPALIVE = 0.3        # bundan uzun susarsak klavye kendi efektine doner

DEFAULTS = {
    "renk_modu": "sabit",          # "sabit" veya "gokkusagi" (her basista yeni renk)
    "zemin_rengi": [0, 10, 28],
    "dalga_rengi": [90, 210, 255],
    "tepe_rengi": [235, 250, 255],
    "hiz": 10.0,
    "halka_kalinligi": 0.75,
    "halka_araligi": 2.6,
    "halka_sayisi": 3,
    "omur_saniye": 1.5,
}

# hazir temalar: ad -> (zemin, dalga, tepe)
TEMALAR = {
    "Buz mavisi": ([0, 10, 28], [90, 210, 255], [235, 250, 255]),
    "Okyanus": ([0, 14, 20], [0, 150, 170], [150, 255, 230]),
    "Orman": ([0, 16, 4], [30, 200, 60], [220, 255, 150]),
    "Lav": ([24, 2, 0], [255, 60, 0], [255, 210, 90]),
    "Altın": ([20, 10, 0], [255, 150, 10], [255, 240, 180]),
    "Mor neon": ([12, 0, 26], [160, 40, 255], [255, 170, 255]),
    "Pembe": ([22, 0, 12], [255, 50, 140], [255, 215, 235]),
    "Beyaz": ([6, 6, 6], [170, 170, 170], [255, 255, 255]),
}
# sayisal ayarlarin gecerli araligi
SINIRLAR = {"hiz": (1, 40), "halka_kalinligi": (.2, 4), "halka_araligi": (.5, 10),
            "halka_sayisi": (1, 6), "omur_saniye": (.2, 6)}

# ---------------------------------------------------------------- yerlesim
# led numarasi: (x, y) tus birimi cinsinden merkez
POS = {}
# tarama kodu (E0 on ekliyse +0xE000): led numarasi
SCAN = {}


def _row(y, items):
    for scan, led, x in items:
        POS[led] = (x, y)
        SCAN[scan] = led


_row(0, [(0x01, 0, .5)]
     + [(0x3B + i, 12 + 6 * i, 1.75 + i + .25 * (i // 4)) for i in range(10)]
     + [(0x57, 72, 12.25), (0x58, 78, 13.25)])
_row(1, [(0x29, 1, .5)] + [(0x02 + i, 7 + 6 * i, 1.5 + i) for i in range(12)]
     + [(0x0E, 79, 14), (0xE053, 85, 15.5)])
_row(2, [(0x0F, 2, .75)] + [(0x10 + i, 8 + 6 * i, 2 + i) for i in range(12)]
     + [(0x2B, 80, 14.25), (0xE049, 86, 15.5)])
_row(3, [(0x3A, 3, .875)] + [(0x1E + i, 9 + 6 * i, 2.25 + i) for i in range(11)]
     + [(0x1C, 81, 13.875), (0xE051, 87, 15.5)])
_row(4, [(0x2A, 4, 1.125)] + [(0x2C + i, 10 + 6 * i, 2.75 + i) for i in range(10)]
     + [(0x36, 70, 13.1), (0xE048, 82, 14.5), (0xE04F, 88, 15.5)])
_row(5, [(0x1D, 5, .625), (0xE05B, 11, 1.875), (0x38, 17, 3.125),
         (0x39, 35, 6.875), (0xE038, 53, 10.5), (0xE01D, 59, 11.75),
         (0xE04B, 77, 13.5), (0xE050, 83, 14.5), (0xE04D, 89, 15.5)])

# 1 birimden genis tuslar
GENIS = {79: 2, 2: 1.5, 80: 1.5, 3: 1.75, 81: 2.25, 4: 2.25, 70: 1.7,
         5: 1.25, 11: 1.25, 17: 1.25, 35: 6.25, 53: 1, 59: 1}

# ---------------------------------------------------------------- efekt


def new_ripple(led, t, hue):
    return (*POS[led], t, hue % 1.0)


def mix(a, b, f):
    return [p + (q - p) * f for p, q in zip(a, b)]


def ripple_color(hue, cfg):
    """Bir dalganin (dalga, tepe) renkleri."""
    if cfg["renk_modu"] == "gokkusagi":
        c = [v * 255 for v in colorsys.hsv_to_rgb(hue, 1, 1)]
        return c, mix(c, (255, 255, 255), .6)
    return cfg["dalga_rengi"], cfg["tepe_rengi"]


def render(ripples, now, cfg):
    """ripples: [(x, y, baslangic, renk_tonu)] -> {led: (r, g, b)}"""
    base, speed, width = cfg["zemin_rengi"], cfg["hiz"], cfg["halka_kalinligi"]
    gap, rings, life = cfg["halka_araligi"], int(cfg["halka_sayisi"]), cfg["omur_saniye"]
    live = [(x, y, now - t0, ripple_color(hue, cfg)) for x, y, t0, hue in ripples
            if 0 <= now - t0 < life]
    out = {}
    for led, (x, y) in POS.items():
        total, wave, crest = 0.0, [0.0] * 3, [0.0] * 3
        for rx, ry, age, (c1, c2) in live:
            fade = (1 - age / life) ** 1.3
            dist = math.hypot(x - rx, y - ry)
            h = 0.0
            for k in range(rings):
                front = speed * age - k * gap
                if front < 0:
                    break
                d = (dist - front) / width
                if abs(d) < 3:
                    h += fade * (0.55 ** k) * math.exp(-d * d)
            if h:
                total += h
                for i in range(3):          # ust uste binen dalgalarin renkleri karisir
                    wave[i] += h * c1[i]
                    crest[i] += h * c2[i]
        if total:
            wave = [v / total for v in wave]
            crest = [v / total for v in crest]
        h = min(total, 1.0)
        rgb = mix(base, wave, h / .6) if h < .6 else mix(wave, crest, (h - .6) / .4)
        out[led] = tuple(max(0, min(255, round(v))) for v in rgb)
    return out


def packet(frame):
    buf = bytearray(REPORT_LEN)
    buf[0:8] = bytes((0x06, 0x08, 0, 0, 0x01, 0, 0x7A, 0x01))
    for led, rgb in frame.items():
        buf[8 + led * 3:11 + led * 3] = bytes(rgb)
    return bytes(buf)


# ---------------------------------------------------------------- HID
k32 = C.WinDLL("kernel32", use_last_error=True)
u32 = C.WinDLL("user32", use_last_error=True)
hid = C.WinDLL("hid")
sapi = C.WinDLL("setupapi", use_last_error=True)
INVALID = C.c_void_p(-1).value


class GUID(C.Structure):
    _fields_ = [("a", W.DWORD), ("b", W.WORD), ("c", W.WORD), ("d", C.c_ubyte * 8)]


class IFACE(C.Structure):
    _fields_ = [("cbSize", W.DWORD), ("guid", GUID), ("flags", W.DWORD), ("res", C.c_void_p)]


class CAPS(C.Structure):
    _fields_ = [("Usage", W.USHORT), ("UsagePage", W.USHORT), ("InLen", W.USHORT),
                ("OutLen", W.USHORT), ("FeatLen", W.USHORT), ("rest", W.USHORT * 27)]


k32.CreateFileW.restype = C.c_void_p
k32.CreateFileW.argtypes = [W.LPCWSTR, W.DWORD, W.DWORD, C.c_void_p, W.DWORD, W.DWORD, C.c_void_p]
k32.CloseHandle.argtypes = [C.c_void_p]
hid.HidD_SetFeature.argtypes = hid.HidD_GetFeature.argtypes = [C.c_void_p, C.c_void_p, W.ULONG]
hid.HidD_SetFeature.restype = hid.HidD_GetFeature.restype = C.c_ubyte
hid.HidD_GetPreparsedData.argtypes = [C.c_void_p, C.POINTER(C.c_void_p)]
hid.HidD_GetPreparsedData.restype = C.c_ubyte
hid.HidD_FreePreparsedData.argtypes = [C.c_void_p]
hid.HidP_GetCaps.argtypes = [C.c_void_p, C.POINTER(CAPS)]
sapi.SetupDiGetClassDevsW.restype = C.c_void_p
sapi.SetupDiGetClassDevsW.argtypes = [C.POINTER(GUID), W.LPCWSTR, C.c_void_p, W.DWORD]
sapi.SetupDiEnumDeviceInterfaces.argtypes = [C.c_void_p, C.c_void_p, C.POINTER(GUID), W.DWORD, C.POINTER(IFACE)]
sapi.SetupDiGetDeviceInterfaceDetailW.argtypes = [C.c_void_p, C.POINTER(IFACE), C.c_void_p, W.DWORD,
                                                  C.POINTER(W.DWORD), C.c_void_p]
sapi.SetupDiDestroyDeviceInfoList.argtypes = [C.c_void_p]


def hid_paths():
    g = GUID()
    hid.HidD_GetHidGuid(C.byref(g))
    devs = sapi.SetupDiGetClassDevsW(C.byref(g), None, None, 0x12)
    i, found = 0, []
    try:
        while True:
            it = IFACE(cbSize=C.sizeof(IFACE))
            if not sapi.SetupDiEnumDeviceInterfaces(devs, None, C.byref(g), i, C.byref(it)):
                return found
            i += 1
            need = W.DWORD()
            sapi.SetupDiGetDeviceInterfaceDetailW(devs, C.byref(it), None, 0, C.byref(need), None)
            buf = C.create_string_buffer(need.value)
            C.cast(buf, C.POINTER(W.DWORD))[0] = 8
            if sapi.SetupDiGetDeviceInterfaceDetailW(devs, C.byref(it), buf, need, None, None):
                path = C.wstring_at(C.addressof(buf) + 4)
                if f"vid_{VID:04x}&pid_{PID:04x}" in path.lower():
                    found.append(path)
    finally:
        sapi.SetupDiDestroyDeviceInfoList(devs)


class Keyboard:
    def __init__(self, handle):
        self.h = handle

    def send(self, data):
        return bool(hid.HidD_SetFeature(self.h, C.create_string_buffer(data, REPORT_LEN), REPORT_LEN))

    def model(self):
        q = bytes((0x06, 0x82, 0x01, 0x00, 0x01, 0x00, 0x06)).ljust(REPORT_LEN, b"\0")
        if not self.send(q):
            return None
        time.sleep(.02)
        r = C.create_string_buffer(b"\x06", REPORT_LEN)
        if not hid.HidD_GetFeature(self.h, r, REPORT_LEN):
            return None
        return r.raw[13]

    def close(self):
        k32.CloseHandle(self.h)


def open_keyboard(verbose=False):
    """Yalniz modeli F75 olarak dogrulanan klavyeyi dondurur."""
    for path in hid_paths():
        h = k32.CreateFileW(path, 0xC0000000, 3, None, 3, 0, None)
        if h in (None, INVALID):
            continue                      # Windows klavye/fare kollarini kilitler
        caps, pp = CAPS(), C.c_void_p()
        if hid.HidD_GetPreparsedData(h, C.byref(pp)):
            hid.HidP_GetCaps(pp, C.byref(caps))
            hid.HidD_FreePreparsedData(pp)
        if caps.UsagePage == 0xFF00 and caps.FeatLen == REPORT_LEN:
            kb = Keyboard(h)
            m = kb.model()
            if verbose:
                print(f"usage {caps.UsagePage:04x}:{caps.Usage:02x} ozellik={caps.FeatLen} "
                      f"model={'yok' if m is None else hex(m)}")
            if m == MODEL_F75:
                return kb
        elif verbose:
            print(f"usage {caps.UsagePage:04x}:{caps.Usage:02x} ozellik={caps.FeatLen} (atlandi)")
        k32.CloseHandle(h)
    return None


# ---------------------------------------------------------------- tus dinleme (Raw Input)
class RID(C.Structure):
    _fields_ = [("page", W.USHORT), ("usage", W.USHORT), ("flags", W.DWORD), ("hwnd", W.HWND)]


class RAWKB(C.Structure):
    _fields_ = [("type", W.DWORD), ("size", W.DWORD), ("dev", C.c_void_p), ("wp", W.WPARAM),
                ("make", W.USHORT), ("flags", W.USHORT), ("res", W.USHORT), ("vk", W.USHORT),
                ("msg", W.UINT), ("extra", W.ULONG), ("pad", C.c_ubyte * 16)]


WNDPROC = C.WINFUNCTYPE(C.c_ssize_t, W.HWND, W.UINT, W.WPARAM, W.LPARAM)


class WNDCLASS(C.Structure):
    _fields_ = [("style", W.UINT), ("proc", WNDPROC), ("ce", C.c_int), ("we", C.c_int),
                ("inst", W.HINSTANCE), ("icon", W.HANDLE), ("cur", W.HANDLE), ("bg", W.HANDLE),
                ("menu", W.LPCWSTR), ("name", W.LPCWSTR)]


u32.DefWindowProcW.argtypes = [W.HWND, W.UINT, W.WPARAM, W.LPARAM]
u32.DefWindowProcW.restype = C.c_ssize_t
u32.CreateWindowExW.restype = W.HWND
u32.CreateWindowExW.argtypes = [W.DWORD, W.LPCWSTR, W.LPCWSTR, W.DWORD] + [C.c_int] * 4 + [
    W.HWND, W.HANDLE, W.HINSTANCE, C.c_void_p]
u32.GetRawInputData.argtypes = [W.LPARAM, W.UINT, C.c_void_p, C.POINTER(W.UINT), W.UINT]
u32.GetRawInputDeviceInfoW.argtypes = [C.c_void_p, W.UINT, C.c_void_p, C.POINTER(W.UINT)]
u32.RegisterRawInputDevices.argtypes = [C.POINTER(RID), W.UINT, W.UINT]
k32.GetModuleHandleW.restype = W.HINSTANCE
k32.GetModuleHandleW.argtypes = [W.LPCWSTR]


def listen(on_press):
    """Mesaj dongusu. on_press(led) yalniz bu klavyeden gelen yeni basislarda cagrilir."""
    names, held = {}, set()

    def ours(dev):
        if dev not in names:
            n = W.UINT(0)
            u32.GetRawInputDeviceInfoW(dev, 0x20000007, None, C.byref(n))
            b = C.create_unicode_buffer(n.value + 1)
            u32.GetRawInputDeviceInfoW(dev, 0x20000007, b, C.byref(n))
            names[dev] = f"vid_{VID:04x}&pid_{PID:04x}" in b.value.lower()
        return names[dev]

    def proc(hwnd, msg, wp, lp):
        if msg == 0x00FF:
            ri, size = RAWKB(), W.UINT(C.sizeof(RAWKB))
            got = u32.GetRawInputData(lp, 0x10000003, C.byref(ri), C.byref(size), 24)
            if 0 < got < 0xFFFFFFFF and ri.type == 1 and ri.dev and ours(ri.dev):
                code = ri.make + (0xE000 if ri.flags & 2 else 0)
                if ri.flags & 1:
                    held.discard(code)
                elif code not in held:
                    held.add(code)
                    if code in SCAN:
                        on_press(SCAN[code])
        return u32.DefWindowProcW(hwnd, msg, wp, lp)

    cb = WNDPROC(proc)
    inst = k32.GetModuleHandleW(None)
    wc = WNDCLASS(proc=cb, inst=inst, name="AulaF75Dalga")
    u32.RegisterClassW(C.byref(wc))
    hwnd = u32.CreateWindowExW(0, wc.name, wc.name, 0, 0, 0, 0, 0, None, None, inst, None)
    rid = RID(1, 6, 0x100, hwnd)          # klavye, arka planda da al
    if not hwnd or not u32.RegisterRawInputDevices(C.byref(rid), 1, C.sizeof(RID)):
        raise C.WinError(C.get_last_error())
    msg = W.MSG()
    while u32.GetMessageW(C.byref(msg), None, 0, 0) > 0:
        u32.DispatchMessageW(C.byref(msg))


# ---------------------------------------------------------------- calistirma
CFG_PATH = os.path.join(HERE, "ayarlar.json")


def clean_cfg(raw):
    """Eksik veya gecersiz degerleri varsayilanla degistirir, sayilari sinirlar."""
    cfg = dict(DEFAULTS)
    if not isinstance(raw, dict):
        return cfg
    if raw.get("renk_modu") in ("sabit", "gokkusagi"):
        cfg["renk_modu"] = raw["renk_modu"]
    for key in ("zemin_rengi", "dalga_rengi", "tepe_rengi"):
        v = raw.get(key)
        if isinstance(v, list) and len(v) == 3 and all(type(n) in (int, float) for n in v):
            cfg[key] = [int(max(0, min(255, n))) for n in v]
    for key, (lo, hi) in SINIRLAR.items():
        v = raw.get(key)
        if type(v) in (int, float):
            cfg[key] = type(DEFAULTS[key])(max(lo, min(hi, v)))
    return cfg


def load_cfg(fallback=None):
    """Dosya yoksa varsayilan, okunamiyorsa (yarim yazilmis, bozuk) fallback doner."""
    try:
        with open(CFG_PATH, encoding="utf-8-sig") as f:
            return clean_cfg(json.load(f))
    except FileNotFoundError:
        return dict(DEFAULTS)
    except (OSError, ValueError):
        return fallback or dict(DEFAULTS)


def save_cfg(cfg):
    lines = [f"  {json.dumps(k)}: {json.dumps(cfg[k])}" for k in DEFAULTS]
    tmp = CFG_PATH + ".tmp"
    with open(tmp, "w", encoding="utf-8", newline="\n") as f:
        f.write("{\n" + ",\n".join(lines) + "\n}\n")
    os.replace(tmp, CFG_PATH)


def cfg_stamp():
    try:
        return os.stat(CFG_PATH).st_mtime_ns
    except OSError:
        return None


class Engine:
    def __init__(self, cfg):
        self.cfg, self.ripples = cfg, []
        self.lock, self.wake, self.stop = threading.Lock(), threading.Event(), threading.Event()
        self.sent = self.failed = 0
        self.hue, self.stamp = .55, cfg_stamp()

    def press(self, led):
        with self.lock:
            self.hue += .618              # altin oran: ardisik tuslar belirgin farkli renk alir
            self.ripples = self.ripples[-11:] + [new_ripple(led, time.perf_counter(), self.hue)]
        self.wake.set()

    def run(self):
        kb = None
        while not self.stop.is_set():
            if kb is None:
                kb = open_keyboard()
                if kb is None:            # kablo cikmis: sessizce bekle
                    self.stop.wait(2)
                    continue
            stamp = cfg_stamp()
            if stamp != self.stamp:       # ayarlar degisti: yeniden baslatmadan uygula
                self.stamp, self.cfg = stamp, load_cfg(self.cfg)
            t = time.perf_counter()
            with self.lock:
                self.ripples = [r for r in self.ripples if t - r[2] < self.cfg["omur_saniye"]]
                live = list(self.ripples)
                self.wake.clear()
            if kb.send(packet(render(live, t, self.cfg))):
                self.sent += 1
            else:
                self.failed += 1
                kb.close()
                kb = None
                continue
            self.stop.wait(max(0, FRAME_GAP - (time.perf_counter() - t)))
            if not live:
                self.wake.wait(KEEPALIVE - FRAME_GAP)
        if kb:
            kb.close()


k32.CreateEventW.restype = k32.OpenEventW.restype = C.c_void_p
k32.SetEvent.argtypes = [C.c_void_p]
k32.WaitForSingleObject.argtypes = [C.c_void_p, W.DWORD]
EVENT = "Local\\AulaF75DalgaDurdur"


def is_running():
    h = k32.OpenEventW(2, False, EVENT)
    if h:
        k32.CloseHandle(h)
    return bool(h)


def main():
    arg = sys.argv[1] if len(sys.argv) > 1 else ""
    if arg == "--kontrol":
        kb = open_keyboard(True)
        print("AULA F75 bulundu" if kb else "AULA F75 bulunamadi (kablo takili mi?)")
        return 0 if kb else 1
    if arg == "--durdur":
        h = k32.OpenEventW(2, False, EVENT)
        if h:
            k32.SetEvent(h)
        print("Durduruldu" if h else "Zaten calismiyor")
        return 0
    ev = k32.CreateEventW(None, True, False, EVENT)
    if C.get_last_error() == 183:
        print("Zaten calisiyor")
        return 0
    eng = Engine(load_cfg())
    worker = threading.Thread(target=eng.run)
    worker.start()
    if arg == "--test":
        for led in (33, 0, 89, 35, 5):
            eng.press(led)
            time.sleep(1)
    else:
        threading.Thread(target=listen, args=(eng.press,), daemon=True).start()
        k32.WaitForSingleObject(ev, 0xFFFFFFFF)
    eng.stop.set()
    eng.wake.set()
    worker.join()
    print(f"gonderilen kare: {eng.sent}, hata: {eng.failed}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
