# -*- coding: utf-8 -*-
"""CAPAS do episódio (quem escreve: o agente capista), montadas com o próprio motor 2.5D: o cenário em camadas do episódio,
a ameaça com um brilho vermelho atrás dela, você em primeiro plano com emoção forte e no máximo 4 palavras grandes.

Longo: 3 capas para o teste A/B do YouTube Studio ("Testar e comparar"), 1280x720, JPG < 2 MB:
  capa_a.jpg  a AMEAÇA revelada        (sobe com o vídeo, junto com o título A)
  capa_b.jpg  o MOMENTO DO SUSTO       (o dono põe no teste ao agendar)
  capa_c.jpg  o DILEMA                 (idem)
  cada capa casa com um título (titulos_ab na fila): o texto da capa e o título contam o mesmo gancho.
Short: 1 capa, capa.jpg, 1080x1920 (o "Testar e comparar" não existe para Shorts).

EXEMPLO do modelo: "O Outro". Troque as VARIANTES pelo episódio (cada uma: CENA, BRILHO, FRENTE, TEXTO, TX, LARG, SELO).
Uso: python make_thumb.py [a b c]   (antes: python cenas.py)"""
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageEnhance, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
_args = sys.argv[1:]
sys.argv = ["ep.py", "--plan"]
import ep  # noqa: E402,F401  (configura o motor com o cenas.py e o visual.py do episódio)
import motor as E  # noqa: E402
import cenas as C  # noqa: E402
from cast import LEO, OUTRO  # noqa: E402
from rig import POSES, draw_actor  # noqa: E402

OW, OH = E.OW, E.OH
AMARELO = (255, 204, 32)

# ------------------------------------------------------------------ as capas (troque por episódio)
# CENA: um quadro do motor (como em visual.py). BRILHO: (x, y, raio) do brilho vermelho atrás da ameaça, em fração da tela.
# FRENTE: você em primeiro plano (pés abaixo da tela). TEXTO: (linha, cor, y). TX/LARG: centro e largura máxima do texto
# (fração da largura; no 16:9 o texto fica num terço e a ameaça no outro: nada de texto no rosto). SELO: faixa vermelha (ou None).
if E.CURTO:
    VARIANTES = {
        "": dict(CENA=dict(bg="corredor", foco=0.0, cam25=[(0, 720, 1000, 1.45, 0.2)],
                           actors=[E.ACT(OUTRO, E._fx(732), E._fy(C.CO_VAO[3] - 4), 470, [(0, "stand")], mood="grin", noblink=True,
                                         escuro=0.25, d25=1.8)]),
                 BRILHO=(0.5, 0.47, 420), FRENTE=dict(spec=LEO, h=1500, pose="flinch", mood="terrified", x=0.3, pes=OH + 640),
                 TEXTO=(("ELE TEM", E.WHITE, 340), ("A MINHA VOZ", AMARELO, 500)), TX=0.5, LARG=1.0,
                 SELO="CHEGUEI MAIS CEDO", SELO_XY=(0.5, 120)),
    }
else:
    VX = (C.SA_VAO[0] + C.SA_VAO[2]) / 2
    SALA = dict(bg="sala", foco=0.0, cam25=[(0, VX - 250, 600, 1.5, 0.2)])
    VARIANTES = {
        # A — a ameaça revelada: o Outro sorrindo no vão aceso
        "a": dict(CENA=dict(SALA, actors=[E.ACT(OUTRO, E._fx(VX + 10), E._fy(C.SA_VAO[3] - 4), 560, [(0, "stand")], mood="grin",
                                                noblink=True, escuro=0.25, d25=1.6)]),
                  BRILHO=(0.78, 0.45, 380), FRENTE=dict(spec=LEO, h=1300, pose="flinch", mood="terrified", x=0.2, pes=OH + 560),
                  TEXTO=(("ELE TEM", E.WHITE, 260), ("A MINHA VOZ", AMARELO, 410)), TX=0.4, LARG=0.62,
                  SELO="CHEGUEI MAIS CEDO", SELO_XY=(0.4, 105)),
        # B — o momento do susto: só o vulto escuro no vão, você em pânico
        "b": dict(CENA=dict(SALA, actors=[dict(desenho="vulto25", d25=1.6, vao=C.SA_VAO)]),
                  BRILHO=(0.78, 0.45, 420), FRENTE=dict(spec=LEO, h=1300, pose="flinch", mood="terrified", x=0.22, pes=OH + 520),
                  TEXTO=(("TEM ALGUÉM", E.WHITE, 260), ("NA COZINHA", (255, 60, 40), 410)), TX=0.42, LARG=0.64,
                  SELO="EU ESTAVA SOZINHO", SELO_XY=(0.42, 105)),
        # C — o dilema: os dois iguais, sem dizer quem é quem
        "c": dict(CENA=dict(SALA, actors=[E.ACT(OUTRO, E._fx(VX + 10), E._fy(C.SA_VAO[3] - 4), 560, [(0, "stand")], mood="worried",
                                                look=0.5, d25=1.6)]),
                  BRILHO=(0.78, 0.45, 300), FRENTE=dict(spec=LEO, h=1300, pose="stand", mood="worried", x=0.2, pes=OH + 700),
                  TEXTO=(("QUAL É O", E.WHITE, 170), ("VERDADEIRO?", AMARELO, 320)), TX=0.42, LARG=0.64,
                  SELO=None, SELO_XY=(0.42, 105)),
    }


def capa(v):
    sh = dict(v["CENA"], i=0, dur=3.0, words=[], pauses=[])
    fr, *_ = E.frame25(sh, 1.0)
    vazio, *_ = E.frame25(dict(sh, actors=[]), 1.0)           # o mesmo quadro sem a ameaça: o brilho vermelho vai ATRÁS dela
    dif = np.abs(np.asarray(fr, np.float32) - np.asarray(vazio, np.float32)).max(axis=2) > 6
    mask = Image.fromarray((dif * 255).astype(np.uint8)).filter(ImageFilter.MaxFilter(3))
    bx, by, br = v["BRILHO"]
    E.paste_center(vazio, E.glow_sprite(br, (200, 20, 20)), OW * bx, OH * by, 0.8)
    vazio.paste(fr, (0, 0), mask)
    a = np.asarray(vazio.convert("RGB"), np.float32)
    lum = np.clip(a.mean(axis=2, keepdims=True) / 255, 0, 1)
    a = a * (np.array((0.78, 0.86, 1.18)) * (1 - lum) + np.array((1.08, 1.0, 0.9)) * lum) * 0.8     # grade de cor
    img = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)).convert("RGBA")
    img.alpha_composite(E.vignette())
    f = v["FRENTE"]
    im, ax, ay = draw_actor(f["spec"], f["h"], POSES[f["pose"]], f["mood"], "open", 0.35, True)
    img.alpha_composite(im, (int(OW * f["x"] - ax), int(f["pes"] - ay)))
    topo = Image.new("RGBA", (OW, OH), (0, 0, 0, 0))                                                    # escurece o alto pro texto
    g = np.clip(1 - np.linspace(0, 1, OH) / 0.36, 0, 1) ** 1.1
    topo.putalpha(Image.fromarray((g[:, None] * np.ones((1, OW)) * 225).astype(np.uint8)))
    img.alpha_composite(topo)
    for txt, cor, y in v["TEXTO"]:
        glow = (255, 120, 20) if cor != E.WHITE else None
        t = E.text_img(txt, E.font("Black", 150), cor, glow=glow)
        E.paste_center(img, t, OW * v["TX"], y, 1.0, min(1.0, (OW * v["LARG"] - 80) / t.width))
    if v["SELO"]:
        st = Image.new("RGBA", (620, 120), (0, 0, 0, 0))
        sd = ImageDraw.Draw(st)
        sd.rounded_rectangle((6, 6, 614, 114), 24, fill=(220, 30, 38), outline=(255, 255, 255), width=6)
        sd.text((310, 62), v["SELO"], font=E.font("Black", 46), fill=E.WHITE, anchor="mm")
        st = st.rotate(-6, expand=True, resample=Image.BICUBIC)
        img.alpha_composite(st, (int(OW * v["SELO_XY"][0] - st.width / 2), int(v["SELO_XY"][1] - st.height / 2)))
    if E.CURTO:
        E.paste_center(img, E.text_img(E.HANDLE, E.font("SemiBold", 30), E.WHITE), OW / 2, OH - 60, 0.75)
    img = ImageEnhance.Contrast(img.convert("RGB")).enhance(1.08)
    if not E.CURTO:
        img = img.resize((1280, 720), Image.LANCZOS)
    return img


def main():
    for k, v in VARIANTES.items():
        if _args and k not in _args:
            continue
        out = os.path.join(HERE, f"capa_{k}.jpg" if k else "capa.jpg")
        capa(v).save(out, quality=92)
        print(out, f"{os.path.getsize(out) / 1e6:.2f} MB")


if __name__ == "__main__":
    main()
