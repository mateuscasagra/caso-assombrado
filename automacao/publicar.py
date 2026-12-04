# -*- coding: utf-8 -*-
"""Envia o vídeo de um item da fila para o YouTube com publicação agendada.

Uso: python automacao/publicar.py <id>

O item da fila precisa ter: pasta, video (arquivo .mp4 dentro da pasta), titulo, descricao_arquivo (.txt na pasta),
e opcionalmente capa (.jpg) e tags (lista). Sobe como PRIVADO com publishAt = publicar_em; o YouTube publica sozinho.
Se o horário já passou, publica na hora (atrasado é melhor que nunca) e anota isso no item.
"""
import datetime as dt
import os
import sys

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
    quando = dt.datetime.fromisoformat(it["publicar_em"])
    atrasado = quando <= canal.agora() + dt.timedelta(minutes=20)
    status = {"privacyStatus": "public" if atrasado else "private", "selfDeclaredMadeForKids": False}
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
    capa = os.path.join(pasta, it["capa"]) if it.get("capa") else None
    if capa and os.path.exists(capa) and it["tipo"] == "longo":
        from googleapiclient.http import MediaFileUpload as MF
        try:
            api.thumbnails().set(videoId=vid, media_body=MF(capa, mimetype="image/jpeg")).execute()
            print("  capa enviada")
        except Exception as e:  # capa personalizada exige canal verificado por telefone
            print(f"  AVISO: capa não enviada ({e})")
            it["aviso_capa"] = str(e)[:300]
    it["video_id"] = vid
    it["status"] = "publicado" if atrasado else "agendado"
    it["atrasado"] = atrasado
    it.setdefault("historico", []).append([canal.agora().isoformat(timespec="seconds"), it["status"]])
    canal.salvar(it)
    return vid


if __name__ == "__main__":
    publicar(sys.argv[1])
