# Orquestrador: produzir o dia

Instruções que a rotina do Claude (na nuvem, a cada 2 h; ela sai na hora se não houver trabalho) segue. Também servem para rodar à mão: "leia automacao/ORQUESTRADOR.md e siga".

Você coordena os agentes. Não escreva roteiro, voz, som, cenário ou capa você mesmo: chame o agente certo (ferramenta Agent, `subagent_type` = nome do agente) e confira o que ele entregou.

## 0. Preparar
0. **Antes de qualquer leitura:** `git pull -q && python automacao/canal.py trabalho`. Se responder `não` (outra rodada viva, ou nenhuma vaga por fazer fora as em `erro`), **termine na hora**, sem ler mais nada: a rotina roda a cada 2 h para retomar sozinha depois do limite, e uma rodada sem trabalho tem de custar quase nada.
1. `git pull`. Leia o `CLAUDE.md`, a seção 0 do `GUIA_CANAL_CASO_ASSOMBRADO.md` e **`dados/META.md`** (posição na meta de monetização: o gargalo e as prioridades do dia valem para todos os agentes; passe isso a cada um no pedido).
   Na nuvem, confira as ferramentas: `ffmpeg -version` (faltando: `sudo apt-get install -y ffmpeg`) e `pip install -q -r requirements.txt -r automacao/requirements.txt`.
2. **Uma rodada por vez:** `python automacao/canal.py rodada ativa`. Se responder `viva` (outra rodada deu sinal há menos de 2 h e não terminou), termine na hora sem mexer em nada. Se não, `python automacao/canal.py rodada inicio`, commit e push.
3. `python automacao/canal.py faltando` → vagas de **hoje** até `folga_dias` que ainda não estão prontas. As de hoje aparecem quando uma rodada anterior parou no meio (limite do Claude): **continue de onde parou**, aproveitando o que já está no git (não refaça roteiro, curadoria, narração ou arquivos de agente já entregues; leia o `historico` da fila e os arquivos em `eps/<id>/`). Lista vazia? `canal.py rodada fim`, commit, push e termine.
4. Se existir `eps/<id>/REFAZER.md`, o dono reprovou o vídeo: leia, refaça só o que ele pede (mantendo o roteiro) e passe pelo painel de 3 curadores da animação (2.3, passo 4).
5. Itens parados em `erro`: leia o campo `erro`. Se for erro de render no código do episódio, corrija e volte para `pronto_render`. Se não der para corrigir, deixe como está (o vigia avisa o dono).

## 1. Mineração (uma vez por dia)
Se ainda não existir `dados/briefing/<hoje>/`, chame **em paralelo** `minerador-canal`, `minerador-retencao` e `minerador-concorrencia`, pedindo que cada um grave `dados/briefing/<hoje>/canal.md`, `retencao.md` e `concorrencia.md`. Os dados brutos (`dados/RESUMO_*.md`, `dados/META.md`) chegam às 02:00 pelo workflow `mineracao`. Se o dono deixou um export novo do painel dele em `dados/meta/painel_*.json` (mais novo que a mineração), rode `python automacao/meta.py --painel <arquivo>` antes.

## 2. Para cada vaga que falta, da mais urgente para a menos urgente
**Meta (seção 0 do guia):** vaga de **longo vem antes** de vaga de Short no mesmo dia, mas nenhum dia fica sem Short (é ele que traz os inscritos). **Shorts = inscritos:** todo Short é uma história própria, escolhida para viralizar e trazer inscritos (é dele que vêm os inscritos, e quem se inscreve passa a ver os longos). Não faça Short que só divulga longo. Ao criar uma vaga de Short, ponha o último longo já no ar (ou agendado antes do Short) como `relacionado`: `python automacao/canal.py set <id_short> relacionado=<id_do_longo>`; o dono liga o "vídeo relacionado" no Studio.

**Nada de trabalho só no contêiner:** quando o limite acaba, o que não foi enviado ao GitHub se perde (em 05/12 perdeu-se meia hora do animador). Peça a todo agente demorado (animador, sonoplasta, narrador) que faça commit e push do que já fez a cada bloco de cenas (`git add eps/<id> && git commit -m "fila: <id> <agente> parcial [skip ci]" && git pull --rebase -q && git push -q`, com `python automacao/canal.py rodada passo "<id> <agente> parcial"` antes).
Grave e dê push depois de cada etapa (`python automacao/canal.py rodada passo "<id> <etapa>" && git add -A && git commit -m "fila: <id> <etapa>" && git push`). Dê também o sinal de vida (`rodada passo`, commit com `[skip ci]` e push) **antes de chamar cada agente**: o observador do limite (GitHub Actions, a cada 30 min) entende que a rodada morreu se ficar 2 h sem sinal, e religa a rotina. Se o limite de uso acabar no meio, o trabalho feito não se perde: o observador religa a rotina assim que o limite virar, e ela continua daqui.

### 2.1 Roteiro
`python automacao/canal.py novo <id>`. Chame o `roteirista`: "escreva o roteiro de <id>". Depois: `python automacao/canal.py set <id> status=curadoria`.

### 2.2 Curadoria cega (rodada N = 1, 2...)
1. Monte o texto cego: o roteiro **sem** nome do canal, sem a linha "Por que este tema" e sem menções ao projeto. Comece com "Formato: Short vertical de ~X s" ou "Vídeo longo de ~X min".
2. Chame **3 vezes em paralelo** o agente `curador`, cada um com o texto cego inteiro dentro do pedido (não passe caminhos de arquivo). Cada um devolve um JSON.
3. Junte as 3 respostas numa lista em `eps/<id>/curadoria/rodada-N.json` e rode `python automacao/curadoria.py <id> N`:
   - **APROVADO** → `canal.py set <id> status=aprovado` e siga para 2.3.
   - **REVISAR** → chame o `roteirista`: "revise <id> com a curadoria da rodada N". Volte a 2.2 com N+1.
   - **DESCARTADO** → mova `eps/<id>` para `lixo/eps/<id>-roteiro<k>`, some 1 em `tentativas_roteiro` e volte a 2.1 com um tema novo. Depois de `max_roteiros_por_vaga` descartes, marque `status=erro erro="nenhum roteiro passou na curadoria"` e siga para a próxima vaga.

### 2.3 Produção
1. `python automacao/canal.py preparar <id>`: copia o `modelo/` para `eps/<id>/` sem caches (o roteiro e a curadoria continuam lá) e põe o formato da vaga no `config_ep.py`. `canal.py set <id> status=producao`.
   O episódio fica dividido por agente: `falas.py` (narrador), `sons.py` (sonoplasta), `visual.py` + `cast.py` + `cenas.py` (animador), `make_thumb.py` (capista). O `ep.py` junta tudo pela chave `cena` e o `motor.py` é o motor 2.5D aprovado (ninguém mexe nele sem motivo). Os arquivos vêm com um exemplo ("O Outro"): cada agente troca o exemplo pelo episódio.
2. `narrador` → `falas.py` (o resto depende dos tempos da voz). As vozes do ElevenLabs ficam em `eps/<id>/voz_cache/` e **vão no commit** (o render no Actions reaproveita, sem pagar de novo).
3. Em paralelo: `sonoplasta` → `sons.py` e `animador` → `cast.py`, `cenas.py`, `visual.py`. Depois do animador (a capa usa os cenários): `capista` → `make_thumb.py`, as capas (longo: `capa_a/b/c.jpg` para o teste A/B; Short: `capa.jpg`), os títulos e `descricao.txt`.
4. **Controle de qualidade** (você mesmo, em `eps/<id>/`):
   - **Curadoria da animação (3 curadores, como a do roteiro; decisão do dono, 05/12/2026), rodada N = 1, 2, 3:**
     1. Dentro de `eps/<id>/`: `python cenas.py` e `python ../../automacao/folhas_animacao.py` (gera `build/curadoria_anim/`, uma folha por cena).
     2. Chame **3 vezes em paralelo** o agente `curador-animacao` ("confira a animação de <id>, rodada N"). Cada um devolve um JSON. Não passe a um a resposta do outro.
     3. Junte as 3 respostas numa lista em `eps/<id>/curadoria/animacao-rodada-N.json` e rode `python automacao/curadoria_animacao.py <id> N`:
        - **APROVADO** (mediana ≥ 7, sem onomatopeia na fala) → siga.
        - **REFAZER** → mande ao `animador` **todos** os ajustes graves e médios dos 3 curadores (e ao `narrador`/`sonoplasta` os que forem deles, como som escrito na fala), peça que ele confira cada um nas folhas novas antes de devolver, e volte ao passo 1 com N+1.
        - **REPROVADO** (3ª rodada abaixo de 7) → o script já pôs `status=erro`: o vídeo **não vai para o YouTube**. Commit, push e siga para a próxima vaga.
     O render (`render_fila.py`) recusa qualquer item sem `curadoria_animacao.decisao = APROVADO`.
   - `python ep.py --plan`: duração dentro da meta (Short ≤ 180 s, longo ≥ 480 s, mire 540–600 s; longo com menos de 480 s volta para o roteirista) e nenhuma linha "ATENÇÃO" (deixa `w:palavra` que não existe na fala, cena sem visual).
   - Título, descrição e capa existem e estão na fila. Longo: as 3 capas (`capa_a/b/c.jpg`, ganchos diferentes) e os 3 títulos (`titulos_ab`), cada título casando com a sua capa.
5. `python automacao/canal.py set <id> status=pronto_render video=video.mp4 render='["python cenas.py","python ep.py"]'`, commit (com `eps/<id>/voz_cache/`) e push. O push dispara o GitHub Actions, que renderiza e agenda no YouTube.

## 3. Fechar
Rode `python automacao/canal.py rodada fim`, commit e push (sem isso o observador acha que a rodada morreu e religa a rotina). Depois `python automacao/canal.py status` e termine com um resumo curto: o que ficou pronto, o que ficou faltando e por quê, e a linha do gargalo de `dados/META.md`.
