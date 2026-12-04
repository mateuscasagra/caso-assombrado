# -*- coding: utf-8 -*-
"""Capas para o teste A/B do YouTube ("Testar e comparar") do Ep. 9 "A Noite do Apagão" — 1280x720, 3 ganchos diferentes.
Regra 28 (protagonista no lugar da história + ameaça + frase da virada) e regra 46 (acabamento: grade de cor, brilho, várias luzes).
  A: TINHA ALGUÉM / EM CIMA DA ESTANTE   (a sala escura, o vulto em cima da estante)
  B: QUEM TIROU / ESSA FOTO?             (o celular com a foto dele de costas, tirada AGORA; ele na porta do banheiro)
  C: VOCÊ ABRIRIA / O PORTÃO?            (o Seu Gerson no portão à noite, sorrindo, com a lanterninha; o alerta da Defesa Civil)
Uso: python make_thumbs_ab.py"""
import math
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageEnhance, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import bgs as B  # noqa: E402
import ep9 as E  # noqa: E402
from cast import EU, GERSON  # noqa: E402

OW, OH = E.OW, E.OH


def mundo(bg, atores, dark=0.0):
    sh = dict(i=0, dur=5.0, words=[], pauses=[], actors=atores)
    w = E.bg_img(bg, dark).copy()
    for i, a in enumerate(atores):
        E.cola_ator(w, sh, a, i, 1.0)
    return w


def recorte(w, z, cx, cy):
    vw, vh = E.WW / z, E.WH / z
    x0 = min(max(cx - vw / 2, 0), E.WW - vw)
    y0 = min(max(cy - vh / 2, 0), E.WH - vh)
    return w.resize((OW, OH), Image.LANCZOS, box=(x0, y0, x0 + vw, y0 + vh))


def acabamento(img, quente=(1.08, 1.0, 0.9), frio=(0.82, 0.9, 1.18), brilho=0.55, contraste=1.12):
    """grade de cor (sombras azuladas, luzes quentes) + bloom nas luzes + contraste"""
    a = np.asarray(img.convert("RGB"), np.float32)
    lum = np.clip(a.mean(axis=2, keepdims=True) / 255, 0, 1)
    a = a * (np.array(frio, np.float32) * (1 - lum) + np.array(quente, np.float32) * lum)
    br = np.clip(a - 165, 0, 255).astype(np.uint8)
    a = a + np.asarray(Image.fromarray(br).filter(ImageFilter.GaussianBlur(26)), np.float32) * brilho
    im = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))
    return ImageEnhance.Contrast(im).enhance(contraste).convert("RGBA")


def texto_esq(img, l1, l2, l3=None, y=420, x=0.29, cor2=(255, 46, 36)):
    base = Image.new("RGBA", (OW, OH), (0, 0, 0, 0))
    a = np.clip(1 - np.linspace(0, 1, OW) / 0.58, 0, 1)[None, :] * np.ones((OH, 1))
    base.putalpha(Image.fromarray((a * 205).astype(np.uint8)))
    img.alpha_composite(base)
    E.paste_center(img, E.text_img(l1, E.font("Black", 118), E.WHITE), OW * x, y)
    E.paste_center(img, E.text_img(l2, E.font("Black", 150), cor2, glow=(255, 20, 10)), OW * x, y + 160)
    if l3:
        E.paste_center(img, E.text_img(l3, E.font("Black", 150), cor2, glow=(255, 20, 10)), OW * x, y + 320)


def selo(img, txt, x, y, rot=-5, cor=(220, 30, 38), larg=560):
    st = Image.new("RGBA", (larg, 120), (0, 0, 0, 0))
    sd = ImageDraw.Draw(st)
    sd.rounded_rectangle((6, 6, larg - 6, 114), 24, fill=cor, outline=(255, 255, 255), width=6)
    sd.text((larg / 2, 62), txt, font=E.font("Black", 52), fill=E.WHITE, anchor="mm")
    st = st.rotate(rot, expand=True, resample=Image.BICUBIC)
    img.alpha_composite(st, (int(x - st.width / 2), int(y - st.height / 2)))


def assinatura(img):
    E.paste_center(img, E.text_img(E.HANDLE, E.font("SemiBold", 34), E.WHITE), OW - 220, OH - 50, 0.75)


def salvar(img, nome):
    img = img.convert("RGB")
    out = os.path.join(HERE, nome)
    img.resize((1280, 720), Image.LANCZOS).save(out, quality=92)
    print(out)
    return img.resize((640, 360), Image.LANCZOS)


# ------------------------------------------------------------------ A: o vulto em cima da estante
def capa_a():
    eu = E.ACT(EU, E._fx(1660), E._fy(1180), 820, [(0, "agacha_fone")], prop="fone", lift=-0.19 * 820, mood="terrified", look=-0.6, noblink=True)
    w = mundo("sala_escura", [dict(desenho="telefone", fora=(0, 99)), eu,
                              E.BREU([E.CEL_LUZ(1, dy=0.45, r=520)], forca=190, buracos=[(2110, 160, 330, 120)])])
    E.paste_center(w, E.glow_sprite(440, (230, 20, 20)), 2120, 150, 0.8)
    E.d_vulto_estante(w, dict(i=0, dur=5, words=[], pauses=[], actors=[]), dict(de=-5, forca=1.0), 1.0)
    img = acabamento(recorte(w, 1.2, 1650, 540), brilho=0.7)
    img = ImageEnhance.Brightness(img.convert("RGB")).enhance(1.25).convert("RGBA")
    img.alpha_composite(E.vignette())
    texto_esq(img, "TINHA ALGUÉM", "EM CIMA", "DA ESTANTE", y=360)
    selo(img, "ALERTA EXTREMO", OW * 0.27, 190)
    assinatura(img)
    return salvar(img, "capa_apagao_A.jpg")


# ------------------------------------------------------------------ B: quem tirou essa foto?
def capa_b():
    eu = E.EUA(0.47, E._fy(1130), [(0, "phone")], h=760, prop="vela", mood="terrified", noblink=True, look=-0.4)
    w = mundo("banheiro_aberta", [eu, E.BREU([E.VM(0, r=620)], forca=185, buracos=[(1800, 265, 200, 120)])])
    img = acabamento(recorte(w, 1.55, 1180, 560), brilho=0.6)
    img = ImageEnhance.Brightness(img.convert("RGB")).enhance(1.2).convert("RGBA")
    img.alpha_composite(E.vignette())
    # o celular grande na frente, com a foto dele de costas abrindo a porta do banheiro
    tel = E._tela_celular("foto:costas")
    tel = tel.rotate(7, expand=True, resample=Image.BICUBIC)
    E.paste_center(img, E.glow_sprite(420, (120, 170, 255)), OW * 0.2, OH * 0.55, 0.5)
    E.paste_center(img, tel, OW * 0.2, OH * 0.56, 1.0, 0.86)
    E.paste_center(img, E.text_img("QUEM TIROU", E.font("Black", 120), E.WHITE), OW * 0.62, 150)
    E.paste_center(img, E.text_img("ESSA FOTO?", E.font("Black", 150), (255, 46, 36), glow=(255, 20, 10)), OW * 0.64, 300)
    selo(img, "AGORA", OW * 0.62, OH - 140, rot=4, larg=330)
    assinatura(img)
    return salvar(img, "capa_apagao_B.jpg")


# ------------------------------------------------------------------ C: você abriria o portão?
def capa_c():
    ger = E.GER(0.6, E._fy(B.PO_RUA), [(0, "phone")], h=640, prop="manivela", mood="happy", look=-0.5)
    eu = E.EUA(0.8, E._fy(1240), [(0, "phone")], h=900, prop="vela", mood="worried", look=-0.8)
    w = mundo("portao", [ger, E.GRADE, eu,
                         E.BREU([dict(ator=0, dx=0.2, dy=0.6, r=520, amin=10, chama=False, cor=(255, 230, 160), brilho=0.55), E.VM(2, r=520)],
                                forca=110)])
    E.paste_center(w, E.glow_sprite(300, (200, 210, 255)), 1935, 125, 0.5)
    img = acabamento(recorte(w, 1.5, 1250, 700), brilho=0.6)
    img = ImageEnhance.Brightness(img.convert("RGB")).enhance(1.3).convert("RGBA")
    img.alpha_composite(E.vignette())
    texto_esq(img, "VOCÊ ABRIRIA", "O PORTÃO?", y=560, x=0.27)
    # o alerta da Defesa Civil, pequeno, no alto
    al = Image.new("RGBA", (760, 150), (0, 0, 0, 0))
    ad = ImageDraw.Draw(al)
    ad.rounded_rectangle((6, 6, 754, 144), 30, fill=(248, 246, 244), outline=(200, 26, 34), width=6)
    ad.polygon([(70, 34), (36, 104), (104, 104)], fill=(214, 34, 40))
    ad.text((70, 82), "!", font=E.font("Black", 40), fill=E.WHITE, anchor="mm")
    ad.text((140, 42), "ALERTA EXTREMO • Defesa Civil", font=E.font("Black", 32), fill=(200, 26, 34))
    ad.text((140, 88), "Não saiam. Se protejam.", font=E.font("Bold", 34), fill=(34, 34, 40))
    al = al.rotate(-3, expand=True, resample=Image.BICUBIC)
    img.alpha_composite(al, (40, 60))
    assinatura(img)
    return salvar(img, "capa_apagao_C.jpg")


if __name__ == "__main__":
    ims = [capa_a(), capa_b(), capa_c()]
    folha = Image.new("RGB", (640, 360 * 3))
    for k, im in enumerate(ims):
        folha.paste(im, (0, 360 * k))
    folha.save(os.path.join(HERE, "build", "_capas_ab.jpg"), quality=88)
