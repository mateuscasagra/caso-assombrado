# -*- coding: utf-8 -*-
"""CAPA do episódio (quem escreve: o agente capista), montada com o próprio motor 2.5D: o cenário em camadas do episódio,
a ameaça visível com um brilho vermelho atrás dela, você em primeiro plano com emoção forte e no máximo 4 palavras grandes.
Short: 1080x1920. Longo: 1280x720 (JPG < 2 MB). Saída: capa.jpg
EXEMPLO do modelo: a capa do Short "O Outro" (o Outro sorrindo no vão aceso da cozinha). Troque CENA, FRENTE e TEXTO.
Uso: python make_thumb.py   (antes: python cenas.py)"""
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageEnhance, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.argv = ["ep.py", "--plan"]
import ep  # noqa: E402,F401  (configura o motor com o cenas.py e o visual.py do episódio)
import motor as E  # noqa: E402
import cenas as C  # noqa: E402
from cast import LEO, OUTRO  # noqa: E402
from rig import POSES, draw_actor  # noqa: E402

OW, OH = E.OW, E.OH

# ------------------------------------------------------------------ o que vai na capa (troque por episódio)
if E.CURTO:
    CENA = dict(bg="corredor", foco=0.0, cam25=[(0, 720, 1000, 1.45, 0.2)],
                actors=[E.ACT(OUTRO, E._fx(732), E._fy(C.CO_VAO[3] - 4), 470, [(0, "stand")], mood="grin", noblink=True, escuro=0.25, d25=1.8)])
    BRILHO = (0.5, 0.47, 420)                       # onde fica o brilho vermelho atrás da ameaça (fração da tela) e o raio
    FRENTE = dict(spec=LEO, h=1500, pose="flinch", mood="terrified", x=0.3, pes=OH + 640)   # você em primeiro plano
    TEXTO = (("ELE TEM", E.WHITE, 340), ("A MINHA VOZ", (255, 204, 32), 500))                  # (linha, cor, y)
    TX, LARG = 0.5, 1.0                         # centro do texto (fração da largura) e largura máxima: nada de texto no rosto
    SELO, SELO_XY = "CHEGUEI MAIS CEDO", (0.5, 120)
else:
    VX = (C.SA_VAO[0] + C.SA_VAO[2]) / 2
    CENA = dict(bg="sala", foco=0.0, cam25=[(0, VX - 250, 600, 1.5, 0.2)],
                actors=[E.ACT(OUTRO, E._fx(VX + 10), E._fy(C.SA_VAO[3] - 4), 560, [(0, "stand")], mood="grin", noblink=True, escuro=0.25,
                              d25=1.6)])
    BRILHO = (0.78, 0.45, 380)
    FRENTE = dict(spec=LEO, h=1300, pose="flinch", mood="terrified", x=0.2, pes=OH + 560)
    TEXTO = (("ELE TEM", E.WHITE, 260), ("A MINHA VOZ", (255, 204, 32), 410))
    TX, LARG = 0.4, 0.62
    SELO, SELO_XY = "CHEGUEI MAIS CEDO", (0.4, 105)


def main():
    sh = dict(CENA, i=0, dur=3.0, words=[], pauses=[])
    fr, *_ = E.frame25(sh, 1.0)
    vazio, *_ = E.frame25(dict(sh, actors=[]), 1.0)           # o mesmo quadro sem a ameaça: o brilho vermelho vai ATRÁS dela
    dif = np.abs(np.asarray(fr, np.float32) - np.asarray(vazio, np.float32)).max(axis=2) > 6
    mask = Image.fromarray((dif * 255).astype(np.uint8)).filter(ImageFilter.MaxFilter(3))
    E.paste_center(vazio, E.glow_sprite(BRILHO[2], (200, 20, 20)), OW * BRILHO[0], OH * BRILHO[1], 0.8)
    vazio.paste(fr, (0, 0), mask)
    a = np.asarray(vazio.convert("RGB"), np.float32)
    lum = np.clip(a.mean(axis=2, keepdims=True) / 255, 0, 1)
    a = a * (np.array((0.78, 0.86, 1.18)) * (1 - lum) + np.array((1.08, 1.0, 0.9)) * lum) * 0.8     # grade de cor
    img = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)).convert("RGBA")
    img.alpha_composite(E.vignette())
    f = FRENTE
    im, ax, ay = draw_actor(f["spec"], f["h"], POSES[f["pose"]], f["mood"], "open", 0.35, True)
    img.alpha_composite(im, (int(OW * f["x"] - ax), int(f["pes"] - ay)))
    topo = Image.new("RGBA", (OW, OH), (0, 0, 0, 0))                                                    # escurece o alto pro texto
    g = np.clip(1 - np.linspace(0, 1, OH) / 0.36, 0, 1) ** 1.1
    topo.putalpha(Image.fromarray((g[:, None] * np.ones((1, OW)) * 225).astype(np.uint8)))
    img.alpha_composite(topo)
    for txt, cor, y in TEXTO:
        glow = (255, 120, 20) if cor != E.WHITE else None
        im = E.text_img(txt, E.font("Black", 150), cor, glow=glow)
        E.paste_center(img, im, OW * TX, y, 1.0, min(1.0, (OW * LARG - 80) / im.width))
    if SELO:
        st = Image.new("RGBA", (620, 120), (0, 0, 0, 0))
        sd = ImageDraw.Draw(st)
        sd.rounded_rectangle((6, 6, 614, 114), 24, fill=(220, 30, 38), outline=(255, 255, 255), width=6)
        sd.text((310, 62), SELO, font=E.font("Black", 46), fill=E.WHITE, anchor="mm")
        st = st.rotate(-6, expand=True, resample=Image.BICUBIC)
        img.alpha_composite(st, (int(OW * SELO_XY[0] - st.width / 2), int(SELO_XY[1] - st.height / 2)))
    if E.CURTO:
        E.paste_center(img, E.text_img(E.HANDLE, E.font("SemiBold", 30), E.WHITE), OW / 2, OH - 60, 0.75)
    img = ImageEnhance.Contrast(img.convert("RGB")).enhance(1.08)
    if not E.CURTO:
        img = img.resize((1280, 720), Image.LANCZOS)
    out = os.path.join(HERE, "capa.jpg")
    img.save(out, quality=92)
    print(out, f"{os.path.getsize(out) / 1e6:.2f} MB")


if __name__ == "__main__":
    main()
