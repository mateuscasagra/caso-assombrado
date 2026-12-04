# -*- coding: utf-8 -*-
"""Capa do Short "O Pedido das 3 da Manhã" (1080x1920).
Regra 28: o protagonista no lugar da história (motoboy de capacete vermelho no fim da rua de terra, apavorado, celular na mão),
a ameaça revelada (o rosto pálido espiando do mato, atrás dele) e a frase da virada (a última mensagem do cliente)."""
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageEnhance, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import ep10 as E  # noqa: E402
from cast import EU  # noqa: E402

OUT = os.path.join(HERE, "capa_entregador.jpg")
OW, OH = E.OW, E.OH


def rosto(img, x, y, s, k=1.0):
    lay = Image.new("RGBA", img.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    for j in range(14):
        a = np.radians(200 + j * 10)
        d.line((x + np.cos(a) * 70 * s, y - 80 * s + np.sin(a) * 40 * s, x + np.cos(a) * 120 * s, y + 160 * s), fill=(8, 8, 10, 255), width=int(10 * s))
    d.ellipse((x - 95 * s, y - 130 * s, x + 95 * s, y + 120 * s), fill=(200, 200, 192, 255))
    d.ellipse((x - 100 * s, y - 150 * s, x + 100 * s, y - 40 * s), fill=(8, 8, 10, 255))
    for sx in (-1, 1):
        d.ellipse((x + sx * 42 * s - 22 * s, y - 24 * s, x + sx * 42 * s + 22 * s, y + 16 * s), fill=(4, 4, 6, 255))
        d.ellipse((x + sx * 42 * s - 4 * s, y - 8 * s, x + sx * 42 * s + 4 * s, y), fill=(230, 230, 230, 255))
    d.arc((x - 60 * s, y + 10 * s, x + 60 * s, y + 90 * s), 15, 165, fill=(50, 20, 20, 255), width=int(7 * s))
    img.alpha_composite(E._alpha(lay.filter(ImageFilter.GaussianBlur(2 * s)), k))


def main():
    img = E.bg_img("terreno").copy()
    img = ImageEnhance.Brightness(img.convert("RGB")).enhance(1.5).convert("RGBA")
    E.paste_center(img, E.glow_sprite(420, (140, 160, 210)), 990, 1250, 0.4)
    pose = dict(E.POSES["stand"])
    pose["la"], pose["ra"], pose["tilt"] = (-6, -2), (6, 2), -9
    lo, lax, lay_ = E.draw_actor(E.LOUCO, 820, pose, "grin", "open", -0.3, False, None, False)
    lo = E.luz_ator(lo, (0.95, 1.0, 1.12), (0.5, 0.55, 0.7), 1, (190, 210, 255))
    img.alpha_composite(lo, (int(1000 - lax), int(1780 - lay_)))                       # de pé no mato, atrás dele, olhando
    d = ImageDraw.Draw(img)
    rng = np.random.default_rng(12)
    for j in range(46):                                                                 # o capim da frente cobrindo as pernas (folhas soltas, vários tons)
        x = rng.uniform(720, 1290)
        alt = rng.uniform(150, 420)
        incl = rng.uniform(-60, 60)
        tom = rng.uniform(0, 1)
        cor = (int(18 + 26 * tom), int(26 + 34 * tom), int(20 + 22 * tom), 255)
        lw_ = rng.uniform(5, 11)
        d.polygon([(x - lw_, 1810), (x + incl, 1810 - alt), (x + lw_, 1810)], fill=cor)
        if tom > 0.6:
            d.line((x + incl * 0.5, 1810 - alt * 0.5, x + incl, 1810 - alt), fill=(120, 140, 170, 140), width=2)
    eu, ax, ay = E.draw_actor(EU, 1250, dict(E.POSES["phone"]), "terrified", "open", -0.5, False, "phone", False)
    eu = E.luz_ator(eu, *E.LUZ_BG["terreno"])
    img.alpha_composite(eu, (int(430 - ax), int(2380 - ay)))
    E.paste_center(img, E.glow_sprite(420, (120, 170, 255)), 640, 1500, 0.35)             # luz do celular no rosto
    img = img.resize((OW, OH), Image.LANCZOS, box=(108, 192, 1188, 2112))
    img.alpha_composite(E.vignette())
    E.paste_center(img, E.glow_sprite(170, (190, 200, 240)), 902, 168, 0.55)                 # a lua acesa (a vinheta apagava)
    ImageDraw.Draw(img).ellipse((902 - 66, 168 - 66, 902 + 66, 168 + 66), fill=(232, 232, 220, 255))
    ImageDraw.Draw(img).ellipse((872, 150, 896, 172), fill=(206, 206, 194, 255))
    # degradê no topo pro texto
    base = Image.new("RGBA", (OW, OH), (0, 0, 0, 0))
    a = np.clip(1 - np.linspace(0, 1, OH) / 0.36, 0, 1)[:, None] * np.ones((1, OW))
    base.putalpha(Image.fromarray((a * 170).astype(np.uint8)))
    img.alpha_composite(base)
    E.paste_center(img, E.text_img("O CLIENTE MANDOU:", E.font("Black", 78), E.WHITE), OW / 2, 250)
    bal = Image.new("RGBA", (900, 330), (0, 0, 0, 0))
    bd = ImageDraw.Draw(bal)
    bd.rounded_rectangle((10, 10, 890, 320), 60, fill=(250, 250, 248, 255), outline=(220, 30, 38), width=8)
    bd.text((450, 112), "JÁ TÔ ATRÁS", font=E.font("Black", 104), fill=(210, 24, 30), anchor="mm")
    bd.text((450, 228), "DE VOCÊ", font=E.font("Black", 104), fill=(210, 24, 30), anchor="mm")
    E.paste_center(img, bal, OW / 2, 470, 1.0, 1.0, -3)
    st = Image.new("RGBA", (560, 110), (0, 0, 0, 0))
    sd = ImageDraw.Draw(st)
    sd.rounded_rectangle((6, 6, 554, 104), 24, fill=LARANJA, outline=(255, 255, 255), width=6)
    sd.text((280, 56), "PEDIDO ÀS 03:00", font=E.font("Black", 50), fill=E.WHITE, anchor="mm")
    E.paste_center(img, st, OW / 2, 700, 1.0, 1.0, 4)
    E.paste_center(img, E.text_img(E.HANDLE, E.font("SemiBold", 34), E.WHITE), OW / 2, OH - 90, 0.75)
    img = img.convert("RGB")
    img.save(OUT, quality=92)
    img.resize((270, 480), Image.LANCZOS).save(os.path.join(HERE, "build", "_capa_pequena.jpg"), quality=90)
    print(OUT)


LARANJA = (250, 110, 30)

if __name__ == "__main__":
    main()
