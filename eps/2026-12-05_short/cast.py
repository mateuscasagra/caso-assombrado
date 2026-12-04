# -*- coding: utf-8 -*-
"""Elenco do ep. "Trinta e oito entraram" (Parte 1): Léo (o narrador, 21), o Extra (igual a ele, com o 21 em vermelho),
a professora Marta, o amigo Davi, a Yasmin (a 37) e a turma de uniforme (camiseta branca, bermuda azul-marinho)."""
from chars import P

NAVY = (28, 36, 84)
AZUL = (40, 80, 160)
BRANCO = (236, 236, 232)


def ALUNO(skin, hair, hair_col, **kw):
    """aluno da turma: uniforme da escola estadual (camiseta branca com gola e brasão azuis, bermuda azul-marinho)"""
    base = dict(skin=skin, hair=hair, hair_col=hair_col, top_col=BRANCO, bottom_col=NAVY, shoe=(232, 232, 236),
                uniform=True, collar=AZUL, emblem=AZUL)
    base.update(kw)
    return P(**base)


# Léo: o narrador, boné vermelho-escuro, mochila, número de chamada 21 na camiseta (azul-marinho)
LEO = ALUNO((242, 208, 178), "short", (34, 24, 18), hat="bone", mochila=(196, 82, 44), numero=("21", NAVY))
# Léo depois do susto: o 21 sumiu da camiseta
LEO_SEM21 = ALUNO((242, 208, 178), "short", (34, 24, 18), hat="bone", mochila=(196, 82, 44))
# O Extra: igual a todo mundo, só um pouco pálido demais, e o MESMO 21, em vermelho
EXTRA = ALUNO((232, 206, 188), "short", (26, 20, 18), numero=("21", (214, 30, 36)))
# Marta: professora, óculos, coque, blusa verde-azulada, saia escura, brincos
MARTA = P(skin=(206, 158, 124), hair="bun", hair_col=(54, 38, 34), top_col=(46, 122, 132), bottom="skirt", bottom_col=(48, 48, 70),
          shoe=(40, 34, 36), glasses=True, earrings=True)
# Davi: o amigo, cabelo crespo, mochila azul
DAVI = ALUNO((146, 100, 72), "curly", (22, 16, 14), mochila=(52, 88, 160))
# Yasmin: a número 37, rabo de cavalo
YASMIN = ALUNO((196, 146, 110), "pony", (62, 34, 30))
# turma (variada: tom de pele, cabelo, mochila)
T1 = ALUNO((246, 214, 188), "short", (92, 62, 36))
T2 = ALUNO((212, 160, 122), "long", (30, 22, 20))
T3 = ALUNO((120, 82, 58), "short", (18, 14, 12), mochila=(60, 120, 90))
T4 = ALUNO((236, 198, 164), "pony", (150, 96, 44))
T5 = ALUNO((166, 116, 84), "curly", (26, 20, 18))
T6 = ALUNO((244, 208, 176), "bun", (70, 44, 34), mochila=(150, 60, 130))
T7 = ALUNO((104, 70, 50), "long", (16, 12, 12))
T8 = ALUNO((226, 184, 148), "short", (60, 40, 28), mochila=(70, 70, 90))
TURMA = [T1, T2, T3, T4, T5, T6, T7, T8]
