# -*- coding: utf-8 -*-
"""Capa do Short Charlie Charlie (1080x1920) no estilo do canal: texto branco + amarelo, selo vermelho,
alunos apavorados, a sombra do Charlie atrás e os lápis em X na carteira (apontando para o SIM)."""
import os

from PIL import Image, ImageDraw, ImageEnhance, ImageFilter

import ep2 as E
from cast import BIA, DAVI
from rig import POSES, charlie_part, draw_actor

OW, OH = 1080, 1920
OUT = os.path.join(E.HERE, "capa_charlie_charlie.jpg")


def main():
    bg = Image.open(os.path.join(E.BG, "sala.png")).convert("RGB")
    s = max(OW / bg.width, OH / bg.height) * 1.1
    bg = bg.resize((int(bg.width * s), int(bg.height * s)), Image.LANCZOS)
    x0, y0 = (bg.width - OW) // 2, int((bg.height - OH) * 0.4)
    bg = bg.crop((x0, y0, x0 + OW, y0 + OH))
    bg = ImageEnhance.Brightness(bg).enhance(0.55).filter(ImageFilter.GaussianBlur(2))
    img = bg.convert("RGBA")
    # brilho frio atrás da sombra
    E.paste_center(img, E.glow_sprite(560, (110, 140, 255)), OW * 0.5, 1050, 0.55)
    # sombra do Charlie
    ch, ax, ay = charlie_part(1300)
    img.alpha_composite(ch, (int(OW * 0.5 - ax), int(1920 - ay)))
    # carteira com papel e lápis (vista de cima, inclinada)
    paste = E.paste_center
    paste(img, E.paper_img(420, 340, True), OW * 0.5, 1640, 1.0, 1.0, -6)
    paste(img, E.pencil_img(380, (250, 196, 30)), OW * 0.5, 1640, 1.0, 1.0, -6)
    paste(img, E.pencil_img(380, (240, 170, 40)), OW * 0.5, 1640, 1.0, 1.0, 90 + 42 - 6)
    # alunos apavorados
    for spec, x, h, mood, pose in ((BIA, 0.16, 700, "terrified", "hands_face"), (DAVI, 0.85, 680, "terrified", "hands_up")):
        im, pax, pay = draw_actor(spec, h, POSES[pose], mood, "open", 0.0, False)
        img.alpha_composite(im, (int(x * OW - pax), int(1890 - pay)))
    # escurece o topo para o texto
    top = Image.new("RGBA", (OW, OH), (0, 0, 0, 0))
    td = ImageDraw.Draw(top)
    for yy in range(760):
        td.line((0, yy, OW, yy), fill=(0, 0, 0, int(210 * (1 - yy / 760) ** 1.3)))
    img.alpha_composite(top)
    # textos
    paste(img, E.text_img("NUNCA CHAME", E.font("Black", 120), E.WHITE), OW / 2, 340)
    paste(img, E.text_img("O CHARLIE", E.font("Black", 150), E.YELLOW, glow=(255, 150, 20)), OW / 2, 500)
    st = Image.new("RGBA", (440, 120), (0, 0, 0, 0))
    sd = ImageDraw.Draw(st)
    sd.rounded_rectangle((6, 6, 434, 114), 22, fill=(220, 30, 38), outline=(255, 255, 255), width=5)
    sd.text((220, 62), "CASO REAL · 2015", font=E.font("Black", 44), fill=E.WHITE, anchor="mm")
    st = st.rotate(-6, expand=True, resample=Image.BICUBIC)
    img.alpha_composite(st, (int(OW / 2 - st.width / 2), 95))
    paste(img, E.text_img(E.HANDLE, E.font("SemiBold", 30), E.WHITE), OW / 2, 1880, 0.7)
    out = img.convert("RGB")
    out.save(OUT, quality=93)
    print(OUT)


if __name__ == "__main__":
    main()
