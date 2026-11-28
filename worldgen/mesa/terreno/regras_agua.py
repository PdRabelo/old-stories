"""As regras da água num lugar só (MESA_RELEVO.md, R0; explicadas em docs/MESA_PINCEIS.md, seção "água"). Os testes
da vitrine (test_mesa_e3*) e o comando rápido `python -m mesa relevo agua [caixa | id]` chamam as mesmas funções.

Cada função devolve uma lista de problemas em texto (vazia = tudo certo). `caixa` = (x0, z0, x1, z1) local limita
a checagem ao recorte que mudou; a água em si é sempre a da vitrine inteira (o nível de um rio depende do caminho
desde a nascente, então não dá para recortar a água, só o que se confere).
"""

from __future__ import annotations

import numpy as np

from .campo import Grade, dentro, normais

VAZA_MAX = 60          # colunas de água encostando em chão seco mais baixo, na vitrine inteira (emendas de corredeira)
LEVA_AMOSTRA = 40      # de quantos em quantos blocos o rio é conferido


def _na_caixa(x, z, caixa) -> bool:
    return caixa is None or (caixa[0] <= x < caixa[2] and caixa[1] <= z < caixa[3])


def leito_e_margem(h, agua, nivel_do_mar: int, caixa=None) -> list[str]:
    """Dentro de cada patamar o leito fica abaixo da água; logo fora do canal, o chão segura a água. A beira de uma
    queda (até 3 blocos de uma mudança de nível) não conta: o degrau é do chão do patamar de cima."""
    out = []
    for rio in agua.rios:
        nrm = normais(rio.centro)
        for i in range(0, len(rio.centro), LEVA_AMOSTRA):
            L = rio.nivel[i]
            x, z = rio.centro[i]
            if L < nivel_do_mar or not _na_caixa(x, z, caixa):
                continue
            if len(set(rio.nivel[max(i - 3, 0):i + 4].tolist())) > 1:
                continue
            if not h[int(z), int(x)] - 1 < L:
                out.append(f"{rio.id}: leito seco no bloco {i} ({int(x)}, {int(z)}), nível {L}")
            for lado in (1, -1):
                px, pz = rio.centro[i] + nrm[i] * lado * (rio.largura[i] / 2 + 1.5)
                if agua.nivel[int(pz), int(px)] >= L:
                    continue        # dentro de um lago: a margem está debaixo d'água
                if not h[int(pz), int(px)] - 1 >= L:
                    out.append(f"{rio.id}: margem baixa no bloco {i} ({int(px)}, {int(pz)}), nível {L}")
    return out


def escada(agua, caixa=None) -> list[str]:
    """Rio longo em escada (níveis demais para o comprimento) é córrego descendo encosta: cachoeira épica é lagoa na
    beira + salto. Rio curto (um salto) pode ter nascente, um poço no meio da queda e o pé."""
    out = []
    for r in agua.rios:
        if caixa is not None and not any(_na_caixa(x, z, caixa) for x, z in r.centro[::8]):
            continue
        n = len(np.unique(r.nivel))
        if not n < max(len(r.nivel) / 15, 4):
            out.append(f"{r.id}: degraus demais ({n} níveis em {len(r.nivel)} blocos): córrego em encosta vira "
                       f"escada; use lagoa na beira + salto")
    return out


def lagos_um_nivel(y, top, lagos, nivel_do_mar: int) -> list[str]:
    """Cada lago tem um nível só (o do contorno, ou um abaixo na beira)."""
    out = []
    g = Grade.blocos(0, 0, *y.shape[::-1])
    tem = top > y
    for lg in lagos:
        m = dentro(g, lg["contorno"]) & tem & (top >= nivel_do_mar)
        niveis = set(np.unique(top[m]).tolist())
        if not niveis <= {lg["nivel"], lg["nivel"] - 1}:
            out.append(f"{lg['id']}: a água tem os níveis {sorted(niveis)}, o lago é {lg['nivel']}")
    return out


def vazamentos(y, top, caixa=None):
    """Colunas de água que encostam em chão seco mais baixo que ela (a água escorre para fora). Devolve a máscara."""
    tem = top > y
    vaza = np.zeros_like(tem)
    for dz, dx in ((0, 1), (0, -1), (1, 0), (-1, 0)):
        yt, tt = np.roll(y, (dz, dx), (0, 1)), np.roll(top, (dz, dx), (0, 1))
        vaza |= tem & (yt < top) & ~(tt > yt)
    vaza[:2], vaza[-2:], vaza[:, :2], vaza[:, -2:] = False, False, False, False
    if caixa is not None:
        m = np.zeros_like(vaza)
        m[max(int(caixa[1]), 0):int(caixa[3]), max(int(caixa[0]), 0):int(caixa[2])] = True
        vaza &= m
    return vaza


def y_e_topo_aproximados(h, agua, nivel_do_mar: int):
    """O bloco de chão e o topo da água por coluna, sem o pacote (a conta do jogo arredonda parecido)."""
    y = (np.ceil(h - 0.5) - 1).astype(np.int64)
    nivel = np.where(np.isfinite(agua.nivel), agua.nivel, -np.inf)
    top = np.maximum(nivel, nivel_do_mar - 1)
    top = np.where(top > y, top, -10_000).astype(np.int64)
    return y, top


def checar(h, agua, lagos, nivel_do_mar: int, caixa=None) -> list[str]:
    """Todas as regras, rápido (y e topo aproximados). Os testes da vitrine usam o chão do pacote (mais exato)."""
    y, top = y_e_topo_aproximados(h, agua, nivel_do_mar)
    out = leito_e_margem(h, agua, nivel_do_mar, caixa) + escada(agua, caixa)
    out += lagos_um_nivel(y, top, [lg for lg in lagos if caixa is None or any(
        _na_caixa(x, z, caixa) for x, z in lg["contorno"])], nivel_do_mar)
    vz = vazamentos(y, top, caixa)
    if vz.sum():
        zz, xx = np.nonzero(vz)
        pts = ", ".join(f"({x}, {z})" for x, z in list(zip(xx, zz))[:6])
        lim = VAZA_MAX if caixa is None else 0
        if vz.sum() > lim:
            out.append(f"{int(vz.sum())} coluna(s) de água encostam em chão seco mais baixo (aprox.): {pts}"
                       + (" ..." if vz.sum() > 6 else ""))
    return out
