# -*- coding: utf-8 -*-
"""Narracao do Short "O rapaz da festa junina" (Boto). Marina (17) em 1a pessoa; tia Rosa quase sem fala; rapaz de voz baixa."""
MOTOR_VOZ = "elevenlabs"

VOZES = {
    "N": dict(el=("ZPsRjgkcEZrCBONpMnfV", dict(stability=0.4, similarity_boost=0.8, style=0.4)),      # Dara (Marina, narradora jovem)
              edge=("pt-BR-FranciscaNeural", "+8%", "+4Hz"), tensa=True),
    "R": dict(el=("liAlPCvGDJ0qsfPupueo", dict(stability=0.8, similarity_boost=0.85, style=0.1)),     # Paulo Becker (rapaz, grave e calmo)
              edge=("pt-BR-AntonioNeural", "-8%", "-12Hz")),
    "T": dict(el=("EeTjZnu1OfgjhGKT6ywY", dict(stability=0.6, similarity_boost=0.8, style=0.2)),      # Lax Whisper (tia Rosa, sussurro)
              edge=("pt-BR-FranciscaNeural", "-10%", "-8Hz")),
}
VEL_VOZ = 1.10

FALAS = [
    dict(cena=0, segs=[("N", "Ele dançou com todas as meninas da festa. / E não tirou o chapéu **nem pra mim**.")]),
    dict(cena=1, segs=[("N", "Ninguém conhecia ele. / Mas seis meninas já tinham saído da festa com ele, / e **nenhuma** voltou.")]),
    dict(cena=2, segs=[("N", "Minha tia Rosa me puxou pelo braço. / Ela nunca olhava pra ele. / Só pro chapéu."),
                       ("PAUSE", 0.3), ("T", "[whispers] Se ele te chamar pelo nome, já é tarde."),
                       ("PAUSE", 0.5), ("N", "E ela **tremia**.")]),
    dict(cena=3, segs=[("N", "Ele parou na minha frente."), ("PAUSE", 0.3),
                       ("R", "Dança comigo, Marina."), ("PAUSE", 0.5),
                       ("N", "Eu não tinha dito o meu **nome**.")], hold=0.4),
    dict(cena=4, segs=[("N", "Ele me levou pra longe da luz, até a beira do rio. / A cada passo, o chão ficava mais mole."),
                       ("PAUSE", 0.5), ("R", "Sete... / você é a sétima."), ("PAUSE", 0.4),
                       ("N", "Atrás dele, na areia, vi os sapatos das seis. / Enfileirados. / **Molhados**.")]),
    dict(cena=5, segs=[("N", "Eu puxei o chapéu dele. / Com toda a força."), ("PAUSE", 1.0),
                       ("N", "No alto da cabeça dele tinha um **buraco**. / Aberto. / Respirando.")], hold=0.6, punch=["w:buraco"]),
    dict(cena=6, hold=0.5, end_fade=True,
         segs=[("N", "Voltei com o chapéu na mão. / Às três da manhã, bateram na porta de casa. / Três batidas, molhadas."),
               ("PAUSE", 0.8), ("N", "Eu devolvo o chapéu... / ou abro a porta? / Segue o Caso Assombrado.")]),
]
