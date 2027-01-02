"""mesa: linha de comando do projeto Mesa. Rodar de dentro de worldgen/ (ou `mesa <comando>` de qualquer pasta,
com o mesa.cmd (Windows) ou o mesa.sh (Mac) da raiz no PATH):

  python -m mesa run client         derruba o que estiver ligado e sobe tudo de novo, com o cliente
  python -m mesa run                sobe tudo: página, olho de região e servidor do Minecraft (--olho, --manter, --sem-servidor, --sem-navegador, --seco)
  python -m mesa validar            checa os dados da vitrine
  python -m mesa avaliar vau        mede o trecho no save da região oficial
  python -m mesa ciclo vau --tarefa mostra a próxima tarefa de criação da passagem
  python -m mesa conferir <lugar>   leis, pontos e planta de uma vez (~20 s); --fotos junta as vistas numa folha (~80 s)
  python -m mesa planta <lugar>     a montagem de cima, com régua, fundura e percurso (2 s); ou x z X Z
  python -m mesa pontos <lugar>     o que se vê do caminho, escala, ritmo e travessia; --onde <larg> <alt> diz onde pôr
  python -m mesa leis               nada cortado, solto, pela metade nem furado no mundo montado (o construir trava nisto)
  python -m mesa cenas ver <versão> uma cena (ou construção) na bancada: inspetor, leis, forma e folha de fotos (5 a 15 s)
  python -m mesa testar             a suíte inteira em processos lado a lado (o resto é o pytest de sempre)
  python -m mesa tempo [sessão]     para onde foi o tempo da sessão: agente pensando, escrevendo, cada ferramenta
  python -m mesa resumo             lugares, construções e ocupantes, com as ligações
  python -m mesa mundo              onde fica o save da vitrine e em que pé ele está
  python -m mesa olho portao        folhas do portão do E1 (casas vanilla + casinha da forja)
  python -m mesa olho <fonte>       folha de uma construção (.nbt ou vanilla:<caminho da estrutura>)
  python -m mesa olho cena:<nome>   cena de conferência de blocos (telhado, rua, campo); --blocos a,b
                                    escolhe os blocos e --ensaio lê o install de ensaio da forja
  python -m mesa ladrilhos <fonte>  a vista isométrica em ladrilhos presos ao mundo
  python -m mesa obra <id>          constrói construcoes/<id>.py: template .nbt + folha do olho (E2)
  python -m mesa obra <id> --jogo   ... e a maquete com o terreno de teste no save, para /place template
  python -m mesa paleta <bloco>     o que combina com ele pela cor da textura, não pelo nome: o que se mistura e o que desenha linha
  python -m mesa paleta --obra <id> onde a obra troca de cor: na quebra da forma, em linha ou em remendo, e por quais blocos
  python -m mesa quadra             os estudos lado a lado no campo de teste do ensaio, com fotos; --instalar leva ao save dele
  python -m mesa inspecionar <id>   o inspetor da obra: caminho, soltos, invasão, escuro, portas, cabeça
  python -m mesa terreno            monta o terreno e o rio (E3): out/terreno/mapa.png e iso.png
  python -m mesa terreno --exportar ... e escreve o pacote de mundo no save da vitrine (servidor desligado)
  python -m mesa terreno ... --sem-regiao  sem o olho de região (out/terreno/regiao/index.html, ~2 min)
  python -m mesa terreno ... --sem-vegetacao  sem chão por área e sem árvores (só relevo e água)
  python -m mesa serve              a mesa (E4): a página de marcar a vitrine, em http://127.0.0.1:8766
  python -m mesa marcas             o que está marcado na página, com coordenada de mundo e altura do chão
  python -m mesa construir          constrói a partir das marcas (E4): terreno, obras no lugar, estradas,
                                    áreas; o olho de região (o anterior fica como "antes"), o pacote no save
                                    (servidor ligado: fica pendente), as marcas feitas e as propostas da IA
  python -m mesa postos             onde os NPCs ficam nas obras do último construir -> vitrines/<v>/postos.json
                                    (a história lê dali a posição do NPC do ocupante; o construir já refaz)
  python -m mesa instalar --esperar espera o servidor parar e instala o pacote pendente (+ level.dat e regen)
  python -m mesa recolher           guarda em vitrines/<id>/manual/ o que foi feito à mão no jogo (servidor
                                    desligado); enquanto não recolher, o construir se recusa a apagar aquela área
  python -m mesa foto [ids]         fotos do jogo nos pontos de fotos.yaml, com antes e depois (out/foto/<id>);
                                    --fonte montar fotografa sem tocar no save
  python -m mesa lote               os lotes da mesa (E4b, docs/MESA_LOTE.md); `lote <id>` mostra um
  python -m mesa lote <id> ficha    a ficha do lugar (dados + imagens) em out/lotes/<id>/
  python -m mesa lote <id> implantar [yaml]  a proposta tracejada da IA na mesa (padrão: out/lotes/<id>/implantacao.yaml)
  python -m mesa lote <id> posicoes as posições aceitas na mesa vão para os construcoes/<id>.yaml
  python -m mesa lote <id> folha    a folha do lote: o lugar com as obras no relevo de verdade, antes e depois
  python -m mesa lote <id> fotos [obra] [--vistas rua ...] [--rascunho]  as VISTAS da obra no lugar dela, com as árvores e as outras casas em volta (segundos)
  python -m mesa lote <id> etapa <e>  rabisco, entrevista, implantacao, desenho, aprovado, no_jogo
  python -m mesa relevo patamar <lote>  rascunho de patamar para um lote sem patamar bom (o /lote chama o /relevo)
  python -m mesa --vitrine <id> ... outra vitrine (padrão: ensaio)
"""

from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

from . import distritos
from .dados import ErroFormato, Vitrine, carregar

ROOT = Path(__file__).resolve().parent.parent          # worldgen/
VITRINES = ROOT / "vitrines"
OUT = ROOT / "out" / "olho"


def _olho(a) -> int:
    from .olho import cenas, estrutura, folha, portao
    from .olho.recursos import ENSAIO, Recursos, SemRecurso
    try:
        rec = Recursos(extra=[ENSAIO] if a.ensaio else ())
    except SemRecurso as e:
        print(f"ERRO: {e}")
        return 1
    OUT.mkdir(parents=True, exist_ok=True)
    if a.fonte.startswith("cena:"):
        nome = a.fonte.split(":", 1)[1]
        pedidos = [x.strip() for x in (a.blocos or "").split(",") if x.strip()]
        blocos = cenas.montar(nome, pedidos)
        img, info = cenas.folha_cena(blocos, rec, a.titulo or f"Cena: {nome}"
                                     + (f" ({', '.join(pedidos)})" if pedidos else "")
                                     + ("  [ensaio]" if a.ensaio else ""))
        p = OUT / f"cena_{nome}.png"
        img.save(p)
        print(f"{p}" + (f"  (não desenhados: {info['faltando']})" if info["faltando"] else ""))
        return 0
    if a.fonte == "portao":
        cenas = [(k, f"Vanilla: {v.split('/')[-1]}", estrutura.carregar("vanilla:" + v, rec))
                 for k, v in portao.VANILLA.items()]
        cenas.append(("casinha_da_forja", "Peças da forja: casinha de conferência", portao.casinha_da_forja()))
    else:
        nome = Path(a.fonte.split(":")[-1]).stem
        cenas = [(nome, a.titulo or nome, estrutura.carregar(a.fonte, rec))]
    for nome, titulo, blocos in cenas:
        if a.cmd == "ladrilhos":
            ps = folha.ladrilhos(estrutura.com_chao(blocos), rec, OUT / "ladrilhos" / nome, escala=a.escala)
            print(f"{nome}: {len(ps)} ladrilho(s) em {ps[0].parent}")
            continue
        img, info = folha.folha(blocos, rec, titulo, chao=not a.sem_chao, lado=a.frente)
        p = OUT / f"{nome}.png"
        img.save(p)
        extra = ""
        if info["aproximados"] or info["faltando"]:
            extra = f"; aproximados {info['aproximados']}, não desenhados {info['faltando']}"
        print(f"{p}  ({info['tamanho'][0]}x{info['tamanho'][1]}x{info['tamanho'][2]}, "
              f"{len(info['andares'])} andar(es), frente {info['frente']}{extra})")
    return 0


def _obra(a) -> int:
    from . import obra as ob
    from .olho import folha
    from .olho.recursos import ENSAIO, Recursos, SemRecurso
    arq = distritos.obra(pasta_vitrine(a.vitrine), a.id)
    if not arq.exists():
        print(f"ERRO: {arq} não existe")
        return 1
    o, blocos = ob.construir(arq)
    nbt = ob.salvar_nbt(o, ROOT / "out" / "obras" / f"{a.id}.nbt")
    if o.terreno:                       # terreno de teste: o chão é ele (só para o olho)
        predio = blocos
        chao = {p: s for p, s in o.terreno.items() if p not in o.b}
    else:                               # bancada plana: o que a obra põe abaixo do piso é o chão
        predio = {p: s for p, s in blocos.items() if p[1] >= 0}
        chao = {p: s for p, s in blocos.items() if p[1] < 0}
    print(f"{nbt}  ({len(predio)} blocos da construção, {len(chao)} de chão)")
    no_lugar = sorted({k for k in ob.papeis_no_lugar()})
    if no_lugar:
        print(f"papéis com vanilla no lugar (a forja ainda não fez): {', '.join(no_lugar)}")
    if a.jogo:
        _maquete(a, o)
    try:
        rec = Recursos(extra=[ENSAIO] if a.ensaio else ())
    except SemRecurso as e:
        if not a.so_nbt:
            print(f"ERRO: {e}")
            return 1
        rec = None
    if not a.sem_inspetor:
        from .obra.inspetor import inspecionar
        from .obra.perto import modo
        print(inspecionar(o, rec, modo(arq)).texto(limite=6))
        from .obra.detalhe import linha
        print(linha(o))
    if a.so_nbt:
        return 0
    OUT.mkdir(parents=True, exist_ok=True)
    img, info = folha.folha(predio, rec, a.titulo or f"{a.id} (E2)", terreno=chao,
                            pisos=getattr(o, "pisos", None), lado=getattr(o, "frente", None))
    p = OUT / f"{a.id}.png"
    img.save(p)
    extra = ""
    if info["aproximados"] or info["faltando"]:
        extra = f"; aproximados {info['aproximados']}, não desenhados {info['faltando']}"
    print(f"{p}  ({info['tamanho'][0]}x{info['tamanho'][1]}x{info['tamanho'][2]}, "
          f"{len(info['andares'])} andar(es), frente {info['frente']}{extra})")
    return 0


def _paleta(a) -> int:
    from .obra import paleta as pl
    if a.medir:
        c = pl.medir()
        pl.ARQUIVO.write_text("{\n" + ",\n".join(f'"{k}": {json.dumps(v)}' for k, v in sorted(c.items())) + "\n}\n", encoding="utf-8", newline="\n")
        print(f"{pl.ARQUIVO}: {len(c)} blocos")
        return 0
    curto = lambda n: n.removeprefix("minecraft:").removeprefix("oldstories:")
    if a.obra:
        from . import obra as ob
        nome, _, pal = a.obra.partition(":")
        arq = distritos.obra(pasta_vitrine(a.vitrine), nome)
        if not arq.exists():
            print(f"ERRO: {arq} não existe")
            return 1
        o, _ = ob.construir(arq, pal or None)
        c = pl.costuras(o.b)
        print(f"{a.obra}: contraste {c['contraste']:g} · quebra {c['quebra']:.0%}, linha {c['linha']:.0%}, campo {c['campo']:.0%}, remendo {c['mancha']:.0%} "
              f"({c['manchas']:g} por 100 faces)")
        for x, y, d in c["pares"]:
            print(f"  remendo de {curto(x)} com {curto(y)}: {d}")
        for k, t in pl.temperatura(o.b).items():
            if t:
                print(f"  {k}: claridade {t[0]:.0f}, {'quente' if t[2] > 6 else 'fria' if t[2] < 2 else 'neutra'} ({t[2]:+.0f})")
        return 0
    if not a.bloco or pl.cor(a.bloco[0]) is None:
        print("ERRO: diga um bloco de cubo inteiro, ou --obra <id>" + (f" (não conheço {a.bloco[0]})" if a.bloco else ""))
        return 1
    L, _, b, g = pl.cor(a.bloco[0])
    print(f"{a.bloco[0]}: claridade {L:.0f}, {'quente' if b > 6 else 'fria' if b < 2 else 'neutra'} ({b:+.0f}), grão {g:.0f}")
    for outro in a.bloco[1:]:
        d = pl.distancia(a.bloco[0], outro)
        print(f"  com {outro}: {d:.0f}  ({'o mesmo material' if d <= pl.PARECIDO else 'outro material' if d >= pl.OUTRO else 'nem um nem outro: vira remendo'})")
    if len(a.bloco) == 1:
        peca = lambda n: "*" if pl._tem_escada(n) else ""
        print("mistura com ele (* tem escada):", ", ".join(f"{curto(n)}{peca(n)} {d:.0f}" for d, n in [t for t in pl.perto(a.bloco[0]) if "waxed" not in t[1]][:a.limite]))
        claro, escuro = ([n for _, n in pl.linha(a.bloco[0]) if (pl.cor(n)[0] > L) == s and "waxed" not in n and pl._tem_escada(n)][:a.limite] for s in (True, False))
        print("linha clara sobre ele:", ", ".join(map(curto, claro)) or "nada")
        print("linha escura sobre ele:", ", ".join(map(curto, escuro)) or "nada")
    return 0


def _percorrer(a) -> int:
    from . import percorrer
    nome, _, pal = a.id.partition(":")
    arq = distritos.obra(pasta_vitrine(a.vitrine), nome)
    if not arq.exists():
        print(f"ERRO: {arq} não existe")
        return 1
    folhas = percorrer.rodar(arq, pal or None, ROOT / "out" / "percurso" / nome, a.so)
    for p in folhas:
        print(p)
    if not folhas:
        print("nenhum cômodo, escada nem passarela para fotografar" + (f" com '{a.so}' no nome" if a.so else ""))
    return 0


def _faltas(a) -> int:
    """O que as obras (de toda vitrine e distrito) e as cenas pediram à forja com `o.falta`, somado por bloco: a lista de pedidos do /forja-item."""
    from . import obra as ob
    raiz = Path(__file__).resolve().parents[1]
    por: dict = {}
    for arq in sorted([*raiz.glob("vitrines/*/**/construcoes/*.py"), *raiz.glob("cenas/*/*.py")]):
        if "falta(" not in arq.read_text(encoding="utf-8"):
            continue
        o, _ = ob.construir(arq)
        for bloco, _, para in o.faltas:
            por.setdefault(bloco, {}).setdefault(arq.stem, set()).add(para)
    for bloco, onde in sorted(por.items(), key=lambda t: (-len(t[1]), t[0])):
        print(f"{bloco}: {len(onde)} obra(s)")
        for obra, paras in onde.items():
            print(f"  {obra}: {'; '.join(sorted(paras))}")
    print("nada pedido" if not por else "para forjar: /forja-item")
    return 0


def _inspecionar(a) -> int:
    from . import obra as ob
    from .obra.inspetor import inspecionar
    from .olho.recursos import ENSAIO, Recursos, SemRecurso
    nome, _, pal = a.id.partition(":")
    arq = distritos.obra(pasta_vitrine(a.vitrine), nome)
    if not arq.exists():
        print(f"ERRO: {arq} não existe")
        return 1
    o, _ = ob.construir(arq, pal or None)
    try:
        rec = Recursos(extra=[ENSAIO] if a.ensaio else ())
    except SemRecurso:
        rec = None
    from .obra.perto import modo
    rel = inspecionar(o, rec, modo(arq))
    print(rel.texto(limite=a.limite))
    return 0 if rel.limpo else 2


def _maquete(a, o) -> None:
    """Grava a maquete (obra + terreno de teste) na pasta generated/ do save, onde o /place template acha sem
    recompilar o mod, e diz o comando para pôr na bancada."""
    from . import obra as ob
    v = carregar(pasta_vitrine(a.vitrine))
    m = v.config["mundo"]
    from . import mundo
    save = mundo.save(v) if a.jogo == "vitrine" else (ROOT.parent / "run-server" / a.jogo)
    t = ob.maquete(o)
    destino = save / "generated" / "oldstories" / "structures" / "bancada" / f"{a.id}.nbt"
    destino.parent.mkdir(parents=True, exist_ok=True)
    destino.write_bytes(t.to_nbt(ob.DATA_VERSION))
    (x0, y0, z0), _ = t.bounds()
    c = v.construcoes.get(a.id)
    pos = (c.dados.get("posicao") if c else None) or {"x": 0, "z": 0}
    yb = m.get("bancada", {}).get("y", 64)
    # bancada.y é o bloco de cima do chão; na obra, o chão de fora é y=-1
    px, py, pz = pos["x"] + x0, yb + 1 + y0, pos["z"] + z0
    sx, sy, sz = t.normalized().size()
    print(f"maquete: {destino}  ({sx}x{sy}x{sz})")
    print(f"  no jogo: /place template oldstories:bancada/{a.id} {px} {py} {pz}")
    print(f"  ver de fora: /tp @s {pos['x'] + 4} {yb + 13} {pos['z'] + sz + z0 + 6} 180 25")


def _servidor_ligado(save: Path) -> bool:
    """O servidor segura o session.lock do save enquanto roda."""
    lock = save / "session.lock"
    if not lock.exists():
        return False
    try:
        with open(lock, "r+b") as f:
            try:
                import msvcrt                           # Windows
                msvcrt.locking(f.fileno(), msvcrt.LK_NBLCK, 1)
                msvcrt.locking(f.fileno(), msvcrt.LK_UNLCK, 1)
            except ImportError:                         # Mac e Linux: o FileLock do Java é um lock POSIX (fcntl)
                import fcntl
                fcntl.lockf(f, fcntl.LOCK_EX | fcntl.LOCK_NB)
                fcntl.lockf(f, fcntl.LOCK_UN)
        return False
    except OSError:
        return True


def _terreno(a, v: Vitrine, construir: bool = False) -> int:
    import time
    from .terreno import mapa
    from .terreno.montar import checar, montar
    from .terreno.pacote import exportar, save_da_vitrine
    erros = checar(v)
    for e in erros:
        print(f"ERRO: {e}")
    if erros:
        return 1
    if construir and a.exportar and not a.descartar_edicoes:      # o que recusaria no fim recusa antes de montar
        from osw.regen import EdicaoNaoRecolhida, conferir
        try:
            conferir((ROOT.parent / "run-server" / a.save) if a.save else save_da_vitrine(v))
        except EdicaoNaoRecolhida as e:
            print(f"ERRO: {e}")
            return 1
    t0 = time.time()
    t = montar(v, None if (construir or not a.sem_marcas) else False)
    pl = t.plano
    if pl is not None:
        print(f"marcas: {len(pl.usadas)} viram terreno, obra ou peça; {len(pl.obras)} obra(s), "
              f"{len(pl.estradas)} estrada(s)/trilha(s)")
        for nl in pl.obras:
            print(f"  {nl.id} ({nl.marca}): piso no y {nl.y0}; corte/aterro na pegada média {nl.foge[0]:.1f}, "
                  f"p90 {nl.foge[1]:.0f}")
            for av in nl.avisos:
                print(f"    aviso: {av}")
            if nl.sugestao:
                print(f"    lugar melhor perto: {nl.sugestao}")
    print(f"terreno montado em {time.time() - t0:.0f} s: chão de {t.chao.min():.0f} a {t.chao.max():.0f}, "
          f"{len(t.agua.itens)} corpo(s) de água no pacote")
    for r in t.agua.rios:
        quedas = ", ".join(f"{d} no bloco {i}" for i, d in r.quedas) or "nenhuma"
        print(f"  {r.id}: {len(r.centro)} blocos, nível {r.nivel[0]} -> {r.nivel[-1]}; quedas de 3+: {quedas}")
    veg = None
    if not a.sem_vegetacao:
        from .terreno.montar import vestir
        t0 = time.time()
        veg = vestir(t)
        print(f"chão e árvores em {time.time() - t0:.0f} s")
        for n in veg[0].notas + veg[1].notas + (pl.notas if pl is not None else []):
            print(f"  {n}")
        if pl is not None:
            for nl in pl.obras:
                print(f"  obra {nl.id}: {len(nl.blocos)} blocos; inspetor no lugar: {len(nl.inspecao)} aviso(s)")
                for x in nl.inspecao[:6]:
                    print(f"    {x}")
            for ol in pl.obras_lote:
                print(f"  obra do lote {ol.lote} {ol.id}: piso no y {ol.piso}, {len(ol.blocos)} blocos; inspetor: "
                      f"{len(ol.inspecao)} aviso(s)")
                for x in ol.inspecao[:6]:
                    print(f"    {x}")
            print(f"  peças das marcas: " + ", ".join(f"{p.nome} ({len(p.blocos)})" for p in pl.pecas))
    out = ROOT / "out" / "terreno"
    olho_gerado = False
    if veg is not None:                  # o lugar guardado: a ficha do lote e a obra no chão real leem daqui
        from .terreno import guardado
        lg = guardado.salvar(veg[0], veg[1], pl.pecas if pl is not None else [], v.id,
                             "construir" if construir else "terreno")
        print(f"lugar guardado em {lg}")
        if not a.sem_marcas:
            from .arte import automatico
            pecas = [(p.nome, p.blocos) for p in pl.pecas] if pl is not None else []
            automatico(v, montagem=(*veg, pecas))
        if construir and not a.sem_marcas:       # antes das imagens, que demoram: o que trava sai logo
            from . import leis
            travam = leis.imprimir(leis.conferir(v, (*veg, pecas), guardada=True))
            obras = [(nl.id, x) for nl in [*pl.obras, *pl.obras_lote] for x in nl.inspecao] if pl is not None else []
            for quem, x in obras:
                print(f"  INFRAÇÃO inspetor: {quem}: {x}")
            if (travam or obras) and not getattr(a, "mesmo_assim", False):
                print("Nada foi exportado. Conserte na fonte ou aceite na ficha do objeto, com o motivo (aceita: {lei: motivo}).")
                return 2
    out = ROOT / "out" / "terreno"
    if construir and (out / "regiao" / "info.json").exists() and not a.sem_regiao:
        import shutil
        antes = out / "regiao_antes"
        if antes.exists():
            shutil.rmtree(antes)
        shutil.copytree(out / "regiao", antes)
        print(f"o olho de antes ficou em {antes}")
    if not a.sem_imagens:
        print(mapa.mapa(t, out / "mapa.png"))
        print(mapa.iso(t, out / "iso.png"))
        if veg is not None and not a.sem_regiao:
            from .olho.recursos import Recursos, SemRecurso
            from .terreno import regiao
            t0 = time.time()
            try:
                pag = regiao.gerar(t, veg[0], veg[1], Recursos(), out / "regiao")
                olho_gerado = True
                print(f"{pag}  (olho de região, {time.time() - t0:.0f} s)")
            except SemRecurso as e:
                print(f"olho de região não desenhado: {e}")
    exportou = False
    save_pendente = False
    if a.exportar:
        save = (ROOT.parent / "run-server" / a.save) if a.save else save_da_vitrine(v)
        if construir and _servidor_ligado(save):
            from .construir import PENDENTE, preparar_pendente
            mudou = preparar_pendente(t, veg, save)
            save_pendente = True
            print(f"o servidor está ligado ({save.name}): o pacote ficou pendente em {PENDENTE} "
                  f"({len(mudou)} região(ões) a regenerar). 'python -m mesa instalar' espera o servidor parar e "
                  f"instala em segundos")
            a.exportar = False
    if a.exportar:
        from osw.regen import EdicaoNaoRecolhida, conferir
        try:
            mudou = exportar(t, save, veg, None if a.descartar_edicoes else lambda rs: conferir(save, set(rs)))
        except EdicaoNaoRecolhida as e:
            print(f"ERRO: {e}")
            return 1
        exportou = True
        print(f"pacote em {save / 'oldstories' / 'worldgen'}; {len(mudou)} região(ões) a regenerar")
        if (save / "level.dat").exists():
            from osw.export.leveldat import update_biomes
            print(update_biomes(save / "level.dat", json.loads(
                (save / "oldstories" / "worldgen" / "biomes.json").read_text(encoding="utf-8"))))
        if construir:
            from osw.regen import regen
            apagadas = regen(save, descartar=a.descartar_edicoes)
            print(f"regen: {len(apagadas)} arquivo(s) de região apagados; é só subir o servidor")
        else:
            print(f"depois: python -m osw regen --world {save}  (servidor desligado)")
    if construir and pl is not None:
        from .construir import PENDENTE, relatorio, registrar
        print(registrar(v, pl))
        if exportou or save_pendente:
            from .construir import registrar_revisao, revisao
            versao = revisao(v)
            registrar_revisao((PENDENTE if save_pendente else save) / "oldstories" / "worldgen", versao)
            if olho_gerado:
                registrar_revisao(out / "regiao", versao)
        print(relatorio(pl, out / "construir.json", "save" if exportou else
                        "pendente" if (PENDENTE / "save.txt").exists() else "nao", v.id))
        from .postos import refazer
        print(refazer(v.pasta, out / "construir.json"))
    return 0


def _instalar(a, v: Vitrine) -> int:
    """Espera o servidor parar e instala o pacote pendente do último `mesa construir`, e o da quadra."""
    import time
    from . import mundo, quadra
    from osw.regen import EdicaoNaoRecolhida
    from .construir import PENDENTE, instalar_pendente
    construido = (PENDENTE / "save.txt").exists()
    save = Path((PENDENTE / "save.txt").read_text(encoding="utf-8").strip()) if construido else mundo.save(v)
    if not construido and not quadra.pendente(save):
        print("nada pendente")
        return 0
    avisou = False
    while _servidor_ligado(save):
        if not a.esperar:
            print(f"o servidor está ligado ({save.name}); rode com --esperar ou desligue antes")
            return 1
        if not avisou:
            print(f"esperando o servidor parar ({save.name})...", flush=True)
            avisou = True
        time.sleep(5)
    time.sleep(2)                                    # o servidor termina de soltar os arquivos
    try:
        if construido:
            print(instalar_pendente(save, v, descartar=a.descartar_edicoes))
        if quadra.pendente(save):                    # depois do construir, que apaga as regiões que mudaram
            print(quadra.instalar_pendente(save))
    except (EdicaoNaoRecolhida, quadra.ErroQuadra) as e:
        print(f"ERRO: {e}")
        return 1
    return 0


def _recolher(a, v: Vitrine) -> int:
    from . import mundo
    from .recolher import recolher
    if _servidor_ligado(mundo.save(v)) and not a.seco:
        print("ERRO: o servidor está ligado; desligue-o para recolher")
        return 1
    return recolher(v, area=a.area, nome=a.nome, seco=a.seco)


def _serve(a, v: Vitrine) -> int:
    from .pagina import Mesa, servidor
    regiao = ROOT / "out" / "terreno" / "regiao"
    if not (regiao / "info.json").exists():
        print(f"aviso: sem o olho de região; rode 'python -m mesa --vitrine {a.vitrine} terreno'")
    srv = servidor(Mesa(v.pasta, regiao), a.porta)
    print(f"mesa de '{v.id}' em http://127.0.0.1:{a.porta}  (Ctrl+C para parar)")
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass
    return 0


def _run(a, v: Vitrine) -> int:
    from .run import rodar
    from . import mundo
    a.cliente = a.cliente or a.o_que is not None
    from .terreno.pacote import save_da_vitrine
    save = save_da_vitrine(v)
    entrada = v.config.get("entrada")
    if entrada:
        x, z = v.mundo(entrada["x"], entrada["z"])
        entrada = (x, entrada["y"], z, entrada["olhar"])
    from .construir import revisao
    return rodar(a, a.vitrine, save, lambda: _servidor_ligado(save), entrada,
                 (lambda: revisao(v)) if mundo.oficial(v) else None)


def _marcas(a, v: Vitrine) -> int:
    import numpy as np
    from .terreno.regiao import ALTURA_BASE
    bin_ = ROOT / "out" / "terreno" / "regiao" / "altura.bin"
    tx, tz = v.config["tamanho"]["x"], v.config["tamanho"]["z"]
    alt = np.fromfile(bin_, "<u2").reshape(tz, tx).astype(int) - ALTURA_BASE if bin_.exists() else None
    if not v.marcas:
        print("nenhuma marca")
    for m in v.marcas:
        if a.estado and m.get("estado") != a.estado:
            continue
        pts = m.get("pontos") or []
        cab = f"{m['id']}  {m.get('tipo')}" + (f" {m['classe']}" if m.get("classe") else "") +             (f" -> {m['alvo']} rot {m.get('rotacao', 0)}" if m.get("alvo") else "") +             f"  [{m.get('autor')}, {m.get('estado')}]"
        print(cab)
        if m.get("texto"):
            print(f"  \"{m['texto']}\"")
        for x, z in pts[:a.pontos]:
            wx, wz = v.mundo(x, z)
            y = f", chão y {alt[int(z), int(x)]}" if alt is not None else ""
            print(f"  local ({x}, {z})  mundo ({int(wx)}, {int(wz)}){y}")
        if len(pts) > a.pontos:
            print(f"  ... mais {len(pts) - a.pontos} ponto(s)")
    return 0


def _lote(a, v: Vitrine) -> int:
    """Os lotes (E4b, docs/MESA_LOTE.md): listar, ficha, implantação, posições, folha, etapa."""
    from .dados import lotes, partes_do_lote
    from . import lote as L
    if not a.id:
        lts = lotes(v.marcas)
        if not lts:
            print("nenhum lote (na mesa: tecla O, rabisque a área e escreva o programa)")
        for m in lts:
            lg = L.lugar_do_lote(v, m["id"])
            print(f"{m['id']}  [{m.get('etapa', 'rabisco')}]  {m.get('texto') or '(sem programa)'}")
            print(f"  {len(partes_do_lote(m, v.marcas))} parte(s); lugar: {lg.ref if lg else '—'}"
                  + (f"; gancho do relevo {m['relevo']} [{m.get('estado')}]" if m.get("relevo") else ""))
        return 0
    try:
        m = L.achar(v, a.id)
    except KeyError as e:
        print(f"ERRO: {e.args[0]}")
        return 1
    acao = a.acao or "ver"
    if acao == "ver":
        lg = L.lugar_do_lote(v, a.id)
        print(f"lote {a.id}  [{m.get('etapa', 'rabisco')}]")
        print(f"  programa: {m.get('texto') or '(o usuário ainda não escreveu)'}")
        if m.get("relevo"):
            print(f"  nasceu de um gancho do relevo {m['relevo']}" + (f": {m['por_que']}" if m.get("por_que") else ""))
        print(f"  lugar: {lg.ref + ' (' + str(lg.dados.get('tipo')) + ')' if lg else '— (a entrevista cria)'}")
        for c in L.construcoes_do_lote(v, a.id):
            d = c.dados
            tem = distritos.obra(v.pasta, c.id).exists()
            print(f"  construção {c.id}: {d.get('funcao')} ({d.get('estado')}); posicao {d.get('posicao')} rot "
                  f"{d.get('rotacao', 0)}; {'tem' if tem else 'sem'} programa")
        print("  partes:")
        for p in partes_do_lote(m, v.marcas):
            alvo = f" -> {p['alvo']}" if p.get("alvo") else ""
            print(f"    {p['id']} {p['tipo']} {p.get('classe') or ''}{alvo} [{p.get('autor')}, {p.get('estado')}]"
                  + (f": {p['texto']}" if p.get("texto") else ""))
        pasta = L.OUT / a.id
        for nome in ("ficha.md", "folha.png"):
            if (pasta / nome).exists():
                print(f"  {pasta / nome}")
        return 0
    if acao == "ficha":
        from .lote.ficha import fazer
        r = fazer(v, m)
        print(r["pasta"] / "ficha.md")
        for p in r["imagens"]:
            print(p)
        print(r["pasta"] / "ficha.html")
        return 0
    if acao == "implantar":
        from .lote.implantacao import implantar
        arq = Path(a.arquivo) if a.arquivo else L.OUT / a.id / "implantacao.yaml"
        if not arq.exists():
            print(f"ERRO: {arq} não existe")
            return 1
        try:
            print(implantar(v.pasta, a.id, arq))
        except ValueError as e:
            print(f"ERRO: {e}")
            return 1
        return 0
    if acao == "posicoes":
        from .lote.implantacao import posicoes
        for linha in posicoes(v.pasta, a.id):
            print(linha)
        return 0
    if acao == "folha":
        from .lote.folha import fazer
        from .lote.implantacao import posicoes
        if not a.sem_posicoes:
            for linha in posicoes(v.pasta, a.id):
                print(linha)
            v = carregar(v.pasta)
            m = L.achar(v, a.id)
        r = fazer(v, m, passeio=not a.sem_passeio)
        for o in r["obras"] + r["notas"]:
            print(f"  {o}")
        print(f"{r['folha']}  ({r['segundos']} s; antes.png e depois.png ao lado)")
        return 0
    if acao == "fotos":
        from .lote.fotos import fotos
        t0 = time.time()
        ids = [a.arquivo] if a.arquivo else [c.id for c in L.construcoes_do_lote(v, a.id) if distritos.obra(v.pasta, c.id).exists()]
        for oid in ids:
            try:
                out, notas = fotos(v, a.id, oid, a.vistas or (), rascunho=a.rascunho)
            except ValueError as e:
                print(f"ERRO: {e}")
                return 1
            for n in notas:
                print(f"  {n}")
            for arq in out.values():
                print(arq)
        print(f"{time.time() - t0:.0f} s")
        return 0
    if acao == "etapa":
        if not a.arquivo:
            print("ERRO: diga a etapa (rabisco, entrevista, implantacao, desenho, aprovado, no_jogo)")
            return 1
        try:
            print(L.mudar_etapa(v, a.id, a.arquivo))
        except (ValueError, KeyError) as e:
            print(f"ERRO: {e}")
            return 1
        return 0
    print(f"ERRO: ação '{acao}' (ver, ficha, implantar, posicoes, folha, etapa)")
    return 1


def _relevo(a, v: Vitrine) -> int:
    if a.acao == "erosao":
        from .terreno.erosao import rascunho as erodir
        try:
            r = erodir(v, a.celula, a.area, a.rios)
        except (ValueError, RuntimeError) as e:
            print(f"ERRO: {e}")
            return 1
        print(f"{r['pasta']}/mapa.png e rios.yaml: {r['rios']} rio(s); altura de {r['min']:.0f} a {r['max']:.0f}; "
              f"{100 * r['terra']:.0f}% de terra")
        if r["max"] > 300:
            print("aviso: passa de y 300; o topo do mundo é 319")
        return 0
    if a.acao == "labirinto":
        from .relevo.labirinto import rascunho
        try:
            r = rascunho(v, a.id, a.marca, entrada=a.entrada, semente=a.semente, topo=a.topo, piso=a.piso)
        except ValueError as e:
            print(f"ERRO: {e}")
            return 1
        print(f"{r['arquivo']}: {r['itens']} pincéis; boca {r['entrada']}, centro {r['centro']}, "
              f"{r['caminho']} blocos de fundo andável da boca ao centro")
        print(f"próximo: python -m mesa relevo croquis {a.id}  (depois propor, lugar, aceitar)")
        return 0
    if a.acao == "patamar":
        from .relevo.integracao import rascunho_patamar
        try:
            r = rascunho_patamar(v, a.id, a.relevo)
        except ValueError as e:
            print(f"ERRO: {e}")
            return 1
        print(f"{r['arquivo']}: variações {', '.join(r['variacoes'])}")
        if r["aviso"]:
            print(f"aviso: {r['aviso']}")
        rid = a.relevo or a.id
        print(f"próximo: python -m mesa relevo croquis {rid}  (depois propor / aceitar; o /relevo conduz)")
        return 0
    if a.acao in ("lista", "ficha", "croquis", "propor", "aceitar", "descartar"):
        from .relevo import proposta as rp
        try:
            if a.acao == "lista":
                linhas = rp.lista(v)
            elif a.acao == "ficha":
                from .relevo.ficha import fazer
                r = fazer(v, a.id, a.alvo or None, a.margem, a.sem_previa)
                linhas = [str(r["pasta"] / "ficha.md")] + [str(p_) for p_ in r["imagens"]]
            elif a.acao == "croquis":
                r = rp.croquis(v, a.id, k=a.k)
                linhas = [str(r["folha"])]
                for ch, info in r["variacoes"].items():
                    linhas += [f"  {ch}: aviso da carta: {x}" for x in info["carta"]["avisos"]]
            elif a.acao == "propor":
                linhas = rp.propor(v, a.id, a.variacao)
                from .dados import carregar as _c
                from .terreno.previa import rodar
                v2 = _c(v.pasta)
                x0, z0, w, d = rp._caixa(v2, a.id, rp.ler(a.id))
                rodar(v2, x0, z0, w, d, lados=["sul", "leste", "norte", "oeste"], pasta=rp.OUT / a.id / "proposta")
                linhas.append(str(rp.OUT / a.id / "proposta"))
            else:
                linhas = getattr(rp, a.acao)(v, a.id)
        except ValueError as e:
            print(f"ERRO: {e}")
            return 1
        for ln in linhas:
            print(ln)
        return 0
    if a.acao == "previa":
        from .terreno.previa import de_argumentos
        de_argumentos(v, a)
        return 0
    if a.acao == "quedas":
        from .terreno.previa import OUT
        from .terreno.vista import folha_das_quedas
        try:
            print(folha_das_quedas(v, OUT / "quedas.png", rios=a.rios or None, minimo=a.min))
        except ValueError as e:
            print(f"ERRO: {e}")
            return 1
        return 0
    if a.acao == "beira":
        from .relevo.beira import comando
        return comando(v, a)
    if a.acao == "lugar":
        from .terreno.previa import OUT, caixa_de
        from .terreno.vista import folha_do_lugar
        caixa = caixa_de(v, a.caixa[0], a.margem) if len(a.caixa) == 1 else tuple(int(float(q)) for q in a.caixa)
        nome = a.caixa[0] if len(a.caixa) == 1 else "_".join(a.caixa[:2])
        print(folha_do_lugar(v, caixa, OUT / f"lugar_{nome}.png"))
        return 0
    if a.acao == "rochas":
        from .terreno.previa import OUT
        from .terreno.vista import folha_das_rochas
        try:
            print(folha_das_rochas(v, OUT / "rochas.png", ids=a.ids or None))
        except ValueError as e:
            print(f"ERRO: {e}")
            return 1
        return 0
    if a.acao == "agua":
        import time
        from .terreno import regras_agua
        from .terreno.montar import fino_e_agua
        from .terreno.previa import caixa_de
        t0 = time.time()
        caixa = None
        if len(a.caixa) == 1:
            x0, z0, w, d = caixa_de(v, a.caixa[0], a.margem)
            caixa = (x0, z0, x0 + w, z0 + d)
        elif len(a.caixa) == 4:
            x0, z0, w, d = (int(float(x)) for x in a.caixa)
            caixa = (x0, z0, x0 + w, z0 + d)
        _, _, ctx, _, h, ag = fino_e_agua(v)
        probs = regras_agua.checar(h, ag, ag.lagos, ctx.nivel_do_mar, caixa)
        onde = "a vitrine" if caixa is None else f"x {caixa[0]}..{caixa[2]}, z {caixa[1]}..{caixa[3]}"
        for r in ag.rios:
            if r.quedas and (caixa is None or any(caixa[0] <= x < caixa[2] and caixa[1] <= z < caixa[3]
                                                  for x, z in r.centro[::8])):
                print(f"  {r.id}: quedas " + ", ".join(f"{q} blocos" for _, q in r.quedas if q >= 8))
        print(f"água em {onde}: {len(probs)} problema(s) ({time.time() - t0:.0f} s)")
        for p_ in probs:
            print("  - " + p_)
        return 1 if probs else 0
    from .terreno.galeria import gerar
    gerar(v)
    return 0


def _censo(a, v: Vitrine) -> int:
    from . import censo
    cs = censo.checar(v)
    if a.id:
        cs = [c for c in cs if c.lugar == a.id]
    if not cs:
        print(f"nenhum censo{' de ' + a.id if a.id else ''} (lugares/<id>/censo.yaml; o formato está em mesa/censo.py)")
        return 1
    for c in cs:
        depois = sum(h.get("quando") == "depois" for h in c.casas)
        print(f"{c.lugar} ({c.dados.get('estado')}): {len(c.casas)} casa(s), {depois} para depois; "
              f"assinatura: {c.dados.get('assinatura')}")
        for ln in censo.cadeia(c):
            print(f"  {ln}")
        for e in c.erros:
            print(f"  ERRO: {e}")
        for e in c.avisos:
            print(f"  aviso: {e}")
        if a.criar:
            try:
                feitos = censo.criar(v, c)
            except ValueError as e:
                print(f"ERRO: {e}")
                return 1
            print("  criados: " + (", ".join(feitos) or "nada (tudo já existe)"))
    return 1 if any(c.erros for c in cs) else 0


def _cenas(a, v: Vitrine) -> int:
    from . import cenas
    if a.acao == "sugerir":
        try:
            novas = cenas.sugerir(v, a.quantas, a.cena)
            cenas.propor(v, novas)
        except cenas.ErroCena as e:
            print(f"ERRO: {e}")
            return 1
        for n in novas:
            print(f"  {n['alvo']} em {n['pontos'][0]} rot {n['rotacao']}: {n['texto']}")
        print(f"{len(novas)} proposta(s) na mesa: aceite ou descarte na página")
        return 0
    if a.acao == "folha":
        print(cenas.folha(ROOT / "out" / "cenas" / "folha.png", a.cena))
        return 0
    if a.acao == "ver":
        try:
            achados, detalhe, imagens = cenas.ver(a.versao or "", ROOT / "out" / "cenas" / str(a.versao), arq=distritos.obra(pasta_vitrine(a.vitrine), str(a.versao)))
        except cenas.ErroCena as e:
            print(f"ERRO: {e}")
            return 1
        for x in achados:
            print(f"  REVISAR {x}")
        print(f"{a.versao}: {len(achados) or 'nada'} a revisar" + (f" · {detalhe}" if detalhe else ""))
        from .olho import folha as F
        from PIL import Image
        fotos = [F.rotulo(Image.open(p).convert("RGB"), nome) for nome, p in imagens.items()]
        folha = ROOT / "out" / "cenas" / str(a.versao) / "folha.png"
        F.empilha([F.lado_a_lado(fotos[i:i + 2]) for i in range(0, len(fotos), 2)]).save(folha)
        print(f"  {folha} (e uma imagem por vista: {', '.join(imagens)})")
        return 2 if achados else 0
    onde = {}
    for vs, m in cenas.postas(v.marcas):
        onde.setdefault(vs, []).append(f"{m['pontos'][0]} ({m['estado']})")
    for cid, c in cenas.biblioteca().items():
        print(f"{cid}: {c['historia']}  [{', '.join(c['motivos'])}]")
        for vs in c["versoes"]:
            print(f"  {vs}: {', '.join(onde.get(vs, [])) or 'em lugar nenhum'}")
    for r in cenas.repetidas(v.marcas):
        print(f"aviso: {r}")
    return 0


def _validar(v: Vitrine) -> int:
    from .arte import validar
    from .ciclo import validar as validar_ciclos
    v.erros.extend(validar(v))
    v.erros.extend(validar_ciclos(v))
    from .pontos import validar as validar_pontos
    v.erros.extend(validar_pontos(v))
    for a in v.avisos:
        print(f"aviso: {a}")
    for e in v.erros:
        print(f"ERRO: {e}")
    if v.erros:
        return 1
    print(f"vitrine '{v.id}' ok: {len(v.lugares)} lugar(es), {len(v.construcoes)} construção(ões), "
          f"{len(v.ocupantes)} ocupante(s), {len(v.marcas)} marca(s), "
          f"{len(v.terreno)} pincelada(s), {sum(len(x) for x in v.agua.values())} item(ns) de água")
    return 0


def _resumo(v: Vitrine) -> int:
    print(f"{v.config['nome']} ({v.id}): {v.config['tamanho']['x']} x {v.config['tamanho']['z']}, "
          f"origem no mundo {v.config['origem_mundo']}")
    soltas = [c for c in v.construcoes.values() if not c.dados.get("lugar")]
    for lg in v.lugares.values():
        d = lg.dados
        print(f"\n[{d.get('tipo')}] {lg.id} — {d.get('nome') or '(sem nome)'}  ({d.get('estado')})")
        for ref, _ in lg.filhos:
            c = v.busca(ref)
            if c is None:
                continue
            cd = c.dados
            nota = f", nota {cd['nota_olho']}" if cd.get("nota_olho") is not None else ""
            print(f"  {c.id}: {cd.get('funcao')} ({cd.get('estado')}{nota})")
            papeis: dict[str, list[str]] = {}
            for oref, campo in c.filhos:
                papeis.setdefault(oref, []).append(campo.replace("_", " "))
            for oref, campos in papeis.items():
                o = v.busca(oref)
                print(f"    {' e '.join(campos)}: {o.id} ({o.dados.get('oficio')})")
    if soltas:
        print("\nconstruções sem lugar:")
        for c in soltas:
            print(f"  {c.id}: {c.dados.get('funcao')} ({c.dados.get('estado')})")
    if v.erros:
        print(f"\n{len(v.erros)} erro(s); rode 'python -m mesa validar'")
    return 0


def _mundo(v: Vitrine) -> int:
    from . import mundo
    m = v.config["mundo"]
    save = mundo.save(v)
    mo = mundo.moldura(v)
    print(f"mundo '{mo.id}': x {mo.x}..{mo.x + mo.tam_x - 1}, z {mo.z}..{mo.z + mo.tam_z - 1}; "
          f"regiões: {', '.join(mundo.regioes(v))}")
    o, t = v.config["origem_mundo"], v.config["tamanho"]
    print(f"save: {save}")
    print(f"  {'existe' if (save / 'level.dat').exists() else 'ainda não criado (o servidor cria na primeira subida)'}")
    print(f"vitrine no mundo: x {o['x']}..{o['x'] + t['x'] - 1}, z {o['z']}..{o['z'] + t['z'] - 1}")
    b = m.get("bancada")
    if b:
        print(f"bancada (área plana de teste): x {b['x']}..{b['x'] + b['tamanho'] - 1}, "
              f"z {b['z']}..{b['z'] + b['tamanho'] - 1}, chão em y={b['y']}")
    return 0


def pasta_vitrine(nome: str) -> Path:
    """O id de uma vitrine em worldgen/vitrines, ou o caminho de uma pasta de vitrine (ensaios, testes)."""
    p = Path(nome)
    return p if ("/" in nome or "\\" in nome) and p.is_dir() else VITRINES / nome


def main(argv=None) -> int:
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8")
        except AttributeError:
            pass
    ap = argparse.ArgumentParser(prog="mesa", description="Projeto Mesa: vitrines do Old Stories")
    ap.add_argument("--vitrine",
                    help="id da vitrine (pasta em worldgen/vitrines) ou o caminho de uma pasta de vitrine")
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("validar", help="checa os dados da vitrine")
    from .ciclo import argumentos
    argumentos(sub.add_parser("ciclo", help="direção, entregas e crítica por passagem"))
    p = sub.add_parser("avaliar", help="mede o lugar no save e compara com uma leitura anterior")
    p.add_argument("id", help="ficha em avaliacoes/<vitrine>/<id>.yaml")
    p.add_argument("--guardar", metavar="NOME", help="guarda a leitura sem substituir outra")
    p.add_argument("--comparar", metavar="NOME", help="mostra a diferença para uma leitura guardada")
    p.add_argument("--previa", action="store_true", help="só arte, na última montagem guardada, sem abrir o save")
    p.add_argument("--externa", action="store_true", help="renderiza a montagem no Olho sem cliente, com --guardar")
    p.add_argument("--motor", action="store_true",
                   help="gera os chunks da ficha num servidor sem tela, numa cópia, e mede o que o jogo escreve (~35 s)")
    p.add_argument("--rascunho", nargs="*", metavar="VISTA",
                   help="desenha pequeno, já com os gigantes e as rochas da ficha de agora, sem remontar (~30 s)")
    p.add_argument("--json", action="store_true", help="emite o relatório para outros programas")
    p.add_argument("--exigir", action="store_true", help="sai com código 2 quando há falhas de integridade")
    p = sub.add_parser("leis", help="confere o mundo montado: nada cortado, solto, pela metade nem com buraco no piso")
    p.add_argument("caixa", nargs="*", type=int, help="só o recorte x z X Z (coordenada da vitrine)")
    p.add_argument("--limite", type=int, default=40, help="quantas infrações escrever")
    p = sub.add_parser("conferir", help="tudo o que se mede de um lugar, de uma vez: leis, pontos, planta e, com --fotos, o Olho (~20 s; ~80 s)")
    p.add_argument("id", help="o lugar em avaliacoes/<vitrine>/pontos")
    p.add_argument("--fotos", action="store_true", help="também desenha as vistas da ficha de arte e junta tudo numa folha")
    p = sub.add_parser("planta", help="a montagem vista de cima, com régua, fundura e percurso (segundos)")
    p.add_argument("onde", nargs="+", metavar="LUGAR|x z X Z", help="o lugar da ficha de pontos, ou um recorte")
    p = sub.add_parser("pontos", help="as contas do lugar: o que se vê do caminho, escala, ritmo, travessia; e onde pôr uma coisa")
    p.add_argument("id", help="o lugar em avaliacoes/<vitrine>/pontos")
    p.add_argument("--onde", nargs="+", type=float, metavar="N", help="largura altura [acima do chão]: onde algo assim seria mais visto")
    p.add_argument("--exigir", action="store_true", help="devolve 2 se houver algo a revisar")
    p = sub.add_parser("densidade", help="quanto assunto há em volta de quem anda: onde o caminho esvazia (VAZIO), onde só nadando se passa (NADO), onde um bloco em pé trava a trilha (TROPEÇO)")
    p.add_argument("id", help="o lugar em avaliacoes/<vitrine>/pontos")
    p.add_argument("--trechos", type=int, default=20, help="quantos trechos vazios mostrar")
    p = sub.add_parser("passeio", help="uma foto a cada tantos blocos de todo caminho do lugar, na altura dos olhos, e a pasta neutra para o crítico cego")
    p.add_argument("id", help="o lugar em avaliacoes/<vitrine>/pontos")
    p.add_argument("--cada", type=int, default=20, help="blocos entre uma foto e a outra")
    p.add_argument("--so", nargs="+", metavar="LINHA", help="só estas linhas (percurso, estrada ou trilha)")
    p.add_argument("--volta", action="store_true", help="anda no sentido contrário")
    sub.add_parser("resumo", help="árvore de lugares, construções e ocupantes")
    p = sub.add_parser("censo", help="quem mora, do que vive e o que o jogador faz em cada casa de um lugar")
    p.add_argument("id", nargs="?", help="o lugar (sem ele, todos)")
    p.add_argument("--criar", action="store_true", help="do censo aprovado, cria os construcoes/ e ocupantes/ que faltam")
    p = sub.add_parser("repeticao", help="casas parecidas demais: planta, telhado, material e código")
    p.add_argument("id", nargs="?", help="só as construções deste lugar")
    p = sub.add_parser("cenas", help="a biblioteca de cenas pequenas (worldgen/cenas/) e onde elas estão")
    p.add_argument("acao", nargs="?", choices=("lista", "folha", "sugerir", "ver"), default="lista")
    p.add_argument("versao", nargs="?", help="ver: a versão a conferir e fotografar na bancada")
    p.add_argument("--quantas", type=int, default=6)
    p.add_argument("--cena", help="só esta cena")
    sub.add_parser("mundo", help="save e posição da vitrine no mundo")
    for nome, ajuda in (("olho", "folha de construção renderizada"), ("ladrilhos", "vista em ladrilhos")):
        p = sub.add_parser(nome, help=ajuda)
        p.add_argument("fonte", help="'portao', um .nbt, ou vanilla:<caminho em data/minecraft/structure>")
        p.add_argument("--titulo")
        p.add_argument("--sem-chao", action="store_true", help="não põe grama em volta")
        p.add_argument("--frente", choices=["sul", "norte", "leste", "oeste"], help="padrão: o lado da porta")
        p.add_argument("--escala", type=float, default=16, help="px por bloco (ladrilhos)")
        p.add_argument("--blocos", help="cena: blocos separados por vírgula (sem namespace = oldstories)")
        p.add_argument("--ensaio", action="store_true",
                       help="lê também art/forge/out/ensaio (o install --ensaio da forja)")
    p = sub.add_parser("obra", help="constrói uma construção do E2 (template + folha)")
    p.add_argument("id", help="id da construção (construcoes/<id>.py)")
    p.add_argument("--titulo")
    p.add_argument("--so-nbt", action="store_true", help="só o template, sem a folha")
    p.add_argument("--ensaio", action="store_true", help="lê também art/forge/out/ensaio")
    p.add_argument("--jogo", nargs="?", const="vitrine", metavar="SAVE",
                   help="grava também a maquete (obra + terreno de teste) no generated/ do save para o /place "
                        "(padrão: o save da vitrine; ou o nome de uma pasta em run-server)")
    p.add_argument("--sem-inspetor", action="store_true", help="não roda o inspetor")
    p = sub.add_parser("inspecionar", help="o inspetor de uma construção do E2 (saída em texto)")
    p.add_argument("id", help="id da construção (construcoes/<id>.py)")
    p.add_argument("--limite", type=int, default=40, help="avisos mostrados por grupo")
    p.add_argument("--ensaio", action="store_true", help="lê também art/forge/out/ensaio")
    descartar = "apaga também onde há edição à mão não recolhida (com cópia)"
    p = sub.add_parser("percorrer", help="fotografa a obra por dentro, na altura dos olhos: cômodos, escadas, passarelas e defeitos (sem abrir o jogo)")
    p.add_argument("id", help="id da construção, ou id:paleta")
    p.add_argument("--so", metavar="TEXTO", help="só os quadros com este texto no título")
    sub.add_parser("faltas", help="os blocos que as obras pediram e o mod ainda não tem (o.falta)")
    p = sub.add_parser("blocos", help="os blocos do mod para construir: papel, cor e em quantas obras cada um já entrou")
    p.add_argument("--novos", action="store_true", help="só os que nenhuma obra usou ainda")
    p = sub.add_parser("terreno", help="terreno e rio da vitrine (E3): mapa, vista isométrica, pacote de mundo")
    p.add_argument("--exportar", action="store_true", help="escreve o pacote no save (servidor desligado)")
    p.add_argument("--save", help="outra pasta em run-server (padrão: o save do vitrine.yaml)")
    p.add_argument("--sem-imagens", action="store_true", help="não desenha o mapa e a vista")
    p.add_argument("--sem-regiao", action="store_true", help="não desenha o olho de região (~2 min)")
    p.add_argument("--sem-vegetacao", action="store_true", help="sem chão por área e sem árvores")
    p.add_argument("--sem-marcas", action="store_true", help="ignora o marcas.json da mesa")
    p.add_argument("--descartar-edicoes", action="store_true", help=descartar)
    p = sub.add_parser("construir", help="constrói a partir das marcas da mesa (E4) e exporta para o save")
    p.add_argument("--save", help="outra pasta em run-server (padrão: o save do vitrine.yaml)")
    p.add_argument("--sem-exportar", action="store_true", help="não escreve no save")
    p.add_argument("--mesmo-assim", action="store_true", help="exporta com infração das leis do lugar (só para teste)")
    p.add_argument("--sem-regiao", action="store_true", help="volta curta, para quem está iterando: não redesenha os mapas da página (o `mesa run` cobra a volta inteira)")
    p.add_argument("--descartar-edicoes", action="store_true", help=descartar)
    sub.add_parser("postos", help="onde os NPCs ficam nas obras do último construir (vitrines/<v>/postos.json)")
    p = sub.add_parser("instalar", help="instala o pacote pendente do último construir (servidor desligado)")
    p.add_argument("--esperar", action="store_true", help="espera o servidor parar")
    p.add_argument("--descartar-edicoes", action="store_true", help=descartar)
    p = sub.add_parser("recolher", help="guarda no git o que foi feito à mão no jogo (servidor desligado)")
    p.add_argument("--nome", help="nome do que está sendo guardado (padrão: edicao_<data>_<x>_<z>)")
    p.add_argument("--area", type=int, nargs=4, metavar=("X0", "Z0", "X1", "Z1"),
                   help="confere também esta caixa, em coordenadas de mundo (edição que o mod não viu)")
    p.add_argument("--seco", action="store_true", help="só mostra onde há edição")
    p = sub.add_parser("foto", help="fotos do jogo de verdade nos pontos fixos da vitrine (abre uma janela do jogo)")
    p.add_argument("ids", nargs="*", help="só estas fotos (padrão: todas as de fotos.yaml)")
    p.add_argument("--fonte", choices=["save", "pendente", "montar"], default="save",
                   help="de onde vem o mundo: uma cópia do save, o construir ainda não instalado, ou montado agora")
    p.add_argument("--de", type=int, nargs="+", metavar="N", help="foto avulsa: x z (ou x z y) da câmera, local")
    p.add_argument("--para", type=int, nargs="+", metavar="N", help="foto avulsa: x z (ou x y z) do alvo")
    p.add_argument("--lugar", help="as câmeras da ficha do lugar, as mesmas do Olho")
    p.add_argument("--lista", help="pontos de um .yaml no formato de fotos.yaml")
    p.add_argument("--obra", nargs="+", help="construções da bancada, postas lado a lado no estúdio (com --em) e fotografadas pelas VISTAS delas")
    p.add_argument("--em", type=int, nargs=2, metavar=("X", "Z"), help="com --obra: onde, local")
    p.add_argument("--shaders", action="store_true", help="com o Iris e o pacote de shaders do run/")
    p.add_argument("--nome", default="avulsa")
    p.add_argument("--hora", default="dia")
    p.add_argument("--acima", type=float, default=2)
    p.add_argument("--visao", type=int, default=16)
    p.add_argument("--sem-vegetacao", action="store_true", help="com --fonte montar: sem chão por área nem árvores")
    p = sub.add_parser("paleta", help="o que combina com um bloco pela cor da textura; --obra mede onde uma obra troca de cor")
    p.add_argument("bloco", nargs="*", help="um bloco (o que combina com ele) ou mais (a distância do primeiro aos outros)")
    p.add_argument("--obra", default=None, help="o id de uma construção, ou id:paleta")
    p.add_argument("--medir", action="store_true", help="refaz o cores.json das texturas do jogo e do mod")
    p.add_argument("--limite", type=int, default=12)
    p = sub.add_parser("quadra", help="os estudos lado a lado no campo de teste do ensaio (vitrines/ensaio/quadra.yaml), com fotos")
    p.add_argument("--so", nargs="+", help="fotografa só estas obras (todas são postas)")
    p.add_argument("--vistas", nargs="+", help="só estas câmeras de cada obra (rua, alto, noite...)")
    p.add_argument("--shaders", action="store_true", help="com o Iris e o pacote de shaders do run/")
    p.add_argument("--sem-fotos", action="store_true", help="só assenta (com --instalar)")
    p.add_argument("--instalar", action="store_true", help="grava o campo no save do ensaio (servidor desligado); obra com aviso do inspetor não passa")
    p.add_argument("--mesmo-assim", metavar="MOTIVO", help="instala com aviso do inspetor, e diz por quê")
    p = sub.add_parser("testar", help="a suíte inteira, repartida em processos")
    p.add_argument("--processos", type=int, help="quantos lado a lado (padrão: metade dos núcleos lógicos, até 6)")
    p.add_argument("-k", dest="filtro", help="o -k do pytest")
    p = sub.add_parser("tempo", help="para onde foi o tempo de uma sessão: agente, ferramentas, esperas")
    p.add_argument("sessao", nargs="?", help="começo do id da sessão (padrão: a mais recente)")
    p.add_argument("--desde", help="só a partir desta hora local (2026-12-31T16:00)")
    p = sub.add_parser("run", help="sobe tudo: página, olho de região e servidor do Minecraft")
    p.add_argument("--porta", type=int, default=8766)
    p.add_argument("o_que", nargs="?", choices=["client", "cliente"], help="o mesmo que --cliente")
    p.add_argument("--cliente", action="store_true",
                   help="derruba o que estiver ligado e sobe tudo de novo, com o cliente do Minecraft")
    p.add_argument("--olho", action="store_true", help="abre também a aba do olho puro (só olhar)")
    p.add_argument("--manter", action="store_true", help="segue com o servidor no ar mesmo se o mod mudou depois")
    p.add_argument("--sem-servidor", action="store_true", help="não sobe o servidor do Minecraft")
    p.add_argument("--sem-navegador", action="store_true", help="não abre as abas no navegador")
    p.add_argument("--seco", action="store_true", help="só mostra o que faria")
    p = sub.add_parser("serve", help="a mesa (E4): página local para marcar a vitrine")
    p.add_argument("--porta", type=int, default=8766)
    p = sub.add_parser("lote", help="lotes (E4b): ficha do lugar, implantação, posições, folha, etapa")
    p.add_argument("id", nargs="?", help="a marca do lote (ex.: u0003); sem ele, lista os lotes")
    p.add_argument("acao", nargs="?", choices=["ver", "ficha", "implantar", "posicoes", "folha", "fotos", "etapa"])
    p.add_argument("arquivo", nargs="?", help="implantar: o yaml (padrão out/lotes/<id>/implantacao.yaml); "
                                              "etapa: a etapa nova")
    p.add_argument("--sem-passeio", action="store_true", help="folha: sem o passeio de perto (mais rápido)")
    p.add_argument("--vistas", nargs="+", help="fotos: só estas câmeras das VISTAS da obra")
    p.add_argument("--rascunho", action="store_true", help="fotos: sem o inspetor (enquanto se desenha)")
    p.add_argument("--sem-posicoes", action="store_true",
                   help="folha: não copia as posições aceitas na mesa para os yamls antes")
    p = sub.add_parser("relevo", help="relevo (MESA_RELEVO.md): prévia, ficha, croquis e propostas do /relevo; "
                                      "galeria dos pincéis")
    rsub = p.add_subparsers(dest="acao", required=True)
    from .terreno.previa import argumentos as _args_previa
    _args_previa(rsub.add_parser("previa", help="prévia de um recorte ou de um item/marca em segundos (out/relevo)"))
    pq = rsub.add_parser("quedas", help="uma vista em perspectiva de cada cachoeira, como o jogador a veria "
                                         "(out/relevo/quedas.png)")
    pq.add_argument("rios", nargs="*", help="só estes rios (padrão: todos)")
    pq.add_argument("--min", type=int, default=12, help="só quedas deste tamanho para cima")
    pb_ = rsub.add_parser("beira", help="a linha da face de um paredão (na beira de cima ou na altura --y), pronta "
                                        "para beiral e prateleira")
    pb_.add_argument("caixa", nargs="+", help="x0 z0 largura profundidade, ou o id de um item/marca")
    pb_.add_argument("--lado", default="sul", choices=("sul", "norte", "leste", "oeste"), help="para onde fica o vazio")
    pb_.add_argument("--y", type=int, default=None, help="a face nesta altura (padrão: a beira de cima)")
    pb_.add_argument("--passo", type=int, default=8)
    pl_ = rsub.add_parser("lugar", help="o portão: o lugar inteiro como o jogador chega (4 lados e de dentro do "
                                        "vão), com pedra no ar e caverna viva (out/relevo/lugar_<nome>.png)")
    pl_.add_argument("caixa", nargs="+", help="x0 z0 largura profundidade, ou o id de um item de terreno ou marca")
    pl_.add_argument("--margem", type=int, default=48)
    pr_ = rsub.add_parser("rochas", help="uma vista em perspectiva de cada pedra no ar (arco, beiral, cogumelo), "
                                         "como o jogador a veria (out/relevo/rochas.png)")
    pr_.add_argument("ids", nargs="*", help="só estes itens (padrão: todos)")
    pa = rsub.add_parser("agua", help="confere as regras da água (segundos com o relevo guardado), na vitrine ou "
                                      "só numa caixa/item")
    pa.add_argument("caixa", nargs="*", help="x0 z0 largura profundidade, ou o id de um item de terreno ou marca")
    pa.add_argument("--margem", type=int, default=48)
    pe = rsub.add_parser("erosao", help="esculpe a vitrine pela água (item `pincel: erosao`): mapa e rios sugeridos "
                                        "em out/erosao/<vitrine>/")
    pe.add_argument("--celula", type=float, help="blocos por célula (8 = rascunho rápido)")
    pe.add_argument("--rios", type=int, default=8, help="quantos rios traçar no máximo")
    pe.add_argument("--area", type=float, default=250_000, help="blocos² de chuva para um rio contar")
    rsub.add_parser("pinceis", help="refaz a galeria dos pincéis (docs/pinceis/, usada em docs/MESA_PINCEIS.md)")
    # o /relevo (MESA_RELEVO.md, R1)
    rsub.add_parser("lista", help="os pedidos de relevo (área classe relevo), as propostas e os rascunhos")
    pf = rsub.add_parser("ficha", help="a ficha do lugar do relevo: out/relevo/<id>/ficha.md, mapa.png, atual/")
    pf.add_argument("id", help="o nome do relevo (pasta em out/relevo); sem alvo, também é o alvo")
    pf.add_argument("alvo", nargs="*", help="uma marca, um item de terreno ou x0 z0 largura profundidade")
    pf.add_argument("--margem", type=int, default=48)
    pf.add_argument("--sem-previa", action="store_true", help="sem a prévia dos 4 lados (atual/)")
    pc = rsub.add_parser("croquis", help="uma prévia por variação do out/relevo/<id>/proposta.yaml: croquis.png")
    pc.add_argument("id")
    pc.add_argument("--k", type=float, default=0.3, help="inclinação da câmera")
    pp = rsub.add_parser("propor", help="a variação escolhida vira terreno/relevo_<id>.yaml (estado: proposta) "
                                        "e os ganchos viram marcas da IA; roda a prévia dos 4 lados")
    pp.add_argument("id")
    pp.add_argument("--variacao", help="a chave da variação (padrão: 'escolhida' do proposta.yaml)")
    for nome, ajuda in (("aceitar", "as propostas do relevo passam a valer (e os ganchos ficam aceitos)"),
                        ("descartar", "tira os pincéis propostos e os ganchos ainda não aceitos do relevo")):
        rsub.add_parser(nome, help=ajuda).add_argument("id")
    # a R3 (MESA_RELEVO.md): o /lote chama o relevo quando o lote não tem patamar bom
    pt = rsub.add_parser("patamar", help="rascunho de patamar de um lote sem patamar bom (out/relevo/<lote>/"
                                         "proposta.yaml, 2 variações); precisa da ficha do lote")
    pt.add_argument("id", help="o lote (marca classe lote)")
    pt.add_argument("--relevo", help="o nome do relevo (padrão: o id do lote)")
    plb = rsub.add_parser("labirinto", help="rascunho de labirinto de fendas num platô numa área da mesa "
                                            "(mesa/relevo/labirinto.py): out/relevo/<id>/proposta.yaml")
    plb.add_argument("id")
    plb.add_argument("marca", help="a área da mesa (o contorno do platô)")
    plb.add_argument("--entrada", type=int, nargs=2, help="x z: a boca sai na borda mais perto daqui")
    plb.add_argument("--semente", type=int, default=7)
    plb.add_argument("--topo", type=int, default=114)
    plb.add_argument("--piso", type=int, default=73)
    p = sub.add_parser("marcas", help="lista as marcas da página com coordenada de mundo")
    p.add_argument("--estado", choices=["proposta", "aceita", "feita", "descartada"])
    p.add_argument("--pontos", type=int, default=6, help="pontos mostrados por marca")
    a = ap.parse_args(argv)
    if a.vitrine is None:
        if a.cmd in ("run", "serve", "avaliar", "ciclo", "conferir", "planta", "pontos", "leis"):
            from .mundo import ler
            a.vitrine = ler()["regioes"][0]
        else:
            a.vitrine = "ensaio"
    if a.cmd == "testar":
        from .testar import testar
        return testar(a.processos, ["-k", a.filtro] if a.filtro else [])
    if a.cmd == "tempo":
        from .tempo import rodar
        return rodar(a)
    if a.cmd == "obra":
        return _obra(a)
    if a.cmd == "inspecionar":
        return _inspecionar(a)
    if a.cmd == "percorrer":
        return _percorrer(a)
    if a.cmd == "blocos":
        from .blocos import texto
        print(texto(a.novos))
        return 0
    if a.cmd == "faltas":
        return _faltas(a)
    if a.cmd in ("olho", "ladrilhos"):
        return _olho(a)
    try:
        v = carregar(pasta_vitrine(a.vitrine))
    except ErroFormato as e:
        print(f"ERRO: {e}")
        return 1
    if a.cmd == "validar":
        return _validar(v)
    if a.cmd == "ciclo":
        from .ciclo import rodar
        return rodar(v, a)
    if a.cmd == "avaliar":
        from .avaliar import rodar
        return rodar(v, a)
    if a.cmd == "conferir":
        from .conferir import rodar
        return rodar(v, a)
    if a.cmd == "planta":
        from .planta import rodar
        return rodar(v, a)
    if a.cmd == "pontos":
        from .pontos import rodar
        return rodar(v, a)
    if a.cmd == "densidade":
        from .densidade import rodar
        return rodar(v, a)
    if a.cmd == "passeio":
        from .passeio import rodar
        return rodar(v, a)
    if a.cmd == "leis":
        from .leis import rodar
        return rodar(v, a)
    if v.erros and a.cmd == "mundo":
        return _validar(v)
    if a.cmd == "censo":
        return _censo(a, v)
    if a.cmd == "repeticao":
        from .repeticao import rodar as repeticao
        return repeticao(v, a.id)
    if a.cmd == "cenas":
        return _cenas(a, v)
    if a.cmd == "terreno":
        return _terreno(a, v)
    if a.cmd == "instalar":
        return _instalar(a, v)
    if a.cmd == "paleta":
        return _paleta(a)
    if a.cmd == "quadra":
        from . import quadra
        try:
            return quadra.rodar(v, a.so, a.vistas, a.shaders, a.instalar, a.sem_fotos, a.mesmo_assim)
        except quadra.ErroQuadra as e:
            print(f"ERRO: {e}")
            return 1
    if a.cmd == "foto":
        from .foto import ErroFoto, rodar
        avulsa = {"id": a.nome, "de": a.de, "para": a.para, "acima": a.acima, "visao": a.visao,
                  "hora": int(a.hora) if a.hora.isdigit() else a.hora} if a.de and a.para else None
        try:
            return rodar(v, a.ids, a.fonte, avulsa, not a.sem_vegetacao, a.lugar, a.lista, a.shaders, a.obra, a.em)
        except (ErroFoto, RuntimeError) as e:
            print(f"ERRO: {e}")
            return 1
    if a.cmd == "recolher":
        return _recolher(a, v)
    if a.cmd == "construir":
        a.exportar = not a.sem_exportar
        a.sem_imagens = a.sem_regiao             # quem dispensa o olho de região quer a volta curta
        a.sem_vegetacao = False
        a.sem_marcas = False
        return _terreno(a, v, construir=True)
    if a.cmd == "run":
        return _run(a, v)
    if a.cmd == "serve":
        return _serve(a, v)
    if a.cmd == "postos":
        from .postos import refazer
        print(refazer(v.pasta, ROOT / "out" / "terreno" / "construir.json"))
        return 0
    if a.cmd == "marcas":
        return _marcas(a, v)
    if a.cmd == "lote":
        return _lote(a, v)
    if a.cmd == "relevo":
        return _relevo(a, v)
    return {"resumo": _resumo, "mundo": _mundo}[a.cmd](v)


if __name__ == "__main__":
    raise SystemExit(main())
