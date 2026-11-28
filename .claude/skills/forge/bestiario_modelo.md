# Modelo de entrada do bestiário

Acrescente ao fim de `docs/BESTIARIO.md` (e uma linha na tabela de índice do topo):

```markdown
## <Nome> (`<id>`)

![<Nome>](../art/forge/out/<id>/01_contact.png)

| Papel | Nível | Região | Natureza | Status |
|---|---|---|---|---|
| comum/elite/boss | N | região, bioma | natureza | ficha / forma / instalado / testado no jogo |

**Conceito.** Uma ou duas frases.

**Em combate.** Golpes e como cada um é telegrafado; habilidades; fraquezas ou dicas para o jogador.

**Drops.** Itens e chances em uma linha.

**Lore.** (opcional — omita a seção se o mob for "só um monstro")

Arquivos: ficha `art/forge/fichas/<id>.md`, script `art/forge/mobs/<id>.py`.
```

Status "testado no jogo" só depois que o usuário confirmar.
