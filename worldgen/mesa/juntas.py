"""As leis da junta: a peça que só existe ligada a outra, no lugar montado (ver leis.py, que as chama junto com as quatro primeiras).

Saíram da vistoria de 2027-01-02, feita a pé pelo usuário: cada uma é um defeito que passou pelas outras leis porque **cada bloco estava no lugar
certo**, e o erro era o encontro.

- **ponta**: o fio estendido (varal, corda, corrente deitada) acaba em alguma coisa dos dois lados. O poste que a obra vizinha apagou aparece aqui;
- **emenda**: a peça de várias partes mostra a parte certa: o pé embaixo, a ponta em cima, o meio no meio. Vara sobre vara com três pontas não é uma
  vara. Vale para a canoa: proa, meios e popa na mesma linha;
- **par**: duas portas lado a lado abrem para fora uma da outra: a dobradiça vai no batente, nunca no meio do vão;
- **cerca**: a cerca que vira a quina se liga. Duas pontas na diagonal, sem nada entre elas, são um buraco que se vê e por onde se passa;
- **barranco**: terra que alguém pôs não fica em pé, nua, dois blocos acima do chão, nem sobra como um cubo solto: pede muro, tábua ou talude;
- **moldura**: porta a céu aberto separa alguma coisa. Se em dez passos se dá a volta nela, é um batente que sobrou;
- **rede**: rede de parede tem pano: uma largura só lê como fio solto;
- **fogo**: fogueira do jogo é fogo de chão. Como fumaça de telhado, só fechada dos quatro lados; aberta ou atrás de alçapão ela se entrega, e o bloco
  certo é o `smoke_vent` ou o `chimney_pot`.
"""

from __future__ import annotations

from collections import Counter, defaultdict
from functools import lru_cache

LEIS_DA_JUNTA = ("ponta", "emenda", "par", "cerca", "barranco", "moldura", "rede", "fogo")
NATURAL = ("arvore:", "folha:", "rocha:", "fundo_", "queda_", "")
TERRA = {"dirt", "coarse_dirt", "rooted_dirt", "farmland", "grass_block", "podzol", "mud"}
LADOS = {"north": (0, -1), "south": (0, 1), "east": (1, 0), "west": (-1, 0)}
HORARIO = {"north": "east", "east": "south", "south": "west", "west": "north"}
OPOSTO = {"north": "south", "south": "north", "east": "west", "west": "east"}
CANOA = {"oldstories:river_canoe": ((0, 6), 5)}  # {peça: (os desenhos que fecham a frente, o da popa)}; os outros são o meio
VERTICAL_LIVRE = {"willow_rope"}                # a corda de pendurar escolhe a parte pelo que pende dela (modulos.acabar)


@lru_cache(None)
def tipos() -> dict:
    """{id: tipo} das peças da forja registradas no mod."""
    import json
    from .olho.recursos import MOD_BLOCKS
    try:
        return {f"oldstories:{b['id']}": b["kind"] for b in json.loads(MOD_BLOCKS.read_text(encoding="utf-8"))["blocks"]}
    except (OSError, KeyError, ValueError):
        return {}


def parte_de(tem_menos: bool, tem_mais: bool, tipo: str) -> str:
    """A parte que a peça mostra, pelos vizinhos iguais. Coluna: menos = embaixo; viga: menos = o lado oeste ou norte."""
    if tipo == "pillar":
        return "middle" if tem_menos and tem_mais else "base" if tem_mais else "top" if tem_menos else "single"
    return "middle" if tem_menos and tem_mais else "end_a" if tem_mais else "end_b" if tem_menos else "single"


def _feito(quem: str | None) -> bool:
    return bool(quem) and not quem.startswith(NATURAL[:-1])


class Juntas:
    """Misturada ao `Juiz` (leis.py): usa `self.lg` (b, dono, chao, solo), `self.f` (formas) e `self.toca`."""

    def _e(self, p):
        return self.lg.b.get(p)

    def _vago(self, p) -> bool:
        from .leis import AR
        from .obra.inspetor import PLANTAS, curto
        s = self._e(p)
        return s is None or curto(s) in AR or curto(s) in PLANTAS or curto(s) == "light"

    def _acha(self, lei, ps, texto, quem=None):
        from .leis import Infracao
        ps = sorted(ps)
        return Infracao(lei, quem or self.lg.dono.get(ps[0], "chão"), ps[0], texto, blocos=len(ps))

    # ------------------------------------------------------------ ponta

    def _fio(self, s) -> tuple | None:
        """O rumo do fio estendido, ou None."""
        n = s.name
        if n.startswith("oldstories:willow_rope_line"):
            return (1, 0, 0) if s.get("axis") == "x" else (0, 0, 1)
        if n == "minecraft:chain" and s.get("axis") in ("x", "z"):
            return (1, 0, 0) if s.get("axis") == "x" else (0, 0, 1)
        from .obra.inspetor import _da_forja
        if n in _da_forja("sag"):
            return (1, 0, 0) if s.get("facing") in ("north", "south") else (0, 0, 1)
        return None

    def ponta(self):
        out = []
        for p, s in self.lg.b.items():
            d = self._fio(s)
            if d is None or p not in self.lg.dono:
                continue
            for k in (1, -1):
                q = (p[0] + k * d[0], p[1], p[2] + k * d[2])
                v = self._e(q)
                if v is not None and self._fio(v) == d:
                    continue                    # o fio continua
                perto = [(q[0], q[1] + dy, q[2]) for dy in (0, -1, 1)]
                if any(not self._vago(r) and self.f.caixas(self._e(r)) and self._e(r).name != "minecraft:water" for r in perto):
                    continue
                alem = self._e((q[0] + k * d[0], q[1], q[2] + k * d[2]))
                if alem is not None and alem.name in CANOA:
                    continue                    # a ponta do casco passa do bloco dela: a amarra chega nele
                out.append(self._acha("ponta", [p], f"{s.name.split(':')[1]} acaba no ar, em {q}"))
        return out

    # ------------------------------------------------------------ emenda

    def emenda(self):
        errados, out = defaultdict(list), []
        for p, s in self.lg.b.items():
            tipo = tipos().get(s.name)
            if self.lg.dono.get(p, "").startswith("arvore:"):
                continue                                        # molde repetido: o fio de uma copa que encosta no da outra não tem como mudar de ponta
            if p not in self.lg.dono or tipo not in ("pillar", "beam") or s.name.split(":")[1] in VERTICAL_LIVRE or s.get("part") is None:
                continue
            d = (0, 1, 0) if tipo == "pillar" else (1, 0, 0) if s.get("axis") == "x" else (0, 0, 1)
            igual = lambda k: (v := self._e((p[0] + k * d[0], p[1] + k * d[1], p[2] + k * d[2]))) is not None and v.name == s.name and (
                tipo == "pillar" or v.get("axis") == s.get("axis"))
            quer = parte_de(igual(-1), igual(1), tipo)
            if s.get("part") != quer and (igual(-1) or igual(1)):
                errados[self.lg.dono[p], s.name].append((p, s.get("part"), quer))
        for (quem, nome), ps in sorted(errados.items()):
            p, tem, quer = min(ps)
            out.append(self._acha("emenda", [k[0] for k in ps], f"{nome.split(':')[1]} empilhado com a parte errada ({tem}, devia ser {quer})", quem))
        return out + self._canoas()

    def _canoas(self):
        """A canoa fecha dos dois lados. Os meios e a proa apontam para a `facing`; a popa é a mesma ponta virada, com a `facing` ao contrário."""
        out = []
        for p, s in self.lg.b.items():
            if s.name not in CANOA or p not in self.lg.dono:
                continue
            proas, popa = CANOA[s.name]
            look = int(s.get("look") or 0)
            rumo = OPOSTO[s.get("facing")] if look == popa else s.get("facing")
            dx, dz = LADOS[rumo]

            def viz(k):
                v = self._e((p[0] + k * dx, p[1], p[2] + k * dz))
                if v is None or v.name != s.name:
                    return False
                return v.get("facing") == (OPOSTO[rumo] if int(v.get("look") or 0) == popa else rumo)
            if look not in proas and not viz(1):
                out.append(self._acha("emenda", [p], "canoa aberta na frente: falta a proa (look 0) ou a proa quebrada (look 6)"))
            if look != popa and not viz(-1):
                out.append(self._acha("emenda", [p], "canoa aberta atrás: falta a popa (look 5, com a facing ao contrário)"))
            if look in proas and viz(1) or look == popa and viz(-1):
                out.append(self._acha("emenda", [p], "proa ou popa no meio da canoa"))
        return out

    # ------------------------------------------------------------ par

    def par(self):
        out = []
        for p, s in self.lg.b.items():
            if not s.name.endswith("_door") or s.get("half") != "lower":
                continue
            f = s.get("facing")
            dx, dz = LADOS[HORARIO[f]]          # a da direita de quem olha para onde a porta olha
            q = (p[0] + dx, p[1], p[2] + dz)
            v = self._e(q)
            if v is None or v.name != s.name or v.get("half") != "lower" or v.get("facing") != f:
                continue
            if (s.get("hinge"), v.get("hinge")) != ("left", "right"):
                out.append(self._acha("par", [p, q], f"porta dupla com a dobradiça no meio do vão ({s.get('hinge')} e {v.get('hinge')}): a da esquerda é "
                                                     f"left, a da direita right"))
        return out

    # ------------------------------------------------------------ cerca

    def _e_cerca(self, s) -> bool:
        return s is not None and (s.name.endswith("_fence") or s.name == "oldstories:wooden_railing")

    def cerca(self):
        """Duas cercas do mesmo dono na diagonal, cada uma com a sua fileira, e nenhum dos dois cantos entre elas fechado."""
        out, visto = [], set()
        ligada = lambda p: any(self._e_cerca(self._e((p[0] + dx, p[1], p[2] + dz))) for dx, dz in LADOS.values())
        for p, s in self.lg.b.items():
            if not self._e_cerca(s) or not _feito(self.lg.dono.get(p)):
                continue
            x, y, z = p
            for dx, dz in ((1, 1), (1, -1)):
                q = (x + dx, y, z + dz)
                v = self._e(q)
                if not self._e_cerca(v) or self.lg.dono.get(q) != self.lg.dono[p] or not (ligada(p) and ligada(q)):
                    continue
                cantos = [(x + dx, y, z), (x, y, z + dz)]
                if all(self._vago(c) for c in cantos) and frozenset((p, q)) not in visto:
                    visto.add(frozenset((p, q)))
                    out.append(self._acha("cerca", [p, q], "a cerca vira a quina sem se ligar: falta o bloco do canto"))
        return out + self._quina_do_parapeito() + self._toco()

    def _queda(self, x, y, z) -> bool:
        """Ninguém fica em pé em (x, y, z): nada ali, nem nos dois blocos de baixo."""
        return all(self._vago((x, y - k, z)) or self._e((x, y - k, z)).name == "minecraft:water" for k in range(3))

    def _quina_do_parapeito(self):
        """O parapeito é uma folha de um lado só do bloco: na quina da varanda ele fecha um lado e deixa o outro aberto. Ali vai um mourão."""
        out = []
        for p, s in self.lg.b.items():
            if s.name != "oldstories:wooden_railing" or p not in self.lg.dono:
                continue
            (fx, fz), (ax, az) = LADOS[s.get("facing")], LADOS[HORARIO[s.get("facing")]]
            for k in (1, -1):
                q = (p[0] + k * ax, p[1], p[2] + k * az)
                v = self._e(q)
                if v is not None and v.name == s.name and LADOS[v.get("facing")] == (k * ax, k * az) and self._queda(q[0] + fx, q[1], q[2] + fz):
                    out.append(self._acha("cerca", [q], "a quina do parapeito fecha um lado só: ponha um mourão no canto"))
        return out

    def _toco(self):
        """A cerca que acaba a um passo de um esteio, na beira de uma queda: ligada de um lado, e do outro o vão por onde se vê que faltou."""
        out = []
        for p, s in self.lg.b.items():
            if not s.name.endswith("_fence") or not _feito(self.lg.dono.get(p)) or not self._vago((p[0], p[1] + 1, p[2])) or self._e_cerca(self._e((p[0], p[1] - 1, p[2]))):
                continue
            ligas = [d for n, d in LADOS.items() if s.get(n) == "true"]
            if len(ligas) != 1:
                continue
            (dx, dz), (x, y, z) = ligas[0], p
            q = (x - dx, y, z - dz)
            if not self._vago(q) or not self._queda(*q):
                continue
            esteio = [r for r in ((q[0] + dz, y, q[2] + dx), (q[0] - dz, y, q[2] - dx), (q[0] - dx, y, q[2] - dz)) if not self._vago(r) and self.f.caixas(self._e(r))]
            if esteio:
                out.append(self._acha("cerca", [p], f"toco de cerca: liga de um lado só, e o esteio está a um passo, em {esteio[0]}"))
        return out

    # ------------------------------------------------------------ barranco

    def barranco(self):
        """Três jeitos de a terra entregar que foi posta: em pé, dois blocos nus; servindo de alicerce à vista debaixo do que é construído; e sobrando
        sozinha, um cubo com dois lados e o topo no ar e nenhuma terra do lado."""
        from .obra.inspetor import PLANTAS, curto
        em_pe, pe, soltos = defaultdict(list), defaultdict(list), defaultdict(list)
        for p, s in self.lg.b.items():
            quem = self.lg.dono.get(p)
            if curto(s) not in TERRA or not _feito(quem):
                continue
            x, y, z = p
            volta = {d: self._e((x + d[0], y, z + d[1])) for d in LADOS.values()}
            nus = [d for d in volta if self._vago((x + d[0], y, z + d[1])) and not self._sob_teto((x + d[0], y, z + d[1]))]      # a toca por dentro é de terra mesmo
            cima = self._e((x, y + 1, z))
            posto = self.lg.solo is None or y > self.lg.solo(x, z)                       # acima do terreno: alguém pôs; no nível dele é só a pele do chão
            if posto and len(nus) >= 2 and self._vago((x, y + 1, z)) and not any(v is not None and curto(v) in TERRA | {"water", "moss_block"} for v in volta.values()):
                soltos[quem].append(p)
            if nus and cima is not None and curto(cima) not in TERRA | PLANTAS and not self._vago((x, y + 1, z)) and self.lg.dono.get((x, y + 1, z)) == quem \
                    and self.f.caixas(cima) and not curto(cima).endswith(("_carpet", "_leaves", "_log", "_wood", "roots")):
                pe[quem].append(p)
            baixo = self._e((x, y - 1, z))
            if baixo is None or curto(baixo) not in TERRA:
                continue
            if any(self._vago((x + dx, y - 1, z + dz)) and self._vago((x + dx, y, z + dz)) for dx, dz in nus):
                em_pe[quem].append((x, y - 1, z))
        out = [self._acha("barranco", ps, f"terra nua em pé, dois blocos ou mais ({len(ps)} coluna(s)): falta o muro, a tábua ou o talude", quem)
               for quem, ps in sorted(em_pe.items()) if len(ps) >= 2]
        out += [self._acha("barranco", ps, f"terra à vista fazendo de alicerce ({len(ps)} bloco(s)): desça a parede até o chão", quem)
                for quem, ps in sorted(pe.items()) if len(ps) >= 2]
        return out + [self._acha("barranco", ps, "cubo de terra solto, com o topo e dois lados à vista", quem) for quem, ps in sorted(soltos.items())]

    # ------------------------------------------------------------ moldura e rede

    def moldura(self, passos: int = 10):
        """A porta a céu aberto que não fecha nada: de um lado dela se chega ao outro, a pé, sem passar por porta nenhuma, em até `passos`."""
        out = []
        for p, s in self.lg.b.items():
            if not s.name.endswith("_door") or s.get("half") != "lower" or p not in self.lg.dono:
                continue
            (dx, dz), (x, y, z) = LADOS[s.get("facing")], p
            a, b = (x - dx, z - dz), (x + dx, z + dz)
            if self._sob_teto((a[0], y, a[1])) or self._sob_teto((b[0], y, b[1])):
                continue
            chega = self._passos(a, y, b, passos, fora=(x, z))
            if chega:
                out.append(self._acha("moldura", [p], f"porta que não fecha nada: dá-se a volta nela em {chega} passos, a céu aberto"))
        return out

    def _passos(self, de, y, ate, limite, fora) -> int:
        """Quantos passos de coluna a coluna, subindo ou descendo um bloco, sem passar por porta; 0 se não chega."""
        from collections import deque
        porta = lambda p: (q := self._e(p)) is not None and q.name.endswith("_door")              # a outra folha da porta dupla também é porta
        em_pe = lambda c, k: self._e((c[0], k - 1, c[1])) is not None and not porta((c[0], k - 1, c[1])) and not porta((c[0], k, c[1])) and self._pisa((c[0], k - 1, c[1]))
        comeco = next((k for k in (y, y - 1, y + 1, y - 2) if em_pe(de, k)), None)
        if comeco is None:
            return 0
        fila, visto = deque([(de, comeco, 0)]), {de}
        while fila:
            c, k, n = fila.popleft()
            if c == ate:
                return n
            if n == limite:
                continue
            for dx, dz in LADOS.values():
                q = (c[0] + dx, c[1] + dz)
                if q in visto or q == fora:
                    continue
                kk = next((v for v in (k, k - 1, k + 1) if em_pe(q, v)), None)
                if kk is not None:
                    visto.add(q)
                    fila.append((q, kk, n + 1))
        return 0

    def rede(self):
        """A rede pendurada na parede com uma coluna só de largura e nenhuma outra encostada."""
        out = []
        for p, s in self.lg.b.items():
            if s.name != "oldstories:fishing_net" or p not in self.lg.dono:
                continue
            dx, dz = LADOS[HORARIO[s.get("facing")]]
            if not any((v := self._e((p[0] + k * dx, p[1], p[2] + k * dz))) is not None and v.name == s.name for k in (1, -1)):
                out.append(self._acha("rede", [p], "rede de um bloco de largura na parede: lê como fio solto; faça com duas ou mais, ou tire"))
        return out

    # ------------------------------------------------------------ fogo

    def fogo(self):
        out = []
        for p, s in self.lg.b.items():
            if not s.name.endswith("campfire") or s.get("lit") == "false" or not _feito(self.lg.dono.get(p)):
                continue
            x, y, z = p
            if any(self._coberto((x, y + k, z)) for k in range(2, 12)):
                continue                        # dentro de casa, ou embaixo de um telheiro: é fogo de verdade
            chao = self.lg.solo(x, z) if self.lg.solo is not None else None
            if chao is None or y <= chao + 2:
                continue                        # no chão, à céu aberto: a fogueira de quem acampa
            abertos = [n for n, (dx, dz) in LADOS.items() if not self._tampa((x + dx, y, z + dz), (-dx, -dz))]
            if abertos:
                out.append(self._acha("fogo", [p], f"fogueira fazendo de fumaça no telhado com {len(abertos)} lado(s) à vista: feche, ou use smoke_vent "
                                                   f"ou chimney_pot"))
        return out

    def _sob_teto(self, p) -> bool:
        return any(self._coberto((p[0], p[1] + k, p[2])) for k in range(1, 9))

    def _coberto(self, p) -> bool:
        return not self._vago(p) and not self._e(p).name.endswith(("_leaves", "_trapdoor", "chain", "bars"))

    def _tampa(self, p, para) -> bool:
        """O bloco em p cobre inteira a face que olha para `para`? A escada virada cobre pelas costas; o alçapão, com grade, não."""
        s = self._e(p)
        if s is None or s.name.endswith("_trapdoor"):
            return False
        k, fim = (0, para[0]) if para[0] else (2, para[1])
        outro = 2 - k
        coberto = {(a, y) for q in self.f.caixas(s) if (q[k] <= 0.01 if fim < 0 else q[k + 3] >= 15.99)
                   for a in range(round(q[outro]), round(q[outro + 3])) for y in range(round(q[1]), round(q[4]))}
        return len(coberto) >= 250


def contar(infracoes) -> Counter:
    return Counter(i.lei for i in infracoes)
