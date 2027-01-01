"""python -m forge lab balanco <comando>

    base [mob ...]        a linha de base: todo mob (ou os pedidos) × persona × nível de habilidade
    restrito [mob ...]    o jogo restrito: cada skill sozinha, cada uma de fora, sem esquiva, bloqueio, andar, combo
    chefe <mob>           a bateria de um chefe com fases (BALANCO_COMBATE 9) e a ficha: golpe a golpe, fase a fase, o parceiro
    armas [mob ...]       a mesma build com cada arma: qual bate mais e qual bate menos (BALANCO_COMBATE 10.3)
    compara A B           dois lotes da linha de base lado a lado: duração, vitória e vida perdida
    ver                   só o diagnóstico de um lote já rodado
    personas [nivel]      o que cada persona leva no nível (atributos, ranks, dano de cada skill)
    aplicar               põe os números de numeros.json nos JSON do mod (depois de rodar uma forja, por exemplo)

    --lote NOME  --personas a,b  --niveis novato,medio,bom  --sementes N  --arena A  --contra LOTE (antes e depois)
    --restritos A,B (lotes do jogo restrito na página)  --nota "texto" (um aviso no alto da página)
    --tipos so,sem,corpo  --abrir  --refino N (todas as armas em +N; docs/REFINO.md)  --armadura simples|aco|nivel|melhor (REFINO.md 6.2)
    chefe: --partes principais,extras,niveis,oraculo,variantes  --variantes a,b (variantes_mob.json)  --ver (só a ficha e a página)
           --contra LOTE (antes)  --achados ARQ (um achado por linha, no alto da página)
"""
from __future__ import annotations

import os


def _op(args, nome, padrao=None):
    return args[args.index(nome) + 1] if nome in args and args.index(nome) + 1 < len(args) else padrao


def _linhas(arq: str | None) -> list[str] | None:
    """Um arquivo de texto, um achado por linha."""
    from pathlib import Path
    return [x.strip() for x in Path(arq).read_text(encoding="utf-8").splitlines() if x.strip()] if arq else None


OPCOES = ("--lote", "--personas", "--niveis", "--sementes", "--arena", "--contra", "--restritos", "--tipos", "--nota",
          "--partes", "--variantes", "--achados", "--refino", "--armadura")


def main(args: list[str]) -> int:
    from . import bateria as T
    from . import builds as B
    from . import diagnostico as D
    from . import medidas as MD
    cmd = args[0] if args and not args[0].startswith("--") else "ver"
    valores = {_op(args, o) for o in OPCOES}
    B.REFINO, B.ARMADURA = int(_op(args, "--refino", 0)), _op(args, "--armadura", "")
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
    if cmd == "chefe":
        from . import chefe as C
        mob = soltos[0] if soltos else "fallen_champion"
        nome = _op(args, "--lote", "chefe")
        if "--ver" not in args:
            partes = {"partes": tuple(lista("--partes"))} if lista("--partes") else {}
            T.rodar(nome, T.chefe(mob, _op(args, "--arena") or T.encontro(mob).get("arena", "pilares"), variantes=lista("--variantes"),
                                  personas=lista("--personas"), **partes))
        C.main(nome)
        from . import relatorio_chefe as RC
        pagina = RC.gerar(nome, _op(args, "--contra"), _linhas(_op(args, "--achados")))
        print(f"\npágina: {pagina}")
        if "--abrir" in args and hasattr(os, "startfile"):
            os.startfile(pagina)
        return 0
    if cmd == "armas":
        from . import armas as AM
        nome = _op(args, "--lote", "armas")
        if "--ver" not in args:
            T.rodar(nome, AM.lutas(soltos))
        print(AM.texto(MD.lote(nome)))
        return 0
    if cmd == "compara":
        from . import armas as AM
        print(AM.comparar(MD.lote(soltos[0]), MD.lote(soltos[1])))
        return 0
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
