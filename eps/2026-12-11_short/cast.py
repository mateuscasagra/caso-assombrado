# -*- coding: utf-8 -*-
"""Elenco do Short "Mula sem Cabeça": Bia (15 anos, camisola, descalça), a mãe (camisola de flor, cabelo solto) e o pai (pijama).
Descalça = o "sapato" tem a cor da pele (os pés aparecem nus). Acessórios novos no rig.py desta pasta:
  camisola=<cor>, flores=<cor>, queimada=True (bainha chamuscada), manchas=<cor> (fuligem no rosto), prop "cabresto", prop "dedo"."""
from chars import P

PELE_BIA = (240, 204, 176)
PELE_MAE = (232, 196, 166)
PELE_PAI = (214, 172, 138)

# Bia: cabelo castanho preso num rabo, camisola azul-clara de algodão, descalça, olheiras leves de quem não dormiu
BIA = P(skin=PELE_BIA, hair="pony", hair_col=(60, 38, 28), top_col=(176, 200, 232), bottom_col=(176, 200, 232), shoe=PELE_BIA,
        camisola=(176, 200, 232))
# a mãe: cabelo comprido solto, camisola de flor (creme com florzinhas rosa), descalça
MAE = P(skin=PELE_MAE, hair="long", hair_col=(62, 40, 30), top_col=(238, 226, 206), bottom_col=(238, 226, 206), shoe=PELE_MAE,
        camisola=(238, 226, 206), flores=(214, 118, 138))
# a mãe depois do fogo: a mesma camisola, bainha queimada, rosto e braços sujos de fuligem, olheiras
MAE_CINZA = P(skin=(206, 176, 152), hair="long", hair_col=(58, 38, 30), top_col=(224, 212, 194), bottom_col=(224, 212, 194), shoe=(150, 138, 130),
              camisola=(224, 212, 194), flores=(190, 112, 128), queimada=True, manchas=(40, 34, 32), olheiras=True)
# o pai: pijama listrado verde, cabelo curto grisalho, barba por fazer, descalço
PAI = P(skin=PELE_PAI, hair="short", hair_col=(78, 70, 66), top_col=(86, 132, 112), bottom_col=(70, 110, 96), shoe=PELE_PAI, stripe=(214, 226, 214))
