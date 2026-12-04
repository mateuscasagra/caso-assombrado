# -*- coding: utf-8 -*-
"""Capa VERTICAL (1080x1920) do Short "O Chupa-Cabra" — v2 (feedback do dono: frase fraca; quer a cabra caída,
o avô e o neto assustados e o Chupa-Cabra ESCONDIDO).
Composição: curral à noite; no alto, a coisa espiando por trás da cumeeira (só cabeça, olho vermelho e espinhos);
no meio, a frase; embaixo, a lanterna do avô em cima da cabra caída, avô e neto apavorados. Texto não cobre rosto.
Saída: capa_chupa_cabra.jpg"""
import os

import numpy as np
from PIL import Image, ImageDraw, ImageEnhance

import bgs as B
import criatura as CR
import ep7 as E
from cast import AVO, NETO
from rig import POSES, draw_actor

OW, OH = 1080, 1920
WW, WH = 1296, 2304


def main():
    # mundo inteiro do curral (1296x2304), montado no tamanho do mundo e reduzido no fim
    w = Image.open(os.path.join(E.BG, "curral.png")).convert("RGBA")
    w = ImageEnhance.Brightness(w.convert("RGB")).enhance(0.62).convert("RGBA")
    telhado = w.crop((0, B.CU_CUMEEIRA + 20, WW, 720))                     # pra esconder o corpo da coisa atrás
    # o Chupa-Cabra espiando por trás da cumeeira: corpo atrás do telhado, só a cabeça e os espinhos aparecem
    im, ax, ay, (ex, ey) = CR.criatura_img("agachado", 3, 1.0, 1.0, 0.75, 640)
    arr = np.asarray(im, np.float32).copy()
    arr[..., :3] *= 0.55                                                     # no escuro
    im = Image.fromarray(arr.astype(np.uint8), "RGBA")
    cx, base = 1010, B.CU_CUMEEIRA + 300
    x0, y0 = int(cx - ax), int(base - ay)
    w.alpha_composite(im, (x0, y0))
    w.alpha_composite(telhado, (0, B.CU_CUMEEIRA + 20))
    gx = E.glow_sprite(150, (255, 30, 20))
    w.alpha_composite(gx, (int(x0 + ex - gx.width / 2), int(y0 + ey - gx.height / 2)))
    d = ImageDraw.Draw(w)
    for dx in (0,):
        d.ellipse((x0 + ex - 22, y0 + ey - 14, x0 + ex + 22, y0 + ey + 14), fill=(255, 60, 40, 255))
        d.ellipse((x0 + ex - 7, y0 + ey - 10, x0 + ex + 4, y0 + ey + 10), fill=(30, 0, 0, 255))
    # a cabra caída, grande, no chão (com os dois furinhos), na luz da lanterna
    E.paste_center(w, E.glow_sprite(520, (255, 214, 150)), 640, 2020, 0.55)
    lay = Image.new("RGBA", (WW, WH), (0, 0, 0, 0))
    E.d_cabra(lay, None, {"pos": (560, 2030)}, 0.0)
    bb = lay.getbbox()
    cabra = lay.crop(bb)
    cabra = cabra.resize((int(cabra.width * 1.45), int(cabra.height * 1.45)), Image.LANCZOS)
    # avô (lanterna apontada pra cabra) e neto (mão no rosto), apavorados, atrás da cabra
    for spec, h, pose, x, pes, look, prop in ((AVO, 1000, "stand", 300, 2000, 0.6, "lanterna"),
                                              (NETO, 660, "hands_face", 1020, 1990, -0.6, None)):
        a_, axx, ayy = draw_actor(spec, h, dict(POSES[pose]), "terrified", "open", look, False, prop, pose == "x")
        w.alpha_composite(a_, (int(x - axx), int(pes - ayy)))
    w.alpha_composite(cabra, (int(640 - cabra.width / 2), int(2260 - cabra.height)))
    img = w.resize((OW, OH), Image.LANCZOS)
    # faixa escura atrás da frase (entre o telhado e os rostos)
    yy = np.arange(OH)
    a = np.clip(1 - np.abs(yy - 680) / 250, 0, 1) ** 0.7
    t = Image.new("RGBA", (OW, OH), (0, 0, 0, 0))
    t.putalpha(Image.fromarray((np.repeat(a[:, None], OW, 1) * 220).astype(np.uint8)))
    img.alpha_composite(t)
    # frase do dono: "algo está atacando os animais do meu avô"
    E.paste_center(img, E.text_img("ALGO ESTÁ ATACANDO", E.font("Black", 84), (255, 255, 255)), OW / 2, 560)
    E.paste_center(img, E.text_img("OS ANIMAIS", E.font("Black", 124), (255, 255, 255)), OW / 2, 672)
    E.paste_center(img, E.text_img("DO MEU AVÔ", E.font("Black", 132), (255, 46, 36), glow=(255, 20, 10)), OW / 2, 805)
    img.alpha_composite(E.vignette())
    E.paste_center(img, E.text_img("@CasoAssombrados", E.font("SemiBold", 40), (255, 255, 255)), OW / 2, OH - 60, 0.8)
    out = os.path.join(E.HERE, "capa_chupa_cabra.jpg")
    img.convert("RGB").save(out, quality=92)
    img.convert("RGB").resize((405, 720), Image.LANCZOS).save(os.path.join(E.HERE, "build", "_capa_peq.jpg"), quality=90)
    print(out)


if __name__ == "__main__":
    main()
