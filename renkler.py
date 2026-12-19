# SPDX-License-Identifier: GPL-2.0-or-later
"""Dalga efektinin renk ve hiz ayarlari icin pencere. Degisiklikler aninda uygulanir."""
import ctypes
import os
import subprocess
import sys
import time
import tkinter as tk
from tkinter import colorchooser

import dalga

ARKA, KART, YAZI, SOLUK, VURGU = "#11161d", "#1c2430", "#e6edf3", "#9aa7b5", "#5ad2ff"
RENKLER = (("dalga_rengi", "Dalga"), ("tepe_rengi", "Parlak uç"), ("zemin_rengi", "Zemin"))
KAYDIRICILAR = (("hiz", "Hız", 2, 30, .5), ("omur_saniye", "Süre (sn)", .4, 4, .1),
                ("halka_sayisi", "Halka sayısı", 1, 5, 1))


def hex_(rgb):
    return "#%02x%02x%02x" % tuple(int(v) for v in rgb)


def yazi_rengi(rgb):
    return "#000000" if rgb[0] * .3 + rgb[1] * .59 + rgb[2] * .11 > 120 else "#ffffff"


class Pencere(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("AULA F75 Su Dalgası: Renkler")
        self.configure(bg=ARKA)
        self.resizable(False, False)
        self.k = self.winfo_fpixels("1i") / 96          # ekran olceklemesi
        self.cfg = dalga.load_cfg()
        self.dalgalar, self.ton, self.kayit, self.son_tus = [], .55, None, 0
        self.kutu, self.renk_dugme, self.kaydirici = {}, {}, {}
        self.kur()
        self.goster()
        self.ciz()
        self.durum_yenile()
        self.protocol("WM_DELETE_WINDOW", self.kapat)

    def px(self, n):
        return int(n * self.k)

    def baslik(self, kap, metin):
        tk.Label(kap, text=metin, bg=ARKA, fg=SOLUK, font=("Segoe UI", 10), anchor="w").pack(
            fill="x", pady=(self.px(12), self.px(4)))

    def dugme(self, kap, metin, komut, **k):
        k = {"bg": KART, "fg": YAZI, **k}
        return tk.Button(kap, text=metin, command=komut, relief="flat", bd=0, cursor="hand2",
                         activebackground=k["bg"], activeforeground=k["fg"], font=("Segoe UI", 10),
                         padx=self.px(10), pady=self.px(6), **k)

    def kur(self):
        ana = tk.Frame(self, bg=ARKA, padx=self.px(18), pady=self.px(14))
        ana.pack()
        u = 42 * self.k
        self.tuval = tk.Canvas(ana, width=16 * u, height=6.25 * u, bg=ARKA, highlightthickness=0)
        self.tuval.pack()
        for led, (x, y) in dalga.POS.items():
            g, y0 = dalga.GENIS.get(led, 1), y + (.25 if y else 0)
            self.kutu[led] = self.tuval.create_rectangle(
                (x - g / 2) * u + 2, y0 * u + 2, (x + g / 2) * u - 2, (y0 + 1) * u - 2, width=1)
            self.tuval.tag_bind(self.kutu[led], "<Button-1>", lambda _e, n=led: self.bas(n))
        tk.Label(ana, text="Denemek için yukarıdaki tuşlara tıkla.", bg=ARKA, fg=SOLUK,
                 font=("Segoe UI", 9)).pack(anchor="w")

        self.baslik(ana, "Hazır temalar")
        izgara = tk.Frame(ana, bg=ARKA)
        izgara.pack(fill="x")
        for i, (ad, (z, d, t)) in enumerate(dalga.TEMALAR.items()):
            b = self.dugme(izgara, ad, lambda r=(z, d, t): self.tema(r), bg=hex_(d), fg=yazi_rengi(d))
            b.grid(row=i // 4, column=i % 4, sticky="ew", padx=self.px(3), pady=self.px(3))
            izgara.columnconfigure(i % 4, weight=1, uniform="t")

        self.baslik(ana, "Kendi renklerin")
        satir = tk.Frame(ana, bg=ARKA)
        satir.pack(fill="x")
        for i, (anahtar, ad) in enumerate(RENKLER):
            b = self.dugme(satir, ad, lambda a=anahtar, n=ad: self.renk_sec(a, n))
            b.grid(row=0, column=i, sticky="ew", padx=self.px(3))
            satir.columnconfigure(i, weight=1, uniform="r")
            self.renk_dugme[anahtar] = (b, ad)
        self.gokkusagi = tk.BooleanVar()
        tk.Checkbutton(ana, text="Her tuşta farklı renk (gökkuşağı)", variable=self.gokkusagi,
                       command=self.mod, bg=ARKA, fg=YAZI, selectcolor=KART, activebackground=ARKA,
                       activeforeground=YAZI, font=("Segoe UI", 10)).pack(anchor="w", pady=(self.px(8), 0))

        self.baslik(ana, "Hareket")
        satir = tk.Frame(ana, bg=ARKA)
        satir.pack(fill="x")
        for i, (anahtar, ad, lo, hi, adim) in enumerate(KAYDIRICILAR):
            s = tk.Scale(satir, label=ad, from_=lo, to=hi, resolution=adim, orient="horizontal",
                         bg=ARKA, fg=YAZI, troughcolor=KART, activebackground=VURGU, bd=0,
                         highlightthickness=0, font=("Segoe UI", 9))
            s.grid(row=0, column=i, sticky="ew", padx=self.px(6))
            satir.columnconfigure(i, weight=1, uniform="k")
            self.kaydirici[anahtar] = s

        alt = tk.Frame(ana, bg=ARKA)
        alt.pack(fill="x", pady=(self.px(14), 0))
        self.dugme(alt, "Varsayılana dön", self.sifirla).pack(side="left")
        self.baslat_dugme = self.dugme(alt, "Efekti başlat", self.baslat, bg=VURGU, fg="#00202c")
        self.durum = tk.Label(alt, bg=ARKA, fg=SOLUK, font=("Segoe UI", 9))
        self.durum.pack(side="right")

    # ------------------------------------------------------------ ayarlar
    def goster(self):
        """Pencereyi self.cfg ile esitler."""
        for anahtar, (b, ad) in self.renk_dugme.items():
            r = self.cfg[anahtar]
            b.configure(text=f"{ad}  {hex_(r)}", bg=hex_(r), fg=yazi_rengi(r),
                        activebackground=hex_(r), activeforeground=yazi_rengi(r))
        self.gokkusagi.set(self.cfg["renk_modu"] == "gokkusagi")
        for anahtar, s in self.kaydirici.items():
            s.configure(command="")
            s.set(self.cfg[anahtar])
            s.configure(command=lambda v, a=anahtar: self.kaydir(a, v))

    def degisti(self, **yeni):
        eski = self.cfg
        self.cfg = dalga.clean_cfg({**eski, **yeni})
        if self.cfg == eski:
            return
        self.goster()
        if self.kayit:
            self.after_cancel(self.kayit)
        self.kayit = self.after(150, self.kaydet)

    def kaydet(self):
        self.kayit = None
        try:
            dalga.save_cfg(self.cfg)
        except OSError as e:
            self.durum.configure(text=f"Kaydedilemedi: {e.strerror}", fg="#ff8a80")

    def tema(self, r):
        self.degisti(zemin_rengi=r[0], dalga_rengi=r[1], tepe_rengi=r[2], renk_modu="sabit")
        self.bas(33)

    def renk_sec(self, anahtar, ad):
        rgb, _ = colorchooser.askcolor(hex_(self.cfg[anahtar]), title=f"{ad} rengi", parent=self)
        if rgb:
            ek = {} if anahtar == "zemin_rengi" else {"renk_modu": "sabit"}
            self.degisti(**{anahtar: list(rgb)}, **ek)
            self.bas(33)

    def mod(self):
        self.degisti(renk_modu="gokkusagi" if self.gokkusagi.get() else "sabit")

    def kaydir(self, anahtar, v):
        self.degisti(**{anahtar: float(v)})

    def sifirla(self):
        self.degisti(**dalga.DEFAULTS)
        self.bas(33)

    # ------------------------------------------------------------ onizleme
    def bas(self, led):
        self.ton += .618
        self.son_tus = time.perf_counter()
        self.dalgalar = self.dalgalar[-11:] + [dalga.new_ripple(led, self.son_tus, self.ton)]

    def ciz(self):
        t = time.perf_counter()
        if t - self.son_tus > 3:                        # bosta kalinca ornek dalga
            self.bas(33)
        self.dalgalar = [d for d in self.dalgalar if t - d[2] < self.cfg["omur_saniye"]]
        for led, rgb in dalga.render(self.dalgalar, t, self.cfg).items():
            self.tuval.itemconfigure(self.kutu[led], fill=hex_(rgb),
                                     outline=hex_(min(255, v + 45) for v in rgb))
        self.after(40, self.ciz)

    # ------------------------------------------------------------ efekt sureci
    def durum_yenile(self):
        if dalga.is_running():
            self.durum.configure(text="Efekt çalışıyor, değişiklikler anında uygulanır.", fg=SOLUK)
            self.baslat_dugme.pack_forget()
        else:
            self.durum.configure(text="Efekt kapalı.", fg=SOLUK)
            self.baslat_dugme.pack(side="right", padx=(self.px(10), 0))
        self.after(1000, self.durum_yenile)

    def baslat(self):
        py = os.path.join(os.path.dirname(sys.executable), "pythonw.exe")
        subprocess.Popen([py if os.path.exists(py) else sys.executable,
                          os.path.join(dalga.HERE, "dalga.py")], cwd=dalga.HERE)

    def kapat(self):
        if self.kayit:
            self.after_cancel(self.kayit)
            self.kaydet()
        self.destroy()


def main():
    try:
        ctypes.windll.shcore.SetProcessDpiAwareness(1)
    except (AttributeError, OSError):
        pass
    Pencere().mainloop()


if __name__ == "__main__":
    main()
