"""osw diff: o que muda no save se exportar agora (sem escrever nada).

Compara o pacote que seria exportado com o que está em <save>/oldstories/worldgen/: regiões com hash
diferente, itens adicionados/removidos/alterados por tipo (pelo id) e arquivos wg_ do mod.
"""

from __future__ import annotations

import json
from pathlib import Path

KINDS = ("lakes", "rivers", "roads", "pieces", "pads", "chambers", "tunnels", "npcs")


def _items(vectors: dict[str, bytes]) -> dict[str, dict[str, str]]:
    """tipo -> id -> JSON (o primeiro recorte que aparecer; o recorte é igual para o mesmo item)."""
    out = {k: {} for k in KINDS}
    full = {k: {} for k in KINDS}
    for rel, blob in vectors.items():
        v = json.loads(blob)
        for k in KINDS:
            for item in v.get(k, []):
                iid = item.get("id") or f"{item.get('npc')}@{item.get('pos')}"
                text = json.dumps(item, sort_keys=True)
                full[k].setdefault(iid, set()).add(text)
    for k in KINDS:
        for iid, texts in full[k].items():
            out[k][iid] = "|".join(sorted(texts))
    return out


def diff(world, save_dir: Path) -> list[str]:
    from .package import files
    pkg = save_dir / "oldstories" / "worldgen"
    new = files(world)
    lines = []
    if not (pkg / "manifest.json").exists():
        n = len(json.loads(new["manifest.json"])["regions"])
        return [f"o save não tem pacote: o export escreve tudo ({n} regiões)"]
    old_regions = json.loads((pkg / "manifest.json").read_text(encoding="utf-8")).get("regions", {})
    new_regions = json.loads(new["manifest.json"])["regions"]
    changed = sorted(k for k in set(old_regions) | set(new_regions) if old_regions.get(k) != new_regions.get(k))
    lines.append(f"{len(changed)} região(ões) mudariam: {' '.join(changed) if changed else '-'}")

    old_vec = {f.relative_to(pkg).as_posix(): f.read_bytes() for f in (pkg / "vector").glob("*.json")} \
        if (pkg / "vector").exists() else {}
    new_vec = {k: v for k, v in new.items() if k.startswith("vector/")}
    a, b = _items(old_vec), _items(new_vec)
    for k in KINDS:
        add = sorted(set(b[k]) - set(a[k]))
        rem = sorted(set(a[k]) - set(b[k]))
        mod = sorted(i for i in set(a[k]) & set(b[k]) if a[k][i] != b[k][i])
        if add or rem or mod:
            lines.append(f"{k}: +{len(add)} -{len(rem)} ~{len(mod)}")
            for tag, ids in (("+", add), ("-", rem), ("~", mod)):
                for i in ids[:12]:
                    lines.append(f"  {tag} {i}")
                if len(ids) > 12:
                    lines.append(f"  {tag} ... e mais {len(ids) - 12}")
    for name, folder, data in (("regiões do mod", "regions", world.mod_regions),
                               ("zonas de spawn", "spawn_zones", world.mod_zones)):
        d = save_dir / "oldstories" / folder
        old = {f.stem: f.read_text(encoding="utf-8") for f in d.glob("wg_*.json")} if d.exists() else {}
        new_ids = set(data)
        add = sorted(new_ids - set(old))
        rem = sorted(set(old) - new_ids)
        if add or rem:
            lines.append(f"{name}: +{len(add)} -{len(rem)}")
    for key in ("world.json", "biomes.json", "surface.json"):
        f = pkg / key
        if not f.exists() or f.read_bytes() != new[key]:
            lines.append(f"{key} muda (todas as regiões dependem dele)")
    return lines
