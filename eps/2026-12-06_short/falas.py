# -*- coding: utf-8 -*-
"""Falas do Short "Sua mãe subiu" (Bia, 17 anos, 1ª pessoa). Formato: veja o cabeçalho do modelo."""
MOTOR_VOZ = "elevenlabs"

VOZES = {
    "N": dict(el=("ZPsRjgkcEZrCBONpMnfV", dict(stability=0.4, similarity_boost=0.8, style=0.4)),     # Dara (Bia, narradora)
              edge=("pt-BR-FranciscaNeural", "+8%", "+4Hz"), tensa=True),
    "B": dict(el=("ZPsRjgkcEZrCBONpMnfV", dict(stability=0.35, similarity_boost=0.8, style=0.45)),    # Dara (Bia falando)
              edge=("pt-BR-FranciscaNeural", "+8%", "+4Hz"), tensa=True),
    "E": dict(el=("X3j2R63Qu4Gdv6dsU2hB", dict(stability=0.5, similarity_boost=0.8, style=0.25)),     # Moutella (seu Edvaldo / porteiro)
              edge=("pt-BR-AntonioNeural", "-6%", "-12Hz")),
    "M": dict(el=("qiPEUVsraZ9jPQZFYhfc", dict(stability=0.5, similarity_boost=0.8, style=0.25)),     # Angel (a mãe, calma)
              edge=("pt-BR-FranciscaNeural", "-4%", "-6Hz")),
}
VEL_VOZ = 1.1

FALAS = [
    dict(cena=0, segs=[("N", "Dez e quarenta e sete da noite. / O interfone toca... e o porteiro diz: / sua mãe **subiu**.")]),
    dict(cena=1, segs=[("E", "Bia, sua mãe subiu agora, tá? / Já entrou no elevador."),
                       ("N", "Minha mãe, que mandou áudio faz um minuto."), ("PAUSE", 0.3),
                       ("M", "Filha, tô parada no trânsito da marginal. / Chego daqui a uma hora, não abre pra ninguém.")],
         hold=0.5),
    dict(cena=2, segs=[("N", "Eu ligo pro seu Edvaldo no celular da portaria."),
                       ("E", "Alô? / Bia? / Não tem ninguém subindo, menina."),
                       ("B", "O senhor acabou de me chamar no interfone."),
                       ("E", "Eu não chamei. / O interfone do seu andar tá fora do ar **desde as nove**.")],
         punch=["w:nove"]),
    dict(cena=3, segs=[("N", "Então quem me avisou falou de **onde**?")], hold=0.6),
    dict(cena=4, segs=[("N", "No corredor, a luz do quarto da minha mãe tá acesa."), ("PAUSE", 1.0)], hold=0.8),
    dict(cena=5, segs=[("PAUSE", 0.6), ("M", "Filha... / Não abre... / pra ninguém."), ("PAUSE", 0.3),
                       ("N", "A voz é exatamente a do áudio.")], hold=0.3),
    dict(cena=6, end_fade=True, hold=0.5,
         segs=[("N", "Se o interfone tocar e disser que sua mãe subiu... / você atende? / Segue o Caso Assombrado.")]),
]
