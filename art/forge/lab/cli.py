"""python -m forge lab <comando> ...   (da pasta art/; docs/LAB_COMBATE.md)

  conta [<mob> ...] [--abrir]   a conta (F1): checagens de coerência de cada mob (todos se nenhum), a página
                                art/forge/out/lab/conta/index.html e o resumo para o agente (resumo.txt)
  ficha <mob>                   os quadros e os achados de um mob no terminal
  corpo [--cliente] [--so a,b] [--abrir]
                                o corpo (F2): escreve os roteiros, liga o servidor de laboratório, roda cada roteiro
                                com um bot e compara com o cliente real (página em out/lab/corpo/index.html). Com
                                --cliente, abre antes o cliente de laboratório e grava o lado real (a janela do jogo
                                abre sozinha uns minutos); sem ele, usa os rastros do cliente já gravados
  velocidade [<mob>] [--lutas 1,8,32]
                                ticks por segundo do servidor de laboratório com N lutas ao mesmo tempo
  arena [<mob> ...] [--arenas a,b] [--bots inerte,parado] [--sementes 5] [--lote nome] [--so-relatorio] [--abrir]
                                a arena (F3): monta o lote (mob × arena × bot × semente), roda no servidor de
                                laboratório e escreve a página out/lab/arena/<lote>/index.html e o resumo.txt
  determinismo [<mob>] [--arena plano] [--bot parado]
                                portão da F3: a mesma luta em replay 3 vezes e em 6 cópias paralelas, idênticas?
  cerebro [<mob> ...] [--niveis novato,medio,bom,oraculo] [--estilos kiter,esquivador]
          [--pontos favoravel,meio,desfavoravel] [--sementes 5] [--lote nome] [--so-relatorio] [--abrir]
          [--classe lab_guerreiro] [--variante referencia|vidro|resistente] [--arma iron_mace]
                                o cérebro (F4): mob × nível × estilo × ponto da faixa × semente, mais o inerte; sem
                                mob, todos os do bestiário, os mobs de teste e a autoconsistência da esquiva. Página
                                out/lab/cerebro/<lote>/index.html (testes do cérebro, veredito com selo) e resumo.txt
  armas [<mob> ...] [--armas ferro,madeira] [--niveis medio] [--estilos kiter,colado] [--sementes 3]
        [--variante referencia] [--lote armas] [--so-relatorio] [--listar]
                                o golpe básico de qualquer arma, com o mesmo personagem (COMBATE_CORPO_A_CORPO 15.7).
                                --armas aceita, separados por vírgula: item (iron_mace), padrão (iron_*), conjunto de
                                conjuntos_armas.json (ferro, madeira) e a mão esquerda com "+" (iron_dagger+iron_dagger,
                                short_sword+nada). --listar mostra o que existe. Tabela em out/lab/armas/<lote>.txt
  variantes [<mob> ...] [--lote var] [--sementes 3] [--so-relatorio] [--abrir]
                                balanço de classe: as variantes do Projétil Arcano (variantes.py), só do laboratório,
                                contra o bestiário, com e sem empurrão; página out/lab/variantes/<lote>/index.html
  golpes [<mob> ...]            o corpo a corpo (COMBATE_CORPO_A_CORPO 11): os quadros dos golpes de cada família, as
                                razões de DPS contra a espada (aviso fora de ±10%) e, para cada mob pedido, quantos
                                golpes de cada família cabem na janela depois de cada golpe dele
  calc [--build mage] [--proposta mage] [--niveis 5,10,15,20] [--alvos 1] [--variante referencia] [--abrir]
                                a calculadora de balanço (docs/CLASSES_MAGO.md 10.1): rotação ideal sem mob, por nível
                                da build (builds/<nome>.json), com os números do JSON ou da proposta
                                (propostas/<nome>.json); página out/lab/calc/<nome>/index.html e resumo.txt. Segundos
  balanco <base|restrito|chefe|ver|personas|aplicar> ...
                                o balanço de combate (docs/BALANCO_COMBATE.md): todo mob × builds da árvore × nível de
                                habilidade, o que acusa defeito, e a página com o antes e depois. `balanco ajuda`
  salao                         grava o salão do Campeão e os atalhos da luta como funções do jogo
                                (`/function oldstories:teste/salao_campeao`), da mesma planta da arena `salao_campeao`.
                                Rode de novo se a vida dele mudar
  foto <cena>[,cena]            abre o cliente de laboratório numa cena montada (foto.py) e grava o que o jogador vê em
                                out/lab/foto/: a fita, o chat, a barra do chefe. Cenas: campeao_fim,
                                camera_ombro, teclas_luta, duas_skills. Uns dois minutos;
                                várias cenas com vírgula abrem o cliente uma vez só
  servidor                      liga o servidor de laboratório e fica ligado para você entrar e assistir
                                (Multijogador > Conexão direta > 127.0.0.1:25599); Ctrl+C desliga
"""
from __future__ import annotations

import os
import sys

from . import conta as C
from . import quadros as Q
from . import relatorio as R


def _mobs(args: list[str]) -> list[str]:
    nomes = [a for a in args if not a.startswith("--")]
    return nomes or Q.todos()


def main(argv: list[str]) -> int:
    if not argv or argv[0] in ("-h", "--help"):
        print(__doc__)
        return 0
    cmd, args = argv[0], argv[1:]
    if cmd == "conta":
        resultados = [C.contar(m) for m in _mobs(args)]
        vigia = C.vigia_cliente()
        p = R.pagina(resultados, vigia)
        texto = R.resumo(resultados, vigia)
        (p.parent / "resumo.txt").write_text(texto, encoding="utf-8")
        print(texto)
        print(f"página: {p}")
        if "--abrir" in args and hasattr(os, "startfile"):
            os.startfile(p)         # Windows: abre no navegador padrão
        return 0
    if cmd == "ficha":
        if not args:
            print("uso: python -m forge lab ficha <mob>")
            return 2
        r = C.contar(args[0])
        f = r.ficha
        print(f"{f.nome} ({f.id}) · {r.contrato.patamar} · vida {f.vida:g} · dano {f.dano:g} · persegue "
              f"{f.perseguicao * 20:.2f} b/s · vida de referência {r.vida_ref:.0f}")
        for g in f.golpes:
            print(f"  {g.nome:14s} fases {g.fases} faixa {g.faixa[0]:g}–{g.faixa[1]:g} preparo {g.preparo} "
                  f"recuperação {g.recuperacao} recarga {g.recarga_global}")
            for i in g.impactos:
                print(f"      #{i.indice} t{i.tick} alcance {i.alcance:.2f} dano {i.dano:.1f} empurrão {i.knock:g} -> "
                      f"real {i.empurrao_real:.2f}, voa {i.voo.final:.1f} b")
        for a in r.achados:
            print(f"  {a.nivel:5s} {a.checagem} {a.texto}")
        return 0
    if cmd == "corpo":
        return _corpo(args)
    if cmd == "velocidade":
        return _velocidade(args)
    if cmd == "arena":
        return _arena(args)
    if cmd == "determinismo":
        return _determinismo(args)
    if cmd == "cerebro":
        return _cerebro(args)
    if cmd == "armas":
        return _armas(args)
    if cmd == "variantes":
        return _variantes(args)
    if cmd == "golpes":
        return _golpes(args[1:])
    if cmd == "balanco":
        from .balanco import cmd as BC
        return BC.main(args)
    if cmd == "servidor":
        return _servidor()
    if cmd == "foto":
        from . import foto as F
        cena = next((a for a in args if not a.startswith("-")), "campeao_fim")
        if any(c not in F.CENAS for c in cena.split(",")):
            print("cenas:", ", ".join(F.CENAS))
            return 2
        print("\n".join(str(p) for p in F.rodar(cena, "--shaders" in args)))
        return 0
    if cmd == "salao":
        from . import arenas as A
        print("\n".join(str(p) for p in A.escrever_funcoes()))
        return 0
    if cmd == "calc":
        return _calc(args)
    print(__doc__)
    return 2


def _calc(args: list[str]) -> int:
    from . import calc as K
    build = _opcao(args, "--build") or "mage"
    proposta = _opcao(args, "--proposta")
    niveis = [int(n) for n in (_opcao(args, "--niveis") or "5,10,15,20").split(",")]
    alvos = int(_opcao(args, "--alvos") or 1)
    variante = _opcao(args, "--variante") or "referencia"
    rs = K.calcular(build, proposta, niveis, alvos, variante)
    nome = f"{build}" + (f"-{proposta}" if proposta else "") + (f"-{alvos}alvos" if alvos > 1 else "")
    titulo = (f"Calculadora: build {build}, " + (f"proposta {proposta}" if proposta else "números do JSON")
              + (f", {alvos} alvos" if alvos > 1 else ""))
    texto = K.resumo(rs, titulo)
    p = K.pagina(rs, titulo, nome)
    (p.parent / "resumo.txt").write_text(texto, encoding="utf-8")
    print(texto)
    print(f"página: {p}")
    if "--abrir" in args and hasattr(os, "startfile"):
        os.startfile(p)
    return 0


def _opcao(args: list[str], nome: str) -> str | None:
    return args[args.index(nome) + 1] if nome in args and args.index(nome) + 1 < len(args) else None


def _corpo(args: list[str]) -> int:
    from . import conformidade as K
    from . import corpo as RC
    from . import servidor as S
    so = _opcao(args, "--so")
    ids = so.split(",") if so else None
    feitos = [r.id for r in RC.escrever(so=ids)]
    servidor = S.ServidorLab()
    servidor.ligar()
    try:
        if "--cliente" in args:
            codigo = S.rodar_cliente(feitos)
            print(f"cliente de laboratório: saiu com {codigo}")
        for rid in feitos:
            alvo = K.RASTROS / f"{rid}.bot.jsonl"
            if alvo.exists():
                alvo.unlink()
        print(servidor.cmd("lab corpo bot " + " ".join(feitos)).strip())
        servidor.esperar_passadas()
    finally:
        servidor.desligar()
    _, texto, pagina = K.rodar(feitos)
    print(texto)
    print(f"página: {pagina}")
    if "--abrir" in args and hasattr(os, "startfile"):
        os.startfile(pagina)
    return 0


def _velocidade(args: list[str]) -> int:
    import json
    import time
    from . import servidor as S
    nomes = [a for a in args if not a.startswith("--") and a != _opcao(args, "--lutas")]
    mob = nomes[0] if nomes else "oldstories:wolf"
    lutas = [int(n) for n in (_opcao(args, "--lutas") or "1,8,32").split(",")]
    arquivo = S.LAB / "velocidade.jsonl"
    antes = len(arquivo.read_text(encoding="utf-8").splitlines()) if arquivo.exists() else 0
    servidor = S.ServidorLab()
    servidor.ligar()
    try:
        for n in lutas:
            servidor.cmd(f"lab velocidade {n} 2400 {mob}")
            while "parada" not in servidor.cmd("lab estado"):
                time.sleep(1.0)
    finally:
        servidor.desligar()
    for linha in arquivo.read_text(encoding="utf-8").splitlines()[antes:]:
        r = json.loads(linha)
        print(f"{r['mob']} · {r['lutas']} luta(s): {r['tps']:.0f} ticks/s ({r['vezes_tempo_real']:.0f}x o tempo real)")
    return 0


def _arena(args: list[str]) -> int:
    from . import lote as L
    from . import relatorio_arena as RA
    valores = {_opcao(args, o) for o in ("--arenas", "--bots", "--sementes", "--lote")}
    mobs = [a for a in args if not a.startswith("--") and a not in valores] or None
    nome = _opcao(args, "--lote") or ("f3" if not mobs else "arena-" + "-".join(mobs))
    if "--so-relatorio" not in args:
        arenas = (_opcao(args, "--arenas") or "").split(",") if _opcao(args, "--arenas") else None
        bots = (_opcao(args, "--bots") or "").split(",") if _opcao(args, "--bots") else None
        L.montar(nome, mobs=mobs, arenas=arenas, bots=bots, sementes=int(_opcao(args, "--sementes") or 5))
        print(L.rodar(nome))
    pagina, texto = RA.gerar(nome)
    print(texto)
    print(f"página: {pagina}")
    if "--abrir" in args and hasattr(os, "startfile"):
        os.startfile(pagina)
    return 0


def _cerebro(args: list[str]) -> int:
    from . import lote as L
    from . import mobs_teste as T
    from . import quadros as Q
    from . import armas as AR
    from . import relatorio_cerebro as RC
    opcoes = ("--niveis", "--estilos", "--pontos", "--sementes", "--lote", "--arenas", "--classe", "--variante",
              "--arma")
    valores = {_opcao(args, o) for o in opcoes}
    mobs = [a for a in args if not a.startswith("--") and a not in valores] or None
    nome = _opcao(args, "--lote") or ("f4" if not mobs else "cerebro-" + "-".join(mobs))
    if "--so-relatorio" not in args:
        lista = lambda o: _opcao(args, o).split(",") if _opcao(args, o) else None
        todos = mobs is None
        L.montar_f4(nome, mobs=mobs or (Q.todos() + ["lab_parado", "lab_inescapavel"]), arenas=lista("--arenas"),
                    niveis=lista("--niveis"), estilos=lista("--estilos") or ["kiter", "esquivador"],
                    pontos=lista("--pontos") or ["favoravel", "meio", "desfavoravel"],
                    sementes=int(_opcao(args, "--sementes") or 5), autoconsistencia=8 if todos else 0,
                    classe=_opcao(args, "--classe") or "elementalist",
                    variante=_opcao(args, "--variante") or "referencia",
                    arma=AR.uma(_opcao(args, "--arma")) if _opcao(args, "--arma") else None)
        print(L.rodar(nome))
    pagina, texto = RC.gerar(nome)
    print(texto)
    print(f"página: {pagina}")
    if "--abrir" in args and hasattr(os, "startfile"):
        os.startfile(pagina)
    return 0


ARMAS = ["ferro"]                        # conjunto de conjuntos_armas.json
MOBS_ARMAS = ["wolf", "mud_boar", "corrupted_wolf", "stubble_reaper", "tower_gargoyle"]


def _armas(args: list[str]) -> int:
    """O golpe básico de cada arma (COMBATE_CORPO_A_CORPO 15.7): o guerreiro de referência com qualquer arma (armas.py)
    contra cada mob, só o golpe básico; a tabela compara tempo, vitória e vida perdida por arma e estilo."""
    from . import armas as AR
    from . import lote as L
    from . import relatorio_armas as RA
    opcoes = ("--armas", "--niveis", "--estilos", "--sementes", "--lote", "--variante")
    valores = {_opcao(args, o) for o in opcoes}
    mobs = [a for a in args if not a.startswith("--") and a not in valores] or MOBS_ARMAS
    nome = _opcao(args, "--lote") or "armas"
    lista = lambda o, d: _opcao(args, o).split(",") if _opcao(args, o) else d
    if "--listar" in args:
        for item, fam in AR.disponiveis().items():
            print(f"  {item.removeprefix('oldstories:'):24s} {fam}")
        print("conjuntos: " + "; ".join(f"{k} = {', '.join(v)}" for k, v in AR.conjuntos().items()))
        return 0
    if "--so-relatorio" not in args:
        try:
            armas = AR.resolver(lista("--armas", ARMAS))
            L.montar_armas(nome, mobs, armas, lista("--niveis", ["medio"]), lista("--estilos", ["kiter", "colado"]),
                           sementes=int(_opcao(args, "--sementes") or 3),
                           variante=_opcao(args, "--variante") or "referencia")
        except AR.ArmaInvalida as e:
            print(f"erro: {e}")
            return 2
        print(L.rodar(nome))
    print(RA.gerar(nome))
    return 0


def _golpes(args: list[str]) -> int:
    """Os golpes do jogador (corpo a corpo): quadros, razões de DPS e a janela de cada mob pedido."""
    from . import golpes as G
    print(G.texto())
    for aviso in G.avisos():
        print("aviso lab:", aviso)
    for mob in [a for a in args if not a.startswith("--")]:
        print(f"\nJanela do corpo a corpo contra {mob} (ticks parado depois do golpe; golpes de cada família que cabem):")
        for j in G.janela(mob):
            cabe = ", ".join(f"{k} {v}" for k, v in sorted(j["cabe"].items()))
            print(f"  {j['golpe']:14s} {j['parado']:3d} ticks, do alcance {j['gap']:.1f}: {cabe}")
    return 0


def _variantes(args: list[str]) -> int:
    from . import relatorio_variantes as RV
    from . import variantes as V
    valores = {_opcao(args, o) for o in ("--lote", "--sementes")}
    mobs = [a for a in args if not a.startswith("--") and a not in valores] or None
    nome = _opcao(args, "--lote") or "var"
    a, b = nome, f"{nome}-sem-empurrao"
    if "--so-relatorio" not in args:
        a, b = V.rodar(nome, mobs=mobs, sementes=int(_opcao(args, "--sementes") or 3))
    pagina, texto = RV.gerar(a, b)
    print(texto)
    print(f"página: {pagina}")
    if "--abrir" in args and hasattr(os, "startfile"):
        os.startfile(pagina)
    return 0


def _determinismo(args: list[str]) -> int:
    from . import lote as L
    nomes = [a for a in args if not a.startswith("--") and a not in (_opcao(args, "--arena"), _opcao(args, "--bot"))]
    mob = nomes[0] if nomes else "stubble_reaper"
    arena = _opcao(args, "--arena") or "plano"
    bot = _opcao(args, "--bot") or "parado"
    ok1, t1 = L.determinismo(mob, arena, bot, 1, vezes=3)
    ok2, t2 = L.paralelo_igual(mob, arena, bot, 1)
    print(f"replay: {'ok' if ok1 else 'FALHOU'} ({t1})")
    print(f"paralelo: {'ok' if ok2 else 'FALHOU'} ({t2})")
    return 0 if ok1 and ok2 else 1


def _servidor() -> int:
    import time
    from . import arenas as A
    from . import servidor as S
    A.escrever()
    sv = S.ServidorLab()
    sv.ligar()
    print("servidor de laboratório ligado. No jogo: Multijogador > Conexão direta > 127.0.0.1:25599")
    print("  você entra como espectador e o relógio fica normal enquanto estiver lá")
    print("  /lab luta <mob> [arena] [bot] [semente]   começa uma luta (bots: inerte, parado, fujao, andarilho)")
    print("  /lab assistir                             vai até a luta que está rodando")
    print("  /lab rever <lote> <luta>                  roda de novo, igual, uma luta gravada (ex.: /lab rever f3 ...)")
    print("  /tick rate 10                             câmera lenta (20 = normal)")
    print("Ctrl+C aqui desliga o servidor.")
    try:
        while S.rcon_pronto():      # sai sozinho se alguém desligar o servidor (lab parar, /stop)
            time.sleep(2.0)
    except KeyboardInterrupt:
        pass
    finally:
        sv.desligar()
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
