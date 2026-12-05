# REFAZER (feedback do dono em 05/12/2026)

O Short já foi renderizado e agendado, mas o dono pediu para refazer. O dono precisa apagar/cancelar o vídeo antigo no Studio antes de a versão nova subir (senão fica duplicado).

**Manter:** roteiro, curadoria, narração em ElevenLabs (`voz_cache/`), sons e a animação em geral. O dono disse que **a animação ficou muito boa**: não refaça cenários, câmera, cena do interfone etc.

**Corrigir só estes dois pontos:**
1. **Final (cena 6, a mulher):** hoje só aparecem os **pés** dela. A mulher precisa **entrar/aparecer de corpo inteiro** no final (camisola, pele cinza-esverdeada, cabeça inclinada, olhos fixos), já com ameaça crível de corpo inteiro (regra 46), no último segundo, junto do áudio novo de 0:09. Garanta o enquadramento com a mulher inteira visível e a legenda/cartão sem cobrir o rosto (o rosto fica acima de CAP_Y ≈ 1480). Reveja também a cena 5: ali só pés está certo (ajuste da curadoria); o corpo inteiro é só no fim.
2. **Um erro de concordância** no texto (o dono não disse qual). Releia TODO texto do vídeo em `falas.py` (narração e legenda) e em `visual.py` (telas de celular, rótulos, cartão final "VOCÊ ATENDE?", "Mãe está digitando...", "CURTE E COMENTA e segue o @CasoAssombrados") e `descricao.txt`/título; corrija o que estiver fora de concordância, acento ou pontuação. Se mudar uma fala em `falas.py`, a voz ElevenLabs da frase é regerada: confira a cota (`python automacao/cota_elevenlabs.py <caracteres>`).

Depois: `curador-animacao`, então `canal.py set 2026-12-06_short status=pronto_render ...`, commit e push.
