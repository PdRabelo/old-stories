#!/usr/bin/env python3
"""Gerador de sprites do Old Stories.

Cada sprite é um arquivo de texto em art/sprites/**/*.sprite: um cabeçalho com
nome, descrição e destino, e um grid em que cada caractere é uma chave da
paleta (art/palette.json). O script valida tudo, gera os PNGs e uma página de
revisão. Só o que estiver marcado como aprovado vai para o mod, e só com o
comando install.

Uso (a partir da raiz do projeto):
    python art/tools/sprites.py check              valida, não grava nada
    python art/tools/sprites.py build              PNGs + review.html em art/export/sprites/
    python art/tools/sprites.py install            copia os aprovados para assets/oldstories/textures/
    python art/tools/sprites.py install --force    também sobrescreve arquivos feitos à mão
    python art/tools/sprites.py new nome [--dir gui] [--size 16x16]

Formato do arquivo .sprite:
    # comentário
    name: Cristal do Véu
    desc: Minado nas montanhas e contrabandeado no Arquipélago.
    tags: mineração, contrabando
    status: concept            (concept | approved)
    out: item/veil_crystal.png (relativo a assets/oldstories/textures/)
    map: 1=l 2=m               (opcional: troca caracteres por chaves da paleta)
    mcmeta: nine_slice 4       (opcional: sprite de GUI esticável, borda em pixels)
    ---
    ................
    ...grid...

Um recolor não tem grid: usa "base: <id do sprite>" e um "map" próprio.
O id de um sprite é o nome do arquivo sem extensão.

Só usa a biblioteca padrão do Python.
"""
from __future__ import annotations

import argparse
import base64
import hashlib
import html
import json
import re
import struct
import sys
import zlib
from dataclasses import dataclass, field
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
ART = ROOT / "art"
PALETTE_FILE = ART / "palette.json"
SPRITES_DIR = ART / "sprites"
EXPORT_DIR = ART / "export" / "sprites"
ASSETS_TEXTURES = ROOT / "src" / "main" / "resources" / "assets" / "oldstories" / "textures"
INSTALLED_FILE = SPRITES_DIR / "installed.json"

STATUSES = ("concept", "approved")
FIELDS = {"name", "desc", "tags", "status", "out", "base", "map", "size", "mcmeta"}
REVIEW_SCALE = 6


# ---------------------------------------------------------------- paleta

@dataclass
class Palette:
    transparent: str
    colors: dict[str, tuple[int, int, int]]
    names: dict[str, str]
    ramps: list[dict]


def load_palette() -> Palette:
    data = json.loads(PALETTE_FILE.read_text(encoding="utf-8"))
    colors, names = {}, {}
    for ramp in data["ramps"]:
        for c in ramp["colors"]:
            key, hexv = c["key"], c["hex"].lstrip("#")
            if len(key) != 1 or key in colors:
                raise SystemExit(f"palette.json: chave inválida ou repetida: {key!r}")
            colors[key] = (int(hexv[0:2], 16), int(hexv[2:4], 16), int(hexv[4:6], 16))
            names[key] = c["name"]
    transparent = data.get("transparent", ".")
    if transparent in colors:
        raise SystemExit("palette.json: o caractere transparente não pode ser uma cor")
    return Palette(transparent, colors, names, data["ramps"])


# ---------------------------------------------------------------- sprites

@dataclass
class Sprite:
    path: Path
    id: str
    fields: dict[str, str] = field(default_factory=dict)
    field_lines: dict[str, int] = field(default_factory=dict)
    grid: list[str] = field(default_factory=list)
    grid_line: int = 0
    mapping: dict[str, str] = field(default_factory=dict)
    width: int = 0
    height: int = 0

    @property
    def rel(self) -> str:
        return self.path.relative_to(ROOT).as_posix()

    def get(self, key: str, default: str = "") -> str:
        return self.fields.get(key, default)

    @property
    def name(self) -> str:
        return self.get("name", self.id)

    @property
    def status(self) -> str:
        return self.get("status")

    @property
    def out(self) -> str:
        return self.get("out")

    @property
    def tags(self) -> list[str]:
        return [t.strip() for t in self.get("tags").split(",") if t.strip()]

    def where(self, key: str | None = None) -> str:
        line = self.field_lines.get(key, 1) if key else 1
        return f"{self.rel}:{line}"


def parse_sprite(path: Path, errors: list[str]) -> Sprite:
    sprite = Sprite(path=path, id=path.stem)
    lines = path.read_text(encoding="utf-8").splitlines()
    in_grid = False
    for number, raw in enumerate(lines, 1):
        line = raw.rstrip()
        if not in_grid:
            stripped = line.strip()
            if not stripped or stripped.startswith("#"):
                continue
            if stripped == "---":
                in_grid = True
                sprite.grid_line = number + 1
                continue
            if ":" not in stripped:
                errors.append(f"{sprite.rel}:{number}: esperava 'campo: valor' ou '---'")
                continue
            key, value = (part.strip() for part in stripped.split(":", 1))
            if key not in FIELDS:
                errors.append(f"{sprite.rel}:{number}: campo desconhecido '{key}'")
                continue
            if key in sprite.fields:
                errors.append(f"{sprite.rel}:{number}: campo '{key}' repetido")
            sprite.fields[key] = value
            sprite.field_lines[key] = number
        else:
            sprite.grid.append(line)
    while sprite.grid and not sprite.grid[-1].strip():
        sprite.grid.pop()
    return sprite


def parse_map(sprite: Sprite, errors: list[str]) -> dict[str, str]:
    mapping = {}
    for pair in sprite.get("map").split():
        if not re.fullmatch(r".=.", pair):
            errors.append(f"{sprite.where('map')}: par inválido '{pair}' (use origem=destino, um caractere cada)")
            continue
        mapping[pair[0]] = pair[2]
    return mapping


def load_sprites(palette: Palette, errors: list[str]) -> list[Sprite]:
    paths = sorted(SPRITES_DIR.rglob("*.sprite"))
    sprites = [parse_sprite(p, errors) for p in paths]
    by_id: dict[str, Sprite] = {}
    for s in sprites:
        if s.id in by_id:
            errors.append(f"{s.rel}: id '{s.id}' repetido (também em {by_id[s.id].rel})")
        by_id[s.id] = s

    # herança de recolor: grid e map vêm da base, o map próprio sobrescreve
    for s in sprites:
        own_map = parse_map(s, errors)
        base_id = s.get("base")
        if base_id:
            base = by_id.get(base_id)
            if base is None:
                errors.append(f"{s.where('base')}: base '{base_id}' não existe")
                continue
            if base.get("base"):
                errors.append(f"{s.where('base')}: a base '{base_id}' também é um recolor; aponte para o original")
                continue
            if s.grid:
                errors.append(f"{s.where('base')}: um recolor não deve ter grid próprio")
            s.grid, s.grid_line = base.grid, base.grid_line
            s.mapping = {**parse_map(base, []), **own_map}
            if "size" not in s.fields and "size" in base.fields:
                s.fields["size"] = base.fields["size"]
        else:
            s.mapping = own_map

    outs: dict[str, Sprite] = {}
    for s in sprites:
        validate(s, palette, errors)
        if s.out:
            if s.out in outs:
                errors.append(f"{s.where('out')}: destino '{s.out}' já usado por {outs[s.out].rel}")
            outs[s.out] = s
    return sprites


def validate(s: Sprite, palette: Palette, errors: list[str]) -> None:
    for key in ("name", "status", "out"):
        if not s.get(key):
            errors.append(f"{s.rel}: falta o campo '{key}'")
    if s.status and s.status not in STATUSES:
        errors.append(f"{s.where('status')}: status '{s.status}' inválido (use {' ou '.join(STATUSES)})")
    if s.out:
        if not s.out.endswith(".png") or s.out.startswith("/") or ".." in s.out or "\\" in s.out:
            errors.append(f"{s.where('out')}: destino inválido '{s.out}' (caminho relativo com / terminando em .png)")
        elif not re.fullmatch(r"[a-z0-9_./-]+", s.out):
            errors.append(f"{s.where('out')}: o Minecraft só aceita minúsculas, números, _ - . / no caminho")
    for src, dst in s.mapping.items():
        if dst not in palette.colors and dst != palette.transparent:
            errors.append(f"{s.where('map')}: '{src}={dst}': '{dst}' não é uma cor da paleta")
    if not s.grid:
        if not s.get("base"):
            errors.append(f"{s.rel}: sem grid (faltou a linha '---'?)")
        return

    s.height = len(s.grid)
    s.width = len(s.grid[0])
    if "size" in s.fields:
        m = re.fullmatch(r"(\d+)x(\d+)", s.get("size"))
        if not m:
            errors.append(f"{s.where('size')}: tamanho inválido (use 16x16)")
        else:
            w, h = int(m[1]), int(m[2])
            if (w, h) != (s.width, s.height):
                errors.append(f"{s.where('size')}: declarado {w}x{h}, o grid tem {s.width}x{s.height}")
    unknown: dict[str, int] = {}
    for i, row in enumerate(s.grid):
        line = s.grid_line + i
        if len(row) != s.width:
            errors.append(f"{s.rel}:{line}: linha com {len(row)} caracteres, esperava {s.width}")
        for ch in row:
            if ch in s.mapping:
                continue  # destino já validado acima
            if ch != palette.transparent and ch not in palette.colors and ch not in unknown:
                unknown[ch] = line
    for ch, line in unknown.items():
        hint = " (número sem 'map'?)" if ch.isdigit() else ""
        errors.append(f"{s.rel}:{line}: caractere '{ch}' não é cor da paleta{hint}")
    if s.get("mcmeta"):
        m = re.fullmatch(r"nine_slice\s+(\d+)", s.get("mcmeta"))
        if not m:
            errors.append(f"{s.where('mcmeta')}: use 'nine_slice <borda>'")
        elif int(m[1]) * 2 >= min(s.width, s.height):
            errors.append(f"{s.where('mcmeta')}: borda {m[1]} grande demais para {s.width}x{s.height}")


# ---------------------------------------------------------------- PNG

def pixels(s: Sprite, palette: Palette) -> list[list[tuple[int, int, int, int]]]:
    out = []
    for row in s.grid:
        line = []
        for ch in row:
            eff = s.mapping.get(ch, ch)
            if eff == palette.transparent:
                line.append((0, 0, 0, 0))
            else:
                line.append((*palette.colors[eff], 255))
        out.append(line)
    return out


def png_bytes(px: list[list[tuple[int, int, int, int]]]) -> bytes:
    h, w = len(px), len(px[0])
    raw = b"".join(b"\x00" + b"".join(struct.pack("4B", *p) for p in row) for row in px)

    def chunk(tag: bytes, data: bytes) -> bytes:
        return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)

    return (b"\x89PNG\r\n\x1a\n"
            + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 6, 0, 0, 0))
            + chunk(b"IDAT", zlib.compress(raw, 9))
            + chunk(b"IEND", b""))


def mcmeta_text(s: Sprite) -> str | None:
    m = re.fullmatch(r"nine_slice\s+(\d+)", s.get("mcmeta"))
    if not m:
        return None
    meta = {"gui": {"scaling": {"type": "nine_slice", "width": s.width, "height": s.height, "border": int(m[1])}}}
    return json.dumps(meta, indent=2) + "\n"


def used_keys(s: Sprite, palette: Palette) -> list[str]:
    keys = {s.mapping.get(ch, ch) for row in s.grid for ch in row} - {palette.transparent}
    order = list(palette.colors)
    return sorted(keys, key=order.index)


# ---------------------------------------------------------------- página de revisão

REVIEW_CSS = """
:root{--bg:#ece8f0;--card:#f8f6fa;--ink:#1a1420;--muted:#5d536b;--line:#d3cddd;--chk1:#ddd8e4;--chk2:#e9e5ee;--ok:#3f6b35;--concept:#a8691e}
@media (prefers-color-scheme: dark){:root{--bg:#17121c;--card:#211a28;--ink:#ece8f0;--muted:#a79fb5;--line:#3a2f45;--chk1:#2a2232;--chk2:#322939;--ok:#8fbf5a;--concept:#e8a64a}}
*{box-sizing:border-box}
body{margin:0;background:var(--bg);color:var(--ink);font:14px/1.5 system-ui,'Segoe UI',sans-serif;padding:24px max(16px,4vw) 48px}
h1{font-size:26px;margin:0 0 4px} h2{font-size:18px;margin:32px 0 12px}
.sub{color:var(--muted);margin:0 0 20px}
.pal{display:flex;flex-wrap:wrap;gap:3px;margin-bottom:8px}
.pal span{width:26px;height:26px;border-radius:3px;display:grid;place-items:center;font:600 11px ui-monospace,Consolas,monospace}
.grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(230px,1fr));gap:14px}
.card{background:var(--card);border:1px solid var(--line);border-radius:6px;padding:12px;display:flex;flex-direction:column;gap:8px;min-width:0}
.art{display:flex;gap:12px;align-items:flex-end}
.big{image-rendering:pixelated;background-color:var(--chk2);background-image:conic-gradient(var(--chk1) 25%,transparent 0 50%,var(--chk1) 0 75%,transparent 0);background-size:12px 12px;border-radius:3px}
.slot{width:36px;height:36px;background:#d9bf8c;border:2px solid;border-color:#5e3f2c #f7eed2 #f7eed2 #5e3f2c;display:grid;place-items:center}
.slot img{width:32px;height:32px;image-rendering:pixelated}
.name{font-weight:600;font-size:15px} .desc{color:var(--muted);font-size:13px}
.meta{font:11px ui-monospace,Consolas,monospace;color:var(--muted);overflow-wrap:anywhere}
.tags{display:flex;flex-wrap:wrap;gap:5px}
.tag{font:10.5px ui-monospace,Consolas,monospace;border:1px solid var(--line);border-radius:99px;padding:1px 7px;color:var(--muted)}
.st-approved{color:var(--ok);border-color:var(--ok)} .st-concept{color:var(--concept);border-color:var(--concept)}
.used{display:flex;gap:2px} .used i{width:12px;height:12px;border-radius:2px;display:block}
details summary{cursor:pointer;font:11px ui-monospace,Consolas,monospace;color:var(--muted)}
pre{margin:6px 0 0;font:11px/1.15 ui-monospace,Consolas,monospace;letter-spacing:.12em;overflow-x:auto}
"""


def review_html(sprites: list[Sprite], palette: Palette, images: dict[str, bytes]) -> str:
    def esc(text: str) -> str:
        return html.escape(text, quote=True)

    def hexof(k: str) -> str:
        return "#%02x%02x%02x" % palette.colors[k]

    def card(s: Sprite) -> str:
        data = base64.b64encode(images[s.id]).decode()
        src = f"data:image/png;base64,{data}"
        tags = "".join(f'<span class="tag">{esc(t)}</span>' for t in s.tags)
        status = f'<span class="tag st-{esc(s.status)}">{"aprovado" if s.status == "approved" else "conceito"}</span>'
        recolor = f'<span class="tag">recolor de {esc(s.get("base"))}</span>' if s.get("base") else ""
        used = "".join(f'<i title="{esc(k)} · {esc(palette.names[k])}" style="background:{hexof(k)}"></i>'
                       for k in used_keys(s, palette))
        grid = esc("\n".join(s.grid))
        if s.mapping:
            grid += "\n\nmap: " + esc(" ".join(f"{a}={b}" for a, b in s.mapping.items()))
        mcmeta = f" · nine-slice {esc(s.get('mcmeta').split()[-1])}px" if s.get("mcmeta") else ""
        return f"""<article class="card">
  <div class="art"><img class="big" src="{src}" width="{s.width * REVIEW_SCALE}" height="{s.height * REVIEW_SCALE}" alt="{esc(s.name)}">
  {'<div class="slot"><img src="' + src + '" alt=""></div>' if s.width == 16 and s.height == 16 else ''}</div>
  <div class="name">{esc(s.name)}</div>
  {f'<div class="desc">{esc(s.get("desc"))}</div>' if s.get("desc") else ''}
  <div class="tags">{status}{recolor}{tags}</div>
  <div class="used">{used}</div>
  <div class="meta">{esc(s.out)} · {s.width}x{s.height}{mcmeta}<br>{esc(s.rel)}</div>
  <details><summary>grid</summary><pre>{grid}</pre></details>
</article>"""

    pal = "".join(
        f'<span title="{esc(k)} · {esc(palette.names[k])}" style="background:{hexof(k)};color:{"#1a1420" if sum(palette.colors[k]) > 380 else "#fffaf0"}">{esc(k)}</span>'
        for k in palette.colors)
    approved = [s for s in sprites if s.status == "approved"]
    concept = [s for s in sprites if s.status != "approved"]
    sections = ""
    for title, group in (("Aprovados (vão para o mod com install)", approved), ("Conceito", concept)):
        if group:
            sections += f"<h2>{title} · {len(group)}</h2><div class=\"grid\">{''.join(card(s) for s in group)}</div>"
    return f"""<!doctype html><html lang="pt-BR"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>Revisão de sprites</title>
<style>{REVIEW_CSS}</style></head><body>
<h1>Revisão de sprites</h1>
<p class="sub">{len(sprites)} sprites · {len(approved)} aprovados · paleta de {len(palette.colors)} cores. Gerado por art/tools/sprites.py.</p>
<div class="pal">{pal}</div>
{sections}
</body></html>
"""


# ---------------------------------------------------------------- comandos

def collect() -> tuple[Palette, list[Sprite]]:
    palette = load_palette()
    errors: list[str] = []
    sprites = load_sprites(palette, errors)
    if errors:
        print(f"{len(errors)} problema(s):")
        for e in errors:
            print("  " + e)
        raise SystemExit(1)
    return palette, sprites


def cmd_check(_args) -> None:
    _, sprites = collect()
    approved = sum(s.status == "approved" for s in sprites)
    print(f"OK: {len(sprites)} sprites válidos ({approved} aprovados).")


def cmd_build(_args) -> None:
    palette, sprites = collect()
    images = {}
    for s in sprites:
        data = png_bytes(pixels(s, palette))
        images[s.id] = data
        target = EXPORT_DIR / s.out
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(data)
        meta = mcmeta_text(s)
        if meta:
            target.with_name(target.name + ".mcmeta").write_text(meta, encoding="utf-8")
    review = EXPORT_DIR / "review.html"
    review.write_text(review_html(sprites, palette, images), encoding="utf-8")
    print(f"Gerados {len(sprites)} PNGs em {EXPORT_DIR.relative_to(ROOT).as_posix()}/")
    print(f"Revisão: {review.relative_to(ROOT).as_posix()}")


def sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def cmd_install(args) -> None:
    palette, sprites = collect()
    installed = json.loads(INSTALLED_FILE.read_text(encoding="utf-8")) if INSTALLED_FILE.exists() else {}
    approved = [s for s in sprites if s.status == "approved"]
    if not approved:
        print("Nenhum sprite aprovado. Mude 'status: concept' para 'status: approved' no que quiser levar ao mod.")
        return
    written, skipped = 0, 0
    for s in approved:
        data = png_bytes(pixels(s, palette))
        target = ASSETS_TEXTURES / s.out
        rel = target.relative_to(ROOT).as_posix()
        if target.exists():
            current = sha(target.read_bytes())
            if current == sha(data):
                installed[s.out] = current
                continue
            ours = installed.get(s.out) == current
            if not ours and not args.force:
                why = "não foi gerado por este script" if s.out not in installed else "foi editado à mão depois da última instalação"
                print(f"  pulado  {rel}: o arquivo {why} (use --force para sobrescrever)")
                skipped += 1
                continue
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(data)
        meta = mcmeta_text(s)
        if meta:
            target.with_name(target.name + ".mcmeta").write_text(meta, encoding="utf-8")
        installed[s.out] = sha(data)
        print(f"  gravado {rel}")
        written += 1
    INSTALLED_FILE.write_text(json.dumps(dict(sorted(installed.items())), indent=2) + "\n", encoding="utf-8")
    print(f"{written} gravado(s), {skipped} pulado(s).")


def cmd_new(args) -> None:
    m = re.fullmatch(r"(\d+)x(\d+)", args.size)
    if not m:
        raise SystemExit("--size inválido (use 16x16)")
    w, h = int(m[1]), int(m[2])
    if not re.fullmatch(r"[a-z0-9_]+", args.id):
        raise SystemExit("o id só pode ter minúsculas, números e _")
    folder = SPRITES_DIR / args.dir
    path = folder / f"{args.id}.sprite"
    if path.exists():
        raise SystemExit(f"{path.relative_to(ROOT).as_posix()} já existe")
    kind = "gui" if args.dir == "gui" else "item"
    folder.mkdir(parents=True, exist_ok=True)
    grid = "\n".join("." * w for _ in range(h))
    path.write_text(f"name: {args.id}\ndesc: \ntags: \nstatus: concept\nout: {kind}/{args.id}.png\n---\n{grid}\n", encoding="utf-8")
    print(f"Criado {path.relative_to(ROOT).as_posix()}")


def main() -> None:
    try:
        sys.stdout.reconfigure(errors="replace")
    except AttributeError:
        pass
    parser = argparse.ArgumentParser(description="Gerador de sprites do Old Stories")
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("check", help="valida os sprites").set_defaults(fn=cmd_check)
    sub.add_parser("build", help="gera PNGs e review.html em art/export/sprites/").set_defaults(fn=cmd_build)
    p_install = sub.add_parser("install", help="copia os aprovados para assets/oldstories/textures/")
    p_install.add_argument("--force", action="store_true", help="sobrescreve arquivos que não vieram do script")
    p_install.set_defaults(fn=cmd_install)
    p_new = sub.add_parser("new", help="cria um .sprite vazio")
    p_new.add_argument("id")
    p_new.add_argument("--dir", default="items")
    p_new.add_argument("--size", default="16x16")
    p_new.set_defaults(fn=cmd_new)
    args = parser.parse_args()
    args.fn(args)


if __name__ == "__main__":
    main()
