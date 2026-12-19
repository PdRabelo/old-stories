"""A página e o resumo da conta (laboratório de combate, F1; docs/LAB_COMBATE.md seção 7.4).

`pagina(resultados)` escreve art/forge/out/lab/conta/index.html: o selo da conta (os comportamentos do motor que ela
reproduz, recalculados na hora), o vigia do cliente (D10), os avisos por mob e um cartão por mob (contrato, números,
avisos, o gráfico "onde cada golpe deixa o alvo" e as tabelas de quadros, janelas de escape, emendas e a luta contra o
alvo parado). `resumo(resultados)` é o texto curto para o agente (até ~80 linhas).

Gráficos pelo método da skill dataviz: paleta de referência (azul e laranja, validada nos modos claro e escuro), marcas
finas, legenda, dica no hover, a tabela ao lado carrega os mesmos números (o laranja fica abaixo de 3:1 no claro).
"""
from __future__ import annotations

import html
import json
from datetime import datetime
from pathlib import Path

from . import conta as C
from . import fisica as F

SAIDA = Path(__file__).resolve().parents[1] / "out" / "lab" / "conta"


def _e(x) -> str:
    return html.escape(str(x), quote=True)


def _ms(ticks) -> str:
    return f"{ticks * 50:.0f} ms"


def _num(x, casas=1) -> str:
    return "—" if x is None else f"{x:.{casas}f}".replace(".", ",")


# --- selo: o que a conta reproduz do motor -------------------------------------------------------------------------
def selo() -> list[tuple[str, str, str, bool]]:
    """(comportamento, esperado, a conta dá, bate?) — os mesmos testes de art/forge/lab/tests/test_fisica.py."""
    altura, ar = F.pulo()
    linhas = [
        ("jogador andando", "4,317 b/s", f"{_num(F.blocos_por_segundo(F.velocidade_jogador()), 3)} b/s",
         abs(F.blocos_por_segundo(F.velocidade_jogador()) - 4.317) < 0.002),
        ("jogador correndo", "5,612 b/s", f"{_num(F.blocos_por_segundo(F.velocidade_jogador(True)), 3)} b/s",
         abs(F.blocos_por_segundo(F.velocidade_jogador(True)) - 5.612) < 0.002),
        ("altura do pulo", "1,2522 bloco", _num(altura, 4), abs(altura - 1.2522) < 0.0005),
        ("ticks no ar do pulo", "12", str(ar), ar == 12),
        ("mob a 0,24 × 1,2 no chão", "≈ 43,2 × speed² = 3,58 b/s",
         f"{_num(F.blocos_por_segundo(F.velocidade_mob(0.24, 1.2)), 2)} b/s",
         abs(F.blocos_por_segundo(F.velocidade_mob(0.24, 1.2)) - 3.58) < 0.02),
        ("empurrão do dano sozinho", "v = (0,4; 0,361)",
         f"v = ({_num(F.impacto()[0], 3)}; {_num(F.impacto()[2], 3)})",
         abs(F.impacto()[0] - 0.4) < 1e-9 and abs(F.impacto()[2] - 0.3608) < 1e-3),
        ("empurrão do dano + knockback 0,8", "horizontal 0,2 + 0,8 = 1,0", _num(F.impacto(0.8)[0], 3),
         abs(F.impacto(0.8)[0] - 1.0) < 1e-9),
        # conferidos no jogo real pela suíte de conformidade da F2 (cliente de verdade × bot, erro zero)
        ("golpe 0,8 + lift 0,2, parado (jogo, F2)", "voa 3,043 blocos, pousa 14 ticks depois de receber",
         f"{_num(_voo_recebido(0.8, 0.2).final, 3)} blocos, {_voo_recebido(0.8, 0.2).pouso} ticks",
         abs(_voo_recebido(0.8, 0.2).final - 3.043) < 0.001 and _voo_recebido(0.8, 0.2).pouso == 14),
        ("golpe 0,35, parado (jogo, F2)", "voa 1,416 blocos", f"{_num(_voo_recebido(0.35, 0.0).final, 3)} blocos",
         abs(_voo_recebido(0.35, 0.0).final - 1.416) < 0.001),
    ]
    return [(a, b, c, ok) for a, b, c, ok in linhas]


def _voo_recebido(knock: float, lift: float) -> F.Trajetoria:
    return F.voo(F.recebido(F.impacto(knock, lift, "out", resistencia=F.RESISTENCIA_REF)))


# --- o gráfico: onde cada golpe deixa o alvo ----------------------------------------------------------------------
def grafico_pouso(r: C.Resultado) -> str:
    """Uma linha por golpe medido: a faixa em que ele sai (azul até onde acerta, cinza onde sai e erra) e o ponto onde
    o alvo parado para depois dele (laranja), saindo do meio da faixa (traço fino)."""
    linhas = []
    reais = {l["golpe"]: l["real"] for l in r.faixas}
    for e in r.ejecoes:
        g = r.ficha.golpe(e["golpe"])
        if g is None:
            continue
        rotulo = f"{g.nome} (fase {e['fase']})" if r.ficha.n_fases > 1 else g.nome
        lo, hi = g.faixa
        if g.origem == "ground_slam":
            hi = max(0.0, hi - r.ficha.largura / 2 - C.MEIA_LARGURA_ALVO)
        linhas.append({"rotulo": rotulo, "lo": lo, "hi": hi, "real": reais.get(g.nome, hi),
                       "de": e["gap_inicio"], "pousa": e["gap_repouso"], "alcancam": e["alcancam"]})
    if not linhas:
        return ""
    xmax = max(8.0, max(max(l["hi"], l["pousa"]) for l in linhas) + 1.0)
    xmax = float(int(xmax + 0.999))
    esq, dir_, topo, passo = 150, 24, 28, 30
    largura = 760
    altura = topo + passo * len(linhas) + 34
    util = largura - esq - dir_

    def x(v: float) -> float:
        return esq + util * min(max(v, 0.0), xmax) / xmax

    partes = [f'<svg class="viz" viewBox="0 0 {largura} {altura}" role="img" '
              f'aria-label="Onde cada golpe deixa o alvo parado, {html.escape(r.ficha.nome)}">']
    # grade e eixo
    passo_x = 1 if xmax <= 10 else 2
    for v in range(0, int(xmax) + 1, passo_x):
        partes.append(f'<line class="grade" x1="{x(v):.1f}" x2="{x(v):.1f}" y1="{topo - 10}" '
                      f'y2="{altura - 30}"/>')
        partes.append(f'<text class="eixo" x="{x(v):.1f}" y="{altura - 14}" text-anchor="middle">{v}</text>')
    partes.append(f'<text class="eixo" x="{esq + util / 2:.0f}" y="{altura - 1}" text-anchor="middle">'
                  f'distância borda a borda (blocos)</text>')
    for i, l in enumerate(linhas):
        y = topo + passo * i
        partes.append(f'<text class="rotulo" x="{esq - 10}" y="{y + 4}" text-anchor="end">{_e(l["rotulo"])}</text>')
        real = l["real"] if l["real"] is not None else l["lo"]
        dica = (f"{l['rotulo']}: sai de {_num(l['lo'])} a {_num(l['hi'])}; acerta o alvo parado até {_num(real)}")
        # faixa que acerta (azul) e a que sai e erra (cinza)
        if real > l["lo"]:
            partes.append(f'<rect class="faixa" x="{x(l["lo"]):.1f}" y="{y - 4}" width="{max(2.0, x(real) - x(l["lo"])):.1f}" '
                          f'height="8" rx="4" data-dica="{_e(dica)}" tabindex="0"/>')
        if real < l["hi"] - 0.05:
            partes.append(f'<rect class="erra" x="{x(real):.1f}" y="{y - 4}" width="{max(2.0, x(l["hi"]) - x(real)):.1f}" '
                          f'height="8" rx="4" data-dica="{_e(dica + "; dali para fora começa e erra")}" tabindex="0"/>')
        # o arremesso: do meio da faixa até onde o alvo para
        partes.append(f'<line class="voo" x1="{x(l["de"]):.1f}" x2="{x(l["pousa"]):.1f}" y1="{y + 9}" y2="{y + 9}"/>')
        quem = ", ".join(l["alcancam"]) if l["alcancam"] else "nenhum golpe"
        dica_p = (f"{l['rotulo']}: o alvo parado a {_num(l['de'])} para a {_num(l['pousa'])} blocos; dali alcança: {quem}")
        partes.append(f'<circle class="pouso" cx="{x(l["pousa"]):.1f}" cy="{y + 9}" r="5" data-dica="{_e(dica_p)}" '
                      f'tabindex="0"/>')
        partes.append(f'<circle class="alvo" cx="{x(l["pousa"]):.1f}" cy="{y + 9}" r="12" data-dica="{_e(dica_p)}"/>')
    partes.append("</svg>")
    legenda = ('<div class="legenda"><span><i class="k faixa"></i>sai e acerta o alvo parado</span>'
               '<span><i class="k erra"></i>sai e erra</span>'
               '<span><i class="k pouso"></i>onde o alvo parado para depois do golpe (saindo do meio da faixa)</span>'
               '</div>')
    return f'<figure><figcaption>Onde cada golpe deixa o alvo</figcaption>{"".join(partes)}{legenda}</figure>'


def grafico_avisos(resultados: list[C.Resultado]) -> str:
    """Avisos por mob, do maior para o menor (uma cor só: a série é uma)."""
    dados = sorted(((len(r.avisos), r.ficha.id, r.ficha.nome) for r in resultados), key=lambda t: (-t[0], t[1]))
    mx = max((n for n, _, _ in dados), default=1) or 1
    esq, passo, largura = 170, 22, 760
    altura = 10 + passo * len(dados)
    util = largura - esq - 60
    partes = [f'<svg class="viz" viewBox="0 0 {largura} {altura}" role="img" aria-label="Avisos por mob">']
    for i, (n, mob, nome) in enumerate(dados):
        y = 6 + passo * i
        w = util * n / mx
        partes.append(f'<a href="#{_e(mob)}"><text class="rotulo" x="{esq - 10}" y="{y + 11}" '
                      f'text-anchor="end">{_e(nome)}</text></a>')
        if n:
            partes.append(f'<a href="#{_e(mob)}"><rect class="barra" x="{esq}" y="{y + 2}" width="{max(4.0, w):.1f}" '
                          f'height="12" rx="4" data-dica="{_e(f"{nome}: {n} avisos")}" tabindex="0"/></a>')
        partes.append(f'<text class="valor" x="{esq + max(4.0, w) + 6:.1f}" y="{y + 12}">{n}</text>')
    partes.append("</svg>")
    return f'<figure><figcaption>Avisos por mob</figcaption>{"".join(partes)}</figure>'


# --- tabelas -------------------------------------------------------------------------------------------------------
def tabela_quadros(r: C.Resultado) -> str:
    f = r.ficha
    linhas = []
    for g in f.golpes:
        imps = "<br>".join(
            f"#{i.indice} t{i.tick}{f'+{i.janela}' if i.janela else ''}: alcance {_num(i.alcance)}, dano "
            f"{_num(i.dano)}, empurrão {_num(i.knock, 2)} → real {_num(i.empurrao_real, 2)}, voa "
            f"{_num(i.voo.final)} b{' (once)' if i.once else ''}"
            for i in g.impactos) or "—"
        fases = ", ".join(map(str, g.fases)) or "nunca"
        linhas.append(f"<tr><td>{_e(g.nome)}{'<br><small>' + _e(g.origem) + '</small>' if g.origem != 'ataque' else ''}"
                      f"</td><td>{fases}</td><td>{_num(g.peso, 0) if g.origem == 'ataque' else '—'}</td>"
                      f"<td>{_num(g.faixa[0])}–{_num(g.faixa[1])}</td><td>{g.preparo} ({_ms(g.preparo)})</td>"
                      f"<td>{imps}</td><td>{g.recuperacao}</td><td>{g.recarga_global}"
                      f"{' / ' + str(g.recarga_propria) if g.recarga_propria else ''}</td></tr>")
    return ("<table><caption>Quadros dos golpes (ticks; 20 = 1 s; distâncias borda a borda)</caption><thead><tr>"
            "<th>golpe</th><th>fases</th><th>peso</th><th>faixa</th><th>preparo</th><th>impactos</th>"
            "<th>recuperação</th><th>recarga (global / própria)</th></tr></thead><tbody>"
            + "".join(linhas) + "</tbody></table>")


def tabela_reacao(r: C.Resultado) -> str:
    linhas = []
    for l in r.reacao:
        if not l["janelas"]:
            linhas.append(f"<tr><td>{_e(l['golpe'])}</td><td>{l['preparo']} ({_ms(l['preparo'])})</td>"
                          f"<td colspan=6>fica para a arena</td></tr>")
            continue
        jan = "<br>".join(f"{_e(k)}: " + (", ".join(f"{_ms(a)}–{_ms(b)}" for a, b in v) if v else "nunca")
                          for k, v in l["janelas"].items())
        p = l["p"]
        linhas.append(f"<tr><td>{_e(l['golpe'])}</td><td>{l['preparo']} ({_ms(l['preparo'])})</td>"
                      f"<td>{_num(l['gap'])}</td><td>{jan}</td>"
                      f"<td>{p['novato'][0]:.0%}</td><td>{p['médio'][0]:.0%}</td><td>{p['bom'][1]:.0%}</td>"
                      f"<td>{'sim, ' + _e(l['como']) if l['inteiro'] else '<b>não</b>'}</td></tr>")
    return ("<table><caption>Escapar do golpe (o alvo na borda de dentro da faixa; tempo contado do início do golpe; "
            f"a tela mostra o golpe {C.ATRASO_TELA_TICKS} ticks depois)</caption><thead><tr><th>golpe</th>"
            "<th>preparo</th><th>distância</th><th>apertar entre</th><th>novato reage já</th><th>médio reage já</th>"
            "<th>bom sabe o tempo</th><th>escapa do golpe inteiro?</th></tr></thead><tbody>" + "".join(linhas)
            + "</tbody></table>")


def tabela_emendas(r: C.Resultado) -> str:
    if not r.emendas:
        return ""
    linhas = "".join(f"<tr><td>{_e(e['emenda'])}</td><td>{_e(e['tipo'])}</td><td>{e['taxa']:.0%}</td></tr>"
                     for e in r.emendas)
    return ("<table><caption>Emendas (o golpe seguinte alcança quem levou o anterior? alvo parado)</caption>"
            "<thead><tr><th>emenda</th><th>tipo</th><th>fecha</th></tr></thead><tbody>" + linhas + "</tbody></table>")


def tabela_bolso(r: C.Resultado) -> str:
    if not r.bolsos:
        return ""
    linhas = []
    for b in r.bolsos:
        uso = ", ".join(f"{k} {v}" + (f" (erra {b.errou[k]})" if b.errou.get(k) else "") for k, v in b.uso.items())
        morreu = f"{b.morreu_em:.0f} s" if b.morreu_em else f"mais de {b.segundos:.0f} s"
        linhas.append(f"<tr><td>{b.fase}</td><td>{morreu}</td><td>{b.ameacas_min:.0f}</td>"
                      f"<td>{_num(b.ar_morto_s)} s</td><td>{_num(b.maior_intervalo_s)} s</td><td>{_e(uso)}</td></tr>")
    return (f"<table><caption>Contra um alvo parado ({r.vida_ref:.0f} de vida, sem defesa: o personagem de referência "
            "de verdade vem na F3)</caption><thead><tr><th>fase</th><th>mata em</th><th>golpes por minuto</th>"
            "<th>pronto sem alcance</th><th>maior intervalo</th><th>uso do kit</th></tr></thead><tbody>"
            + "".join(linhas) + "</tbody></table>")


# --- página --------------------------------------------------------------------------------------------------------
CSS = """
.viz-root{color-scheme:light;--surface-1:#ffffff;--page:#f9f9f9;--text-primary:#191919;--text-secondary:#666666;
--series-1:#257de0;--series-2:#f47230;--muted:#c2c2c2;--grid:#e7e7e7;--axis:#c2c2c2;--ring:rgba(11,11,11,.10);
--warn:#fbb315;--crit:#dc3c3d}
@media (prefers-color-scheme: dark){:root:where(:not([data-theme="light"])) .viz-root{color-scheme:dark;
--surface-1:#191919;--page:#0b0b0b;--text-primary:#efefef;--text-secondary:#9c9c9c;--series-1:#338ced;
--series-2:#e76624;--muted:#474747;--grid:#303030;--axis:#474747;--ring:rgba(255,255,255,.10)}}
:root[data-theme="dark"] .viz-root{color-scheme:dark;--surface-1:#191919;--page:#0b0b0b;--text-primary:#efefef;
--text-secondary:#9c9c9c;--series-1:#338ced;--series-2:#e76624;--muted:#474747;--grid:#303030;--axis:#474747;
--ring:rgba(255,255,255,.10)}
body{margin:0;background:var(--page)}
.viz-root{font:14px/1.45 system-ui,-apple-system,"Segoe UI",sans-serif;color:var(--text-primary);background:var(--page);
max-width:1100px;margin:0 auto;padding:24px}
h1{font-size:22px;margin:0 0 4px}h2{font-size:17px;margin:28px 0 8px}h3{font-size:15px;margin:18px 0 6px}
.sub{color:var(--text-secondary);margin:0 0 18px}
.card{background:var(--surface-1);border:1px solid var(--ring);border-radius:10px;padding:14px 18px;margin:12px 0}
details>summary{cursor:pointer;font-weight:600;font-size:15px}
details>summary small{font-weight:400;color:var(--text-secondary)}
.tiles{display:flex;flex-wrap:wrap;gap:10px;margin:10px 0}
.tile{border:1px solid var(--ring);border-radius:8px;padding:8px 12px;min-width:120px}
.tile b{display:block;font-size:18px}.tile span{color:var(--text-secondary);font-size:12px}
ul.avisos{padding-left:18px}ul.avisos li{margin:3px 0}
.tag{display:inline-block;font-size:11px;border:1px solid var(--ring);border-radius:4px;padding:0 5px;margin-right:6px;
color:var(--text-secondary);font-variant-numeric:tabular-nums}
.aviso .tag{border-color:var(--warn)}
table{border-collapse:collapse;width:100%;margin:10px 0;font-size:13px;font-variant-numeric:tabular-nums}
caption{text-align:left;color:var(--text-secondary);padding:4px 0}
th,td{border-bottom:1px solid var(--grid);padding:4px 6px;text-align:left;vertical-align:top}
th{color:var(--text-secondary);font-weight:600}
figure{margin:12px 0}figcaption{font-weight:600;margin-bottom:4px}
svg.viz{width:100%;height:auto;display:block}
svg .grade{stroke:var(--grid);stroke-width:1}
svg .eixo,svg .valor{fill:var(--text-secondary);font-size:11px}
svg .rotulo{fill:var(--text-primary);font-size:12px}
svg .faixa,svg .barra{fill:var(--series-1)}
svg .erra{fill:var(--muted)}
svg .voo{stroke:var(--text-secondary);stroke-width:1}
svg .pouso{fill:var(--series-2);stroke:var(--surface-1);stroke-width:2}
svg .alvo{fill:transparent}
svg [data-dica]:hover,svg [data-dica]:focus{opacity:.8;outline:none}
.legenda{display:flex;flex-wrap:wrap;gap:16px;color:var(--text-secondary);font-size:12px;margin-top:4px}
.legenda .k{display:inline-block;width:14px;height:8px;border-radius:4px;margin-right:6px;vertical-align:middle}
.legenda .k.faixa{background:var(--series-1)}.legenda .k.erra{background:var(--muted)}
.legenda .k.pouso{width:10px;height:10px;border-radius:50%;background:var(--series-2)}
#dica{position:fixed;pointer-events:none;background:var(--surface-1);color:var(--text-primary);
border:1px solid var(--ring);border-radius:6px;padding:6px 8px;font-size:12px;max-width:340px;display:none;
box-shadow:0 2px 8px rgba(0,0,0,.15);z-index:9}
.ok{color:var(--text-secondary)}.falha{font-weight:600}
"""

JS = """
const dica=document.getElementById('dica');
function mostra(ev){const t=ev.target.closest('[data-dica]');if(!t)return;dica.textContent=t.getAttribute('data-dica');
dica.style.display='block';const r=t.getBoundingClientRect();const x=(ev.clientX||r.right)+12,y=(ev.clientY||r.top)+12;
dica.style.left=Math.min(x,innerWidth-360)+'px';dica.style.top=y+'px';}
function esconde(){dica.style.display='none';}
document.addEventListener('pointermove',e=>{if(e.target.closest('[data-dica]'))mostra(e);else esconde();});
document.addEventListener('focusin',mostra);document.addEventListener('focusout',esconde);
"""


def cartao(r: C.Resultado) -> str:
    f, k = r.ficha, r.contrato
    avisos = [a for a in r.achados if a.nivel == "aviso"]
    infos = [a for a in r.achados if a.nivel == "info"]
    mob_bs = F.blocos_por_segundo(f.perseguicao)
    tiles = (f'<div class="tiles"><div class="tile"><span>vida</span><b>{f.vida:.0f}</b></div>'
             f'<div class="tile"><span>dano do mob</span><b>{f.dano:g}</b></div>'
             f'<div class="tile"><span>persegue (chão)</span><b>{_num(mob_bs, 2)} b/s</b></div>'
             f'<div class="tile"><span>jogador anda / corre</span><b>4,32 / 5,61</b></div>'
             f'<div class="tile"><span>vida de referência</span><b>{r.vida_ref:.0f}</b></div>'
             f'<div class="tile"><span>nível</span><b>{f.nivel}</b></div></div>')
    contrato = (f"<p><b>Patamar:</b> {_e(k.patamar)} <small>({_e(k.origem.get('patamar', ''))})</small><br>"
                f"<b>Lição:</b> {_e(k.licao or 'não declarada')}<br>"
                f"<b>Assinatura:</b> {_e(', '.join(k.assinatura) or '—')}"
                f"{' (a confirmar com o usuário)' if k.assinatura and not k.assinatura_confirmada else ''}<br>"
                f"<small>preparo mínimo {k.n('preparo_minimo_ticks')} ticks · golpe rápido até "
                f"{(k.n('golpe_rapido_dano_max') or 0):.0%} da vida · emenda ≥ {(k.n('emenda_min') or 0):.0%} · "
                f"ameaça mínima ≤ {k.n('ameaca_minima_s')} s</small></p>")
    li = "".join(f'<li class="aviso"><span class="tag">{_e(a.checagem)}</span>{_e(a.texto)}</li>' for a in avisos)
    li_info = "".join(f'<li><span class="tag">{_e(a.checagem)}</span>{_e(a.texto)}</li>' for a in infos)
    notas = [*f.notas] + [f"{g.nome}: {n}" for g in f.golpes for n in g.notas]
    notas_html = ("<details><summary><small>notas da ficha</small></summary><ul class='avisos'>"
                  + "".join(f"<li>{_e(n)}</li>" for n in notas) + "</ul></details>") if notas else ""
    return (f'<div class="card" id="{_e(f.id)}"><details{" open" if avisos else ""}><summary>{_e(f.nome)} '
            f'<small>{_e(f.id)} · {_e(k.patamar)} · {len(avisos)} aviso(s)</small></summary>{tiles}{contrato}'
            f'<h3>Avisos</h3><ul class="avisos">{li or "<li>nenhum</li>"}</ul>'
            f'<details><summary><small>informações ({len(infos)})</small></summary><ul class="avisos">{li_info}</ul>'
            f'</details>{grafico_pouso(r)}{tabela_quadros(r)}{tabela_reacao(r)}{tabela_emendas(r)}'
            f'{tabela_bolso(r)}{notas_html}</details></div>')


def pagina(resultados: list[C.Resultado], vigia: list[C.Achado], destino: Path = SAIDA) -> Path:
    destino.mkdir(parents=True, exist_ok=True)
    s = selo()
    selo_html = "".join(f"<tr><td>{_e(a)}</td><td>{_e(b)}</td><td>{_e(c)}</td>"
                        f"<td class='{'ok' if ok else 'falha'}'>{'bate' if ok else 'NÃO BATE'}</td></tr>"
                        for a, b, c, ok in s)
    vigia_html = ("".join(f'<li class="aviso"><span class="tag">D10</span>{_e(a.alvo)}: {_e(a.texto)}</li>'
                          for a in vigia) or "<li>nada no cliente fora do código comum</li>")
    total = sum(len(r.avisos) for r in resultados)
    corpo = (f'<div class="viz-root"><h1>Laboratório de combate · a conta (F1)</h1>'
             f'<p class="sub">{datetime.now():%Y-%m-%d %H:%M} · {len(resultados)} mobs · {total} avisos · chão plano, '
             f'alvo parado ou com uma resposta; relevo, pathing, IA de chefe, voo e nado ficam para a arena '
             f'(docs/LAB_COMBATE.md)</p>'
             f'<div class="card"><h3>Selo da conta</h3><p class="sub">Comportamentos conhecidos do motor que a conta '
             f'reproduz. A conferência contra o jogo rodando é da F2.</p><table><thead><tr><th>comportamento</th>'
             f'<th>esperado</th><th>a conta dá</th><th></th></tr></thead><tbody>{selo_html}</tbody></table></div>'
             f'<div class="card"><h3>Vigia do cliente (D10)</h3><ul class="avisos">{vigia_html}</ul></div>'
             f'<div class="card">{grafico_avisos(resultados)}</div>'
             + "".join(cartao(r) for r in resultados) + '</div><div id="dica" role="tooltip"></div>')
    doc = (f'<!doctype html><html lang="pt-br"><head><meta charset="utf-8"><meta name="viewport" '
           f'content="width=device-width,initial-scale=1"><title>Lab de combate · conta</title><style>{CSS}</style>'
           f'</head><body>{corpo}<script>{JS}</script></body></html>')
    p = destino / "index.html"
    p.write_text(doc, encoding="utf-8")
    dados = {r.ficha.id: [a.__dict__ for a in r.achados] for r in resultados}
    (destino / "achados.json").write_text(json.dumps(dados, ensure_ascii=False, indent=1, default=str),
                                          encoding="utf-8")
    return p


def resumo(resultados: list[C.Resultado], vigia: list[C.Achado], por_mob: int = 3) -> str:
    """O texto curto para o agente: avisos por mob, os primeiros de cada um, e o vigia do cliente."""
    linhas = [f"lab conta (F1): {len(resultados)} mobs, {sum(len(r.avisos) for r in resultados)} avisos"]
    if vigia:
        linhas.append(f"D10 cliente: {len(vigia)} ponto(s): " + "; ".join(a.alvo for a in vigia))
    for r in sorted(resultados, key=lambda r: -len(r.avisos)):
        av = r.avisos
        cods = ",".join(sorted({a.checagem for a in av}))
        linhas.append(f"{r.ficha.id} ({r.contrato.patamar}): {len(av)} aviso(s) [{cods}]")
        for a in av[:por_mob]:
            linhas.append(f"  {a.checagem} {a.texto[:150]}")
    return "\n".join(linhas)
