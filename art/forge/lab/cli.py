"""python -m forge lab <comando> ...   (da pasta art/; docs/LAB_COMBATE.md)

  conta [<mob> ...] [--abrir]   a conta (F1): checagens de coerência de cada mob (todos se nenhum), a página
                                art/forge/out/lab/conta/index.html e o resumo para o agente (resumo.txt)
  ficha <mob>                   os quadros e os achados de um mob no terminal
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
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
