# Retenção: briefing para o roteirista (2026-12-07)

Dados: Analytics até 03/12, 10 curvas (3 longos, 7 Shorts). Meta: longos de 25,4% para 36% de % vista.
AVISO: os 3 longos têm só 8–20 views válidas. A curva anda em degraus de 5–10 pontos. Leia como indício, não como lei.

## 1. Longos: % vista e distância da meta (36%)
| Longo (roteiro) | Dur. | % vista | Falta p/ 36% | Vista média | Sobra aos 5% | Onde o público sai |
|---|---|---|---|---|---|---|
| Monitor, R$ 200/h (vid-6) | 362 s | 37% | atingiu (+1) | 132 s | 60% | 35 pts aos 7 s; 10 aos 25 s; 10 aos 51 s; depois estável em ~35% até o fim |
| Voz/O Outro (vid-5) | 389 s | 28% | -8 pts | 108 s | sem dado | sem curva (poucas views) |
| Vigia/Se te chamarem pelo nome (vid-4) | 431 s | 12% | -24 pts | 49 s | 20% | 30 pts aos 8,6 s; 20 aos 13 s; 20 aos 17 s; 10% ficam até o fim |
Média dos 3: ~25,7%. Para chegar a 36% basta repetir o Monitor: o corpo do vídeo dele é plano (35% de 43 s até 326 s). O problema é só o início.

Primeiros 30 s (lupa):
- Monitor: 90% (4 s), 55% (7 s), 60% (18 s), 45% (25 s), 40% (29 s). Perde 45 pts em 7 s, depois sangra mais 20 até 40 s.
- Vigia: 100% (4 s), 70% (9 s), 50% (13 s), 30% (17 s), 10% (26 s). Perde 90% em 26 s, e quem passa disso fica até o fim.
- Os dois têm gancho falado de 3 falas (~7–10 s), CARTÃO DE TÍTULO logo depois, e capítulo 1 de contexto (anúncio de emprego / vaga). Inferência pelos roteiros e pelas descrições (Vigia: capítulo 1 em 0:11; Voz: em 0:21).
- A saída em massa cai quase junto com o cartão de título e a entrada do capítulo 1 sem mistério novo.

## 2. Gancho: o que segurou mais (retido aos 5%)
Shorts: Monitor 124%, animais do avô 112%, endereço que não existe 109%, voz em casa 106%, regras do emprego 104%, ET 94%, Escolas 93%, Assobio 92%. (Acima de 100% = reassistir/voltar.)
Longos: Monitor 60%, Vigia 20%.
- O gancho do Monitor (dinheiro + regra "nunca fazer perguntas" + imagem da mulher na tela) segura bem no Short (124%) e perde 40% no longo. A diferença é o que vem depois do gancho: o Short entra direto na história; o longo para num cartão de título e num capítulo de contexto.
- Gancho "regra" no Vigia ("não responda se te chamarem pelo nome") caiu mais que o resto. A regra é abstrata: não mostra perigo na tela.
- Aberturas com cena concreta e ameaça (animais atacados, endereço inexistente) seguraram 109–112%.
- Primeiros 3 s: os Shorts mantêm 104–127% aos 3% do vídeo (sem queda). Nos longos, 3% = 11–13 s e já caiu 45–50%.

## 3. Quedas grandes (segundo, cena, motivo provável)
Longos:
- Monitor 7,2 s (-35%): fim do gancho + cartão de título. Pior queda do canal. Motivo: cartão = pausa sem perigo; capítulo 1 começa na loja de instrumentos.
- Monitor 25,3 s e 50,7 s (-10% cada): capítulo 1, fala longa sobre anúncio/formulários, sem mistério novo. 112 s (-5%): capítulo 2, regras do Sr. Salomão em fala corrida.
- Monitor 362 s (-10%): fim do vídeo/CTA (esperado).
- Vigia 8,6 s (-30%): fim do gancho + cartão "VIGIA NOTURNO" e entrada da vaga (exposição). 12,9 s e 17,2 s (-20% cada): capítulo 1, conversa de contratação sem perigo. 21,6 s e 25,9 s (-10%): mesma cena.
Shorts (referência; quedas de 5–12 s se repetem em 7 de 8):
- Regras do emprego 5,5–7,9 s (-12/-11/-9%): pior Short (31%). Hook em lista de regras sem imagem de perigo.
- Animais do avô 5,8 s e 7,2 s; Voz em casa 6,2 s; endereço 7,6 s: troca de cena depois do gancho, quando o contexto começa.
- Assobio 165–167 s (-12/-10%) e Monitor 87 s, Voz 83–86 s: CTA/final (esperado, mas o Assobio perde 22% no fim, sinal de CTA longo).

## 4. Padrões
1. Todo vídeo perde 20–45% entre 5 e 9 s (7 de 7 curvas legíveis). É o ponto de decisão: cartão de título ou troca de cena.
2. Longos com corpo "plano" (Monitor, 35% estável) mostram que quem passa dos 40 s fica. Só o início precisa de conserto.
3. Contexto falado antes do primeiro mistério (vaga, anúncio, formulários) sempre foi seguido de queda.
4. Os Shorts com a premissa na 1ª frase e o perigo visível mantêm 54–67% de % vista. O pior (31%) abre com regras abstratas.
5. Final: CTA/créditos custam 6–12 pts no último segundo; pouco, mas cuidado em Shorts longos (Assobio, 167 s).

## 5. Calibração (dados/calibracao.csv)
- O CSV tem 5 linhas (Shorts de 04–08/12) e nenhuma retenção real preenchida: sem comparação direta ainda.
- Comparação indireta: estimativa dos 5 Shorts = 77–82% (média 79,4%); % vista real dos Shorts publicados = 31–67% (média 52%). A curadoria está OTIMISTA em cerca de 27 pontos percentuais.
- Longo: o Monitor/Voz/Vigia deram 12–37% (média 25,7%). O longo de 07/12 foi estimado em 43,3%: se repetir o padrão, o real deve ficar perto de 25–30%. Desconte ~15 pts da estimativa.
- Pendente: preencher `retencao_real_pct` e `duracao_media_real_s` para cada id; só então o desvio vira número firme.
- Obs.: a curadoria acertou onde cairia (cenas 5–6 sem ameaça) mas não o quanto. Use as quedas apontadas, não o número.

## 6. Regras para o próximo roteiro (longos primeiro)
1. Sem cartão de título nos primeiros 30 s. Se precisar, ponha título só como sobreposição pequena sobre a ação, ou depois do primeiro mistério.
2. A ameaça aparece em tela nos primeiros 2 s (vulto, rosto, objeto errado). Gancho concreto, não regra abstrata.
3. O primeiro mistério chega antes de 30 s. Contexto (emprego, vaga, formulários) só em frases curtas misturadas com imagem de perigo, nunca como bloco de abertura.
4. Nenhuma fala sem imagem nova por mais de 8 s; no cap. 1 mude de cena ou enquadre a cada 6–8 s.
5. Nos longos, uma virada ou novo mistério a cada 60–90 s (use o corpo plano do Monitor como base e suba).
6. CTA de ≤ 4 s no fim, junto com a última imagem de tensão. Preencha `calibracao.csv` com a retenção real a cada ciclo.
