"""`mesa foto`: fotos do jogo de verdade nos pontos fixos da vitrine (docs/MUNDO_METODO.md, seção 7).

Os pontos ficam em vitrines/<id>/fotos.yaml e em distritos/<d>/fotos.yaml. Assim toda volta é fotografada do mesmo
lugar e dá para comparar antes e depois:

    itens:
      - id: vau_da_margem          # vira o nome do arquivo
        de: [520, 1100]            # onde fica a câmera, local (x, z); o terceiro número, se houver, é o y
        acima: 2                   # blocos acima do chão (padrão 2: os olhos de quem anda)
        para: [600, 1040]          # para onde olha (x, z), ou (x, y, z) com o y de mundo
        hora: entardecer           # amanhecer, dia (padrão), entardecer, noite, ou o tick (0 a 23999)
        visao: 16                  # chunks de vista (padrão 16; até 32 para horizonte)
        fov: 70
        por_que: a primeira vista de quem chega

O estúdio é uma cópia (run-mesa/estudio): o save do usuário não é aberto. De onde vem o mundo (`--fonte`):
- `save`: o save como está, com o que já foi gerado e editado;
- `pendente`: o último `mesa construir` que ainda não foi instalado;
- `montar`: monta a vitrine agora e gera tudo do zero, sem tocar no save.

`--lugar <id>` fotografa as mesmas câmeras da ficha do lugar que o Olho usa: dá para pôr a prévia e o jogo lado a lado.
`--obra <id> [<id>...] --em X Z` põe construções da bancada lado a lado no estúdio, no chão de (X, Z), e fotografa as `VISTAS` de
cada uma: é como se vê no jogo uma casa que ainda não está em lugar nenhum do mapa.
`--lista arquivo.yaml` toma pontos de fora da vitrine, e `--shaders` usa o Iris e o pacote de shaders do run/ do usuário.

Abre uma janela do jogo por um ou dois minutos, sem som.
"""

from __future__ import annotations

import json
import math
import os
import re
import shutil
import signal
import subprocess
import sys
import time
from dataclasses import dataclass
from pathlib import Path

import yaml

from . import mundo

SAIDA = mundo.RAIZ / "out" / "foto"
HORAS = {"amanhecer": 0, "manha": 2000, "dia": 6000, "tarde": 9500, "entardecer": 12200, "noite": 18000}
VISAO_MAX = 32


class ErroFoto(ValueError):
    pass


@dataclass
class Ponto:
    id: str
    de: tuple[int, int]
    y: float | None
    acima: float
    para: tuple
    hora: int
    visao: int
    fov: int
    por_que: str = ""


def _hora(h) -> int:
    if isinstance(h, str) and h in HORAS:
        return HORAS[h]
    if isinstance(h, int) and 0 <= h < 24000:
        return h
    raise ErroFoto(f"hora '{h}': use {', '.join(HORAS)} ou um tick de 0 a 23999")


def ponto(d: dict) -> Ponto:
    try:
        de, para = d["de"], d["para"]
        if len(de) not in (2, 3) or len(para) not in (2, 3) or not re.fullmatch(r"[a-z0-9_]+", d["id"]):
            raise ErroFoto("'id' em minúsculas; 'de' e 'para' com 2 ou 3 números")
        return Ponto(d["id"], (de[0], de[1]), de[2] if len(de) == 3 else None, float(d.get("acima", 2)), tuple(para),
                     _hora(d.get("hora", "dia")), min(int(d.get("visao", 16)), VISAO_MAX), int(d.get("fov", 70)),
                     str(d.get("por_que", "")))
    except (KeyError, TypeError) as e:
        raise ErroFoto(f"foto {d.get('id', '?')}: falta ou está errado {e}") from e


def pontos(v) -> list[Ponto]:
    out = []
    for arq in [v.pasta / "fotos.yaml", *sorted(v.pasta.glob("distritos/*/fotos.yaml"))]:
        if arq.exists():
            out += [ponto(d) for d in (yaml.safe_load(arq.read_text(encoding="utf-8")) or {}).get("itens") or []]
    ids = [p.id for p in out]
    if len(set(ids)) != len(ids):
        raise ErroFoto(f"id de foto repetido: {sorted({i for i in ids if ids.count(i) > 1})}")
    return out


# ---------------------------------------------------------------- o estúdio

def do_lugar(v, lugar: str) -> list[Ponto]:
    """As câmeras da ficha de arte e do Olho, do jeito que o jogador as veria."""
    from . import arte
    from .externa import enquadramentos
    _, vistas = enquadramentos(v, lugar, arte.ler(arte.FICHAS / v.id / "arte" / f"{lugar}.yaml"))
    return [Ponto(f"{lugar}_{nome}", tuple(int(c) for c in d["olho"][::2]), float(d["olho"][1]) - 1.62, 0,
                  (int(d["alvo"][0]), d["alvo"][1], int(d["alvo"][2])),
                  HORAS[d.get("hora") or ("noite" if d.get("noite") else "manha")], 12, int(d.get("fov", 70)), d.get("intencao", ""))
            for nome, d in vistas.items()]


def preparar_estudio(v, destino: Path, fonte: str, veg: bool = True) -> None:
    save = mundo.save(v)
    if destino.exists():
        shutil.rmtree(destino)
    destino.mkdir(parents=True)
    if (save / "level.dat").exists():
        shutil.copy2(save / "level.dat", destino / "level.dat")
    if fonte == "save":
        if not (save / "oldstories" / "worldgen" / "world.json").exists():
            raise ErroFoto(f"{save} ainda não tem mundo; use --fonte montar")
        for sub in ("region", "entities", "poi", "datapacks", "serverconfig", "oldstories"):
            if (save / sub).is_dir():
                shutil.copytree(save / sub, destino / sub)
        return
    if fonte == "pendente":
        from .construir import PENDENTE
        if not (PENDENTE / "oldstories").exists():
            raise ErroFoto("não há pacote pendente; use --fonte montar")
        shutil.copytree(PENDENTE / "oldstories", destino / "oldstories")
    else:
        from .terreno.montar import montar, vestir
        from .terreno.pacote import exportar
        t = montar(v)
        exportar(t, destino, vestir(t) if veg else None)
    if (destino / "level.dat").exists():
        from osw.export.leveldat import update_biomes
        biomas = json.loads((destino / "oldstories" / "worldgen" / "biomes.json").read_text(encoding="utf-8"))
        update_biomes(destino / "level.dat", biomas)


VAO_OBRAS = 14                   # blocos de grama entre uma obra e a próxima


def _do_entorno(o, margem: int = 5):
    """A maquete só com as colunas a até `margem` da obra: o resto do terreno de teste taparia o campo de verdade. A obra que leva o
    terreno junto (`Obra.leva_terreno`, a ponte com o vale dela) vai inteira, e sem o ar lá do alto, que o campo já tem."""
    from .obra import maquete
    t = maquete(o)
    if o.leva_terreno:
        alto = o.campo + 4
        for p in [p for p, s in t.blocks.items() if p[1] > alto and s.name == "minecraft:air"]:
            del t.blocks[p]
        return t
    perto = {(x + i, z + j) for x, y, z in o.b if y > o.campo + 1 for i in range(-margem, margem + 1) for j in range(-margem, margem + 1)}
    caminho = {(x, z) for x, _, z in o.b}
    for p in [p for p in t.blocks if (p[0], p[2]) not in perto and (p[0], p[2]) not in caminho]:
        del t.blocks[p]
    return t


def assentar(e: "Estudio", nome: str, canto: tuple[int, int], paleta: str | None = None, chao: float | None = None) -> tuple[list[Ponto], int]:
    """Assenta uma obra com o canto noroeste em `canto` (local) e devolve as câmeras dela e o x (local) onde ela acaba. chao: o y do
    primeiro ar do campo, se já se sabe (um campo plano)."""
    from .cenas import arquivo
    from .distritos import obra as construcao
    from .obra import DATA_VERSION, construir
    pasta = e.s.mundo / "generated" / "oldstories" / "structures" / "bancada"
    pasta.mkdir(parents=True, exist_ok=True)
    arq = arquivo(nome) or construcao(mundo.RAIZ / "vitrines" / "ensaio", nome)
    if arq is None or not arq.exists():
        raise ErroFoto(f"não há construção {nome}")
    o, _ = construir(arq, paleta)
    t = _do_entorno(o)
    xs, ys, zs = zip(*t.blocks)
    rotulo = nome + (f"_{paleta}" if paleta else "")
    (pasta / f"{rotulo}.nbt").write_bytes(t.to_nbt(DATA_VERSION))
    ox, oz = canto[0] - min(xs), canto[1]                                      # a origem da obra, local
    wx, wz = (int(c) for c in e.v.mundo(ox, oz))
    y0 = round(e.topo(wx, wz) if chao is None else chao) - o.campo - 1         # o y=0 da obra
    a, b, c, d = wx + min(xs), wz + min(zs), wx + max(xs), wz + max(zs)
    for i in range(a >> 4, (c >> 4) + 1, 8):                                   # o comando aceita 256 chunks por vez
        for j in range(b >> 4, (d >> 4) + 1, 8):
            e.s.cmd(f"forceload add {i * 16} {j * 16} {min(i + 7, c >> 4) * 16} {min(j + 7, d >> 4) * 16}")
    r = ""
    for _ in range(120):
        r = e.s.cmd(f"place template oldstories:bancada/{rotulo} {a} {y0 + min(ys)} {b}")
        if "not loaded" not in r and "carregad" not in r:
            break
        time.sleep(0.5)
    print(f"  {rotulo} em ({ox}, {y0}, {oz}): {r.strip()[:120]}", flush=True)
    return cameras(e, arq, rotulo, (ox, oz), y0, {(px, pz) for px, _, pz in t.blocks}, chao), ox + max(xs)


def cameras(e: "Estudio", arq: Path, rotulo: str, origem: tuple[int, int], y0: int, dentro: set, chao: float | None = None) -> list[Ponto]:
    """As VISTAS de uma obra assentada com a origem em `origem` (local) e y0, viradas pontos de foto. dentro: as colunas dela."""
    from .obra import carregar_modulo
    ox, oz = origem
    ps = []
    for v_, q in (getattr(carregar_modulo(arq), "VISTAS", None) or {}).items():
        cx, cz = float(q["olho"][0]), float(q["olho"][2])
        pe = y0 + q["olho"][1] - 1.62
        if (math.floor(cx), math.floor(cz)) not in dentro:                     # no campo de verdade a câmera não entra no morro nem no capim
            pe = max(pe, (e.topo(*(math.floor(k) for k in e.v.mundo(ox + cx, oz + cz))) if chao is None else chao) + 0.6)
        ps.append(Ponto(f"{rotulo}_{v_}", (ox + cx, oz + cz), pe, 0,
                        (ox + float(q["alvo"][0]), y0 + q["alvo"][1], oz + float(q["alvo"][2])),
                        _hora(q.get("hora", "noite" if q.get("noite") else "manha")), int(q.get("visao", 12)), int(q.get("fov", 70)), rotulo))
    return ps


def por_obras(e: "Estudio", ids: list[str], em: tuple[int, int]) -> list[Ponto]:
    """Assenta as obras em fila para leste a partir de `em` (local) e devolve as câmeras delas. Cada id pode levar a paleta: `botica:verde`."""
    ps, x = [], em[0]
    for nome in ids:
        nome, _, paleta = nome.partition(":")
        mais, fim = assentar(e, nome, (x, em[1]), paleta or None)
        ps += mais
        x = fim + 1 + VAO_OBRAS
    time.sleep(2)                                                              # o cliente recebe os blocos
    return ps


class Estudio:
    """O servidor na cópia e o cliente dentro dele."""

    def __init__(self, v, fonte: str, visao: int, veg: bool = True, shaders: bool = False):
        from . import jogo
        self.jogo = jogo
        self.v = v
        self.s = jogo.ServidorMesa("estudio", {"view-distance": str(visao), "simulation-distance": "3",
                                               "level-seed": "1"})
        preparar_estudio(v, self.s.mundo, fonte, veg)
        self.visao, self.shaders = visao, shaders
        self.incompletas = set()
        self.proc = self.acordada = None
        self.jogador = None

    def __enter__(self):
        j = self.jogo
        # quem mandar parar (Ctrl+C, kill) não pode deixar o servidor e o cliente vivos
        signal.signal(signal.SIGTERM, lambda *_: sys.exit(143))
        if sys.platform == "darwin" and shutil.which("caffeinate"):
            # com a tela apagada o jogo não acha monitor: acende agora e segura acesa até o fim (não destrava nada)
            subprocess.run(["caffeinate", "-u", "-t", "2"], check=False)
            self.acordada = subprocess.Popen(["caffeinate", "-d", "-w", str(os.getpid())])
        SAIDA.mkdir(parents=True, exist_ok=True)
        for f in (SAIDA / "sair", SAIDA / "pedir.json"):
            f.unlink(missing_ok=True)
        j.RUN_CLIENTE.mkdir(exist_ok=True)
        from forge.lab.foto import _shaders
        _shaders(self.shaders, j.RUN_CLIENTE)
        from forge.lab.servidor import OPCOES_CLIENTE
        j._escreve_propriedades(j.RUN_CLIENTE / "options.txt", {
            **OPCOES_CLIENTE, "renderDistance": str(self.visao), "simulationDistance": "5", "maxFps": "120",
            "enableVsync": "false", "graphicsMode": "1", "bobView": "false", "fullscreen": "false"}, ":")
        try:
            self.s.ligar()
            j.LOGS.mkdir(parents=True, exist_ok=True)
            with open(j.LOGS / "cliente.log", "w", encoding="utf-8", errors="replace") as log:
                self.proc = subprocess.Popen(j._gradlew() + ["runMesaClient", "--console=plain"], cwd=j.REPO, stdout=log,
                                             stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL, env=j.ambiente())
            fim = time.time() + 240
            while self.jogador is None:
                log = (j.LOGS / "cliente.log").read_text(encoding="utf-8", errors="replace")
                if "Failed to find a primary monitor" in log:
                    raise RuntimeError("o jogo não achou tela: acenda (ou destrave) o computador e rode de novo")
                if time.time() > fim or self.proc.poll() is not None:
                    raise RuntimeError(f"o cliente não entrou; veja {j.LOGS / 'cliente.log'}")
                m = re.search(r"online:\s*(\S+)", self.s.cmd("list"))
                self.jogador = m.group(1).strip(",") if m else None
                time.sleep(0.5)
            for c in ("gamerule doDaylightCycle false", "gamerule doWeatherCycle false", "gamerule randomTickSpeed 0",
                      "gamerule doMobSpawning false", "weather clear", f"gamemode spectator {self.jogador}"):
                self.s.cmd(c)
        except BaseException:
            self.__exit__(None, None, None)
            raise
        return self

    def __exit__(self, *_):
        (SAIDA / "sair").write_text("", encoding="utf-8")
        if self.proc is not None:
            try:
                self.proc.wait(timeout=30 if self.jogador else 1)
            except subprocess.TimeoutExpired:
                self.jogo.matar_arvore(self.proc)
        (SAIDA / "sair").unlink(missing_ok=True)
        self.s.desligar()
        if self.acordada is not None:
            self.acordada.terminate()

    def topo(self, x: int, z: int) -> float:
        """O y do primeiro ar acima do chão ou da água, em posição de mundo."""
        self.s.cmd(f"oldstories wg gerar {x >> 4},{z >> 4}")
        self.s.cmd(f"forceload add {x} {z}")
        self.s.cmd(f"execute positioned {x} 0 {z} positioned over motion_blocking_no_leaves run "
                   "summon minecraft:marker ~ ~ ~ {Tags:[\"foto\"]}")
        r = ""
        for _ in range(300):                     # num mundo novo o chunk ainda vai ser gerado (até 30 s)
            r = self.s.cmd("data get entity @e[tag=foto,limit=1] Pos")
            if "[" in r:
                break
            time.sleep(0.1)
        self.s.cmd("kill @e[tag=foto]")
        self.s.cmd(f"forceload remove {x} {z}")
        n = re.findall(r"-?\d+\.\d+", r)
        if len(n) < 3:
            raise RuntimeError(f"não achei o chão em ({x}, {z}): {r}")
        return float(n[-2])

    def foto(self, p: Ponto, destino: Path, espera: int = 240) -> Path:
        meio = lambda c: c if isinstance(c, float) else c + 0.5              # inteiro é a coluna; com vírgula, o ponto exato
        x, z = self.v.mundo(*p.de)
        y = p.y if p.y is not None else self.topo(math.floor(x), math.floor(z)) + p.acima - 1.62      # a câmera fica nos olhos
        if len(p.para) == 3:
            ax, az = self.v.mundo(p.para[0], p.para[2])
            alvo = (meio(ax), float(p.para[1]), meio(az))
        else:
            ax, az = (int(c) for c in self.v.mundo(*p.para))
            alvo = (ax + 0.5, self.topo(ax, az) + 1, az + 0.5)
        self.s.cmd(f"time set {p.hora}")
        self.s.cmd(f"execute in minecraft:overworld run tp {self.jogador} {meio(x):.2f} {y:.2f} {meio(z):.2f}")
        time.sleep(1.0)
        pedir = SAIDA / "pedir.json"
        tmp = SAIDA / "pedir.tmp"
        bruto = SAIDA / f"_{p.id}.png"
        falta = bruto.with_suffix(".falta")
        bruto.unlink(missing_ok=True)
        falta.unlink(missing_ok=True)
        tmp.write_text(json.dumps({"nome": bruto.stem, "olhar": list(alvo), "limpo": True, "fov": p.fov, "visao": p.visao,
                                   "paisagem": espera}), encoding="utf-8")
        tmp.replace(pedir)
        fim = time.time() + espera + 20
        while pedir.exists() and time.time() < fim:
            if self.proc.poll() is not None or self.s.proc is not None and self.s.proc.poll() is not None:
                pedir.unlink(missing_ok=True)
                raise RuntimeError(f"o jogo caiu antes da foto {p.id}; veja {self.jogo.LOGS}")
            time.sleep(0.05)
        if not bruto.exists():
            raise RuntimeError(f"a foto {p.id} não saiu; veja {self.jogo.LOGS / 'cliente.log'}")
        if falta.exists():
            self.incompletas.add(p.id)
            print(f"  AVISO: {p.id} saiu com {falta.read_text()} chunks da vista ainda por carregar", flush=True)
            falta.unlink()
        destino.parent.mkdir(parents=True, exist_ok=True)
        if destino.exists():
            destino.replace(destino.with_name(destino.stem + ".antes.png"))
        from PIL import Image
        with Image.open(bruto) as im:
            im = im.convert("RGB")
            if im.width > 1600:                  # tela de densidade dobrada
                im = im.resize((1600, round(im.height * 1600 / im.width)), Image.LANCZOS)
            im.save(destino)
        bruto.unlink()
        return destino


def folha(v, ps: list[Ponto], pasta: Path) -> Path:
    """Uma folha com as fotos, cada linha antes e depois (quando há antes)."""
    from PIL import Image, ImageDraw
    from .terreno.mapa import _fonte
    w, h, rot = 800, 450, 34
    linhas = [p for p in ps if (pasta / f"{p.id}.png").exists()]
    tem_antes = any((pasta / f"{p.id}.antes.png").exists() for p in linhas)
    im = Image.new("RGB", (w * (2 if tem_antes else 1), (h + rot) * len(linhas)), "#1c1c1c")
    d = ImageDraw.Draw(im)
    for i, p in enumerate(linhas):
        y = i * (h + rot)
        cols = [(pasta / f"{p.id}.antes.png", "antes"), (pasta / f"{p.id}.png", "agora")] if tem_antes \
            else [(pasta / f"{p.id}.png", "")]
        for k, (arq, nome) in enumerate(cols):
            if arq.exists():
                with Image.open(arq) as f:
                    im.paste(f.convert("RGB").resize((w, h), Image.LANCZOS), (k * w, y + rot))
            d.text((k * w + 10, y + 6), " · ".join(t for t in (p.id, nome, p.por_que if k == 0 else "") if t),
                   fill="#eeeeee", font=_fonte(18))
    out = pasta / "folha.png"
    im.save(out)
    return out


def rodar(v, ids: list[str], fonte: str = "save", avulsa: dict | None = None, veg: bool = True, lugar: str | None = None,
          lista: Path | None = None, shaders: bool = False, obras: list[str] | None = None, em: tuple[int, int] | None = None) -> int:
    ps = [ponto(avulsa)] if avulsa else do_lugar(v, lugar) if lugar else [] if lista or obras else pontos(v)
    if lista:
        ps += [ponto(d) for d in yaml.safe_load(Path(lista).read_text(encoding="utf-8"))["itens"]]
    fixas = not (avulsa or lugar or lista or shaders or obras)        # só estas servem à medida de contraste, que compara voltas
    if lugar:                                        # a câmera fixa com o nome do lugar na frente entra junto; as outras, só pedidas pelo nome
        tem = {p.id for p in ps}
        ps += [p for p in pontos(v) if p.id not in tem and (p.id.startswith(f"{lugar}_") or p.id in ids)]
    if ids:
        falta = set(ids) - {p.id for p in ps}
        if falta:
            raise ErroFoto(f"não há foto {', '.join(sorted(falta))} (há: {', '.join(p.id for p in ps) or 'nenhuma'})")
        ps = [p for p in ps if p.id in ids]
    if obras and not em:
        raise ErroFoto("--obra pede --em X Z: um chão plano e sem árvore da vitrine")
    if not ps and not obras:
        raise ErroFoto(f"nenhum ponto de foto em {v.pasta / 'fotos.yaml'}")
    pasta = SAIDA / v.id / ("shaders" if shaders else "")
    revisao = None
    if fonte == "save" and fixas:
        from .construir import REVISAO
        arquivo = mundo.save(v) / "oldstories" / "worldgen" / REVISAO
        if arquivo.is_file():
            revisao = arquivo.read_text(encoding="utf-8").strip()
    t0 = time.time()
    with Estudio(v, fonte, max((p.visao for p in ps), default=12), veg, shaders) as e:
        print(f"estúdio pronto em {time.time() - t0:.0f} s", flush=True)
        if obras:
            ps += por_obras(e, obras, em)
        for p in ps:
            t1 = time.time()
            print(f"  {e.foto(p, pasta / f'{p.id}.png')}  ({time.time() - t1:.0f} s)", flush=True)
    print(folha(v, ps, pasta))
    if fixas:
        from .arte import automatico
        automatico(v, fotos=[(p, pasta / f"{p.id}.png") for p in ps], revisao=revisao, incompletas=e.incompletas,
                   fonte=fonte if veg else fonte + "_sem_vegetacao")
    return 0
