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

from rig import POSES, draw_actor  # noqa: E402

OW, OH = E.OW, E.OH
AMARELO = (255, 204, 32)

# ------------------------------------------------------------------ as capas (troque por episódio)
# CENA: um quadro do motor (como em visual.py). BRILHO: (x, y, raio) do brilho vermelho atrás da ameaça, em fração da tela.
# FRENTE: você em primeiro plano (pés abaixo da tela). TEXTO: (linha, cor, y). TX/LARG: centro e largura máxima do texto
# (fração da largura; no 16:9 o texto fica num terço e a ameaça no outro: nada de texto no rosto). SELO: faixa vermelha (ou None).
import visual as V  # noqa: E402
import cast as K  # noqa: E402

PAT = dict(bg="patio", foco=0.0)


def _fila(**kw):
    return V.elenco(V.alunos(fundo=True) + [V.extra(**kw)], d25=V.D_PAT)


VARIANTES = {
    # A - a ameaca revelada: o Extra de corpo inteiro, sorriso fixo e sombra invertida, a fila de 37 atras
    "a": dict(CENA=dict(PAT, cam25=[(0, 1930, 780, 1.9, 0.1)], actors=[_fila(keys=[(0, "cab_lado")], x=1700, y=1050)]),
              BRILHO=(0.80, 0.50, 420), FRENTE=dict(spec=K.LEO, h=1250, pose="stand", mood="terrified", x=0.17, pes=OH + 650),
              TEXTO=(("37 NOMES", E.WHITE, 250), ("38 ALUNOS", AMARELO, 400)), TX=0.33, LARG=0.62,
              SELO="SIMULACRO · 17:40", SELO_XY=(0.33, 105)),
    # B - o momento do susto: apagao, o Extra colado no Leo
    "b": dict(CENA=dict(PAT, cam25=[(0, 1990, 800, 3.3, 0.1)], actors=[
                  V.elenco([V.extra(keys=[(0, "cab_lado")], x=1990, y=1030, look=-0.5)], d25=V.D_PAT),
                  dict(desenho="pisca", niveis=[(0, 0.62)], d25=0.7)]),
              BRILHO=(0.74, 0.42, 380), FRENTE=dict(spec=K.LEO_SEM, h=1500, pose="flinch", mood="terrified", x=0.16, pes=OH + 900),
              TEXTO=(("A LUZ APAGOU", E.WHITE, 150), ("MARTA SUMIU", (255, 60, 40), 300)), TX=0.4, LARG=0.62,
              SELO=None, SELO_XY=(0.5, 105)),
    # C - o dilema: dois numeros 21, qual e o verdadeiro
    "c": dict(CENA=dict(PAT, cam25=[(0, 1930, 790, 2.1, 0.1)], actors=[
                  V.elenco([V.extra(keys=[(0, "stand")], x=1800, y=1040, look=0.3, mood="grin")], d25=V.D_PAT)]),
              BRILHO=(0.70, 0.5, 340), FRENTE=dict(spec=K.LEO, h=1350, pose="stand", mood="worried", x=0.2, pes=OH + 700),
              TEXTO=(("QUAL É O", E.WHITE, 140), ("VERDADEIRO 21?", AMARELO, 270)), TX=0.5, LARG=0.62,
              SELO=None, SELO_XY=(0.5, 105)),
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
