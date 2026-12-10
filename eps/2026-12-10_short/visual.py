# -*- coding: utf-8 -*-
"""IMAGEM do episódio (quem escreve: o agente animador). EXEMPLO do modelo: o começo do Short "O Outro", nos dois formatos.

VISUAL = {cena: dict(...)}   (cena = a mesma chave de falas.FALAS; o cartão de título não precisa de entrada)
  bg="sala"                    cenário 2.5D (uma chave de cenas.C25)
  cam25=[(deixa, cx, cy, zoom, avanço), ...]   câmera em px do plano dos bonecos; deixa = 0 | "w:palavra" | "end-0.5"
                               zoom 1 = a largura inteira do plano; avanço (0..0.3) = dolly, dá a paralaxe
  foco=0..1 ou [(deixa, v)]    0 tudo nítido, 1 fundo desfocado (foco no boneco)
  actors=[...]                 bonecos: dict(spec=<cast>, x=fração, y=fração (pés), h=altura px, keys=[(deixa, pose)],
                               look, mood/moods, costas, mov, walk, passos, talk_voice, d25 (profundidade), escuro, noblink, vivo)
                               camadas do plano dos bonecos: dict(layer="<png>", d25=...); desenhos: dict(desenho="<nome>", ...)
  tensao=0..1                  intensidade da trilha de suspense
  fx=dict(shake=(deixa, deixa)), red_flash="w:palavra", flash="w:palavra"
  cta_short="w:Se", cta_txt=("O QUE VOCÊ", "FARIA?"), cta_y=430, cta_x=0.5, fim_short="w:resto"   chamada final
                               (no 16:9 ponha o texto num terço com cta_x=0.3 e o personagem no outro: nada de texto no rosto)
TITULO: o cartão de título (3 linhas: cima, NOME, baixo) e o fundo dele (um PNG de bg/).
LUZ_BG: luz da cena nos bonecos, por cenário: (cor em cima, cor embaixo, lado iluminado -1/+1, cor do contorno de luz).
Desenho novo: escreva d_<nome>(w, sh, a, t) e registre em DESENHOS (w = camada do plano dos bonecos, RGBA).
Confira com: python ep.py --frames (quadros em build/frames/) e olhe cada quadro contra a regra 46 do guia.
"""
from motor import *  # noqa: F401,F403  (ACT, cue, ease, Image, ImageDraw, ImageFilter, DESENHOS, CURTO...)
from motor import _fx, _fy

import cenas as C
from cast import LEO, MAE, OUTRO

TITULO = dict(linhas=("E SE VOCÊ OUVISSE A SUA VOZ...", "O OUTRO", "...CONVERSANDO COM A SUA MÃE?"),
              fundo="corredor25_fundo" if CURTO else "sala16_fundo")

LUZ_BG = dict(corredor=((1.04, 0.97, 0.9), (0.74, 0.74, 0.84), 1, (255, 200, 130)),
              cozinha=((1.06, 1.0, 0.92), (0.82, 0.82, 0.9), -1, (190, 215, 255)),
              sala=((1.0, 0.95, 0.92), (0.66, 0.68, 0.82), 1, (255, 196, 130)))


def d_vulto25(w, sh, a, t):
    """o Outro escuro, parado no vão aceso da cozinha (contraluz), aparecendo devagar. a["vao"] = caixa do vão no cenário"""
    k = ease((t - cue(sh, a["de"])) / 0.6) if a.get("de") is not None else 1.0
    x0, y0, x1, y1 = a["vao"]
    e = (y1 - y0) / 520                         # o vulto tem ~a altura do vão
    cx = (x0 + x1) / 2 + 10
    lay = Image.new("RGBA", (300, 560), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    cor = (14, 10, 10, int(235 * k))
    c, hy = 150, 70
    d.ellipse((c - 42, hy - 42, c + 42, hy + 42), fill=cor)
    d.polygon([(c - 24, hy + 46), (c + 24, hy + 46), (c + 30, hy + 230), (c - 30, hy + 230)], fill=cor)
    for sg in (-1, 1):
        d.line((c + sg * 20, hy + 58, c + sg * 42, hy + 140, c + sg * 38, hy + 228), fill=cor, width=10, joint="curve")
        d.line((c + sg * 12, hy + 224, c + sg * 20, hy + 340, c + sg * 24, hy + 470), fill=cor, width=10, joint="curve")
    lay = lay.filter(ImageFilter.GaussianBlur(2))
    if abs(e - 1) > 0.02:
        lay = lay.resize((int(300 * e), int(560 * e)), Image.LANCZOS)
    w.alpha_composite(lay, (int(cx - 150 * e), int(y1 - 4 - (hy + 470) * e)))


DESENHOS["vulto25"] = d_vulto25

if CURTO:
    # ================================================================== Short (vertical): corredor e cozinha (cenas.corredor25/cozinha25)
    CO_Y = _fy(C.CO_CHAO)
    LEO_H, MAE_H, OUTRO_H = 950, 700, 880
    LEO_ROSTO = C.CO_CHAO - 0.8 * LEO_H                       # rosto do Léo no corredor (pra close): ~ pés - 0,8 h

    def LEO_(x, keys, **kw):
        """o Léo no corredor (pés perto da câmera), de uniforme e mochila, vivo"""
        base = dict(spec=LEO, x=_fx(x), y=CO_Y, h=LEO_H, keys=keys, vivo=True)
        base.update(kw)
        return base

    def MAE_SENTADA(**kw):
        """mãe de frente, sentada atrás da mesa (plano d25=1.12, junto com a mesa); boca mexe quando ela fala"""
        base = dict(spec=MAE, x=_fx(C.CZ_MAE[0]), y=_fy(C.CZ_MAE[1] + 0.255 * MAE_H), h=MAE_H, keys=[(0, "sit")], look=0.6,
                    mood="happy", talk_voice="M", bob=[("O", 2.0), ("M", 3.5)], d25=1.12)
        base.update(kw)
        return base

    def OUTRO_SENTADO(**kw):
        """o Outro: igual ao Léo, de moletom cinza, sentado DE COSTAS pra câmera, na frente da mesa"""
        base = dict(spec=OUTRO, x=_fx(C.CZ_OUTRO[0]), y=_fy(C.CZ_OUTRO[1] + 0.255 * OUTRO_H), h=OUTRO_H, keys=[(0, "sit")], costas=True,
                    corte_y=C.CZ_OUTRO[1] + 12, bob=[("O", 4.0)])
        base.update(kw)
        return base

    def COZINHA(mae=None, outro=None):
        """do fundo pra frente: cadeira da mãe -> mãe -> mesa (plano 1.12) -> o Outro -> a cadeira dele (plano 1.0)"""
        return [dict(layer="cz25_cadeira_mae", d25=1.12), mae or MAE_SENTADA(), dict(layer="cz25_mesa", d25=1.12),
                outro or OUTRO_SENTADO(), dict(layer="cz25_cadeira")]

    VISUAL = {
        # 0 — ele acabou de entrar (a porta da frente atrás dele); a câmera chega devagar
        0: dict(bg="corredor", tensao=0.3, cam25=[(0, 760, 1180, 1.0, 0.0), ("end", 560, 1260, 1.12, 0.12)], foco=[(0, 0.0), ("end", 0.5)],
                actors=[LEO_(470, [(0, "stand")], look=0.5, mood="calm")]),
        # 1 — de costas, andando pelo corredor rumo ao vão aceso da cozinha; a câmera vai atrás
        1: dict(bg="corredor", tensao=0.5,
                cam25=[(0, 640, 1260, 1.05, 0.0), ("w:surpresa", 700, 1170, 1.12, 0.16), ("end", 720, 1120, 1.22, 0.22)], foco=0.3,
                actors=[dict(spec=LEO, x=_fx(560), y=CO_Y, h=LEO_H, keys=[(0, "stand")], costas=True, passos=(0.3, "w:surpresa"),
                             mov=[(0.3, _fx(560), CO_Y, LEO_H), ("w:surpresa", _fx(690), _fy(1760), 720)])]),
        # 2 — close no rosto, o vão da cozinha desfocado atrás
        2: dict(bg="corredor", tensao=0.75, red_flash="w:sua",
                cam25=[(0, 600, LEO_ROSTO + 40, 1.9, 0.05), ("end", 600, LEO_ROSTO + 40, 2.15, 0.12)], foco=1.0,
                actors=[LEO_(560, [(0, "stand")], look=0.8, mood="terrified", noblink=True)]),
        "titulo": dict(tensao=0.6),
        # 3 — a cozinha vista da porta: a câmera entra pelo batente
        3: dict(bg="cozinha", tensao=0.5, cam25=[(0, 690, 1180, 1.0, 0.0), ("end", 690, 1330, 1.1, 0.26)], foco=[(0, 0.2), ("end", 0.7)],
                actors=COZINHA()),
        # 4 — passos vindo: o vulto aparece no vão, e você corre (sai pela esquerda)
        4: dict(bg="corredor", tensao=1.0,
                cam25=[(0, 620, 1250, 1.3, 0.05), ("w:corre", 640, 1230, 1.42, 0.1), ("end", 520, 1280, 1.25, 0.04)], foco=0.4,
                fx=dict(shake=("w:corre", "end")),
                actors=[dict(desenho="vulto25", de="w:Passos", d25=1.8, vao=C.CO_VAO),
                        LEO_(560, [(0, "flinch"), ("w:corre-0.2", "run")], look=0.9, mood="terrified", walk=("w:corre", "end", _fx(560), -0.3))]),
        # 5 — CHAMADA: o corredor vazio, e ele parado no vão da cozinha, olhando pra você
        5: dict(bg="corredor", tensao=0.9, cta_short="w:Se", cta_txt=("O QUE VOCÊ", "FARIA?"), cta_y=430, fim_short="w:resto",
                cam25=[(0, 720, 1080, 1.05, 0.0), ("w:Se", 720, 850, 1.5, 0.18), ("end", 720, 830, 1.65, 0.28)], foco=0.0,
                actors=[ACT(OUTRO, _fx(732), _fy(C.CO_VAO[3] - 4), 470, [(0, "stand")], mood="grin", noblink=True, escuro=0.3, d25=1.8)]),
    }

else:
    # ================================================================== longo (16:9): a sala ao entardecer (cenas.sala16)
    SA_Y = _fy(C.SA_CHAO)
    LEO_H = 640
    LEO_ROSTO = C.SA_CHAO - 0.8 * LEO_H
    VX0, VY0, VX1, VY1 = C.SA_VAO

    def LEO_(x, keys, **kw):
        """o Léo na sala (pés perto da câmera), de uniforme e mochila, vivo"""
        base = dict(spec=LEO, x=_fx(x), y=SA_Y, h=LEO_H, keys=keys, vivo=True)
        base.update(kw)
        return base

    VISUAL = {
        # 0 — ele acabou de entrar pela porta da frente; a câmera chega devagar pela sala
        0: dict(bg="sala", tensao=0.3, cam25=[(0, 1000, 700, 1.0, 0.0), ("end", 760, 760, 1.15, 0.12)], foco=[(0, 0.0), ("end", 0.5)],
                actors=[LEO_(760, [(0, "stand")], look=0.5, mood="calm")]),
        # 1 — de costas, atravessando a sala rumo ao vão aceso da cozinha; a câmera vai atrás
        1: dict(bg="sala", tensao=0.5,
                cam25=[(0, 900, 760, 1.05, 0.0), ("w:surpresa", 1300, 700, 1.15, 0.12), ("end", 1500, 680, 1.3, 0.2)], foco=0.3,
                actors=[dict(spec=LEO, x=_fx(760), y=SA_Y, h=LEO_H, keys=[(0, "stand")], costas=True, passos=(0.3, "w:surpresa"),
                             mov=[(0.3, _fx(760), SA_Y, LEO_H), ("w:surpresa", _fx(1420), _fy(1090), 500)])]),
        # 2 — close no rosto, o vão da cozinha desfocado atrás
        2: dict(bg="sala", tensao=0.75, red_flash="w:sua",
                cam25=[(0, 1150, LEO_ROSTO + 30, 2.0, 0.05), ("end", 1150, LEO_ROSTO + 30, 2.3, 0.12)], foco=1.0,
                actors=[LEO_(1150, [(0, "stand")], look=0.8, mood="terrified", noblink=True)]),
        "titulo": dict(tensao=0.6),
        # 3 — por cima do ombro dele: a câmera avança devagar para o vão aceso (as vozes vêm de lá)
        3: dict(bg="sala", tensao=0.5, cam25=[(0, 1300, 660, 1.2, 0.0), ("end", 1600, 620, 1.6, 0.3)], foco=[(0, 0.3), ("end", 1.0)],
                actors=[LEO_(980, [(0, "stand")], costas=True, h=640, y=_fy(1296 + 40))]),
        # 4 — passos vindo: o vulto aparece no vão, e você corre (sai pela esquerda)
        4: dict(bg="sala", tensao=1.0,
                cam25=[(0, 1350, 680, 1.3, 0.05), ("w:corre", 1350, 680, 1.4, 0.1), ("end", 1050, 700, 1.2, 0.04)], foco=0.4,
                fx=dict(shake=("w:corre", "end")),
                actors=[dict(desenho="vulto25", de="w:Passos", d25=1.6, vao=C.SA_VAO),
                        LEO_(1150, [(0, "flinch"), ("w:corre-0.2", "run")], look=0.9, mood="terrified", walk=("w:corre", "end", _fx(1150), -0.3))]),
        # 5 — CHAMADA: a sala vazia, e ele parado no vão da cozinha, olhando pra você
        5: dict(bg="sala", tensao=0.9, cta_short="w:Se", cta_txt=("O QUE VOCÊ", "FARIA?"), cta_y=230, cta_x=0.3, fim_short="w:resto",
                cam25=[(0, 1200, 660, 1.0, 0.0), ("w:Se", (VX0 + VX1) / 2 - 300, 600, 1.45, 0.18),
                       ("end", (VX0 + VX1) / 2 - 300, 590, 1.6, 0.28)],
                foco=0.0,
                actors=[ACT(OUTRO, _fx((VX0 + VX1) / 2 + 10), _fy(VY1 - 4), 560, [(0, "stand")], mood="grin", noblink=True, escuro=0.3,
                            d25=1.6)]),
    }
