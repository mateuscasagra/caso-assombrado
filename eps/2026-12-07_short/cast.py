# -*- coding: utf-8 -*-
"""Elenco do Short "As pegadas do meu irmão": Dani (16 anos, 1ª pessoa), Caio (irmão, 8 anos, descalço) e a Vovó (só na lembrança).
O Curupira não é um boneco do rig: é desenhado em visual.py (d_curupira), porque os pés dele ficam virados pra trás."""
from chars import P

# Dani: pele morena, cabelo cacheado preso, camiseta, bermuda, tênis sujo de barro
DANI = P(skin=(168, 118, 86), hair="curly", hair_col=(38, 24, 18), top_col=(78, 138, 170), bottom="shorts", bottom_col=(150, 130, 96),
         shoe=(176, 156, 126))
# Caio: 8 anos, pele morena, camiseta de time (vermelha com listra), bermuda, DESCALÇO (o pé tem a cor da pele; o chinelo ficou no açude)
CAIO = P(skin=(176, 124, 90), hair="short", hair_col=(30, 20, 16), top_col=(196, 40, 48), stripe=(240, 240, 236), bottom="shorts",
         bottom_col=(46, 66, 130), shoe=(176, 124, 90), head=1.12)
# Vovó (lembrança): cabelo branco em coque, óculos, vestido de chita com xale
VOVO = P(skin=(212, 168, 138), hair="bun", hair_col=(232, 230, 234), top_col=(134, 74, 96), bottom_col=(104, 58, 78), colete=(214, 176, 120), glasses=True, shoe=(70, 54, 48),
         trim=(226, 190, 120))
