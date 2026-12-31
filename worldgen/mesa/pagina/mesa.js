// A mesa (E4): ver a vitrine em ladrilhos e marcar onde as coisas vão (docs/MESA_PAGINA.md).
// Coordenadas das marcas: blocos locais da vitrine [x, z] (0..tamanho-1), como nos .yaml do terreno.
"use strict";
const $ = s => document.querySelector(s);
const cv = $("#c"), ctx = cv.getContext("2d");

let HIST = null, hSel = null, hoverNpc = null;   // a camada História (Q3): o mapa da história e o que está escolhido
let INFO = null, EST = null, ALT = null, TX = 0, TZ = 0, TOPMAX = 0, TOPMIN = 0, CIMA = null;
let vista = "iso", esc = 1, ox = 0, oy = 0;
let marcas = [], versao = null, salvando = false;
const sujo = new Map();                 // id -> marca (ou null = apagada) desde o último salvo
const desfazer = [], refazer = [];
let ferr = "sel", rascunho = null, selId = null, girar = 0;
let mouse = { sx: 0, sy: 0, bloco: null }, press = null;
// As camadas (o que se vê): cada uma liga e desliga; ficam guardadas no navegador. `prontos` = o que já está no jogo
// (lotes em "no_jogo" e marcas "feitas"): o mapa já mostra o resultado, então por padrão ficam escondidos.
const mostrar = { usuario: true, ia: true, descartadas: false, rotulos: false,
  lotes: true, construcoes: true, linhas: true, areas: true, alfinetes: true, historia: true, prontos: false, nomes: false, marcas: true,
  previa: true, previaDelta: false };
let foco = null, hoverId = null, PRONTOS = new Set();
try { Object.assign(mostrar, JSON.parse(localStorage.getItem("mesa.camadas") || "{}")); } catch (e) { /* sem guardado */ }
mostrar.marcas = true;                    // "esconder marcas" (H) vale só para a sessão
const guardaCamadas = () => { try { const { marcas, ...o } = mostrar; localStorage.setItem("mesa.camadas", JSON.stringify(o)); } catch (e) { /* ok */ } };
const plantas = new Map();               // id da construção -> planta (ou promessa)
const cache = new Map();

const COR = {
  plantacao: "#e2bd3f", pasto: "#9be05a", bosque: "#2e9b45", praca: "#d8d0bd", nao_construir: "#ef4b42",
  assentamento: "#f0922c", campo_florido: "#e98ae0", outra: "#ffffff",
  estrada: "#c28f55", trilha: "#efd29a", rio: "#3f95ef", muro: "#a8a8a8", cerca: "#8a6035",
  alfinete: "#ff5a36", posicao: "#ffd84a",
  nivelar: "#c9a46b", elevar: "#b07a3c", baixar: "#5f7fa8", suavizar: "#9fb6a0",
  lote: "#d65cff", gancho: "#7af0d0", relevo: "#ff9a3c",
  escarpa: "#8b5a2b", costa: "#8fc3d6", lago: "#2f6fbf",
};
// o ponto numerado do rascunho do mapa (alfinete com `poi`): cor pelo tipo
const COR_POI = { G: "#b8322a", Q: "#e8b923", E: "#5fa56a", C: "#8a8a8a", M: "#9b6bd0" };
const TERRENO = ["nivelar", "elevar", "baixar", "suavizar"];
let fonte = "regiao";                    // "regiao" (depois) ou "regiao_antes" (antes do último construir)
const NOME = { area: "área", linha: "linha", alfinete: "alfinete", posicao: "construção", gancho: "gancho" };
const ETAPAS = ["rabisco", "entrevista", "implantacao", "desenho", "aprovado", "no_jogo"];
const cor = m => m.tipo === "alfinete" && m.autor === "ia" ? "#7ec8ff" : COR[m.classe] || COR[m.tipo] || "#fff";

// ------------------------------------------------------------------ geometria

const dentro = (x, z) => x >= 0 && z >= 0 && x < TX && z < TZ;
function topo(x, z) {
  x = Math.max(0, Math.min(TX - 1, Math.floor(x))); z = Math.max(0, Math.min(TZ - 1, Math.floor(z)));
  return ALT[z * TX + x] - INFO.altura_base;
}
// ponto contínuo da vitrine (X, Z) -> px da imagem base da vista
function base(X, Z, Y) {
  if (vista === "cima") return [X, Z];
  const P = INFO.proj;
  if (Y === undefined) Y = topo(X, Z) + 1;
  return [P.A * (X - Z) + P.du, P.B * (X + Z) - P.C * Y + P.dv];
}
function tela(X, Z, Y) { const [u, v] = base(X, Z, Y); return [ox + u * esc, oy + v * esc]; }
const telaBloco = (p, Y) => tela(p[0] + 0.5, p[1] + 0.5, Y);
// px da tela -> bloco [x, z] sob o cursor (no isométrico, o raio desce até achar o chão)
function escolhe(sx, sy) {
  const U = (sx - ox) / esc, V = (sy - oy) / esc;
  if (vista === "cima") { const x = Math.floor(U), z = Math.floor(V); return dentro(x, z) ? [x, z] : null; }
  const P = INFO.proj, d = (U - P.du) / P.A;
  for (let Y = TOPMAX + 1; Y >= TOPMIN; Y -= 0.25) {
    const s = (V - P.dv + P.C * Y) / P.B, x = Math.floor((s + d) / 2), z = Math.floor((s - d) / 2);
    if (dentro(x, z) && topo(x, z) + 1 >= Y) return [x, z];
  }
  return null;
}
// polilinha em px de tela, deitada no relevo (no isométrico, cada aresta é amostrada a cada 4 blocos)
function caminho(pts, fechado) {
  const out = [], n = pts.length, segs = fechado ? n : n - 1;
  for (let i = 0; i < segs; i++) {
    const a = pts[i], b = pts[(i + 1) % n];
    const k = vista === "iso" ? Math.max(1, Math.ceil(Math.hypot(b[0] - a[0], b[1] - a[1]) / 4)) : 1;
    for (let j = 0; j < k; j++) {
      const t = j / k;
      out.push(tela(a[0] + 0.5 + (b[0] - a[0]) * t, a[1] + 0.5 + (b[1] - a[1]) * t));
    }
  }
  if (!fechado && n) out.push(telaBloco(pts[n - 1]));
  return out;
}
function distSeg(p, a, b) {
  const dx = b[0] - a[0], dy = b[1] - a[1], L = dx * dx + dy * dy;
  const t = L ? Math.max(0, Math.min(1, ((p[0] - a[0]) * dx + (p[1] - a[1]) * dy) / L)) : 0;
  return Math.hypot(p[0] - a[0] - t * dx, p[1] - a[1] - t * dy);
}
function distLinha(c, sx, sy) {
  let d = Infinity;
  for (let i = 0; i + 1 < c.length; i++) d = Math.min(d, distSeg([sx, sy], c[i], c[i + 1]));
  return d;
}
function dentroPoli(c, sx, sy) {
  let ok = false;
  for (let i = 0, j = c.length - 1; i < c.length; j = i++) {
    const [xi, yi] = c[i], [xj, yj] = c[j];
    if ((yi > sy) !== (yj > sy) && sx < (xj - xi) * (sy - yi) / (yj - yi) + xi) ok = !ok;
  }
  return ok;
}
// o lote (MESA_LOTE.md, seção 2): o que cai dentro dele é dele. Igual a dados.partes_do_lote.
function dentroBlocos(px, pz, pts) {
  let ok = false;
  for (let i = 0, j = pts.length - 1; i < pts.length; j = i++) {
    const [xi, zi] = pts[i], [xj, zj] = pts[j];
    if ((zi > pz) !== (zj > pz) && px < (xj - xi) * (pz - zi) / (zj - zi) + xi) ok = !ok;
  }
  return ok;
}
function pontoDaMarca(m) {
  const pts = m.pontos;
  if (m.tipo === "area" || m.tipo === "linha") {
    let x = 0, z = 0; for (const p of pts) { x += p[0]; z += p[1]; }
    return [x / pts.length + 0.5, z / pts.length + 0.5];
  }
  return [pts[0][0] + 0.5, pts[0][1] + 0.5];
}
const ehLote = m => m.tipo === "area" && m.classe === "lote";
function partes(lote) {
  return marcas.filter(m => m !== lote && !ehLote(m) && m.estado !== "descartada" &&
    (m.sobre === lote.id || (m.autor !== "ia" && m.estado === "aceita" && dentroBlocos(...pontoDaMarca(m), lote.pontos))));
}
function loteDe(m) {
  for (const l of marcas) if (ehLote(l) && l.estado !== "descartada" && partes(l).includes(m)) return l;
  return null;
}

// rotação de 90 graus no sentido horário, igual ao jogo: (x, z) -> (-z, x)
function roda(x, z, rot) {
  for (let k = 0; k < ((rot / 90) | 0) % 4; k++) [x, z] = [-z, x];
  return [x, z];
}

// ------------------------------------------------------------------ dados

const proximoId = () => {
  let n = 0;
  for (const m of marcas) { const r = /^u(\d+)$/.exec(m.id); if (r) n = Math.max(n, +r[1]); }
  return "u" + String(n + 1).padStart(4, "0");
};
const acha = id => marcas.find(m => m.id === id);
const copia = x => JSON.parse(JSON.stringify(x));

// toda mudança passa por aqui: guarda o antes (desfazer), marca o que mudou e agenda o salvar
function muda(fn) {
  const antes = copia(marcas);
  fn();
  if (diferenca(antes, marcas)) { desfazer.push(antes); if (desfazer.length > 200) desfazer.shift(); refazer.length = 0; }
  agendaSalvar(); tudo();
}
function diferenca(a, b) {
  const ma = new Map(a.map(m => [m.id, JSON.stringify(m)])), mb = new Map(b.map(m => [m.id, m]));
  let mudou = false;
  for (const [id, s] of ma) {
    if (!mb.has(id)) { sujo.set(id, null); mudou = true; }
    else if (JSON.stringify(mb.get(id)) !== s) { sujo.set(id, mb.get(id)); mudou = true; }
  }
  for (const [id, m] of mb) if (!ma.has(id)) { sujo.set(id, m); mudou = true; }
  return mudou;
}
function volta(de, para) {
  if (!de.length) return;
  const agora = copia(marcas);
  marcas = de.pop(); para.push(agora);
  diferenca(agora, marcas);
  if (selId && !acha(selId)) selId = null;
  agendaSalvar(); tudo();
}

let tSalvar = null;
function agendaSalvar() { clearTimeout(tSalvar); tSalvar = setTimeout(salvar, 250); }
async function salvar() {
  if (salvando || !sujo.size) return;
  salvando = true;
  try {
    for (let tentativa = 0; tentativa < 3; tentativa++) {
      const r = await fetch("api/marcas", { method: "PUT", headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ base: versao, marcas }) });
      const j = await r.json();
      if (r.ok) { versao = j.versao; sujo.clear(); status("salvo"); break; }
      if (r.status === 409) {          // mudou por fora (a IA): junta as minhas mudanças sobre a versão nova
        marcas = mescla(j.marcas); versao = j.versao; status("juntando com a versão de fora…"); continue;
      }
      status("não salvo: " + (j.erros || []).join("; "), true); break;
    }
  } catch (e) { status("sem servidor: " + e.message, true); }
  salvando = false; pinta(); lista();
}
function mescla(deFora) {
  const m = new Map(deFora.map(x => [x.id, x])), ordem = deFora.map(x => x.id);
  for (const [id, v] of sujo) {
    if (v === null) m.delete(id);
    else { if (!m.has(id)) ordem.push(id); m.set(id, v); }
  }
  return ordem.filter(id => m.has(id)).map(id => m.get(id));
}
// a IA escreve no mesmo marcas.json: a página pergunta a versão e recarrega quando muda
async function vigia() {
  if (salvando || sujo.size) return;
  try {
    const j = await (await fetch("api/marcas")).json();
    if (j.versao !== versao && !salvando && !sujo.size) {
      const tinha = marcas.length;
      marcas = j.marcas; versao = j.versao; desfazer.length = 0; refazer.length = 0;
      if (selId && !acha(selId)) selId = null;
      status(`marcas recarregadas de fora (${tinha} → ${marcas.length})`); tudo(); relatorio(); carregaRelevos();
    }
  } catch (e) { status("sem servidor", true); }
}

const alvoDe = id => (EST.cenas.some(c => c.id === id) ? "cena:" : "construcao:") + id;
async function planta(cid) {
  if (!plantas.has(cid)) {
    plantas.set(cid, null);
    fetch("api/planta/" + cid).then(r => r.ok ? r.json() : false).then(p => { plantas.set(cid, p); pinta(); })
      .catch(() => plantas.set(cid, false));
  }
  return plantas.get(cid);
}
const plantaJa = cid => { planta(cid); return plantas.get(cid); };

// ------------------------------------------------------------------ desenho

function cabe() {
  const W = vista === "iso" ? INFO.largura : TX, H = vista === "iso" ? INFO.altura : TZ;
  esc = Math.min(innerWidth / W, innerHeight / H) * 0.95;
  ox = (innerWidth - W * esc) / 2; oy = (innerHeight - H * esc) / 2;
}
function tamanho() {
  if (INFO && !(esc > 0) && innerWidth > 0) cabe();      // a página pode abrir com a janela ainda de tamanho 0
  cv.width = innerWidth * devicePixelRatio; cv.height = innerHeight * devicePixelRatio;
  cv.style.width = innerWidth + "px"; cv.style.height = innerHeight + "px"; pinta();
}
function ladrilho(n, x, y) {
  const k = n + "/" + x + "_" + y; let im = cache.get(fonte + "/" + k);
  if (!im) { im = new Image(); im.onload = () => pinta(); im.onerror = () => { im.falhou = true; };
    im.src = fonte + "/" + k + ".jpg"; cache.set(fonte + "/" + k, im); }
  return im;
}
const pronta = im => im && im.complete && !im.falhou && im.naturalWidth;

function pintaFundo() {
  const d = devicePixelRatio;
  ctx.fillStyle = "#bad0e6"; ctx.fillRect(0, 0, innerWidth, innerHeight);
  if (vista === "cima") {
    ctx.imageSmoothingEnabled = esc < 2;
    if (pronta(CIMA)) ctx.drawImage(CIMA, ox, oy, TX * esc, TZ * esc);
    pintaPrevia();
    return;
  }
  const n = Math.max(0, Math.min(INFO.niveis - 1, Math.floor(Math.log2(1 / (esc * d)))));
  const f = 2 ** n, lado = INFO.lado * f * esc;
  const x0 = Math.max(0, Math.floor(-ox / lado)), y0 = Math.max(0, Math.floor(-oy / lado));
  const x1 = Math.floor((innerWidth - ox) / lado), y1 = Math.floor((innerHeight - oy) / lado);
  ctx.imageSmoothingEnabled = esc * d < 1.5;
  for (let y = y0; y <= y1; y++) for (let x = x0; x <= x1; x++) {
    if (x * INFO.lado * f >= INFO.largura || y * INFO.lado * f >= INFO.altura) continue;
    const im = ladrilho(n, x, y);
    if (pronta(im)) ctx.drawImage(im, ox + x * lado, oy + y * lado, lado + 0.5, lado + 0.5);
    else if (n + 1 < INFO.niveis) {
      const p = ladrilho(n + 1, x >> 1, y >> 1);
      if (pronta(p)) ctx.drawImage(p, (x & 1) * INFO.lado / 2, (y & 1) * INFO.lado / 2, INFO.lado / 2, INFO.lado / 2,
                                   ox + x * lado, oy + y * lado, lado + 0.5, lado + 0.5);
    }
  }
}

// ------------------------------------------------------------------ prévia do relevo (MESA_RELEVO.md, R0)
// E roda a prévia da marca selecionada (ou de 512 blocos em volta do centro da tela); na vista de cima, a imagem
// fica no lugar dela no mapa; no isométrico, só o contorno. O painel mostra a vista oblíqua e gira nos 4 lados.
let PREVIA = null, previaRodando = false;
// R3: o modo relevo (M) mostra só o terreno: marcas de terreno, pedidos de relevo, ganchos de relevo, os contornos
// dos pincéis dos relevo_<id>.yaml e as curvas de nível (vista de cima). RELEVOS vem de /api/relevo.
let RELEVOS = [], modoRelevo = false, CURVAS = null;
const ehTerreno = m => (m.tipo === "area" && (TERRENO.includes(m.classe) || m.classe === "relevo")) || !!m.relevo;
function pintaPrevia() {
  if (!PREVIA || !mostrar.previa) return;
  const P = PREVIA, im = mostrar.previaDelta && P.deltaImg ? P.deltaImg : P.cimaImg;
  if (vista === "cima" && pronta(im)) {
    ctx.imageSmoothingEnabled = esc < 2;
    ctx.globalAlpha = 0.95; ctx.drawImage(im, ox + P.x0 * esc, oy + P.z0 * esc, P.largura * esc, P.profundidade * esc);
    ctx.globalAlpha = 1;
  }
  const q = [[P.x0, P.z0], [P.x0 + P.largura, P.z0], [P.x0 + P.largura, P.z0 + P.profundidade], [P.x0, P.z0 + P.profundidade]]
    .map(([x, z]) => tela(x, z));
  ctx.beginPath(); q.forEach(([a, b], i) => i ? ctx.lineTo(a, b) : ctx.moveTo(a, b)); ctx.closePath();
  ctx.setLineDash([6, 4]); ctx.lineWidth = 2; ctx.strokeStyle = "#ffd84a"; ctx.stroke(); ctx.setLineDash([]);
}
function caixaPrevia() {
  const s = selId && acha(selId);
  if (s && s.pontos && s.pontos.length) {
    const xs = s.pontos.map(p => p[0]), zs = s.pontos.map(p => p[1]), m = 48;
    const x0 = Math.min(...xs) - m, z0 = Math.min(...zs) - m;
    return { x0, z0, largura: Math.max(...xs) + m - x0, profundidade: Math.max(...zs) + m - z0, nome: s.id };
  }
  const c = escolhe(innerWidth / 2, innerHeight / 2) || [TX / 2, TZ / 2];
  return { x0: Math.round(c[0] - 256), z0: Math.round(c[1] - 256), largura: 512, profundidade: 512, nome: "centro da tela" };
}
async function previaRelevo(de = "sul", caixa = null) {
  if (previaRodando) return;
  const cx = caixa || caixaPrevia();
  previaRodando = true;
  status(`prévia do relevo (${cx.nome}, ${cx.largura}x${cx.profundidade})...`);
  try {
    const r = await fetch("/api/relevo/previa", { method: "POST", headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ ...cx, de }) });
    const j = await r.json();
    if (!r.ok) throw new Error((j.erros || []).join("; ") || r.status);
    const carrega = u => { if (!u) return null; const im = new Image(); im.onload = () => pinta(); im.src = u; return im; };
    PREVIA = { ...j, caixa: cx, de, cimaImg: carrega(j.url.cima), deltaImg: carrega(j.url.delta) };
    mostrar.previa = true; const ch = document.querySelector('[data-m="previa"]'); if (ch) ch.checked = true;
    painelPrevia();
    status(`prévia pronta: relevo ${j.tempo.relevo} s, imagens ${j.tempo.imagens} s`);
  } catch (e) { status("prévia: " + e.message, true); }
  previaRodando = false; pinta();
}
function painelPrevia() {
  const el = $("#previa"), P = PREVIA;
  if (!P) { el.hidden = true; return; }
  const ob = P.url["obliqua_" + P.de], d = P.delta;
  el.innerHTML = `<div class="linha-campo"><b>prévia do relevo</b><button id="pv-fecha">fechar</button></div>
    <div class="dica">${P.caixa.nome}: x ${P.x0}..${P.x0 + P.largura}, z ${P.z0}..${P.z0 + P.profundidade} · chão ${Math.round(P.chao[0])}..${Math.round(P.chao[1])}${P.camaras.length ? " · " + P.camaras.length + " câmara(s)" : ""}</div>
    ${d ? `<div class="dica">${P.caixa.marca ? "a marca " + P.caixa.marca : "propostas (" + d.sem.join(", ") + ")"}: sobe até ${d.sobe_ate}, desce até ${d.desce_ate} blocos${d.colunas != null ? ` · mexe em ${d.colunas} colunas, ${d.media} em média` : ""}</div>` : ""}
    ${P.carta ? `<div class="dica">carta: morno ${Math.round(P.carta.medidas.morno * 100)}% · protagonista ${Math.round(P.carta.medidas.protagonista)} · maior paredão ${Math.round(P.carta.medidas.maior_face)}</div>
      ${P.carta.avisos.map(a => `<div class="dica" style="color:#ffcf7a">⚠ ${a}</div>`).join("")}` : ""}
    <img src="${ob}" alt="vista oblíqua">
    <div class="grupo">${["sul", "leste", "norte", "oeste"].map(l => `<button data-lado="${l}" class="${l === P.de ? "ativo" : ""}">de ${l}</button>`).join("")}
      <button id="pv-de-novo" title="E">de novo <kbd>E</kbd></button>
      ${P.deltaImg ? `<button id="pv-delta" class="${mostrar.previaDelta ? "ativo" : ""}">delta</button>` : ""}</div>
    <div class="dica">só a forma do chão e a pele aproximada: sem água, árvores e obras (o jogo é o teste)</div>`;
  el.hidden = false;
  el.querySelector("#pv-fecha").onclick = () => { PREVIA = null; painelPrevia(); pinta(); };
  el.querySelector("#pv-de-novo").onclick = () => previaRelevo(P.de, P.caixa);
  el.querySelectorAll("[data-lado]").forEach(b => b.onclick = () => previaRelevo(b.dataset.lado, P.caixa));
  const bd = el.querySelector("#pv-delta");
  if (bd) bd.onclick = () => { mostrar.previaDelta = !mostrar.previaDelta; painelPrevia(); pinta(); };
}

// ------------------------------------------------------------------ modo relevo (MESA_RELEVO.md, R3)
// curvas de nível a cada 5 blocos (a cada 25 mais fortes), feitas uma vez do altura.bin numa imagem do tamanho da
// vitrine; só na vista de cima (no isométrico o próprio relevo já mostra a forma)
function curvas() {
  if (CURVAS) return CURVAS;
  const c = document.createElement("canvas"); c.width = TX; c.height = TZ;
  const g = c.getContext("2d"), im = g.createImageData(TX, TZ), px = im.data;
  for (let z = 0; z < TZ; z++) for (let x = 0; x < TX; x++) {
    const i = z * TX + x, h = ALT[i], hx = x + 1 < TX ? ALT[i + 1] : h, hz = z + 1 < TZ ? ALT[i + TX] : h;
    const a = Math.floor(h / 5);
    if (a === Math.floor(hx / 5) && a === Math.floor(hz / 5)) continue;
    const forte = Math.floor(h / 25) !== Math.floor(hx / 25) || Math.floor(h / 25) !== Math.floor(hz / 25);
    px[i * 4] = px[i * 4 + 1] = px[i * 4 + 2] = forte ? 20 : 45; px[i * 4 + 3] = forte ? 230 : 140;
  }
  g.putImageData(im, 0, 0);
  return (CURVAS = c);
}
function pintaCurvas() {
  if (vista !== "cima" || !ALT) return;
  ctx.imageSmoothingEnabled = false;
  ctx.drawImage(curvas(), ox, oy, TX * esc, TZ * esc);
}
// os contornos dos pincéis dos relevos: proposta tracejada laranja, aceito fino
const ABERTOS = ["estrada", "serra", "vale", "desfiladeiro", "beiral", "arco"];
function pintaPinceis() {
  for (const r of RELEVOS) for (const it of r.itens) {
    const prop = it.estado === "proposta";
    ctx.setLineDash(prop ? [7, 5] : []); ctx.lineWidth = prop ? 2.5 : 1.2;
    ctx.strokeStyle = prop ? COR.relevo : COR.relevo + "88";
    let pts = it.pontos;
    if ((!pts || !pts.length) && it.centro) {          // câmara: o círculo do raio
      const rr = Array.isArray(it.raio) ? it.raio[0] : it.raio || 8, cx = it.centro[0], cz = it.centro[it.centro.length - 1];
      pts = Array.from({ length: 24 }, (_, k) => [cx + rr * Math.cos(k * Math.PI / 12), cz + rr * Math.sin(k * Math.PI / 12)]);
    }
    if (!pts || !pts.length) continue;
    if (pts.length === 1 || ["cipo", "cogumelo", "agulhas"].includes(it.pincel)) {   // pincéis de pontos soltos
      for (const q of pts) { const [x, y] = telaBloco(q); ctx.beginPath(); ctx.arc(x, y, 5, 0, 7); ctx.stroke(); }
    } else {
      const fechado = pts.length > 2 && !ABERTOS.includes(it.pincel);
      const p = caminho(pts, fechado);
      ctx.beginPath(); p.forEach(([x, y], i) => i ? ctx.lineTo(x, y) : ctx.moveTo(x, y)); if (fechado) ctx.closePath(); ctx.stroke();
    }
    if (prop || mostrar.nomes) { const [x, y] = telaBloco(pts[0]); etiqueta(`${it.id} (${it.pincel})`, x, y - 4, prop ? "#ff9a3cd0" : "#2b2b2bb0"); }
  }
  ctx.setLineDash([]);
}
async function carregaRelevos() {
  try {
    const r = await fetch("api/relevo"); if (!r.ok) return;
    const j = await r.json(), antes = JSON.stringify(RELEVOS);
    RELEVOS = j.relevos || [];
    if (JSON.stringify(RELEVOS) !== antes) tudo();
  } catch (e) { /* sem servidor: a vigia das marcas já avisa */ }
}
function trocaModoRelevo() {
  modoRelevo = !modoRelevo;
  $("#modo-relevo").classList.toggle("ativo", modoRelevo);
  $("#modo-relevo").innerHTML = (modoRelevo ? "sair do modo relevo" : "modo relevo") + " <kbd>M</kbd>";
  if (modoRelevo) { carregaRelevos(); status("modo relevo: só o terreno" + (vista === "iso" ? " (Tab: a vista de cima mostra as curvas de nível)" : "")); }
  tudo();
}
const relevoDe = m => RELEVOS.find(r => r.marca === m.id || r.id === m.id);
async function acaoRelevo(rid, acao) {
  if (acao === "descartar" && !confirm(`descartar as propostas do relevo ${rid}? (os pincéis propostos e os ganchos não aceitos saem)`)) return;
  if (sujo.size) await salvar();
  status(`${acao}: relevo ${rid}…`);
  try {
    const r = await fetch(`api/relevo/${encodeURIComponent(rid)}/${acao}`, { method: "POST" }), j = await r.json();
    if (!r.ok) throw new Error((j.erros || []).join("; ") || r.status);
    status(`${rid}: ${j.linhas.join(" · ")}`);
  } catch (e) { status(`${acao}: ${e.message}`, true); }
  await carregaRelevos(); vigia();
}
function previaDoRelevo(r) {
  if (!r.caixa) return status(`${r.id}: sem caixa (rode a ficha do relevo)`, true);
  const [x0, z0, w, d] = r.caixa;
  previaRelevo(PREVIA ? PREVIA.de : "sul", { x0, z0, largura: w, profundidade: d, nome: "relevo " + r.id });
}
// um relevo na lista e no painel: estado, variação, pincéis, lotes-rascunho e os botões
function htmlRelevo(r, curto_ = false) {
  const est = r.estado === "proposta" ? "proposta da IA" : r.estado === "rascunho" ? "rascunho (ainda sem propor)" : "valendo";
  let h = `<div class="relevo-item" data-rid="${esc_(r.id)}"><div><span class="cor" style="background:${COR.relevo}"></span>
    <a href="#" class="vai-relevo">relevo ${esc_(r.id)}</a> · ${est}</div>`;
  if (r.variacao && r.variacao.titulo) h += `<div class="meta">variação ${esc_(r.variacao.chave)}: ${esc_(r.variacao.titulo)}${!curto_ && r.variacao.frase ? " — " + esc_(r.variacao.frase) : ""}</div>`;
  else if (r.variacoes.length) h += `<div class="meta">${r.variacoes.length} variação(ões): ${r.variacoes.map(v => esc_(v.chave + ") " + (v.titulo || ""))).join(", ")}</div>`;
  if (!curto_) {
    if (r.pedido) h += `<div class="meta">pedido: ${esc_(r.pedido)}</div>`;
    for (const it of r.itens) h += `<div class="meta">· ${esc_(it.id)} (${esc_(it.pincel)}, ${esc_(it.estado)})${it.por_que ? ": " + esc_(it.por_que) : ""}</div>`;
  }
  if (r.lotes.length) h += `<div class="meta">lotes-rascunho: ${r.lotes.map(l => `<a href="#" class="vai-marca" data-id="${esc_(l.id)}">${esc_(l.id)}</a> (${esc_(l.estado)})`).join(", ")} → <code>/lote</code></div>`;
  h += `<div class="grupo">`;
  if (r.estado === "proposta") h += `<button class="rel-aceita">aceitar</button><button class="rel-descarta">descartar</button>`;
  if (r.caixa) h += `<button class="rel-previa">prévia</button>`;
  if (r.croquis) h += `<button class="rel-croquis">croquis</button>`;
  return h + `</div></div>`;
}
function ligaRelevos(raiz) {
  raiz.querySelectorAll(".relevo-item").forEach(el => {
    const r = RELEVOS.find(x => x.id === el.dataset.rid); if (!r) return;
    const b = (sel, fn) => { const x = el.querySelector(sel); if (x) x.onclick = e => { e.preventDefault(); e.stopPropagation(); fn(); }; };
    b(".rel-aceita", () => acaoRelevo(r.id, "aceitar"));
    b(".rel-descarta", () => acaoRelevo(r.id, "descartar"));
    b(".rel-previa", () => previaDoRelevo(r));
    b(".rel-croquis", () => window.open(r.croquis + "?t=" + Date.now(), "_blank"));
    b(".vai-relevo", () => {
      const m = r.marca && acha(r.marca);
      if (m) { selId = m.id; centra(m); tudo(); }
      else if (r.caixa) { const [x0, z0, w, d] = r.caixa; const [x, y] = telaBloco([x0 + w / 2, z0 + d / 2]); ox += innerWidth / 2 - x; oy += innerHeight / 2 - y; pinta(); }
    });
    el.querySelectorAll(".vai-marca").forEach(a => a.onclick = e => { e.preventDefault(); const m = acha(a.dataset.id); if (m) { selId = m.id; centra(m); tudo(); } });
  });
}

function etiqueta(texto, sx, sy, fundo, frente = "#fff") {
  ctx.font = "12px system-ui"; ctx.textAlign = "center";
  const w = ctx.measureText(texto).width + 8;
  ctx.fillStyle = fundo; ctx.fillRect(sx - w / 2, sy - 18, w, 16);
  ctx.fillStyle = frente; ctx.fillText(texto, sx, sy - 6);
}
const curto = (s, n = 28) => s && s.length > n ? s.slice(0, n - 1) + "…" : s;
const CAMADA = { lote: "lotes", area: "areas", linha: "linhas", posicao: "construcoes", alfinete: "alfinetes", gancho: "historia" };
// o que já está no jogo: o lote em "no_jogo", as partes dele e toda marca "feita"
function refrescaProntos() {
  PRONTOS = new Set();
  for (const l of marcas) if (ehLote(l) && l.etapa === "no_jogo") { PRONTOS.add(l.id); for (const p of partes(l)) PRONTOS.add(p.id); }
  for (const m of marcas) if (m.estado === "feita") PRONTOS.add(m.id);
}
const emFoco = m => foco && (m.id === foco || (acha(foco) && partes(acha(foco)).includes(m)));
function visivel(m) {
  if (!mostrar.marcas) return false;
  if (m.estado === "descartada" && !mostrar.descartadas) return false;
  if (!mostrar[m.autor === "ia" ? "ia" : "usuario"]) return false;
  if (modoRelevo) return ehTerreno(m);                         // modo relevo: só o terreno
  if (foco) return emFoco(m);                                  // foco: só o lote escolhido e as partes dele
  if (m.id === selId) return true;                             // o que está selecionado nunca some
  if (!mostrar[ehLote(m) ? "lotes" : CAMADA[m.tipo]]) return false;
  if (!mostrar.prontos && PRONTOS.has(m.id)) return false;
  return true;
}

function traco(m, sel) {
  ctx.setLineDash(m.autor === "ia" ? [7, 5] : []);
  ctx.globalAlpha = m.estado === "descartada" ? 0.35 : m.estado === "feita" ? 0.6 : 1;
}

function pintaMarca(m) {
  const sel = m.id === selId, c = cor(m);
  traco(m, sel);
  if (ehLote(m) && m.etapa === "no_jogo" && !sel) {              // lote pronto: só um fio tracejado
    const p = caminho(m.pontos, true);
    ctx.beginPath(); p.forEach(([x, y], i) => i ? ctx.lineTo(x, y) : ctx.moveTo(x, y)); ctx.closePath();
    ctx.setLineDash([10, 6]); ctx.lineWidth = 2; ctx.strokeStyle = c + "cc"; ctx.stroke();
  } else if (ehLote(m)) {
    const p = caminho(m.pontos, true);
    ctx.beginPath(); p.forEach(([x, y], i) => i ? ctx.lineTo(x, y) : ctx.moveTo(x, y)); ctx.closePath();
    ctx.fillStyle = c + (sel ? "30" : "1c"); ctx.fill();
    ctx.lineJoin = "round";
    ctx.lineWidth = 7; ctx.strokeStyle = sel ? "#fff" : c; ctx.stroke();       // borda dupla: larga na cor...
    ctx.lineWidth = 3; ctx.strokeStyle = "#1e1e1e"; ctx.stroke();               // ...com um fio escuro no meio
  } else if (m.tipo === "area") {
    const p = caminho(m.pontos, true);
    ctx.beginPath(); p.forEach(([x, y], i) => i ? ctx.lineTo(x, y) : ctx.moveTo(x, y)); ctx.closePath();
    ctx.fillStyle = c + (sel ? "55" : "38"); ctx.fill();
    ctx.lineWidth = sel ? 3 : 2; ctx.strokeStyle = sel ? "#fff" : c; ctx.stroke();
  } else if (m.tipo === "linha") {
    const p = caminho(m.pontos, false);
    ctx.beginPath(); p.forEach(([x, y], i) => i ? ctx.lineTo(x, y) : ctx.moveTo(x, y));
    ctx.lineJoin = ctx.lineCap = "round";
    const larga = m.classe === "estrada" || m.classe === "escarpa";
    ctx.lineWidth = (larga ? 7 : 5) + (sel ? 2 : 0); ctx.strokeStyle = sel ? "#fff" : "#000a"; ctx.stroke();
    ctx.lineWidth = larga ? 4 : 2.5; ctx.strokeStyle = c; ctx.stroke();
  } else if (m.tipo === "posicao") {
    pintaPlanta(m.alvo.split(":")[1], m.pontos[0], m.rotacao || 0, sel ? "#ffffffaa" : c + "99", sel ? "#fff" : c, m.caixa);
  } else if (m.tipo === "alfinete" && m.poi) {                 // ponto do mapa: disco com o número
    const [x, y] = telaBloco(m.pontos[0]), r = (m.poi.tipo === "G" ? 11 : 9) + (sel ? 2 : 0);
    ctx.setLineDash(m.estado === "proposta" ? [3, 2] : []);
    ctx.beginPath(); ctx.arc(x, y, r, 0, 7); ctx.fillStyle = COR_POI[m.poi.tipo] || "#fff"; ctx.fill();
    ctx.lineWidth = sel ? 3 : 1.8; ctx.strokeStyle = sel ? "#fff" : "#000"; ctx.stroke(); ctx.setLineDash([]);
    ctx.fillStyle = m.poi.tipo === "Q" ? "#2b2620" : "#fff"; ctx.font = `bold ${r > 10 ? 11 : 10}px system-ui`;
    ctx.textAlign = "center"; ctx.textBaseline = "middle"; ctx.fillText(String(m.poi.n), x, y + 0.5);
    ctx.textBaseline = "alphabetic";
  } else if (m.tipo === "alfinete") {
    const [x, y] = telaBloco(m.pontos[0]);
    ctx.setLineDash([]);
    ctx.strokeStyle = "#000"; ctx.lineWidth = 2; ctx.beginPath(); ctx.moveTo(x, y); ctx.lineTo(x, y - 14); ctx.stroke();
    ctx.beginPath(); ctx.arc(x, y - 18, sel ? 8 : 6.5, 0, 7);
    ctx.fillStyle = m.autor === "ia" ? "#7ec8ff" : c; ctx.fill();
    ctx.lineWidth = sel ? 3 : 1.5; ctx.strokeStyle = sel ? "#fff" : "#000"; ctx.stroke();
  } else if (m.tipo === "gancho") {                             // um losango com "?": uma quest aqui
    const [x, y] = telaBloco(m.pontos[0]), r = sel ? 9 : 7.5;
    ctx.setLineDash([]);
    ctx.strokeStyle = "#000"; ctx.lineWidth = 2; ctx.beginPath(); ctx.moveTo(x, y); ctx.lineTo(x, y - 12); ctx.stroke();
    ctx.beginPath(); ctx.moveTo(x, y - 18 - r); ctx.lineTo(x + r, y - 18); ctx.lineTo(x, y - 18 + r); ctx.lineTo(x - r, y - 18); ctx.closePath();
    ctx.fillStyle = c; ctx.fill(); ctx.lineWidth = sel ? 3 : 1.5; ctx.strokeStyle = sel ? "#fff" : "#000"; ctx.stroke();
    ctx.fillStyle = "#123"; ctx.font = "bold 11px system-ui"; ctx.textAlign = "center"; ctx.fillText("?", x, y - 14);
  }
  ctx.setLineDash([]); ctx.globalAlpha = 1;
  // rótulo
  const txt = ehLote(m) ? `${m.id} · ${curto(m.texto, 34) || "lote sem programa"}` :
    m.tipo === "alfinete" ? curto(m.texto) || "(sem texto)" :
    m.tipo === "gancho" ? curto(m.texto) || "(gancho sem texto)" :
    m.tipo === "posicao" ? m.alvo.split(":")[1] : (m.texto ? curto(m.texto, 22) : null);
  if (txt && (sel || m.id === hoverId || foco || mostrar.nomes)) {
    const p = m.tipo === "area" ? centro(m.pontos) : m.pontos[0];
    const [x, y] = telaBloco(p);
    etiqueta(txt, x, m.poi ? y - 16 : m.tipo === "alfinete" || m.tipo === "gancho" ? y - 28 : y - 4,
             ehLote(m) ? "#5a1f6edd" : m.autor === "ia" ? "#123c63dd" : "#1e1e1edd");
  }
  if (sel && (m.tipo === "area" || m.tipo === "linha")) {
    for (const p of m.pontos) {
      const [x, y] = telaBloco(p);
      ctx.fillStyle = "#fff"; ctx.strokeStyle = "#000"; ctx.lineWidth = 1.5;
      ctx.fillRect(x - 4, y - 4, 8, 8); ctx.strokeRect(x - 4, y - 4, 8, 8);
    }
  }
}
function centro(pts) {
  let x = 0, z = 0; for (const p of pts) { x += p[0]; z += p[1]; }
  return [Math.round(x / pts.length), Math.round(z / pts.length)];
}

// a planta da construção: cada coluna ocupada vira um losango no chão (ou um quadrado na vista de cima)
function celulas(cid, origem, rot, caixa) {
  const pl = plantaJa(cid);
  if (!pl) {
    // a construção ainda não tem programa (implantação do lote): a caixa da proposta faz as vezes da planta
    if (!caixa || pl === null) return null;
    const out = [];
    for (let x = caixa[0]; x <= caixa[2]; x++) for (let z = caixa[1]; z <= caixa[3]; z++) {
      const [rx, rz] = roda(x, z, rot); out.push([origem[0] + rx, origem[1] + rz]);
    }
    return out;
  }
  return pl.celulas.map(([x, z]) => { const [rx, rz] = roda(x, z, rot); return [origem[0] + rx, origem[1] + rz]; });
}
function pintaPlanta(cid, origem, rot, preenche, contorno, caixa) {
  const cs = celulas(cid, origem, rot, caixa);
  if (!cs) { const [x, y] = telaBloco(origem); etiqueta("carregando " + cid, x, y, "#000a"); return; }
  const Y = topo(origem[0], origem[1]) + 1;      // a construção assenta num nível (o da origem)
  ctx.fillStyle = preenche;
  ctx.beginPath();
  for (const [x, z] of cs) {
    const a = tela(x, z, Y), b = tela(x + 1, z, Y), c = tela(x + 1, z + 1, Y), d = tela(x, z + 1, Y);
    ctx.moveTo(a[0], a[1]); ctx.lineTo(b[0], b[1]); ctx.lineTo(c[0], c[1]); ctx.lineTo(d[0], d[1]); ctx.closePath();
  }
  ctx.fill();
  // a porta (lado sul na rotação 0) como uma seta saindo da origem
  const [fx, fz] = roda(0, 6, rot);
  const p0 = telaBloco(origem, Y), p1 = telaBloco([origem[0] + fx, origem[1] + fz], Y);
  ctx.strokeStyle = contorno; ctx.lineWidth = 2.5; ctx.beginPath(); ctx.moveTo(p0[0], p0[1]); ctx.lineTo(p1[0], p1[1]); ctx.stroke();
  ctx.beginPath(); ctx.arc(p1[0], p1[1], 3.5, 0, 7); ctx.fillStyle = contorno; ctx.fill();
}

function pinta() {
  if (!INFO) return;
  refrescaProntos();
  const d = devicePixelRatio;
  ctx.setTransform(d, 0, 0, d, 0, 0);
  pintaFundo();
  if (mostrar.rotulos) for (const r of INFO.rotulos) {
    const [sx, sy] = vista === "iso" ? [ox + r.u * esc, oy + r.v * esc] : telaBloco([r.x, r.z]);
    if (sx > -100 && sy > -20 && sx < innerWidth + 100 && sy < innerHeight + 20) etiqueta(r.nome, sx, sy, "#2b2b2bb0");
  }
  if (modoRelevo) { pintaCurvas(); pintaPinceis(); }
  const vis = marcas.filter(visivel);
  for (const m of vis) if (m.tipo === "area") pintaMarca(m);
  // as partes ligadas ao lote: um fio do centro do lote até cada parte
  for (const l of vis) if (ehLote(l) && !(l.etapa === "no_jogo" && l.id !== selId)) {
    const sel = l.id === selId || (selId && partes(l).some(p => p.id === selId));
    const c0 = telaBloco(centro(l.pontos));
    ctx.setLineDash([2, 4]); ctx.lineWidth = sel ? 2 : 1.2; ctx.strokeStyle = sel ? "#fff" : COR.lote + "bb";
    for (const p of partes(l)) {
      if (!visivel(p)) continue;
      const c1 = telaBloco(p.tipo === "area" || p.tipo === "linha" ? centro(p.pontos) : p.pontos[0]);
      ctx.beginPath(); ctx.moveTo(c0[0], c0[1]); ctx.lineTo(c1[0], c1[1]); ctx.stroke();
    }
    ctx.setLineDash([]);
  }
  for (const m of vis) if (m.tipo === "linha" || m.tipo === "posicao") pintaMarca(m);
  pintaHistoria();
  if (vista === "iso") pintaPrevia();
  for (const m of vis) if (m.tipo === "alfinete" || m.tipo === "gancho") pintaMarca(m);
  const s = selId && acha(selId); if (s && visivel(s)) pintaMarca(s);
  // rascunho de área ou linha
  if (rascunho) {
    const pts = mouse.bloco ? [...rascunho.pontos, mouse.bloco] : rascunho.pontos;
    const p = caminho(pts, rascunho.tipo === "area" && pts.length > 2);
    ctx.beginPath(); p.forEach(([x, y], i) => i ? ctx.lineTo(x, y) : ctx.moveTo(x, y));
    if (rascunho.tipo === "area" && pts.length > 2) { ctx.closePath(); ctx.fillStyle = cor(rascunho) + "30"; ctx.fill(); }
    ctx.setLineDash([4, 4]); ctx.lineWidth = 2.5; ctx.strokeStyle = cor(rascunho); ctx.stroke(); ctx.setLineDash([]);
    for (const q of rascunho.pontos) { const [x, y] = telaBloco(q); ctx.fillStyle = "#fff"; ctx.fillRect(x - 3, y - 3, 6, 6); }
  }
  // construção pronta para pôr
  if (ferr === "construcao" && mouse.bloco && $("#cons").value)
    pintaPlanta($("#cons").value, mouse.bloco, girar, "#ffd84a66", "#ffd84a");
  // o bloco sob o cursor
  if (mouse.bloco && !press?.arrastando) {
    const [x, z] = mouse.bloco, Y = topo(x, z) + 1;
    const q = [tela(x, z, Y), tela(x + 1, z, Y), tela(x + 1, z + 1, Y), tela(x, z + 1, Y)];
    ctx.beginPath(); q.forEach(([a, b], i) => i ? ctx.lineTo(a, b) : ctx.moveTo(a, b)); ctx.closePath();
    ctx.strokeStyle = "#fff"; ctx.lineWidth = 1.5; ctx.stroke();
  }
}

// ------------------------------------------------------------------ escolher marcas na tela

function marcaEm(sx, sy) {
  refrescaProntos();
  const vis = marcas.filter(visivel).reverse(), b = escolhe(sx, sy);
  for (const m of vis) if (m.tipo === "alfinete" || m.tipo === "gancho") {
    const [x, y] = telaBloco(m.pontos[0]); if (Math.hypot(sx - x, sy - y + (m.poi ? 0 : 18)) < (m.poi ? 12 : 10)) return m;
  }
  for (const m of vis) if (m.tipo === "posicao" && b) {
    const cs = celulas(m.alvo.split(":")[1], m.pontos[0], m.rotacao || 0, m.caixa);
    if (cs && cs.some(([x, z]) => x === b[0] && z === b[1])) return m;
  }
  for (const m of vis) if (m.tipo === "linha" && distLinha(caminho(m.pontos, false), sx, sy) < 7) return m;
  for (const m of vis) if (m.tipo === "area") {
    const c = caminho(m.pontos, true);
    if (dentroPoli(c, sx, sy) || distLinha([...c, c[0]], sx, sy) < 6) return m;
  }
  return null;
}
function verticeEm(m, sx, sy) {
  if (!m || (m.tipo !== "area" && m.tipo !== "linha")) return -1;
  for (let i = 0; i < m.pontos.length; i++) {
    const [x, y] = telaBloco(m.pontos[i]); if (Math.abs(sx - x) < 7 && Math.abs(sy - y) < 7) return i;
  }
  return -1;
}

// ------------------------------------------------------------------ ferramentas

function usa(f) {
  ferr = f; rascunho = null;
  document.querySelectorAll("#ferramentas button").forEach(b => b.classList.toggle("ativo", b.dataset.f === f));
  $("#campo-area").style.display = f === "area" ? "" : "none";
  $("#campo-linha").style.display = f === "linha" ? "" : "none";
  $("#campo-cons").style.display = f === "construcao" ? "" : "none";
  $("#dica").textContent = {
    sel: "clique numa marca para ver e editar",
    area: "clique os cantos; Enter ou duplo clique fecha",
    linha: "clique os pontos; Enter ou duplo clique termina",
    lote: "rabisque a área do lote; Enter fecha; depois escreva o programa",
    alfinete: "clique onde vai o alfinete e escreva",
    construcao: "R gira; clique para pôr",
    gancho: "clique onde a quest acontece e escreva sobre o que ela é",
  }[f];
  if (f === "construcao" && $("#cons").value) planta($("#cons").value);
  pinta();
}
function fechaRascunho() {
  if (!rascunho) return;
  const pts = rascunho.pontos.filter((p, i, a) => !i || p[0] !== a[i - 1][0] || p[1] !== a[i - 1][1]);
  const min = rascunho.tipo === "area" ? 3 : 2;
  if (pts.length >= min) {
    const nova = { id: proximoId(), tipo: rascunho.tipo, classe: rascunho.classe, autor: "usuario", estado: "aceita", pontos: pts };
    if (nova.classe === "lote") nova.etapa = "rabisco";
    muda(() => marcas.push(nova)); selId = nova.id;
    if (nova.classe === "lote") { rascunho = null; usa("sel"); tudo(); $("#sel-texto")?.focus(); return; }
  }
  rascunho = null; tudo();
}
function clique(e) {
  const b = mouse.bloco;
  if (ferr === "sel") {
    const m = marcaEm(e.clientX, e.clientY);
    const hh = !m || m.tipo === "area" ? historiaEm(e.clientX, e.clientY) : null;   // o NPC vence a área embaixo
    if (hh) { hSel = hh; selId = null; return tudo(); }
    selId = m ? m.id : null; hSel = null; tudo();
    if (m && m.tipo === "alfinete") copiaTp(m.pontos[0]);
    return;
  }
  if (!b) return;
  if (ferr === "area" || ferr === "linha" || ferr === "lote") {
    if (!rascunho) rascunho = ferr === "lote" ? { tipo: "area", classe: "lote", pontos: [] } :
      { tipo: ferr, classe: $(ferr === "area" ? "#classe-area" : "#classe-linha").value, pontos: [] };
    if (rascunho.tipo === "area" && rascunho.pontos.length >= 3) {
      const [x, y] = telaBloco(rascunho.pontos[0]);
      if (Math.hypot(e.clientX - x, e.clientY - y) < 10) return fechaRascunho();
    }
    rascunho.pontos.push(b); pinta(); return;
  }
  if (ferr === "alfinete") {
    const nova = { id: proximoId(), tipo: "alfinete", autor: "usuario", estado: "aceita", pontos: [b], texto: "" };
    muda(() => marcas.push(nova)); selId = nova.id; usa("sel"); tudo();
    $("#dir textarea")?.focus(); return;
  }
  if (ferr === "gancho") {
    const nova = { id: proximoId(), tipo: "gancho", autor: "usuario", estado: "aceita", pontos: [b], texto: "" };
    muda(() => marcas.push(nova)); selId = nova.id; hSel = null; usa("sel"); tudo();
    $("#dir textarea")?.focus(); return;
  }
  if (ferr === "construcao" && $("#cons").value) {
    const nova = { id: proximoId(), tipo: "posicao", alvo: alvoDe($("#cons").value), autor: "usuario",
                   estado: "aceita", pontos: [b], rotacao: girar };
    muda(() => marcas.push(nova)); selId = nova.id; usa("sel");
  }
}

// ------------------------------------------------------------------ painéis

function tudo() { pinta(); painelDir(); lista(); listaHistoria(); }
function status(t, erro = false) { const s = $("#status"); s.textContent = t; s.classList.toggle("erro", erro); }
const esc_ = s => String(s ?? "").replace(/[&<>"]/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));
function mundo(p) { const o = EST.vitrine.origem_mundo; return [p[0] + o.x, p[1] + o.z]; }
// o /tp de um bloco local: em pé em cima do chão (ou da água)
function tp(p) { const w = mundo(p); return `/tp @s ${w[0]} ${topo(p[0], p[1]) + 1} ${w[1]}`; }
async function copiaTp(p) {
  if (!p) return status("mouse fora da vitrine", true);
  const t = tp(p);
  try { await navigator.clipboard.writeText(t); return status("copiado: " + t); } catch (e) { /* reserva abaixo */ }
  const ta = document.createElement("textarea");          // navegador sem permissão de clipboard: o jeito antigo
  ta.value = t; ta.style.position = "fixed"; ta.style.opacity = "0"; document.body.appendChild(ta);
  ta.select(); const ok = document.execCommand("copy"); ta.remove();
  status(ok ? "copiado: " + t : "não deu para copiar: " + t, !ok);
}

let painelDe = null;
function painelDir() {
  const el = $("#dir"), m = selId && acha(selId);
  if (!m) { if (hSel && HIST) return painelHistoria(); el.hidden = true; painelDe = null; return; }
  // escrevendo no painel da mesma marca: não refaz (perderia o texto e o foco)
  const foco = document.activeElement;
  if (painelDe === m.id && el.contains(foco) && foco.matches("textarea, input[type=text], input[type=number]")) return;
  painelDe = m.id;
  el.hidden = false;
  const p0 = m.tipo === "area" ? centro(m.pontos) : m.pontos[0], w = mundo(p0);
  let h = `<h3>${NOME[m.tipo]}${m.classe ? ": " + esc_(m.classe.replace("_", " ")) : ""}</h3>
    <div class="meta">${esc_(m.id)} · ${m.autor === "ia" ? "proposta da IA" : "minha"} · ${esc_(m.estado)}<br>
    ${m.tipo === "area" ? "centro" : "ponto"} local ${p0[0]}, ${p0[1]} · mundo ${w[0]}, ${w[1]} · chão y ${topo(p0[0], p0[1])}
    ${m.pontos.length > 1 ? `<br>${m.pontos.length} pontos` : ""}</div>`;
  const dono = !ehLote(m) && loteDe(m);
  if (dono) h += `<div class="meta">parte do lote <a href="#" id="vai-lote">${esc_(dono.id)}</a>: uma dica, a implantação é da IA</div>`;
  if (ehLote(m)) { el.innerHTML = h + painelLote(m); ligaLote(m); return; }
  if (m.tipo === "area" || m.tipo === "linha") {
    h += `<label class="linha-campo">classe <select id="sel-classe">${EST.classes[m.tipo].map(c =>
      `<option ${c === m.classe ? "selected" : ""}>${c}</option>`).join("")}</select></label>`;
  }
  if (m.tipo === "area" && TERRENO.includes(m.classe)) h += camposTerreno(m);
  if (m.tipo === "area" && m.classe === "relevo") {     // o pedido do /relevo (MESA_RELEVO.md, R1)
    h += `<div class="meta">pedido de relevo: escreva na nota o que quer sentir aqui (ex.: "um mirante com queda
      para o rio"). Na conversa: <code>/relevo ${esc_(m.id)}</code>. As propostas aparecem tracejadas e na prévia (E).</div>`;
    const r = relevoDe(m); if (r) h += htmlRelevo(r);
  } else if (m.relevo)
    h += `<div class="meta">gancho do relevo <a href="#" id="vai-relevo-de">${esc_(m.relevo)}</a>${m.por_que ? ": " + esc_(m.por_que) : ""}</div>`;
  if (m.tipo === "posicao") {
    const c = EST.construcoes.find(x => "construcao:" + x.id === m.alvo);
    h += `<div class="grupo"><button id="gira-e">↺ girar</button><button id="gira-d">girar ↻</button>
          <span class="meta">rotação ${m.rotacao || 0}°</span></div>`;
    if (c) h += `<dl><dt>função</dt><dd>${esc_(c.funcao)} (${esc_(c.estado)}${c.nota_olho != null ? ", nota " + c.nota_olho : ""})</dd>
      ${c.assinatura ? `<dt>assinatura</dt><dd>${esc_(c.assinatura)}</dd>` : ""}
      ${c.singular ? `<dt>singular</dt><dd>${esc_(c.singular)}</dd>` : ""}
      ${c.ocupantes.length ? `<dt>quem</dt><dd>${quem(c.ocupantes)}</dd>` : ""}</dl>`;
  }
  if (m.autor === "ia" && m.texto && m.tipo !== "alfinete") h += `<div class="proposta">${esc_(m.texto)}</div>`;
  if (m.tipo === "gancho") {
    const citam = HIST ? HIST.quests.filter(q => q.objetivos.some(o => o.lugar && o.lugar.ref === "marca:" + m.id)) : [];
    h += `<div class="historia"><div class="meta">na conversa: "/quest gancho ${esc_(m.id)}": a skill lê o texto e o lugar.
      Uma quest pode citar este ponto como <code>marca:${esc_(m.id)}</code>.</div>
      ${citam.length ? `<div>citado por: ${citam.map(q => `<a href="#" class="vai-q" data-q="${esc_(q.id)}">${esc_(q.titulo)}</a>`).join(", ")}</div>` : ""}</div>`;
  }
  h += `<label>${m.tipo === "alfinete" ? "o que vai aqui" : m.tipo === "gancho" ? "uma quest aqui, sobre isto" : "nota"}<textarea id="sel-texto" placeholder="ex.: ferraria aqui, de frente para a praça">${esc_(m.texto || "")}</textarea></label>`;
  h += `<div class="grupo">`;
  if (m.autor === "ia" && m.estado === "proposta") h += `<button id="aceita">aceitar</button><button id="descarta">descartar</button>`;
  if (m.estado === "descartada") h += `<button id="reabre">reabrir</button>`;
  h += `<button id="copia-tp">copiar /tp</button><button id="centra">centralizar</button><button id="apaga" class="perigo">apagar <kbd>Del</kbd></button></div>`;
  el.innerHTML = h;
  const sc = $("#sel-classe"); if (sc) sc.onchange = () => muda(() => { m.classe = sc.value; });
  const tx = $("#sel-texto");
  tx.onchange = () => muda(() => { if (tx.value.trim()) m.texto = tx.value.trim(); else delete m.texto; });
  tx.onkeydown = e => { if (e.key === "Enter" && !e.shiftKey) { e.preventDefault(); tx.blur(); } e.stopPropagation(); };
  const liga = (id, fn) => { const b = $("#" + id); if (b) b.onclick = fn; };
  liga("aceita", () => muda(() => {
    m.estado = "aceita";
    // a IA propôs outro lugar para uma construção: aceitar troca a marca antiga (ela fica descartada)
    const velha = m.tipo === "posicao" && m.sobre && acha(m.sobre);
    if (velha && velha.tipo === "posicao") velha.estado = "descartada";
  }));
  ligaTerreno(m);
  ligaRelevos($("#dir"));
  liga("t-previa", () => previaDaMarca(m));
  liga("vai-relevo-de", e => { e.preventDefault(); const r = RELEVOS.find(x => x.id === m.relevo), a = r && r.marca && acha(r.marca); if (a) { selId = a.id; centra(a); tudo(); } else if (r) previaDoRelevo(r); });
  liga("descarta", () => muda(() => { m.estado = "descartada"; }));
  liga("reabre", () => muda(() => { m.estado = m.autor === "ia" ? "proposta" : "aceita"; }));
  liga("apaga", apaga);
  liga("centra", () => centra(m));
  liga("copia-tp", () => copiaTp(p0));
  liga("gira-e", () => muda(() => { m.rotacao = ((m.rotacao || 0) + 270) % 360; }));
  liga("gira-d", () => muda(() => { m.rotacao = ((m.rotacao || 0) + 90) % 360; }));
  liga("vai-lote", e => { e.preventDefault(); selId = dono.id; centra(dono); tudo(); });
  document.querySelectorAll("#dir .vai-q").forEach(a => a.onclick = ev => { ev.preventDefault(); escolheHist({ tipo: "quest", id: a.dataset.q }); });
}
// o painel do lote: o programa, a etapa, as partes e a ficha do lugar
function painelLote(m) {
  const ps = partes(m), etapa = m.etapa || "rabisco";
  const props = ps.filter(p => p.autor === "ia" && p.estado === "proposta");
  const h = `<div class="lote"><label>programa (o que vai no lote)<textarea id="sel-texto"
      placeholder="ex.: a casa do fazendeiro, com celeiro e uma plantação bem irregular">${esc_(m.texto || "")}</textarea></label>
    <div class="etapas">${ETAPAS.map(e => `<span class="${e === etapa ? "agora" : ""}">${e.replace("_", " ")}</span>`).join("")}</div>
    <label class="linha-campo">etapa <select id="sel-etapa">${ETAPAS.map(e =>
      `<option ${e === etapa ? "selected" : ""}>${e}</option>`).join("")}</select></label>
    <dl><dt>partes (${ps.length})</dt><dd>${ps.length ? ps.map(p => `<div class="parte" data-id="${esc_(p.id)}">
      <span class="cor" style="background:${cor(p)}"></span>${esc_(nomeMarca(p))}${p.autor === "ia" ? ` <i>(IA, ${esc_(p.estado)})</i>` : ""}</div>`).join("")
      : `<span class="meta">nada dentro ainda: alfinetes, áreas e linhas dentro do lote viram dicas</span>`}</dd></dl>
    <div class="grupo"><button id="ficha">abrir a ficha do lugar</button>
      <button id="folha" title="out/lotes/${esc_(m.id)}/folha.png (python -m mesa lote ${esc_(m.id)} folha)">folha do lote</button>
      ${props.length ? `<button id="aceita-tudo">aceitar a implantação (${props.length})</button>` : ""}</div>
    ${m.relevo ? `<div class="meta">nasceu de um gancho do relevo ${esc_(m.relevo)}${m.por_que ? ": " + esc_(m.por_que) : ""}</div>` : ""}
    <div class="meta">na conversa: "constrói o lote ${esc_(m.id)}" (skill <code>/lote</code>); sem patamar bom, o /lote chama o <code>/relevo</code></div></div>`;
  return h + `<div class="grupo"><button id="copia-tp">copiar /tp</button><button id="centra">centralizar</button>
    <button id="apaga" class="perigo">apagar <kbd>Del</kbd></button></div>`;
}
function ligaLote(m) {
  const tx = $("#sel-texto");
  tx.onchange = () => muda(() => { if (tx.value.trim()) m.texto = tx.value.trim(); else delete m.texto; });
  tx.onkeydown = e => { if (e.key === "Enter" && !e.shiftKey) { e.preventDefault(); tx.blur(); } e.stopPropagation(); };
  const se = $("#sel-etapa"); se.onchange = () => muda(() => { m.etapa = se.value; });
  document.querySelectorAll("#dir .parte").forEach(el => el.onclick = () => { selId = el.dataset.id; const p = acha(selId); if (p) centra(p); tudo(); });
  $("#ficha").onclick = () => abreFicha(m);
  $("#folha").onclick = async () => {
    const r = await fetch(`lotes/${m.id}/folha.png`);           // o servidor só responde GET
    if (r.ok) window.open(`lotes/${m.id}/folha.png?t=${Date.now()}`, "_blank");
    else status(`sem folha ainda: a IA faz com 'python -m mesa lote ${m.id} folha' depois do desenho`, true);
  };
  const at = $("#aceita-tudo");
  if (at) at.onclick = () => muda(() => { for (const p of partes(m)) if (p.autor === "ia" && p.estado === "proposta") p.estado = "aceita"; });
  $("#apaga").onclick = apaga; $("#centra").onclick = () => centra(m); $("#copia-tp").onclick = () => copiaTp(centro(m.pontos));
}
const nomeMarca = m => m.tipo === "gancho" ? "gancho: " + (curto(m.texto, 18) || "sem texto") : m.tipo === "posicao" ? m.alvo.split(":")[1] : m.texto ? curto(m.texto, 24) : (m.classe || NOME[m.tipo]).replace("_", " ");
async function abreFicha(m) {
  // a ficha sai do lugar guardado pelo último `mesa terreno`/`construir` (segundos). A janela abre antes, no
  // clique, para o navegador não bloquear
  const w = window.open("about:blank", "_blank");
  status(`fazendo a ficha de ${m.id}…`);
  try {
    if (sujo.size) await salvar();
    const r = await fetch(`api/lote/${m.id}/ficha`, { method: "POST" }), j = await r.json();
    if (!r.ok) { status("ficha: " + (j.erros || []).join("; "), true); if (w) w.close(); return; }
    status(`ficha de ${m.id} pronta`);
    if (w) w.location = j.pagina; else window.open(j.pagina, "_blank");
  } catch (e) { status("ficha: " + e.message, true); if (w) w.close(); }
}
// os números de uma marca de terreno (MESA_PAGINA.md, seção 4.1)
function camposTerreno(m) {
  const num = (campo, rot, ph, min, max) => `<label class="linha-campo">${rot} <input type="number" id="t-${campo}"
      min="${min}" max="${max}" value="${m[campo] ?? ""}" placeholder="${ph}"></label>`;
  let h = `<div class="terreno">`;
  if (m.classe === "nivelar") {
    h += num("altura", "y do chão", "média de dentro", -60, 300);
    h += `<label class="linha-campo">borda <select id="t-borda">${["talude", "arrimo"].map(b =>
      `<option ${b === (m.borda || "talude") ? "selected" : ""}>${b}</option>`).join("")}</select></label>`;
    if ((m.borda || "talude") === "talude") h += num("largura", "rampa (blocos)", "6", 1, 40);
  } else if (m.classe === "elevar" || m.classe === "baixar") {
    h += num("quanto", "quanto (blocos)", "4", 1, 40) + num("largura", "rampa (blocos)", "8", 1, 40);
  } else h += num("largura", "borda (blocos)", "8", 1, 40);
  return h + `<div class="grupo"><button id="t-previa" title="o antes sem a marca e o depois com ela (segundos)">prévia desta marca</button></div>
    <div class="meta">a prévia diz quanto ela sobe e desce; o efeito no jogo sai no <code>mesa construir</code></div></div>`;
}
async function previaDaMarca(m) {
  if (sujo.size) await salvar();                         // o servidor lê a marca do marcas.json
  const xs = m.pontos.map(p => p[0]), zs = m.pontos.map(p => p[1]), g = 48 + (m.largura || 8);
  const x0 = Math.max(0, Math.min(...xs) - g), z0 = Math.max(0, Math.min(...zs) - g);
  previaRelevo(PREVIA ? PREVIA.de : "sul", { x0, z0, largura: Math.max(...xs) + g - x0, profundidade: Math.max(...zs) + g - z0,
    nome: "marca " + m.id, marca: m.id });
}
function ligaTerreno(m) {
  for (const campo of ["altura", "quanto", "largura"]) {
    const i = $("#t-" + campo); if (!i) continue;
    i.onchange = () => muda(() => { const v = i.value.trim(); if (v === "") delete m[campo]; else m[campo] = Math.round(+v); });
    i.onkeydown = e => { if (e.key === "Enter") { e.preventDefault(); i.blur(); } e.stopPropagation(); };
  }
  const b = $("#t-borda"); if (b) b.onchange = () => muda(() => { m.borda = b.value; });
}
function quem(ocs) {          // um ocupante por linha, com os papéis juntos ("mora em, trabalha em")
  const por = new Map();
  for (const o of ocs) { if (!por.has(o.id)) por.set(o.id, { ...o, papeis: [] }); por.get(o.id).papeis.push(o.papel.replace("_", " ")); }
  return [...por.values()].map(o => `${esc_(o.nome || o.id)} (${esc_(o.oficio)}): ${esc_(o.papeis.join(", "))}`).join("<br>");
}
function apaga() { if (!selId) return; const id = selId; selId = null; muda(() => { marcas = marcas.filter(m => m.id !== id); }); }
function centra(m) {
  const [x, y] = telaBloco(m.tipo === "area" ? centro(m.pontos) : m.pontos[0]);
  ox += innerWidth / 2 - x; oy += innerHeight / 2 - y; pinta();
}
function lista() {
  refrescaProntos();
  const grupos = [["minhas marcas", m => m.autor !== "ia"], ["propostas da IA", m => m.autor === "ia"]];
  let h = "";
  // as partes de um lote aparecem debaixo dele (as do usuário e as propostas da IA sobre o lote)
  const deLote = new Set();
  for (const l of marcas) if (ehLote(l) && l.estado !== "descartada") for (const p of partes(l)) deLote.add(p.id);
  for (const [titulo, f] of grupos) {
    const ms = marcas.filter(m => f(m) && !deLote.has(m.id) && (m.estado !== "descartada" || mostrar.descartadas)
      && (!modoRelevo || ehTerreno(m))
      && (mostrar.prontos || !PRONTOS.has(m.id) || m.id === selId));
    if (!ms.length) continue;
    h += `<h4>${titulo} (${ms.length})</h4>`;
    const item = (m, cls = "") => `<div class="item ${cls} ${m.id === selId ? "sel" : ""} ${m.autor === "ia" ? "ia" : ""}" data-id="${esc_(m.id)}">
        <span class="cor" style="background:${cor(m)}"></span>${esc_(ehLote(m) ? "lote " + m.id + (m.texto ? ": " + curto(m.texto, 18) : "") : nomeMarca(m))}${m.estado === "feita" ? " ✓" : ""}</div>`;
    for (const m of ms) {
      h += item(m);
      if (ehLote(m) && (mostrar.prontos || !PRONTOS.has(m.id) || m.id === selId)) for (const p of partes(m)) h += item(p, "parte-de");
    }
  }
  // as propostas de terreno (R3): cada relevo com proposta ou rascunho; no modo relevo, também os que já valem
  const rels = RELEVOS.filter(r => r.estado !== "aceita" || modoRelevo);
  if (rels.length) h = `<h4>propostas de terreno (${rels.filter(r => r.estado === "proposta").length})</h4>` + rels.map(r => htmlRelevo(r, true)).join("") + h;
  const ocultas = marcas.filter(m => PRONTOS.has(m.id) && m.id !== selId).length;
  if (!mostrar.prontos && ocultas) h += `<div class="dica">${ocultas} marca(s) já no jogo escondidas (camada "já no jogo")</div>`;
  $("#lista").innerHTML = h || `<span class="dica">nenhuma marca ainda</span>`;
  document.querySelectorAll("#lista .item").forEach(el => el.onclick = () => {
    selId = el.dataset.id; const m = acha(selId); if (m) centra(m); tudo();
  });
  ligaRelevos($("#lista"));
}

// o antes e o depois do último construir: troca os ladrilhos (a altura do clique continua a de agora)
function trocaAntes() {
  if (!EST.antes) return;
  fonte = fonte === "regiao" ? "regiao_antes" : "regiao";
  $("#antes").innerHTML = `vendo: ${fonte === "regiao" ? "depois" : "antes"} <kbd>B</kbd>`;
  $("#antes").classList.toggle("ativo", fonte !== "regiao");
  CIMA = new Image(); CIMA.onload = () => pinta(); CIMA.src = fonte + "/cima.jpg";
  status(fonte === "regiao" ? "depois do último construir" : "antes do último construir");
  pinta();
}
// A página lê os diagnósticos prontos. Mover a câmera da Mesa não muda os pontos de estudo.
function leituraArte(r) {
  if (r.erro) return `<div class="aviso">Leitura pendente · ${esc_(r.erro)}</div>`;
  const m = r.medidas, comp = r.comparacao;
  const pc = k => {
    const d = comp?.diferencas[k];
    return m[k] == null ? "—" : `${m[k].toLocaleString("pt-BR")}%` +
      (d ? ` (${d > 0 ? "+" : ""}${d.toLocaleString("pt-BR")} pp)` : "");
  };
  const titulo = r.foto ? r.foto + " · " + r.fonte : ({previa: "Montagem", motor: "Motor"}[r.fonte] || "Save");
  let h = `<details><summary>${esc_(titulo)}</summary><div class="meta">${esc_(r.quando.replace("T", " "))}</div>`;
  if (comp) h += `<div class="meta">Δ desde ${esc_(comp.quando.replace("T", " "))}</div>`;
  if (r.foto) return h + `Contraste ${pc("contraste")} · croma ${pc("croma")}<br>
    Sombras ${pc("sombras")} · luzes ${pc("luzes")}</details>`;
  for (const s of r.avisos) h += `<div class="aviso">${esc_(s)}</div>`;
  h += '<div class="meta">Dourado indica o marco. Tons escuros estão mais perto. O mais claro indica vista livre até o limite.</div>';
  for (const v of r.vistas) {
    const valor = k => pc(v.nome + "." + k);
    h += `<div class="vista"><button data-olho="${esc_(v.olho.join(","))}">${esc_(v.nome)} <span>ir à câmera ↗</span></button>
      <img alt="Profundidade e silhueta em ${esc_(v.nome)}" src="data:image/png;base64,${esc_(v.imagem)}">
      ${esc_(v.intencao)}<div class="meta">Marco ${valor("marco")} · visível ${valor("visivel")} · recorte ${valor("recorte")}<br>
      Água ${valor("agua")} · vegetação ${valor("vegetacao")} · local ${valor("flora_local")}<br>
      Perto ${valor("perto")} · meio ${valor("meio")} · fundo ${valor("fundo")}</div>`;
    if (v.amostras) {
      h += `<details><summary>Variação ao redor da câmera</summary>`;
      for (const a of v.amostras) {
        const [dx, dz] = a.desvio, [x, y, z] = v.olho;
        const info = Object.entries(a.valores).map(([k, n]) => n == null ? k + " —" : k + " " + n.toLocaleString("pt-BR") + "%");
        h += `<button data-olho="${esc_([x+dx, y, z+dz].join(","))}">Δ x, z · ${esc_(dx)}, ${esc_(dz)}<br>${esc_(info.join(" · "))}</button>`;
      }
      h += "</details>";
    }
    h += "</div>";
  }
  return h + "</details>";
}

let ultimaArte = "";
async function carregaArte() {
  try {
    const resp = await fetch("api/arte", {cache: "no-store"});
    if (!resp.ok) throw new Error(resp.status);
    const dados = await resp.json(), versao = JSON.stringify(dados);
    if (versao === ultimaArte) return;
    const lista = $("#arte-lista");
    const abertos = new Set([...lista.querySelectorAll("details[open] > summary")].map(s => s.textContent));
    lista.innerHTML = dados.map(d => {
      if (d.erro) return `<div class="aviso">${esc_(d.lugar)} · ${esc_(d.erro)}</div>`;
      const faltam = d.fotos.filter(id => !d.leituras.some(r => r.foto === id));
      const aviso = d.leituras.filter(r => r.avisos?.length || r.erro).length;
      return `<section><b>${esc_(d.marco)}</b> · ${esc_(d.lugar)}
        ${Object.entries(d.ciclos || {}).map(([nome, c]) =>
          `<div class="meta">${esc_(nome)} · ${esc_(c.papel)} · ${c.voltas}/3 voltas<br>${esc_(c.acao)}
          ${c.comparar ? `<br><a target="_blank" rel="noopener" href="passagem/${encodeURIComponent(d.lugar)}/ciclos/${encodeURIComponent(nome)}/volta_${c.voltas}/comparar.html">Comparar vistas</a>` : ""}</div>`).join("")}
        ${aviso ? '<div class="aviso">Há vistas para revisar</div>' : ""}
        ${d.leituras.map(leituraArte).join("")}
        ${d.leituras.some(r => r.vistas) ? "" : '<div class="meta">Aguardando montagem ou avaliação do save.</div>'}
        ${faltam.length ? `<div class="meta">Fotos pendentes · ${esc_(faltam.join(", "))}</div>` : ""}</section>`;
    }).join("");
    lista.querySelectorAll("details").forEach(d => d.open = abertos.has(d.querySelector("summary").textContent));
    lista.querySelectorAll("[data-olho]").forEach(b => b.onclick = () => {
      const [x, , z] = b.dataset.olho.split(",").map(Number);
      esc = Math.max(esc, vista === "iso" ? 0.45 : 3);
      centraPonto([Math.floor(x), Math.floor(z)]); pinta();
      status(`Câmera em ${x}, ${z}`);
    });
    $("#arte").hidden = !dados.length;
    ultimaArte = versao;
  } catch (e) { console.warn("Direção de arte indisponível", e); }
}

async function relatorio() {
  try {
    const r = await fetch("api/construir"); if (!r.ok) return;
    const j = await r.json();
    let h = `<div class="meta">${esc_(j.quando)} · ${{save: "no save (é só subir o servidor)", pendente: "pendente: instala quando o servidor parar", nao: "não foi para o save"}[j.exportou] || j.exportou}</div>`;
    for (const o of j.obras) {
      h += `<div class="obra"><b>${esc_(o.id)}</b> <span class="meta">(${esc_(o.marca)}) piso y ${o.y0} · corte/aterro ${o.foge[0]} (p90 ${o.foge[1]})</span>`;
      for (const a of o.avisos) h += `<div class="aviso">${esc_(a)}</div>`;
      if (o.inspetor.length) h += `<div class="meta">inspetor no lugar: ${o.inspetor.length} aviso(s)</div>`;
      h += `</div>`;
    }
    if (j.pecas.length) h += `<div class="meta">peças: ${j.pecas.map(p => esc_(p.nome)).join(", ")}</div>`;
    for (const n of j.notas) h += `<div class="meta">${esc_(n)}</div>`;
    $("#relatorio").innerHTML = h; $("#construido").hidden = false;
  } catch (e) { /* sem relatório */ }
}

// ------------------------------------------------------------------ história (Q3, HISTORIA_MODELO.md seção 9)
// O mapa vem de /api/historia (historia/mapa.py): NPCs no posto da construção do ocupante, quests com os lugares
// dos objetivos, arcos como ligações e os problemas do verificador com o ponto do mapa. Só leitura: a história
// se escreve nos YAML de historia/ (ou pela skill /quest), nunca aqui.

const COR_NPC = "#35d6b4";
const npcDe = id => HIST && HIST.npcs.find(n => n.id === id);
const questDe = id => HIST && HIST.quests.find(q => q.id === id);
const arcoDe = id => HIST && HIST.arcos.find(a => a.id === id);
function corArco(id) { let h = 7; for (const c of id) h = (h * 31 + c.charCodeAt(0)) % 360; return `hsl(${h}, 75%, 62%)`; }
const histVisivel = () => HIST && mostrar.historia && mostrar.marcas && !foco && !modoRelevo;
// a quest e os NPCs que estão acesos agora (a escolhida, ou as do NPC escolhido)
function acesos() {
  const out = { quests: new Set(), npcs: new Set() };
  if (!hSel || !HIST) return out;
  if (hSel.tipo === "quest") out.quests.add(hSel.id);
  if (hSel.tipo === "npc") { out.npcs.add(hSel.id); for (const q of npcDe(hSel.id)?.quests || []) out.quests.add(q.id); }
  for (const qid of out.quests) {
    const q = questDe(qid); if (!q) continue;
    for (const n of [q.oferece, q.entrega, ...q.objetivos.map(o => o.npc)]) if (n) out.npcs.add(n);
  }
  return out;
}
function circulo(cx, cz, r) {
  const pts = [];
  for (let i = 0; i < 28; i++) { const a = i / 28 * 2 * Math.PI; pts.push([cx - 0.5 + Math.cos(a) * r, cz - 0.5 + Math.sin(a) * r]); }
  return caminho(pts, true);
}
function pintaHistoria() {
  if (!histVisivel()) return;
  const ac = acesos(), algum = ac.quests.size > 0;
  // os arcos: do NPC que oferece até o lugar ou o NPC de cada objetivo
  for (const a of HIST.arcos) {
    const c = corArco(a.id);
    for (const l of a.ligacoes) {
      const n0 = npcDe(l.de); if (!n0 || !n0.ponto) continue;
      const alvo = l.para_npc ? npcDe(l.para_npc)?.ponto : l.para_lugar ? [l.para_lugar.x - 0.5, l.para_lugar.z - 0.5] : null;
      if (!alvo) continue;
      const forte = ac.quests.has(l.quest);
      const p0 = telaBloco(n0.ponto), p1 = telaBloco(alvo);
      ctx.globalAlpha = forte ? 1 : algum ? 0.2 : 0.75;
      ctx.setLineDash(l.para_npc ? [2, 4] : [8, 5]); ctx.lineWidth = forte ? 3 : 1.6; ctx.strokeStyle = c;
      ctx.beginPath(); ctx.moveTo(p0[0], p0[1] - 16); ctx.lineTo(p1[0], p1[1] - (l.para_npc ? 16 : 0)); ctx.stroke();
    }
  }
  ctx.setLineDash([]); ctx.globalAlpha = 1;
  // a quest acesa: os lugares dos objetivos
  for (const qid of ac.quests) {
    const q = questDe(qid); if (!q) continue;
    const c = corArco(q.arco);
    q.objetivos.forEach((o, i) => {
      if (!o.lugar) return;
      const p = circulo(o.lugar.x, o.lugar.z, o.lugar.raio);
      ctx.beginPath(); p.forEach(([x, y], k) => k ? ctx.lineTo(x, y) : ctx.moveTo(x, y)); ctx.closePath();
      ctx.fillStyle = "rgba(53, 214, 180, .16)"; ctx.fill();
      ctx.lineWidth = 2.5; ctx.strokeStyle = c; ctx.stroke();
      const [x, y] = telaBloco([Math.floor(o.lugar.x), Math.floor(o.lugar.z)]);
      etiqueta(`${i + 1}. ${curto(o.texto, 30)}`, x, y - 4, "#0f3d36e0");
    });
  }
  // os NPCs: um boneco no posto
  for (const n of HIST.npcs) {
    if (!n.ponto) continue;
    const [x, y] = telaBloco(n.ponto), sel = hSel && hSel.tipo === "npc" && hSel.id === n.id;
    const aceso = ac.npcs.has(n.id), apaga = algum && !aceso;
    ctx.globalAlpha = apaga ? 0.45 : 1;
    ctx.fillStyle = COR_NPC; ctx.strokeStyle = sel ? "#fff" : "#062a24"; ctx.lineWidth = sel ? 3 : 1.5;
    ctx.beginPath(); ctx.moveTo(x - 6, y); ctx.quadraticCurveTo(x, y - 16, x + 6, y); ctx.closePath(); ctx.fill(); ctx.stroke();
    ctx.beginPath(); ctx.arc(x, y - 17, sel || aceso ? 6 : 5, 0, 7); ctx.fill(); ctx.stroke();
    if (n.quests.length) { ctx.fillStyle = "#ffd84a"; ctx.beginPath(); ctx.arc(x + 6, y - 22, 3, 0, 7); ctx.fill(); }
    ctx.globalAlpha = 1;
    if (sel || aceso || n.id === hoverNpc || mostrar.nomes) etiqueta(n.nome, x, y - 26, "#0f3d36e0");
  }
  // os problemas do verificador: um selo no ponto (erro vermelho, aviso âmbar), com a conta
  const por = new Map();
  for (const p of HIST.problemas) if (p.ponto) {
    const k = p.ponto.join(","); if (!por.has(k)) por.set(k, { ponto: p.ponto, erro: 0, aviso: 0 });
    por.get(k)[p.nivel === "erro" ? "erro" : "aviso"]++;
  }
  for (const g of por.values()) {
    const [x, y] = telaBloco([Math.floor(g.ponto[0]), Math.floor(g.ponto[1])]);
    ctx.fillStyle = g.erro ? "#ef4b42" : "#ffb23f"; ctx.strokeStyle = "#000"; ctx.lineWidth = 1.5;
    ctx.beginPath(); ctx.arc(x + 12, y - 30, 7, 0, 7); ctx.fill(); ctx.stroke();
    ctx.fillStyle = "#000"; ctx.font = "bold 11px system-ui"; ctx.textAlign = "center";
    ctx.fillText(String(g.erro + g.aviso), x + 12, y - 26);
  }
}
// o que da história está sob o cursor: {tipo: "npc", id} ou o selo de problema (escolhe o dono dele)
function historiaEm(sx, sy) {
  if (!histVisivel()) return null;
  for (const n of HIST.npcs) {
    if (!n.ponto) continue;
    const [x, y] = telaBloco(n.ponto);
    if (Math.hypot(sx - x, sy - y + 12) < 11) return { tipo: "npc", id: n.id };
  }
  for (const p of HIST.problemas) {
    if (!p.ponto) continue;
    const [x, y] = telaBloco([Math.floor(p.ponto[0]), Math.floor(p.ponto[1])]);
    if (Math.hypot(sx - x - 12, sy - y + 30) < 8) return donoProblema(p);
  }
  return null;
}
function donoProblema(p) {
  const [tipo, resto] = p.onde.split(":"), id = (resto || "").split(/[ .(]/)[0];
  if (tipo === "npc" && npcDe(id)) return { tipo: "npc", id };
  if (tipo === "quest" && questDe(id)) return { tipo: "quest", id };
  return null;
}
function centraPonto(p) {
  const [x, y] = telaBloco(p); ox += innerWidth / 2 - x; oy += innerHeight / 2 - y;
}
function escolheHist(h) {
  if (!h) return;
  hSel = h; selId = null;
  if (h.tipo === "npc") { const n = npcDe(h.id); if (n && n.ponto) centraPonto(n.ponto); }
  if (h.tipo === "quest") {
    const q = questDe(h.id), n = q && npcDe(q.oferece), l = q && q.objetivos.find(o => o.lugar);
    if (n && n.ponto) centraPonto(n.ponto); else if (l) centraPonto([Math.floor(l.lugar.x), Math.floor(l.lugar.z)]);
  }
  tudo();
}
const probsDe = onde => (HIST?.problemas || []).filter(p => p.onde === onde || /^[ .(]/.test(p.onde.slice(onde.length)) && p.onde.startsWith(onde));
function htmlProbs(lista) {
  return lista.map(p => `<div class="prob ${p.nivel === "erro" ? "erro" : "aviso"}">${esc_(p.codigo)} ${esc_(p.mensagem)}</div>`).join("");
}
const linkNpc = id => { const n = npcDe(id); return n ? `<a href="#" class="vai-n" data-n="${esc_(id)}">${esc_(n.nome)}</a>` : esc_(id || "—"); };
const linkQuest = id => { const q = questDe(id); return q ? `<a href="#" class="vai-q" data-q="${esc_(id)}">${esc_(q.titulo)}</a>` : esc_(id); };
function tpNpc(n) { const w = mundo(n.ponto); return `/tp @s ${w[0] + 0.5} ${n.y} ${w[1] + 0.5} ${n.olhar} 0`; }
function painelHistoria() {
  const el = $("#dir");
  el.hidden = false; painelDe = null;
  let h = "";
  if (hSel.tipo === "npc") {
    const n = npcDe(hSel.id);
    if (!n) { hSel = null; el.hidden = true; return; }
    h += `<h3>${esc_(n.nome)}${n.titulo ? ` <span class="meta">· ${esc_(n.titulo)}</span>` : ""}</h3>
      <div class="meta">npc:${esc_(n.id)} · região ${esc_(n.regiao)}${n.canone ? " · cânone" : ""}${n.aposentado ? " · aposentado" : ""}</div>
      <div class="historia"><dl>
      <dt>ocupante</dt><dd>${esc_(n.ocupante || "nenhum")}${n.oficio ? ` (${esc_(n.oficio)})` : ""}</dd>`;
    if (n.ponto) {
      const w = mundo(n.ponto);
      h += `<dt>onde fica</dt><dd>${esc_(n.construcao)}, posto ${esc_(n.posto)}<br>
        <span class="meta">local ${n.ponto[0]}, ${n.ponto[1]} · mundo ${w[0] + 0.5} ${n.y} ${w[1] + 0.5} · olhar ${n.olhar}°</span></dd>`;
    } else h += `<dt>onde fica</dt><dd class="aviso">não aparece no jogo: ${esc_(n.sem_lugar)}</dd>`;
    if (n.visivel_quando.length) h += `<dt>aparece quando</dt><dd>${n.visivel_quando.map(esc_).join("; ")}</dd>`;
    h += `<dt>quests (${n.quests.length})</dt><dd>${n.quests.length ? n.quests.map(q => `${linkQuest(q.id)} <span class="meta">(${esc_(q.papel)})</span>`).join("<br>") : `<span class="meta">nenhuma ainda</span>`}</dd>`;
    h += `</dl></div>${htmlProbs(probsDe("npc:" + n.id))}`;
    h += `<div class="meta">a fala e a identidade estão em historia/${esc_(n.regiao)}/npcs/${esc_(n.id)}.yaml; o lugar vem do ocupante e do posto da construção</div>`;
    h += `<div class="grupo">${n.ponto ? `<button id="h-tp">copiar /tp</button><button id="h-centra">centralizar</button>` : ""}</div>`;
    el.innerHTML = h;
    const tp = $("#h-tp"); if (tp) tp.onclick = () => copiaTexto(tpNpc(n));
    const ce = $("#h-centra"); if (ce) ce.onclick = () => { centraPonto(n.ponto); pinta(); };
  } else {
    const q = questDe(hSel.id);
    if (!q) { hSel = null; el.hidden = true; return; }
    const a = arcoDe(q.arco);
    h += `<h3>${esc_(q.titulo)}</h3>
      <div class="meta">quest:${esc_(q.id)} · ${esc_(q.tipo)} · arco ${esc_(a ? a.titulo : q.arco)}${q.canone ? " · cânone" : ""}${q.aposentada ? " · aposentada" : ""}</div>
      <div class="historia"><dl>
      <dt>oferece</dt><dd>${linkNpc(q.oferece)}${q.entrega && q.entrega !== q.oferece ? ` · entrega a ${linkNpc(q.entrega)}` : ""}</dd>
      ${q.requer.length ? `<dt>exige</dt><dd>${q.requer.map(esc_).join("; ")}</dd>` : ""}
      <dt>objetivos</dt><dd>${q.objetivos.map((o, i) => `<div class="obj">${i + 1}. ${esc_(o.texto)}${o.lugar ? ` <span class="meta">em ${esc_(o.lugar.nome)} (${esc_(o.lugar.ref)})</span>` : ""}${o.npc ? ` <span class="meta">· ${linkNpc(o.npc)}</span>` : ""}</div>`).join("")}</dd>
      ${q.produz.length ? `<dt>produz</dt><dd>${q.produz.map(m => "marco " + esc_(m)).join(", ")}</dd>` : ""}
      ${a && a.premissa ? `<dt>o arco</dt><dd>${esc_(a.premissa)}</dd>` : ""}
      </dl></div>${htmlProbs(probsDe("quest:" + q.id))}`;
    el.innerHTML = h;
  }
  document.querySelectorAll("#dir .vai-n").forEach(x => x.onclick = ev => { ev.preventDefault(); escolheHist({ tipo: "npc", id: x.dataset.n }); });
  document.querySelectorAll("#dir .vai-q").forEach(x => x.onclick = ev => { ev.preventDefault(); escolheHist({ tipo: "quest", id: x.dataset.q }); });
}
async function copiaTexto(t) {
  try { await navigator.clipboard.writeText(t); return status("copiado: " + t); } catch (e) { /* abaixo */ }
  const ta = document.createElement("textarea");
  ta.value = t; ta.style.position = "fixed"; ta.style.opacity = "0"; document.body.appendChild(ta);
  ta.select(); const ok = document.execCommand("copy"); ta.remove();
  status(ok ? "copiado: " + t : "não deu para copiar: " + t, !ok);
}
function listaHistoria() {
  const el = $("#hist");
  if (!el) return;
  el.hidden = !HIST;
  if (!HIST) return;
  const sel = (t, id) => hSel && hSel.tipo === t && hSel.id === id ? "sel" : "";
  let h = `<h4>NPCs (${HIST.npcs.length})</h4>`;
  for (const n of HIST.npcs) h += `<div class="item ${n.ponto ? "" : "sem"} ${sel("npc", n.id)}" data-t="npc" data-id="${esc_(n.id)}"
      title="${esc_(n.sem_lugar || (n.construcao + ", " + n.posto))}"><span class="cor" style="background:${COR_NPC}"></span>${esc_(n.nome)}
      <span class="meta">${esc_(n.oficio || n.titulo || "")}${n.ponto ? "" : " · sem lugar"}</span></div>`;
  for (const a of HIST.arcos) {
    h += `<h4><span style="color:${corArco(a.id)}">■</span> ${esc_(a.titulo)}</h4>`;
    for (const qid of a.quests) { const q = questDe(qid); if (q) h += `<div class="item quest ${sel("quest", q.id)}" data-t="quest" data-id="${esc_(q.id)}">${esc_(q.titulo)}</div>`; }
  }
  if (!HIST.quests.length) h += `<div class="dica">nenhuma quest nesta vitrine ainda (Q4: /quest)</div>`;
  const ganchos = marcas.filter(m => m.tipo === "gancho" && m.estado !== "descartada");
  if (ganchos.length) {
    h += `<h4>ganchos (${ganchos.length})</h4>`;
    for (const g of ganchos) h += `<div class="item" data-t="gancho" data-id="${esc_(g.id)}"><span class="cor" style="background:${COR.gancho}"></span>${esc_(g.id)}: ${esc_(curto(g.texto, 22) || "sem texto")}</div>`;
  }
  const er = HIST.problemas.filter(p => p.nivel === "erro").length, av = HIST.problemas.length - er;
  h += `<h4>verificador: ${er} erro(s), ${av} aviso(s)</h4>`;
  HIST.problemas.forEach((p, i) => { h += `<div class="prob ${p.nivel === "erro" ? "erro" : "aviso"}" data-p="${i}">${esc_(p.codigo)} ${esc_(p.onde)}: ${esc_(curto(p.mensagem, 80))}</div>`; });
  $("#hist-lista").innerHTML = h;
  document.querySelectorAll("#hist .item").forEach(x => x.onclick = () => {
    if (x.dataset.t === "gancho") { selId = x.dataset.id; hSel = null; const m = acha(selId); if (m) centra(m); return tudo(); }
    escolheHist({ tipo: x.dataset.t, id: x.dataset.id });
  });
  document.querySelectorAll("#hist .prob").forEach(x => x.onclick = () => escolheHist(donoProblema(HIST.problemas[+x.dataset.p])));
}
async function vigiaHistoria() {
  try {
    const r = await fetch("api/historia"), j = await r.json();
    if (!r.ok) { status("história: " + (j.erros || []).join("; "), true); return; }
    if (!HIST || j.versao !== HIST.versao) {
      HIST = j;
      if (hSel && !(hSel.tipo === "npc" ? npcDe(hSel.id) : questDe(hSel.id))) hSel = null;
      tudo();
    }
  } catch (e) { /* sem servidor: o vigia das marcas já avisa */ }
}

// ------------------------------------------------------------------ eventos

function trocaVista() {
  const c = escolhe(innerWidth / 2, innerHeight / 2) || [TX >> 1, TZ >> 1];
  const k = 11.3;                                     // px de largura de um bloco: isométrico ~ 11,3 x vista de cima
  vista = vista === "iso" ? "cima" : "iso";
  esc = vista === "cima" ? esc * k : esc / k;
  const [x, y] = telaBloco(c); ox += innerWidth / 2 - x; oy += innerHeight / 2 - y;
  $("#vista").innerHTML = `vista: ${vista === "iso" ? "isométrica" : "de cima"} <kbd>Tab</kbd>`;
  pinta();
}

cv.onmousedown = e => {
  mouse.sx = e.clientX; mouse.sy = e.clientY; mouse.bloco = escolhe(e.clientX, e.clientY);
  let s = selId && acha(selId);
  press = { sx: e.clientX, sy: e.clientY, ox, oy, arrastando: false, botao: e.button };
  if (e.button === 0 && ferr === "sel") {
    // alfinete e construção arrastam direto; área e linha só depois de selecionadas
    const sob = marcaEm(e.clientX, e.clientY);
    if (sob && sob !== s && (sob.tipo === "alfinete" || sob.tipo === "posicao" || sob.tipo === "gancho")) { s = sob; selId = sob.id; hSel = null; tudo(); }
  }
  if (e.button === 0 && ferr === "sel" && s) {
    const i = verticeEm(s, e.clientX, e.clientY);
    if (i >= 0) { press.modo = "vertice"; press.i = i; press.antes = copia(marcas); }
    else if (marcaEm(e.clientX, e.clientY) === s && mouse.bloco) {
      press.modo = "mover"; press.b0 = mouse.bloco; press.p0 = copia(s.pontos); press.antes = copia(marcas);
    }
  }
};
onmousemove = e => {
  mouse.sx = e.clientX; mouse.sy = e.clientY;
  if (e.target === cv || press) mouse.bloco = INFO ? escolhe(e.clientX, e.clientY) : null;
  if (press) {
    if (!press.arrastando && Math.hypot(e.clientX - press.sx, e.clientY - press.sy) > 4) press.arrastando = true;
    if (press.arrastando) {
      const s = selId && acha(selId);
      if (press.modo === "vertice" && s && mouse.bloco) s.pontos[press.i] = mouse.bloco;
      else if (press.modo === "mover" && s && mouse.bloco) {
        const dx = mouse.bloco[0] - press.b0[0], dz = mouse.bloco[1] - press.b0[1];
        s.pontos = press.p0.map(([x, z]) => [Math.max(0, Math.min(TX - 1, x + dx)), Math.max(0, Math.min(TZ - 1, z + dz))]);
      } else { ox = press.ox + e.clientX - press.sx; oy = press.oy + e.clientY - press.sy; cv.classList.add("arrasta"); }
    }
  }
  if (ferr === "sel" && !press?.arrastando && e.target === cv) {
    const h = marcaEm(e.clientX, e.clientY); const id = h ? h.id : null;
    const hn = historiaEm(e.clientX, e.clientY), nid = hn && hn.tipo === "npc" ? hn.id : null;
    if (id !== hoverId || nid !== hoverNpc) { hoverId = id; hoverNpc = nid; cv.style.cursor = id || hn ? "pointer" : ""; }
  } else if (hoverId) hoverId = null;
  const b = mouse.bloco;
  if (b && EST) { const w = mundo(b); $("#cursor").textContent = `local ${b[0]}, ${b[1]} · mundo ${w[0]} ${topo(b[0], b[1]) + 1} ${w[1]}`; }
  pinta();
};
onmouseup = e => {
  if (!press) return;
  const p = press; press = null; cv.classList.remove("arrasta");
  if ((p.modo === "vertice" || p.modo === "mover") && p.arrastando) {
    if (diferenca(p.antes, marcas)) { desfazer.push(p.antes); refazer.length = 0; agendaSalvar(); }
    tudo(); return;
  }
  if (!p.arrastando && p.botao === 0 && e.target === cv) { mouse.bloco = escolhe(e.clientX, e.clientY); clique(e); }
};
cv.ondblclick = e => { if (rascunho) { rascunho.pontos.pop(); fechaRascunho(); } };
cv.oncontextmenu = e => e.preventDefault();
cv.onwheel = e => {
  e.preventDefault();
  const k = Math.exp(-e.deltaY * 0.0015), lim = vista === "iso" ? [0.01, 4] : [0.1, 40];
  const ne = Math.min(lim[1], Math.max(lim[0], esc * k)), r = ne / esc;
  ox = e.clientX - (e.clientX - ox) * r; oy = e.clientY - (e.clientY - oy) * r; esc = ne; pinta();
};
onkeydown = e => {
  if (e.target.matches("textarea, input, select")) return;
  const k = e.key.toLowerCase();
  if ((e.ctrlKey || e.metaKey) && k === "z") { e.preventDefault(); return e.shiftKey ? volta(refazer, desfazer) : volta(desfazer, refazer); }
  if ((e.ctrlKey || e.metaKey) && k === "y") { e.preventDefault(); return volta(refazer, desfazer); }
  if (e.ctrlKey || e.metaKey || e.altKey) return;
  if (k === "tab") { e.preventDefault(); return trocaVista(); }
  if (k === "0") { cabe(); return pinta(); }
  if (k === "b") return trocaAntes();
  if (k === "t") return copiaTp(mouse.bloco);
  if (k === "f") return trocaFoco();
  if (k === "h") return trocaMarcas();
  if (k === "m") return trocaModoRelevo();
  if (k === "e") return previaRelevo(PREVIA ? PREVIA.de : "sul", PREVIA && !selId ? PREVIA.caixa : null);
  if (k === "escape") { if (rascunho) rascunho = null; else if (ferr !== "sel") usa("sel"); else { selId = null; hSel = null; } return tudo(); }
  if (k === "enter") return fechaRascunho();
  if (k === "backspace" && rascunho) { rascunho.pontos.pop(); return pinta(); }
  if (k === "delete" || k === "backspace") return apaga();
  if (k === "r") {
    if (ferr === "construcao") { girar = (girar + 90) % 360; return pinta(); }
    const s = selId && acha(selId); if (s && s.tipo === "posicao") muda(() => { s.rotacao = ((s.rotacao || 0) + 90) % 360; });
    return;
  }
  const f = { v: "sel", a: "area", l: "linha", p: "alfinete", c: "construcao", o: "lote", g: "gancho" }[k];
  if (f) usa(f);
};
onresize = tamanho;
document.querySelectorAll("#ferramentas button").forEach(b => b.onclick = () => usa(b.dataset.f));
$("#previa-botao").onclick = () => previaRelevo(PREVIA ? PREVIA.de : "sul");
document.querySelectorAll("[data-m]").forEach(i => {
  i.checked = !!mostrar[i.dataset.m];
  i.onchange = () => { mostrar[i.dataset.m] = i.checked; guardaCamadas(); tudo(); };
});
function trocaMarcas() {
  mostrar.marcas = !mostrar.marcas;
  $("#esconde").classList.toggle("ativo", !mostrar.marcas);
  $("#esconde").innerHTML = (mostrar.marcas ? "esconder marcas" : "mostrar marcas") + " <kbd>H</kbd>";
  status(mostrar.marcas ? "marcas à vista" : "marcas escondidas: só o mapa (H volta)"); tudo();
}
function trocaFoco() {
  if (foco) foco = null;
  else {
    const s = selId && acha(selId), l = s && (ehLote(s) ? s : loteDe(s));
    if (!l) return status("foco: selecione um lote (ou uma parte dele) primeiro", true);
    foco = l.id;
  }
  $("#foco").classList.toggle("ativo", !!foco);
  $("#foco").innerHTML = (foco ? "sair do foco " + foco : "foco no lote") + " <kbd>F</kbd>";
  if (foco) { const l = acha(foco); if (l) centra(l); status("foco no lote " + foco + ": só ele e as partes dele"); }
  tudo();
}
$("#esconde").onclick = trocaMarcas;
$("#modo-relevo").onclick = trocaModoRelevo;
$("#foco").onclick = trocaFoco;
$("#vista").onclick = trocaVista;
$("#antes").onclick = trocaAntes;
let ultimoBloco = null;
$("#copia").onmouseenter = () => { ultimoBloco = mouse.bloco; };
$("#copia").onclick = () => copiaTp(ultimoBloco || mouse.bloco);
$("#cons").onchange = () => { planta($("#cons").value); pinta(); };

// ------------------------------------------------------------------ início

(async function inicio() {
  try {
    EST = await (await fetch("api/estado")).json();
    $("#titulo").textContent = EST.vitrine.nome + " — mesa";
    document.title = EST.vitrine.nome + " — mesa";
    $("#classe-area").innerHTML = EST.classes.area.filter(c => c !== "lote").map(c => `<option>${c}</option>`).join("");
    $("#classe-linha").innerHTML = EST.classes.linha.map(c => `<option>${c}</option>`).join("");
    const cons = EST.construcoes.filter(c => c.tem_planta);
    $("#cons").innerHTML = cons.map(c => `<option value="${esc_(c.id)}">${esc_(c.id)} (${esc_(c.funcao)})</option>`).join("") +
      (EST.cenas.length ? `<optgroup label="cenas">${EST.cenas.map(c => `<option value="${esc_(c.id)}">${esc_(c.id)}: ${esc_(c.historia)}</option>`).join("")}</optgroup>` : "");
    if (!EST.regiao) { status("sem o olho de região: rode 'python -m mesa terreno'", true); return; }
    INFO = await (await fetch("regiao/info.json")).json();
    if (INFO.vitrine !== EST.vitrine.id) {
      status("o mapa disponível é de outra vitrine. Abra a Mesa com 'mesa run'.", true);
      return;
    }
    [TX, TZ] = INFO.tamanho;
    ALT = new Uint16Array(await (await fetch("regiao/altura.bin")).arrayBuffer());
    TOPMAX = -1e9; TOPMIN = 1e9;
    for (let i = 0; i < ALT.length; i++) { const v = ALT[i]; if (v > TOPMAX) TOPMAX = v; if (v < TOPMIN) TOPMIN = v; }
    TOPMAX -= INFO.altura_base; TOPMIN -= INFO.altura_base;
    CIMA = new Image(); CIMA.onload = () => pinta(); CIMA.src = "regiao/cima.jpg";
    const j = await (await fetch("api/marcas")).json();
    marcas = j.marcas; versao = j.versao;
    usa("sel"); cabe();
    if (EST.entrada) {
      esc = Math.max(esc, 0.32);
      centraPonto([EST.entrada.x, EST.entrada.z]);
    }
    tamanho(); tudo(); relatorio();
    carregaArte(); setInterval(() => { if ($("#arte").open) carregaArte(); }, 10000);
    $("#arte").ontoggle = () => { if ($("#arte").open) carregaArte(); };
    $("#antes").hidden = !EST.antes;
    status(`${marcas.length} marca(s)`);
    setInterval(vigia, 2500);
    vigiaHistoria(); setInterval(vigiaHistoria, 5000);
    carregaRelevos(); setInterval(carregaRelevos, 6000);
  } catch (e) { status("erro ao abrir: " + e.message, true); }
})();
