"""O sussurro invertido da sombra e o coração do Campeão Caído, da receita `campeao` (`forge/sound/receitas/campeao.py`).
A música (as três fases, as vinhetas, o fim e as seis notas do Iai) não sai mais daqui: é a trilha gravada, em
`forge/sound/trilha/` (`python -m forge.sound.trilha`).

    cd art
    python -m forge.mobs.fallen_champion_sounds            # gera e instala (OGG, sounds.json, legendas)
    python -m forge.mobs.fallen_champion_sounds --audition # só gera em art/forge/out/sound/fallen_champion/ (ouvir)

O jogo toca pelos ids `oldstories:fx.<nome>` (o Java não registra nada: o SoundSpec aceita id não registrado).
"""
import sys
from pathlib import Path

from forge import lang
from forge.sound import Sound, bank

ART = Path(__file__).resolve().parents[2]
ASSETS = ART.parent / "src/main/resources/assets/oldstories"
OUT = ART / "forge/out/sound/fallen_champion"

SOUNDS = [
    Sound("champion_whisper", "campeao", kind="whisper", variants=3, gain_db=-8.0,
          subtitle=("Sussurro ao contrário", "Reversed whisper")),
    Sound("champion_whispers", "campeao", kind="whispers", variants=2,
          subtitle=("Sussurros", "Whispers")),
    Sound("champion_heartbeat", "campeao", kind="heartbeat", variants=2, gain_db=-12.0,
          subtitle=("Coração bate", "Heartbeat")),
]


def main(audition=False):
    entries, langs, bad = {}, {}, False
    for s in SOUNDS:
        r = bank.render(s)
        for msg in r.errors:
            print(f"ERRO {s.name}: {msg}")
            bad = True
        for msg in r.warnings:
            print(f"aviso {s.name}: {msg}")
        files, entry = bank.files(r)
        base = OUT if audition else ASSETS
        for rel, x in files.items():
            bank.write_ogg(base / rel, x)
            print(f"  {rel}")
        entries[s.event] = entry
        for lg, kv in bank.lang_entries(r).items():
            langs.setdefault(lg, {}).update(kv)
    if bad:
        print("QA com erro: nada mais instalado")
        return
    if not audition:
        bank.merge_sounds_json(ASSETS / "sounds.json", entries)
        lang.merge(langs)
        print("sounds.json e legendas atualizados")


if __name__ == "__main__":
    main("--audition" in sys.argv)
