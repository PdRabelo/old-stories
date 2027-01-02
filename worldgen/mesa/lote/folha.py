"""A folha do lote (E4b, MESA_LOTE.md seção 3, passo 7): a revisão no olho antes de existir no jogo.

  python -m mesa lote <id> folha     -> out/lotes/<id>/folha.png (e antes.png, depois.png)

O lugar inteiro no relevo de verdade (o lugar guardado), com:
- as obras do lote assentadas pelo próprio programa delas (`o.lugar`: o chão real desde o começo);
- as propostas da IA sobre o lote (cerca, muro, trilha, plantação, pasto, praça), aceitas ou ainda propostas;
- as árvores e as peças que já existem (as árvores a 3 blocos de uma obra saem, como no `construir`).

Folha: o antes e o depois lado a lado (mesma câmera), as outras 3 isométricas, a vista de cima, e por obra os
cortes de cada andar e o passeio de perto (a porta a 6 e a 16 blocos, na altura do olho).
"""

from __future__ import annotations

import time
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

from .. import distritos
from ..dados import partes_do_lote
from ..olho import folha as F
from ..olho.geometria import Montador

MARGEM = 10


def _estado_topo(nome: str):
    from osw.build.template import State
    return State.of(nome, snowy=False) if nome.endswith(("grass_block", "podzol")) else State(nome)


def cena_terreno(c, x0, z0, x1, z1) -> dict:
    """Os blocos de vista do chão do recorte (x0..x1-1, z0..z1-1): o topo, os lados que aparecem, a água e as
    plantas do chão por área. Coordenadas: x, z locais da vitrine, y do mundo."""
    from osw.build.template import State
    from ..terreno.chao import SOB, blocos_da_coluna
    Y = c.y[z0:z1, x0:x1]
    base = int(Y.min()) - 3
    pd = np.pad(Y, 1, mode="constant", constant_values=base)
    viz = np.minimum.reduce([pd[1:-1, 2:], pd[1:-1, :-2], pd[2:, 1:-1], pd[:-2, 1:-1]])
    agua = State.of("minecraft:water", level=0)
    b = {}
    for i in range(z1 - z0):
        for j in range(x1 - x0):
            z, x = z0 + i, x0 + j
            y = int(Y[i, j])
            if c.ingreme[z, x]:
                nome = "minecraft:andesite" if (x * 7 + z * 13) % 10 < 3 else "minecraft:stone"
            else:
                nome = c.paleta[int(c.topo[z, x])]
            b[(x, y, z)] = _estado_topo(nome)
            sob = State(SOB.get(nome, nome if "stone" in nome or "andesite" in nome else "minecraft:dirt"))
            for yy in range(y - 1, min(int(viz[i, j]), y - 1) - 1, -1):
                b[(x, yy, z)] = sob if yy >= y - 3 else State("minecraft:stone")
            if c.agua[z, x] > y:
                for yy in range(y + 1, int(c.agua[z, x]) + 1):
                    b[(x, yy, z)] = agua
            if c.planta[z, x] > 0:
                for yy, st in blocos_da_coluna(c, z, x):
                    if yy > y:
                        b[(x, yy, z)] = st
    return b


def _arvores(arv, x0, z0, x1, z1, longe_de: set) -> dict:
    """As árvores do recorte; a que tem o tronco a 3 blocos de uma obra do lote sai (como a reserva do construir)."""
    b = {}
    if arv is None:
        return b
    for a in arv.plantadas:
        if not (x0 - 6 <= a.x < x1 + 6 and z0 - 6 <= a.z < z1 + 6):
            continue
        if any(abs(a.x - px) <= 3 and abs(a.z - pz) <= 3 for px, pz in longe_de):
            continue
        t = arv.variantes[a.especie][a.variante]
        for (x, y, z), s in t.blocks.items():
            X, Z = a.x + x, a.z + z
            if x0 <= X < x1 and z0 <= Z < z1:
                b[(X, a.y + 1 + y, Z)] = s
    return b


def _pecas_da_ia(c, lote_id: str, partes: list) -> tuple[dict, list[str]]:
    """As propostas da IA sobre o lote como blocos (cerca, muro, plantação, pasto com cerca, trilha, praça)."""
    from osw.build.template import State
    from ..terreno import marcas as mc
    b, notas = {}, []
    for m in partes:
        if m.get("autor") != "ia" or m.get("estado") == "descartada" or m.get("tipo") in ("posicao", "alfinete"):
            continue
        cl, pts = m.get("classe"), m["pontos"]
        if m["tipo"] == "linha" and cl in ("cerca", "muro"):
            b.update(mc.cerca(c, {"id": m["id"], "pontos": pts, "fechada": False, "material": cl}).blocos)
        elif m["tipo"] == "area" and cl == "pasto":
            b.update(mc.cerca(c, {"id": m["id"], "pontos": pts, "fechada": True, "material": "cerca"}).blocos)
        elif m["tipo"] == "area" and cl == "plantacao":
            b.update(mc.plantacao(c, {"id": m["id"], "pontos": pts, "rego": m.get("rego", 4), "umidade": m.get("umidade", 7)}).blocos)
        elif (m["tipo"] == "linha" and cl in ("trilha", "estrada")) or (m["tipo"] == "area" and cl == "praca"):
            mask = mc.mascara_linha(c.y.shape, pts, 3 if cl == "trilha" else 5) if m["tipo"] == "linha" else \
                mc.mascara_poligono(c.y.shape, pts)
            topo = "minecraft:dirt_path" if cl == "trilha" else "minecraft:gravel" if cl == "estrada" else \
                "minecraft:cobblestone"
            for z, x in zip(*np.nonzero(mask & ~c.molhado)):
                b[(int(x), int(c.y[z, x]), int(z))] = State(topo)
        else:
            notas.append(f"{m['id']} {m['tipo']} {cl}: não desenhada na folha")
    return b, notas


def _obras(v, lote_id: str, c, arv, so=None, inspecionar=True) -> list:
    """As obras do lote (com .py e posição) rodadas no chão do lugar guardado. so: só estas. inspecionar: sim, não, ou os ids que passam no inspetor."""
    from ..obra.lugar import ObraDeLote, rodar_de_lote
    from . import construcoes_do_lote
    out = []
    for e in construcoes_do_lote(v, lote_id):
        if so is not None and e.id not in so:
            continue
        arq = distritos.obra(v.pasta, e.id)
        pos = e.dados.get("posicao")
        if not arq.exists() or not pos:
            out.append((e.id, None, f"sem {'programa (.py)' if not arq.exists() else 'posicao'}"))
            continue
        ol = ObraDeLote(e.id, arq, lote_id, (int(pos["x"]), int(pos["z"])), int(e.dados.get("rotacao", 0)),
                        pos.get("y"))
        try:
            rodar_de_lote(ol, c, arv, inspecionar=inspecionar if isinstance(inspecionar, bool) else e.id in inspecionar)
            out.append((e.id, ol, None))
        except Exception as ex:                       # noqa: BLE001 - a folha mostra o erro da obra
            out.append((e.id, None, f"{type(ex).__name__}: {ex}"))
    return out


def fazer(v, lote: dict, lugar=None, rec=None, pasta: Path | None = None, passeio: bool = True) -> dict:
    from . import OUT
    from ..olho.recursos import Recursos
    from ..terreno import guardado
    t0 = time.time()
    if lugar is None:
        lugar = guardado.carregar_ou_montar(v)
    c, arv, pecas, meta = lugar
    rec = rec or Recursos()
    pasta = pasta or OUT / lote["id"]
    pasta.mkdir(parents=True, exist_ok=True)
    partes = partes_do_lote(lote, v.marcas)

    obras = _obras(v, lote["id"], c, arv)
    p = np.asarray(lote["pontos"], dtype=np.float64)
    x0, z0 = int(p[:, 0].min()) - MARGEM, int(p[:, 1].min()) - MARGEM
    x1, z1 = int(p[:, 0].max()) + MARGEM + 1, int(p[:, 1].max()) + MARGEM + 1
    for _, ol, _ in obras:                           # a obra que sai do contorno alarga o recorte
        if ol is not None and ol.pegada:
            xs = [q[0] for q in ol.pegada]
            zs = [q[1] for q in ol.pegada]
            x0, z0 = min(x0, min(xs) - 4), min(z0, min(zs) - 4)
            x1, z1 = max(x1, max(xs) + 5), max(z1, max(zs) + 5)
    tz, tx = c.y.shape
    x0, z0, x1, z1 = max(x0, 0), max(z0, 0), min(x1, tx), min(z1, tz)

    pegadas = set().union(*[ol.pegada for _, ol, _ in obras if ol is not None]) if obras else set()
    chao = cena_terreno(c, x0, z0, x1, z1)
    existentes = {}
    for nome, bl in pecas:
        if nome.startswith(f"lote_{lote['id']}_"):
            continue
        for (x, y, z), s in bl.items():
            if x0 <= x < x1 and z0 <= z < z1 and s.name != "minecraft:air":
                existentes[(x, y, z)] = s
    antes = {**chao, **_arvores(arv, x0, z0, x1, z1, set()), **existentes}
    depois = {**chao, **_arvores(arv, x0, z0, x1, z1, pegadas), **existentes}
    ia, notas = _pecas_da_ia(c, lote["id"], partes)
    depois.update(ia)
    blocos_obra = {}
    for oid, ol, erro in obras:
        if ol is None:
            continue
        b = {}
        for q, s in ol.blocos.items():
            if s.name == "minecraft:air":
                depois.pop(q, None)
            else:
                depois[q] = s
                b[q] = s
        blocos_obra[oid] = b

    malha_d = Montador(rec).montar(depois)
    malha_a = Montador(rec).montar(antes)
    yaws = [45, 315, 225, 135]
    W, H = 720, 520
    escala = min(F._escala_para(malha_d, y, 30, W, H) for y in yaws)
    centro = F._centro(malha_d)
    v_antes = F.rotulo(F.iso(malha_a, 45, 30, escala, (W, H), centro=centro), "antes", "o lugar como está")
    vistas = [F.rotulo(F.iso(malha_d, y, 30, escala, (W, H), centro=centro), t, s)
              for y, t, s in ((45, "depois", "câmera a sudeste"), (315, "depois", "câmera a sudoeste"),
                              (225, "depois", "câmera a noroeste"), (135, "depois", "câmera a nordeste"))]
    v_antes.save(pasta / "antes.png")
    vistas[0].save(pasta / "depois.png")
    esc_cima = F._escala_para(malha_d, 0, 89.9, W, H)
    cima = F.rotulo(F.iso(malha_d, 0, 89.9, esc_cima, (W, H), centro=centro), "de cima", "norte para cima")
    linhas = [F.lado_a_lado([v_antes, vistas[0]]), F.lado_a_lado(vistas[1:3]), F.lado_a_lado([vistas[3], cima])]

    info_obras = []
    for oid, ol, erro in obras:
        if ol is None:
            info_obras.append(f"{oid}: {erro}")
            continue
        base = blocos_obra[oid]
        if not base:
            info_obras.append(f"{oid}: nenhum bloco")
            continue
        (bx0, by0, bz0), (bx1, by1, bz1) = F.caixa(base)
        perto = {q: s for q, s in depois.items() if bx0 - 4 <= q[0] <= bx1 + 4 and bz0 - 4 <= q[2] <= bz1 + 4}
        lado = F.frente(base)
        imgs = []
        m_obra = Montador(rec).montar(perto)
        esc_o = F._escala_para(m_obra, F.YAW_DA_FRENTE[lado] + 45, 55, 560, 420)
        for i, piso in enumerate(F.andares(base)):
            corte = piso + 2
            m2 = Montador(rec).montar({q: s for q, s in perto.items() if q[1] <= corte})
            imgs.append(F.rotulo(F.iso(m2, F.YAW_DA_FRENTE[lado] + 45, 55, esc_o, (560, 420),
                                       centro=F._centro(m_obra)), f"{oid}: corte do andar {i + 1}",
                                 f"piso em y={piso}, paredes cortadas em y={corte}"))
        if passeio:
            for dist in (6, 16):
                try:
                    imgs.append(F.rotulo(F.fachada(malha_d, base, lado, dist, (560, 420), chao=depois),
                                         f"{oid}: passeio a {dist} blocos", f"a porta ({lado}), olho a 1,62"))
                except Exception as ex:               # noqa: BLE001
                    info_obras.append(f"{oid}: passeio a {dist} falhou: {ex}")
        for k in range(0, len(imgs), 3):
            linhas.append(F.lado_a_lado(imgs[k:k + 3]))
        info_obras.append(f"{oid}: origem {ol.pos} rot {ol.rot}, piso y {ol.piso}, {len(base)} blocos, frente "
                          f"{lado}; inspetor: {len(ol.inspecao)} aviso(s)"
                          + (" — " + "; ".join(ol.inspecao[:3]) if ol.inspecao else ""))

    larg = max(im.width for im in linhas)
    obs = info_obras + notas
    cab = Image.new("RGB", (larg, 84 + 20 * len(obs)), F.FUNDO)
    d = ImageDraw.Draw(cab)
    d.text((10, 8), f"Folha do lote {lote['id']}  ·  {lote.get('etapa', 'rabisco')}", fill=F.TEXTO, font=F._fonte(24))
    d.text((10, 42), (lote.get("texto") or "(sem programa)")[:180], fill=F.SUAVE, font=F._fonte(15))
    d.text((10, 62), f"recorte x {x0}..{x1 - 1}, z {z0}..{z1 - 1} · lugar guardado {meta.get('quando')} · "
                     f"{len(depois)} blocos", fill=F.SUAVE, font=F._fonte(13))
    for i, o in enumerate(obs):
        d.text((10, 84 + 20 * i), o[:220], fill=(230, 190, 120), font=F._fonte(14))
    img = F.empilha([cab, *linhas])
    img.save(pasta / "folha.png")
    return {"folha": pasta / "folha.png", "antes": pasta / "antes.png", "depois": pasta / "depois.png",
            "obras": info_obras, "notas": notas, "segundos": round(time.time() - t0)}
