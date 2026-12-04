# -*- coding: utf-8 -*-
"""Capa do Short "O Outro" (1080x1920). Regra 28: você no lugar da história (o corredor), a ameaça revelada
(o Outro parado no vão aceso da cozinha, sorrindo) e a frase da virada. Montada com o próprio motor 2.5D (cenário em camadas).
Uso: python make_thumb_short.py"""
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageEnhance, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.argv = ["ep12.py", "--plan"]
import ep12 as E  # noqa: E402
import cenas12 as C2  # noqa: E402
from cast import LEO, OUTRO  # noqa: E402
from rig import POSES, draw_actor  # noqa: E402

OW, OH = E.OW, E.OH


def main():
    sh = dict(i=0, dur=3.0, words=[], pauses=[], bg="corredor", foco=0.0,
              cam25=[(0, 720, 1000, 1.45, 0.2)],
              actors=[E.ACT(OUTRO, E._fx(732), E._fy(C2.CO_VAO[3] - 4), 470, [(0, "stand")], mood="grin", noblink=True, escuro=0.25,
                            d25=1.8)])
    fr, *_ = E.frame25(sh, 1.0)
    vazio, *_ = E.frame25(dict(sh, actors=[]), 1.0)           # o mesmo quadro sem ele: o brilho vermelho vai ATRÁS dele
    dif = np.abs(np.asarray(fr, np.float32) - np.asarray(vazio, np.float32)).max(axis=2) > 6
    mask = Image.fromarray((dif * 255).astype(np.uint8)).filter(ImageFilter.MaxFilter(3))
    E.paste_center(vazio, E.glow_sprite(420, (200, 20, 20)), OW * 0.5, OH * 0.47, 0.8)
    vazio.paste(fr, (0, 0), mask)
    fr = vazio
    a = np.asarray(fr.convert("RGB"), np.float32)
    lum = np.clip(a.mean(axis=2, keepdims=True) / 255, 0, 1)
    a = a * (np.array((0.78, 0.86, 1.18)) * (1 - lum) + np.array((1.08, 1.0, 0.9)) * lum) * 0.8
    img = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)).convert("RGBA")
    img.alpha_composite(E.vignette())
    # você em primeiro plano, mão na boca, de costas pra câmera meio de lado
    leo, ax, ay = draw_actor(LEO, 1500, POSES["flinch"], "terrified", "open", 0.35, True)
    img.alpha_composite(leo, (int(OW * 0.3 - ax), int(OH + 640 - ay)))
    topo = Image.new("RGBA", (OW, OH), (0, 0, 0, 0))
    g = np.clip(1 - np.linspace(0, 1, OH) / 0.33, 0, 1) ** 1.1
    topo.putalpha(Image.fromarray((g[:, None] * np.ones((1, OW)) * 225).astype(np.uint8)))
    img.alpha_composite(topo)
    E.paste_center(img, E.text_img("ELE TEM", E.font("Black", 150), E.WHITE), OW / 2, 340)
    E.paste_center(img, E.text_img("A MINHA VOZ", E.font("Black", 150), (255, 204, 32), glow=(255, 120, 20)), OW / 2, 500)
    st = Image.new("RGBA", (560, 120), (0, 0, 0, 0))
    sd = ImageDraw.Draw(st)
    sd.rounded_rectangle((6, 6, 554, 114), 24, fill=(220, 30, 38), outline=(255, 255, 255), width=6)
    sd.text((280, 62), "CHEGUEI MAIS CEDO", font=E.font("Black", 46), fill=E.WHITE, anchor="mm")
    st = st.rotate(-6, expand=True, resample=Image.BICUBIC)
    img.alpha_composite(st, (int(OW / 2 - st.width / 2), 70))
    E.paste_center(img, E.text_img(E.HANDLE, E.font("SemiBold", 30), E.WHITE), OW / 2, OH - 60, 0.75)
    img = ImageEnhance.Contrast(img.convert("RGB")).enhance(1.08)
    out = os.path.join(HERE, "capa_o_outro_short.jpg")
    img.save(out, quality=92)
    print(out)


if __name__ == "__main__":
    main()
