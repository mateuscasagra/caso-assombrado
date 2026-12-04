# -*- coding: utf-8 -*-
"""Elenco do piloto "A Loira do Banheiro" (com o apresentador fixo do canal, o Seu Tião)."""
from chars import P

# Seu Tião, o contador de causos: caipira, chapéu de palha, capim na boca, barba e bigode brancos, camisa xadrez
TIAO = P(skin=(184, 126, 90), hair="short", hair_col=(214, 214, 218), top_col=(156, 64, 48), bottom_col=(92, 82, 70),
         shoe=(76, 50, 32), hat="palha", bigode=(226, 226, 228), barba=(230, 230, 230), capim=True, collar=True)
# Júlia, 12 anos, uniforme de escola pública: camiseta branca, calça azul
JULIA = P(skin=(226, 186, 150), hair="pony", hair_col=(62, 38, 26), top_col=(242, 242, 240), bottom_col=(42, 62, 122),
          shoe=(232, 232, 236))
AMIGA1 = P(skin=(150, 100, 70), hair="curly", hair_col=(30, 20, 16), top_col=(242, 242, 240), bottom_col=(42, 62, 122),
           shoe=(40, 40, 44))
AMIGA2 = P(skin=(232, 198, 164), hair="bun", hair_col=(150, 90, 44), top_col=(242, 242, 240), bottom_col=(42, 62, 122),
           shoe=(200, 60, 70))
# a Loira: pálida, cabelo loiro comprido e molhado, vestido branco, algodão no nariz, olheiras
LOIRA = P(skin=(222, 222, 214), hair="long", hair_col=(226, 204, 128), top_col=(232, 232, 228), bottom_col=(226, 226, 222),
          shoe=(220, 220, 220), algodao=True, olheiras=True)
