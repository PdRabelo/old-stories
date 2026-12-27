"""A página de ouvir a trilha: um arquivo só, sem internet, em `out/sound/trilha_campeao/index.html`.

As peças são os mesmos OGG do jogo; as camadas solo e a luta simulada são gravadas só para a página."""
from __future__ import annotations

import base64
import html
import json
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor
from pathlib import Path

import numpy as np

from ..dsp import SR
from . import combate, mistura, obra, partitura

DESTINO = obra.OUT.parent / "sound" / "trilha_campeao"
PECAS = (("entrada", "Entrada", "Ele acorda. A caixinha toca o começo da canção e a orquestra responde."),
         ("fase1", "Fase 1: o duelo", "Ré menor, 100 batidas por minuto. A canção de ninar aparece inteira na caixinha, vai para as violas e as trompas, e a orquestra toda só chega no quarto trecho."),
         ("vinheta_1_2", "Troca para a fase 2", "A caixinha começa a frase e um semitom errado a quebra. O golpe final cai no estalo da possessão."),
         ("fase2", "Fase 2: a possessão", "Dó menor, 120 batidas por minuto. Cordas graves em grupos de 3, 3, 2, 2 e 2; os metais tocam a mesma canção com o dobro do tamanho; coro. No “vazio” a caixinha volta com uma nota errada."),
         ("vinheta_2_3", "Troca para a fase 3", "Tudo é arrancado no tique em que a sombra se solta, e sobra um violino."),
         ("fase3", "Fase 3: dois contra um", "Ré menor, 150 batidas por minuto. A canção passa em pedaços de um instrumento para outro, vira cânone (duas vozes, a segunda dois compassos atrás), fica sozinha num violino e volta no clímax."),
         ("fim", "Fim", "A canção inteira, limpa: caixinha, violino, violoncelo, cordas. O último acorde vira maior."))
CORES = ("#8d7bb8", "#5f8fb0", "#6fa08a", "#c08a5a", "#7c86a8", "#b0657a")
NOMES_IAI = ("Lá", "Sol", "Fá", "Mi", "Ré", "Lá grave")


def _b64(p):
    return base64.b64encode(Path(p).read_bytes()).decode()


def _contorno(x, n=560):
    """Volume (dB, de -42 a 0) em n colunas."""
    x = np.atleast_2d(x)
    q = x.shape[1] // n
    r = np.sqrt((x[:, :q * n].reshape(len(x), n, q) ** 2).mean((0, 2)))
    return np.clip(1 + 20 * np.log10(r + 1e-9) / 42, 0.01, 1)


def _onda(v, cortes, dur, alto=74):
    """O desenho: uma barra por coluna, na cor da seção."""
    n = len(v)
    out = []
    for k, (nome, a, b) in enumerate(cortes):
        i, j = int(a / dur * n), int(b / dur * n)
        d = "".join(f"M{x + .5:.1f} {alto / 2 - v[x] * alto / 2:.1f}V{alto / 2 + v[x] * alto / 2:.1f}" for x in range(i, min(j, n)))
        out.append(f'<path d="{d}" stroke="{CORES[k % len(CORES)]}" stroke-width="1.2"/>')
    return f'<svg viewBox="0 0 {n} {alto}" preserveAspectRatio="none" aria-hidden="true">{"".join(out)}</svg>'


def _faixa_solo(args):
    origem, destino = args
    obra.grava_ogg(Path(destino), np.load(origem), 0)
    return destino


def _luta(tmp):
    trilha, ef, d = combate.luta()
    obra.grava_ogg(tmp / "luta_trilha.ogg", trilha, 5)
    obra.grava_ogg(tmp / "luta_efeitos.ogg", ef, 4)
    dur = trilha.shape[1] / SR
    s = lambda t: t / 20 / dur * 1000
    larg = lambda a, b: f'x="{s(a):.1f}" width="{s(b) - s(a):.1f}"'
    v, e = _contorno(trilha, 1000), _contorno(ef, 1000)
    onda = lambda y, base, alto, cor: f'<path d="{"".join(f"M{i + .5} {base}V{base - q * alto:.1f}" for i, q in enumerate(y))}" stroke="{cor}" stroke-width="1"/>'
    svg = [f'<rect {larg(a, b)} y="0" height="190" fill="{c}"/>' for (_, a, b), c in zip(d["fases"], ("#1f1b26", "#251a24", "#1d1c2a"))]
    svg += [f'<rect {larg(a, b)} y="0" height="190" fill="#e8d9a0" opacity=".13"/>' for a, b in d["silencios"]]
    svg += [onda(v, 96, 88, "#8d7bb8"), onda(e, 186, 80, "#c08a5a")]
    svg.append(f'<polyline fill="none" stroke="#e08a8a" stroke-width="1.6" vector-effect="non-scaling-stroke" points="{" ".join(f"{s(t):.1f},{96 - 88 * q:.1f}" for t, q in d["tensao"])}"/>')
    marcas = [[a / 20, f"Fase {f}"] for f, a, _ in d["fases"]] + [[a / 20, "Iai"] for a, _ in d["silencios"]] + [[d["derrota"] / 20, "Derrota"]]
    q = lambda x, a, b: mistura.lufs(x[:, int(a / 20 * SR):int(b / 20 * SR)])
    vol = [(f"Fase {f}", q(trilha, a, b), q(ef, a, b)) for f, a, b in d["fases"]]
    return dur, f'<svg viewBox="0 0 1000 190" preserveAspectRatio="none" aria-hidden="true">{"".join(svg)}</svg>', sorted(marcas), vol


def main():
    tmp = obra.OUT / "pagina"
    tmp.mkdir(parents=True, exist_ok=True)
    DESTINO.mkdir(parents=True, exist_ok=True)
    solos = [(str(p), str(tmp / f"{p.name[:-4]}.ogg")) for n, _, _ in PECAS if n.startswith(("fase", "fim")) for p in sorted(obra.OUT.glob(f"{n}.base.*.solo.npy"))]
    novos = [(a, b) for a, b in solos if not Path(b).exists() or Path(b).stat().st_mtime < Path(a).stat().st_mtime]
    with ProcessPoolExecutor(5) as ex, ThreadPoolExecutor(1) as th:
        fut = th.submit(_luta, tmp)
        list(ex.map(_faixa_solo, novos))
        dur_luta, svg_luta, marcas, vol = fut.result()
    ogg = obra.OUT / "ogg"
    jogo = {(p, c): ogg / f"{n}_0.ogg" for n, (p, c, *_) in obra.ARQUIVOS.items()}
    som, corpo, dados = {}, [], {}
    for nome, titulo, texto in PECAS:
        peca = partitura.PECAS[nome]()
        base = np.load(obra.OUT / f"{nome}.base.npy")
        cortes = [(n, a, b) for n, a, b in _secoes(peca)]
        som[f"{nome}.base"] = jogo[nome, "base"]
        if (nome, "tensao") in jogo:
            som[f"{nome}.tensao"] = jogo[nome, "tensao"]
        fam = [Path(b).name.split(".")[2] for a, b in solos if Path(b).name.startswith(f"{nome}.")]
        for f in fam:
            som[f"{nome}.{f}"] = tmp / f"{nome}.base.{f}.solo.ogg"
        dur = base.shape[1] / SR
        dados[nome] = {"dur": dur, "n": base.shape[1], "laco": bool(peca.laco), "tensao": (nome, "tensao") in jogo,
                       "solo": {f: round(min(2.0, 0.93 / float(np.abs(np.load(obra.OUT / f"{nome}.base.{f}.solo.npy", mmap_mode="r")).max())), 2) for f in fam}}
        larg = lambda a, b: f"left:{a / dur * 100:.2f}%;width:{(b - a) / dur * 100:.2f}%"
        secs = "".join(f'<button class="sec" style="{larg(a, b)}" data-t="{a:.3f}">{html.escape(n)}</button>' for n, a, b in cortes) if len(cortes) > 1 else ""
        corpo.append(f"""<article class="p" id="{nome}" data-p="{nome}"><h3>{titulo}</h3><p>{texto}</p>
<div class="t"><button class="play">Tocar</button><span class="rel">0:00 / {int(dur // 60)}:{dur % 60:04.1f}</span>
{'<button class="volta">Ouvir a emenda (6 s antes da volta)</button>' if peca.laco else ''}
{'<label>Tensão <input class="ten" type="range" min="0" max="100" value="0"><b>0%</b></label>' if dados[nome]['tensao'] else ''}</div>
<div class="o">{_onda(_contorno(base), cortes, dur)}<i></i></div>{f'<div class="ss">{secs}</div>' if secs else ''}
{'<div class="f"><button class="fam on" data-f="">Tudo</button>' + ''.join(f'<button class="fam" data-f="{html.escape(f)}">{html.escape(f)}</button>' for f in fam) + '</div>' if fam else ''}
<div class="m"></div></article>""")
    som["luta.trilha"], som["luta.efeitos"] = tmp / "luta_trilha.ogg", tmp / "luta_efeitos.ogg"
    dados["luta"] = {"dur": dur_luta, "n": int(round(dur_luta * SR)), "laco": False}
    iai = "".join(f'<button class="nota" data-i="iai{i + 1}">{n}</button>' for i, n in enumerate(NOMES_IAI))
    for i in range(6):
        som[f"iai{i + 1}"] = ogg / f"champion_iai_{i + 1}_0.ogg"
    blocos = "".join(f'<script type="text/plain" id="s:{html.escape(k)}">{_b64(v)}</script>\n' for k, v in som.items())
    tab = "".join(f"<tr><td>{n}</td><td>{a:.1f}</td><td>{a - 15.9:.1f}</td><td>{b:.1f}</td></tr>" for n, a, b in vol).replace(".", ",")
    pontos = "".join(f'<button class="sec" style="left:{t / dur_luta * 100:.2f}%{";top:26px" if n == "Iai" else ""}" data-t="{t:.2f}">{n}</button>' for t, n in marcas)
    pg = (_MODELO.replace("@@PECAS@@", "".join(corpo)).replace("@@LUTA@@", svg_luta).replace("@@MARCAS@@", pontos).replace("@@TAB@@", tab)
          .replace("@@DURLUTA@@", f"{int(dur_luta // 60)}:{dur_luta % 60:04.1f}").replace("@@IAI@@", iai).replace("@@DADOS@@", json.dumps(dados)).replace("@@SONS@@", blocos))
    (DESTINO / "index.html").write_text(pg, encoding="utf-8")
    print(DESTINO / "index.html", f"{(DESTINO / 'index.html').stat().st_size / 1e6:.1f} MB;", ", ".join(f"{n}: trilha {a:.1f}, efeitos {b:.1f} LUFS" for n, a, b in vol))


def _secoes(peca):
    from . import medir
    return medir.secoes(peca)


_MODELO = """<!doctype html><html lang="pt-BR"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Trilha do Campeão Caído</title>
<style>*{box-sizing:border-box}body{margin:0;background:#17141a;color:#e4dfe6;font:16px/1.55 "Segoe UI",system-ui,sans-serif}
header,section{max-width:1180px;margin:0 auto;padding:28px 24px}header{padding-top:44px}h1{font-size:30px;margin:0 0 6px}h2{font-size:23px;margin:0 0 4px}
h3{font-size:18px;margin:0 0 2px;color:#f3eef5}p{margin:0 0 12px;color:#b8b0bd;max-width:76ch}section{border-top:1px solid #332d38}article{margin:30px 0 0}
button{font:inherit;color:#e4dfe6;background:#2b2531;border:1px solid #463d4e;border-radius:6px;padding:6px 14px;cursor:pointer}button:hover{background:#383040}
button:focus-visible,input:focus-visible{outline:2px solid #cdb7e6;outline-offset:2px}button.on{background:#5b4a78;border-color:#8d7bb8}
.play{min-width:92px;background:#5b4a78;border-color:#8d7bb8}.t{display:flex;gap:14px;align-items:center;flex-wrap:wrap;margin:0 0 10px}
.rel{font-variant-numeric:tabular-nums;color:#b8b0bd;min-width:118px}label{display:flex;gap:8px;align-items:center;color:#b8b0bd}label b{min-width:46px;font-weight:400;font-variant-numeric:tabular-nums}
.o{position:relative;height:84px;background:#0f0d11;border-radius:6px;cursor:pointer;overflow:hidden}.o svg{width:100%;height:100%;display:block}.o.l{height:210px}
.o i{position:absolute;top:0;bottom:0;left:0;width:2px;background:#f3eef5;pointer-events:none}
.ss{position:relative;height:32px;margin-top:4px}.ss .sec{position:absolute;top:0;padding:2px 6px;font-size:14px;background:none;border:0;border-left:1px solid #463d4e;border-radius:0;text-align:left;color:#b8b0bd;overflow:hidden;white-space:nowrap}
.ss .sec:hover{color:#fff}.f{display:flex;gap:8px;flex-wrap:wrap;margin-top:10px}.fam,.nota{padding:3px 12px;font-size:15px}.m{font-size:14px;color:#968d9c;min-height:21px;margin-top:6px}
table{border-collapse:collapse;margin:14px 0 0;font-variant-numeric:tabular-nums}td,th{padding:5px 18px 5px 0;text-align:left;border-bottom:1px solid #2a2530;font-weight:400}th{color:#968d9c;font-size:14px}
.k{display:inline-block;width:12px;height:12px;border-radius:2px;margin-right:6px;vertical-align:-1px}.leg span{margin-right:20px}</style>
<header><h1>Trilha do Campeão Caído</h1><p>Instrumentos gravados, todos de domínio público. O tema é a canção de ninar que já existia na caixinha: ela está em todas as peças. Os arquivos das peças são os mesmos do jogo.</p>
<p>Ainda não foi ouvida por ninguém nem testada no jogo: quem compôs só tinha medidas.</p></header>
<section><h2>A luta em três minutos</h2><p>As fases estão encurtadas (no jogo a luta leva de 4 a 6 minutos). Os sons dos golpes, os volumes e os tempos saem dos arquivos do chefe; os sons do próprio Minecraft não estão aqui. A linha vermelha é a camada de tensão, que sobe com a vida dele caindo. As faixas claras são o silêncio do Iai.</p>
<article class="p" id="luta" data-p="luta"><div class="t"><button class="play">Tocar</button><span class="rel">0:00 / @@DURLUTA@@</span>
<label>Música <input class="vm" type="range" min="0" max="100" value="16"><b>16%</b></label><label>Efeitos <input class="ve" type="range" min="0" max="100" value="100"><b>100%</b></label>
<button class="pre" data-m="16">Como você joga (16%)</button><button class="pre" data-m="100">Música em 100%</button></div>
<div class="o l">@@LUTA@@<i></i></div><div class="ss" style="height:58px">@@MARCAS@@</div><p class="leg"><span><b class="k" style="background:#8d7bb8"></b>trilha</span><span><b class="k" style="background:#c08a5a"></b>efeitos</span><span><b class="k" style="background:#e08a8a"></b>tensão</span></p><div class="m"></div>
<table><tr><th>Volume médio (LUFS)</th><th>trilha a 100%</th><th>trilha a 16%</th><th>efeitos</th></tr>@@TAB@@</table></article></section>
<section><h2>Peça por peça</h2><p>Clique no desenho ou no nome do trecho para pular. “Ouvir a emenda” começa 6 s antes de o laço dar a volta. Os botões de baixo tocam uma camada sozinha, um pouco mais alta, no mesmo ponto da música.</p>@@PECAS@@</section>
<section><h2>As seis notas do Iai</h2><p>Tocam sozinhas, com a música calada. A saída segura chega na sexta.</p><div class="f">@@IAI@@<button class="nota" data-i="todas">As seis, no tempo do jogo</button></div></section>
<script>const D=@@DADOS@@</script>
@@SONS@@
<script>
"use strict";
let ctx=null,geral=null,atual=null;const guardados=new Map();
function abre(){if(!ctx){ctx=new AudioContext({sampleRate:44100});geral=ctx.createGain();geral.connect(ctx.destination)}if(ctx.state==="suspended")ctx.resume();return ctx}
async function som(id,n){
  if(guardados.has(id))return guardados.get(id);
  const promessa=(async()=>{const t=document.getElementById("s:"+id).textContent,b=atob(t),u=new Uint8Array(b.length);for(let i=0;i<b.length;i++)u[i]=b.charCodeAt(i);
    let a=await ctx.decodeAudioData(u.buffer);
    if(n&&a.length!==n){const c=ctx.createBuffer(a.numberOfChannels,n,a.sampleRate);for(let k=0;k<a.numberOfChannels;k++)c.copyToChannel(a.getChannelData(k).subarray(0,n),k);c.falta=n-a.length;a=c}
    return a})();
  guardados.set(id,promessa);promessa.catch(()=>guardados.delete(id));return promessa}
function solta(p){for(const k of [...guardados.keys()])if(!k.startsWith(p+"."))guardados.delete(k)}
const relogio=s=>Math.floor(s/60)+":"+(s%60).toFixed(1).padStart(4,"0").replace(".",",");
class Tocador{
  constructor(el){this.el=el;this.p=el.dataset.p;this.d=D[this.p];this.em=0;this.vez=0;this.fontes=[];this.solo="";
    this.botao=el.querySelector(".play");this.rel=el.querySelector(".rel");this.risco=el.querySelector(".o i");this.msg=el.querySelector(".m");
    this.botao.onclick=()=>this.tocando?this.para():this.toca(this.em);
    const o=el.querySelector(".o");o.onclick=e=>{const r=o.getBoundingClientRect();this.toca((e.clientX-r.left)/r.width*this.d.dur)};
    el.querySelectorAll(".sec").forEach(b=>b.onclick=()=>this.toca(+b.dataset.t));
    const v=el.querySelector(".volta");if(v)v.onclick=()=>this.toca(this.d.dur-6);
    this.ten=el.querySelector(".ten");if(this.ten)this.ten.oninput=()=>{this.ten.nextElementSibling.textContent=this.ten.value+"%";this.ajusta()};
    this.vm=el.querySelector(".vm");this.ve=el.querySelector(".ve");for(const r of [this.vm,this.ve])if(r)r.oninput=()=>{r.nextElementSibling.textContent=r.value+"%";this.ajusta()};
    el.querySelectorAll(".pre").forEach(b=>b.onclick=()=>{this.vm.value=b.dataset.m;this.vm.oninput()});
    el.querySelectorAll(".fam").forEach(b=>b.onclick=()=>{el.querySelectorAll(".fam").forEach(x=>x.classList.toggle("on",x===b));this.solo=b.dataset.f;this.toca(this.agora())})}
  pistas(){if(this.p==="luta")return ["trilha","efeitos"];if(this.solo)return [this.solo];return this.d.tensao?["base","tensao"]:["base"]}
  ganho(q){if(q==="trilha")return this.vm.value/100;if(q==="efeitos")return this.ve.value/100;if(q==="tensao")return this.ten.value/100;return this.solo?this.d.solo[this.solo]:1}
  ajusta(){for(const f of this.fontes)f.g.gain.setTargetAtTime(this.ganho(f.q),ctx.currentTime,.05)}
  agora(){if(!this.tocando)return this.em;const t=this.de+ctx.currentTime-this.t0;return this.d.laco?t%this.d.dur:Math.min(t,this.d.dur)}
  async toca(em){
    abre();if(atual&&atual!==this)atual.para();atual=this;const vez=++this.vez;solta(this.p);this.msg.textContent="abrindo o som…";
    let bufs;try{bufs=await Promise.all(this.pistas().map(async q=>[q,await som(this.p+"."+q,this.d.n)]))}catch(e){this.msg.textContent="não abriu: "+e.message;return}
    if(vez!==this.vez)return;this.cala();
    em=Math.max(0,Math.min(em,this.d.dur-.01));this.t0=ctx.currentTime+.06;this.de=em;this.tocando=true;this.botao.textContent="Parar";
    for(const [q,b] of bufs){const s=ctx.createBufferSource(),g=ctx.createGain();s.buffer=b;s.loop=this.d.laco;g.gain.value=this.ganho(q);s.connect(g).connect(geral);s.start(this.t0,em);this.fontes.push({s,g,q})}
    const f=bufs[0][1].falta;this.msg.textContent=f&&this.d.laco?"o navegador abriu o arquivo com "+Math.abs(f)+" amostras a "+(f>0?"menos":"mais")+": a emenda aqui pode não ser a do jogo":"";
    if(!this.d.laco)this.fontes[0].s.onended=()=>{if(vez===this.vez&&this.tocando){this.para();this.em=0;this.pinta()}};
    this.anda()}
  cala(){for(const f of this.fontes){try{f.s.onended=null;f.g.gain.setTargetAtTime(0,ctx.currentTime,.012);f.s.stop(ctx.currentTime+.08)}catch(e){}}this.fontes=[]}
  para(){this.em=this.agora();this.vez++;this.tocando=false;this.cala();this.botao.textContent="Tocar";this.msg.textContent="";this.pinta()}
  pinta(){const t=Math.max(0,this.agora());this.risco.style.left=t/this.d.dur*100+"%";this.rel.textContent=relogio(t)+" / "+relogio(this.d.dur)}
  anda(){if(!this.tocando)return;this.pinta();requestAnimationFrame(()=>this.anda())}}
document.querySelectorAll(".p").forEach(e=>new Tocador(e));
document.querySelectorAll(".nota").forEach(b=>b.onclick=async()=>{abre();if(atual)atual.para();const tempos=[14,24,34,44,53,62],lista=b.dataset.i==="todas"?[1,2,3,4,5,6].map(i=>["iai"+i,(tempos[i-1]-14)/20]):[[b.dataset.i,0]];
  const bs=await Promise.all(lista.map(([i])=>som(i)));const t=ctx.currentTime+.05;bs.forEach((a,k)=>{const s=ctx.createBufferSource();s.buffer=a;s.connect(geral);s.start(t+lista[k][1])})});
</script></html>
"""
