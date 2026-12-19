"""README gorsellerini dalga.py icindeki gercek efekt hesabindan uretir (Pillow gerekir).

Gorseller tamamen kodla cizilir; urun fotografi veya baska bir kaynak kullanilmaz.
"""
import os
import sys

from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont

KOK = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, KOK)
import dalga  # noqa: E402

CIKTI = os.path.join(KOK, "gorseller")
U, KENAR, SS = 52, 34, 2            # tus birimi (px), kenar, kenar yumusatma carpani
YAZI = {0: "Esc", 1: '"', 79: "Sil", 85: "Del", 2: "Tab", 86: "PgUp", 3: "Caps", 81: "Enter",
        87: "PgDn", 4: "Shift", 70: "Shift", 82: "↑", 88: "End", 5: "Ctrl", 11: "Win", 17: "Alt",
        35: "", 53: "AltGr", 59: "Ctrl", 77: "←", 83: "↓", 89: "→", 80: ","}
YAZI.update({12 + 6 * i: f"F{i + 1}" for i in range(12)})
for ilk, harfler in ((7, "1234567890*-"), (8, "QWERTYUIOPĞÜ"), (9, "ASDFGHJKLŞİ"), (10, "ZXCVBNMÖÇ.")):
    YAZI.update({ilk + 6 * i: h for i, h in enumerate(harfler)})


def font(px):
    for ad in ("segoeui.ttf", "DejaVuSans.ttf"):
        try:
            return ImageFont.truetype(ad, px)
        except OSError:
            pass
    return ImageFont.load_default(px)


def kare(dalgalar, t, cfg):
    renk = dalga.render(dalgalar, t, cfg)
    w, h = int(16 * U + 2 * KENAR), int(6.25 * U + 2 * KENAR)
    S = SS
    kutu = {}
    for led, (x, y) in dalga.POS.items():
        g = dalga.GENIS.get(led, 1)
        y0 = y + (.25 if y else 0)
        kutu[led] = [(KENAR + (x - g / 2) * U + 3) * S, (KENAR + y0 * U + 3) * S,
                     (KENAR + (x + g / 2) * U - 3) * S, (KENAR + (y0 + 1) * U - 3) * S]
    im = Image.new("RGB", (w * S, h * S), (13, 17, 23))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([8 * S, 8 * S, (w - 8) * S, (h - 8) * S], 20 * S, fill=(24, 31, 42),
                        outline=(58, 74, 94), width=2 * S)
    isik = Image.new("RGB", im.size)
    di = ImageDraw.Draw(isik)
    for led, k in kutu.items():
        di.rounded_rectangle([k[0] - 4 * S, k[1] - 4 * S, k[2] + 4 * S, k[3] + 4 * S], 10 * S, fill=renk[led])
    im = ImageChops.screen(im, isik.filter(ImageFilter.GaussianBlur(7 * S)))
    d = ImageDraw.Draw(im)
    f = font(14 * S)
    for led, k in kutu.items():
        r = renk[led]
        d.rounded_rectangle(k, 8 * S, fill=tuple(int(a * .62 + c * .38) for a, c in zip((30, 42, 58), r)),
                            outline=tuple(min(255, 40 + c) for c in r), width=S)
        d.text(((k[0] + k[2]) / 2, (k[1] + k[3]) / 2), YAZI.get(led, ""), font=f, anchor="mm",
               fill=tuple(min(255, 110 + int(c * .6)) for c in r))
    cx, cy, rr = (KENAR + 15.5 * U) * S, (KENAR + .5 * U) * S, 19 * S      # ses dugmesi
    d.ellipse([cx - rr, cy - rr, cx + rr, cy + rr], fill=(44, 56, 72), outline=(96, 116, 140), width=2 * S)
    return im.resize((w, h), Image.LANCZOS)


def main():
    cfg = dalga.DEFAULTS
    os.makedirs(CIKTI, exist_ok=True)
    G = 33                                           # G tusu
    basis = [(G, 0.0), (0, 1.5), (89, 1.9), (2 + 6 * 3, 3.2), (10 + 6 * 6, 3.4), (35, 3.6)]
    dalgalar = [dalga.new_ripple(led, t, 0) for led, t in basis]
    adim, n = .07, 75
    kareler = [kare(dalgalar, i * adim, cfg) for i in range(n)]
    palet = kareler[6].quantize(128)
    kareler = [k.quantize(palette=palet, dither=Image.Dither.NONE) for k in kareler]
    kareler[0].save(os.path.join(CIKTI, "dalga.gif"), save_all=True, append_images=kareler[1:],
                    duration=int(adim * 1000), loop=0, optimize=True)
    tek = [dalga.new_ripple(G, 0.0, 0)]
    anlar = [kare(tek, t, cfg).resize((450, 196), Image.LANCZOS) for t in (.06, .25, .45, .7)]
    w, h = anlar[0].size
    serit = Image.new("RGB", (w * 2 + 12, (h + 34) * 2), (13, 17, 23))
    d = ImageDraw.Draw(serit)
    for i, (a, t) in enumerate(zip(anlar, ("0,06 sn", "0,25 sn", "0,45 sn", "0,70 sn"))):
        x, y = (i % 2) * (w + 12), (i // 2) * (h + 34)
        serit.paste(a, (x, y + 30))
        d.text((x + w / 2, y + 16), t, font=font(16), anchor="mm", fill=(190, 225, 245))
    serit.save(os.path.join(CIKTI, "asamalar.png"), optimize=True)

    # hazir temalar ve gokkusagi
    temalar = [(ad, dict(cfg, zemin_rengi=z, dalga_rengi=d1, tepe_rengi=t1), tek)
               for ad, (z, d1, t1) in dalga.TEMALAR.items()]
    cok = [dalga.new_ripple(led, t, ton) for led, t, ton in
           ((14, .0, 0), (33, .12, .33), (63, .05, .6), (59, .2, .83))]
    temalar.append(("Her tuşta farklı renk", dict(cfg, renk_modu="gokkusagi"), cok))
    w, h = 384, 168
    tablo = Image.new("RGB", (w * 3 + 24, (h + 32) * 3), (13, 17, 23))
    d = ImageDraw.Draw(tablo)
    for i, (ad, c, dal) in enumerate(temalar):
        x, y = (i % 3) * (w + 12), (i // 3) * (h + 32)
        tablo.paste(kare(dal, .4, c).resize((w, h), Image.LANCZOS), (x, y + 28))
        d.text((x + w / 2, y + 15), ad, font=font(15), anchor="mm", fill=(215, 225, 235))
    tablo.save(os.path.join(CIKTI, "temalar.png"), optimize=True)


if __name__ == "__main__":
    main()
