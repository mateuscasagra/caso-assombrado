# Notas de produção: "As pegadas do meu irmão" (Short, Curupira)

Animação: `cast.py` (Dani, Caio, Vovó), `cenas.py` (5 cenários em camadas 2.5D, tudo em código), `visual.py` (7 cenas + desenhos próprios: `curupira`, `lembranca`, `anoitece`, `vagalumes`, `passaros`, `vultos`, `pes_dani`). Não mexi em `falas.py`, `sons.py`, `motor.py`.

## Conferido (python ep.py --plan, --frames e automacao/folhas_animacao.py)
- `--plan` sem ATENÇÃO (nenhuma deixa faltando).
- **Objetos presos na mão / braço não passa da cabeça:** a vovó aponta com o braço na horizontal (`point_r`), não levantado; a mão do Curupira pousa no topo da cabeça do Caio (IK até a cabeça dele); a mão da Dani estendida na cena 6 é na altura do ombro.
- **Personagens no chão:** a Dani agachada (cena 0) usa `lift` negativo para os pés tocarem a terra; o Caio senta no tronco caído (o tronco foi redesenhado mais curto para não esconder os pés do Curupira); escala e profundidade de todo mundo seguem `esc(y)`/`prof(y)` (perspectiva do chão); Curupira (900) < Dani (1000) e > Caio (640).
- **Ameaça de corpo inteiro:** na cena 4 o Curupira já está lá desde o primeiro quadro, na penumbra (invisível), e só emerge entre "em pé" e "alguém"; o corpo inteiro (com os dois pés virados pra trás, calcanhar na frente, dedos pra cima e pra fora, mais as pegadas dele sob os pés) fica à direita do Caio, fora do tronco. Antes da revelação (cenas 0 a 3) nada mostra onde ele está: só o vulto baixo de criança (cena 3), que é a voz imitando o Caio.
- **Legenda (y ≈ 1480):** nunca cobre rosto. Cena 5: a legenda cai no peito do Curupira (rosto acima); cena 6: nos corpos, abaixo dos rostos; o cartão "VOCÊ SEGUE?" fica no topo (y 300 a 780), acima da cabeça da Dani.
- **Coerência com a história (regra 48e):**
  - Hora e luz em ordem: fim de tarde laranja (cenas 0, 1, 2) -> a luz do próprio cenário passa a azul-escuro em ~1 s depois de "Eu segui" (`anoitece`) -> noite com lua (cenas 3 a 6).
  - Cena 0: a pegada grande de criança tem os dedos virados pra câmera; a trilha entra na mata. A Dani agachada de costas, mão perto da lama.
  - Cena 1: ela está parada olhando o chinelo (só um, de lado) e só corre em "Eu corri"; vara de bambu caída, balde com lambaris, varal com peixes, barbante vermelho amarrado no tronco da boca da trilha (como o roteiro).
  - O Caio é sempre descalço (pé da cor da pele) e o chinelo azul fica no açude. O Curupira tem os dois pés virados pra trás em todos os quadros (cenas 4, 5 busto e 6).
  - As pegadas da Dani só aparecem viradas (dedos pra fora) nas cenas 5 e 6 (`clareira_p`); a cena 4 usa a clareira sem elas. No close dos pés, os tênis ficam com a ponta pra cima (pro lado do Curupira) e o calcanhar pra baixo (pra saída), enquanto a trilha atrás tem os dedos pra baixo.
  - Vovó só aparece na lembrança (flash quente, granulado, sépia). Sem "matar".
  - Escala: árvores de fundo bem maiores que as pessoas, Curupira maior que o Caio e menor que a Dani; longe = menor.
- **Acabamento (regra 46):** céu com nuvens e várias luzes (sol baixo, luar, vaga-lumes, brilho do cabelo do Curupira), neblina entre camadas de árvores, grade de cor + bloom + grão em todos os fundos, terra com folhas/galhos/capim/sombras compridas, copas fechando por cima, primeiro plano desfocado (capim, samambaia, tronco), câmera sempre em movimento (cam25 + mão), vaga-lumes, bando de pássaros, moitas que balançam, piscar/respirar nos bonecos, cabelo em chamas ondulando, dedo do Curupira dobrando duas vezes.

## Textos na tela (revisados)
Só aparecem: legenda da narração (vem do `falas.py`, sem alterar), cartão final "VOCÊ" / "SEGUE?", "CURTE E COMENTA" e "e segue o @CasoAssombrados" (padrão do motor), marca d'água "@CasoAssombrados". Português, concordância e acentos conferidos. Observação: o `cta_short` do motor desenha "VOCÊ" em branco e "SEGUE?" em vermelho (o roteiro pedia amarelo/vermelho e "SIGA @CasoAssombrados"); não mexi no motor.

## Pendências que não são minhas
- Cartão de título: este Short não tem (`TITULO` ficou definido, mas sem cena "titulo").
- A chamada "VOCÊ SEGUE?" entra em "você" (cena 6, ~3,3 s).

## Rodada 2 (correções da curadoria de animação)
- Cena 5: o close dos pés agora usa a própria Dani (perna, bermuda e tênis do rig, sem desenho separado) com a câmera descendo até os pés (~6,05 a 7,3 s = 1,3 s parado + movimento de entrada, sem faixa desfocada: foco 0 e capim do meio do chão removido em `clareira_p_frente`). Pegadas dela refeitas em `cenas.py`: menores, espaçadas, lama escura com borda de luar, dedos pra baixo, chegando até os pés.
- Cena 5: Dani de olhos arregalados com a pupila embaixo (patch `_face_pavor` em visual.py, só para scared/terrified + olhar baixo), recua um passo; no fim olha pra câmera (terrified).
- Curupira (cenas 4 e 6): antebraço desenhado (mão ligada ao braço); pés refeitos (lado a lado, paralelos, calcanhar redondo na frente, cinco dedos atrás, sombra de contato); pé/pegada duplicado removido, pegadas dele agora em trilha à frente dos pés, dedos pra trás.
- Cena 0: pegada do gancho com sola + cinco dedos redondos de borda clara; Dani com tronco reto (`agacha_toca` menos inclinada).
- Cena 2: laranja presa na mão esquerda da vovó (com casca pendurada), dedo indicador levantado pra câmera balançando, corpo com leve balanço.
- Cena 3: vultos alternam direita, esquerda, esquerda, direita e atrás/centro ao fundo; câmera e olhar da Dani acompanham os lados.
