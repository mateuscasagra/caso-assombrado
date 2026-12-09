# -*- coding: utf-8 -*-
"""Elenco do longo "Trinta e oito entraram no simulacro": Léo (narrador, nº 21), Davi (nº 9), Marta (professora),
o Extra (igual a Léo, número 21 em vermelho), os alunos de uniforme e as cópias (mesmo desenho dos alunos, olhos secos)."""
from chars import P

AZUL = (40, 80, 160)
MARINHO = (28, 36, 74)


def _aluno(skin, hair, hcol, **kw):
    return P(skin=skin, hair=hair, hair_col=hcol, top_col=(238, 238, 234), bottom_col=MARINHO, shoe=(236, 236, 240), uniform=True,
             collar=AZUL, emblem=AZUL, **kw)


# Léo: uniforme com o número 21 (azul) e mochila; as variações apagam a tinta aos poucos ("como tinta lavada")
LEO = _aluno((242, 210, 182), "short", (30, 22, 18), mochila=(40, 44, 60), numero="21", numero_col=(40, 80, 160))
LEO_A = [P(**{**dict(LEO), "numero_a": a}) for a in (0.62, 0.34, 0.12)]
LEO_SEM = _aluno((242, 210, 182), "short", (30, 22, 18), mochila=(40, 44, 60))
# O Extra: o mesmo rosto e o mesmo uniforme, com o "21" em vermelho e sem mochila
EXTRA = _aluno((242, 210, 182), "short", (30, 22, 18), numero="21", numero_col=(206, 30, 36))
EXTRA_LIMPO = _aluno((242, 210, 182), "short", (30, 22, 18))          # o garoto da foto de 2011, sem número
# Davi: amigo, camiseta suja de tinta azul (a mancha no peito é a pista da cópia), número 9
DAVI = P(skin=(176, 124, 92), hair="curly", hair_col=(26, 18, 14), top_col=(214, 214, 204), bottom_col=MARINHO, shoe=(236, 236, 240),
         uniform=True, collar=AZUL, emblem=AZUL, estampa=(60, 150, 210))
# Marta: professora, cabelo preso, blusa vinho sobre o uniforme da escola
MARTA = P(skin=(236, 200, 170), hair="bun", hair_col=(60, 40, 30), top_col=(160, 50, 80), bottom_col=(50, 50, 66), shoe=(60, 46, 44), earrings=True, glasses=True)
MARTA_SOLTA = P(skin=(236, 200, 170), hair="long", hair_col=(60, 40, 30), top_col=(160, 50, 80), bottom_col=(50, 50, 66), shoe=(60, 46, 44), earrings=True, glasses=True, olheiras=True)

# alunos da fila (variados: pele, cabelo, altura vem do visual.py)
ALUNOS = [
    _aluno((236, 200, 170), "long", (60, 40, 28)),            # Ana (nº 1)
    _aluno((120, 84, 62), "short", (22, 16, 14)),             # Bruno (nº 2)
    _aluno((246, 214, 184), "pony", (150, 100, 50)),
    _aluno((190, 138, 100), "curly", (30, 20, 16)),
    _aluno((240, 206, 176), "short", (110, 70, 40)),
    _aluno((100, 70, 52), "long", (16, 12, 12)),
    _aluno((232, 196, 164), "bun", (40, 30, 24)),
    _aluno((210, 160, 120), "short", (20, 16, 14)),
    _aluno((244, 212, 180), "long", (190, 150, 80)),
    _aluno((150, 106, 78), "curly", (24, 18, 14)),
    _aluno((238, 204, 172), "pony", (50, 34, 26)),
    _aluno((226, 184, 146), "short", (70, 48, 30)),
    _aluno((96, 66, 50), "short", (14, 10, 10)),
    _aluno((240, 206, 178), "long", (40, 28, 22)),            # Yasmin (nº 37, a última da fila)
]
