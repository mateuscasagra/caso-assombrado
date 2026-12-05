# -*- coding: utf-8 -*-
"""Renderiza e agenda tudo o que está "pronto_render" na fila (roda no GitHub Actions, Windows).

Uso: python automacao/render_fila.py [--sem-publicar] [--sem-git]
Para cada item pronto_render (o mais urgente primeiro):
  renderizando -> roda item["render"] (lista de comandos, na pasta do episódio) -> confere o .mp4 -> publicar.py -> agendado
Um item preso em "renderizando" há mais de render.travado_depois_de_horas volta para a fila.
Depois de cada item, grava a fila no git (commit + push), para o progresso não se perder se o job cair.
"""
import collections
import datetime as dt
import os
import subprocess
import sys
import time

import canal

GIT = "--sem-git" not in sys.argv and os.environ.get("GITHUB_ACTIONS") == "true"


def git_salvar(msg):
    if not GIT:
        return
    subprocess.run(["git", "add", "fila"], cwd=canal.RAIZ, check=True)
    if subprocess.run(["git", "diff", "--cached", "--quiet"], cwd=canal.RAIZ).returncode == 0:
        return
    subprocess.run(["git", "commit", "-q", "-m", f"{msg} [skip ci]"], cwd=canal.RAIZ, check=True)
    for _ in range(3):
        if subprocess.run(["git", "pull", "-q", "--rebase"], cwd=canal.RAIZ).returncode == 0 and \
                subprocess.run(["git", "push", "-q"], cwd=canal.RAIZ).returncode == 0:
            return
        time.sleep(5)
    print("AVISO: não consegui dar push na fila")


def pendentes():
    limite = dt.timedelta(hours=canal.CFG["render"]["travado_depois_de_horas"])
    out = []
    for it in canal.todos():
        if it["status"] == "renderizando" and canal.agora() - dt.datetime.fromisoformat(it["atualizado"]) > limite:
            it["status"] = "pronto_render"
        if it["status"] in ("pronto_render", "renderizado"):  # renderizado sem upload: o .mp4 não sobrevive ao job, renderiza de novo
            if (it.get("curadoria_animacao") or {}).get("decisao") != "APROVADO":
                # trava do dono (05/12/2026): sem os 3 curadores de animação aprovando (mediana >= 7), não vai para o YouTube
                it["status"] = "erro"
                it["erro"] = "sem curadoria da animação aprovada (3 curadores, mediana >= 7): não renderizo nem envio"
                it.setdefault("historico", []).append([canal.agora().isoformat(timespec="seconds"), "erro"])
                canal.salvar(it)
                git_salvar(f"fila: {it['id']} barrado sem curadoria da animação")
                print(f"[{it['id']}] barrado: {it['erro']}")
                continue
            out.append(it)
    return sorted(out, key=lambda it: it["publicar_em"])


def renderizar(it):
    pasta = os.path.join(canal.RAIZ, it["pasta"])
    it["status"] = "renderizando"
    it.setdefault("historico", []).append([canal.agora().isoformat(timespec="seconds"), "renderizando"])
    canal.salvar(it)
    git_salvar(f"fila: {it['id']} renderizando")
    t0 = time.time()
    fim = collections.deque(maxlen=25)            # últimas linhas da saída: vão para o campo erro da fila
    env = dict(os.environ, PYTHONIOENCODING="utf-8", PYTHONUNBUFFERED="1")
    try:
        for cmd in it["render"]:
            print(f"[{it['id']}] $ {cmd}", flush=True)
            p = subprocess.Popen(cmd, shell=True, cwd=pasta, env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                                 text=True, encoding="utf-8", errors="replace")
            for linha in p.stdout:
                print(linha, end="", flush=True)
                fim.append(linha.rstrip())
            p.wait(timeout=canal.CFG["render"]["timeout_min"] * 60)
            if p.returncode:
                raise RuntimeError(f"'{cmd}' saiu com código {p.returncode}")
        if not os.path.exists(os.path.join(pasta, it["video"])):
            raise RuntimeError(f"o render terminou mas {it['video']} não existe")
    except Exception as e:
        it = canal.ler(it["id"])
        it["status"], it["erro"] = "erro", f"render: {e}"[:300]
        it["erro_log"] = "\n".join(fim)[-2500:]
        it.setdefault("historico", []).append([canal.agora().isoformat(timespec="seconds"), "erro"])
        canal.salvar(it)
        git_salvar(f"fila: {it['id']} erro no render")
        return False
    it = canal.ler(it["id"])
    it["render_minutos"] = round((time.time() - t0) / 60, 1)
    it["status"] = "renderizado"
    it["historico"].append([canal.agora().isoformat(timespec="seconds"), "renderizado"])
    canal.salvar(it)
    return True


def main():
    falhou = False
    for it in pendentes():
        if not renderizar(it):
            falhou = True
            continue
        if "--sem-publicar" in sys.argv:
            continue
        try:
            import publicar
            publicar.publicar(it["id"])
        except BaseException as e:  # noqa: BLE001  (SystemExit incluso)
            it = canal.ler(it["id"])
            it["status"], it["erro"] = "erro", f"upload: {e}"[:500]
            canal.salvar(it)
            falhou = True
        git_salvar(f"fila: {it['id']} {canal.ler(it['id'])['status']}")
    sys.exit(1 if falhou else 0)


if __name__ == "__main__":
    main()
