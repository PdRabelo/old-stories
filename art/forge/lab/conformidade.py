"""A suíte de conformidade do corpo (docs/LAB_COMBATE.md 4.8): cliente real × jogador falso.

Lê os rastros de art/forge/out/lab/corpo/rastros/:
- `<id>.cliente.jsonl`: o LocalPlayer do cliente de laboratório, tick a tick (coordenadas absolutas);
- `<id>.servidor.jsonl`: o que o servidor viu do jogador real (cabeçalho com a origem da arena, posição do último
  pacote, vida, stamina, esquiva, eventos aplicados e a mira das skills);
- `<id>.bot.jsonl`: o corpo do bot ("lado":"c") e o que o servidor viu dele ("lado":"s").

Compara posição por tick, eventos (pouso, corrida, pose, esquiva, dano) e a mira das skills, com as tolerâncias da
spec: sem evento externo, erro máximo < 0,01 bloco; eventos no mesmo tick (folga de 1); depois de um empurrão, pouso a
até 0,05 bloco. Escreve a página art/forge/out/lab/corpo/index.html e um resumo em texto.
"""
from __future__ import annotations

import html
import json
import math
from dataclasses import dataclass, field
from pathlib import Path

from . import corpo as RC

PASTA = RC.PASTA
RASTROS = PASTA / "rastros"

TOL_POS = 0.01            # sem evento externo
TOL_POUSO = 0.05          # depois de um empurrão
TOL_TICK = 1              # eventos


@dataclass
class Rastro:
    c: dict[int, dict]            # corpo do cliente por k (relativo à origem)
    s: dict[int, dict]            # visão do servidor por t
    origem: tuple[float, float, float]


@dataclass
class Resultado:
    id: str
    descricao: str
    tags: list[str]
    tem: dict[str, bool]
    erro_max: float = 0.0
    erro_max_sem_evento: float = 0.0
    erro_max_depois_evento: float = 0.0
    k_erro_max: int = -1
    eventos: list[dict] = field(default_factory=list)       # {tipo, cliente, bot, dif}
    servidor: list[str] = field(default_factory=list)       # diferenças do lado do servidor
    latencia: dict[int, int] = field(default_factory=dict)  # quadro k -> tick t em que o servidor o viu (real)
    falhas: list[str] = field(default_factory=list)
    ks: list[int] = field(default_factory=list)
    erros: list[float] = field(default_factory=list)
    cli: dict[int, dict] = field(default_factory=dict)
    bot: dict[int, dict] = field(default_factory=dict)
    k_eventos: list[int] = field(default_factory=list)

    @property
    def passa(self) -> bool:
        return all(self.tem.values()) and not self.falhas


def _ler(arquivo: Path) -> list[dict]:
    return [json.loads(linha) for linha in arquivo.read_text(encoding="utf-8").splitlines() if linha.strip()]


def carregar(rid: str) -> tuple[Rastro | None, Rastro | None]:
    """(real, bot). O real junta o cliente (corpo) e o servidor (visão do servidor e origem)."""
    real = bot = None
    f_cli, f_srv, f_bot = (RASTROS / f"{rid}.{s}.jsonl" for s in ("cliente", "servidor", "bot"))
    if f_cli.exists() and f_srv.exists():
        srv = _ler(f_srv)
        ox, oy, oz = (float(v) for v in srv[0]["origem"].split(","))
        c = {}
        for r in _ler(f_cli):
            if r.get("lado") == "c":
                r = dict(r)
                r["x"] -= ox
                r["y"] -= oy
                r["z"] -= oz
                c[r["k"]] = r
        real = Rastro(c, {r["t"]: r for r in srv if r.get("lado") == "s"}, (ox, oy, oz))
    if f_bot.exists():
        linhas = _ler(f_bot)
        ox, oy, oz = (float(v) for v in linhas[0]["origem"].split(","))
        bot = Rastro({r["k"]: r for r in linhas if r.get("lado") == "c"},
                     {r["t"]: r for r in linhas if r.get("lado") == "s"}, (ox, oy, oz))
    return real, bot


def _transicoes(c: dict[int, dict], chave: str) -> list[tuple[int, object]]:
    out, antes = [], None
    for k in sorted(c):
        v = c[k].get(chave)
        if antes is not None and v != antes:
            out.append((k, v))
        antes = v
    return out


def _parear(a: list[tuple[int, object]], b: list[tuple[int, object]]) -> list[tuple]:
    """Pareia eventos iguais pela ordem; devolve (valor, k_a, k_b)."""
    pares = []
    for valor in {v for _, v in a} | {v for _, v in b}:
        ka = [k for k, v in a if v == valor]
        kb = [k for k, v in b if v == valor]
        for i in range(max(len(ka), len(kb))):
            pares.append((valor, ka[i] if i < len(ka) else None, kb[i] if i < len(kb) else None))
    return sorted(pares, key=lambda p: (p[1] if p[1] is not None else p[2] or 0))


def _eventos_externos(s: dict[int, dict]) -> list[int]:
    return sorted(t for t, r in s.items() if any(e.get("tipo") == "golpe" for e in r.get("ev", [])))


def comparar(rot: RC.Roteiro) -> Resultado:
    real, bot = carregar(rot.id)
    res = Resultado(rot.id, rot.descricao, list(rot.tags), {"cliente": real is not None, "bot": bot is not None})
    if real is None or bot is None:
        res.falhas.append("falta rastro: " + ", ".join(k for k, v in res.tem.items() if not v))
        return res
    res.cli, res.bot = real.c, bot.c
    externos = _eventos_externos(real.s)
    res.k_eventos = externos
    for k in sorted(set(real.c) & set(bot.c)):
        a, b = real.c[k], bot.c[k]
        e = math.dist((a["x"], a["y"], a["z"]), (b["x"], b["y"], b["z"]))
        res.ks.append(k)
        res.erros.append(e)
        if e > res.erro_max:
            res.erro_max, res.k_erro_max = e, k
        depois = any(k > t for t in externos)
        if depois:
            res.erro_max_depois_evento = max(res.erro_max_depois_evento, e)
        else:
            res.erro_max_sem_evento = max(res.erro_max_sem_evento, e)
    if res.erro_max_sem_evento >= TOL_POS:
        res.falhas.append(f"posição sem evento externo: erro máximo {res.erro_max_sem_evento:.4f} (tolerância "
                          f"{TOL_POS})")
    if res.erro_max_depois_evento >= TOL_POUSO:
        res.falhas.append(f"posição depois de empurrão: erro máximo {res.erro_max_depois_evento:.4f} (tolerância "
                          f"{TOL_POUSO})")

    # eventos do corpo: pouso/decolagem, corrida, pose
    for chave, nome in (("chao", "chão"), ("corre", "corrida"), ("pose", "pose")):
        for valor, ka, kb in _parear(_transicoes(real.c, chave), _transicoes(bot.c, chave)):
            dif = None if ka is None or kb is None else kb - ka
            res.eventos.append({"tipo": f"{nome}→{valor}", "cliente": ka, "bot": kb, "dif": dif})
            if dif is None or abs(dif) > TOL_TICK:
                res.falhas.append(f"evento {nome}→{valor}: cliente k={ka}, bot k={kb}")

    # lado do servidor: dano, janela da esquiva, conjuração, golpe acertou, mira
    for chave, nome in (("esquivando", "esquiva"), ("conjurando", "conjuração")):
        for valor, ka, kb in _parear(_transicoes(real.s, chave), _transicoes(bot.s, chave)):
            dif = None if ka is None or kb is None else kb - ka
            res.eventos.append({"tipo": f"{nome}→{valor}", "cliente": ka, "bot": kb, "dif": dif})
            if dif is None or abs(dif) > TOL_TICK:
                res.falhas.append(f"servidor: {nome}→{valor}: real t={ka}, bot t={kb}")
    dano_r = [(t, round(r["dano"], 3)) for t, r in sorted(real.s.items()) if "dano" in r]
    dano_b = [(t, round(r["dano"], 3)) for t, r in sorted(bot.s.items()) if "dano" in r]
    if dano_r != dano_b:
        res.falhas.append(f"servidor: dano diferente: real {dano_r}, bot {dano_b}")
    elif dano_r:
        res.servidor.append(f"dano igual: {dano_r}")

    def golpes(s):
        return [(t, e.get("acertou")) for t, r in sorted(s.items()) for e in r.get("ev", []) if e.get("tipo") == "golpe"]

    if golpes(real.s) != golpes(bot.s):
        res.falhas.append(f"servidor: golpes {golpes(real.s)} × {golpes(bot.s)}")

    def miras(s):
        return [(t, e["yaw"], e["pitch"]) for t, r in sorted(s.items()) for e in r.get("ev", [])
                if e.get("tipo") == "skill"]

    mr, mb = miras(real.s), miras(bot.s)
    if len(mr) != len(mb):
        res.falhas.append(f"servidor: {len(mr)} pedidos de skill no real, {len(mb)} no bot")
    for (tr, yr, pr), (tb, yb, pb) in zip(mr, mb):
        dy = abs((yr - yb + 180.0) % 360.0 - 180.0)
        texto = f"skill real t={tr} yaw {yr:.1f} pitch {pr:.1f} × bot t={tb} yaw {yb:.1f} pitch {pb:.1f}"
        if abs(tr - tb) > TOL_TICK or dy > 0.01 or abs(pr - pb) > 0.01:
            res.falhas.append("mira: " + texto)
        else:
            res.servidor.append("mira igual: " + texto)

    # quando o servidor viu cada quadro do cliente real (a latência do lado real)
    por_pos: dict[tuple, list[int]] = {}
    for t, r in real.s.items():
        por_pos.setdefault((round(r["x"], 9), round(r["y"], 9), round(r["z"], 9)), []).append(t)
    for k, r in real.c.items():
        antes = real.c.get(k - 1)
        if antes is None or (antes["x"], antes["y"], antes["z"]) == (r["x"], r["y"], r["z"]):
            continue        # parado: a mesma posição em vários ticks não diz quando o pacote chegou
        ts = por_pos.get((round(r["x"], 9), round(r["y"], 9), round(r["z"], 9)))
        if ts:
            t = min(ts, key=lambda x: abs(x - k))     # a mesma posição pode voltar mais tarde
            res.latencia[k] = t - k
    return res


def resumo(resultados: list[Resultado]) -> str:
    linhas = []
    passa = sum(r.passa for r in resultados)
    linhas.append(f"conformidade do corpo: {passa}/{len(resultados)} roteiros dentro da tolerância")
    for r in resultados:
        marca = "ok  " if r.passa else "DIF "
        linhas.append(f"  {marca}{r.id:26s} erro máx {r.erro_max:.4f} (sem evento {r.erro_max_sem_evento:.4f}, "
                      f"depois {r.erro_max_depois_evento:.4f})")
        for f in r.falhas[:6]:
            linhas.append(f"        - {f}")
        if len(r.falhas) > 6:
            linhas.append(f"        - ... mais {len(r.falhas) - 6}")
    lat = [d for r in resultados for d in r.latencia.values()]
    if lat:
        hist = {d: lat.count(d) for d in sorted(set(lat))}
        linhas.append(f"quadro do cliente → tick em que o servidor o viu (t - k): {hist}")
    return "\n".join(linhas)


# --- página ---------------------------------------------------------------------------------------------------------
_CSS = """
body{font-family:system-ui,sans-serif;background:#16181c;color:#e6e6e6;margin:24px;max-width:1300px}
h1{font-size:22px} h2{font-size:17px;margin:0 0 4px} .card{background:#1f2228;border-radius:8px;padding:14px 16px;
margin:14px 0} .ok{color:#7fd17f} .dif{color:#ff8a65} .mut{color:#9aa0a6;font-size:13px} svg{background:#15171b;
border-radius:6px;margin:6px 8px 0 0} ul{margin:6px 0 0 18px;padding:0;font-size:13px} table{border-collapse:collapse;
font-size:12px;margin-top:6px} td,th{padding:2px 8px;border-bottom:1px solid #2c3038;text-align:left}
.leg span{display:inline-block;width:12px;height:3px;margin:0 4px 3px 10px;vertical-align:middle}
"""
COR_CLI, COR_BOT, COR_EV = "#64b5f6", "#ffb74d", "#ef5350"


def _svg_plano(r: Resultado, w: int = 330, h: int = 330) -> str:
    pts = [(c["x"], c["z"]) for c in r.cli.values()] + [(b["x"], b["z"]) for b in r.bot.values()]
    if not pts:
        return ""
    x0, x1 = min(p[0] for p in pts), max(p[0] for p in pts)
    z0, z1 = min(p[1] for p in pts), max(p[1] for p in pts)
    span = max(x1 - x0, z1 - z0, 1.0) * 1.1
    cx, cz = (x0 + x1) / 2, (z0 + z1) / 2

    def px(x, z):
        return (w / 2 + (x - cx) / span * (w - 20), h / 2 + (z - cz) / span * (h - 20))

    def linha(d, cor, larg):
        ks = sorted(d)
        cs = " ".join("%.1f,%.1f" % px(d[k]["x"], d[k]["z"]) for k in ks)
        return f'<polyline points="{cs}" fill="none" stroke="{cor}" stroke-width="{larg}" stroke-opacity="0.9"/>'

    return (f'<svg width="{w}" height="{h}"><text x="8" y="16" fill="#9aa0a6" font-size="11">de cima (x→, z↓), '
            f'{span:.1f} blocos</text>{linha(r.cli, COR_CLI, 4)}{linha(r.bot, COR_BOT, 1.6)}</svg>')


def _svg_serie(r: Resultado, chave: str, titulo: str, w: int = 420, h: int = 150, dados=None) -> str:
    if dados is None:
        series = [(r.cli, COR_CLI, 4), (r.bot, COR_BOT, 1.6)]
    else:
        series = dados
    ks = sorted(set().union(*[set(d) for d, _, _ in series]))
    if not ks:
        return ""
    vals = [d[k][chave] if isinstance(d[k], dict) else d[k] for d, _, _ in series for k in d]
    v0, v1 = min(vals), max(vals)
    if v1 - v0 < 1e-6:
        v0, v1 = v0 - 0.5, v1 + 0.5
    k0, k1 = ks[0], ks[-1] or 1

    def px(k, v):
        return (30 + (k - k0) / max(1, k1 - k0) * (w - 40), h - 18 - (v - v0) / (v1 - v0) * (h - 36))

    partes = [f'<text x="8" y="14" fill="#9aa0a6" font-size="11">{html.escape(titulo)} ({v0:.3g} a {v1:.3g})</text>']
    for t in r.k_eventos:
        x, _ = px(t, v0)
        partes.append(f'<line x1="{x:.1f}" y1="18" x2="{x:.1f}" y2="{h - 18}" stroke="{COR_EV}" stroke-dasharray="3,3"/>')
    for d, cor, larg in series:
        cs = " ".join("%.1f,%.1f" % px(k, d[k][chave] if isinstance(d[k], dict) else d[k]) for k in sorted(d))
        partes.append(f'<polyline points="{cs}" fill="none" stroke="{cor}" stroke-width="{larg}"/>')
    return f'<svg width="{w}" height="{h}">{"".join(partes)}</svg>'


def pagina(resultados: list[Resultado], texto: str) -> Path:
    PASTA.mkdir(parents=True, exist_ok=True)
    cards = []
    for r in resultados:
        estado = '<span class="ok">dentro da tolerância</span>' if r.passa else '<span class="dif">diverge</span>'
        corpo = []
        if r.cli and r.bot:
            erro = {k: e for k, e in zip(r.ks, r.erros)}
            corpo.append(_svg_plano(r))
            corpo.append(_svg_serie(r, "y", "altura y por tick"))
            corpo.append(_svg_serie(r, "e", "erro de posição por tick (bloco)",
                                    dados=[({k: {"e": e} for k, e in erro.items()}, "#e57373", 1.6)]))
        lista = "".join(f"<li>{html.escape(f)}</li>" for f in r.falhas) or "<li>sem divergência</li>"
        extra = "".join(f"<li class='mut'>{html.escape(s)}</li>" for s in r.servidor)
        evs = "".join(f"<tr><td>{html.escape(e['tipo'])}</td><td>{e['cliente']}</td><td>{e['bot']}</td>"
                      f"<td>{'' if e['dif'] is None else e['dif']}</td></tr>" for e in r.eventos)
        tabela = f"<table><tr><th>evento</th><th>cliente k</th><th>bot k</th><th>dif</th></tr>{evs}</table>" if evs else ""
        cards.append(f"""<div class="card"><h2>{html.escape(r.id)} · {estado}</h2>
<div class="mut">{html.escape(r.descricao)} · erro máx {r.erro_max:.4f} (k={r.k_erro_max}) · sem evento
{r.erro_max_sem_evento:.4f} · depois de empurrão {r.erro_max_depois_evento:.4f}</div>
<div>{''.join(corpo)}</div><ul>{lista}{extra}</ul>{tabela}</div>""")
    leg = (f'<div class="leg mut">cliente real<span style="background:{COR_CLI}"></span> bot'
           f'<span style="background:{COR_BOT}"></span> evento externo<span style="background:{COR_EV}"></span></div>')
    doc = f"""<!doctype html><html lang="pt-br"><meta charset="utf-8"><title>Conformidade do corpo</title>
<style>{_CSS}</style><h1>Laboratório de combate · conformidade do corpo (cliente real × bot)</h1>{leg}
<pre class="mut">{html.escape(texto)}</pre>{''.join(cards)}</html>"""
    p = PASTA / "index.html"
    p.write_text(doc, encoding="utf-8")
    return p


def rodar(ids: list[str] | None = None) -> tuple[list[Resultado], str, Path]:
    rots = [r for r in RC.suite() if not ids or r.id in ids]
    resultados = [comparar(r) for r in rots]
    texto = resumo(resultados)
    (PASTA / "resumo.txt").write_text(texto, encoding="utf-8")
    return resultados, texto, pagina(resultados, texto)
