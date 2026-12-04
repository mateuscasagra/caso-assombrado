# -*- coding: utf-8 -*-
"""Capa do vídeo longo Vigia Noturno (16:9, 1280x720), versão 2 (pedido do dono, 30/11/2026):
Rafa dentro do shopping (corredor escuro do 2º andar), a mãe JÁ POSSUÍDA no fundo, iluminada só pela lanterna,
e a frase "ELA NÃO É SUA MÃE" (o final do vídeo) com o selo da regra nº 1."""
import os

import numpy as np
from PIL import Image, ImageDraw, ImageEnhance, ImageFilter

import ep4 as E
from cast import MAE, RAFA
from rig import POSES, draw_actor

OUT = os.path.join(E.HERE, "capa_vigia_noturno.jpg")
OW, OH = E.OW, E.OH


def escurecer(im, k):
    a = np.asarray(im, np.float32).copy()
    a[..., :3] *= 1 - k
    return Image.fromarray(a.astype(np.uint8), "RGBA")


def main():
    # fundo: corredor do shopping, bem escuro
    world = E.bg_img("corredor").copy()
    z, cx, cy = 1.25, 0.56, 0.52
    vw, vh = E.WW / z, E.WH / z
    x0 = min(max(cx * E.WW - vw / 2, 0), E.WW - vw)
    y0 = min(max(cy * E.WH - vh / 2, 0), E.WH - vh)
    img = world.resize((OW, OH), Image.LANCZOS, box=(x0, y0, x0 + vw, y0 + vh))
    img = ImageEnhance.Brightness(img.convert("RGB")).enhance(0.55).convert("RGBA")
    # brilho vermelho atrás da mãe
    E.paste_center(img, E.glow_sprite(600, (180, 18, 18)), OW * 0.74, OH * 0.42, 0.7)
    # a mãe possuída: sorriso macabro, pupilas mínimas, meio no escuro
    mae, ax, ay = draw_actor(MAE, 1150, POSES["stand"], "grin", "open", -0.4, False)
    mae = escurecer(mae, 0.32)
    img.alpha_composite(mae, (int(OW * 0.74 - ax), int(OH + 330 - ay)))
    # facho da lanterna: escurece tudo fora do círculo em volta do rosto dela
    yy, xx = np.mgrid[0:OH, 0:OW].astype(np.float32)
    d = np.sqrt((xx - OW * 0.74) ** 2 + ((yy - OH * 0.36) * 1.1) ** 2) / 330
    sombra = Image.new("RGBA", (OW, OH), (2, 2, 6, 0))
    sombra.putalpha(Image.fromarray((np.clip((d - 0.6) / 0.7, 0, 1) * 170).astype(np.uint8)))
    img.alpha_composite(sombra)
    # Rafa apavorada em primeiro plano, segurando a lanterna
    rafa, ax, ay = draw_actor(RAFA, 1180, POSES["hands_face"], "terrified", "open", 0.6, True)
    img.alpha_composite(rafa, (int(OW * 0.2 - ax), int(OH + 640 - ay)))
    img.alpha_composite(E.vignette())
    # escurece o canto de cima à esquerda para o texto
    topo = Image.new("RGBA", (OW, OH), (0, 0, 0, 0))
    a = np.zeros((OH, OW), np.float32)
    a[:] = np.clip(1 - np.linspace(0, 1, OH) / 0.55, 0, 1)[:, None] * np.clip(1 - np.linspace(0, 1, OW) / 0.7, 0, 1)[None, :]
    topo.putalpha(Image.fromarray((a * 200).astype(np.uint8)))
    img.alpha_composite(topo)
    # textos
    E.paste_center(img, E.text_img("ELA NÃO É", E.font("Black", 150), E.WHITE), OW * 0.31, 310)
    E.paste_center(img, E.text_img("SUA MÃE", E.font("Black", 170), (255, 46, 36), glow=(255, 20, 10)), OW * 0.31, 470)
    st = Image.new("RGBA", (640, 120), (0, 0, 0, 0))
    sd = ImageDraw.Draw(st)
    sd.rounded_rectangle((6, 6, 634, 114), 24, fill=(220, 30, 38), outline=(255, 255, 255), width=6)
    sd.text((320, 62), "REGRA Nº 1: NÃO RESPONDA", font=E.font("Black", 42), fill=E.WHITE, anchor="mm")
    st = st.rotate(-5, expand=True, resample=Image.BICUBIC)
    img.alpha_composite(st, (int(OW * 0.31 - st.width / 2), 70))
    E.paste_center(img, E.text_img(E.HANDLE, E.font("SemiBold", 34), E.WHITE), OW - 220, OH - 50, 0.75)
    img = img.convert("RGB")
    img.resize((1280, 720), Image.LANCZOS).save(OUT, quality=92)
    img.resize((320, 180), Image.LANCZOS).save(os.path.join(E.HERE, "_capa_pequena.jpg"), quality=90)
    print(OUT)


if __name__ == "__main__":
    main()
