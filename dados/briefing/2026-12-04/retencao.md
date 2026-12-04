# Retenção, 2026-12-04

Base: 6 curvas em `dados/canal/retencao/` (4 Shorts, 2 longos). Todos os vídeos têm poucos dias.
Aviso de amostra: os 2 longos têm 16 e 19 views. Cada degrau da curva vale 1 pessoa (7 a 14 pontos percentuais), então as curvas deles são só indício.
Sem `fila` do orquestrador nem `eps/`: não há roteiro com tempos por cena. As cenas abaixo são **inferidas** do roteiro (`vid-N/roteiro_*.md`) e do ritmo da fala. Rode `--plan` para confirmar.

## 1. Gancho (retido em 5% do vídeo)
| Vídeo | Tipo | Dur. | Retido em 5% | Retido em 50% | Fim |
|---|---|---|---|---|---|
| Monitor, Short (DsybmDlP) | Short | 88 s | **126%** (rewatch) | 61% | 33% |
| ET de Varginha (TDwtD788T2E) | Short | 149 s | 94% | 35% | 12% |
| Assobiador 3:03 (vdTxtCiA36c) | Short | 167 s | 90% | 47% | 15% |
| Desafio das escolas (SPE9YszDRAg) | Short | 134 s | 90% | 48% | 19% |
| Monitor, longo (4vadZ-OlPvU) | Longo | 362 s | 50% | 36% | 21% |
| Vigia noturno, longo (7ECk4DuKgpI) | Longo | 431 s | 20% | 10% | 10% |
- Primeiros 3 s (3% da curva): Monitor Short 128%, Varginha 104%, Assobiador 105%, Escolas 106%. Os Shorts não perdem ninguém nos 3 s iniciais. A perda começa em 4 a 6%, ou seja, em 5 a 9 s, quando o gancho acaba e entra o cartão de título.
- No longo do Monitor, 57% do público sai em 2% (7 s). No Vigia, 80% sai em 5% (21 s).
- O que segurou mais: o Monitor Short abre com o fato estranho e concreto ("R$ 200 por hora pra olhar uma mulher numa tela"), com uma imagem forte (monitor aceso, mulher dormindo). É o melhor em tudo: retenção em 50% (61%) e fim (33%), com 1.063 views.
- Aberturas em que o título promete um acontecimento, como "Toda noite às 3:03..." e Varginha, seguram bem no início (90 a 94%), mas caem mais rápido depois.
- O gancho em forma de regra abstrata ("Ninguém aqui sabe o seu nome...", Vigia) é o pior. Só tem folha plastificada na mesa, sem perigo na tela.

## 2. Quedas grandes
| Vídeo | Segundo | Queda | Cena provável | Motivo provável |
|---|---|---|---|---|
| Monitor longo | 7,2 | 43 pts | Fim do gancho e cartão "PAGO PRA VIGIAR... O MONITOR" | Cartão de título logo após o gancho; o espectador do feed sai |
| Monitor longo | 25,3 / 50,7 | 14 pts cada | Cap. 1, loja de instrumentos e anúncio | Apresentação lenta, sem tensão |
| Monitor longo | 362 | 14 pts | Fim | CTA/encerramento (normal) |
| Vigia longo | 8,6 | 30 pts | Gancho, folha da regra, vira cartão "VIGIA NOTURNO" | Cartão de título cedo e gancho sem ameaça visível |
| Vigia longo | 12,9 / 17,2 / 21,6 / 25,9 | 10 a 20 pts cada | Cap. 1, "A VAGA" | Parágrafos longos de narração (vaga, shopping, Gérson) sem mistério novo |
| Monitor Short | 5,3 / 6,2 | 4 a 6 pts | Fim do gancho (inferido) | Corte do gancho para a explicação |
| Monitor Short | 20,2 | 5,5 pts | Explicação do emprego (inferido) | Fala longa |
| Monitor Short | 86 a 87 | 6 pts | CTA final | Esperado |
| Varginha | 7,5 / 8,9 | 7 pts cada | Passagem do gancho para o contexto (inferido) | Contexto/apresentação cedo |
| Varginha | 16,4 / 17,9 / 19,4 | 5 pts cada | Fala longa de contexto (inferido) | Sem novo mistério |
| Assobiador | 8,3 / 10 / 11,7 | 6 a 11 pts | Depois do gancho "3:03" (inferido) | Apresentação do bairro e das regras |
| Assobiador | 165 a 167 | 10 a 12 pts | CTA | Esperado, mas o Short tem 167 s |
| Escolas | 2,7 / 6,7 / 16,1 | 6 a 10 pts | Gancho, transição, contexto | Entrada do contexto |
| Escolas | 131 a 133 | 6,5 pts | CTA | Esperado |

## 3. Padrões
- Todos os vídeos perdem a maior parte do público entre 5 e 10 s, logo depois do gancho. Em 5 dos 6 vídeos, a queda mais forte ou uma das mais fortes fica entre 6 e 9 s.
- Nos dois longos, a queda do cartão de título (7 a 9 s) é a maior do vídeo. O guia (seção 3) manda cartão de ~1,9 s logo depois do gancho; os dados mostram que isso custa público.
- Depois do gancho vem sempre um bloco de contexto com narração longa, com quedas de 5 a 10 pts a cada 1 a 2 s.
- Os Shorts mais longos (134 a 167 s) retêm 12 a 19% no fim. O Short de 88 s retém 33%. Quanto mais curto, melhor.
- O CTA do fim derruba 6 a 12 pts, só no final. Não é o problema principal.
- Os longos quase não têm tração (16 a 19 views). Não dá para tirar regra de retenção de longo ainda.

## 4. Calibração
`dados/calibracao.csv` tem só o cabeçalho, sem nenhuma linha. Não dá para dizer se a curadoria é otimista ou pessimista, nem por quantos pontos. Para começar, registre a nota da curadoria e a retenção estimada de cada episódio já publicado (ex.: Monitor Short: 33% real; Varginha: 12%; Assobiador: 15%; Escolas: 19%; Vigia: 10%; Monitor longo: 21%).

## Regras para o próximo roteiro
1. O gancho mostra o perigo ou o objeto estranho na tela nos primeiros 2 s, com uma frase concreta. Não use regra abstrata ou objeto parado (a folha do Vigia foi o pior caso).
2. Nada de cartão de título antes de 10 s, e depois do gancho ele não passa de ~1 s. Prefira o título como sobreposição curta sobre a cena, sem cortar o ritmo.
3. Logo depois do gancho (5 a 15 s), entre com uma cena de ação ou uma pista nova, nunca com contexto falado. Corte a apresentação para no máximo 2 frases antes do primeiro mistério.
4. Nenhum trecho de narração acima de ~8 s sem imagem nova, pista ou som. Nos longos, um novo mistério a cada 60 a 90 s, e o primeiro antes de 30 s.
5. Shorts: mire em 60 a 90 s. O de 88 s reteve 33% no fim e o de 167 s reteve 15%. Mesmo ao adaptar uma história longa, corte.
6. Mantenha o CTA curto (≤ 4 s) e preencha a calibração: grave nota da curadoria e retenção real de cada episódio em `dados/calibracao.csv`.
