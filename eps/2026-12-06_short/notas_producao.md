# Notas de produção: "O porteiro avisou: sua mãe subiu" (Short, 2026-12-06)

## Arquivos
- `cast.py`: Bia (coque, moletom, meia), Seu Edvaldo (porteiro de bigode e óculos), a "mãe" (cabelo comprido, camisola lilás, pele cinza-esverdeada com manchas, olheiras).
- `cenas.py`: `cozinha` (parede do interfone, micro-ondas na prateleira, janela com luar e árvores em camadas, geladeira, vão do corredor com a porta do quarto da mãe lá no fundo), `corredor` (visto da cozinha, porta do quarto no fim, aparador com abajur e porta-retrato em primeiro plano desfocado, quadro de família com a mãe de camisola lilás, espelho, passadeira), `portaria_pip` + camada `portaria_balcao` (janelinha da ligação: monitor com 4 câmeras, painel de chaves, copo de café, rádio).
- `visual.py`: VISUAL das cenas 0 a 6 (mesmas chaves do falas.py). Desenhos novos: `micro` (display 22:47 com os dois pontos piscando), `led` (vermelho piscando; verde fixo na deixa "falou"), `fone_pend` (fone branco no fio, balanço amortecido), `fresta` (luz fria embaixo da porta, apaga e volta), `ins_zap` (close do WhatsApp com polegar apertando o play e as ondas correndo), `porta` (fundo aceso + folha que gira, luz que pulsa em cada pedaço da voz, sombra das duas pernas na faixa), `mae` (rig com camisola; máscara de visibilidade por deixa), `zap_chao` (celular caído).
- `rig.py` (cópia local, com os acessórios do ep. anterior): acrescentei `camisola=<cor>` (camisola longa até os tornozelos) e as poses `inclinada` (braços caídos, cabeça inclinada) e `fone_costas` (fone na orelha visto de costas, o antebraço aparece). Não mexi em `motor.py`, `falas.py`, `sons.py`.

## Ajuste da curadoria (cena 5 e revelação)
- Cena 5: nada de mulher inteira nem de boca mexendo. A porta abre devagar; na faixa de luz só aparecem os pés descalços e a barra da camisola (o rig é desenhado com máscara: só os 20% de baixo; o resto fica no escuro). A "voz fatiada" vira luz que pulsa na faixa a cada pedaço ("Filha", "Não", "abre", "pra", "ninguém") e um passo pra frente no "ninguém".
- Cena 6: celular caído com "Mãe está digitando..."; só os pés e a barra da camisola a poucos centímetros dele (câmera baixa). A revelação completa (pele cinza-esverdeada, olheiras, cabeça inclinada, olhos fixos sem piscar, sorriso) entra num corte seco em `end-1.25`, junto do áudio novo "0:09 / 22:49" na tela do celular (clarão + bolha com pop). O cartão "VOCÊ ATENDE?" fica em cima (cta_y=150, cta_x=0.4), acima do rosto.
- Divergência do roteiro: a queda do celular acontece no começo da cena 6 (corte na ação), não no fim da 5; na 5 a Bia está de costas e imóvel.

## Conferência (python ep.py --plan; python cenas.py && python ep.py --frames; mais ~50 quadros extras em tempos escolhidos, contact sheets)
- `--plan`: sem ATENÇÃO (60,8 s, 7 cenas).
- Objetos presos na mão: fone do interfone na orelha da Bia (cenas 0 e 1, pose `fone_costas`, antebraço visível de costas); celular na orelha (cena 1 depois do fone, cena 2 frontal) e na mão (cena 4); celular do inserto na mão com polegar e quatro dedos; Edvaldo com celular na orelha (pip). O fone pendurado está preso ao fio da base do interfone.
- Braço não passa da cabeça: a mão do fone fica na altura da orelha (pose `fone_costas` termina em ~0,86 h, a cabeça vai a ~0,99 h); nenhum braço levantado acima da cabeça.
- Personagens no chão: Bia com meia no piso (cenas 0 a 4), gigante em primeiro plano na cena 5 com os pés fora do quadro mas o corpo apoiado no chão; Edvaldo atrás do balcão (quadril escondido); a mãe com os pés na faixa de luz (cena 5) e no chão do corredor (cena 6).
- Ameaça de corpo inteiro já na cena: a porta do quarto da mãe com a fresta de luz fria está no quadro 1 (e em todas as cenas da cozinha); na cena 4 a porta abre e aparecem as sombras das duas pernas; na 5, pés e camisola; revelação no fim da 6.
- Legenda (y ≈ 1480): caiu sempre no tronco/quadril da Bia, no celular, na barra da camisola ou no chão; nunca sobre rosto. No longo 16:9 não há (formato Short). Na revelação a legenda já acabou; o rosto da mulher fica abaixo do cartão da chamada.
- Nenhuma cena antes do susto mostra onde a coisa está: o interfone fica em primeiro plano nas cenas 0 a 3 e a "voz de dentro" só aparece na cena 3 (luz verde); a mulher só aparece inteira em `end-1.25` da cena 6.
- Acabamento (regra 46): cozinha com luar azul, display verde, LED vermelho/verde, luz fria da fresta, LED quente embaixo do armário, janela com 3 camadas de árvores com neblina e lua; corredor com abajur quente, luz fria da porta, passadeira bordô, espelho e quadros; textura/variação de cor/sujeira em tudo, grade de cor, bloom, vinheta e grão; câmera sempre em movimento (dolly + câmera na mão), `vivo=True` nos bonecos, piscar, respirar, fone balançando, LED piscando, dois pontos do relógio, ondas do áudio, luz pulsando.

## Pontos de atenção
- O cartão final usa o texto padrão do motor ("CURTE E COMENTA" + "e segue o @CasoAssombrados") com "VOCÊ / ATENDE?" no lugar da pergunta; o roteiro pedia amarelo/vermelho, mas o `motor.py` não mexe.
- A marca d'água do motor encosta no "ATENDE?" (ela fica fixa em cima à direita); o texto está deslocado pra esquerda (cta_x=0.4) pra não cobri-la.
- O motor 2.5D só aceita um cenário por cena: o close do WhatsApp é inserto opaco (`ins_zap`) por cima do plano.
- Não renderizei o vídeo final e não fiz commit.
