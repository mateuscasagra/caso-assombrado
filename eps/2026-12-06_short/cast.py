# -*- coding: utf-8 -*-
"""Elenco do Short "Sua mãe subiu" (2026-12-06): Bia (17 anos), seu Edvaldo (o porteiro) e a "mãe" (a coisa de camisola).
Acessório novo no rig.py desta pasta: camisola=<cor> (camisola longa até os tornozelos, por cima das pernas)."""
from chars import P

# Bia: pele morena clara, coque bagunçado, moletom largo cinza-lilás, pijama escuro, meia branca (o "sapato" é a meia), brincos pequenos
BIA = P(skin=(214, 170, 136), hair="bun", hair_col=(54, 34, 26), top_col=(150, 142, 172), bottom_col=(70, 64, 96),
        shoe=(238, 236, 240), hoodie=True, olheiras=True)
# Seu Edvaldo, o porteiro: senhor de bigode grisalho, camisa de uniforme azul-acinzentada com gola e crachá
EDVALDO = P(skin=(206, 160, 124), hair="short", hair_col=(176, 176, 182), top_col=(96, 112, 140), bottom_col=(44, 48, 62),
            shoe=(30, 28, 30), bigode=(214, 214, 218), uniform=True, collar=(190, 150, 60), emblem=(190, 150, 60), glasses=True)
# a "mãe": cabelo comprido e a camisola lilás do porta-retrato, pele cinza-esverdeada com manchas, olheiras fundas, descalça
MAE_GRIS = P(skin=(150, 170, 150), hair="long", hair_col=(40, 28, 26), top_col=(196, 186, 214), bottom_col=(196, 186, 214),
             shoe=(138, 158, 140), olheiras=True, manchas=(70, 96, 78), camisola=(200, 190, 218))
