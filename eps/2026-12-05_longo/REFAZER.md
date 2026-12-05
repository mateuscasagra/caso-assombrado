# REFAZER (2ª reprovação do dono, 05/12/2026 à noite)

A versão da tarde (narração ElevenLabs, `eA1j688PHik`) foi reprovada de novo: "o vídeo está muito longe de estar bom no quesito animação". Antes dela, `EG9NW4ajvIQ` também foi reprovada. O dono apaga os dois do Studio; a versão nova sobe como vídeo novo.

**Manter:** `roteiro.md`, a curadoria do roteiro, a narração em ElevenLabs (`voz_cache/`), capas e títulos (confira se a capa não mostra nenhum dos erros abaixo).

**Corrigir (tempos do vídeo da tarde; ache a cena pelo `python ep.py --plan`). Todos são graves (regra 49 do guia):**
1. **00:47 (cena 1):** a criatura na janela aparece com a cortina e o caixilho **atrás** dela, parecendo que já está dentro do quarto. Ela está do lado de **fora**: atrás do vidro, da cortina e da moldura (mais escura, recortada pela moldura e pelo reflexo do vidro).
2. **03:04:** a criatura fica invisível e **aparece do nada quando o narrador fala**. Ela tem de estar na cena **desde o primeiro quadro** (escondida na sombra, parcialmente visível) e só se revelar por luz, câmera ou movimento dela.
3. **03:29 (fuga):** a criatura vai **aparecendo da esquerda para a direita**, como um recorte ("horrível"). O corpo entra **inteiro** em cena, pulando a cerca ou correndo atrás dele.
4. **05:43:** a criatura no telhado aparece **muito grande, ao lado** do avô e do neto, sem dar a sensação de que está no telhado. Ela fica **no alto**, acima deles, menor pela distância, com o telhado entre eles; enquadramento de baixo para cima.
5. **08:12:** em vez de **efeito sonoro de arranhado**, a narração fala "tec tec tec", e a voz leu "tecnologia, tecnologia, tecnologia". **Narrador:** tire toda onomatopeia de `falas.py` (o "Tec. / Tec. / Tec." e o "um tec-tec"), narrando o som em palavras ou com silêncio; regrave só essas falas no ElevenLabs. **Sonoplasta:** ponha arranhado/unhas no assoalho em `sons.py` nas deixas certas (≥ 6,5 dB abaixo da voz).
6. **08:59 (cena 17):** a criatura "do outro lado do sofá" aparece **ao lado** do avô e do neto e **só com cabeça e braços** ("a cena mais feia do vídeo"). Ela fica **atrás** do sofá (o sofá a cobre em parte), mais longe que eles, de **corpo inteiro** e bem desenhada (pele, espinhos, olhos, mãos compridas sobre o encosto).

**Além desses 6:** a cena 1 tem 62 s quase no mesmo plano. Quebre em planos (nenhuma fala de mais de 8 s sem imagem nova). Revise o vídeo inteiro procurando os mesmos tipos de erro: o dono anotou estes, mas há outros do mesmo tipo.

**Processo:** depois do animador (e do narrador e do sonoplasta para o item 5), o vídeo passa pelo **painel de 3 curadores da animação** (`ORQUESTRADOR.md` 2.3, passo 4). Mediana abaixo de 7 não vai para o YouTube. Só depois `pronto_render`.
