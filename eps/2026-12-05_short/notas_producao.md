# Notas de produção (animação) — 2026-12-05_short

Arquivos: cast.py, cenas.py (patio, noite, ramo), visual.py. Também: rig.py (prop `prancheta`, `numero` na camiseta, poses `inclina_leve`/`cabeca_vira`) e chars.py (chapéu `bone`).

## Conferido nos quadros (build/frames e montagens por tempo, cenas 0 a 5)
- Cena 'titulo' removida; sem cartão de título; "17:40" pequeno no canto na cena 0.
- Extra de corpo inteiro, sorriso, sem piscar, sombra pro lado contrário, na tela desde o 1º quadro (cena 0). Nenhuma cena antes do susto mostra onde a coisa está além da própria fila.
- Pés no chão em todos os quadros (Marta não agacha: se inclina de pé). Objetos presos na mão (prancheta na mão da Marta); braços de "presente" abaixo da cabeça.
- Legenda (y≈1480) fica sobre torsos/chão, nunca sobre rostos; CTA e faixa "PARTE 2 AMANHÃ" no alto, a fila na parte de baixo (rostos < y 1440).
- Regra 46: cenário com variação de cor/textura/sujeira, várias luzes (sódio, luar, verde da SAÍDA, janelas), grade de cor, bloom; céu, 3 camadas de árvores com luar, eucaliptos, copas, arbustos, capim; poças; foreground desfocado (grade, capim) e ramo que balança; postes que falham (cena 4); câmera sempre se movendo.

## Defeitos conhecidos
- sons.py está com erro de sintaxe (docstring aberta, editado por outro agente): `python ep.py` falha no import. Conferência feita com um runner que ignora o sons.py.
- Cabeça do Extra "vira" só por inclinação (-27 graus) + olhos; o rig não gira a cabeça 90 graus.
- A luz do poste que "volta" na cena 4 é uma camada de poças por cima do pátio escuro (não idêntica ao pátio aceso).
- "SIMULACRO · 17:40" aparece como o relógio vermelho "17:40" (sem a palavra) durante toda a cena 0.
