# -*- coding: utf-8 -*-
"""Elenco do longo "O Assobiador": Duda (13), Nola (7), Caíque (12), pai Aurélio, mãe Marta, a família do Caíque e a menina nova."""
from chars import P

# Duda, 13 anos: pele morena, cabelo preso (rabo de cavalo), camiseta de pijama grande
DUDA = P(skin=(190, 134, 98), hair="pony", hair_col=(34, 22, 18), top_col=(120, 132, 176), bottom_col=(82, 78, 116),
         shoe=(190, 186, 196))
# Nola, 7 anos: maria-chiquinha, pijama de estrelas (azul-escuro), muito magrinha
NOLA = P(skin=(196, 142, 106), hair="chiquinha", hair_col=(40, 26, 20), top_col=(70, 84, 150), bottom_col=(60, 70, 130),
         shoe=(220, 190, 200), head=1.1)
# Caíque, 12 anos: branco, cabelo espetado, moletom azul
CAIQUE = P(skin=(244, 214, 190), hair="messy", hair_col=(96, 66, 40), top_col=(46, 92, 170), bottom_col=(52, 56, 74),
           shoe=(230, 230, 236), hoodie=True)
# Pai Aurélio: alto, forte, camiseta regata clara, barba curta, calmo
PAI = P(skin=(176, 124, 90), hair="short", hair_col=(30, 22, 18), top_col=(214, 210, 200), bottom_col=(58, 62, 84),
        shoe=(70, 56, 48), barba=(40, 30, 26), head=1.04)
# Mãe Marta: cabelo solto, camisola
MAE = P(skin=(204, 150, 112), hair="long", hair_col=(44, 28, 22), top_col=(196, 170, 190), bottom_col=(196, 170, 190),
        shoe=(120, 90, 90))
# Pais do Caíque: pálidos, de cara fechada
PAI_C = P(skin=(236, 206, 182), hair="short", hair_col=(80, 60, 44), top_col=(110, 116, 124), bottom_col=(60, 60, 70),
          shoe=(50, 44, 42), olheiras=True)
MAE_C = P(skin=(240, 210, 188), hair="long", hair_col=(120, 84, 56), top_col=(130, 120, 128), bottom_col=(70, 66, 80),
          shoe=(60, 52, 52), olheiras=True)
# Menina nova da rua, uns 10 anos
MENINA = P(skin=(226, 186, 150), hair="pony", hair_col=(60, 40, 28), top_col=(214, 120, 140), bottom_col=(90, 110, 150),
           shoe=(230, 230, 236))
# Nova família da casa do Caíque (cenas finais)
PAI_N = P(skin=(214, 170, 136), hair="short", hair_col=(40, 30, 24), top_col=(70, 120, 90), bottom_col=(60, 64, 90), shoe=(70, 56, 48))
MAE_N = P(skin=(220, 176, 140), hair="bun", hair_col=(50, 34, 26), top_col=(200, 160, 70), bottom_col=(70, 70, 100), shoe=(90, 70, 60))
# Mãe cansada (olheiras) na porta do quarto
MAE_T = P(skin=(204, 150, 112), hair="long", hair_col=(44, 28, 22), top_col=(196, 170, 190), bottom_col=(196, 170, 190), shoe=(120, 90, 90), olheiras=True)
