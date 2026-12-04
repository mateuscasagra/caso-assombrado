# -*- coding: utf-8 -*-
"""Capa do Ep. 5 "O Outro" (16:9, 1280x720).
Regra 28 do guia: protagonista no lugar da história (o corredor, olhando a cozinha), a ameaça já revelada
(o Outro igual a ele, de moletom, com o sorriso macabro, do lado da mãe feliz) e a frase da virada."""
import os

import numpy as np
from PIL import Image, ImageDraw, ImageEnhance

import ep5 as E
from cast import LEO, MAE, OUTRO
from rig import POSES, draw_actor

OUT = os.path.join(E.HERE, "capa_o_outro.jpg")
OW, OH = E.OW, E.OH


def escurecer(im, k):
    a = np.asarray(im, np.float32).copy()
    a[..., :3] *= 1 - k
    return Image.fromarray(a.astype(np.uint8), "RGBA")


def main():
    world = E.bg_img("cozinha_porta").copy()
    z, cx, cy = 1.2, 0.58, 0.5
    vw, vh = E.WW / z, E.WH / z
    x0 = min(max(cx * E.WW - vw / 2, 0), E.WW - vw)
    y0 = min(max(cy * E.WH - vh / 2, 0), E.WH - vh)
    img = world.resize((OW, OH), Image.LANCZOS, box=(x0, y0, x0 + vw, y0 + vh))
    img = ImageEnhance.Brightness(img.convert("RGB")).enhance(0.6).convert("RGBA")
    E.paste_center(img, E.glow_sprite(560, (190, 20, 20)), OW * 0.74, OH * 0.4, 0.75)
    # a mãe feliz, abraçada com o Outro (que olha pra você com o sorriso macabro)
    mae, ax, ay = draw_actor(MAE, 900, POSES["hug"], "happy", "closed", 0.5, False)
    img.alpha_composite(escurecer(mae, 0.12), (int(OW * 0.6 - ax), int(OH + 260 - ay)))
    outro, ax, ay = draw_actor(OUTRO, 1000, POSES["stand"], "grin", "open", 0.0, False)
    img.alpha_composite(escurecer(outro, 0.05), (int(OW * 0.8 - ax), int(OH + 300 - ay)))
    img.alpha_composite(E.vignette())
    # você, apavorado, em primeiro plano (de uniforme), na porta da cozinha
    leo, ax, ay = draw_actor(LEO, 1250, POSES["flinch"], "terrified", "open", 0.7, False)
    img.alpha_composite(leo, (int(OW * 0.2 - ax), int(OH + 700 - ay)))
    topo = Image.new("RGBA", (OW, OH), (0, 0, 0, 0))
    a = np.clip(1 - np.linspace(0, 1, OH) / 0.6, 0, 1)[:, None] * np.clip(1 - np.linspace(0, 1, OW) / 0.75, 0, 1)[None, :]
    topo.putalpha(Image.fromarray((a * 210).astype(np.uint8)))
    img.alpha_composite(topo)
    E.paste_center(img, E.text_img("AQUELE", E.font("Black", 130), E.WHITE), OW * 0.3, 300)
    E.paste_center(img, E.text_img("NÃO SOU EU", E.font("Black", 140), (255, 46, 36), glow=(255, 20, 10)), OW * 0.33, 450)
    st = Image.new("RGBA", (520, 120), (0, 0, 0, 0))
    sd = ImageDraw.Draw(st)
    sd.rounded_rectangle((6, 6, 514, 114), 24, fill=(220, 30, 38), outline=(255, 255, 255), width=6)
    sd.text((260, 62), "“QUEM É VOCÊ?”", font=E.font("Black", 50), fill=E.WHITE, anchor="mm")
    st = st.rotate(-5, expand=True, resample=Image.BICUBIC)
    img.alpha_composite(st, (int(OW * 0.28 - st.width / 2), 70))
    E.paste_center(img, E.text_img(E.HANDLE, E.font("SemiBold", 34), E.WHITE), OW - 220, OH - 50, 0.75)
    img = img.convert("RGB")
    img.resize((1280, 720), Image.LANCZOS).save(OUT, quality=92)
    img.resize((320, 180), Image.LANCZOS).save(os.path.join(E.HERE, "_capa_pequena.jpg"), quality=90)
    print(OUT)


if __name__ == "__main__":
    main()
