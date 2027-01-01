"""`mesa run`: sobe tudo o que a mesa usa, cada coisa na sua janela.

1. sem o olho de região, monta o terreno antes (~3 min);
2. com o servidor desligado, instala o pacote pendente do último `construir` e o da quadra;
3. a página (`mesa serve`), que usa o olho de região como fundo;
4. o servidor do Minecraft (`gradlew runServer`), e o cliente com --cliente;
5. abre a página no navegador. O olho puro (/regiao/index.html) é só de olhar, sem ferramentas: abre com --olho.

`mesa run client` (ou --cliente) recomeça do zero: derruba antes a página, o servidor, o cliente e os Gradle que
estiverem ligados (parar.py) e sobe tudo de novo. Com --manter, não derruba nada.

Sem o cliente, o que já está ligado não sobe de novo, menos o servidor velho: o Minecraft só lê itens, blocos e Java ao subir. Se o
mod mudou depois que ele subiu (o session.lock do save guarda a hora), o comando espera ele parar e sobe um novo
(--manter segue com o velho). Com --cliente, o cliente só compila depois que o servidor está no ar: dois Gradle
ao mesmo tempo escreveriam na mesma pasta build/.
"""

from __future__ import annotations

import json
import os
import shlex
import socket
import subprocess
import sys
import time
import webbrowser
from pathlib import Path

WORLDGEN = Path(__file__).resolve().parent.parent
REPO = WORLDGEN.parent
WINDOWS = os.name == "nt"


def porta_ocupada(porta: int) -> bool:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.settimeout(0.5)
        return s.connect_ex(("127.0.0.1", porta)) == 0


def porta_do_servidor(arq: Path = REPO / "run-server" / "server.properties") -> int:
    if arq.exists():
        for linha in arq.read_text(encoding="utf-8", errors="replace").splitlines():
            chave, _, valor = linha.partition("=")
            if chave.strip() == "server-port" and valor.strip().isdigit():
                return int(valor)
    return 25565


def fontes_novas(desde: float, repo: Path = REPO) -> list[Path]:
    """Os arquivos do mod mudados depois de `desde`, o mais novo primeiro."""
    arqs = [p for p in (repo / "src").rglob("*") if p.is_file()]
    arqs += [repo / "build.gradle", repo / "gradle.properties"]
    novos = [(p.stat().st_mtime, p) for p in arqs if p.exists()]
    return [p for t, p in sorted(novos, reverse=True) if t > desde]


def _esperar_parar(ligado, porta: int) -> None:
    while ligado() or porta_ocupada(porta):
        time.sleep(3)
    time.sleep(2)                                    # o servidor termina de soltar os arquivos


def _aspas_applescript(texto: str) -> str:
    return '"' + texto.replace("\\", "\\\\").replace('"', '\\"') + '"'


def _janela(titulo: str, comando: list[str], pasta: Path) -> None:
    """Abre o comando num console novo (no Mac, numa janela do Terminal), que fica aberto no fim para o erro não sumir.
    O título é o que o parar.py usa para fechar a janela depois."""
    if not WINDOWS:
        linha = f"cd {shlex.quote(str(pasta))} && {shlex.join(comando)}"
        script = ('tell application "Terminal"\n activate\n set t to do script ' + _aspas_applescript(linha) +
                  '\n set custom title of t to ' + _aspas_applescript(titulo) +
                  '\nend tell')
        subprocess.run(["osascript", "-e", script], check=True)
        return
    linha = f"title {titulo} && {subprocess.list2cmdline(comando)}"
    subprocess.Popen(f'cmd /k "{linha}"', cwd=pasta, creationflags=subprocess.CREATE_NEW_CONSOLE)


def _esperar_porta(porta: int, segundos: int = 30) -> bool:
    fim = time.time() + segundos
    while time.time() < fim:
        if porta_ocupada(porta):
            return True
        time.sleep(0.5)
    return False


def apontar_save(save: Path, arq: Path = REPO / "run-server" / "server.properties") -> str | None:
    """O servidor carrega o `level-name` do server.properties: tem de ser o save da vitrine. Devolve o nome que
    estava lá se trocou, None se já estava certo (ou se o save não fica em run-server)."""
    if save.parent.resolve() != arq.parent.resolve():
        return None
    linhas = arq.read_text(encoding="utf-8").splitlines(keepends=True) if arq.exists() else []
    for i, linha in enumerate(linhas):
        chave, _, valor = linha.partition("=")
        if chave.strip() == "level-name":
            if valor.strip() == save.name:
                return None
            fim = "\n" if linha.endswith("\n") else ""
            linhas[i] = f"level-name={save.name}{fim}"
            arq.write_text("".join(linhas), encoding="utf-8")
            return valor.strip()
    arq.parent.mkdir(parents=True, exist_ok=True)
    if linhas and not linhas[-1].endswith("\n"):
        linhas[-1] += "\n"
    linhas.append(f"level-name={save.name}\n")
    arq.write_text("".join(linhas), encoding="utf-8")
    return None


def rodar(a, vitrine_arg: str, save: Path, ligado, entrada=None, revisao=None) -> int:
    from . import parar, quadra
    from .construir import PENDENTE, publicada
    mesa = [sys.executable, "-m", "mesa", "--vitrine", vitrine_arg]
    regiao = WORLDGEN / "out" / "terreno" / "regiao" / "info.json"
    porta_mc = porta_do_servidor()
    gradlew = str(REPO / ("gradlew.bat" if WINDOWS else "gradlew"))

    def passo(texto: str) -> None:
        print(("[seco] " if a.seco else "") + texto, flush=True)

    reset = a.cliente and not a.manter
    if reset and not parar.derrubar(REPO, passo, a.seco, com_servidor=not a.sem_servidor):
        return 1
    save_ligado = ligado()
    mc_ligado = save_ligado or porta_ocupada(porta_mc)
    pagina_no_ar = porta_ocupada(a.porta)
    if reset:
        if a.seco:                                   # nada caiu de verdade: o resto conta como derrubado
            mc_ligado, pagina_no_ar = mc_ligado and a.sem_servidor, False
        elif mc_ligado and not a.sem_servidor:
            print(f"a porta {porta_mc} continua ocupada por algo que não é o servidor deste repositório")
            return 1
    if mc_ligado and not save_ligado and not a.sem_servidor:
        print(f"a porta {porta_mc} está ocupada, mas o save {save.name} não está aberto. "
              "Desligue o servidor dessa porta antes de abrir este mundo.")
        return 1

    lock = save / "session.lock"
    if mc_ligado and not a.sem_servidor and lock.exists():
        subiu = lock.stat().st_mtime
        novos = fontes_novas(subiu)
        if novos:
            passo(f"ATENÇÃO: o servidor no ar subiu às {time.strftime('%d/%m %H:%M', time.localtime(subiu))} e "
                  f"{len(novos)} arquivo(s) do mod mudaram depois (ex.: {novos[0].name}). Ele não vê o que é novo.")
            if a.manter:
                passo("seguindo com o servidor velho (--manter)")
            else:
                passo("pare o servidor velho: /stop no jogo, ou Ctrl+C no terminal onde ele roda. Esperando para "
                      "subir o novo (Ctrl+C aqui desiste)...")
                if not a.seco:
                    try:
                        _esperar_parar(ligado, porta_mc)
                    except KeyboardInterrupt:
                        print("desisti; nada subiu")
                        return 1
                mc_ligado = False

    pendente = PENDENTE / "save.txt"
    pacote = save / "oldstories" / "worldgen"
    construido = pendente.exists() and Path(pendente.read_text(encoding="utf-8").strip()).resolve() == save.resolve()
    if not a.sem_servidor and (construido or quadra.pendente(save)):
        if mc_ligado:
            passo("há um pacote pendente e o servidor está ligado: desligue-o e rode 'mesa instalar'")
            return 1
        else:
            passo("instalando o pacote pendente do último " + ("construir" if construido else "quadra --instalar"))
            if not a.seco and subprocess.call(mesa + ["instalar"], cwd=WORLDGEN) != 0:
                return 1

    try:
        olho_da_vitrine = json.loads(regiao.read_text(encoding="utf-8")).get("vitrine") == Path(vitrine_arg).name
    except (OSError, ValueError):
        olho_da_vitrine = False
    versao = revisao() if revisao and not a.sem_servidor else None
    desatualizado = versao is not None and (
        not olho_da_vitrine or not publicada(pacote, versao) or not publicada(regiao.parent, versao)
    )
    reconstruir = not a.sem_servidor and (not (pacote / "world.json").is_file() or desatualizado)
    if reconstruir:
        if mc_ligado:
            passo(f"o save {save.name} está aberto e a publicação precisa ser atualizada; desligue o servidor")
            return 1
        passo(f"construindo o pacote e o mapa da Mesa para o save {save.name}")
        if not a.seco:
            artefatos = REPO / "build" / "moddev" / "artifacts"
            if not any(artefatos.glob("neoforge-*-client-extra-aka-minecraft-resources.jar")):
                passo("preparando as texturas do Minecraft para a Mesa")
                if subprocess.call([gradlew, "createMinecraftArtifacts"], cwd=REPO) != 0:
                    return 1
            if subprocess.call(mesa + ["construir"], cwd=WORLDGEN) != 0:
                return 1
            if versao is not None and not publicada(regiao.parent, revisao()):
                passo("o pacote foi construído, mas o mapa da Mesa não foi publicado")
                return 1
    elif not olho_da_vitrine:
        passo("montando o olho de região desta vitrine")
        if not a.seco and subprocess.call(mesa + ["terreno"], cwd=WORLDGEN) != 0:
            return 1

    if pagina_no_ar:
        passo(f"a página já está no ar (porta {a.porta})")
    else:
        passo(f"subindo a página na porta {a.porta}")
        if not a.seco:
            _janela("mesa - pagina", mesa + ["serve", "--porta", str(a.porta)], WORLDGEN)

    if a.sem_servidor:
        passo("servidor do Minecraft: pulado (--sem-servidor)")
    elif mc_ligado:
        passo(f"o servidor do Minecraft já está ligado (save {save.name}, porta {porta_mc})")
    else:
        antigo = None if a.seco else apontar_save(save)
        if antigo:
            passo(f"server.properties: level-name {antigo} -> {save.name} (o save da vitrine)")
        passo(f"subindo o servidor do Minecraft (compila o mod antes; localhost:{porta_mc})")
        if not a.seco:
            comando = [gradlew, f"-PoldstoriesWorld={save.name}"]
            if entrada:
                comando.append("-PoldstoriesEntry=" + ",".join(str(int(n)) for n in entrada))
            _janela("mesa - servidor", comando + ["runServer"], REPO)

    base = f"http://127.0.0.1:{a.porta}"
    enderecos = ([base + "/regiao/index.html"] if a.olho else []) + [base + "/"]
    for url in enderecos:
        passo(f"{'' if a.sem_navegador else 'abrindo '}{url}")
    if not (a.seco or a.sem_navegador):
        if not _esperar_porta(a.porta):
            print("a página não respondeu em 30 s; veja a janela 'mesa - pagina'")
            return 1
        for url in enderecos:
            webbrowser.open(url)
    if a.cliente:
        if not (a.sem_servidor or mc_ligado):
            passo("esperando o servidor ficar no ar para abrir o cliente (os dois não compilam juntos)")
            if not a.seco and not _esperar_porta(porta_mc, 20 * 60):
                print("o servidor não subiu em 20 min; veja a janela 'mesa - servidor'")
                return 1
            if not a.seco and not ligado():
                print(f"a porta abriu, mas o servidor não carregou o save {save.name}")
                return 1
        passo("abrindo o cliente do Minecraft")
        if not a.seco:
            comando = [gradlew]
            if not a.sem_servidor:
                comando.append(f"-PoldstoriesQuickPlay=127.0.0.1:{porta_mc}")
                opcoes = REPO / "run" / "options.txt"
                opcoes.parent.mkdir(parents=True, exist_ok=True)
                try:
                    with opcoes.open("x", encoding="utf-8") as arq:
                        arq.write("lang:pt_br\nonboardAccessibility:false\nskipMultiplayerWarning:true\n")
                except FileExistsError:
                    texto = opcoes.read_text(encoding="utf-8")
                    linhas = texto.splitlines(keepends=True)
                    novas = [linha.replace("lang:en_us", "lang:pt_br", 1)
                             if linha.strip() == "lang:en_us" else linha for linha in linhas]
                    if novas != linhas:
                        opcoes.write_text("".join(novas), encoding="utf-8")
            _janela("mesa - cliente", comando + ["runClient"], REPO)

    return 0
