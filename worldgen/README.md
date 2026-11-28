# worldgen: ferramenta de mundo do Old Stories

Desenha o mundo e exporta os dados que o mod lê. Não faz parte do jar do mod.
Arquitetura e formato do pacote: [docs/WORLDGEN.md](../docs/WORLDGEN.md). Plano: [docs/worldbuilding-brainstorm.md](../docs/worldbuilding-brainstorm.md).

## Instalar

Python 3.12+ com `numpy`, `pillow`, `pyyaml` (e `pytest` para os testes):

```powershell
pip install numpy pillow pyyaml pytest
```

## Comandos (rodar dentro de `worldgen/`)

| Comando | O que faz |
|---|---|
| `python -m osw validate` | Checa o design. Falha com frase dizendo o que e onde. |
| `python -m osw preview world` | Gera `out/preview/world.png` (vista de cima). |
| `python -m osw datapack` | Reescreve `src/worldgen/resources` (biomas, preset, ruído). **Depois recompile o mod.** |
| `python -m osw export --world <save>` | Escreve o pacote em `<save>/oldstories/worldgen/` e as regiões `wg_*` do mod. Lista as regiões que mudaram. |
| `python -m osw regen --world <save>` | Com o servidor **desligado**, apaga as regiões que mudaram. O jogo gera de novo. `--all` apaga todas. |
| `python -m pytest` | Testes. |

## Onde fica cada coisa

- `design/`: a fonte da verdade, em YAML. É o que se edita.
- `osw/`: o código.
- `out/`: saídas locais (fora do git).
- `src/worldgen/resources/` (na raiz do repositório): JSONs gerados para o mod. Não editar à mão.
