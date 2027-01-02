"""As luzes da estrada (docs/LUGAR_METODO.md, "A noite"): acendem onde o caminho está escuro, e não a cada tantos blocos.

`vegetacao/luzes.yaml`:

    trechos:
      - {id: rua, marca: ia0001, escuro: 7, tipos: {lanterna_junco: 3, candeia: 2, caracol: 1}}

  marca    a estrada ou trilha da mesa por onde a linha vai (ou `linha: [[x, z], ...]`); `de` e `ate`, de 0 a 1, pegam só um pedaço dela
  escuro   quantos blocos seguidos de breu o trecho aguenta; passou disso, entra uma luz. Estrada que não está na lista fica escura de propósito
  tipos    o peso de cada peça. Nunca a mesma das duas luzes vizinhas, e cada uma com o seu entorno: a pedra com seixo, a de junco perto da água, o caracol na rocha

Por que existe. Um passo fixo põe lanterna embaixo de janela acesa e deixa o resto igual: a estrada da capital tinha uma flor vermelha a cada 19 blocos, e de noite o usuário
andou no escuro entre elas (2027-01-02). Aqui a conta vê tudo o que já brilha em volta (casa, cena, planta) e só completa o que falta.

`medir` é a régua: o maior trecho em breu de uma linha. Breu é luz de bloco abaixo de 3 no chão do caminho.
"""

from __future__ import annotations

import math

import numpy as np

from ..obra.kit import Obra, S, papel

BREU = 3
TIPOS = {"marco": 3, "candeia": 3, "lanterna_junco": 3, "caracol": 2, "jarro": 2}            # {peça: quantos desenhos entram na estrada}
PESOS = {"marco": 3, "candeia": 3, "lanterna_junco": 2, "caracol": 1.5, "jarro": 1}


def linha_de(v, trecho) -> np.ndarray:
    """Os pontos do trecho, um por bloco."""
    pontos = trecho.get("linha")
    if pontos is None:
        pontos = next((m["pontos"] for m in v.marcas if isinstance(m, dict) and m.get("id") == trecho.get("marca")), None)
    if not pontos or len(pontos) < 2:
        return np.zeros((0, 2))
    p = np.asarray(pontos, float)
    s = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(p, axis=0).T))])
    a, b = s[-1] * float(trecho.get("de", 0)), s[-1] * float(trecho.get("ate", 1))
    t = np.arange(a, b + 0.5, 1.0)
    return np.c_[np.interp(t, s, p[:, 0]), np.interp(t, s, p[:, 1])]


def acesas(c, pecas, caixa, folga: int = 16) -> list:
    """[(x, y, z, luz)] de tudo que brilha perto da caixa: os blocos das peças e as plantas do chão."""
    from ..obra.inspetor import Formas
    x0, z0, x1, z1 = caixa[0] - folga, caixa[1] - folga, caixa[2] + folga, caixa[3] + folga
    f, vistos, out = Formas(None), {}, []
    for bl in pecas:
        for (x, y, z), s in bl.items():
            if x0 <= x <= x1 and z0 <= z <= z1:
                n = vistos.get(s)
                if n is None:
                    n = vistos[s] = f.luz(s)
                if n > 1:
                    out.append((x, y, z, n))
    tz, tx = c.y.shape
    sl = (slice(max(z0, 0), min(z1, tz)), slice(max(x0, 0), min(x1, tx)))
    for i, nome in enumerate(c.plantas):
        n = f.luz(S(nome.split(":", 1)[1])) if nome.startswith("minecraft:") else f.luz_mod.get(nome, 0) if nome else 0
        if n > 1:
            out += [(k + sl[1].start, int(c.y[j + sl[0].start, k + sl[1].start]) + 1, j + sl[0].start, n) for j, k in np.argwhere(c.planta[sl] == i).tolist()]
    return out


def clareza(linha, chao, luzes) -> np.ndarray:
    """A luz de bloco no chão de cada ponto da linha, sem contar sombra de parede: a maior de `luz - distância`. chao(x, z) -> y."""
    out = np.zeros(len(linha))
    if not len(luzes):
        return out
    L = np.asarray(luzes, float)
    for k, (x, z) in enumerate(linha):
        y = chao(int(round(x)), int(round(z))) + 1
        out[k] = max(0.0, float((L[:, 3] - np.abs(L[:, 0] - x) - np.abs(L[:, 1] - y) - np.abs(L[:, 2] - z)).max()))
    return out


def breu(luz) -> tuple[int, int]:
    """(o maior trecho em breu, onde ele começa)."""
    melhor, onde, n = 0, 0, 0
    for k, q in enumerate(luz):
        n = n + 1 if q < BREU else 0
        if n > melhor:
            melhor, onde = n, k - n + 1
    return melhor, onde


def _vaga(c, linha, k, ocupado, o) -> tuple | None:
    """Um chão seco e firme ao lado do ponto k, fora da pista: (x, z, lado)."""
    tz, tx = c.y.shape
    (ax, az), (bx, bz) = linha[max(k - 2, 0)], linha[min(k + 2, len(linha) - 1)]
    n = max(math.hypot(bx - ax, bz - az), 1e-6)
    ux, uz = (bx - ax) / n, (bz - az) / n
    yc = int(c.y[int(round(linha[k][1])), int(round(linha[k][0]))])
    melhor = None
    for lado in (1, -1):
        for d in (2.6, 3.4, 4.2, 5.0):
            for passo in (0, 2, -2):
                x, z = round(linha[k][0] - uz * lado * d + ux * passo), round(linha[k][1] + ux * lado * d + uz * passo)
                if not (1 <= x < tx - 1 and 1 <= z < tz - 1) or (x, z) in ocupado or c.tem_agua(x, z):
                    continue
                if min(math.hypot(x - a, z - b) for a, b in linha[max(k - 12, 0):k + 12]) < 2.2:
                    continue
                y = int(c.y[z, x])
                volta = [int(c.y[z + j, x + i]) for i, j in ((1, 0), (-1, 0), (0, 1), (0, -1))]
                if abs(y - yc) > 2 or sum(abs(v - y) > 1 for v in volta) > 1:
                    continue
                nota = abs(y - yc) * 1.2 + d * 0.35 + 2.2 * o.acaso("lado", k, lado) + sum(v != y for v in volta) * 0.4
                if melhor is None or nota < melhor[0]:
                    melhor = (nota, x, z, lado)
    return melhor and melhor[1:]


def acender(v, c, trecho: dict, luzes: list, ocupado: set) -> dict:
    """{(x, y, z): State} das luzes novas do trecho; `luzes` cresce com elas, para o próximo trecho as enxergar."""
    linha = linha_de(v, trecho)
    o = Obra(f"luz_{trecho['id']}")
    if not len(linha):
        return {}
    chao = lambda x, z: int(c.y[z, x])
    limite, pesos = int(trecho.get("escuro", 10)), {**({} if trecho.get("tipos") else PESOS), **(trecho.get("tipos") or {})}
    postas, tentou = [], set()
    antes = breu(clareza(linha, chao, luzes))[0]
    for _ in range(80):
        luz = clareza(linha, chao, luzes)
        for k in tentou:
            luz[k] = max(luz[k], BREU)                        # ali não coube: conta como resolvido, para não travar
        n, onde = breu(luz)
        if n <= limite:
            break
        meio = onde + n / 2 if n < 2 * limite + 14 else onde + limite * 0.6 + 7
        k = int(np.clip(meio + 5 * (o.acaso("treme", onde, n) - 0.5), onde, onde + n - 1))
        vaga = _vaga(c, linha, k, ocupado, o)
        if vaga is None:
            tentou |= set(range(max(k - 2, 0), min(k + 3, len(linha))))
            continue
        x, z, _ = vaga
        y = chao(x, z)
        molhado = any(c.tem_agua(x + i, z + j) for i in range(-5, 6) for j in range(-5, 6) if 0 <= x + i < c.y.shape[1] and 0 <= z + j < c.y.shape[0])
        perto = [t for *_, t in sorted((math.hypot(x - a, z - b), t) for a, b, t in postas)[:2]]
        pode = [(t, p * (2.0 if molhado and t in ("lanterna_junco", "caracol") else 1.0)) for t, p in sorted(pesos.items()) if p > 0 and t not in perto] or sorted(pesos.items())
        q = o.acaso("tipo", x, z) * sum(p for _, p in pode)
        for t, p in pode:
            q -= p
            if q <= 0:
                break
        vira = ("north", "east", "south", "west")[int(o.acaso("vira", x, z) * 4)]
        look = int(o.acaso("look", x, z) * TIPOS[t])
        s = S("oldstories:ground_pitcher", look=look, face="floor", facing=vira) if t == "jarro" else papel(t, face="floor", facing=vira, look=look)
        o.por(x, y + 1, z, s)
        ocupado.add((x, z))
        postas.append((x, z, t))
        luzes.append((x, y + 1, z, {"marco": 10, "candeia": 11, "lanterna_junco": 12, "caracol": 7, "jarro": 10}[t]))
        for i, (dx, dz) in enumerate(((1, 0), (0, 1), (-1, 0), (0, -1))):                   # a companhia: um ou dois vizinhos, nunca os quatro
            p = (x + dx, z + dz)
            if o.acaso("junto", x, z, i) > 0.4 or p in ocupado or not (0 <= p[0] < c.y.shape[1] and 0 <= p[1] < c.y.shape[0]) or chao(*p) != y or c.tem_agua(*p):
                continue
            if min(math.hypot(p[0] - a, p[1] - b) for a, b in linha) < 2.2:
                continue
            quem = "seixo" if t in ("marco", "caracol") or o.acaso("qual", *p) < 0.4 else "moita"
            o.por(p[0], y + 1, p[1], papel("seixo", face="floor", facing=vira, look=int(o.acaso("s", *p) * 5)) if quem == "seixo" else papel("moita", face="floor", facing=vira))
            ocupado.add(p)
    depois = breu(clareza(linha, chao, luzes))[0]
    print(f"  luzes {trecho['id']}: {len(postas)} ({', '.join(f'{t} {sum(u == t for *_, u in postas)}' for t in TIPOS if any(u == t for *_, u in postas))}); maior breu {antes} -> {depois}")
    return o.b


def pecas(v, c, prontas, arvores=()) -> list:
    """[(nome, blocos)] de todos os trechos; `prontas`: os blocos de cada peça já posta; `arvores`: ((x, y, z), State) das copas, que também brilham e ocupam."""
    trechos = ((v.vegetacao or {}).get("luzes") or {}).get("trechos") or []
    if not trechos:
        return []
    linhas = [q for q in (linha_de(v, t) for t in trechos) if len(q)]
    tudo = np.concatenate(linhas)
    caixa = (int(tudo[:, 0].min()), int(tudo[:, 1].min()), int(tudo[:, 0].max()) + 1, int(tudo[:, 1].max()) + 1)
    arv = {p: s for p, s in arvores if caixa[0] - 16 <= p[0] <= caixa[2] + 16 and caixa[1] - 16 <= p[2] <= caixa[3] + 16}
    prontas = [*prontas, arv]
    luzes = acesas(c, prontas, caixa)
    ocupado = set()
    for bl in prontas:
        for (x, y, z), s in bl.items():
            if caixa[0] - 8 <= x <= caixa[2] + 8 and caixa[1] - 8 <= z <= caixa[3] + 8 and c.y[z, x] - 1 < y < c.y[z, x] + 4 and s.name != "minecraft:air":
                ocupado.add((x, z))
    ocupado |= {(x + i, z + j) for x, z in ocupado for i, j in ((1, 0), (-1, 0), (0, 1), (0, -1))}
    return [(f"luz_{t['id']}", acender(v, c, t, luzes, ocupado)) for t in trechos]


def checar(veg) -> list[str]:
    erros = []
    for t in ((veg or {}).get("luzes") or {}).get("trechos") or []:
        if not t.get("id") or not (t.get("marca") or t.get("linha")):
            erros.append(f"luzes.yaml: trecho {t.get('id', '?')}: precisa de id e de marca ou linha")
        for k in t.get("tipos") or {}:
            if k not in TIPOS:
                erros.append(f"luzes.yaml: trecho {t.get('id')}: tipo '{k}' não existe (use {', '.join(TIPOS)})")
    return erros
