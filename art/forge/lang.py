"""Textos de jogo: junta chaves novas nos arquivos de idioma sem mexer no que já existe.

pt-br primeiro (regra do projeto); en_us recebe a mesma chave com o texto em inglês, ou o próprio
texto em pt-br se o arquivo do conteúdo não tiver tradução.
"""
from __future__ import annotations

import json
from pathlib import Path

ASSETS = Path(__file__).resolve().parents[2] / "src" / "main" / "resources" / "assets" / "oldstories"
LANGS = {"pt_br": ASSETS / "lang" / "pt_br.json", "en_us": ASSETS / "lang" / "en_us.json"}


def merge(entries: dict[str, dict[str, str]]):
    """`entries`: {"pt_br": {chave: texto}, "en_us": {...}}. Devolve a lista de chaves novas."""
    added = []
    for lang, path in LANGS.items():
        new = entries.get(lang, {})
        if not new or not path.exists():
            continue
        current = json.loads(path.read_text(encoding="utf-8"))
        changed = False
        for key, text in new.items():
            if current.get(key) != text:
                if key not in current:
                    added.append(f"{lang}:{key}")
                current[key] = text
                changed = True
        if changed:
            path.write_text(json.dumps(current, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return added
