"""As regras da água num lugar só (MESA_RELEVO.md, R0; explicadas em docs/MESA_PINCEIS.md, seção "água"). Os testes
da vitrine (test_mesa_e3*) e o comando rápido `python -m mesa relevo agua [caixa | id]` chamam as mesmas funções.

Cada função devolve uma lista de problemas em texto (vazia = tudo certo). `caixa` = (x0, z0, x1, z1) local limita
a checagem ao recorte que mudou; a água em si é sempre a da vitrine inteira (o nível de um rio depende do caminho
desde a nascente, então não dá para recortar a água, só o que se confere).
"""

from __future__ import annotations

import numpy as np

from .agua import PATAMAR_MIN, _corridas
from .campo import Grade, dentro, normais

VAZA_MAX = 60          # colunas de água encostando em chão seco mais baixo, na vitrine inteira
LEVA_AMOSTRA = 40      # de quantos em quantos blocos o rio é conferido


def _na_caixa(x, z, caixa) -> bool:
    return caixa is None or (caixa[0] <= x < caixa[2] and caixa[1] <= z < caixa[3])


def leito_e_margem(h, agua, nivel_do_mar: int, caixa=None) -> list[str]:
    """Dentro de cada patamar há água atravessando o canal (pedra e ilha não podem fechar o rio); logo fora do
    canal, o chão segura a água. A beira de uma queda (até 3 blocos de uma mudança de nível) não conta: o degrau
    é do chão do patamar de cima."""
    out = []
    nz, nx = h.shape
    for rio in agua.rios:
        nrm = normais(rio.centro)
        for i in range(0, len(rio.centro), LEVA_AMOSTRA):
            L = rio.nivel[i]
            x, z = rio.centro[i]
            if L < nivel_do_mar or not _na_caixa(x, z, caixa) or not (0 <= x < nx and 0 <= z < nz):
                continue
            if len(set(rio.nivel[max(i - 3, 0):i + 4].tolist())) > 1:
                continue
            ts = np.arange(-rio.meia_d[i] - 1, rio.meia_e[i] + 1.01, 0.5)
            pts = rio.centro[i] + nrm[i] * ts[:, None]
            px, pz = np.clip(pts[:, 0].astype(int), 0, nx - 1), np.clip(pts[:, 1].astype(int), 0, nz - 1)
            if not (np.isfinite(agua.nivel[pz, px]) & (agua.nivel[pz, px] >= L)).any():
                out.append(f"{rio.id}: leito seco no bloco {i} ({int(x)}, {int(z)}), nível {L}")
            for lado, meia in ((1, rio.meia_e[i]), (-1, rio.meia_d[i])):
                segura = False
                for folga in (1.0, 1.8, 2.6, 3.4):          # há uma borda: bloco no nível, ou água (lago, poço)
                    px, pz = rio.centro[i] + nrm[i] * lado * (meia + folga)
                    if not (0 <= px < nx and 0 <= pz < nz):     # a margem está fora da vitrine: nada a conferir
                        segura = True
                        break
                    segura |= bool(agua.nivel[int(pz), int(px)] >= L
                                   or np.ceil(h[int(pz), int(px)] - 0.5) - 1 >= L)
                if not segura:
                    out.append(f"{rio.id}: margem baixa no bloco {i} ({int(px)}, {int(pz)}), nível {L}")
    return out


def escada(agua, caixa=None) -> list[str]:
    """Poço curto no meio do caminho, entre duas quedas, é escada de pocinhas."""
    out = []
    for r in agua.rios:
        if caixa is not None and not any(_na_caixa(x, z, caixa) for x, z in r.centro[::8]):
            continue
        cs = _corridas(r.nivel, r.dentro)
        curtos = [(cs[q][0], cs[q][1] - cs[q][0]) for q in range(1, len(cs) - 1)
                  if not (cs[q][3] or cs[q + 1][3] or cs[q - 1][3]) and cs[q][1] - cs[q][0] < PATAMAR_MIN]
        if curtos:
            out.append(f"{r.id}: escada de pocinhas, patamares curtos nos blocos " +
                       ", ".join(f"{a} ({c} de comprimento)" for a, c in curtos[:6]))
    return out


_VIZ = ((0, 1), (0, -1), (1, 0), (-1, 0))


def encontros(agua, caixa=None) -> list[str]:
    """Duas águas encostadas em níveis diferentes só podem ser uma queda: do mesmo rio (de uma amostra para outra
    perto) ou na boca de um rio que cai ou nasce ali. O resto é encontro em alturas diferentes."""
    nivel, dono, am = agua.nivel, agua.dono, agua.amostra
    nl = len(agua.donos) - len(agua.rios)
    perto = []                                       # por rio: amostras numa boca ou no começo dele
    for r in agua.rios:
        m = np.zeros(len(r.centro) + 1, bool)
        for i in np.nonzero(np.diff(r.nivel))[0]:
            m[max(i - 14, 0):i + 18] = True
        m[:12] = True
        perto.append(m)
    ruins: dict = {}
    for dz, dx in ((0, 1), (1, 0)):
        a = (slice(0, nivel.shape[0] - dz), slice(0, nivel.shape[1] - dx))
        b = (slice(dz, None), slice(dx, None))
        m = (dono[a] >= 0) & (dono[b] >= 0) & (nivel[a] != nivel[b])
        for j, i in zip(*(c.tolist() for c in np.nonzero(m))):
            if not _na_caixa(i, j, caixa):
                continue
            d1, d2, k1, k2 = int(dono[j, i]), int(dono[j + dz, i + dx]), int(am[j, i]), int(am[j + dz, i + dx])
            if d1 == d2 and k1 >= 0 and abs(k1 - k2) <= 14:
                continue
            if any(d >= nl and perto[d - nl][k] for d, k in ((d1, k1), (d2, k2))):
                continue
            chave = tuple(sorted((agua.donos[d1], agua.donos[d2])))
            ruins.setdefault(chave, []).append((i, j, int(nivel[j, i]), int(nivel[j + dz, i + dx])))
    return [f"encontro em alturas diferentes: {c[0]} e {c[1]}, {len(v)} coluna(s), ex. ({v[0][0]}, {v[0][1]}) "
            f"níveis {v[0][2]} e {v[0][3]}" for c, v in sorted(ruins.items())]


def bocas(h, agua, caixa=None) -> list[str]:
    """Toda queda tem a frente aberta: colunas da água de cima encostadas em coluna cujo bloco, na altura delas,
    é ar (a mesma conta que faz o jogo mandar a água correr, MapWaterFeature). Devolve as quedas tapadas."""
    nivel = np.where(np.isfinite(agua.nivel), agua.nivel, -1e9)
    gy = np.ceil(h - 0.5) - 1
    nl = len(agua.donos) - len(agua.rios)
    out = []
    for q, r in enumerate(agua.rios):
        for iq, alt in r.quedas:
            x, z = r.centro[iq]
            if not _na_caixa(x, z, caixa) or r.dentro[min(iq + 1, len(r.centro) - 1)]:
                continue
            L = r.nivel[iq]
            rr = int(max(r.meia_e[iq], r.meia_d[iq]) + 10)
            sl = (slice(max(int(z) - rr, 0), int(z) + rr), slice(max(int(x) - rr, 0), int(x) + rr))
            cima = (agua.dono[sl] == nl + q) & (nivel[sl] == L)
            ar = (gy[sl] < L) & (nivel[sl] < L)
            viz = np.zeros_like(ar)
            for dz, dx in _VIZ:
                viz |= np.roll(ar, (dz, dx), (0, 1))
            viz[0], viz[-1], viz[:, 0], viz[:, -1] = False, False, False, False
            n = int((cima & viz).sum())
            if n < 3:
                out.append(f"{r.id}: queda de {alt} no bloco {iq} ({int(x)}, {int(z)}) tapada "
                           f"({n} coluna(s) abertas)")
    return out


def fozes(agua, nivel_do_mar: int, caixa=None) -> list[str]:
    """Todo rio acaba em alguma água: dentro de um lago ou de outro rio, ou no mar."""
    out = []
    for r in agua.rios:
        x, z = r.centro[-1]
        if r.id.startswith("marca_"):
            continue                    # o traço do usuário acaba onde ele quis
        if _na_caixa(x, z, caixa) and not r.dentro[-8:].any() and r.nivel[-1] >= nivel_do_mar:
            out.append(f"{r.id}: foz solta em ({int(x)}, {int(z)}), nível {int(r.nivel[-1])}: o rio não chega a água "
                       f"nenhuma (estenda o último ponto até dentro de quem recebe)")
    return out


PLACA_MAX = 16


def placas(h, agua, caixa=None) -> list[str]:
    """Coluna de água funda demais é placa pendurada numa face (água posta onde o chão já tinha caído)."""
    gy = np.ceil(h - 0.5) - 1
    m = (agua.dono >= 0) & (np.where(agua.dono >= 0, agua.nivel, 0) - gy > PLACA_MAX)
    if caixa is not None:
        c = np.zeros_like(m)
        c[max(int(caixa[1]), 0):int(caixa[3]), max(int(caixa[0]), 0):int(caixa[2])] = True
        m &= c
    if not m.any():
        return []
    z, x = np.nonzero(m)
    return [f"{int(m.sum())} coluna(s) com mais de {PLACA_MAX} blocos de água, ex. ({x[0]}, {z[0]})"]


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
    out += encontros(agua, caixa) + bocas(h, agua, caixa) + placas(h, agua, caixa)
    out += fozes(agua, nivel_do_mar, caixa)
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
