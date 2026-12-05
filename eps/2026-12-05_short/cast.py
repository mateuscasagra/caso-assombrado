# -*- coding: utf-8 -*-
"""Elenco do Short "Seu motorista chegou" (2026-12-05): Larissa (19), o motorista do carro preto, o Seu Valdir (Mobi branco)
e duas pessoas na porta da festa. Acessórios novos (no chars.py/rig.py desta pasta): hat="bone_app" (boné com o logo
"LEVA J" descascado, de frente e de costas), manchas=<cor> (manchas na pele), glitter=True (glitter nas maçãs do rosto)."""
from chars import P

# Larissa: pele morena clara, cabelo liso comprido, top de festa rosa-magenta, saia jeans escura, tênis branco, glitter, brincos
LARISSA = P(skin=(204, 156, 120), hair="long", hair_col=(26, 18, 14), top_col=(196, 50, 128), bottom_col=(44, 48, 74),
            shoe=(236, 236, 240), earrings=True, glitter=True)
# o motorista: boné escuro com o logo descascado, jaqueta preta, pele cinza-esverdeada com manchas, olheiras fundas
MOTORISTA = P(skin=(158, 168, 146), hair="short", hair_col=(20, 18, 16), top_col=(34, 36, 42), bottom_col=(30, 30, 34),
              shoe=(20, 20, 22), hat="bone_app", olheiras=True, manchas=(84, 104, 80))
# Seu Valdir: idoso simpático, cabelo e bigode grisalhos, camisa polo azul, calça bege (reaproveita o bigode do avô do vid-7)
VALDIR = P(skin=(206, 160, 124), hair="short", hair_col=(196, 196, 200), top_col=(58, 104, 156), bottom_col=(150, 128, 96),
           shoe=(86, 58, 40), bigode=(222, 222, 226), collar=True)
# gente na porta da festa (vistos de costas)
FESTA1 = P(skin=(120, 82, 60), hair="curly", hair_col=(20, 16, 14), top_col=(230, 210, 60), bottom_col=(40, 40, 50), shoe=(240, 240, 240))
FESTA2 = P(skin=(236, 200, 170), hair="pony", hair_col=(120, 70, 40), top_col=(40, 150, 140), bottom_col=(30, 30, 40), shoe=(30, 30, 34))
