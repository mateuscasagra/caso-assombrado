# -*- coding: utf-8 -*-
"""Elenco do Short "O galo da vizinha": Duda (16 anos) e a vó dela (a de verdade e a que imita)."""
from chars import P

# Duda: camisola azul-clara de dormir, cabelo bagunçado, descalça (sapato = cor da pele)
DUDA = P(skin=(236, 200, 170), hair="messy", hair_col=(52, 34, 28), top_col=(176, 198, 228), bottom_col=(160, 184, 218),
         shoe=(232, 196, 166))
# A vó: coque branco, camisola rosada de flor, descalça. A imitação usa exatamente a mesma (as duas vós são iguais).
VO = P(skin=(224, 192, 164), hair="bun", hair_col=(234, 234, 238), top_col=(236, 208, 218), bottom_col=(224, 192, 206),
       shoe=(220, 188, 160), earrings=False)
