"""python -m historia <comando>  (rode de dentro de worldgen/)."""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from .carregar import carregar
from .catalogo import DATA, carregar_catalogo
from .problemas import ERRO

REPO = Path(__file__).resolve().parents[2]
HISTORIA = REPO / "historia"
SAIDA = REPO / "worldgen" / "out" / "historia"


def _imprimir(problemas) -> int:
    ordem = sorted(problemas, key=lambda p: (p.severidade != ERRO, p.codigo, p.onde))
    for p in ordem:
        print(p)
    n_err = sum(p.severidade == ERRO for p in problemas)
    n_av = len(problemas) - n_err
    print(f"\n{n_err} erro(s), {n_av} aviso(s)")
    return n_err


def _carregar(args):
    h = carregar(Path(args.historia))
    cat = carregar_catalogo(REPO)
    return h, cat


def cmd_verificar(args):
    from .verificar import verificar
    h, cat = _carregar(args)
    return 1 if _imprimir(verificar(h, cat)) else 0


def cmd_compilar(args):
    from .gerar import compilar, escrever
    from .verificar import verificar
    h, cat = _carregar(args)
    if _imprimir(verificar(h, cat)):
        print("compilação cancelada: corrija os erros antes")
        return 1
    comp = compilar(h, cat)
    destino = Path(args.saida)
    if args.instalar:
        destino = REPO / DATA
        escrever(comp, destino, manifesto=Path(args.historia) / "instalado.json")
        ids = h.ids or {}
        for tipo, tabela in (("quests", {**h.quests, **h.contratos}), ("npcs", h.npcs)):
            ids[tipo] = sorted(set(ids.get(tipo, [])) | set(tabela))
        (Path(args.historia) / "ids.json").write_text(json.dumps(ids, indent=1) + "\n", encoding="utf-8")
    else:
        escrever(comp, destino)
    print(f"{len(comp.arquivos)} arquivo(s) em {destino}")
    if comp.q2:
        print("\nRecursos do Q2 em uso (pedem o mod com o Q2 compilado):")
        for recurso, onde in sorted(comp.q2.items()):
            print(f"  - {recurso}: {', '.join(onde)}")
    return 0


def cmd_comparar(args):
    from .comparar import comparar
    from .gerar import compilar
    from .motor import Dados
    h, cat = _carregar(args)
    comp = compilar(h, cat)
    novo = Dados.de_arquivos(comp.arquivos)
    ref = Dados.de_pasta(Path(args.ref), so=set(comp.arquivos))
    diffs = comparar(ref, novo)
    for d in diffs:
        print("-", d)
    print(f"\n{len(diffs)} diferença(s) de comportamento entre o gerado e {args.ref}")
    return 1 if diffs else 0


def cmd_roteiros(args):
    from .gerar import compilar
    from .motor import Dados
    from .roteiros import rodar
    h, cat = _carregar(args)
    dados = Dados.de_arquivos(compilar(h, cat).arquivos)
    classe = (h.classes_iniciais or ["mage"])[0]
    falhas = 0
    for r in h.roteiros.values():
        ps = rodar(r, dados, classe)
        print(("FALHOU " if ps else "ok     ") + r.id + ("" if not ps else f": {ps[0].mensagem}"))
        falhas += bool(ps)
    return 1 if falhas else 0


def cmd_canonizar(args):
    from .canone import canonizar
    h, _ = _carregar(args)
    for c in canonizar(h, args.alvo):
        print("canônico:", c)
    return 0


def cmd_descanonizar(args):
    from .canone import descanonizar
    h, _ = _carregar(args)
    for c in descanonizar(h, args.alvo, args.motivo):
        print("não é mais canônico:", c)
    return 0


def cmd_contexto(args):
    from .contexto import contexto
    h, cat = _carregar(args)
    if args.regiao and args.regiao not in h.regioes:
        print(f"a região {args.regiao} não existe (tem: {', '.join(h.regioes)})")
        return 1
    g = args.gancho
    if g and not g.startswith("marca:"):
        g = f"marca:{g}"
    texto = contexto(h, cat, args.regiao, g)
    SAIDA.mkdir(parents=True, exist_ok=True)
    nome = f"contexto_{g.split(':', 1)[1]}.md" if g else "contexto.md"
    (SAIDA / nome).write_text(texto, encoding="utf-8")
    print(f"escrito {SAIDA / nome} ({len(texto.splitlines())} linhas)")
    return 0


def cmd_arco(args):
    from .arco import caminhos, ficha
    h, cat = _carregar(args)
    if args.arco not in h.arcos:
        print(f"o arco {args.arco} não existe (tem: {', '.join(sorted(h.arcos))})")
        return 1
    texto = ficha(h, cat, args.arco)
    nome = args.arco.replace("/", "_")
    destino = SAIDA / "arcos" / f"{nome}.md"
    destino.parent.mkdir(parents=True, exist_ok=True)
    cams = caminhos(h, cat, args.arco)
    texto += "\n## Caminhos no motor\n"
    for c in cams:
        texto += f"\n### {c.id}\n\n```yaml\n{c.yaml()}```\n"
        for q, motivo in c.pulou.items():
            texto += f"- **não jogou {q}:** {motivo}\n"
    destino.write_text(texto, encoding="utf-8")
    print(f"ficha derivada em {destino}")
    for c in cams:
        print(f"  caminho {c.id}: {len(c.passos)} passo(s)" + (f", não jogou {', '.join(c.pulou)}" if c.pulou else ""))
    if args.roteiros:
        rd = Path(args.historia) / "roteiros"
        rd.mkdir(exist_ok=True)
        for c in cams:
            p = rd / f"{c.id}.yaml"
            if p.exists() and not args.sobrescrever:
                print(f"  {p.name} já existe: não mexi (use --sobrescrever)")
                continue
            p.write_text(c.yaml(), encoding="utf-8")
            print(f"  roteiro escrito: historia/roteiros/{p.name}")
    return 0


def main(argv=None):
    ap = argparse.ArgumentParser(prog="historia", description="Modelo de história do Old Stories")
    ap.add_argument("--historia", default=str(HISTORIA), help="pasta da história (padrão: historia/ na raiz)")
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("verificar").set_defaults(f=cmd_verificar)
    c = sub.add_parser("compilar")
    c.add_argument("--saida", default=str(SAIDA))
    c.add_argument("--instalar", action="store_true", help="escreve no mod (src/main/resources/...)")
    c.set_defaults(f=cmd_compilar)
    c = sub.add_parser("comparar")
    c.add_argument("--ref", default=str(REPO / DATA))
    c.set_defaults(f=cmd_comparar)
    sub.add_parser("roteiros").set_defaults(f=cmd_roteiros)
    c = sub.add_parser("contexto", help="o que já existe, para o /quest (out/historia/contexto.md)")
    c.add_argument("--regiao")
    c.add_argument("--gancho", help="marca:<id> (ou só <id>) de um gancho da mesa")
    c.set_defaults(f=cmd_contexto)
    c = sub.add_parser("arco", help="ficha derivada e caminhos no motor de um arco (regiao/arco)")
    c.add_argument("arco")
    c.add_argument("--roteiros", action="store_true", help="escreve os caminhos em historia/roteiros/")
    c.add_argument("--sobrescrever", action="store_true")
    c.set_defaults(f=cmd_arco)
    c = sub.add_parser("canonizar", help="só o usuário")
    c.add_argument("alvo")
    c.set_defaults(f=cmd_canonizar)
    c = sub.add_parser("descanonizar", help="só o usuário")
    c.add_argument("alvo")
    c.add_argument("--motivo", required=True)
    c.set_defaults(f=cmd_descanonizar)
    args = ap.parse_args(argv)
    sys.exit(args.f(args))


if __name__ == "__main__":
    main()
