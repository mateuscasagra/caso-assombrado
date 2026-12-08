# -*- coding: utf-8 -*-
"""SOM do longo "Trinta e oito entraram no simulacro" (2026-12-09). Tudo sintetizado em codigo.
Chaves = cenas de falas.FALAS. Efeitos amarrados as palavras da narracao.
"""
from motor import np, SR, noise, _bp, _env, _norm  # noqa: F401

SONS = {
    0: dict(sfx=["sirene@0.1~w:alunos", "sting@w:sete"]),
    1: dict(sfx=["hum@w:sombra~w:longe", "sting@w:nome", "heartbeat@w:vinte", "sting@w:camiseta"]),
    2: dict(sfx=["hum@w:postes~w:acendem", "click@w:apagam", "queda@w:prancheta",
                 "sting@w:própria", "heartbeat@w:abre", "sting@w:apaga"], music_off=True),
    "titulo": dict(sfx=["boom"]),
    3: dict(sfx=["click@w:cadeado", "bate@w:bate", "sirene@w:sirene~w:sirene+2.0",
                 "static@w:altofalante", "steps@w:voltam~w:dormindo", "respira@w:seguro"]),
    4: dict(sfx=["creak@w:range", "click@w:lanterna", "heartbeat@w:treze", "sting@w:treze", "hum@w:silhuetas~w:inclinada"]),
    5: dict(sfx=["static@w:altofalante", "steps@w:arrastam~w:pátio", "bate@w:bate", "creak@w:treme",
                 "heartbeat@w:branco", "bate@w:batida", "bate@w:batida+0.6", "sting@w:cinco"], music_off=True),
    6: dict(sfx=["click@w:lanterna", "sting@w:sorri", "heartbeat@w:sorri", "bate@w:chuto",
                 "macaneta@w:abro", "steps@w:corre~end"], music_off=True),
    7: dict(sfx=["steps@0.2~w:silhuetas", "click@w:celular", "hum@w:turma", "sting@w:ele"]),
    8: dict(sfx=["steps@0.2~w:estoura", "quebra@w:estoura", "creak@w:dezesseis", "creak@w:abrir",
                 "creak@w:dezoito", "steps@w:última~w:metros", "hum@w:sala"]),
    9: dict(sfx=["lock@w:tranca", "knocks@w:batem~w:rachando", "creak@w:rachando", "click@w:botão",
                 "heartbeat@w:reflexo", "sting@w:nuca", "acende@w:luzes"], music_off=True),
    10: dict(sfx=["sirene@0.2~1.1", "wind@0.5~w:marta", "sting@w:aluno", "heartbeat@w:lembro"]),
}

SFX_EXTRA = {}
GAIN_EXTRA = dict(sirene=0.4, hum=0.6)
