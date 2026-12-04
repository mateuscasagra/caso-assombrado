# -*- coding: utf-8 -*-
"""Elenco do ep. 4 — Vigia Noturno: Rafa (você, 19 anos) e o seu Gérson (vigia da manhã, ~60 anos)."""
from chars import P

# Rafa (Rafaela): a protagonista, 19 anos. Moletom mostarda para destacar no escuro; brincos.
RAFA = P(skin=(176, 122, 86), hair="curly", hair_col=(34, 24, 18), top_col=(196, 150, 58), bottom_col=(46, 52, 70),
         shoe=(236, 236, 240), hoodie=True, earrings=True)

# Seu Gérson: uniforme azul-marinho de segurança, boné, cabelo grisalho.
GERSON = P(skin=(122, 82, 58), hair="short", hair_col=(176, 176, 180), top_col=(44, 58, 98), bottom_col=(34, 36, 46),
           shoe=(26, 24, 24), hat="cap", uniform=True, collar=(28, 36, 64), emblem=(226, 186, 70))

# Mãe de Rafa: técnica de enfermagem, chega do plantão de uniforme hospitalar (pijama cirúrgico verde-água).
MAE = P(skin=(168, 116, 80), hair="bun", hair_col=(30, 22, 18), top_col=(112, 182, 186), bottom_col=(98, 166, 172),
        shoe=(236, 236, 236))

# O faxineiro da madrugada: colorido como os outros, mas destoando: uniforme verde-petróleo surrado, crachá em branco,
# cabelo bagunçado, barba por fazer, olheiras fundas e cara de aflito (mood "worried").
FAXINEIRO = P(skin=(198, 152, 118), hair="messy", hair_col=(84, 70, 60), top_col=(46, 118, 124), bottom_col=(52, 56, 62),
              shoe=(34, 30, 28), uniform=True, collar=(32, 84, 90), emblem=(238, 236, 226), barba=(62, 52, 46), olheiras=True)
