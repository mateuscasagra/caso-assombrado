
## Narração (narrador)
- Motor ElevenLabs (cota ok: 20.824 sobrando). Narradora Dara; vó da cama e voz do quintal = Lucinda (V sussurro, Q doce/estável).
- Duração 68,9 s (meta 85-100 s não atingida; dentro de 60-150 s). Texto seguiu os AJUSTES DA CURADORIA (regra em uma linha; fresta sem patas; fecho com a pergunta).
- Cena 6: "Duda... abre." está só na voz Q; o sonoplasta deve dobrar com a voz V (eco atrasado) para o efeito de duas vozes juntas.
- Deixas para o sonoplasta: canto do galo (gancho, cena 2), passos na grama, tábua do assoalho, batidas de unha no vidro (cena 5), relógio 3:10 -> 3:11. Nada disso está na fala.
- visual.py/sons.py ainda trazem deixas do exemplo (w:surpresa, w:sua, w:corre, w:Se...): precisam ser reescritos para as palavras reais.

## Animação (animador)
- Cenários em código (cenas.py, `python cenas.py`): quintal25 (lua, serra, mata, galinheiro, muro de tijolo, capim, mangueira/bananeiras, vagalumes, caixilho com cortina e rádio-relógio 3:10 em d<1), quarto25 (duas camas com colcha respirando, mosquiteiro, criado-mudo com rádio-relógio, santo, chapéu de palha, janela com quintal, ventilador de teto), corredor25 (corredor escuro até a cozinha azul de luar, porta dos fundos com fresta de luz), fresta25 (lente de madeira com o quintal) e pe_cama25 (cama de perto).
- Desenhos próprios no visual.py: galo (canta, olha de frente), velha de costas (vira a cabeça sem nunca mostrar rosto), sombra/rosto no vidro (atrás do caixilho e da cortina, d25=1.3), relógio 3:10 -> 3:11, ventilador, mão do dedo levantado, fresta, pé de galo.
- Ajustes da curadoria: cena 4 sem patas na fresta (só a vó de costas, pés escondidos por capim e névoa, cabeça virando devagar); o pé de galo só aparece no último segundo, saindo do lençol da vó DA CAMA. Cena 2 usa a regra numa linha só (falas.py).
- Coerência (48e): portas e janelas fechadas o tempo todo; galo no muro em todos os planos do quintal/janela; vulto no quintal visível desde o primeiro quadro (cenas 0, 1, 2); a vó da cama dorme (olhos fechados) até a cena 5; hora 3:10 -> 3:11 só na cena 6; as duas vós usam o mesmo `VO`; vulto do quintal menor e distante (escala).
- Conferido nas folhas (folhas_animacao.py) e em quadros avulsos: legenda (y 1480) fora dos rostos (cena 7 com os rostos acima; cartão "QUAL É / A VÓ?" no alto, sem texto em rosto); cabeças inteiras; nada parado > 8 s (câmera sempre em movimento + respiração/piscar). Textos na tela: "3:10", "3:11", "QUAL É A VÓ?", "CURTE E COMENTA", "e segue o @CasoAssombrados" (revisados).
- Limitações conhecidas: a vó "deitada" é desenhada reclinada no travesseiro (cabeça inclinada, corpo sob a colcha), não rotacionada; os cortes secos (flash da mão, fresta, pé de galo) são camadas de plano inteiro.
