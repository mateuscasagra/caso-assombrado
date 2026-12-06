# Notas de produção (narrador)
- ElevenLabs (cota conferida: sobram 27.960 caracteres). Marina = Dara; rapaz (R) = Paulo Becker calmo (stability 0.8); tia (T) = Lax Whisper, uma frase sussurrada (ajuste da curadoria rodada 2, opcional; na edge-tts a fala sai sem [whispers]).
- Sem onomatopeia nas falas. Deixas para o sonoplasta: gota pingando na mão (cena 3), sapatos/água (cena 4), silêncio total + sopro de ar no chapéu (cena 5), três batidas molhadas e corte seco no fim (cena 6).
- Não aplicado (muda a estrutura): cortar "nenhuma voltou" (a contagem sustenta "Você é a sétima"); voz da tia atrás da porta na cena 6.

## Animação (animador, 06/12/2026)
- Cenários em código (cenas.py): festa25 (fogueira, varal de lâmpadas, barraca de canjica, cerca com os seis vestidos, bandeirinhas em primeiro plano), rio25 (lua, margem em 3 camadas, vitórias-régias, areia com os seis pares de sapatos), quarto25 (rede, relógio às 3:00, porta com fresta). Acabamento da regra 46: textura/variação de cor, luzes de várias cores, grade de cor, bloom, neblina, mata em camadas com luar, câmera sempre em movimento, fogueira/lâmpadas/água/casais animados.
- Conferido nas folhas (python ../../automacao/folhas_animacao.py), cena a cena:
  - Chapéu branco em todos os quadros até a cena 5; depois na mão da Marina (cena 5 final e cena 6); chapéu de palha da Marina só até a cena 5.
  - Revelação do Boto só na cena 5 (cabeça sem chapéu a partir de 1,3 s; perfil/focinho a partir de 6,5 s; corpo inteiro correndo, pulando e mergulhando; nadadeira rosa). Antes disso nenhuma cena mostra onde a coisa está.
  - A ameaça (rapaz) está na cena desde o primeiro quadro (gancho, cena 1 ao fundo, cena 2 ao fundo); o Boto de corpo inteiro entra inteiro (não é revelado em cortina).
  - Hora: festa com fogueira (cenas 0–3), rio sob a lua (4–5), 3h da manhã no quarto (6; relógio em 3:00). Água só aparece de leve: gota na mão, sapatos molhados, poça e fio d'água sob a porta.
  - Escala: pessoas ao fundo menores (d25 por profundidade do chão); sapato boiando pequeno e atrás do casal; objetos presos nas mãos (chapéu na mão da Marina, mão presa na dele).
  - Legenda em y≈1480 fica sobre corpo/pernas; nos closes os rostos ficam acima de y≈1300. No fim, o cartão "DEVOLVE / O CHAPÉU?" (cta_y=200) fica acima dos rostos (faces em y≳800).
- Texto na tela revisado: "CANJICA" (letreiro da barraca), "DEVOLVE / O CHAPÉU?", "CURTE E COMENTA", "e segue o @CasoAssombrados" (cartão do motor). Sem cartão de título (perigo em 2 s).
- Deixas "w:palavra" ajustadas às palavras de falas.py (python ep.py --plan sem ATENÇÃO do visual; só restam avisos do sons.py, do sonoplasta).
- Elementos novos no rig/chars deste episódio: chapéu branco de aba larga, lenço da tia, vestido xadrez, prop "chapeu" na mão, poses dan_r/dan_l/estende/recua/alcanca/aba/shh/puxa/puxa_tia.

## Animação, refação da rodada 1 (animador, 06/12/2026) — conferido nas folhas novas (build/curadoria_anim)
- Cena 0: o braço do rapaz (ombro-cotovelo-mão do rig) continua numa manga branca que engrossa até a mão aberta pra câmera (perspectiva forçada), sem caixa solta; ele anda devagar e balança, gota cai da mão.
- Cena 1: quatro planos: Marina e ele dançando; cerca com os SEIS vestidos (cerca movida no cenário para caber no quadro); casal saindo da luz da fogueira (ela de olhar parado); ele volta sozinho ajeitando a aba.
- Cena 3: a pista abre (as moças saem pros lados), plano próprio da mão (braço de terno + palma + gota), Marina em close, a mão dela entra na dele e ele fecha os dedos, tia segurada por duas moças ao fundo.
- Cena 4: seis planos (caminhada, chão mole, rosto, mão que aperta, dois com os sapatos atrás dele, plano limpo dos sapatos em "Enfileirados"); seis pares de sapatos de menina (Maria-Jane com tira e botão, molhados, com poça) em fila na areia ATRÁS dele, mais um sapato boiando.
- Cena 5: chapéu branco com copa, faixa e aba preso à mão, pingando, na mesma escala do dele; o busto do rapaz usa a mesma cabeça (círculo, boné de cabelo) até virar Boto em três etapas (pele rosada mosqueada, olhos migrando, focinho com dentes); buraco no alto sobre pele rosada respirando; corpo inteiro correndo (grito casado com o gritorosto do sons.py), pulo, mergulho (corpo cortado pela linha d'água), respingo e nadadeira rosa (splash do sons.py em 8,73 s).
- Cena 6: tia em cena desde o primeiro quadro, com o dedo nos lábios; luz fria sob a porta com a sombra no chão de um homem de aba larga; porta treme nas três batidas do knock3; cartão final em cta_y=960 (acima da legenda y=1480, abaixo dos rostos, que sobem no quadro).
- Textos revisados: "DEVOLVE / O CHAPÉU?", "CURTE E COMENTA", "e segue o @CasoAssombrados", "CANJICA".

## Animação, refação da rodada 2 (animador, 06/12/2026) — folhas e cache apagados e regerados; cada cena conferida nas folhas novas
- Cena 5: o rapaz do plano aberto ao busto é o mesmo (busto com a mesma luz do rio, cor da pele casa, sem granulado); o chapéu voa pra MÃO da Marina (pose nova mostra_chapeu, chapéu na altura do ombro); o buraco fica no ALTO da cabeça (coroa de pele rosada acima da testa, sopro saindo); a revelação vira Boto no busto; depois o rapaz (de costas) corre pra margem e o Boto de corpo inteiro (novo desenho: rosa mosqueado, focinho longo com dentes e cerdas, melão, peitoral, dorsal, cauda) salta num arco à direita da Marina (nunca sobre o rosto dela), grita no alto, mergulha de focinho e some atrás da linha d'água; nadadeira rosa e anéis.
- Cena 3: Marina de xadrez e chapéu de palha em cena desde o primeiro quadro; ele para na frente dela de mão estendida; a mão dela entra na dele no plano de mão; o close dele sem cobrir o rosto dela.
- Cena 4: fileira de sapatos recuada (atrás dos dois, parcialmente coberta pelo corpo deles); close das mãos no quadril, com os dois rostos visíveis.
- Cena 6: cartão no alto (cta_y=170), todos os rostos abaixo dele e a legenda (y~1480) sobre a rede; câmera em movimento; dedo da tia nos lábios (prop refeito); sombra na fresta com aba larga; chapéu claro na mão da Marina. A tia está em casa porque saiu da festa com ela (mantida).
- Cena 0: dois casais dançando de verdade (rapazes novos em cast.py) dos lados dele; mão em proporção (esc 0.5).
- Cena 2: planos mantidos (aba/olhos, rapaz virando ao fundo, tia com a mão no braço).
- Texto na tela revisado de novo: "DEVOLVE / O CHAPÉU?", "CURTE E COMENTA", "e segue o @CasoAssombrados", "CANJICA".
