# -*- coding: utf-8 -*-
"""Elenco do longo "O galo cantou depois das 3": Duda (16 anos), a vó Dona Cida (74), a vizinha Dona Zefa (60) e a mãe (só na foto do celular)."""
from chars import P

# Duda: camisola azul-clara de dormir, cabelo cacheado bagunçado, descalça (sapato = cor da pele), olheiras leves
DUDA = P(skin=(186, 136, 102), hair="curly", hair_col=(44, 28, 22), top_col=(176, 198, 228), bottom_col=(160, 184, 218), shoe=(182, 132, 98))
# A vó: coque branco, camisola rosada de flor, descalça. A "coisa" do quintal usa exatamente a mesma (as duas são iguais).
VO = P(skin=(224, 192, 164), hair="bun", hair_col=(234, 234, 238), top_col=(236, 208, 218), bottom_col=(224, 192, 206), shoe=(220, 188, 160), earrings=False, flores=(206, 92, 120))
# Dona Zefa: bobes no cabelo grisalho, camisola azul
ZEFA = P(skin=(212, 176, 148), hair="bun", hair_col=(150, 146, 150), top_col=(96, 128, 186), bottom_col=(84, 112, 168), shoe=(60, 50, 50))
# A mãe (só aparece como foto no celular)
MAE = P(skin=(190, 142, 108), hair="long", hair_col=(44, 28, 22), top_col=(150, 44, 62), bottom_col=(60, 52, 70), shoe=(70, 50, 44), earrings=True)
