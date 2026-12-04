# -*- coding: utf-8 -*-
"""Elenco do Short "O Chupa-Cabra" (1997): o avô (seu Tonho), o neto (o narrador, criança em 1997)."""
from chars import P

# avô: pele morena queimada de sol, cabelo grisalho, bigode, chapéu de palha, camisa xadrez de botão, calça de brim, botina
AVO = P(skin=(170, 112, 78), hair="short", hair_col=(196, 196, 200), top_col=(150, 52, 44), bottom_col=(84, 78, 70),
        shoe=(70, 46, 30), hat="palha", bigode=(210, 210, 214), collar=True)
# neto, uns 10 anos: camiseta azul, bermuda, chinelo
NETO = P(skin=(196, 140, 104), hair="short", hair_col=(30, 20, 16), top_col=(52, 104, 186), bottom_col=(70, 70, 82),
         shoe=(230, 230, 236))
