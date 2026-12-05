# Retenção, 2026-12-05 (atualização do briefing de 2026-12-04)

Os dados são os mesmos de ontem: as 6 curvas em `dados/canal/retencao/` e o `RESUMO_CANAL.md` são de 04/12, e `calibracao.csv` ainda só tem o cabeçalho. Não há curva nova. Os números abaixo repetem os de ontem (`dados/briefing/2026-12-04/retencao.md`, com a tabela completa de quedas). O que mudou é o foco nos longos e a checagem do roteiro novo.
Aviso de amostra: os longos têm 16 e 19 views. Cada degrau da curva vale uma pessoa (7 a 14 pontos percentuais), então são só indícios.

## 1. Longos: % vista x meta de 36% (peso maior)
| Longo | Dur. | Views | % vista | Falta p/ 36% | Retido em 5% | Onde sai |
|---|---|---|---|---|---|---|
| Monitor (4vadZ, 01/12) | 362 s | 19 | 36% (META: 38% nas válidas) | 0 pt | 50% | 43 pts em 7,2 s (cartão de título); 14 pts em 25 s e 14 pts em 51 s (Cap. 1) |
| Vigia/"chamar pelo nome" (7ECk4, 30/11) | 431 s | 16 | 12% | 24 pts | 20% | 30 pts em 8,6 s (cartão); 10 a 20 pts a cada 4 s de 13 a 26 s (narração da vaga) |
- Média da META: 24,8%. Faltam 11,2 pts. O Monitor já bate 36% mesmo perdendo 57% do público em 7 s, porque quem passa do cartão fica (36% retido em 50% e 21% no fim). O Vigia, que perdeu 80% em 21 s, ficou em 12%. Quase toda a diferença está nos primeiros 30 s.
- Primeiros 30 s: Monitor 100% > 43% (em 2%) > 50% (em 5%) > 21% (em 10%). Vigia 100% > 20% em 5% (21 s). Em 8 s os dois já perderam 57% e 70%. Os Shorts, na mesma janela, retêm 90 a 94% em 5%.
- Ouvir "cartão de título" como causa principal tem apoio nos dois longos: a maior queda de cada um cai de 7 a 9 s, na hora do cartão. A amostra é pequena, mas a regra custa pouco.

## 2. Gancho (retido em 5%)
Monitor Short 126% (rewatch) | Varginha 94% | Assobiador 90% | Escolas 90% | Monitor longo 50% | Vigia 20%.
- Segurou mais: o fato estranho e concreto com imagem forte ("R$ 200 por hora pra olhar uma mulher numa tela"; monitor aceso, mulher dormindo). O Monitor Short também lidera em 50% (61%) e no fim (33%).
- Pior: regra abstrata com folha parada na mesa (Vigia). Nos longos, a mesma história perde público a mais por causa do cartão.
- Primeiros 3 s: os Shorts ficam em 104 a 128%, sem perda. A perda começa em 5 a 9 s, quando o gancho acaba.

## 3. Padrões
- A maior queda de todo vídeo fica em 6 a 9 s, logo após o gancho, no cartão de título ou na entrada do contexto.
- Depois dele vem narração longa de contexto, com quedas de 5 a 20 pts a cada 1 a 4 s, sem mistério novo.
- CTA final derruba 6 a 14 pts, só no fim. Não é o problema.
- Shorts de 134 a 167 s terminam com 12 a 19%; o de 88 s termina com 33%.

## 4. Calibração
Sem linhas em `dados/calibracao.csv`: não dá para dizer se a curadoria é otimista ou pessimista, nem por quantos pontos. Ação: preencher `nota_media` e `retencao_estimada_pct` de cada episódio publicado, junto da retenção real (Monitor longo 36%, Vigia 12%, Monitor Short 33% no fim).

## 5. Roteiro novo conferido (`eps/2026-12-05_longo/roteiro.md`, Chupa-Cabra, 9:25)
- Bom: sem cartão de título (só rótulo de capítulo sobre a cena), gancho de 0 a 7 s com a silhueta no parapeito e o arranhão, mistério novo a cada cena (trinco girando, marca de testa, cana contra o vento).
- Risco: o gancho dura 7 s e a Cena 1 tem ~57 s; os cortes de 2 a 3 s ajudam, mas confira no `--plan` que nenhuma fala passa de 8 s sem imagem nova. Os capítulos 2 a 5 começam a 2:04, 3:59, 5:36 e 7:02: cada um precisa abrir com perigo na tela, não com contexto.

## Regras para o próximo roteiro
1. Perigo ou objeto estranho na tela em 2 s, com uma frase concreta. Nada de regra abstrata nem folha parada.
2. Longos: sem cartão de título antes de 30 s. Título só como sobreposição curta (rótulo de capítulo) sobre a cena.
3. Entre 5 e 30 s, o primeiro mistério já aparece. Contexto falado: no máximo 2 frases antes dele.
4. Nenhuma fala acima de 8 s sem imagem, pista ou som novo. Nos longos, novo mistério a cada 60 a 90 s e cada capítulo abre com perigo.
5. Shorts: mire em 60 a 90 s e corte a história se ela for mais longa.
6. CTA ≤ 4 s e gravar a calibração (nota da curadoria x retenção real) em `dados/calibracao.csv` a cada episódio.
