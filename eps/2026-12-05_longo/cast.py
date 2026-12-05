# -*- coding: utf-8 -*-
"""Elenco do longo "Chupa-Cabra no sítio do meu avô" (1997): o Caio criança, o Vô, o Caio adulto e o filho dele."""
from chars import P

# Caio, 12 anos: pele morena clara, cabelo curto bagunçado, camiseta listrada larga, bermuda, chinelo
CAIO = P(skin=(214, 168, 132), hair="messy", hair_col=(34, 24, 18), top_col=(196, 84, 64), stripe=(244, 236, 214), bottom_col=(70, 84, 110),
         shoe=(214, 70, 60))
# Vô, 70 anos: branco queimado de sol, barba e bigode brancos, camisa xadrez de botão, calça de brim, botina, espingarda
VO = P(skin=(226, 172, 138), hair="short", hair_col=(226, 226, 230), top_col=(150, 52, 44), bottom_col=(84, 88, 108), shoe=(70, 46, 30),
       bigode=(232, 232, 236), barba=(220, 220, 226), collar=True, olheiras=True)
# Vô de dia: com o chapéu de palha
VO_DIA = P(skin=(226, 172, 138), hair="short", hair_col=(226, 226, 230), top_col=(150, 52, 44), bottom_col=(84, 88, 108), shoe=(70, 46, 30),
           bigode=(232, 232, 236), barba=(220, 220, 226), collar=True, olheiras=True, hat="palha")
# Vô de pijama listrado e chapéu (cena do quarto, primeira noite)
VO_PIJAMA = P(skin=(226, 172, 138), hair="short", hair_col=(226, 226, 230), top_col=(96, 120, 170), stripe=(236, 236, 240), bottom_col=(96, 120, 170),
              shoe=(70, 46, 30), bigode=(232, 232, 236), barba=(220, 220, 226), olheiras=True, hat="palha")
# Caio adulto (41 anos): o mesmo rosto, barba rala, camiseta escura
CAIO_ADULTO = P(skin=(214, 168, 132), hair="short", hair_col=(34, 24, 18), top_col=(46, 50, 64), bottom_col=(60, 62, 76), shoe=(60, 56, 56),
                barba=(60, 44, 36), olheiras=True)
# Filho do Caio, 12 anos: camiseta azul de acampamento
FILHO = P(skin=(214, 168, 132), hair="short", hair_col=(34, 24, 18), top_col=(52, 104, 186), bottom_col=(60, 70, 60), shoe=(220, 220, 226))
# Caio de chapéu de palha (o chapéu do avô), na manhã depois do tiro
CAIO_CHAPEU = P(skin=(214, 168, 132), hair="messy", hair_col=(34, 24, 18), top_col=(196, 84, 64), stripe=(244, 236, 214), bottom_col=(70, 84, 110),
                shoe=(214, 70, 60), hat="palha")
