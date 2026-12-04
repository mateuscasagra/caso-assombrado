# -*- coding: utf-8 -*-
"""Elenco do ep. 6 — O Monitor: Thomas (o vigia), o senhor Salomão (o recrutador), a Rachel (a mulher do quarto)
e os "outros" (gente de macacão branco, capuz e máscara que leva a Rachel)."""
from chars import P

# Thomas, ~25 anos, gerente da loja de instrumentos: camiseta preta de banda, calça jeans, tênis
THOMAS = P(skin=(196, 140, 104), hair="short", hair_col=(24, 18, 16), top_col=(36, 36, 40), bottom_col=(58, 78, 118),
           shoe=(230, 230, 236), estampa=(214, 60, 52))
# Thomas no trabalho novo: macacão cinza-azulado da empresa (a "roupa de trabalho fornecida")
THOMAS_U = P(skin=(196, 140, 104), hair="short", hair_col=(24, 18, 16), top_col=(92, 104, 120), bottom_col=(80, 92, 108),
             shoe=(40, 40, 44), macacao=True)
# Sr. Salomão: terno escuro, camisa branca, gravata vinho, careca com laterais grisalhas, óculos
SALOMAO = P(skin=(232, 200, 172), hair="bald", hair_col=(170, 170, 176), top_col=(40, 44, 58), bottom_col=(36, 40, 52),
            shoe=(24, 20, 20), terno=(130, 30, 44), glasses=True)
# Rachel: um pouco mais velha que o Thomas, cabelo comprido escuro, blusa clara e calça confortável (roupa de quem não sai)
RACHEL = P(skin=(226, 186, 150), hair="long", hair_col=(52, 34, 26), top_col=(214, 206, 192), bottom_col=(120, 128, 140),
           shoe=(210, 206, 200))
# Os "outros": macacão branco, capuz e máscara
OUTRO1 = P(skin=(220, 184, 150), hair="bald", top_col=(236, 238, 240), bottom_col=(226, 228, 232), shoe=(210, 214, 220),
           macacao=True, hat="capuz_mascara")
OUTRO2 = P(skin=(170, 120, 90), hair="bald", top_col=(236, 238, 240), bottom_col=(226, 228, 232), shoe=(210, 214, 220),
           macacao=True, hat="capuz_mascara")
