# Canal Caso Assombrado (@CasoAssombrados)

Shorts verticais de terror (1080x1920, 30 fps, ≤ 2:30, máximo 3:00) em **animação de bonecos palito feita 100% em código** (Python + PIL + numpy + edge-tts + ffmpeg). Responda ao dono em português.

**Antes de qualquer episódio, leia `GUIA_CANAL_CASO_ASSOMBRADO.md`.** Ele traz o estilo, os personagens, as vozes, o som, o pipeline e todo o feedback do dono.

## Regras que não podem ser quebradas
- Modelo atual: **`vid-12/`** (motor 2.5D aprovado). Para um episódio novo, copie a pasta para `vid-N/` e reescreva `SHOTS`, `cast.py` e `bgs.py`/`cenas*.py`.
- **Automação (seção 0 do guia):** mineração → roteirista → curadoria cega (3 agentes; descarta se média < 7 ou 2 de 3 abaixo de 6; máx. 2 rodadas) → narração → som + animação → capa → render → QC → upload agendado. Longos 16:9 1920x1080, ≥ 8 min (mire 9–10), seg/qua/sex/sáb 19:00; Shorts todo dia (11:00 nos dias de longo, senão 19:00). **Todo Short é feito para viralizar e trazer inscritos** (é dele que vêm os inscritos, e o inscrito passa a ver os longos no feed); o Short só aponta para o longo pelo "vídeo relacionado", sem mudar a história nem a chamada.
- **Meta de monetização até 04/03/2027 (seção 0 do guia):** 10 inscritos/dia, 4 longos/semana com 2.500 views válidas e 36% de retenção. Todo agente lê `dados/META.md` e ataca o gargalo.
- **Automação:** `automacao/LEIA-ME.md` (configuração), `automacao/ORQUESTRADOR.md` (roteiro do dia), agentes em `.claude/agents/`.
- **Descartável vai para `lixo/`** (antes, confira com grep se algum `.py` usa o caminho) (mesmo caminho relativo), nunca é apagado. Vozes em cache (`build/el_*`, `build/vo_*`) não são descartáveis.
- Cenários desenhados em código (`bgs.py`). **Nada de Figma ou imagens de IA.**
- **Acabamento padrão SEM o dono pedir (regra 46 do guia):** nada de cor chapada (variação de cor, sujeira, várias luzes coloridas, grade de cor), natureza em camadas com luar, enquadramento natural, animação viva, ameaça de corpo inteiro já na cena. Revise os quadros contra isso antes de mostrar.
- Efeitos sonoros **≥ 6,5 dB abaixo da voz** (teto rígido) e abaixados enquanto alguém fala. Música ~20 dB abaixo da voz, cortada nos silêncios dramáticos.
- Narradora: `pt-BR-FranciscaNeural` tensa (+8%, +4Hz + `tense_voice`). **Nunca** `ThalitaMultilingual` (sotaque americano). Narrador masculino: `pt-BR-AntonioNeural`.
- Diálogos com pausas e entonação (`("PAUSE", s)` e velocidade/tom por trecho).
- Objetos presos na mão; braço não passa da cabeça (use um móvel). Mostre a ação, não um efeito abstrato.
- Legenda em `CAP_Y ≈ 1480` nos Shorts, nunca sobre rostos.
- **Sem piloto e sem revisão do dono** (abolido em 03/12/2026): o controle de qualidade automático substitui.
- Ao terminar, entregue capa (`make_thumb.py`) + título (1 + 2 opções) + descrição com capítulos. Creepypasta de terceiros: crédito e permissão do autor.
- Render longo: rode em primeiro plano em blocos (`timeout 580 python epN.py`, o cache continua de onde parou). Dê estimativas reais (~30 min para 2:46 do zero).
- Pode haver outras sessões do Claude em paralelo: não mexa em pastas ou processos de outros projetos.
- Quando o dono der feedback novo, **atualize o guia**.
