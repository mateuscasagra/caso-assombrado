# -*- coding: utf-8 -*-
"""Capa do Ep. 6 "O Monitor" (16:9, 1280x720).
Regra 28 do guia: o protagonista no lugar da história (de macacão, na sala de vigilância, a luz da tela no rosto),
a ameaça já revelada (a pintura do cinema com o nome THOMAS brilhando, vista pela câmera) e a frase da virada."""
import os

import numpy as np
from PIL import Image, ImageDraw, ImageEnhance

import ep6 as E
from cast import THOMAS_U
from rig import POSES, draw_actor

OUT = os.path.join(E.HERE, "capa_o_monitor.jpg")
OW, OH = E.OW, E.OH


def main():
    world = E.bg_img("pinturas").copy()
    for i, a in ((0, 0.35), (1, 0.35), (2, 0.35), (3, 1.0)):
        pal = Image.open(os.path.join(E.BG, f"pal_{i}.png")).convert("RGBA")
        if a < 1:
            pal.putalpha(pal.getchannel("A").point(lambda v: int(v * a)))
        world.alpha_composite(pal)
    z, cx, cy = 1.85, 1480 / E.WW, 860 / E.WH
    vw, vh = E.WW / z, E.WH / z
    x0 = min(max(cx * E.WW - vw / 2, 0), E.WW - vw)
    y0 = min(max(cy * E.WH - vh / 2, 0), E.WH - vh)
    img = world.resize((OW, OH), Image.LANCZOS, box=(x0, y0, x0 + vw, y0 + vh))
    img = ImageEnhance.Brightness(img.convert("RGB")).enhance(0.62).convert("RGBA")
    nome = Image.open(os.path.join(E.BG, "pal_3.png")).convert("RGBA").resize((OW, OH), Image.LANCZOS, box=(x0, y0, x0 + vw, y0 + vh))
    img.alpha_composite(nome)                                                    # o nome aceso, por cima do escuro
    E.paste_center(img, E.glow_sprite(520, (220, 20, 20)), OW * 0.68, OH * 0.3, 0.55)
    img = E.camhd(img, dict(camhd=dict(cam="CAM 01", relogio=17 * 3600 + 43 * 60), i=0), 0.2)
    img.alpha_composite(E.vignette())
    # luz azul da tela + o Thomas apavorado, com a mão na boca, em primeiro plano
    E.paste_center(img, E.glow_sprite(520, (90, 140, 210)), OW * 0.2, OH * 0.62, 0.35)
    p = dict(POSES["senta_boca"])
    th, ax, ay = draw_actor(THOMAS_U, 1150, p, "terrified", "open", 0.5, False, "mao_boca", False)
    img.alpha_composite(th, (int(OW * 0.19 - ax), int(OH + 640 - ay)))
    # frase da virada (embaixo, à direita, sem cobrir rosto nem o nome)
    base = Image.new("RGBA", (OW, OH), (0, 0, 0, 0))
    a = np.clip((np.linspace(0, 1, OH) - 0.55) / 0.45, 0, 1)[:, None] * np.clip((np.linspace(0, 1, OW) - 0.3) / 0.3, 0, 1)[None, :]
    base.putalpha(Image.fromarray((a * 220).astype(np.uint8)))
    img.alpha_composite(base)
    E.paste_center(img, E.text_img("ELA PINTOU", E.font("Black", 120), E.WHITE), OW * 0.68, 790)
    E.paste_center(img, E.text_img("O MEU NOME", E.font("Black", 132), (255, 46, 36), glow=(255, 20, 10)), OW * 0.68, 935)
    st = Image.new("RGBA", (600, 120), (0, 0, 0, 0))
    sd = ImageDraw.Draw(st)
    sd.rounded_rectangle((6, 6, 594, 114), 24, fill=(220, 30, 38), outline=(255, 255, 255), width=6)
    sd.text((300, 62), "R$ 200 POR HORA", font=E.font("Black", 54), fill=E.WHITE, anchor="mm")
    st = st.rotate(5, expand=True, resample=Image.BICUBIC)
    img.alpha_composite(st, (int(OW * 0.66 - st.width / 2), 560))
    E.paste_center(img, E.text_img(E.HANDLE, E.font("SemiBold", 34), E.WHITE), OW - 220, OH - 50, 0.75)
    img = img.convert("RGB")
    img.resize((1280, 720), Image.LANCZOS).save(OUT, quality=92)
    img.resize((320, 180), Image.LANCZOS).save(os.path.join(E.HERE, "_capa_pequena.jpg"), quality=90)
    print(OUT)


if __name__ == "__main__":
    main()
