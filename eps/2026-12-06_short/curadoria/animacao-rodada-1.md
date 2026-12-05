VEREDITO: APROVADO
NOTA GERAL: 8.0
RESUMO: A mulher agora aparece de corpo inteiro no fim da cena 6 (camisola lilás, pele cinza-esverdeada, olheiras, olhos fixos), com o rosto em y ≈ 680-1000, bem acima de CAP_Y ≈ 1480, e a cena 5 segue só com pés (correto). Sem ATENÇÃO no --plan e sem erro de coerência imagem x história; restam o "plim" 0,5 s atrasado em relação à revelação e um quadro de glitch.

CONFERÊNCIA DO FINAL (cena 6, 51,3 s a 60,8 s; a cena dura 9,5 s)
- 7,5 a 8,2 s: celular caído e só pés/barra da camisola (ok, mantém a surpresa).
- Quadro 247 (8,23 s): glitch de 1 quadro, a camisola cresce com as mãos e sem cabeça, câmera ainda baixa (ver correção 2).
- 8,3 a ~8,8 s: corte seco, mulher de corpo inteiro e de pé no corredor (porta aberta atrás, sombra de contato, pés no chão, abajur e quadro de família ao redor). Rosto em y ≈ 680-1000; cartão "VOCÊ ATENDE?" termina em y ≈ 600; legenda já acabou (nada sobre o rosto). Celular com 2 áudios (22:49) no chão, em escala coerente com a perna (corrigido de 0,5 para 0,3).
- 9,0 s: escurecendo (fade). 9,2 s em diante: preto. A mulher fica 100% legível por cerca de 0,6 s e visível mais escura por ~0,9 s.
- Áudio: "plim" em end-0,75 (≈ 60,05 s); o corte visual e o balão novo em end-1,25 (≈ 59,55 s). Ou seja, o som chega 0,5 s depois da imagem.

CENAS
- cena 0 · nota 8.0 · OK (cozinha noturna, 22:47 bate com a fala, fone preso na orelha, LED piscando)
- cena 1 · nota 8.0 · OK (inserto do WhatsApp com polegar, ondas; horários 22:31/22:32/22:46 coerentes com "faz um minuto")
- cena 2 · nota 8.0 · OK (pip do Edvaldo, fone pendurado depois que ela baixa, coerente com a fala)
- cena 3 · nota 8.0 · OK (luz verde do interfone na deixa "falou de onde")
- cena 4 · nota 8.0 · OK (luz embaixo da porta, sombra das pernas na abertura, câmera em movimento)
- cena 5 · nota 7.5 · OK (só pés e barra da camisola, voz virando luz; mão da Bia em primeiro plano vazia, aceito)
- cena 6 · nota 8.0 · OK com ajustes (corpo inteiro presente, rosto acima de 1480; sincronia do som e 1 quadro de glitch)

Texto na tela e legenda: conferi telas de celular ("Mãe", "digitando...", "Saindo do trabalho agora, filha.", "Tá bom, mãe! Beijo.", "Mensagem"), micro-ondas 22:47, rótulo "Seu Edvaldo", cartão "VOCÊ ATENDE? / CURTE E COMENTA / e segue o @CasoAssombrados" e legendas: sem erro de concordância, acento ou pontuação. Coerência: noite em todas as cenas, porta fechada, entreaberta e aberta na ordem, fone, celular e horários coerentes com a narração, escala corpo x porta x celular plausível. Nenhum erro de coerência.

POLIMENTO (não bloqueia, mas vale fazer; da mais importante para a menos)
1. cena 6, sons.py linha 31: "plim@end-0.75" chega 0,5 s depois da revelação (end-1.25). Trocar para "plim@end-1.25" (e ajustar MUSICA_CORTE para ("end-1.4","end"), que já cobre). O pedido era revelação junto do áudio de 0:09.
2. cena 6, quadro 247 (≈ 8,23 s), visual.py linha 600-603: a mulher entra com `vis end-1.25` um quadro antes de a câmera trocar (SEQ `end-1.26`), mostrando 1 quadro de camisola gigante sem cabeça. Fazer a `vis` e a troca de câmera começarem no mesmo instante (por exemplo, `vis` em "end-1.24" ou a SEQ em "end-1.25").
3. cena 6, fade final: a imagem fica preta de ~9,2 s a 9,5 s, então a mulher só dura ~0,9 s em tela. Atrasar o início do fade em ~0,3 s para ela ficar mais tempo visível (sem passar do fim).
4. cena 6, pose: a cabeça está reta (só as sobrancelhas inclinam) e o olhar vai para baixo à esquerda. O pedido era "cabeça inclinada, olhos fixos": inclinar a cabeça (rig.py pose `inclinada`, ~8-10 graus) e mirar a pupila na câmera.
5. cena 6, coerência leve: a Bia (em primeiro plano na 5) não aparece na 6; se couber, deixar um pedaço dela (ombro/mão) no canto, ou manter como POV dela. Não é erro.

LIMITAÇÕES ACEITÁVEIS (notas_producao.md)
- Marca d'água do motor encostando no "ATENDE?" (deslocado com cta_x=0.4).
- Um cenário por cena no motor 2.5D (close do WhatsApp como inserto).
- Mão enorme e vazia da Bia na cena 5 (primeiro plano).
- Cartão final padrão do motor (CURTE E COMENTA).

Observação de método: abri todas as folhas de curadoria (cena_00 a cena_06) e os quadros avulsos da cena 6 (7,5; 8,0; 8,25; 8,5; 9,0; 9,4 s e os quadros 245-250); não reabri um a um os s0N_30/80 porque as folhas cobrem os mesmos trechos.
