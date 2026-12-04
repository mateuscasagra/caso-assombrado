# -*- coding: utf-8 -*-
"""Duas capas extras do Ep. 6 "O Monitor" (16:9, 1280x720) para o "Testar e comparar" do YouTube.
B: a Rachel sorrindo direto pra câmera, com as pinturas atrás — "ELA SABE QUE EU ESTOU VENDO".
C: os dois de macacão e máscara com a Rachel no meio (visão da câmera) e o Thomas apavorado na frente — "QUEM SÃO ELES?".
Os quadros saem do próprio render do episódio (mesmos personagens e cenários). Saída: capa_o_monitor_B.jpg / _C.jpg"""
import os

import numpy as np
from PIL import Image, ImageDraw, ImageEnhance

import ep6 as E
from cast import THOMAS_U
from rig import POSES, draw_actor

OW, OH = E.OW, E.OH


def quadro(i, u, box):
    sh = E.SHOTS[i]
    fr = E.render_frame(sh, int(sh["nframes"] * u), []).convert("RGBA")
    return fr.resize((OW, OH), Image.LANCZOS, box=box)


def escurece(img, k):
    return ImageEnhance.Brightness(img.convert("RGB")).enhance(k).convert("RGBA")


def degrade(img, x0, x1, y0, y1, forca=225):
    """sombra escura onde vai o texto (sobe de 0 em x0/y0 até 'forca' em x1/y1)"""
    ax = np.clip((np.linspace(0, 1, OW) - x0) / (x1 - x0), 0, 1) if x1 != x0 else np.ones(OW)
    ay = np.clip((np.linspace(0, 1, OH) - y0) / (y1 - y0), 0, 1) if y1 != y0 else np.ones(OH)
    a = ay[:, None] * ax[None, :]
    c = Image.new("RGBA", (OW, OH), (0, 0, 0, 0))
    c.putalpha(Image.fromarray((a * forca).astype(np.uint8)))
    img.alpha_composite(c)


def selo(img, txt, cx, y, rot=5, larg=600, tam=54):
    st = Image.new("RGBA", (larg, 120), (0, 0, 0, 0))
    sd = ImageDraw.Draw(st)
    sd.rounded_rectangle((6, 6, larg - 6, 114), 24, fill=(220, 30, 38), outline=(255, 255, 255), width=6)
    sd.text((larg / 2, 62), txt, font=E.font("Black", tam), fill=E.WHITE, anchor="mm")
    st = st.rotate(rot, expand=True, resample=Image.BICUBIC)
    img.alpha_composite(st, (int(cx - st.width / 2), int(y)))


def salvar(img, nome):
    E.paste_center(img, E.text_img(E.HANDLE, E.font("SemiBold", 34), E.WHITE), OW - 220, OH - 50, 0.75)
    img = img.convert("RGB")
    out = os.path.join(E.HERE, nome)
    img.resize((1280, 720), Image.LANCZOS).save(out, quality=92)
    print(out)


def capa_b():
    # Rachel no terço direito, olhando pra lente; o lado esquerdo (armário) fica livre pro texto
    img = quadro(58, 0.97, (0, 0, 1240, 697.5))
    img = escurece(img, 0.92)
    E.paste_center(img, E.glow_sprite(520, (210, 20, 20)), OW * 0.74, OH * 0.3, 0.3)
    img.alpha_composite(E.vignette())
    degrade(img, 0.62, 0.0, 0.0, 0.0, 235)  # escuro à esquerda
    selo(img, "R$ 200 POR HORA", OW * 0.25, 120, rot=-5)
    E.paste_center(img, E.text_img("ELA SABE QUE", E.font("Black", 116), E.WHITE), OW * 0.27, 520)
    E.paste_center(img, E.text_img("EU ESTOU", E.font("Black", 138), (255, 46, 36), glow=(255, 20, 10)), OW * 0.27, 668)
    E.paste_center(img, E.text_img("VENDO", E.font("Black", 138), (255, 46, 36), glow=(255, 20, 10)), OW * 0.27, 820)
    salvar(img, "capa_o_monitor_B.jpg")


def capa_c():
    # os dois mascarados com a Rachel no meio, pela câmera; Thomas apavorado no canto de baixo à esquerda
    img = quadro(36, 0.85, (640, 80, 1920, 800))
    img = escurece(img, 0.72)
    E.paste_center(img, E.glow_sprite(560, (180, 20, 20)), OW * 0.5, OH * 0.38, 0.4)
    img.alpha_composite(E.vignette())
    degrade(img, 0.0, 0.0, 0.5, 0.82, 230)  # escuro embaixo
    E.paste_center(img, E.glow_sprite(480, (90, 140, 210)), OW * 0.14, OH * 0.82, 0.35)
    th, ax, ay = draw_actor(THOMAS_U, 1000, dict(POSES["senta_boca"]), "terrified", "open", 0.6, False, "mao_boca", False)
    img.alpha_composite(th, (int(OW * 0.14 - ax), int(OH + 560 - ay)))
    selo(img, "NUNCA FAÇA PERGUNTAS", OW * 0.64, 700, rot=-3, larg=760, tam=50)
    E.paste_center(img, E.text_img("QUEM SÃO ELES?", E.font("Black", 150), (255, 46, 36), glow=(255, 20, 10)), OW * 0.64, 930)
    salvar(img, "capa_o_monitor_C.jpg")


if __name__ == "__main__":
    E.plan()  # só lê a voz do cache (build/), não gera áudio novo
    capa_b()
    capa_c()
