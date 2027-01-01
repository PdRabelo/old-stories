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
| M2 ✅ | **Skills do Mago** | Modo de combate, 3 skills com mana, cooldown e cast interrompível |
| M3 ✅ | **Mobs** | 3 mobs com IA, atributos em dados, zonas de spawn com respawn e drops |
| M4 ✅ | **Combate** | Esquiva, números de dano, ataque telegrafado do elite |
| M5 ✅ | **NPCs e diálogo** | NPCs fixos com árvore de diálogo, condições e ações |
| M6 ✅ | **Economia** | Moeda e loja de mercador funcionando |
| M7 ✅ | **Quests** | Matar, coletar e falar; recompensas; cadeia de quests |
| M8 ✅ | **Elementalista** | Quest de evolução, água, terra, combo lamaçal e tremor |
| M9 🧪 | **Vila** | Vila construída, área protegida, tudo integrado e testado em multiplayer |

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
- **Comandos:** `/oldstories stats` (todos); `/oldstories xp <n>`, `/oldstories setlevel <n>`, `/oldstories attribute <atributo> <valor>` (`strength`, `intelligence`...), `/oldstories reset` (GM).

### M2: Skills do Mago
- **Modo de combate:** tecla **R** liga e desliga. Ligado, as teclas 1 a 9 usam skills e a barra de skills substitui a hotbar.
- **Skills** (números provisórios; desde o M8 ficam em JSON, ver M8):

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

### M3: Mobs
- **Uma entidade só** (`oldstories:rpg_mob`). Cada mob é um arquivo JSON em `src/main/resources/data/oldstories/oldstories/mob/`. Mobs novos podem vir também de datapacks do mundo.
- **Campos do JSON:** `name`, `level`, `behavior` (`melee`, `ranged` ou `elite`), `texture`, `scale`, `main_hand`, `health`, `damage`, `defense`, `speed`, `follow_range`, `xp`, `coins_min` e `coins_max` (M6), `attack_interval_ticks` e `attack_range` (para `ranged`), `drops` (lista de `item` ou `one_of`, `chance`, `min`, `max` e, para equipamento, `least`: a pior qualidade que pode sair) e `abilities` (M4).
- **Mobs do protótipo:**

| Id | Nome | Comportamento | Vida | Dano | Defesa | XP |
|---|---|---|---|---|---|---|
| `oldstories:bandit` | Saqueador | corpo a corpo, espada | 60 | 9 | 5 | 30 |
| `oldstories:bandit_archer` | Arqueiro Saqueador | à distância, arco | 40 | 7 | 2 | 35 |
| `oldstories:bandit_captain` | Capitão Saqueador | elite, machado, 1,35× maior | 220 | 16 | 15 | 150 |

- **Defesa:** dano recebido × 100 / (100 + defesa).
- **IA:** passeia dentro da zona, persegue jogadores, chama aliados próximos quando apanha. **Agro por dano:** persegue quem causou mais dano, até `movement.chase_range` blocos (padrão 32). **Coleira:** puxado além de `leash_range` blocos da **borda da zona**, desiste, cura tudo e volta para casa. (Jogadores no modo Criativo não são alvo.)
- **Aparência provisória:** modelo humanoide com skins padrão do Minecraft. Modelos próprios depois.
- **XP:** só mobs do mod dão XP (a do JSON). A XP provisória do M1 foi removida.
- **Monstros vanilla não nascem mais sozinhos;** animais continuam.
- **Zonas de spawn:** arquivos em `<mundo>/oldstories/spawn_zones/<id>.json`, com caixa (`from`/`to`), `max_mobs`, `respawn_seconds`, `respawn_mode` (`individual`: cada mob volta no seu tempo; `synchronized`: quando o último morre, todos voltam juntos), `reset_after_seconds` (modo sincronizado: grupo deixado pela metade sem jogadores por perto se reseta), `activation_range`, `leash_range` e lista de `mobs` com `weight` (peso no sorteio) e `max` opcional (limite daquele mob na zona, ex.: 1 chefe por acampamento). Só povoam com um jogador por perto. Mob morto reaparece depois do tempo de respawn.
- **Mobs não são salvos no mundo:** as zonas os recriam quando a área carrega.
- **Comandos (GM):** `/oldstories spawn <mob>`, `/oldstories zone create <id> <raio> <mob> <máximo>`, `/oldstories zone list`, `/oldstories zone remove <id>`. **`/reload`** relê mobs e zonas.
- O ataque telegrafado do elite fica para o M4.

---

## Ideias para depois

- **Modo GM com visualização** (sugestão de teste do M3): um comando liga um modo em que o GM vê o contorno das zonas de spawn, quais mobs cada uma gera e prévias dos mobs (fantasmas parados e semitransparentes, com contagem). Encaixa na fase 2 das ferramentas de GM do GDD (seção 18).
- **Passada de visual:** arte própria para a loja e as outras telas, ícones de skills, ícone de moeda (hoje é um rascunho em pixel art), texturas e modelos de mobs e NPCs.

### Ajustes após o teste do M3
- **Modo de combate deixa as mãos vazias:** o item da mão some (primeira e terceira pessoa, também para os outros jogadores). Bloqueia usar o item da mão e quebrar blocos; interagir com portas, baús e NPCs continua liberado. No M8, a mão do Elementalista mostra o efeito do elemento.
- **Zonas sincronizadas e reset de acampamento** (campos acima).
- **Coleira pela borda da zona** e **agro por dano**.
- **Capitão** com velocidade 0,28 (antes 0,25, mais lento que os capangas).
- **Mobs não se atacam:** mobs do mod não se ferem (flechas atravessam aliados) e nunca viram alvo um do outro. No futuro, a hostilidade entre mobs vem das naturezas, como exceção (ex.: Corrompidos atacam tudo o que vive).

### M4: Combate
- **Esquiva** (tecla **Alt esquerdo**; desde 2026-12-24 só das classes com `can_dodge`, hoje o Guerreiro): impulso na direção em que você anda (para trás, se parado). Custa 30 de stamina, recarga de 0,6 s e **0,3 s de invulnerabilidade**. Esquivar cancela a conjuração em andamento. Agora a **AGI** importa de verdade: mais stamina = mais esquivas.
- **Câmera de ombro** (desde 2026-12-30): **F5** entra na terceira pessoa por cima do ombro, com mira; o lado se escolhe na configuração do mod. Ver `docs/CAMERA_OMBRO.md`.
- **Números de dano** flutuantes no mundo. Cada jogador vê só o que importa para ele: dano causado (branco), dano levado (vermelho), absorvido pelo escudo (azul, entre parênteses) e "Esquiva!".
- **Vida dos mobs na placa de nome** (`Saqueador · Nv. 2 ❤ 45/60`), sempre visível em combate ou quando ferido.
- **Habilidades de mob no JSON** (campo `abilities`). Tipos disponíveis:

| Tipo | O que faz | Campos |
|---|---|---|
| `ground_slam` | Para, marca no chão um círculo vermelho com um anel laranja que cresce até a borda e, quando chega, golpeia em área com empurrão. Escapa quem sai do círculo ou esquiva na hora. | `cooldown_seconds`, `windup_ticks`, `radius`, `damage`, `knockback`, `trigger_range` |
| `war_cry` | Ruge e dá Força aos aliados próximos e a si mesmo (só se houver aliados). | `cooldown_seconds`, `windup_ticks`, `radius`, `duration_seconds`, `amplifier` |

- **Capitão Saqueador** usa `ground_slam` (dano 30, raio 4, recarga 8 s) e `war_cry` (recarga 20 s). A primeira habilidade só sai 3 s depois de ele encontrar um alvo.

### Revisão de código após o M4
- **Pipeline único de dano** (`combat/DamagePipeline.java`): todas as regras de dano num lugar só, em ordem explícita. Antes do dano: fogo amigo → esquiva → escudo → defesa do mob. Depois do dano: jogador ferido (regeneração e interrupção) → agro do mob → números de dano. Regras novas (ex.: afinidade por natureza) entram como uma etapa nessa lista.
- **XP para quem causou mais dano** ao mob, não para quem deu o último golpe (evita roubar abate). Divisão em grupo fica para quando houver grupos.
- **Golpe Devastador** não atravessa paredes (precisa de linha de visão).
- **Esconder o item da mão** ficou mais robusto (não troca o item se outro mod cancelar o desenho; devolve no quadro seguinte se algo falhar).
- **Skills do Mago em JSON:** adiado para o M8, porque o cliente também precisa das definições (ícone, nome, custo) e isso exige enviá-las ao entrar no servidor.
- **Avisos do compilador** zerados e leitura de enums do JSON simplificada (`StringRepresentable`).

### M5: NPCs e diálogo
- **NPCs** (`oldstories:npc`): fixos, não andam, não levam dano, não são empurrados; olham para quem está perto. **Ficam salvos no mundo** (diferente dos mobs) e guardam só o id da definição: nome, título, aparência e diálogo vêm do JSON, então editar o JSON + `/reload` atualiza o NPC.
- **Definição de NPC** em `data/oldstories/oldstories/npc/<id>.json`: `name`, `title` (opcional), `texture`, `dialogue` (id do diálogo).
- **Diálogo** em `data/oldstories/oldstories/dialogue/<id>.json`:
  - `nodes`: cada fala do NPC, com `text` e `options` (respostas). Uma opção sem `next` encerra a conversa.
  - `start`: nó inicial. `entry_points` (opcional): nós iniciais alternativos com condições, testados em ordem (ex.: cumprimentar diferente quem já conversou).
  - Cada opção pode ter `conditions` (só aparece se todas forem verdadeiras) e `actions` (rodam ao escolher).
  - Nos textos, `%player%` vira o nome do jogador e `%npc%` o nome do NPC.
- **Condições:** `level_at_least` (`level`), `level_below` (`level`, adicionada no M7), `class` (`class`), `has_flag` / `not_flag` (`flag`). No M7 entram `quest_state` e `quest_available` (ver M7).
- **Ações:** `set_flag` / `clear_flag` (`flag`), `give_item` (`item`, `count`), `give_xp` (`amount`). No M6 entram `give_money` e `open_shop`; no M7, `start_quest` e `complete_quest`.
- **Flags do jogador:** marcadores de progresso salvos com o jogador e mantidos após a morte.
- **Tela de diálogo:** caixa na parte de baixo da tela; clique ou teclas 1 a 9 escolhem a resposta; ESC sai.
- **Segurança:** o cliente só diz "escolhi a opção N da lista mostrada". O servidor guarda a lista, confere de novo condições e distância (até 8 blocos) e só então roda as ações.
- **NPCs de exemplo:** `oldstories:guard_captain` (Aldric, mostra entry points, flags, item e XP), `oldstories:arcane_master` (Thalion, condição de classe e nível) e `oldstories:merchant` (Lysa, rumor que marca flag; a loja entra no M6).
- **Comandos (GM):** `/oldstories npc spawn <npc>`, `/oldstories npc remove` (o mais próximo), `/oldstories flag list|set|clear <flag>`.
- **Estrutura reaproveitável:** `data/DataDefinitions` (qualquer conteúdo em JSON recarregável) e `data/TypedRegistry` (padrão "tipo no código + parâmetros no JSON", usado por habilidades de mob, condições e ações).

### M6: Economia
- **Moedas** são um número salvo no personagem (não um item: não dá para duplicar nem perder no chão). Aparecem no inventário do jogador (tecla E, ícone ao lado do livro de receitas), na tela da loja e no `/oldstories stats`.
- **Mobs dão moedas:** campos `coins_min` e `coins_max` no JSON do mob. Vão para quem causou mais dano, junto com a XP, e aparecem como número dourado ("+5 moedas").

| Mob | Moedas |
|---|---|
| Saqueador | 2 a 5 |
| Arqueiro Saqueador | 2 a 6 |
| Capitão Saqueador | 20 a 40 |

- **Lojas** em `data/oldstories/oldstories/shop/<id>.json`:
  - `name`: nome mostrado.
  - `buy`: o que o jogador compra. `item` pode ser só o id (`"minecraft:bread"`) ou um objeto com `id`, `count` e `components` (ex.: poção de cura). `price` é pelo pacote.
  - `buys_all` (padrão `true`): a loja compra **qualquer item** do jogador pelo preço base. Com `false`, compra **só os itens da lista** `sell`.
  - `sell` (opcional): itens com preço próprio, `{ "item": "...", "price": N }`. `price` é opcional; sem ele, vale o preço base. Com `buys_all: true` a lista só muda o preço desses itens; com `false` ela é a lista do que a loja aceita.
- **Preço base** em `data/oldstories/oldstories/item_value/<nome>.json` (todos os arquivos se somam):
  - `tiers`: preço por tier (hoje a raridade do item): `common`, `uncommon`, `rare`, `epic`.
  - `items`: preço de itens específicos, que vence o tier.
  - Valor `0` = sem valor: ninguém compra (bom para itens de quest).
  - Resumo da ordem: preço da loja (`sell`) → preço do item (`items`) → preço do tier (`tiers`).
  - Estoque infinito por enquanto.
- **Tela de loja com carrinho** (mistura de Ragnarok e MapleStory): à esquerda o que a loja vende; à direita **os seus itens** que ela compra, com a quantidade no ícone (lojas com lista própria mostram em cinza, em "Também compra", o que você não tem). Seus itens aparecem **em pacotes**, como no inventário (128 carvões = um pacote de 99 e um de 29), e cada pacote vira uma linha do carrinho. Clicar num item põe 1 no carrinho (Shift: 10). Cada linha tem **[-] [campo digitável] [+] [Máx] [x]** (Shift no - ou + anda de 10 em 10). **Máx** na venda = o pacote inteiro; na compra = o máximo que o saldo paga, contando o resto do carrinho. O resumo mostra quanto você recebe, paga e o saldo depois; o dinheiro das vendas pode pagar as compras. **Adicionar tudo** coloca todos os pacotes que dá para vender, menos ferramentas, armas e armaduras. **Confirmar** fecha tudo de uma vez, sem modal.
- Itens iguais = mesmo item e mesmos componentes (poção de cura e garrafa d'água são linhas diferentes). Vender só tira do inventário principal (nunca da armadura vestida nem da mão secundária).
- **Segurança:** o servidor guarda as listas que mandou; o cliente só manda "linha N, quantidade Q" para cada item do carrinho. O servidor confere preço, moedas, itens e se você continua perto do NPC (até 8 blocos), e faz **tudo ou nada**. Depois manda a loja de novo (a tela atualiza e o carrinho esvazia).
- **Diálogo:** ação `open_shop` (`shop`), ação `give_money` (`amount`) e condição `money_at_least` (`amount`).
- **Exemplo:** Lysa (`oldstories:merchant`) vende poções de cura, maçã dourada, tochas e pão, e compra qualquer item (`buys_all: true`, sem lista `sell`). O Aldric agora também paga 25 moedas pelo relato dos bandidos.

### Ajustes após o teste do M6
- **NPCs apareciam como zumbi ao carregar o mundo:** a textura não é salva e só era reaplicada no refresh periódico (5 s). Agora é aplicada assim que o NPC é carregado.
- **Loja refeita com carrinho** (ver acima), com ícone próprio de moeda (`textures/gui/coin.png`).
- **Moedas saíram da HUD** e foram para o inventário.
- **Pacotes de 99:** todo item que empilhava 64 agora empilha 99 (`gameplay/StackSizes`). 99 é o teto do próprio jogo: o formato de salvamento dos itens não aceita mais que isso. Itens de 16 e de 1 ficam como estão.
- **Comandos (GM):** `/oldstories coins add|set <n>` e `/oldstories shop open <loja>` (abre sem NPC, para testar). Refino: `/oldstories refine open | set <n> | break` (`REFINO.md`).
- **Estrutura:** o JSON de mob chegou ao limite de 16 campos do construtor de codecs do Minecraft; os campos de ataque à distância e de recompensa foram agrupados em sub-codecs "planos" (o JSON não mudou).

### M7: Quests
- **Quests em JSON** em `data/oldstories/oldstories/quest/<id>.json`:
  - `name`, `description` (texto do diário).
  - `requires` (opcional): `level` mínimo e `quests` que precisam estar concluídas. É assim que se monta uma cadeia.
  - `objectives`: todos correm ao mesmo tempo.
    - `{ "type": "kill", "mob": "oldstories:bandit", "count": 4 }`: conta para quem leva o crédito do abate (quem causou mais dano, como a XP).
    - `{ "type": "collect", "item": "minecraft:leather", "count": 3 }`: lido do inventário principal; se você jogar os itens fora, o progresso volta. Os itens saem ao entregar (`"consume": false` para não tirar).
    - `{ "type": "talk", "npc": "oldstories:merchant" }`: conta ao abrir a conversa com o NPC (antes de escolher o nó, então o diálogo já pode reagir).
  - `turn_in` (opcional): NPC a quem entregar. Sem ele, a quest se completa sozinha quando os objetivos são cumpridos.
  - `rewards`: `xp`, `coins`, `items` (`item` aceita id ou objeto com componentes, `count`) e `flags`.
- **Estados:** não começada → ativa → pronta (objetivos cumpridos, falta entregar) → concluída. Registro por jogador (`quest_log`), salvo e mantido após a morte.
- **Diálogo:**
  - Condição `quest_state` (`quest`, `state`: `not_started`, `active` (inclui pronta), `ready`, `completed`).
  - Condição `quest_available` (`quest`): não começou e cumpre os requisitos.
  - Ações `start_quest` e `complete_quest` (`quest`). O servidor confere de novo: só começa se estiver disponível e só entrega se estiver pronta.
  - Padrão sugerido: um ponto de entrada por estado, do mais avançado para o mais simples (ver `dialogue/guard_captain.json`).
- **HUD:** acompanhamento das quests ativas no canto direito (até 3), com o progresso de cada objetivo (verde quando cumprido) e "→ Volte a Aldric" quando pronta.
- **Diário (tecla J):** quests ativas com descrição e objetivos, e a lista das concluídas.
- **Avisos:** mensagem ao aceitar, progresso na barra de ação ("Derrotar Saqueador: 3/4"), aviso com som quando fica pronta, e mensagem com as recompensas ao entregar.
- **Cadeia de exemplo (Aldric):**

| Quest | Objetivos | Requisitos | Recompensa |
|---|---|---|---|
| Ameaça na estrada | 4 Saqueadores e 2 Arqueiros | nenhum | 80 XP, 20 moedas (+3 pães ao aceitar) |
| Mercadoria roubada | 3 couros e falar com a Lysa | Ameaça na estrada | 60 XP, 15 moedas, 2 poções de cura |
| O capitão saqueador | Derrotar o Capitão Saqueador | Mercadoria roubada e nível 3 | 200 XP, 60 moedas, maçã dourada, flag `camp_cleared` |

- A quest de evolução fica para o M8, junto com o Elementalista.
- **Comandos:** `/oldstories quest list` (qualquer jogador); `quest start|complete|reset <quest>` (GM). `start` ignora requisitos e recomeça do zero; `complete` conclui na hora com recompensas.
- **Estrutura:** o mob agora guarda o id da definição (para as quests de matar). `ShopInventory` virou `player/MainInventory`, usado por lojas e quests. O codec de item "id ou objeto" foi para `data/ModCodecs`.
- O diálogo do Aldric deixou de usar as flags `heard_about_bandits` e `bandits_reported`; em mundos de teste antigos ele começa do zero.

### Ajustes após o teste do M7
- **"Preciso ficar mais forte primeiro"** aparecia mesmo acima do nível 3. Nova condição de diálogo `level_below` (`level`), e a opção só aparece abaixo do nível 3.
- **Aldric depois da cadeia:** em vez de repetir o agradecimento, ele agradece uma vez na entrega e depois passa a ter uma conversa normal (como está a vila, se precisa de ajuda, rumor das minas). As respostas finais de cada ramo encerram a conversa. O nó `more_work` fica como gancho para quests futuras.

### M8: Elementalista
- **Skills em JSON** em `data/oldstories/oldstories/skill/<id>.json`: `name`, `icon` (item provisório), `mana`, `cooldown_ticks`, `cast_ticks` e `effect`. As skills do Mago foram migradas sem mudar os números.
  - `projectile`: `element` (`arcane`, `water`, `earth`), `damage` (`base`, `per_int`), `speed`, `radius` (0 = um alvo; maior = área) e `wet_ticks` (quanto tempo deixa o alvo Molhado).
  - `shield`: `amount` (`base`, `per_int`) e `duration_ticks`.
  - `tremor`: `damage`, `length` (blocos para a frente), `width` e `knockup` (força para cima).
  - O cliente não lê esses arquivos: o servidor manda nome, ícone, custo e recarga junto com a barra. Editar o JSON + `/reload` já atualiza a barra de quem está online.
- **Classes em JSON** em `data/oldstories/oldstories/class/<id>.json`: `name`, `skill_bar` (até 9 ids; posição = tecla) e `hand_elements` (opcional). O personagem guarda o id da classe (`oldstories:mage` por padrão; saves antigos com `mage` continuam funcionando).
- **Elementos e combo:**
  - **Água** aplica **Molhado** (efeito de status próprio: pinga água e apaga fogo).
  - **Terra** num alvo Molhado consome o Molhado e cria um **lamaçal** aos pés dele: lama desenhada no chão (efeito V2, camada `decal`), lentidão IV e Enlameado em quem está dentro. Não nasce um lamaçal colado em outro. Reação em `reaction/mud.json`, números na skill `mud_pool` (`art/forge/fx/skills/mud_pool.py`).
  - O lamaçal ainda não "afunda" o mob visualmente; fica para a passada de visual.
- **Skills do Elementalista:**

| Slot | Skill | Mana | Recarga | Cast | Efeito |
|---|---|---|---|---|---|
| 1 | Projétil Arcano | 4 | — | instantâneo | 5 + 1 × INT |
| 2 | Jato d'Água | 8 | 2 s | instantâneo | 6 + 1,2 × INT e Molhado por 8 s |
| 3 | Lança de Pedra | 14 | 4 s | instantâneo | 12 + 2 × INT (terra: vira lamaçal em alvo molhado) |
| 4 | Tremor | 30 | 12 s | 1 s | Onda de 8 blocos para a frente, 3 de largura: 10 + 2 × INT, joga para cima (terra) |
| 5 | Explosão Arcana | 20 | 6 s | 1,5 s | 14 + 2,5 × INT em área |
| 6 | Barreira Arcana | 25 | 15 s | instantâneo | Escudo de 20 + 4 × INT |

- **Tremor com block displays:** cada fileira levanta cópias falsas dos blocos do chão, que sobem, param e voltam. O mundo não muda. Blocos falsos que sobrarem num crash somem ao carregar o mundo.
- **Mãos no modo de combate:** classes com `hand_elements` mostram partículas nas mãos (Elementalista: água pingando na direita, terra caindo na esquerda), visíveis para todos.
- **Quest de evolução** (`quest/elemental_trial.json`): com o Thalion, a partir do nível 5 e sendo Mago. Objetivo: falar com Nerea (Espírito da Água) e Gorm (Espírito da Terra), que guardam santuários perto da vila. Ao entregar, a recompensa `"class": "oldstories:elementalist"` troca a classe (mensagem, partículas e a barra muda na hora).
  - Novos campos de quest: `requires.class` e `rewards.class`.
  - Os espíritos são NPCs: coloque com `/oldstories npc spawn oldstories:water_spirit` e `oldstories:earth_spirit` onde ficarem os santuários.
- **Comando:** `/oldstories class set <classe>` (GM) para testar sem fazer a quest.
- **Estrutura:** `skill/mage/*` e o enum `PlayerClass` saíram; entraram `SkillDefinition`, `SkillEffects`, `ClassDefinition`, o pacote `magic/` (elementos, lamaçal, tremor, block displays) e o efeito `effect/WetEffect`. O projétil virou `SpellProjectile`.

### M9: Vila
- **O mapa inteiro é indestrutível.** Quem não é **GM no criativo** não quebra nem coloca blocos (nem começa a quebrar), não usa item em bloco (balde, isqueiro, enxada, pá, machado...), não pisoteia plantação e não mexe em molduras, quadros e suportes de armadura. Explosões e endermen também não mexem no mapa. Portas, baús, botões, NPCs e lojas continuam funcionando. GM no **sobrevivência** é tratado como jogador comum: é assim que se testa.
- **Modo aventura automático:** onde o jogador não pode construir, o mod o coloca no **modo aventura** (o próprio cliente nem tenta quebrar, sem o bloco "sumir e voltar"); onde pode, no **sobrevivência**. A troca acontece sozinha ao andar entre regiões. GMs no criativo e espectadores não são tocados.
- **Regiões** dividem o mapa e mudam as regras de cada pedaço. Ficam em `<mundo>/oldstories/regions/<id>.json`: `name`, `type`, `dimension`, `from`, `to` e, opcionalmente, `build` e `mob_spawns` para sobrescrever o tipo, e `members` (nomes de jogador).
- **Moradores:** numa região onde se pode construir, se ela tiver `members`, só eles constroem (e só eles ficam no sobrevivência ali). Sem `members`, qualquer um constrói.
- **Tipos de região** em `data/oldstories/oldstories/region_type/<id>.json`, com as regras padrão:
  - `oldstories:wild`: vale fora de qualquer região. Indestrutível, com mobs.
  - `oldstories:city`: indestrutível e **sem mobs** (as zonas de spawn não criam mobs dentro dela, mesmo se encostarem).
  - `oldstories:plot`: lote onde se pode construir, sem mobs. Use com `members` para os moradores.
  - Tipos futuros (vila ameaçada) são só mais um arquivo.
- Regiões podem ficar uma dentro da outra: vale a menor (um lote dentro de uma cidade).
- Ao entrar e sair de uma região, aparece o nome dela na barra de ação.
- **Comandos (GM):** `/oldstories region create <id> <raio> <tipo>` (quadrado em volta de você, do fundo ao topo do mundo), `region box <id> <de> <até> <tipo>`, `region list`, `region remove <id>`, `region member add|remove <id> <nome>` e **`region here`** (diagnóstico: região, se pode construir, se nascem mobs e se você ignora a proteção). Troque o `name` no JSON e use `/reload`.
- **Recomendado no mundo de teste:** `/gamerule mobGriefing false` e `/gamerule doFireTick false` (fogo espalhando também queimaria o mapa).

#### Montando a vila (roteiro)
1. Construa a vila no criativo, num lugar plano do mapa de teste.
2. No centro dela: `/oldstories region create vila <raio> oldstories:city` e troque o `name` no JSON (ex.: "Vila de Pedravale"), depois `/reload`.
3. `/setworldspawn` dentro da vila, para jogadores novos e mortos voltarem para lá.
4. NPCs (`/oldstories npc spawn <npc>`): Aldric (`oldstories:guard_captain`) perto da entrada, Lysa (`oldstories:merchant`) na praça, Thalion (`oldstories:arcane_master`) numa torre ou casa.
5. Santuários fora da vila, mas perto: Nerea (`oldstories:water_spirit`) junto de água e Gorm (`oldstories:earth_spirit`) numa caverna ou pedreira.
6. Acampamento dos saqueadores a leste (como diz o Aldric), fora da cidade: uma zona sincronizada com capitão, saqueadores e arqueiros (ver `acampamento.json` do M3/M4).
7. Opcional: uma zona de saqueadores soltos no caminho, em modo individual, para quem só quer caçar.

#### Teste em multiplayer (checklist)
Rodar o servidor dedicado (`runServer`) e entrar com dois clientes (ver README).
- [ ] Os dois entram, veem a HUD própria e a placa de vida dos mobs.
- [ ] Um jogador no modo de combate: o outro vê as mãos vazias (e as partículas, se for Elementalista).
- [ ] Os dois atacam o mesmo mob: XP, moedas e o abate da quest vão para quem causou mais dano (regra atual; divisão em grupo fica para depois).
- [ ] Números de dano aparecem só para quem causou ou levou o dano.
- [ ] Dois jogadores conversando com NPCs diferentes ao mesmo tempo, e com o mesmo NPC.
- [ ] Dois jogadores na loja ao mesmo tempo; um vende tudo e o outro compra: moedas e itens corretos para cada um.
- [ ] Quests são por jogador: um aceita, o outro não vê no diário; os dois podem fazer a mesma cadeia.
- [ ] Acampamento sincronizado com dois jogadores: respawn só depois do grupo inteiro cair; reset quando os dois vão embora.
- [ ] Tremor e lamaçal de um jogador aparecem para o outro; o lamaçal não deixa o outro jogador lento.
- [ ] Mundo protegido: jogador comum não quebra nem coloca em lugar nenhum; GM no criativo consegue; mensagens de entrar e sair da vila; nenhum mob nasce dentro da vila.
- [ ] Sair e entrar de novo: nível, moedas, quests, flags e classe continuam; recargas e escudo zeram.
- [ ] Morrer: volta no spawn da vila com tudo mantido, e conversa/loja abertas são fechadas.

### Ajustes após o teste do M9
- **Proteção refeita como regiões:** no teste, a área "1" foi carregada e o jogador estava dentro dela, sem erros no log, mas quebrar no sobrevivência funcionou. A causa não ficou clara pelo código. Na versão nova o mapa todo é protegido por padrão, o começo da quebra também é barrado e a mensagem vermelha aparece sempre que algo é bloqueado. `/oldstories region here` mostra o que vale onde você está.
- As áreas antigas (`protected_areas/`) não são mais lidas: recrie como região.
- **Quebrar parecia funcionar e o bloco voltava:** o cliente não conhece as regras e "previa" a quebra. Agora o jogador fica no modo aventura onde não pode construir (o próprio jogo impede no cliente) e no sobrevivência nos lotes onde é morador.

### Revisão completa (pós-M9)
- **Entrega que falhava mostrava texto de sucesso:** se a quest deixava de estar pronta com o diálogo aberto (ex.: o jogador jogava o couro fora), a entrega falhava, mas o NPC agradecia e seguia para a próxima etapa.
  - **No motor de diálogo:** cada ação diz se pode acontecer agora (`start_quest` só se a quest estiver disponível, `complete_quest` só se estiver pronta). Antes de aplicar, todas as ações da opção são conferidas; se alguma não puder, nada é aplicado, aparece "Isso não é mais possível agora" e o mesmo nó é mostrado de novo. Vale para qualquer diálogo futuro.
  - **Nos JSONs:** as opções de entrega do Aldric e do Thalion têm a condição `quest_state` `ready`, então somem quando a quest não está pronta.
- **Compilação:** o código commitado compila sem avisos (com `-Xlint:all`).
- **Decorações protegidas:** molduras, quadros e suportes de armadura não quebram mais por magia, flechas de mobs nem explosões onde não se pode construir (o projétil atravessa). A Explosão Arcana, o Tremor e o lamaçal ignoram suportes de armadura.
