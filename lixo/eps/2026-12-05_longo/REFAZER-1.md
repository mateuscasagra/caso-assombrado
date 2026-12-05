# REFAZER (reprovado pelo dono em 05/12/2026)

O vídeo longo Chupa-Cabra já foi renderizado e agendado no YouTube, mas o dono **reprovou**. O dono precisa apagar/cancelar o vídeo antigo no Studio antes de a versão nova ser publicada (senão fica duplicado).

**Manter:** `roteiro.md` (o roteiro está bom), curadoria aprovada (7,23), capas e títulos (conferir texto das capas).

**Refazer:**
1. **Narração em ElevenLabs** (`falas.py`: `MOTOR_VOZ = "elevenlabs"`, vozes `el=` do guia, seção 7). A versão anterior saiu em edge-tts (voz de TTS) e foi o motivo da reprovação. Há chave e ~31 mil caracteres de cota; o longo tem ~9:37 de fala, confira com `python automacao/cota_elevenlabs.py <caracteres>` (na nuvem o script já usa `/root/.ccr/ca-bundle.crt`). Se a cota não cobrir o vídeo inteiro, avise no resumo em vez de cair no edge. Apague do `voz_cache/` só as vozes edge antigas se atrapalharem; as de ElevenLabs ficam.
2. **Animação** (`cast.py`, `cenas.py`, `visual.py`): o dono achou "medonha", com os mesmos problemas do Short do dia e **erros de concordância** no texto da tela. Refazer o acabamento (regra 46) e revisar todo texto na tela (rótulos de capítulo, cartão final, legenda, relógios) em português correto. Depois do animador, chame o `curador-animacao`; só então `pronto_render`.
3. Sons (`sons.py`) podem ser reaproveitados, mas reconfira os tempos depois da nova voz.

Ao terminar: `canal.py set 2026-12-05_longo status=pronto_render ...` com commit e push (o Actions renderiza e agenda de novo).
