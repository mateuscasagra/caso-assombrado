# -*- coding: utf-8 -*-
"""Narracao do Short "O galo da vizinha" (Duda, 16, em 1a pessoa; vo da cama = sussurro; voz do quintal = mesma voz, doce demais)."""
MOTOR_VOZ = "elevenlabs"

VOZES = {
    "N": dict(el=("ZPsRjgkcEZrCBONpMnfV", dict(stability=0.4, similarity_boost=0.8, style=0.4)),      # Dara (Duda, narradora jovem)
              edge=("pt-BR-FranciscaNeural", "+8%", "+4Hz"), tensa=True),
    "V": dict(el=("fs3nd19KF2GO2hLTzkBm", dict(stability=0.6, similarity_boost=0.8, style=0.2)),      # Lucinda (vo da cama, cansada, sussurro)
              edge=("pt-BR-FranciscaNeural", "-12%", "-10Hz")),
    "Q": dict(el=("fs3nd19KF2GO2hLTzkBm", dict(stability=0.85, similarity_boost=0.85, style=0.05)),   # Lucinda (voz do quintal, doce, sem respirar)
              edge=("pt-BR-FranciscaNeural", "-4%", "-2Hz")),
}
VEL_VOZ = 1.10

FALAS = [
    dict(cena=0, segs=[("N", "O galo da vizinha cantou às três e dez. / E alguém respondeu do quintal, com a voz da **minha vó**."),
                       ("PAUSE", 0.3), ("Q", "Já vou, galo.")]),
    dict(cena=1, segs=[("N", "Minha vó estava do meu lado. / Deitada. / De olhos fechados. / **Boca fechada**.")], hold=0.4),
    dict(cena=2, segs=[("N", "Vó sempre disse: galo depois das três, ninguém responde."),
                       ("PAUSE", 0.5), ("N", "Ele cantou de novo."), ("Q", "Já vou, galo.")]),
    dict(cena=3, segs=[("N", "A voz mudou o jeito. / Ficou perto da janela."), ("PAUSE", 0.3),
                       ("Q", "Duda... / tô com sede. / Vem abrir a porta pra vó.")]),
    dict(cena=4, segs=[("N", "Eu fui até a porta da cozinha. / Só pra olhar pela fresta. / Não ia abrir."),
                       ("PAUSE", 0.8), ("N", "Pela fresta, vi a vó do quintal, de costas, parada. / A cabeça virando **devagar**."),
                       ("PAUSE", 0.3), ("Q", "Abre, minha filha.")], hold=0.4),
    dict(cena=5, segs=[("N", "Eu corri de volta. / A vó tinha sentado na cama. / Olhos abertos. / Olhando pro teto."),
                       ("PAUSE", 0.4), ("V", "[whispers] Não responde.")], hold=0.8),
    dict(cena=6, segs=[("N", "Aí a voz da janela falou de novo. / Palavra por palavra, junto com a boca da minha vó."),
                       ("PAUSE", 0.5), ("Q", "Duda... abre.")], hold=0.8, punch=["w:abre"]),
    dict(cena=7, hold=0.5, end_fade=True,
         segs=[("PAUSE", 0.5), ("N", "Uma é a minha vó. / **Qual delas** você deixa entrar? / Segue o Caso Assombrado.")]),
]
