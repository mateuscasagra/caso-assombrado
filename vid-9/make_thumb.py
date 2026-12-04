# -*- coding: utf-8 -*-
"""Capa do Ep. 9 "A Noite do Apagão" (16:9, 1280x720).
Regra 28 do guia: o protagonista no lugar da história (agachado na sala escura, com o fone do telefone bege no ouvido,
apavorado), a ameaça revelada (alguém agachado em cima da estante, com brilho vermelho atrás) e a frase da virada."""
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageEnhance

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import ep9 as E  # noqa: E402
import bgs as B  # noqa: E402
from cast import EU  # noqa: E402

OUT = os.path.join(HERE, "capa_noite_do_apagao.jpg")
OW, OH = E.OW, E.OH


def main():
    eu = E.ACT(EU, E._fx(1660), E._fy(1180), 820, [(0, "agacha_fone")], prop="fone", lift=-0.19 * 820, mood="terrified", look=-0.6, noblink=True)
    sh = dict(i=0, dur=5.0, words=[], pauses=[], actors=[])
    sh["actors"] = [dict(desenho="telefone", fora=(0, 99)), eu,
                    E.BREU([E.CEL_LUZ(1, dy=0.45, r=520)], forca=190, buracos=[(2110, 160, 330, 120)])]
    world = E.bg_img("sala_escura").copy()
    E.paste_center(world, E.glow_sprite(420, (230, 20, 20)), 2120, 150, 0.75)          # brilho vermelho atrás do vulto
    for i, a in enumerate(sh["actors"]):
        E.cola_ator(world, sh, a, i, 1.0)
    E.d_vulto_estante(world, sh, dict(de=-5, forca=1.0), 1.0)
    z, cx, cy = 1.2, 1650, 540
    vw, vh = E.WW / z, E.WH / z
    x0 = min(max(cx - vw / 2, 0), E.WW - vw)
    y0 = min(max(cy - vh / 2, 0), E.WH - vh)
    img = world.resize((OW, OH), Image.LANCZOS, box=(x0, y0, x0 + vw, y0 + vh))
    img = ImageEnhance.Brightness(img.convert("RGB")).enhance(1.25).convert("RGBA")
    img.alpha_composite(E.vignette())
    # degradê escuro à esquerda pro texto
    base = Image.new("RGBA", (OW, OH), (0, 0, 0, 0))
    a = np.clip(1 - np.linspace(0, 1, OW) / 0.55, 0, 1)[None, :] * np.ones((OH, 1))
    base.putalpha(Image.fromarray((a * 200).astype(np.uint8)))
    img.alpha_composite(base)
    E.paste_center(img, E.text_img("TINHA ALGUÉM", E.font("Black", 118), E.WHITE), OW * 0.29, 420)
    E.paste_center(img, E.text_img("EM CIMA", E.font("Black", 150), (255, 46, 36), glow=(255, 20, 10)), OW * 0.27, 575)
    E.paste_center(img, E.text_img("DA ESTANTE", E.font("Black", 150), (255, 46, 36), glow=(255, 20, 10)), OW * 0.29, 735)
    st = Image.new("RGBA", (560, 120), (0, 0, 0, 0))
    sd = ImageDraw.Draw(st)
    sd.rounded_rectangle((6, 6, 554, 114), 24, fill=(220, 30, 38), outline=(255, 255, 255), width=6)
    sd.text((280, 62), "ALERTA EXTREMO", font=E.font("Black", 54), fill=E.WHITE, anchor="mm")
    st = st.rotate(-5, expand=True, resample=Image.BICUBIC)
    img.alpha_composite(st, (int(OW * 0.27 - st.width / 2), 200))
    E.paste_center(img, E.text_img(E.HANDLE, E.font("SemiBold", 34), E.WHITE), OW - 220, OH - 50, 0.75)
    img = img.convert("RGB")
    img.resize((1280, 720), Image.LANCZOS).save(OUT, quality=92)
    img.resize((320, 180), Image.LANCZOS).save(os.path.join(HERE, "build", "_capa_pequena.jpg"), quality=90)
    print(OUT)


if __name__ == "__main__":
    main()
