# -*- coding: utf-8 -*-
"""Capa do Short (1080x1920) no estilo das thumbs do canal de referência:
texto grande branco + amarelo, selo vermelho, personagem assustado com suor, criatura de olhos brilhando,
círculo vermelho + seta apontando."""
import math
import os

from PIL import Image, ImageDraw, ImageEnhance, ImageFilter

import piloto as P
from cast import KATIA, VALQUIRIA
from chars import creature, person

OW, OH = 1080, 1920
OUT = os.path.join(P.HERE, "capa_et_de_varginha.jpg")


def main():
    bg = Image.open(os.path.join(P.BG, "muro.png")).convert("RGB")
    s = max(OW / bg.width, OH / bg.height) * 1.08
    bg = bg.resize((int(bg.width * s), int(bg.height * s)), Image.LANCZOS)
    x0, y0 = (bg.width - OW) // 2, int((bg.height - OH) * 0.55)
    bg = bg.crop((x0, y0, x0 + OW, y0 + OH))
    bg = ImageEnhance.Brightness(bg).enhance(0.8).filter(ImageFilter.GaussianBlur(2))
    img = bg.convert("RGBA")
    # brilho vermelho atrás da criatura
    g = P.red_glow(None, 420)
    P.paste_center(img, g, OW * 0.66, 1010, 0.75)
    # criatura agachada junto ao muro
    cim, ax, ay = creature(1300)
    k = 760 / 1300
    cim = cim.resize((int(cim.width * k), int(cim.height * k)), Image.LANCZOS)
    cx, cy = OW * 0.66, 1330
    img.alpha_composite(cim, (int(cx - ax * k), int(cy - ay * k)))
    # olhos: posição aproximada para o círculo
    eyes_y = cy - ay * k + cim.height * 0.36
    # personagens assustadas em primeiro plano
    for spec, x, h, mood, pose, look in ((KATIA, 0.22, 900, "terrified", "hands_face", 1.0),
                                        (VALQUIRIA, 0.44, 760, "scared", "scared", 1.0)):
        pim, pax, pay = person(spec, mood, "open", pose, "stand", look, 900)
        kk = h / 900
        pim = pim.resize((int(pim.width * kk), int(pim.height * kk)), Image.LANCZOS)
        img.alpha_composite(pim, (int(x * OW - pax * kk), int(1830 - pay * kk)))
    # escurece o topo para o texto
    top = Image.new("RGBA", (OW, OH), (0, 0, 0, 0))
    td = ImageDraw.Draw(top)
    for yy in range(780):
        td.line((0, yy, OW, yy), fill=(0, 0, 0, int(200 * (1 - yy / 780) ** 1.3)))
    img.alpha_composite(top)
    # textos
    P.paste_center(img, P.text_img("ELAS VIRAM", P.font("Black", 128), P.WHITE), OW / 2, 340)
    P.paste_center(img, P.text_img("ISSO NO MURO", P.font("Black", 128), P.YELLOW, glow=(255, 150, 20)), OW / 2, 490)
    # selo CASO REAL
    st = Image.new("RGBA", (440, 120), (0, 0, 0, 0))
    sd = ImageDraw.Draw(st)
    sd.rounded_rectangle((6, 6, 434, 114), 22, fill=(220, 30, 38), outline=(255, 255, 255), width=5)
    sd.text((220, 62), "CASO REAL · 1996", font=P.font("Black", 44), fill=P.WHITE, anchor="mm")
    st = st.rotate(-6, expand=True, resample=Image.BICUBIC)
    img.alpha_composite(st, (int(OW / 2 - st.width / 2), 95))
    # marca
    P.paste_center(img, P.text_img(P.HANDLE, P.font("SemiBold", 30), P.WHITE), OW / 2, 1880, 0.7)
    out = img.convert("RGB")
    out.save(OUT, quality=93)
    out.resize((360, 640), Image.LANCZOS).save(os.path.join(P.BUILD, "_capa_small.jpg"), quality=90)
    print(OUT)


if __name__ == "__main__":
    main()
