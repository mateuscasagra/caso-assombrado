# -*- coding: utf-8 -*-
"""Capa do Short O Assobiador (1080x1920) no estilo do canal: texto branco + amarelo, selo vermelho,
a sombra do assobiador atrás da persiana trancada, notas brilhando e as crianças apavoradas na frente."""
import math
import os

import numpy as np
from PIL import Image, ImageDraw, ImageEnhance, ImageFilter

import bgs
import ep3 as E
from cast import EU, HOLDEN
from rig import POSES, draw_actor

OW, OH = 1080, 1920
OUT = os.path.join(E.HERE, "capa_o_assobiador.jpg")


def shadow_on_canvas(world):
    """silhueta alta e magra parada atrás da lona, levemente inclinada (cabeça acima da média)"""
    x0, y0, x1, y1 = bgs.CANVAS
    cw, ch = x1 - x0, y1 - y0
    m = Image.new("L", (cw, ch), 0)
    d = ImageDraw.Draw(m)
    sx = cw * 0.5
    hy = 500                       # topo da cabeça (abaixo do título)
    hr = 92
    d.ellipse((sx - hr * 0.85, hy, sx + hr * 0.85, hy + hr * 2.5), fill=255)
    d.polygon([(sx - 22, hy + hr * 2.3), (sx + 22, hy + hr * 2.3), (sx + 26, hy + 290), (sx - 26, hy + 290)], fill=255)
    d.polygon([(sx - 120, hy + 290), (sx + 120, hy + 290), (sx + 90, ch), (sx - 90, ch)], fill=255)
    d.ellipse((sx - 130, hy + 270, sx + 130, hy + 340), fill=255)
    for sg in (-1, 1):   # braços compridos demais, pendendo abaixo do joelho
        d.line((sx + sg * 118, hy + 310, sx + sg * 175, hy + 900), fill=255, width=34)
        for k in range(3):   # dedos longos
            d.line((sx + sg * 175, hy + 900, sx + sg * (175 + (k - 1) * 26), hy + 1010), fill=255, width=11)
    m = m.filter(ImageFilter.GaussianBlur(9))
    reg = world.crop((x0, y0, x1, y1))
    a = np.asarray(reg, np.float32)
    mm = np.asarray(m, np.float32)[..., None] / 255 * 0.9
    a[..., :3] *= (1 - mm)
    world.paste(Image.fromarray(a.astype(np.uint8), "RGBA"), (x0, y0))


def main():
    world = E.bg_img("janela").copy()
    # luz fria vazando pelas bordas da lona
    x0, y0, x1, y1 = bgs.CANVAS
    E.paste_center(world, E.glow_sprite(700, (90, 130, 230)), (x0 + x1) / 2, (y0 + y1) / 2 - 80, 0.35)
    shadow_on_canvas(world)
    for (lx, ly) in bgs.LOCKS:
        E.paste_center(world, E.lock_img(0.0), lx, ly - 12)
    # recorte 1080x1920 do mundo 1296x2304
    s = OH / E.WH * 1.06
    bg = world.resize((int(E.WW * s), int(E.WH * s)), Image.LANCZOS)
    cx0 = (bg.width - OW) // 2
    cy0 = int((bg.height - OH) * 0.35)
    img = bg.crop((cx0, cy0, cx0 + OW, cy0 + OH))
    rgb = ImageEnhance.Brightness(img.convert("RGB")).enhance(0.8)
    img = rgb.convert("RGBA")
    # notas musicais brilhando (o assobio)
    for k, (x, y, sc, rot) in enumerate(((250, 820, 1.25, -14), (820, 700, 1.05, 12), (900, 1040, 0.85, -8), (175, 1110, 0.8, 10))):
        E.paste_center(img, E.glow_sprite(110, (120, 180, 255)), x, y, 0.35)
        E.paste_center(img, E.note_img(k), x, y, 1.0, sc, rot)
    # crianças apavoradas de costas pra janela
    for spec, x, h, pose, flip in ((EU, 0.25, 760, "hands_face", False), (HOLDEN, 0.79, 720, "hands_up", True)):
        im, ax, ay = draw_actor(spec, h, POSES[pose], "terrified", "open", 0.0, True, flip=flip)
        img.alpha_composite(im, (int(x * OW - ax), int(1900 - ay)))
    # escurece o topo para o texto
    top = Image.new("RGBA", (OW, OH), (0, 0, 0, 0))
    td = ImageDraw.Draw(top)
    for yy in range(720):
        td.line((0, yy, OW, yy), fill=(0, 0, 0, int(225 * (1 - yy / 720) ** 1.2)))
    img.alpha_composite(top)
    img.alpha_composite(E.vignette())
    # textos
    E.paste_center(img, E.text_img("NUNCA OLHE", E.font("Black", 128), E.WHITE), OW / 2, 330)
    E.paste_center(img, E.text_img("O ASSOBIADOR", E.font("Black", 128), E.YELLOW, glow=(255, 150, 20)), OW / 2, 490)
    st = Image.new("RGBA", (420, 120), (0, 0, 0, 0))
    sd = ImageDraw.Draw(st)
    sd.rounded_rectangle((6, 6, 414, 114), 22, fill=(220, 30, 38), outline=(255, 255, 255), width=5)
    sd.text((210, 62), "3:03 DA MANHÃ", font=E.font("Black", 46), fill=E.WHITE, anchor="mm")
    st = st.rotate(-6, expand=True, resample=Image.BICUBIC)
    img.alpha_composite(st, (int(OW / 2 - st.width / 2), 95))
    E.paste_center(img, E.text_img(E.HANDLE, E.font("SemiBold", 30), E.WHITE), OW / 2, 1880, 0.7)
    img.convert("RGB").save(OUT, quality=93)
    print(OUT)


if __name__ == "__main__":
    main()
