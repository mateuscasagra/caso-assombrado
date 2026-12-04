# Briefing do canal - 2026-12-04

Base: `dados/canal/videos.json` (11 vídeos, 32 inscritos, 6429 views). Fila vazia (`fila/` sem itens).
Aviso: amostra pequena (canal com 6 dias). Só 4 vídeos têm 3 dias ou mais (publicados até 30/11).
Os de 01/12 têm 2,7 dias: tratei como PROVISÓRIOS (têm analytics, mas ainda não valem como resultado).
Os de 02 e 03/12 (5 vídeos) ainda não contam: só views/likes, sem retenção. A fila não trouxe notas.
Mapeamento título -> episódio é por inferência (a tabela do guia não traz título). Dois ficaram incertos.

## 1. Melhores e piores (só vídeos com 3 dias ou mais)
Melhores:
1. Short "ET de Varginha" (28/11, 149s): 1394 views, 11 inscritos, 94% retido em 5%, 58s vistos (39%).
2. Short "O Assobiador" (30/11, 167s): 1368 views, 10 inscritos (o melhor por view: 0,73%), 88s vistos (53%).
3. Short "Desafio/Charlie Charlie" (29/11, 134s): retenção boa (52%, 69s) MAS só 58 views e 1 inscrito.
   Só serve como prova de que a retenção ia bem e o que faltou foi alcance (título/capa).
Piores:
1. Longo "Se alguém te chamar pelo nome..." (30/11, 431s): 16 views, 11,6% vistos, 49s, 0 inscritos; 30% saem aos 8,6s.
2. Charlie Charlie (acima): 58 views, 24x menos que Varginha, com retenção igual ou melhor.
3. Longo "Monitor" (01/12, 362s, provisório): 19 views, 36% vistos, 0 inscritos; 43% saem aos 7,2s.
Provisório de destaque: Short "Me pagam R$ 200 por hora" (01/12): 1063 views, 68% vistos (a melhor retenção), 4 inscritos.

## 2. O que repetir (evidência)
- Short com gancho em 1ª pessoa e detalhe concreto no título + "😨": 4 dos 5 Shorts de 1ª pessoa/lenda passaram de 1000 views
  (Varginha 1394, Assobiador 1368, Monitor 1063, Pedido 3h 1051; Chupa-Cabra 1435, ainda novo).
- Tema que o público já conhece ou premissa de uma linha: Varginha e Assobiador deram 10-11 inscritos cada. Repita lenda brasileira e creepypasta curta.
- Short de 1:30 a 2:45 aguenta bem: 53% vistos aos 167s (Assobiador); 68% aos 88s (Monitor). Duração não é o problema.
- Cortar em Short o mesmo caso do longo: o Short do Monitor teve 1063 views contra 19 do longo (56x). Padrão (2 casos: Monitor e Outro, com Outro ainda novo).
- Final com loop/pergunta (Assobiador, Monitor): retenção de 53 a 68%. Só 2 casos, tratar como hipótese.

## 3. O que evitar (evidência)
- Longos 16:9 por enquanto: 3 longos com 3 dias ou menos têm 12, 16 e 19 views, e os 2 com analytics têm 12-36% vistos, 0 inscritos. Padrão (3 de 3).
  Eles não ganham alcance sozinhos. Só use longo como destino de Short (chamada no final).
- Primeiros 10s dos longos: quedas de 30% (8,6s) e 43% (7,2s). Gancho fraco; abrir já no susto/premissa, sem cartão.
- Título sem gancho de história ou sem emoji: Charlie ("O desafio que assustou TODAS as escolas do Brasil") teve 58 views. Caso isolado (1 vídeo), mas é o único Short fraco com 3 dias ou mais.
- Título de longo com "E se..." ou sem número/valor concreto: os 3 longos ficaram abaixo de 20 views. Hipótese, sem teste separado.
- Short acima de 2:30 sem inscritos extras: não há diferença visível. Não use 3:00 só por usar (sem evidência a favor).

## 4. Pendências de dados
- Vídeos de 02-03/12 (Chupa-Cabra 1435, Pedido 1051, Outro 203, Vigia 244): reavaliar a partir de 05-06/12.
- O longo "Se alguém te chamar pelo nome" não consta na tabela do guia; confirmar o episódio.
- O Short "NADA entra. NADA sai" (79s, 244 views) provavelmente é o Vigia Noturno (Ep. 4); confirmar.
- Sem dados de capa (CTR) no JSON: não dá para separar efeito de capa e de título.

## 5. Temas já usados (não repetir)
- ET de Varginha (piloto; lenda).
- Charlie Charlie (Ep. 2; desafio).
- O Assobiador (Ep. 3; creepypasta r/nosleep, 3:03).
- Vigia noturno com regras estranhas (Ep. 4; "E se...?", original).
- O Outro / voz idêntica à minha conversando com a mãe (Ep. 5 + Short vid-12).
- O Monitor / mulher presa num quarto, R$ 200 por hora (Ep. 6; creepypasta).
- Chupa-Cabra no sítio do avô, 1997 (Ep. 7; original).
- A Loira do Banheiro com Seu Tião (Ep. 8; piloto).
- A Noite do Apagão, vizinho no portão (Ep. 9; original).
- O Pedido das 3 da Manhã, motoboy e endereço que não existe (Ep. 10).
- Longo "Se alguém te chamar pelo nome, NÃO RESPONDA... nem se for a sua MÃE" (tema: voz que imita a mãe; fica perto do Ep. 5, evitar repetir).
- Lacuna: nenhum "caso real" brasileiro recente além de Varginha e do desafio escolar; lendas (Saci, Curupira, Mula sem Cabeça, Boitatá) ainda não foram usadas.
