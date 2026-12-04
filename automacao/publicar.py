# -*- coding: utf-8 -*-
"""Envia o vídeo de um item da fila para o YouTube com publicação agendada.

Uso: python automacao/publicar.py <id>

O item da fila precisa ter: pasta, video (arquivo .mp4 dentro da pasta), titulo, descricao_arquivo (.txt na pasta),
e opcionalmente capa (.jpg) e tags (lista). Sobe como PRIVADO com publishAt = publicar_em; o YouTube publica sozinho.
Se o horário já passou, publica na hora (atrasado é melhor que nunca) e anota isso no item.
Todo vídeo sobe com a etiqueta de conteúdo criado/alterado com IA (status.containsSyntheticMedia = True), sempre.

Marcar com a etiqueta de IA vídeos que já estão no YouTube:
  python automacao/publicar.py ia <id>      um item da fila
  python automacao/publicar.py ia todos     todos os itens da fila que têm video_id
"""
import datetime as dt
import os
import sys
import time

import canal
import yt


def publicar(id_):
    from googleapiclient.http import MediaFileUpload
    it = canal.ler(id_) or sys.exit(f"{id_} não está na fila")
    pasta = os.path.join(canal.RAIZ, it["pasta"])
    video = os.path.join(pasta, it["video"])
    if not os.path.exists(video):
        sys.exit(f"vídeo não encontrado: {video}")
    desc = open(os.path.join(pasta, it["descricao_arquivo"]), encoding="utf-8").read() if it.get("descricao_arquivo") else ""
    if it.get("relacionado"):  # Short: {link_longo} na descrição vira o link do último longo (campo relacionado)
        rel = canal.ler(it["relacionado"]) or {}
        if rel.get("video_id"):
            desc = desc.replace("{link_longo}", f"https://youtu.be/{rel['video_id']}")
    desc = desc.replace("{link_longo}", "https://www.youtube.com/@CasoAssombrados/videos")
    quando = dt.datetime.fromisoformat(it["publicar_em"])
    atrasado = quando <= canal.agora() + dt.timedelta(minutes=20)
    status = {"privacyStatus": "public" if atrasado else "private", "selfDeclaredMadeForKids": False,
              "containsSyntheticMedia": True}  # etiqueta "conteúdo alterado ou sintético" (IA): SEMPRE, pedido do dono 04/12/2026
    if not atrasado:
        status["publishAt"] = quando.astimezone(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.000Z")
    corpo = {
        "snippet": {"title": it["titulo"][:100], "description": desc[:5000], "tags": it.get("tags", []),
                    "categoryId": canal.CFG["youtube"]["categoria"], "defaultLanguage": canal.CFG["youtube"]["idioma"],
                    "defaultAudioLanguage": canal.CFG["youtube"]["idioma"]},
        "status": status,
    }
    api = yt.data_api()
    req = api.videos().insert(part="snippet,status", body=corpo,
                              media_body=MediaFileUpload(video, mimetype="video/mp4", chunksize=16 * 1024 * 1024, resumable=True))
    resp = None
    while resp is None:
        prog, resp = req.next_chunk()
        if prog:
            print(f"  upload {prog.progress() * 100:.0f}%", flush=True)
    vid = resp["id"]
    print(f"enviado: https://youtu.be/{vid}  ({'publicado agora, ATRASADO' if atrasado else 'agendado ' + it['publicar_em']})")
    enviar_capa(api, vid, it)
    it["video_id"] = vid
    it["status"] = "publicado" if atrasado else "agendado"
    it["atrasado"] = atrasado
    it["etiqueta_ia"] = True
    it.setdefault("historico", []).append([canal.agora().isoformat(timespec="seconds"), it["status"]])
    canal.salvar(it)
    return vid


def enviar_capa(api, vid, it, espera_max=900):
    """põe a capa (Short e longo). Espera o YouTube terminar de processar o vídeo: antes disso a capa pode não pegar,
    principalmente em Short. Falhou? Anota aviso_capa no item e segue (o vídeo já está no ar)."""
    from googleapiclient.http import MediaFileUpload
    capa = os.path.join(canal.RAIZ, it["pasta"], it["capa"]) if it.get("capa") else None
    if not capa or not os.path.exists(capa):
        return
    t0 = time.time()
    while time.time() - t0 < espera_max:
        v = api.videos().list(part="status,processingDetails", id=vid).execute().get("items", [])
        est = v[0]["status"].get("uploadStatus") if v else None
        if est in ("processed", "failed", "rejected", "deleted"):
            break
        time.sleep(20)
    print(f"  processamento: {est} ({time.time() - t0:.0f} s)", flush=True)
    try:
        api.thumbnails().set(videoId=vid, media_body=MediaFileUpload(capa, mimetype="image/jpeg")).execute()
        print("  capa enviada")
        it.pop("aviso_capa", None)
    except Exception as e:  # capa personalizada exige canal verificado por telefone
        print(f"  AVISO: capa não enviada ({e})")
        it["aviso_capa"] = str(e)[:300]


def marcar_ia(api, vid):
    """liga a etiqueta de IA num vídeo já enviado. O update de status substitui o status inteiro, então reenvia
    os campos atuais (privacidade, publishAt, etc.) para não perder o agendamento."""
    v = api.videos().list(part="status", id=vid).execute().get("items", [])
    if not v:
        print(f"  {vid}: não encontrado no YouTube")
        return False
    st = v[0]["status"]
    if st.get("containsSyntheticMedia"):
        print(f"  {vid}: já tem a etiqueta de IA")
        return True
    novo = {k: st[k] for k in ("privacyStatus", "publishAt", "license", "embeddable", "publicStatsViewable",
                                "selfDeclaredMadeForKids") if k in st}
    novo["containsSyntheticMedia"] = True
    api.videos().update(part="status", body={"id": vid, "status": novo}).execute()
    print(f"  {vid}: etiqueta de IA ligada")
    return True


if __name__ == "__main__":
    if sys.argv[1] == "capa":       # python automacao/publicar.py capa <id>: (re)envia só a capa de um vídeo já no YouTube
        item = canal.ler(sys.argv[2]) or sys.exit(f"{sys.argv[2]} não está na fila")
        enviar_capa(yt.data_api(), item["video_id"], item)
        canal.salvar(item)
    elif sys.argv[1] == "ia":       # python automacao/publicar.py ia <id>|todos
        itens = [i for i in canal.todos() if i.get("video_id")] if sys.argv[2] == "todos" else [canal.ler(sys.argv[2])]
        api = yt.data_api()
        for item in itens:
            if not item or not item.get("video_id"):
                sys.exit(f"{sys.argv[2]}: sem video_id na fila")
            if marcar_ia(api, item["video_id"]):
                item["etiqueta_ia"] = True
                canal.salvar(item)
    else:
        publicar(sys.argv[1])
