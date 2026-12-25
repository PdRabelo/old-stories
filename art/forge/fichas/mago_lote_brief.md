# Regras comuns de produção: lote do Mago (C:\dev\old-stories)

A ficha é `art/forge/fichas/mago_lote.md`, **aprovada pelo usuário**: não mude conceito, tempo nem número. Se algo for impossível,
faça o mais próximo e diga no relatório. Trabalhe até o fim, sem subagentes e sem perguntar ao usuário.

## Quem mexe em quê (cinco agentes deste lote e outra sessão, do Guerreiro, ao mesmo tempo na mesma pasta)
- Escreva só os arquivos seus. **Proibido:** git que altere algo (add, commit, stash, checkout, restore), Gradle, abrir janela no
  computador do usuário, instalar no mod (`install`), mexer em `class/` ou `skill_tree/`, tocar em arquivo do Guerreiro.
- Projétil, Explosão, Bola de Fogo e Lâmina de Vento estão aprovadas: importe delas, não as altere.
- Arquivo comum (`fx/v2/*`, `sound/__init__.py`, `sound/recipes.py`, `melee/cena.py`): só acréscimo pequeno com Edit, relendo o trecho
  antes. Nunca reescreva o arquivo, nunca por script de substituição, nunca mude o comportamento de quem já usa.
- Java, `qa.py`, `ranks.py` e os `skill()` das skills são do agente **java**. Os visuais não escrevem `skill()`: deixam no `CONST`
  todos os ticks e números, com listas por rank. Em `arcane_barrier`, `stone_lance` e `tremor`, deixe o `skill()` atual funcionando.
- O limite de uso da conta pode cair a qualquer hora: feche uma skill por vez e, ao fechar, grave
  `art/forge/out/melee/<id>/relatorio.md`. Não releia o que já leu; junte imagens numa folha só.

## Para os agentes visuais
Leia antes: `.claude/skills/forge-skill/licoes.md` (inteiro), `art/forge/sound/README.md` (as reprovações do usuário), `art/forge/fx/README.md`
da seção "Motor V2" em diante, o `SCHEMA` em `art/forge/fx/v2/api.py`, e os módulos aprovados da mesma família em `art/forge/fx/skills/`.

**Entrega por skill `<id>`:**
1. `art/forge/fx/skills/<id>.py`: `CONST`, `fx()`, `textures()`/`world_textures()`, `sounds()`, `PREVIEW`; `status_fx()` se deixa estado. Efeitos
   com nome `<id>_<parte>`. O que cresce por rank e não acompanha o raio pede um efeito por tamanho (`_r1`.. ou `_wide`).
2. `art/forge/melee/skills/<id>.py`: a prévia, com `melee/mago.py` (leia o docstring dele e o de `cena.py`). Roda de `art/` com
   `python -m forge.melee.skills.<id>`. O corpo do Mago fica parado com o cajado: é assim no jogo.
3. Vídeos com som em `art/forge/out/melee/<id>/`: **uso** (a skill inteira contra mobs, rank 1), **rank5** (com os marcos), **primeira**
   (primeira pessoa: `melee/skills/_jogador.py`) e **noite** (campo `noite` da `Cena`). Mais o que a skill pedir. E a página
   `index.html` por `cena.pagina(id, título, intro, (), modulo, extras=[(título, arquivo, legenda), ...])`, com a câmera lenta do uso.
4. Sons: receita própria num arquivo novo `art/forge/sound/<nome>.py`, registrada em `sound/__init__.py` com uma linha.

**Barra de qualidade.** O usuário é exigente e reprova o genérico e o discreto demais ("nada impressionante"), e também o exagero
que tapa o personagem. Aprovou: a Bola de Fogo, a Lâmina de Vento e o selo da Explosão. Antes de fechar cada skill:
- `python -m forge.fx.v2 build <id>`, leia o `qa.txt`, renderize e **abra as folhas PNG com Read e olhe**. Procure: efeito fora da área
  vermelha, efeito que não nasce onde devia, mob andando fora do tempo, silhueta que não se lê, corpo do Mago tapado, forma
  que parece papel recortado ou bandeira. Conte com pelo menos duas voltas por skill.
- Crítica em 3 linhas: a área se lê? o momento-assinatura aparece? o que está mais genérico? E conserte o terceiro item.
- Poucas camadas fortes valem mais que muitas fracas. A forma se mostra antes, durante e depois.
- Cores: arcano = branco e violeta pálido, sem azul; terra = cor do chão, nada brilha; água = funda e esverdeada, translúcida; ar =
  quase branco com poeira do chão; fogo = labareda aditiva em focos (`fireball.py`), sem línguas 2D.
- Primeira pessoa: nada nasce entre a câmera e a mira. Malha translúcida em volta do corpo tem alfa baixo.
- Som: meça ataque, queda, crista e centro, e ouça o README. Nada de estalo de fritura, tinido agudo, tom que desliza, seno
  puro, "plim", som abafado e genérico. O que dura no corpo é quase inaudível.
- Menos de 400 partículas vivas por efeito. No máximo 2 processos de prévia por vez: a máquina é dividida.

**Relatório** (`relatorio.md` e a sua mensagem final, curta): por skill, a tabela dos efeitos (nome, tick em que toca, preso a quem,
laço, raio de projeto, como muda por rank), o que o Java precisa passar, sons, avisos do QA e por que aceitar, a crítica de 3
linhas, o que ficou abaixo da ficha e lições para outras skills. Não escreva em `licoes.md`: o coordenador junta.
