"""Validador do JSON de mob (R0 da reforma do Campeão Caído, docs/CAMPEAO_REFORMA.md).

O jogo lê o mob com os codecs Java de `com.oldstories.mob` e RECUSA o arquivo inteiro se algo falha (carga estrita).
Este módulo confere o JSON ANTES de instalar, com os mesmos limites: em vez de copiar os limites à mão (e divergir), ele
lê os próprios codecs no código Java (`Codec.floatRange(a, b).optionalFieldOf("nome", ...)`, `X.CODEC.listOf()...`) e
monta o esquema. Por cima, as regras que o codec não tem ou que só existem no `validate()` do Java:

  ERROS (bloqueiam a instalação; os de codec e do validate() o jogo também recusa, "RECUSADO pelo jogo"):
    - campo obrigatório ausente, tipo errado, número fora do limite do codec;
    - golpe (hit/raio) no tick >= length_ticks; max_range < min_range; ataque sem hits, raios ou feixe;
    - extras de chefe (boss.moves) com tick depois do fim do golpe, ou para um golpe que não existe;
    - fases citando golpes que não existem; animação que não existe no .animation.json;
    - R4: Eco ("echo") com impacto que não existe ou que cai antes do impacto dele; puxão com "toward" desconhecido;
      parceria ("partner") com dupla cuja resposta não existe, "after" menor que "gap_ticks" (a regra de justiça),
      ou citando golpes do dono que não existem;
    - som "oldstories:*" que não está no sounds.json; efeito V2 que não está em assets/oldstories/fx;
  AVISOS:
    - max_range maior que o alcance do primeiro impacto (caixa de ataque do vanilla + reach + bote até ele), em golpe
      que depende do alcance (sem passo, salto, bote com mira ou voo);
    - campo que o codec não conhece (o jogo ignora em silêncio: costuma ser erro de digitação);
    - som ou partícula do vanilla num mob com "boss" (regra 2 da reforma: zero vanilla no chefe);
    - reach > 8 sem "aoe".

Uso:  python -m forge check <mob>            (o JSON instalado em data/oldstories/oldstories/mob/<mob>.json)
      python -m forge check <arquivo.json>
O `build --install` roda o mesmo validador e não instala se houver erro.
"""
from __future__ import annotations

import json
import re
import sys
from dataclasses import dataclass, field
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
JAVA = REPO / "src/main/java/com/oldstories/mob"
ASSETS = REPO / "src/main/resources/assets/oldstories"
DATA = REPO / "src/main/resources/data/oldstories/oldstories"

# Mob.getAttackBoundingBox() do vanilla (1.20.5+): a caixa do mob crescida sqrt(2.04) - 0.6 na horizontal.
VANILLA_ATTACK_INFLATE = 2.04 ** 0.5 - 0.6
# Atrito no chão comum: velocidade horizontal x (0,6 * 0,91) por tick. O bote soma "forward" à velocidade.
GROUND_DRAG = 0.6 * 0.91
# Folga do alcance real contra o max_range (blocos).
RANGE_SLACK = 0.05


# ------------------------------------------------------------------------------------------- esquema a partir do Java
@dataclass
class Spec:
    kind: str                       # record | list | map | float | int | bool | string | id | particle | vec3 | any | alt
    lo: float | None = None
    hi: float | None = None
    fields: dict = field(default_factory=dict)      # record: nome -> (Spec, obrigatório)
    item: "Spec | None" = None                       # list/map
    alts: list = field(default_factory=list)         # alt
    name: str = ""                                   # record: nome Java (mensagens)


def _strip_comments(src: str) -> str:
    src = re.sub(r"/\*.*?\*/", "", src, flags=re.S)
    return re.sub(r"//[^\n]*", "", src)


def _balanced(src: str, start: int) -> int:
    """Índice do parêntese que fecha o aberto em src[start] == '('."""
    depth = 0
    for i in range(start, len(src)):
        c = src[i]
        if c == "(":
            depth += 1
        elif c == ")":
            depth -= 1
            if depth == 0:
                return i
    raise ValueError("parênteses desbalanceados")


def _split_top(args: str) -> list[str]:
    """Separa por vírgula no nível de cima (fora de parênteses/chaves)."""
    out, depth, cur = [], 0, []
    for c in args:
        if c in "([{<":
            depth += 1
        elif c in ")]}>":
            depth -= 1
        if c == "," and depth == 0:
            out.append("".join(cur))
            cur = []
        else:
            cur.append(c)
    if "".join(cur).strip():
        out.append("".join(cur))
    return out


class JavaSchema:
    """Os codecs dos records de com.oldstories.mob (e mob.fx), lidos do código-fonte."""

    def __init__(self, root: Path = JAVA):
        # (arquivo, nome do record) -> {nome do campo estático -> texto do codec}
        self.codecs: dict[tuple[str, str], dict[str, str]] = {}
        self.records_by_name: dict[str, list[tuple[str, str]]] = {}
        # arquivo -> nomes simples importados de com.oldstories.mob.* (o arquivo de origem é "<Nome>.java")
        self.imports: dict[str, set[str]] = {}
        for path in sorted(root.rglob("*.java")):
            src = _strip_comments(path.read_text(encoding="utf-8"))
            self.imports[path.name] = set(re.findall(r"import\s+com\.oldstories\.mob\.[\w.]*?\.?([A-Z]\w*)\s*;", src))
            for rec, body in self._records(src):
                key = (path.name, rec)
                self.codecs[key] = self._static_codecs(body)
                self.records_by_name.setdefault(rec, []).append(key)
        self._cache: dict[tuple[str, str, str], Spec] = {}

    @staticmethod
    def _records(src: str):
        """(nome, corpo) de cada record/classe/enum, incluindo os aninhados (o corpo inclui os filhos)."""
        for m in re.finditer(r"\b(record|class|enum|interface)\s+([A-Z]\w*)", src):
            brace = src.find("{", m.end())
            if brace < 0:
                continue
            depth = 0
            for i in range(brace, len(src)):
                if src[i] == "{":
                    depth += 1
                elif src[i] == "}":
                    depth -= 1
                    if depth == 0:
                        yield m.group(2), src[brace:i + 1]
                        break

    @staticmethod
    def _static_codecs(body: str) -> dict[str, str]:
        """Campos estáticos de codec declarados no nível de cima deste corpo (não nos records filhos)."""
        out = {}
        depth = 0
        i = 0
        top = []
        # só o texto de profundidade 1 (o corpo do próprio record)
        for c in body:
            if c == "{":
                depth += 1
                if depth > 1:
                    top.append(" ")
                    continue
            elif c == "}":
                depth -= 1
                continue
            if depth == 1:
                top.append(c)
        flat = "".join(top)
        for m in re.finditer(r"static\s+final\s+[\w.<>?,\s]+?\s([A-Z_]+)\s*=", flat):
            name = m.group(1)
            j = m.end()
            # vai até o ';' do nível de cima
            depth = 0
            k = j
            while k < len(flat):
                c = flat[k]
                if c in "([{":
                    depth += 1
                elif c in ")]}":
                    depth -= 1
                elif c == ";" and depth == 0:
                    break
                k += 1
            out[name] = flat[j:k].strip()
            i = k
        return out

    def _resolve(self, simple: str, here: str) -> tuple[str, str] | None:
        keys = self.records_by_name.get(simple, [])
        if not keys:
            return None
        for k in keys:
            if k[0] == here:
                return k
        if simple in self.imports.get(here, ()):
            for k in keys:
                if k[0] == f"{simple}.java":
                    return k
        return keys[0]

    def record(self, simple: str, here: str = "MobDefinition.java", codec: str = "CODEC") -> Spec:
        key = self._resolve(simple, here)
        if key is None:
            return Spec("any")
        ck = (key[0], key[1], codec)
        if ck in self._cache:
            return self._cache[ck]
        spec = Spec("record", name=key[1])
        self._cache[ck] = spec            # recursão (records que se citam)
        text = self.codecs[key].get(codec) or self.codecs[key].get("MAP_CODEC" if codec == "CODEC" else "CODEC", "")
        parsed = self._parse_codec(text, key)
        if parsed.kind == "record":
            spec.fields = parsed.fields
        else:
            spec.kind, spec.alts, spec.item, spec.lo, spec.hi = parsed.kind, parsed.alts, parsed.item, parsed.lo, parsed.hi
        return spec

    def _parse_codec(self, text: str, key: tuple[str, str]) -> Spec:
        text = text.strip()
        m = re.search(r"RecordCodecBuilder\s*\.\s*(?:<[^>]*>\s*)?(create|mapCodec)\s*\(", text)
        if m:
            g = text.find("group(", m.end())
            end = _balanced(text, g + len("group"))
            fields = {}
            for entry in _split_top(text[g + len("group("):end]):
                entry = re.sub(r"\.forGetter\s*\(.*\)\s*$", "", entry.strip(), flags=re.S).strip()
                fm = re.search(r"\.(optionalFieldOf|fieldOf)\(\s*\"([a-z0-9_]+)\"", entry)
                if fm:
                    sub = self._parse_type(entry[:fm.start()], key)
                    fields[fm.group(2)] = (sub, fm.group(1) == "fieldOf")
                else:
                    # MapCodec sem nome: os campos dele ficam no mesmo nível
                    sub = self._parse_type(entry, key)
                    if sub.kind == "record":
                        fields.update(sub.fields)
            return Spec("record", fields=fields, name=key[1])
        m = re.match(r"Codec\.withAlternative\((.*)\)\s*$", text, re.S)
        if m:
            parts = _split_top(m.group(1))
            return Spec("alt", alts=[self._parse_type(p, key) for p in parts])
        m = re.match(r"([A-Z_]+)\.codec\(\)\s*$", text)        # MAP_CODEC.codec()
        if m:
            return self.record(key[1], key[0], m.group(1))
        return self._parse_type(text, key)

    def _parse_type(self, expr: str, key: tuple[str, str]) -> Spec:
        expr = re.sub(r"\s+", "", expr)
        if expr.endswith(".listOf()"):
            return Spec("list", item=self._parse_type(expr[:-len(".listOf()")], key))
        m = re.match(r"Codec\.unboundedMap\(Codec\.STRING,(.+)\)$", expr)
        if m:
            return Spec("map", item=self._parse_type(m.group(1), key))
        m = re.match(r"Codec\.(floatRange|intRange|doubleRange)\(([-\d.eEfFdD]+),([-\d.eEfFdD]+)\)", expr)
        if m:
            num = lambda s: float(re.sub(r"[fFdD]$", "", s))
            return Spec("int" if m.group(1) == "intRange" else "float", lo=num(m.group(2)), hi=num(m.group(3)))
        simple = {"Codec.FLOAT": "float", "Codec.DOUBLE": "float", "Codec.INT": "int", "Codec.BOOL": "bool",
                  "Codec.STRING": "string", "ResourceLocation.CODEC": "id",
                  "net.minecraft.resources.ResourceLocation.CODEC": "id", "ParticleTypes.CODEC": "particle",
                  "Vec3.CODEC": "vec3", "SOUND": "id"}
        if expr in simple:
            return Spec(simple[expr])
        if "byNameCodec()" in expr:
            return Spec("id")
        m = re.match(r"(?:[\w.]*\.)?([A-Z]\w*)\.(CODEC|MAP_CODEC|NESTED_CODEC|FLAT_CODEC)$", expr)
        if m:
            target = self._resolve(m.group(1), key[0])
            if target is not None and m.group(2) in self.codecs.get(target, {}):
                txt = self.codecs[target][m.group(2)]
                if "fromEnum" in txt:
                    return Spec("string")
                return self.record(m.group(1), key[0], m.group(2))
            return Spec("any")
        if re.fullmatch(r"[A-Z_]+", expr) and expr in self.codecs.get(key, {}):
            return self._parse_codec(self.codecs[key][expr], key)
        return Spec("any")


# ------------------------------------------------------------------------------------------- conferência
class Report:
    """errors = bloqueia a instalação; fatal = o subconjunto que o jogo também recusa (codec ou validate() do Java)."""

    def __init__(self):
        self.errors: list[str] = []
        self.fatal: list[str] = []
        self.warnings: list[str] = []
        self.geo_path: Path | None = None

    def err(self, path, msg, fatal=False):
        self.errors.append(f"{path}: {msg}")
        if fatal:
            self.fatal.append(f"{path}: {msg}")

    def warn(self, path, msg):
        self.warnings.append(f"{path}: {msg}")


def _num(v):
    return isinstance(v, (int, float)) and not isinstance(v, bool)


def check_value(v, spec: Spec, path: str, rep: Report) -> bool:
    """Confere v contra o esquema; True se o codec aceitaria."""
    k = spec.kind
    if k == "any":
        return True
    if k == "alt":
        trials = []
        for alt in spec.alts:
            r = Report()
            if check_value(v, alt, path, r) and not r.errors:
                rep.warnings.extend(r.warnings)
                return True
            trials.append(r)
        best = min(trials, key=lambda r: len(r.errors))
        rep.errors.extend(best.errors)
        rep.fatal.extend(best.fatal)
        return False
    if k == "record":
        if not isinstance(v, dict):
            rep.err(path, fatal=True, msg=f"esperava um objeto ({spec.name}), veio {json.dumps(v, ensure_ascii=False)[:60]}")
            return False
        ok = True
        for name, (sub, required) in spec.fields.items():
            if name not in v:
                if required:
                    rep.err(path, fatal=True, msg=f"falta o campo obrigatório \"{name}\"")
                    ok = False
                continue
            ok &= check_value(v[name], sub, f"{path}.{name}", rep)
        for name in v:
            if name not in spec.fields and not name.startswith("_"):
                rep.warn(path, f"campo \"{name}\" não existe em {spec.name}: o jogo ignora (erro de digitação?)")
        return ok
    if k == "list":
        if not isinstance(v, list):
            rep.err(path, fatal=True, msg="esperava uma lista")
            return False
        ok = True
        for i, x in enumerate(v):
            ok &= check_value(x, spec.item, f"{path}[{i}]", rep)
        return ok
    if k == "map":
        if not isinstance(v, dict):
            rep.err(path, fatal=True, msg="esperava um objeto (mapa)")
            return False
        ok = True
        for key, x in v.items():
            ok &= check_value(x, spec.item, f"{path}.{key}", rep)
        return ok
    if k in ("float", "int"):
        if not _num(v) or (k == "int" and float(v) != int(v)):
            rep.err(path, fatal=True, msg=f"esperava {'inteiro' if k == 'int' else 'número'}, veio {v!r}")
            return False
        if spec.lo is not None and not (spec.lo <= v <= spec.hi):
            rep.err(path, fatal=True, msg=f"{v} fora do limite [{spec.lo:g}, {spec.hi:g}]")
            return False
        return True
    if k == "bool":
        if not isinstance(v, bool):
            rep.err(path, fatal=True, msg=f"esperava true/false, veio {v!r}")
            return False
        return True
    if k in ("string", "id"):
        if not isinstance(v, str):
            rep.err(path, fatal=True, msg=f"esperava texto, veio {json.dumps(v, ensure_ascii=False)[:60]}")
            return False
        if k == "id" and not re.fullmatch(r"([a-z0-9_.-]+:)?[a-z0-9_./-]+", v):
            rep.err(path, fatal=True, msg=f"id inválido {v!r}")
            return False
        return True
    if k == "particle":
        if isinstance(v, str) or (isinstance(v, dict) and isinstance(v.get("type"), str)):
            return True
        rep.err(path, fatal=True, msg="partícula precisa de \"type\"")
        return False
    if k == "vec3":
        if isinstance(v, list) and len(v) == 3 and all(_num(x) for x in v):
            return True
        rep.err(path, fatal=True, msg="esperava [x, y, z]")
        return False
    return True


def _walk(obj, path=""):
    """(caminho, chave, valor) de tudo no JSON."""
    if isinstance(obj, dict):
        for k, v in obj.items():
            p = f"{path}.{k}" if path else k
            yield p, k, v
            yield from _walk(v, p)
    elif isinstance(obj, list):
        for i, v in enumerate(obj):
            yield from _walk(v, f"{path}[{i}]")


def _animations(geo_id: str, anim_path: Path | None = None) -> set[str] | None:
    name = geo_id.split(":")[-1]
    p = anim_path or ASSETS / "animations/entity" / f"{name}.animation.json"
    if not p.exists():
        return None
    data = json.loads(p.read_text(encoding="utf-8"))
    prefix = f"animation.{name}."
    return {k[len(prefix):] for k in data.get("animations", {}) if k.startswith(prefix)}


def _move_ticks(move: dict):
    """(caminho, tick) de todo instante marcado nos extras de um golpe de chefe."""
    for i, d in enumerate(([move["dash"]] if "dash" in move else []) + move.get("dashes", [])):
        for f in ("lock_tick", "start_tick", "end_tick"):
            if f in d:
                yield f"dash[{i}].{f}", d[f]
    for group in ("line_hits", "sounds", "projectiles", "fissures", "scars", "fx"):
        for i, x in enumerate(move.get(group, [])):
            if isinstance(x, dict) and "tick" in x:
                yield f"{group}[{i}].tick", x["tick"]
    if "line_marker" in move:
        yield "line_marker.to_tick", move["line_marker"].get("to_tick", 0)
    if "leap" in move:
        for f in ("lock_tick", "start_tick", "land_tick"):
            if f in move["leap"]:
                yield f"leap.{f}", move["leap"][f]
    if "iai" in move:
        yield "iai.silence_to_tick", move["iai"].get("silence_to_tick", 0)


def first_hit_gap(attack: dict, root_motion: dict | None = None) -> float | None:
    """Alcance real (borda a borda, em blocos) do primeiro impacto: caixa de ataque do vanilla + reach + o que o bote
    (ou o root motion da animação, model.root_motion) já andou para a frente até ele. None se o ataque não tem
    hits."""
    hits = sorted(attack.get("hits", []), key=lambda h: h["tick"])
    if not hits:
        return None
    h = hits[0]
    travel = 0.0
    end = h["tick"] + h.get("window", 0)                # com janela o alcance é medido de novo até o fim dela
    for lunge in attack.get("lunges", []):
        n = end - lunge.get("tick", 0)
        if n > 0 and not lunge.get("aim"):
            f = lunge.get("forward", 0.0)
            travel += f * (1 - GROUND_DRAG ** n) / (1 - GROUND_DRAG)
    rows = (root_motion or {}).get(attack.get("anim", ""), [])
    if rows:
        # cumulativo [tick, frente, direita]; o tick conta como os hits
        before = [r for r in rows if r[0] <= h["tick"]]
        travel += max(0.0, before[-1][1] if before else rows[0][1])
    return VANILLA_ATTACK_INFLATE + h.get("reach", 0.6) + travel


HABITS = {"strafe", "flee", "close", "jump", "heal"}


def _first_hit(a: dict) -> int:
    return min((h.get("tick", 0) for h in a.get("hits", [])), default=a.get("length_ticks", 0))


def _check_ai(ai: dict | None, attacks: dict, rep: Report) -> None:
    """boss.ai (R3): todo golpe citado existe; a finta cai na armação (antes do primeiro impacto); a trava cai antes de
    algum impacto (senão não atrasa nada) e dentro do golpe."""
    if not ai:
        return
    p = "model.boss.ai"
    for name, t in ai.get("tactics", {}).items():
        if name not in attacks:
            rep.err(f"{p}.tactics", f"golpe {name!r} não existe")
        bad = set(t.get("punish", [])) - HABITS
        if bad:
            rep.err(f"{p}.tactics.{name}", f"hábito desconhecido {sorted(bad)} (vale: {sorted(HABITS)})")
    for name, nexts in ai.get("chains", {}).items():
        for n in [name, *nexts]:
            if n not in attacks:
                rep.err(f"{p}.chains.{name}", f"golpe {n!r} não existe")
    for n in ai.get("counters", []):
        if n not in attacks:
            rep.err(f"{p}.counters", f"golpe {n!r} não existe")
    for name, tick in ai.get("feints", {}).items():
        if name not in attacks:
            rep.err(f"{p}.feints", f"golpe {name!r} não existe")
        elif not 0 < tick < _first_hit(attacks[name]):
            rep.err(f"{p}.feints.{name}", f"tick {tick} fora da armação (1..{_first_hit(attacks[name]) - 1}): a finta "
                                          "tem de largar o golpe antes do primeiro impacto")
    for name, h in ai.get("hitches", {}).items():
        if name not in attacks:
            rep.err(f"{p}.hitches", f"golpe {name!r} não existe")
            continue
        a = attacks[name]
        if not any(x.get("tick", 0) > h.get("tick", 0) for x in a.get("hits", [])):
            rep.err(f"{p}.hitches.{name}", f"tick {h.get('tick')} depois do último impacto: a trava não atrasa nada")
    curves = ai.get("phases", [])
    if curves:
        for i, c in enumerate(curves):
            if c.get("patience_min", 0) > c.get("patience_max", 0):
                rep.err(f"{p}.phases[{i}]", "patience_min maior que patience_max")


def _check_echo_pull(name: str, move: dict, attack: dict, rep: Report) -> None:
    """R4: o Eco aponta impactos que existem, em pares (o dele antes do dela); o puxão tem âncora conhecida."""
    p = f"model.boss.moves.{name}"
    hits = attack.get("hits", [])
    echo = move.get("echo")
    if echo:
        mine, theirs = echo.get("hits", []), echo.get("from", [])
        if len(mine) != len(theirs):
            rep.err(f"{p}.echo", f"\"hits\" ({len(mine)}) e \"from\" ({len(theirs)}) têm de ter o mesmo tamanho")
        for a, b in zip(theirs, mine):
            if not (1 <= a <= len(hits) and 1 <= b <= len(hits)):
                rep.err(f"{p}.echo", f"impacto {a} -> {b} fora de \"hits\" (1..{len(hits)})")
            elif hits[b - 1]["tick"] <= hits[a - 1]["tick"]:
                rep.err(f"{p}.echo", f"o impacto da sombra ({b}, tick {hits[b - 1]['tick']}) tem de cair depois do "
                                     f"dele ({a}, tick {hits[a - 1]['tick']}): a mira trava no dele")
    pull = move.get("pull")
    if pull and pull.get("toward", "self") not in ("self", "owner"):
        rep.err(f"{p}.pull", f"toward {pull.get('toward')!r}: vale \"self\" ou \"owner\"")


FX_ANCHORS = ("mob", "bone", "target", "aim", "line", "landing")
FX_DIRS = ("facing", "target", "line")


def _bones(geo_id: str, novo: Path | None = None) -> set[str] | None:
    """Os ossos do modelo: o que está para ser instalado (`novo`), senão o instalado. None se não achou o .geo.json."""
    name = geo_id.split(":")[-1]
    p = ASSETS / "geo" / "entity" / f"{name}.geo.json"
    if novo is not None and novo.name == p.name and novo.exists():
        p = novo
    if not p.exists():
        return None
    data = json.loads(p.read_text(encoding="utf-8"))
    return {b.get("name") for g in data.get("minecraft:geometry", []) for b in g.get("bones", [])}


def _check_fx_cues(name: str, move: dict, model: dict, rep: Report, where: str | None = None, key: str = "fx",
                   length: int | None = None) -> None:
    """A linha do tempo de efeitos V2 do golpe (R5): âncora, osso que existe, passo ou salto para "line"/"landing".
    `where` + `key`: a mesma linha do tempo fora de golpe (troca de fase, fim, despertar e saída do lacaio)."""
    cues = move.get(key, [])
    if not cues:
        return
    for i, c in enumerate(cues):
        if length is not None and c.get("tick", 0) > length:
            rep.err(f"{where}.{key}[{i}]", f"tick {c['tick']} depois do fim ({length}): nunca toca")
    bones = _bones(model.get("geo", ""), getattr(rep, "geo_path", None)) if model.get("geo") else None
    n_dash = (1 if "dash" in move else 0) + len(move.get("dashes", []))
    for i, c in enumerate(cues):
        p = f"{where or f'model.boss.moves.{name}'}.{key}[{i}]"
        anchor = c.get("anchor", "mob")
        if anchor not in FX_ANCHORS:
            rep.err(p, f"anchor {anchor!r} desconhecida ({', '.join(FX_ANCHORS)})", fatal=True)
        if c.get("dir", "facing") not in FX_DIRS:
            rep.err(p, f"dir {c.get('dir')!r} desconhecida ({', '.join(FX_DIRS)})", fatal=True)
        if anchor == "bone":
            bone = c.get("bone", "")
            if not bone:
                rep.err(p, "anchor bone sem \"bone\"", fatal=True)
            elif bones is not None and bone not in bones:
                rep.err(p, f"osso {bone!r} não existe no modelo: o efeito fica nos pés")
        if "offset" in c and len(c["offset"]) != 3:
            rep.err(p, "offset precisa de 3 números", fatal=True)
        if (anchor == "line" or c.get("dir") == "line") and c.get("dash", 0) >= n_dash:
            rep.err(p, f"âncora/direção de linha sem o passo {c.get('dash', 0)} no golpe")
        if anchor == "landing" and "leap" not in move:
            rep.warn(p, "anchor landing num golpe sem \"leap\": cai na mira adiantada")


def _owner_attacks(data: dict) -> set[str] | None:
    """Os golpes do dono de uma sombra solta: o mob instalado cujas fases a soltam (shade_entity com o mesmo modelo)."""
    me = (data.get("model") or {}).get("geo", "").split(":")[-1]
    for path in sorted((DATA / "mob").glob("*.json")):
        try:
            other = json.loads(path.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            continue
        phases = ((other.get("model") or {}).get("boss") or {}).get("phases", [])
        if any(ph.get("shade_entity", "").split(":")[-1] == me for ph in phases):
            return {a.get("anim", "attack") for a in other["model"].get("attacks", [])}
    return None


def _check_partner(data: dict, partner: dict | None, attacks: dict, rep: Report) -> None:
    """R4: as duplas respondem com golpes dela e respeitam a regra de justiça; os golpes citados do dono existem."""
    if not partner:
        return
    p = "model.boss.partner"
    gap = partner.get("gap_ticks", 8)
    owner = _owner_attacks(data)
    if owner is None:
        rep.warn(p, "nenhum mob instalado solta esta sombra (phases[].shade_entity): os golpes do dono não foram "
                    "conferidos")
    for i, d in enumerate(partner.get("duos", [])):
        if d.get("answer") not in attacks:
            rep.err(f"{p}.duos[{i}]", f"resposta {d.get('answer')!r} não existe em model.attacks")
        if d.get("after", 10) < gap:
            rep.err(f"{p}.duos[{i}]", f"after {d.get('after', 10)} < gap_ticks {gap}: a resposta cairia em cima do "
                                      "golpe dele (a regra de justiça a seguraria sempre)")
        if owner is not None and d.get("owner") not in owner:
            rep.err(f"{p}.duos[{i}]", f"golpe do dono {d.get('owner')!r} não existe")
    if partner.get("repel") and partner["repel"] not in attacks:
        rep.err(f"{p}.repel", f"golpe {partner['repel']!r} não existe em model.attacks")
    for f in ("quiet", "after_pull"):
        for n in partner.get(f, []):
            if owner is not None and n not in owner:
                rep.err(f"{p}.{f}", f"golpe do dono {n!r} não existe")


def check(data: dict, rep: Report, schema: JavaSchema | None = None, anim_path: Path | None = None) -> Report:
    """anim_path: o .animation.json a conferir (o recém-gerado pela forja, antes de instalar); sem ele, o instalado."""
    if anim_path is not None:                                 # o modelo novo sai ao lado da animação nova
        rep.geo_path = anim_path.with_name(anim_path.name.replace(".animation.json", ".geo.json"))
    schema = schema or JavaSchema()
    check_value(data, schema.record("MobDefinition"), "mob", rep)
    model = data.get("model") or {}
    boss = model.get("boss")
    attacks = {a.get("anim", "attack"): a for a in model.get("attacks", []) if isinstance(a, dict)}

    # --- o validate() do MobAttack (o codec não diz)
    for name, a in attacks.items():
        p = f"model.attacks[{name}]"
        L = a.get("length_ticks", 0)
        if not (a.get("hits") or a.get("rays") or a.get("beam")):
            rep.err(p, "precisa de \"hits\", \"rays\" ou \"beam\"", fatal=True)
        for h in a.get("hits", []):
            if h.get("tick", 0) >= L:
                rep.err(p, f"golpe no tick {h.get('tick')} depois do fim (length_ticks {L})", fatal=True)
            elif h.get("tick", 0) + h.get("window", 0) >= L:
                rep.err(p, f"a janela do golpe no tick {h.get('tick')} passa do fim (length_ticks {L})", fatal=True)
            if h.get("reach", 0.6) > 8 and not h.get("aoe"):
                rep.warn(p, f"reach {h.get('reach')} > 8 sem \"aoe\": é golpe de arena?")
        for r in a.get("rays", []):
            if not (r.get("aim_tick", 0) <= r.get("lock_tick", 0) <= r.get("tick", 0) < L):
                rep.err(p, "raio fora de ordem: aim_tick <= lock_tick <= tick < length_ticks", fatal=True)
        if a.get("max_range", 2) < a.get("min_range", 0):
            rep.err(p, "max_range menor que min_range", fatal=True)
        # alcance coerente (só golpes que dependem do alcance: sem passo, salto, ondas ou raio de arena)
        # (o bote com "aim" calcula o impulso até o alvo, o salto tem "up", o voador mergulha: ficam de fora)
        move = (boss or {}).get("moves", {}).get(name, {})
        mobile = any(k in move for k in ("dash", "dashes", "leap", "pillar", "projectiles", "fissures", "iai"))
        jumps = any(l.get("aim") or l.get("up", 0) > 0 for l in a.get("lunges", []))
        gap = first_hit_gap(a, model.get("root_motion"))
        if (gap is not None and not mobile and not jumps and not model.get("flight") and not a.get("rays")
                and not a.get("beam")):
            mx = a.get("max_range", 2.0)
            if mx > gap + RANGE_SLACK:
                rep.warn(p, f"max_range {mx:g} passa do alcance do primeiro impacto ({gap:.2f} = caixa de ataque "
                            f"{VANILLA_ATTACK_INFLATE:.2f} + reach + bote): na borda, começa o golpe e erra")

    # --- extras de chefe e fases
    if boss:
        for name, move in boss.get("moves", {}).items():
            p = f"model.boss.moves.{name}"
            if name not in attacks:
                rep.err(p, "extras para um golpe que não existe em model.attacks")
                continue
            L = attacks[name].get("length_ticks", 0)
            _check_echo_pull(name, move, attacks[name], rep)
            _check_fx_cues(name, move, model, rep)
            for where, t in _move_ticks(move):
                if t >= L:
                    rep.err(p, f"{where} = {t} depois do fim do golpe (length_ticks {L}): nunca acontece")
        for i, ph in enumerate(boss.get("phases", [])):
            p = f"model.boss.phases[{i}]"
            for f in ("locked_attacks", "retired_attacks", "restore_attacks"):
                for n in ph.get(f, []):
                    if n not in attacks:
                        rep.err(p, f"{f}: golpe {n!r} não existe")
            if ph.get("opener") and ph["opener"] not in attacks:
                rep.err(p, f"opener {ph['opener']!r} não existe")
            _check_fx_cues("", ph, model, rep, p, length=ph.get("transition_ticks", 60))
        _check_fx_cues("", boss.get("defeat", {}), model, rep, "model.boss.defeat",
                       length=boss.get("defeat", {}).get("anim_ticks", 80))
        minion = boss.get("minion", {})
        _check_fx_cues("", minion, model, rep, "model.boss.minion", "vanish_fx", max(1, minion.get("vanish_ticks", 0)))
        _check_fx_cues("", minion, model, rep, "model.boss.minion", "wake_fx", model.get("dormant", {}).get("wake_ticks", 40))
        _check_ai(boss.get("ai"), attacks, rep)
        _check_partner(data, boss.get("partner"), attacks, rep)
        guard = boss.get("guard")
        if guard and guard.get("riposte", "riposte") not in attacks:
            rep.err("model.boss.guard", f"riposte {guard.get('riposte', 'riposte')!r} não existe em model.attacks")

    # --- enterrar-se e fechar-se na carapaça (MobBurrow, MobGuard)
    if "burrow" in data:
        dormant = model.get("dormant")
        if not dormant:
            rep.err("burrow", "precisa de model.dormant (o despertar e a pose enterrada são os dele)")
        for i, h in enumerate(data["burrow"].get("wake_hits", [])):
            if dormant and h.get("tick", 0) >= dormant.get("wake_ticks", 40):
                rep.err(f"burrow.wake_hits[{i}]", "tick depois do fim do despertar (wake_ticks): nunca sai")
    follow = data.get("guard", {}).get("follow_up")
    if follow and follow not in attacks:
        rep.err("guard.follow_up", f"golpe {follow!r} não existe em model.attacks")

    # --- animações citadas
    anims = _animations(model.get("geo", ""), anim_path) if model.get("geo") else None
    if anims is not None:
        wanted = set(attacks)
        for p, k, v in _walk(model):
            if k in ("anim", "transition_anim", "wake_anim", "rest_anim", "idle_anim", "strafe_left", "strafe_right",
                     "backstep_anim", "broken_anim", "hop_anim", "loop_anim") and isinstance(v, str):
                wanted.add(v)
        for g in model.get("gaits", []):
            wanted.add(g.get("anim", ""))
        if "burrow" in data:
            wanted.add(data["burrow"].get("surface_anim", "surface"))
        wanted |= {data.get("guard", {}).get(k, "") for k in ("anim", "hit_anim")}
        for name in sorted(w for w in wanted if w and w not in anims):
            rep.err("model", f"animação {name!r} não existe em {model['geo'].split(':')[-1]}.animation.json")

    # --- sons e efeitos V2
    sounds = set(json.loads((ASSETS / "sounds.json").read_text(encoding="utf-8")))
    fx = {p.stem for p in (ASSETS / "fx").glob("*.json")}
    n_phases = 1 + len((boss or {}).get("phases", []))
    vanilla_sounds, vanilla_particles = set(), set()
    for p, k, v in _walk(data):
        if not isinstance(v, str):
            continue
        if k in ("sound", "finale") or p.endswith("tracks") or re.search(r"tracks\[\d+\]$", p):
            if v.startswith("oldstories:") and v.split(":", 1)[1] not in sounds:
                rep.err(p, f"som {v} não está no sounds.json")
            elif not v.startswith("oldstories:"):
                vanilla_sounds.add(v)
        if k in ("land_fx", "burst_fx", "fx", "end_fx", "blast_fx", "marker_fx", "launch_fx", "air_fx", "hit_fx", "stun_fx", "parry_fx") \
                or (k == "id" and "fx" in p):
            # sem namespace = do mod; "{phase}" vira o número de cada fase do chefe (a cor por fase, R5)
            if ":" in v and not v.startswith("oldstories:"):
                continue
            name = v.split(":", 1)[-1]
            for n in sorted({name.replace("{phase}", str(i)) for i in range(1, n_phases + 1)}):
                if n not in fx:
                    rep.err(p, f"efeito V2 {n} não existe em assets/oldstories/fx")
        if k == "type" and v.startswith("minecraft:") and ("particle" in p or "particles" in p):
            vanilla_particles.add(v)
    for p, k, v in _walk(data):
        if k == "particle" and isinstance(v, str) and v.startswith("minecraft:"):
            vanilla_particles.add(v)
    if boss and vanilla_sounds:
        rep.warn("chefe", f"{len(vanilla_sounds)} sons do vanilla (regra 2 da reforma): " + ", ".join(sorted(vanilla_sounds)))
    if boss and vanilla_particles:
        rep.warn("chefe", f"{len(vanilla_particles)} partículas do vanilla: " + ", ".join(sorted(vanilla_particles)))
    return rep


def check_file(path: Path) -> Report:
    rep = Report()
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as e:
        rep.err(str(path), f"JSON quebrado: {e}")
        return rep
    return check(data, rep)


def resolve(arg: str) -> Path:
    p = Path(arg)
    if p.suffix == ".json" and p.exists():
        return p
    return DATA / "mob" / f"{arg.split(':')[-1]}.json"


def print_report(name: str, rep: Report) -> None:
    for e in rep.errors:
        print(f"  ERRO  {e}")
    for w in rep.warnings:
        print(f"  aviso {w}")
    status = "RECUSADO pelo jogo" if rep.fatal else "não instala (golpe ou recurso quebrado)" if rep.errors else "ok"
    print(f"{name}: {len(rep.errors)} erro(s), {len(rep.warnings)} aviso(s) -> {status}")


def main(args: list[str]) -> int:
    if not args:
        args = [p.stem for p in sorted((DATA / "mob").glob("*.json"))]
    bad = 0
    schema = JavaSchema()
    for a in args:
        path = resolve(a)
        if not path.exists():
            print(f"{a}: arquivo não encontrado ({path})")
            bad += 1
            continue
        rep = Report()
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
            check(data, rep, schema)
        except json.JSONDecodeError as e:
            rep.err(str(path), f"JSON quebrado: {e}")
        print_report(path.stem, rep)
        if not rep.fatal and path.parent == DATA / "mob":
            _avisos_da_conta(path.stem)
        bad += bool(rep.errors)
    return 1 if bad else 0


def _avisos_da_conta(mob: str) -> None:
    """Os avisos da conta do laboratório de combate (docs/LAB_COMBATE.md, F1). Só aviso: nunca muda o resultado do
    check, e um erro da conta não derruba o check."""
    try:
        from .lab import conta
        for a in conta.contar(mob).avisos:
            print(f"  aviso lab {a.checagem} {a.texto}")
    except Exception as e:      # a conta é ajuda, não portão
        print(f"  (lab: a conta falhou neste mob: {e!r})")


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
