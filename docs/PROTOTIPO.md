# Protótipo 1: escopo

> Primeiro protótipo jogável. Objetivo: **provar os sistemas base** (classe, combate, mobs, NPCs, diálogo, quests, comércio) num espaço pequeno, sem lore.
> Referência geral de design: [GDD.md](GDD.md).

---

## Objetivo

Um jogador (ou alguns amigos num servidor) entra numa vila pequena, conversa com NPCs, pega quests, caça monstros nos arredores, ganha XP, drops e moedas, compra e vende com mercadores e evolui de **Mago** para **Elementalista**.

Se isso estiver divertido e estável em multiplayer, a base está validada.

---

## Dentro do escopo

### 1. Personagem
- **Nível e XP** próprios (substituem a XP vanilla).
- **Vida e mana** próprias, com regeneração.
- **Atributos:** os seis existem no sistema (FOR, AGI, INT, VIT, DES, SOR), mas no protótipo só **INT** (dano mágico e mana), **VIT** (vida) e **AGI** (velocidade de cast e stamina) têm efeito. Pontos distribuídos a cada nível.
- **Stamina** para esquiva.
- **HUD:** vida, mana, stamina, XP e barra de skills.
- **Sem fome** e sem crafting vanilla.

### 2. Classe: Mago → Elementalista
**Mago (base)**
- 3 skills: um projétil básico (sem custo ou com custo baixo), um projétil forte com **tempo de cast interrompível** e uma skill defensiva (escudo ou teleporte curto).
- Mana, cooldowns e cast interrompido quando o mago leva dano forte.

**Elementalista (evolução)**
- Liberada num nível definido, por uma **quest de evolução** com o treinador da vila.
- 2 elementos: **água** e **terra**.
- 1 combo: **água + terra = lamaçal** (área de lentidão forte).
- 1 skill de terra com **block displays** (tremor que levanta blocos, sem alterar o mundo).

### 3. Combate
- **Modo de combate** numa tecla: as teclas 1 a 9 viram skills.
- **Esquiva** (rolar ou dash) com stamina.
- Dano e defesa calculados pelo nosso sistema, não pelo vanilla.
- **Números de dano** flutuantes.
- Pelo menos um mob com **ataque telegrafado** (marca no chão antes de bater).

### 4. Monstros
- **3 tipos de mob** com papéis diferentes:
  - Corpo a corpo (avança e bate).
  - À distância (mantém distância e atira).
  - **Elite** (mais vida, ataque telegrafado em área).
- **Atributos definidos em dados:** vida, dano, defesa, velocidade, XP e tabela de drops.
- **Zonas de spawn** definidas em dados: área, tipos de mob, quantidade máxima e tempo de respawn.
- Modelos simples no começo (vanilla ou reskins). Modelos próprios com GeckoLib quando houver arte.

### 5. Drops e economia
- **Moeda** própria.
- **Tabelas de drop** próprias por mob (materiais e itens com chance).
- Itens de equipamento simples: cajados e roupas de mago com atributos fixos. **Sem afixos aleatórios** ainda.

### 6. Vila
- Uma vila pequena construída à mão, numa área do mapa de teste.
- **Área protegida:** ninguém quebra nem coloca blocos dentro dela (exceto GM).
- Arredores com as zonas de spawn de mobs.

### 7. NPCs
- **Mercador:** compra e vende itens (com estoque e preços definidos em dados).
- **Treinador de classe:** dá a quest de evolução e ensina skills.
- **Quest givers:** 2 ou 3 NPCs com quests.
- NPCs **fixos** (sem rotina diária ainda) e invulneráveis.

### 8. Diálogo
- Árvore de diálogo com **opções** de resposta.
- **Condições** simples: nível, classe, etapa de quest, flag.
- **Ações** simples: iniciar quest, entregar quest, dar item, dar moeda, abrir loja, ativar flag.

### 9. Quests
- Tipos de objetivo: **matar X**, **coletar X itens**, **falar com NPC**.
- Recompensas: XP, moeda e itens.
- Registro de quests ativas e concluídas por jogador.
- Pelo menos uma **cadeia** de 2 ou 3 quests e a quest de evolução.

### 10. Conteúdo em dados
Tudo o que é conteúdo fica em **arquivos JSON** no servidor, editados à mão: mobs, zonas de spawn, drops, itens, NPCs, diálogos, quests e lojas. Um comando de GM recarrega sem reiniciar.

### 11. Multiplayer
Testado desde o início com **servidor dedicado e pelo menos dois clientes**.

---

## Fora do escopo

- Lore, Ecos, instâncias, phasing.
- Diretor, estados de região, covis dinâmicos.
- Facções e reputação.
- Naturezas e afinidades.
- Outras classes e evoluções.
- Profissões, nós de recurso, estações de crafting.
- Lotes, construção, acampamentos.
- Pets, mascotes, montarias, transporte.
- Sanidade, corrupção pessoal, morte com consequência.
- Loot com afixos, sets, bosses de mundo.
- Interfaces de GM (só arquivos e comandos).
- Comércio entre jogadores.

---

## Marcos

| # | Marco | Pronto quando |
|---|---|---|
| M0 ✅ | **Setup** | O mod carrega num cliente e num servidor dedicado |
| M1 ✅ | **Personagem** | Nível, XP, vida, mana, stamina e atributos salvos por jogador e exibidos na HUD |
| M2 🧪 | **Skills do Mago** | Modo de combate, 3 skills com mana, cooldown e cast interrompível |
| M3 | **Mobs** | 3 mobs com IA, atributos em dados, zonas de spawn com respawn e drops |
| M4 | **Combate** | Esquiva, números de dano, ataque telegrafado do elite |
| M5 | **NPCs e diálogo** | NPCs fixos com árvore de diálogo, condições e ações |
| M6 | **Economia** | Moeda e loja de mercador funcionando |
| M7 | **Quests** | Matar, coletar e falar; recompensas; cadeia de quests |
| M8 | **Elementalista** | Quest de evolução, água, terra, combo lamaçal e tremor |
| M9 | **Vila** | Vila construída, área protegida, tudo integrado e testado em multiplayer |

✅ concluído · 🧪 implementado, em teste

---

## Notas de implementação

### M1: Personagem
- **Fórmulas** (provisórias, em `player/StatFormulas.java`):
  - Vida máxima = 100 + 10 × VIT + 5 × (nível − 1)
  - Mana máxima = 50 + 8 × INT + 3 × (nível − 1)
  - Stamina máxima = 100 + 2 × AGI
  - XP para o próximo nível = 100 × nível^1,5 (nível máximo 50)
  - 3 pontos de atributo por nível; todos os atributos começam em 1
- **Regeneração:** vida 2%/s após 5 s sem levar dano; mana 3%/s; stamina 25/s.
- **Vida** usa a vida do próprio Minecraft, com o máximo ajustado por um modificador de atributo.
- **Dados salvos por jogador** e mantidos após a morte. Ao renascer, vida, mana e stamina voltam cheias.
- **XP provisória:** até o M3, qualquer mob morto por um jogador dá XP igual a 2× a vida máxima dele.
- **XP e fome vanilla desligadas;** corações, armadura, fome e barra de XP vanilla escondidos.
- **Tela de personagem:** tecla **K**. Só INT, VIT e AGI aceitam pontos.
- **Comandos:** `/oldstories stats` (todos); `/oldstories xp <n>`, `/oldstories setlevel <n>`, `/oldstories reset` (GM).

### M2: Skills do Mago
- **Modo de combate:** tecla **R** liga e desliga. Ligado, as teclas 1 a 9 usam skills e a barra de skills substitui a hotbar.
- **Skills** (números provisórios, em `skill/mage/`):

| Slot | Skill | Mana | Recarga | Cast | Efeito |
|---|---|---|---|---|---|
| 1 | Projétil Arcano | 4 | — | instantâneo | 5 + 1 × INT de dano num alvo |
| 2 | Explosão Arcana | 20 | 6 s | 1,5 s | 14 + 2,5 × INT de dano em área (raio 3) |
| 3 | Barreira Arcana | 25 | 15 s | instantâneo | Escudo de 20 + 4 × INT por 8 s |

- **Recarga global** de 0,6 s entre quaisquer skills.
- **Conjuração:** reduz a velocidade de movimento pela metade. A mana só é gasta quando a skill sai.
- **Interrupção:** qualquer golpe que chegue na vida cancela a conjuração. Dano absorvido inteiro pelo escudo não interrompe, então a Barreira protege o cast. (A primeira versão exigia 5% da vida máxima num golpe, mas os mobs vanilla batem pouco demais para isso.)
- **AGI** encurta o cast: tempo × 100 / (100 + 3 × AGI).
- **Projéteis** não acertam jogadores (PvP em aberto) e não quebram blocos.
- **Ícones provisórios** com itens vanilla (ametista, carga de fogo, escudo).
