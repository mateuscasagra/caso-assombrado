VEREDITO: REFAZER
NOTA GERAL: 6.4
RESUMO: Cenários em camadas, luz que progride (tarde, azul, lua) e cortes bem dosados; a base está boa. Mas o close dos pés da Dani (cena 5) tem artefato visual e some em 0,6 s, o Curupira tem a mão solta e os pés viram uma "pose de sapo" que não lê como "virados pra trás" (cenas 4 e 6), e a pegada dela não é legível, então a virada final não chega ao espectador.

`--plan`: sem ATENÇÃO (52,8 s, 7 cenas). Quadros e folhas gerados e conferidos (s00 a s06, folhas cena_00 a cena_06, mais quadros extras da cena 2 e da cena 5 em tempo real da voz). Textos na tela revisados: legenda, "VOCÊ SEGUE?", "CURTE E COMENTA", "e segue o @CasoAssombrados" e "@CasoAssombrados" estão em português correto, sem erro.

CENAS (uma linha por cena):
- cena 0 · nota 7.0 · OK com ressalva: fim de tarde bonito (sol entre troncos, bloom, neblina, trilha em perspectiva). Dani agachada de costas está inclinada, quase caindo, e a pegada grande vira uma mancha escura sem dedos legíveis.
- cena 1 · nota 7.5 · OK: açude com balde, vara, varal, um chinelo e barbante vermelho no tronco; ela levanta e corre. Rosto da Dani aparece e só depois ela vira de costas (coerente com "sumiu").
- cena 2 · nota 6.8 · vovó sem laranja na mão, braço apontando pro lado (não pra câmera) e pose quase parada por ~5 s; laranjas ficam no móvel aos pés dela. O escurecer da mata (anoitece) funciona.
- cena 3 · nota 7.3 · OK: noite azul, vaga-lumes, vulto pequeno entre os troncos, câmera se aproximando. O vulto aparece só no lado direito; falta variar esquerda/direita/atrás.
- cena 4 · nota 6.3 · Curupira de corpo inteiro e presente desde o início (bom), mas mão direita solta (bolinha sem antebraço), pés abertos em "V" que parecem agachamento, não pés virados pra trás.
- cena 5 · nota 5.2 · close do Curupira bom; mas a Dani "scared" aparece com olhos sonolentos, sem olhar o chão; as pegadas dela viradas ficam escuras na borda inferior e o close dos pés tem artefato (ver correção 1).
- cena 6 · nota 6.6 · composição boa, cartão no topo sem cobrir rosto, legenda no peito. Mesmos problemas do Curupira (mão solta, pés duplicados: um pé laranja de lado e uma sombra de sapato escura embaixo).

CORREÇÕES PARA O ANIMADOR (bloqueantes primeiro):

BLOQUEANTES
1. cena 5, quadro real em 90% (6,7 a 7,3 s, `d_pes_dani` em visual.py, ator `pes_dani`): o close dos pés tem uma faixa retangular de capim desfocado cortando o tênis na horizontal (y ≈ 1165 a 1375); o tênis esquerdo fica meio lavado/transparente, o direito é cortado e sobra um contorno-fantasma em x ≈ 850. Os tênis aparecem de cima, sem perna, só com meia branca retangular (parecem objetos soltos), não "sujos de barro" como no resto da Dani (ela usa sapatilha cinza). E dura só 0,6 s: não se entende "calcanhar pra saída". → Desenhe o close no chão sem foco por cima (desligue `foco` no trecho 6,71 a 7,31 ou ponha o capim desfocado atrás do ator), prenda perna/canela ao tênis (a mesma bermuda/pele da Dani), mostre as pegadas viradas logo atrás/embaixo dos pés (dedos pra fora) no mesmo quadro, estenda a duração para ≥ 1,5 s (ajuste `de`/`some` e os cam25 6,71/7,3) e use o mesmo tênis da Dani nas outras cenas.
2. cena 5, quadros s05_85 e q5_97 (7,3 s em diante, `DANI_(... mood="terrified")` e o trecho `scared`/`olhar="baixo"`): a Dani aparece de frente com pálpebras caídas (cara de sono) olhando pra câmera, e o chão (a revelação) fica escuro e coberto por capim desfocado na base do quadro (y ≈ 1700 a 1900). A virada do episódio (as pegadas dela estão viradas) não é entendida. → Use olhos arregalados e olhar pra baixo de verdade em `scared`; clareie e deixe nítida a trilha de pegadas dela (`clareira_p_frente`: tire o desfoque da frente nessa parte e aumente o contraste das marcas), de modo que dê pra ver, no mesmo quadro, o calcanhar pra frente e os dedos pra trás.
3. cenas 4 e 6, `CURU(...)` / `d_curupira`: a mão direita do Curupira é uma bolinha desligada do braço (em s04_80, ponto (895,1185) abaixo do fim do antebraço; em s06_30, (1000,1300)). É parte do corpo flutuando. → Ligue o antebraço à mão (IK/comprimento do braço) ou ponha a mão ao longo do corpo.
4. cenas 4 e 6, pés do Curupira: os dois pés saem abertos pro lado em "V" (dedos pra cima e pra fora), o que lê como pessoa agachada ou pulando, não como "calcanhar na frente, dedos pra trás". Em s06_30 ainda há um segundo pé escuro embaixo da perna direita (x ≈ 905, y ≈ 1490), duplicado. A promessa do roteiro (pés virados, "bem visíveis") não chega ao espectador. → Redesenhe os pés: dois pés no chão, lado a lado, com o dedão apontando pra trás da perna (vista com calcanhar à frente) e sombra de contato; remova o pé duplicado; deixe as pegadas dele embaixo também virando pra trás.

IMPORTANTES
5. cena 0, quadro s00_30: a pegada do gancho é uma mancha escura sem dedos legíveis (formato de ratinho), no meio da trilha, e a Dani está tombada de lado, com bermuda e sapatilha deformadas. É o quadro dos 2 primeiros segundos. → Faça a pegada grande com cinco dedos redondos nítidos, poça com reflexo laranja e a Dani agachada com o tronco reto (`agacha_toca` com os pés no chão).
6. cena 2, quadros s02_30/s02_50: a vovó fica em pé atrás de um móvel, parada, com as laranjas aos pés, sem descascar. A TELA do roteiro pede "descascando laranja, apontando o dedo pra câmera". → Ponha uma laranja presa na mão dela (e a faca/casca), o outro braço apontando pra câmera (não pro lado), com leve balanço de corpo para não ficar estática ~5 s. Se não der, a limitação abaixo é aceita.
7. cena 3: o vulto de criança só cruza o lado direito do quadro (x ≈ 830 a 1175), mas a narração diz esquerda, direita, atrás. Dani olha sempre pra frente. → Em `vultos`, alterne lados (esquerda em "Da esquerda", direita em "Depois da direita", atrás/centro-fundo em "trás") e alterne o `looks` pra bater.

POLIMENTO OPCIONAL
8. cena 4: Caio balança as pernas? Hoje as pernas ficam retas e curtas; dê um balanço leve e os pés descalços visíveis.
9. cena 6: o roteiro pede o Caio de mãos dadas com o Curupira; hoje ele só encosta a mão no quadril dele. Alinhe as mãos.
10. Cartão final: o roteiro pedia amarelo/vermelho e "SIGA @CasoAssombrados"; o motor entrega branco/vermelho. Aceitável.

COERÊNCIA ENTRE IMAGEM E HISTÓRIA (seção do agente)
- Estado da cena: parado/andando, dia/noite, tarde, azul, lua estão na ordem certa (cenas 0 a 2 laranja, escurece em "Eu segui", cenas 3 a 6 noite com lua). Sem erro.
- Aparência: Dani com a mesma camiseta azul, bermuda cinza e cabelo cacheado em todas as cenas; Caio de camiseta vermelha e descalço (um chinelo no açude). Sem erro.
- Escala: Curupira maior que o Caio e menor que a Dani, árvores maiores que as pessoas. Sem erro de escala.
- Objeto/mecanismo: erros apenas os da correção 1 (pés sem perna e fora do chão) e 3 (mão solta do Curupira).
- Ação falada: "me fez sinal pra chegar mais perto" aparece (dedo dobrando duas vezes). "Eu sabia o nome dele" não precisa de imagem; nenhuma cena escreve ou diz "Curupira", então a identificação depende do visual (cabelo de fogo, orelhas). Para isso funcionar, vale reforçar os pés virados (correção 4).
- Revelação do Curupira: ele está na cena desde o começo e emerge em "alguém", ok. Antes disso nenhuma pista (certo, regra de ordem).

LIMITAÇÕES ACEITÁVEIS (de notas_producao.md):
- Cartão de título ausente (Short, retenção).
- "VOCÊ" branco / "SEGUE?" vermelho em vez de amarelo, e texto "CURTE E COMENTA" padrão do motor.
- Flash da vovó em sépia/granulado e curto, com a vovó apenas "lembrada" (a não ser que o animador consiga a laranja na mão, correção 6).
