# -*- coding: utf-8 -*-
"""Elenco do Short "O rapaz da festa junina" (Boto): Marina (17), tia Rosa, o Rapaz do chapéu branco e as moças da festa."""
from chars import P

# Marina: cabelo preso, vestido xadrez vermelho e chapéu de palha (até a cena 5)
MARINA = P(skin=(226, 176, 142), hair="pony", hair_col=(44, 28, 22), top_col=(196, 52, 56), bottom_col=(150, 38, 42), shoe=(120, 70, 48),
           vestido=(196, 52, 56), xadrez=(250, 236, 214), saia=0.1, hat="palha", earrings=True)
# Marina em casa, de madrugada: o mesmo vestido, sem o chapéu de palha
MARINA_CASA = P(skin=(226, 176, 142), hair="pony", hair_col=(44, 28, 22), top_col=(196, 52, 56), bottom_col=(150, 38, 42), shoe=(120, 70, 48),
                vestido=(196, 52, 56), xadrez=(250, 236, 214), saia=0.1, earrings=True)
# Tia Rosa: cabelo grisalho, lenço na cabeça, blusa verde-musgo e saia longa
ROSA = P(skin=(196, 150, 118), hair="bun", hair_col=(176, 174, 180), top_col=(86, 112, 82), bottom_col=(80, 62, 70), shoe=(70, 52, 46),
         vestido=(98, 74, 86), saia=0.15, hat="lenco")
# O Rapaz: terno branco, pele muito pálida, chapéu branco de aba larga escondendo os olhos
RAPAZ = P(skin=(236, 224, 226), hair="short", hair_col=(26, 24, 32), top_col=(244, 244, 240), bottom_col=(238, 238, 234), shoe=(250, 250, 248),
          terno=(176, 186, 210), hat="branco")
# Moças da festa (dançam com ele, cores de festa junina)
MOCA1 = P(skin=(214, 164, 130), hair="long", hair_col=(30, 22, 18), top_col=(236, 190, 52), bottom_col=(226, 168, 40), shoe=(90, 56, 40),
          vestido=(236, 190, 52), xadrez=(176, 40, 40), saia=0.1)
MOCA2 = P(skin=(170, 122, 92), hair="curly", hair_col=(22, 16, 14), top_col=(60, 130, 190), bottom_col=(50, 110, 170), shoe=(90, 56, 40),
          vestido=(60, 130, 190), xadrez=(250, 240, 220), saia=0.1)
MOCA3 = P(skin=(236, 196, 164), hair="pony", hair_col=(120, 70, 36), top_col=(70, 150, 90), bottom_col=(60, 130, 80), shoe=(90, 56, 40),
          vestido=(70, 150, 90), xadrez=(250, 230, 120), saia=0.1)
# Rapazes da festa (dançam com as moças, camisa xadrez e chapéu de palha)
MOCO1 = P(skin=(196, 146, 112), hair="short", hair_col=(30, 22, 18), top_col=(60, 100, 170), bottom_col=(70, 70, 96), shoe=(80, 56, 40), hat="palha")
MOCO2 = P(skin=(150, 104, 78), hair="short", hair_col=(20, 16, 14), top_col=(196, 120, 50), bottom_col=(60, 80, 70), shoe=(80, 56, 40), hat="palha")
