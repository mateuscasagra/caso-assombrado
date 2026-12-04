# -*- coding: utf-8 -*-
"""Capas extras para o teste A/B do YouTube ("Testar e comparar") do Ep. 5 "O Outro" — 1280x720.
A capa A é a original (capa_o_outro.jpg: "AQUELE NÃO SOU EU"). Aqui saem as outras duas, com ganchos diferentes:
  B: ELE TEM / A MINHA VOZ       (você no corredor, mão na boca; o Outro de pé no vão aceso da cozinha, sorrindo pra você)
  C: QUAL É O / VERDADEIRO?      (o jantar: os dois iguais à mesa, a mãe no meio sem saber qual é o filho)
Regra 28 (protagonista no lugar da história + ameaça revelada + frase da virada) e regra 46 (grade de cor, brilho, várias luzes).
Uso: python make_thumbs_ab.py"""
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageEnhance, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import bgs as B  # noqa: E402
import ep5 as E  # noqa: E402
from cast import LEO, MAE, OUTRO  # noqa: E402
from rig import POSES, draw_actor  # noqa: E402

OW, OH = E.OW, E.OH


def escurecer(im, k, cor=(1.0, 1.0, 1.0)):
    a = np.asarray(im, np.float32).copy()
    a[..., :3] *= (1 - k) * np.array(cor, np.float32)
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8), "RGBA")


def ator(dst, spec, h, pose, mood, x, y, look=0.0, boca=False, k=0.0, back=False, cor=(1, 1, 1)):
    im, ax, ay = draw_actor(spec, h, POSES[pose], mood, "open", look, boca, back=back)
    if k:
        im = escurecer(im, k, cor)
    dst.alpha_composite(im, (int(x - ax), int(y - ay)))


def recorte(w, z, cx, cy):
    vw, vh = E.WW / z, E.WH / z
    x0 = min(max(cx - vw / 2, 0), E.WW - vw)
    y0 = min(max(cy - vh / 2, 0), E.WH - vh)
    return w.resize((OW, OH), Image.LANCZOS, box=(x0, y0, x0 + vw, y0 + vh)), x0, y0, OW / vw


def acabamento(img, quente=(1.08, 1.0, 0.9), frio=(0.8, 0.9, 1.2), brilho=0.55, contraste=1.12):
    """grade de cor (sombras azuladas, luzes quentes) + bloom nas luzes + contraste"""
    a = np.asarray(img.convert("RGB"), np.float32)
    lum = np.clip(a.mean(axis=2, keepdims=True) / 255, 0, 1)
    a = a * (np.array(frio, np.float32) * (1 - lum) + np.array(quente, np.float32) * lum)
    br = np.clip(a - 165, 0, 255).astype(np.uint8)
    a = a + np.asarray(Image.fromarray(br).filter(ImageFilter.GaussianBlur(26)), np.float32) * brilho
    im = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))
    return ImageEnhance.Contrast(im).enhance(contraste).convert("RGBA")


def sombra_lado(img, lado="esq", larg=0.6, k=205):
    base = Image.new("RGBA", (OW, OH), (0, 0, 0, 0))
    g = np.clip(1 - np.linspace(0, 1, OW) / larg, 0, 1)
    if lado == "dir":
        g = g[::-1]
    base.putalpha(Image.fromarray((g[None, :] * np.ones((OH, 1)) * k).astype(np.uint8)))
    img.alpha_composite(base)


def sombra_topo(img, alt=0.45, k=215):
    base = Image.new("RGBA", (OW, OH), (0, 0, 0, 0))
    g = np.clip(1 - np.linspace(0, 1, OH) / alt, 0, 1) ** 1.2
    base.putalpha(Image.fromarray((g[:, None] * np.ones((1, OW)) * k).astype(np.uint8)))
    img.alpha_composite(base)


def selo(img, txt, x, y, rot=-5, larg=600):
    st = Image.new("RGBA", (larg, 120), (0, 0, 0, 0))
    sd = ImageDraw.Draw(st)
    sd.rounded_rectangle((6, 6, larg - 6, 114), 24, fill=(220, 30, 38), outline=(255, 255, 255), width=6)
    sd.text((larg / 2, 62), txt, font=E.font("Black", 52), fill=E.WHITE, anchor="mm")
    st = st.rotate(rot, expand=True, resample=Image.BICUBIC)
    img.alpha_composite(st, (int(x - st.width / 2), int(y - st.height / 2)))


def salvar(img, nome):
    E.paste_center(img, E.text_img(E.HANDLE, E.font("SemiBold", 34), E.WHITE), OW - 220, OH - 50, 0.75)
    img = img.convert("RGB")
    out = os.path.join(HERE, nome)
    img.resize((1280, 720), Image.LANCZOS).save(out, quality=92)
    print(out)
    return img.resize((640, 360), Image.LANCZOS)


# ------------------------------------------------------------------ B: ele tem a minha voz
def capa_b():
    w = E.bg_img("corredor_casa").copy()
    w = Image.fromarray((np.asarray(w, np.float32) * np.array([0.5, 0.52, 0.62, 1.0])).astype(np.uint8), "RGBA")  # corredor no escuro
    x0, y0, x1, y1 = B.CC_COZ
    luz = Image.new("RGBA", w.size, (0, 0, 0, 0))                  # o vão da cozinha continua aceso (luz quente, vazando no chão)
    luz.alpha_composite(E.bg_img("corredor_casa").crop((x0, y0, x1, y1)), (x0, y0))
    w.alpha_composite(luz)
    E.paste_center(w, E.glow_sprite(520, (200, 24, 24)), (x0 + x1) / 2, y0 + 330, 0.85)
    E.paste_center(w, E.glow_sprite(380, (255, 200, 120)), (x0 + x1) / 2, y1 + 40, 0.35)
    # o Outro de pé no vão da cozinha, de moletom, sorrindo pra você (contraluz: escuro e avermelhado)
    ator(w, OUTRO, 560, "stand", "grin", (x0 + x1) / 2 + 30, y1 - 6, look=0.0, k=0.18, cor=(1.05, 0.86, 0.84))
    img, rx0, ry0, sc = recorte(w, 1.32, 1330, 640)
    img = acabamento(img, brilho=0.75)
    img.alpha_composite(E.vignette())
    sombra_lado(img, "esq", 0.62, 215)
    # você em primeiro plano, à direita, mão na boca, olhando pro vão
    ator(img, LEO, 1550, "cobre_boca", "terrified", OW * 0.86, OH + 760, look=-0.85)
    E.paste_center(img, E.text_img("ELE TEM", E.font("Black", 150), E.WHITE), OW * 0.25, 330)
    E.paste_center(img, E.text_img("A MINHA", E.font("Black", 150), (255, 46, 36), glow=(255, 20, 10)), OW * 0.25, 500)
    E.paste_center(img, E.text_img("VOZ", E.font("Black", 190), (255, 46, 36), glow=(255, 20, 10)), OW * 0.25, 690)
    selo(img, "CHEGUEI MAIS CEDO", OW * 0.25, 130, larg=640)
    return salvar(img, "capa_o_outro_B.jpg")


# ------------------------------------------------------------------ C: qual é o verdadeiro?
def capa_c():
    w = E.bg_img("cozinha_reversa").copy()
    w = Image.fromarray((np.asarray(w, np.float32) * np.array([0.62, 0.62, 0.7, 1.0])).astype(np.uint8), "RGBA")   # jantar, à noite
    E.paste_center(w, E.glow_sprite(600, (255, 190, 110)), 1150, 120, 0.55)        # a luminária em cima da mesa
    E.paste_center(w, E.glow_sprite(430, (210, 20, 20)), 1530, 560, 0.75)          # vermelho atrás do Outro
    y_sent = E.CR_Y * E.WH
    ator(w, MAE, 700, "cross", "worried", 1150, B.CR_GROUND - 20, look=-0.45)
    ator(w, LEO, 640, "sit", "terrified", 790, y_sent, look=0.5, boca=True)
    ator(w, OUTRO, 640, "sit", "grin", 1520, y_sent, look=-0.15, k=0.05)
    w.alpha_composite(Image.open(os.path.join(E.BG, "cr_mesa.png")).convert("RGBA"))
    img, *_ = recorte(w, 1.38, 1150, 620)
    img = acabamento(img, brilho=0.7)
    img.alpha_composite(E.vignette())
    sombra_topo(img, 0.42, 225)
    E.paste_center(img, E.text_img("QUAL É O", E.font("Black", 100), E.WHITE), OW * 0.5, 88)
    E.paste_center(img, E.text_img("VERDADEIRO?", E.font("Black", 132), (255, 46, 36), glow=(255, 20, 10)), OW * 0.5, 210)
    selo(img, "MÃE, SOU EU!", OW * 0.17, OH - 120, rot=5, larg=470)
    return salvar(img, "capa_o_outro_C.jpg")


if __name__ == "__main__":
    ims = [Image.open(os.path.join(HERE, "capa_o_outro.jpg")).resize((640, 360)), capa_b(), capa_c()]
    folha = Image.new("RGB", (640, 360 * 3))
    for k, im in enumerate(ims):
        folha.paste(im, (0, 360 * k))
    folha.save(os.path.join(HERE, "build", "_capas_ab.jpg"), quality=88)
