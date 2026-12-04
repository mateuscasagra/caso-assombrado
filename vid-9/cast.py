# -*- coding: utf-8 -*-
"""Elenco de "A Noite do Apagão"."""
from chars import P

# você: 17 anos, 3º ano; regata cinza (calor), bermuda, chinelo
EU = P(skin=(196, 140, 104), hair="messy", hair_col=(34, 24, 18), top_col=(140, 146, 156), bottom_col=(60, 70, 96),
       shoe=(40, 40, 44))
# professor Gabriel: camisa social azul-clara, calça escura, óculos, cabelo grisalho penteado, cara de quem gosta de reprovar
GABRIEL = P(skin=(226, 190, 160), hair="short", hair_col=(120, 116, 112), top_col=(176, 200, 226), bottom_col=(50, 54, 66),
            shoe=(30, 26, 24), glasses=True, collar=True)
# Seu Gerson: 79 anos, careca com laterais brancas, bigode, camisa de botão bege, calça de tergal, chinelo
GERSON = P(skin=(214, 170, 136), hair="bald", hair_col=(226, 226, 228), top_col=(206, 190, 150), bottom_col=(96, 90, 80),
           shoe=(80, 60, 44), bigode=(232, 232, 234), glasses=True, collar=True)
# sua mãe, a Márcia: técnica de enfermagem (pijama cirúrgico azul-claro), coque, brincos
MAE = P(skin=(190, 134, 100), hair="bun", hair_col=(40, 26, 20), top_col=(150, 196, 214), bottom_col=(150, 196, 214),
        shoe=(236, 236, 232), scrub=True, earrings=True)
# soldado Ribeiro: PM novo e cansado, farda cinza, colete torto, boné
RIBEIRO = P(skin=(170, 120, 90), hair="short", hair_col=(26, 20, 16), top_col=(110, 116, 124), bottom_col=(70, 76, 86),
            shoe=(24, 22, 20), colete=(46, 52, 58), hat="cap", olheiras=True)
RIBEIRO_FARDA = P(skin=(170, 120, 90), hair="short", hair_col=(26, 20, 16), top_col=(110, 116, 124), bottom_col=(70, 76, 86),
                  shoe=(24, 22, 20), terno=(40, 40, 50), collar=True)
# vizinhos e gente do velório
VIZ1 = P(skin=(120, 84, 60), hair="short", hair_col=(30, 24, 20), top_col=(60, 60, 70), bottom_col=(40, 40, 48), shoe=(20, 20, 22))
VIZ2 = P(skin=(232, 196, 166), hair="long", hair_col=(120, 80, 40), top_col=(40, 40, 46), bottom_col=(40, 40, 48), shoe=(20, 20, 22))
VIZ3 = P(skin=(200, 150, 116), hair="bun", hair_col=(200, 200, 204), top_col=(70, 60, 80), bottom_col=(50, 44, 56), shoe=(20, 20, 22), glasses=True)
RIBEIRO_QUEPE = P(skin=(170, 120, 90), hair="short", hair_col=(26, 20, 16), top_col=(110, 116, 124), bottom_col=(70, 76, 86),
                  shoe=(24, 22, 20), terno=(40, 40, 50), collar=True, hat="quepe")
