"""O kit de construção do E2 e o ciclo de uma obra: construir -> acabar -> template .nbt -> folha do olho.

Uma construção importante é um arquivo `vitrines/<v>/construcoes/<id>.py` com `construir() -> Obra`.
"""

from __future__ import annotations

import importlib.util
from pathlib import Path

from osw.build.template import Template

from .kit import Obra, S, papeis_no_lugar
from .modulos import acabar

DATA_VERSION = 3955                                               # Minecraft 1.21.1


def carregar_modulo(arquivo: Path):
    spec = importlib.util.spec_from_file_location(f"construcao_{arquivo.stem}", arquivo)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


# o arquivo da construção que está rodando (a obra de lote acha o yaml dela por aqui: obra/lugar.no_lugar)
ARQUIVO: Path | None = None


def construir(arquivo: Path, paleta: str | None = None) -> tuple[Obra, dict]:
    """Roda o arquivo da construção e devolve (obra, blocos acabados sem ar). paleta: uma das `PALETAS` do arquivo (padrão: a `PALETA` dele)."""
    global ARQUIVO
    mod = carregar_modulo(arquivo)
    if paleta:
        if paleta not in getattr(mod, "PALETAS", {}):
            raise ValueError(f"{arquivo.stem} não tem a paleta '{paleta}' (há: {', '.join(getattr(mod, 'PALETAS', {})) or 'nenhuma'})")
        mod.PALETA = paleta
    antes, ARQUIVO = ARQUIVO, Path(arquivo)
    try:
        obra = mod.construir()
    finally:
        ARQUIVO = antes
    blocos = acabar(obra)
    return obra, blocos


def template(obra: Obra) -> Template:
    """O template do jogo leva o ar explícito também: ele limpa o terreno onde há cômodo."""
    t = Template()
    for p, s in obra.b.items():
        t.blocks[p] = s
    return t


def maquete(obra: Obra, folga: int = 3) -> Template:
    """O template de teste no jogo: a obra com o terreno de teste em volta (a maquete que o olho mostra). Tudo
    acima do chão, até `folga` blocos acima do topo da obra, vai como ar explícito, para o /place limpar o que
    houver no lugar (grama alta, árvore, morro). Sem terreno de teste, sai uma laje de grama sob a obra."""
    ar = S("air")
    b = dict(obra.b)
    terreno = dict(obra.terreno)
    if not terreno:                                   # bancada plana: laje de grama de 3 de fundo com margem
        xs = [p[0] for p in b]; zs = [p[2] for p in b]
        for x in range(min(xs) - 4, max(xs) + 5):
            for z in range(min(zs) - 4, max(zs) + 5):
                if (x, z) not in obra.chao:
                    obra.chao[(x, z)] = -1
                g = obra.chao[(x, z)]
                terreno[(x, g, z)] = S("grass_block", snowy=False)
                for y in range(g - 1, g - 4, -1):
                    terreno[(x, y, z)] = S("dirt")
    for p, s in terreno.items():
        b.setdefault(p, s)
    topo = max(p[1] for p, s in b.items() if s.name != "minecraft:air") + folga
    colunas = {(x, z) for x, _, z in terreno}
    for x, z in colunas:
        g = obra.chao.get((x, z), -1)
        for y in range(g + 1, topo + 1):
            b.setdefault((x, y, z), ar)
    t = Template()
    t.blocks.update(b)
    return t


def salvar_nbt(obra: Obra, destino: Path) -> Path:
    destino.parent.mkdir(parents=True, exist_ok=True)
    destino.write_bytes(template(obra).to_nbt(DATA_VERSION))
    return destino


__all__ = ["Obra", "construir", "salvar_nbt", "template", "papeis_no_lugar", "maquete", "DATA_VERSION"]
