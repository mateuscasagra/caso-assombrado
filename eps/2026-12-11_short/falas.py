# -*- coding: utf-8 -*-
"""Falas do Short "Mula sem Cabeça" (Bia, 15 anos, 1ª pessoa). Formato: veja o cabeçalho do modelo."""
MOTOR_VOZ = "elevenlabs"

VOZES = {
    "N": dict(el=("ZPsRjgkcEZrCBONpMnfV", dict(stability=0.4, similarity_boost=0.8, style=0.4)),     # Dara (Bia, narradora)
              edge=("pt-BR-FranciscaNeural", "+8%", "+4Hz"), tensa=True),
    "M": dict(el=("qiPEUVsraZ9jPQZFYhfc", dict(stability=0.5, similarity_boost=0.8, style=0.25)),    # Angel (a mãe, calma e suave)
              edge=("pt-BR-FranciscaNeural", "-4%", "-6Hz")),
    "P": dict(el=("xHUwLsLfyqiYOIVTzLRW", dict(stability=0.6, similarity_boost=0.8, style=0.2)),     # Marcos (pai, grave, sonolento)
              edge=("pt-BR-AntonioNeural", "-8%", "-12Hz")),
}
VEL_VOZ = 1.1

FALAS = [
    dict(cena=0, hold=0.4, punch=["w:cabeça"],
         segs=[("N", "Meia-noite de quinta pra sexta. / Um galope no pasto. / E um pescoço pegando fogo, / sem **cabeça** nenhuma.")]),
    dict(cena=1, hold=0.5,
         segs=[("N", "Na hora de dormir, minha mãe tinha dito:"),
               ("M", "Aconteça o que acontecer, Bia, / nunca saia do quarto."),
               ("N", "Eu saí. / Corri pro quarto deles. / A cama da minha mãe estava **vazia**.")]),
    dict(cena=2, segs=[("N", "O cachorro nem latiu. / Ficou embaixo da mesa da varanda, tremendo. / O galope deu a volta na casa. / E o varal pegou **fogo**.")]),
    dict(cena=3, hold=0.6,
         segs=[("N", "Na cozinha, o galope parou. / Ela encostou o pescoço de fogo no vidro."), ("PAUSE", 0.5),
               ("N", "E o vidro começou a **trincar**.")]),
    dict(cena=4, hold=0.5,
         segs=[("N", "Corri de volta. / A janela do corredor estourou. / O galope parou do outro lado da porta. / E ela respirava no buraco da **fechadura**."),
               ("PAUSE", 0.4),
               ("N", "Voltei no quarto. / O lado da minha mãe estava frio. / E o chinelo dela tinha sumido.")]),
    dict(cena=5, segs=[("N", "A porta de trás abriu sozinha. / Eu me escondi embaixo da mesa."), ("PAUSE", 0.5),
                       ("N", "Ela entrou. / Cada casco queimava o piso por onde passava.")]),
    dict(cena=6, hold=0.5,
         segs=[("N", "O pescoço de fogo se virou pra baixo. / Pra **mim**."), ("PAUSE", 0.4),
               ("N", "E o fogo chegou na toalha.")]),
    dict(cena=7, hold=0.6,
         segs=[("PAUSE", 0.5), ("N", "Aí o fogo apagou de uma vez. / Eu olhei pros cascos."), ("PAUSE", 0.4),
               ("N", "Viraram pés. / Descalços. / Sujos de cinza.")]),
    dict(cena=8, hold=0.4,
         segs=[("N", "Era a minha mãe. / Ela me viu e não ficou assustada. / Só cansada."), ("PAUSE", 0.4),
               ("M", "Bia... / filha. / Eu falei pra você nunca sair do quarto.")]),
    dict(cena=9, hold=0.6,
         segs=[("N", "Aí o meu pai chamou do quarto."),
               ("P", "Mulher? / Cadê você? / Cheiro de queimado..."),
               ("N", "E a minha mãe respondeu com a voz de **sempre**."), ("PAUSE", 0.3),
               ("M", "Aqui na cozinha, amor. / O café queimou. / Já vou deitar.")]),
    dict(cena=10, hold=0.6, end_fade=True,
         segs=[("PAUSE", 0.5), ("N", "Se fosse a sua mãe, / você contaria pro seu pai? / Segue o Caso Assombrado.")]),
]
