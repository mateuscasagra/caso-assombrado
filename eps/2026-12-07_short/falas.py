# -*- coding: utf-8 -*-
"""Falas do Short "As pegadas do meu irmão" (Dani, 16 anos, 1ª pessoa). Formato: veja o cabeçalho do modelo."""
MOTOR_VOZ = "elevenlabs"

VOZES = {
    "N": dict(el=("ZPsRjgkcEZrCBONpMnfV", dict(stability=0.4, similarity_boost=0.8, style=0.4)),      # Dara (Dani, narradora)
              edge=("pt-BR-FranciscaNeural", "+8%", "+4Hz"), tensa=True),
    "V": dict(el=("X3j2R63Qu4Gdv6dsU2hB", dict(stability=0.5, similarity_boost=0.8, style=0.3)),      # Moutella (vovó, lembrança)
              edge=("pt-BR-FranciscaNeural", "-6%", "-10Hz")),
    "C": dict(el=("YbP0Eq5RE5uOoCEl7F3T", dict(stability=0.35, similarity_boost=0.8, style=0.5)),      # Weverton tom subido (Caio)
              edge=("pt-BR-AntonioNeural", "+8%", "+20Hz"), tom=1.19),
}
VEL_VOZ = 1.1

FALAS = [
    dict(cena=0, segs=[("N", "As pegadas do meu irmão entravam na mata. / Mas os dedos apontavam **pra mim**.")], hold=0.3),
    dict(cena=1, segs=[("N", "O Caio, de oito anos, sumiu da pescaria. / Eu corri atrás dele pela trilha do sítio.")]),
    dict(cena=2, segs=[("N", "A vovó dizia:"), ("V", "Pegada ao contrário, minha filha, / não segue."),
                       ("PAUSE", 0.3), ("N", "Eu segui mesmo assim.")], hold=0.3),
    dict(cena=3, segs=[("N", "E ouvi ele me chamar."), ("C", "Dani! / Aqui!"),
                       ("N", "Da esquerda. / Depois da direita. / Depois de trás de mim.")], hold=0.4),
    dict(cena=4, segs=[("N", "Achei ele sentado num tronco. / Tranquilo. / Sorrindo."), ("PAUSE", 1.0),
                       ("N", "E em pé, atrás dele, tinha **alguém**. / Eu sabia o nome dele.")],
         hold=0.5, punch=["w:alguém"]),
    dict(cena=5, segs=[("N", "Ele me olhou. / Sorriu com todos os dentes. / E me fez sinal pra chegar mais perto."),
                       ("PAUSE", 0.8)], hold=1.0),
    dict(cena=6, end_fade=True, hold=0.8,
         segs=[("PAUSE", 0.4), ("N", "Se achar pegada virada pra trás na mata... / você segue?"), ("PAUSE", 0.3),
               ("N", "Segue o Caso Assombrado.")]),
]
