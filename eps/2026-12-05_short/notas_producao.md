# Notas de produção — "Seu motorista chegou" (Short, 2026-12-05)

## Arquivos
- `cast.py`: Larissa, motorista (boné "LEVA J" descascado, pele cinza-esverdeada, manchas, olheiras), Seu Valdir, dois figurantes da festa.
- `cenas.py`: 3 cenários 2.5D desenhados em código (`carro`, `banco`, `calcada`) + PNGs de apoio (carro preto e Mobi de lado, fundos de inserto). Tirei a "revista" flutuante do bolsão do banco da frente.
- `visual.py`: VISUAL das cenas 0 a 7 (mesmas chaves do falas.py), desenhos novos (faixas de poste nos vidros, retrovisor com rosto, celular na mão, janela da porta, insertos opacos, pisca-alerta, saída do Mobi/lanternas, TUM TUM). Sem cartão de título (gancho abre direto).
- `rig.py`: o boné `bone_app` visto de costas agora cobre a nuca com cabelo (antes a pele aparecia como um "sorriso" atrás da cabeça).
- Não mexi em `motor.py`, `falas.py`, `sons.py`.

## Ajustes da curadoria
- Cena 3: duas falas (Valdir e Larissa), sem "não saiu carro nenhum" (feito no falas.py).
- Cena 4: só "Eu olho pela janela." + 2 s de silêncio de narração; a revelação é imagem: faixas do vidro desaceleram até parar (`vel` com deixa `pause`), a festa e o Valdir aparecem nítidos no vidro, dolly lento pra janela; só depois "A gente nunca saiu."

## Conferência (quadros em build/frames/ e quadros extras em tempos escolhidos)
- `python ep.py --plan`: sem ATENÇÃO (duração 48,2 s, 8 cenas). Obs.: nesta máquina o edge-tts só conectou com o CA do proxy (`certifi.where` apontado para /root/.ccr/ca-bundle.crt num script fora do projeto); as vozes ficaram em cache.
- `python cenas.py && python ep.py --frames`: rodou limpo; olhei os 16 quadros oficiais mais ~35 quadros extras (início, meio e fim de cada cena e de cada inserto).
- Objetos presos na mão: celular com notificação preso na mão da Larissa (cena 0, mapa na 1, cancelada na 5); celular na orelha preso na mão (Larissa, cena 3; Valdir, pip e janela). Volante com as duas mãos do motorista.
- Braço não passa da cabeça: nenhum pose com braço acima da cabeça; a mão que bate no vidro (cena 5) fica na altura do peito, e o braço do motorista na cena 6 fica no volante/encosto.
- Personagens no chão: Valdir com pés na calçada (janela, pip e contraplano), figurantes no passeio; Larissa sentada no assento (pernas cortadas pelo banco), motorista sentado atrás do encosto.
- Ameaça de corpo inteiro já na cena: o motorista está sentado de costas desde o quadro 1 (corpo inteiro no banco da frente, rosto só no retrovisor, olhos fixos, sem piscar); na cena 6 vira e mostra o rosto inteiro.
- Legenda (y ≈ 1480): conferi em todos os quadros: cai no peito da Larissa (cenas 2, 3, 5), no torso do Valdir (5), abaixo do retrovisor (1), sobre a tela do celular, nunca sobre rosto. Corrigi a cena 1 (mapa): o cartão com a foto do Seu Valdir ficava sob a legenda, subi o celular.
- Nenhuma cena antes do susto mostra onde a coisa está: a janela da festa só aparece na cena 4 (depois da pausa); na cena 3 a janelinha (pip) mostra o lugar sem o carro preto, e a cena 4 revela que era o mesmo lugar.
- Acabamento (regra 46): rua molhada com gotas no vidro, sódio laranja, painel verde-azulado, neon rosa/roxo da festa, LED vermelho, luar, árvores em camadas azuladas, poças refletindo, pichação/cartazes, grão, grade de cor; faixas de luz e lâmpadas em movimento nos vidros, terço balançando, pisca-alerta, câmera sempre em movimento (dolly + câmera na mão), `vivo=True` nos bonecos.
- 03:17 pequeno no canto por 1 s (cena 0). Chamada final: "VOCÊ CONFERE A PLACA?" aparece na palavra "placa", acima da legenda; sem texto sobre rosto.

## Limitações / pontos de atenção
- O motor 2.5D só aceita um cenário por cena: os planos fechados (celular, retrovisor, pino da trava, calçada de fora, celular no banco) são insertos opacos em `visual.py` (câmera corta pro centro do plano).
- Cena 3: o motorista "ouvindo no retrovisor" não aparece (o cenário `banco` não tem retrovisor); o clima fica pelo pip e pelo rosto da Larissa.
- Pino da trava (cena 2) é um close simples (pino vermelho desce + CLAC duplo); a perspectiva das 4 portas é sugerida por 3 pinos menores.
- Os bonecos têm olhos e boca de desenho simples; o rosto do motorista no retrovisor é desenhado à parte, mais detalhado.
- Não renderizei o vídeo final e não fiz commit.
