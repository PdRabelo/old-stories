"""python -m forge lab balanco <comando>

    base [mob ...]        a linha de base: todo mob (ou os pedidos) × persona × nível de habilidade
    restrito [mob ...]    o jogo restrito: cada skill sozinha, cada uma de fora, sem esquiva, bloqueio, andar, combo
    ver                   só o diagnóstico de um lote já rodado
    personas [nivel]      o que cada persona leva no nível (atributos, ranks, dano de cada skill)
    aplicar               põe os números de numeros.json nos JSON do mod (depois de rodar uma forja, por exemplo)

    --lote NOME  --personas a,b  --niveis novato,medio,bom  --sementes N  --arena A  --contra LOTE (antes e depois)
    --restritos A,B (lotes do jogo restrito na página)  --nota "texto" (um aviso no alto da página)
    --tipos so,sem,corpo  --abrir
"""
from __future__ import annotations

import os


def _op(args, nome, padrao=None):
    return args[args.index(nome) + 1] if nome in args and args.index(nome) + 1 < len(args) else padrao


OPCOES = ("--lote", "--personas", "--niveis", "--sementes", "--arena", "--contra", "--restritos", "--tipos", "--nota")


def main(args: list[str]) -> int:
    from . import bateria as T
    from . import builds as B
    from . import diagnostico as D
    from . import medidas as MD
    cmd = args[0] if args and not args[0].startswith("--") else "ver"
    valores = {_op(args, o) for o in OPCOES}
    soltos = [a for a in args[1:] if not a.startswith("--") and a not in valores]
    if cmd == "personas":
        for n in [int(x) for x in soltos] or [3, 5, 8, 15]:
            print(B.texto(n))
        return 0
    if cmd == "aplicar":
        from . import numeros as N
        mudou = N.aplicar()
        print("\n".join(f"{a}  {c}: {x} -> {y}" for a, c, x, y in mudou) or "nada a mudar: o mod já está com os números do balanço")
        return 0
    lista = lambda o: _op(args, o).split(",") if _op(args, o) else None
    if cmd == "base":
        nome = _op(args, "--lote", "balanco")
        habs = None
        if lista("--niveis") or _op(args, "--sementes"):
            n = _op(args, "--sementes")
            habs = {h: int(n) if n else T.SEMENTES.get(h, 1) for h in lista("--niveis") or T.SEMENTES}
        T.rodar(nome, T.base(soltos or None, lista("--personas"), habs, _op(args, "--arena")))
    elif cmd == "restrito":
        nome = _op(args, "--lote", "restrito")
        T.rodar(nome, T.restrito(soltos or T.mobs_do_jogo(), lista("--personas"), (lista("--niveis") or ["medio"])[0],
                                 int(_op(args, "--sementes", 2)), tuple(lista("--tipos") or ("so", "sem", "corpo"))))
    elif cmd == "ver":
        nome = _op(args, "--lote", soltos[0] if soltos else "balanco")
    else:
        print(__doc__)
        return 2
    ms = MD.lote(nome)
    print(D.texto(ms))
    if cmd == "restrito":
        return 0
    from . import relatorio as R
    pagina = R.gerar(nome, ms, _op(args, "--contra"), lista("--restritos"), _op(args, "--nota"))
    print(f"\npágina: {pagina}")
    if "--abrir" in args and hasattr(os, "startfile"):
        os.startfile(pagina)
    return 0
