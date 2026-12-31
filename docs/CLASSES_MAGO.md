# Classes do Mago: Aprendiz → Mago → Elementalista / Arcanista

> Spec escrita em 2026-12-20, a partir da conversa com o usuário sobre o balanço do mago.
> GDD §10 já reflete as decisões de classe. Este documento é o mapa da reforma: cada fase registra aqui o que foi
> feito, desvios e roteiro de teste. **Todos os números são chute inicial** até a calculadora (C3) e o laboratório
> (C6) os ajustarem.

## 0. Resumo

O laboratório de combate (`docs/LAB_COMBATE.md`, achados da F4 e das variantes) mostrou que o mago mata tudo no spam
de uma skill só. O Projétil Arcano custa 4 de mana, não tem recarga, dá 5 + 1×INT e a regeneração de 3%/s paga
quase todo o gasto: o mago só fica sem mana depois de ~2 minutos de spam. As skills foram feitas para mostrar a forja
de efeitos, não para um kit.

A reforma troca o kit e o sistema:

1. **Progressão em três degraus:** Aprendiz (sem classe, até o nível ~5) → Mago (5 a 20) → Elementalista ou
   Arcanista (20 a 50).
2. **Árvore de skills com pré-requisitos** (modelo Ragnarok), **3 pontos de skill por nível**, separados dos pontos
   de atributo. Cada rank melhora algo; alguns ranks são **marcos** que mudam o comportamento.
3. **Poder Mágico**, um atributo derivado (como o MATK): as skills dão uma porcentagem dele.
4. **Mana que pesa no começo** e fica folgada no fim, com regeneração em combate.
5. **Kit do Mago com um verbo por skill**, quatro elementos (terra, fogo, ar, água) e o lado arcano. Os elementos
   deixam estados no alvo e outro elemento os aproveita: trocar de elemento rende mais que repetir.
6. **HUD:** tela da árvore, barra de skills montada pelo jogador e estados visíveis no mob.

**O que não é meta agora:** vida e atributos dos mobs. O contrato de duração do laboratório é chute (8–20 s para um
comum é longo demais: uma quest de 10 lobos) e se ajusta aos poucos. O alvo desta reforma é acabar com o spam.

## 1. Princípios

- **A 1ª classe é simples.** Cada skill do Mago faz uma coisa. Nada de contadores ou recursos extras: os estados são
  binários (o mob está molhado ou não). Acúmulos e recursos (Ressonância) são da 2ª classe.
- **Todo ponto traz algo visível**, e os marcos dão motivo para chegar num rank.
- **A build decide o caminho.** Os pré-requisitos da 2ª classe estão na árvore do Mago; a árvore custa mais pontos
  do que o Mago ganha, então não dá para pegar tudo.
- **Tudo em JSON** (memória do projeto: padrões vivem no JSON, nunca no código): ranks, árvore, pré-requisitos,
  Poder Mágico, mana.
- **Toda skill passa pela forja de efeitos V2** (`/forge-skill`), com som da forja.
- **Combos visíveis:** o estado se lê no corpo do mob (pinga, está sujo, pega fogo), sem ícone em cima; a dica da árvore diz "combina com: …".

## 2. Progressão

| Degrau | Níveis | Skills | Pontos de skill |
|---|---|---|---|
| **Aprendiz** | 1 a ~5 | nenhuma: só o golpe básico | nenhum |
| **Mago** | ~5 a 20 | árvore do Mago | 3 na troca + 3 por nível do 6 ao 20 = **48** |
| **Elementalista / Arcanista** | 20 a 50 | árvore da evolução (+ a do Mago) | 3 por nível = **90** |

- **Aprendiz:** classe `oldstories:novice`, sem skill (confirmado em 2026-12-25: só o golpe básico). Os primeiros níveis são quests que ensinam o mundo e as
  mecânicas (combate, quadro da Guilda, profissões). Pontos de atributo continuam valendo desde o nível 1.
- **O Mago não esquiva** (decidido 2026-12-24): a esquiva do Alt é da classe (`stats.can_dodge`), e a vantagem do Mago é a distância.
  A fuga dele é o Piscar. O Aprendiz também não tem, para ninguém perder a esquiva ao virar Mago.
- **Troca para Mago:** quest de classe por volta do nível 5 (arco de quest pelo `/quest`).
- **Evolução no nível 20**, junto com o fim do Ato 1 (nível 20, decidido em 2026-12-27; era 15). O Ato 1 inteiro é jogado como Mago.
- **Regra do Ragnarok (decidida):** para evoluir, gastar todos os pontos do Mago. Na 2ª classe, os pontos novos
  também podem ir para a árvore do Mago.
- **Reset de pontos:** num NPC, com custo. Detalhe para depois.

**Entrada na 2ª classe (decidida em 2026-12-20):**
- **Elementalista:** Tremor 1 ou Redemoinho 1 (uma skill de topo elemental).
- **Arcanista:** Projétil Arcano 5 + Piscar 1.

Quem investiu nas duas linhas escolhe. A evolução também pede uma quest (santuário para o Elementalista, biblioteca
para o Arcanista, conforme o GDD).

## 3. Poder Mágico

- Atributo derivado `magic_power`. **O jogador não sobe direto:** vem da INT (`attribute/intelligence.json`,
  `per_point`), da arma e do equipamento (afixos, sets), e de passivas no futuro.
- Toda skill de dano troca `base + per_int` por **`power`: porcentagem do Poder Mágico**. Balancear uma skill vira
  mexer num número só; INT e cajado sobem todas juntas.
- Aparece na ficha do personagem e na dica da skill ("dá 60% do Poder Mágico = 24").
- **Hoje (2026-12-27): 0,7 por ponto de INT e o valor do cajado** (11 no Galho Retorcido, 13 no Chamuscado): 19 no nível 5 e 40 no 20. Era 2 por ponto e cajado 15;
  a escala inteira baixou junto com a vida dos mobs (BALANCO_COMBATE, seção 10). Números absolutos de dano escritos antes disso valem na escala velha.

## 4. Mana

- **Regeneração em combate e fora:** um valor fixo + um tanto por INT, por segundo. Fora de combate, multiplicada
  (×3, chute). Hoje é 3% da mana máxima por segundo, sempre (`StatFormulas.MANA_REGEN_PER_SECOND`); passa para o
  JSON (`combat/default.json`).
- **Metas de "tempo até secar"** em rotação cheia (todas as skills na recarga):

| Fase | Tempo até secar |
|---|---|
| Mago, níveis 5–10 | ~20–30 s |
| Mago, nível 20 | ~45–60 s |
| Fim de jogo, muita INT | quase infinito (o usuário quer a mana folgada no fim, nunca no começo) |

- O custo das skills sobe devagar com o rank; a regeneração sobe com a INT. A razão gasto ÷ regeneração cai ao longo
  do jogo: é isso que deixa a mana apertada no começo e folgada no fim.
- **Fluxo de Mana** (passiva) vale **em combate também** (pedido do usuário).

## 5. Ranks e marcos

Cada skill declara o rank máximo e uma tabela por rank no próprio JSON. Formato proposto:

```json
"ranks": {
  "max": 5,
  "values": {
    "power":        [50, 55, 60, 65, 70],
    "range":        [6, 8, 10, 12, 14],
    "cost.mana":    [6, 6, 7, 7, 8],
    "cooldown_ticks": [20, 20, 18, 18, 16]
  },
  "milestones": {
    "3": {"charges": 2},
    "5": {"pierce": 1}
  }
}
```

- `values`: um valor por rank, para qualquer campo numérico da skill (caminho com ponto).
- `milestones`: mudanças que entram a partir daquele rank (campos novos ou eventos extras).
- A dica mostra **o valor atual → o do próximo rank**, e o próximo marco.
- O validador recusa tabela com tamanho diferente de `max` e campo que não existe na skill.

## 6. A árvore do Mago

12 nós, todos com rank máximo 5: a árvore custa **60** pontos, contra **48** ganhos até o 20.

```
                    Projétil Arcano (raiz)
   ┌──────────┬──────────┬────────┴─┬──────────────┬───────────────┐
Barreira 1  Explosão 2  Lança de    Bola de      Bolha d'Água   Lâmina de
   │           │        Pedra 1     Fogo 1          1           Vento 1
   └─ Piscar ──┘          │                                        │
  (Explosão 3 +        Tremor                                  Redemoinho
   Barreira 1)     (Lança de Pedra 5)                    (Lâmina de Vento 5)

  Passivas, sem pré-requisito: Fluxo de Mana · Concentração
```

| Nó | Linha | O verbo | Pré-requisito | Origem |
|---|---|---|---|---|
| **Projétil Arcano** | arcano | tiro reto, sem elemento (passa por qualquer afinidade) | raiz | rebalancear, repintar |
| **Barreira Arcana** | as duas | escudo | Projétil 1 | rebalancear, repintar |
| **Explosão Arcana** | arcano | "sai de perto": empurra quem encostou | Projétil 1 (era 2; mudou no balanço) | rebalancear, repintar |
| **Piscar** | arcano | teleporte curto | Explosão 3 + Barreira 1 | nova |
| **Lança de Pedra** | terra | segurar para carregar; perfura em linha | Projétil 1 | refazer |
| **Tremor** | terra | onda que anda e levanta (topo) | Lança de Pedra 5 | já existe |
| **Bola de Fogo** | fogo | em arco, como artilharia; área pequena; chão queimando | Projétil 1 | nova |
| **Bolha d'Água** | água | prende o mob suspenso e estoura molhando (a defensiva) | Projétil 1 | nova |
| **Lâmina de Vento** | ar | o maior alcance da árvore; atravessa a fila | Projétil 1 | nova |
| **Redemoinho** | ar | ciclone pequeno parado que puxa e levanta (topo) | Lâmina de Vento 5 | Furacão em escala menor |
| **Fluxo de Mana** | passiva | mais regeneração de mana, em combate também | — | só código |
| **Concentração** | passiva | dano pequeno não interrompe a conjuração | — | só código |

### 6.1 Cada nó: o que sobe por rank e os marcos (chute)

> **Números de hoje (2026-12-25):** depois do balanço no laboratório, valem os JSON instalados e a camada
> `art/forge/lab/balanco/numeros.json`, que diz o porquê de cada um ([BALANCO_COMBATE.md](BALANCO_COMBATE.md), seção 7).
> As tabelas daqui são a proposta original.

**Projétil Arcano.** Deixa de ser spam: recarga própria e mana de verdade, dano menor que hoje.
- Sobe: dano (50% → 70% do Poder Mágico), **alcance 6 → 14** (+2 por rank).
- R3: **2 cargas** (a recarga enche uma por vez: a média não muda, só a flexibilidade).
- R5: atravessa 1 alvo.

**Barreira Arcana.** Das duas linhas da 2ª classe.
- Sobe: escudo (% do Poder Mágico), duração.
- R3: o empurrão ao quebrar fica maior.
- R5: devolve mana quando quebra.

**Explosão Arcana.** A ferramenta de afastar quem encostou.
- Sobe: dano, empurrão, recarga menor.
- R3: o eco puxa menos e empurra mais (afasta de verdade).
- R5: lento curto em quem foi empurrado.

**Piscar.** Caro, recarga alta, curto no começo (pedido do usuário).
- Sobe: distância 4 → 8 blocos, mana 40 → 25, recarga 20 → 12 s.
- R3: atravessa mobs.
- R5: 2 cargas.

**Lança de Pedra.** A única skill do Mago de "segurar para carregar".
- Sobe: dano na carga cheia, tempo de carga menor.
- Carga: segurar até ~1 s; soltar antes dá menos dano e menos alcance.
- R3: perfura um alvo a mais.
- R5: deixa **Rachado** (menos defesa por alguns segundos).

**Tremor.** A skill vistosa da terra (`tremor.json` já existe pela V2).
- Sobe: dano, distância da onda (10 → 14), custo.
- R1: já deixa **No ar** em quem levanta.
- R3: onda mais larga.
- R5: quem a onda levanta fica 2,5 s No ar em vez de 2 s (o leque de três ondas saiu em 2026-12-22: forte demais).

**Bola de Fogo.** O verbo "arco": cai onde você mirou, por cima de obstáculos.
- Sobe: dano, raio da explosão (2 → 3).
- Deixa **Queimando** e o chão em chamas por 3 s.
- R3: chão em chamas dura mais.
- R5: quem pisa no chão pega Queimando.

**Bolha d'Água.** A defensiva do lado elemental (o arcano tem Piscar e Explosão).
- Sobe: tempo preso (2 → 3 s), raio do estouro, recarga menor.
- Prende o mob suspenso (**No ar**), estoura molhando em volta (**Molhado**).
- R3: recast estoura antes da hora.
- R5: prende até 2 alvos.
- Boss e mini-boss não ficam presos: levam só o Molhado e um lento curto. Retornos decrescentes de controle valem
  (GDD §8).

**Lâmina de Vento.** Alcance longo para os mobs que ficam longe (o laboratório achou ar morto alto contra Arqueiro,
Sino-do-Céu, Sombra e Vigia).
- Sobe: alcance (12 → 16), dano baixo.
- Atravessa a fila. Em quem está Queimando, dispara o **Incêndio**.
- R3: empurra de leve.
- R5: atravessa sem perder dano.

**Redemoinho.** A segunda skill vistosa do Mago e pré-requisito do **Furacão** do Elementalista.
- Sobe: duração (4 → 6 s), força do puxão.
- Puxa e levanta (**No ar**). Em quem está Queimando, vira **redemoinho de fogo** (Incêndio).
- R3: anda devagar até o alvo.
- R5: maior.

**Fluxo de Mana** (passiva).
- Sobe: regeneração de mana por segundo, em combate e fora.
- R5: depois de 2 s sem conjurar, a regeneração dobra.

**Concentração** (passiva). Hoje qualquer golpe que chegue na vida interrompe a conjuração
(`StatFormulas`, limite zero).
- Sobe: o dano mínimo que interrompe (% da vida máxima), velocidade de conjuração.
- R5: uma vez por conjuração, o primeiro golpe que interromperia não interrompe.

### 6.2 Estados e combos do Mago

Três estados, binários, que se leem no corpo do mob:

| Estado | Quem deixa | Efeito sozinho |
|---|---|---|
| **Molhado** (`oldstories:wet`, já existe) | Bolha d'Água | nenhum |
| **Queimando** (novo, estado próprio: sem fogo de bloco) | Bola de Fogo, chão em chamas | dano por segundo pequeno |
| **No ar** (novo) | Bolha d'Água, Tremor, Redemoinho | sem atacar enquanto dura |

Três combos, pelo sistema de reações (`data/.../reaction/`, hoje só `mud.json`):

| Combo | Quando | O que faz |
|---|---|---|
| **Lamaçal** (já existe) | Molhado + terra | lama no chão: lento forte |
| **Incêndio** | Queimando + ar | o fogo pula para quem está a até ~3 blocos e dá dano extra; no Redemoinho, vira redemoinho de fogo |
| **Esmagar** | No ar + terra | dano extra grande (consome o No ar) e derruba |

**O ramo arcano também combina** (2026-12-25), com o mesmo Desequilibrado do Guerreiro (`CLASSE_GUERREIRO.md` 3.2):

- a **Explosão Arcana** (o eco que puxa), o corte da **Linha de Ley** e a última seta do **Enxame Rúnico** deixam o alvo
  Desequilibrado por 3 s;
- a **Linha de Ley** e o **Enxame Rúnico** doem 35% mais em quem está Desequilibrado, atordoado ou no ar.

A ordem é livre: Explosão, Linha, Enxame ou Enxame, Linha dão no mesmo. A abertura do Guerreiro serve para o Mago, e a do Mago para o Guerreiro.

O combo água + fogo (vapor) foi descartado: visualmente atrapalha e não acrescenta.

### 6.3 Alcance e atenção dos mobs

O alcance do Projétil sobe com o rank, mas **nenhuma skill pode matar um mob de fora da atenção dele**.

Três distâncias, cada uma com o seu papel (2026-12-22, a pedido do usuário; Java escrito, sem teste no jogo):

| Distância | Campo | Valor | O que faz |
|---|---|---|---|
| Reparar | `follow_range` do mob | 9 a 40, como era | a que distância ele nota alguém |
| Perseguir | `movement.chase_range` do mob | **32** (ou 2× o `follow_range`, se maior) | até quantos blocos de distância não larga **quem o feriu** |
| Coleira | `leash_range` da zona ou do poleiro | **32** (zona: era 16; ermitão era 20, ceifador era 22) | até onde se afasta de casa |

- Passou de qualquer uma das duas últimas: desiste, cura e volta para casa. Voltando ele não revida, então também não perde
  vida (cura a cada tick). Mob de poleiro volta do jeito dele, com a regeneração própria.
- Quem nunca o feriu ele larga como antes: fugir de um mob que só te viu continua igual.
- **Maior alcance do kit do Mago: 16** (Lâmina de Vento R5). Projétil: 14. Metade da perseguição: nenhuma skill mata de fora.
- **Exceção que ficou:** o `ford_pike` só luta na água e desiste de alvo no seco (`give_up_ticks`); da margem ainda dá para
  matá-lo sem risco.

## 7. A 2ª classe (esboço; cada uma terá a sua seção quando chegar a vez)

### 7.1 Elementalista
- **Papel:** controle de grupo e dano em área, o mais forte dos dois nisso.
- **Elementos:** aprofunda terra, fogo, ar e água; acrescenta **gelo, trovão e gravidade** (gravidade nas skills de
  topo, só por quest). Cada elemento novo vem de um **santuário**.
- **Ideias já guardadas:**
  - **Gêiser** (água): no chão escolhido, depois de ~0,5 s, coluna que joga para cima e molha.
  - **Raio em cadeia** (trovão): a "esfera que quica", pula entre alvos e pula mais nos molhados.
  - **Lança de Gelo** (gelo): leque de 3 lanças, deixa Frio. Combos: molhado + gelo = congelado;
    congelado + impacto de terra = **estilhaçar**.
  - **Furacão** e **Furacão em Marcha** (ar, pedem Redemoinho), **Ira de Thor** (trovão): já existem.
  - **Zona anti-magia** (herdada do Sábio): controle do terreno.
- **Paleta:** a cor de cada elemento.
- Já existe o fortalecimento por terreno, só do Elementalista (`terrain_affinity`, FORJA_EFEITOS_V2 §5.4).

### 7.2 Arcanista
- **Papel:** o duelista dos magos. Dano forte num alvo só, algum dano em grupo (menos que o Elementalista) e
  utilidade.
- **Ressonância:** as skills arcanas acumulam carga (0 a 5) e as grandes a consomem.
- **Ideias já guardadas:** Orbe Errante (orbe lento que pulsa dano no caminho; recast detona), Raio Arcano
  (canalização que cresce quanto mais você segura), runas e selos no chão, e do Sábio: **dissipar buffs, refletir
  feitiços, revelar fraquezas**.
- **Eco Rúnico** (guardado para cá pelo usuário em 2026-12-24, "muito foda" para a 1ª classe): uma cópia de runas fica no chão e repete a
  próxima magia arcana de onde ela está.
- **Paleta:** branca e rúnica. As skills arcanas do Mago (Projétil, Explosão, Barreira) já são repintadas nela na C4;
  hoje são verde-água com branco (`#4fb0b3`, `#9be3d6`), que briga com água e gelo.

## 8. HUD

- **Tela da árvore** (tecla K): abas por classe (Mago, e a 2ª
  quando houver). Nós ligados por linhas, bolinhas de rank, nó trancado com os pré-requisitos que faltam, cadeado de
  quest/santuário. Clique gasta um ponto (com confirmação). Pontos livres no topo.
- **Dica do nó:** o que a skill faz, valor atual → próximo rank, próximo marco, custo, recarga, alcance, e "combina
  com: …".
- **Barra de skills montada pelo jogador:** arrastar para as teclas (`INTERFACE_COMBATE.md` 3), na árvore ou na página das teclas. Fica salva no
  jogador. O `skill_bar` do JSON da classe vira só a barra sugerida na troca de classe.
- **No combate:** cargas do Projétil e do Piscar no ícone; barra de carga da Lança de Pedra; os estados
  (Molhado, Queimando, No ar, Rachado) no corpo do mob e no canto da tecla que os aproveita.
- **Aviso de ponto livre** no HUD: a tecla do caderno com um lacre, fora de luta (`SkillBarHud`).

### 8.1 Gestos (2026-12-31)
Conjurar mexe o corpo, em 1ª e 3ª pessoa. Só visual: não prende, não muda tempo nem dano, e as pernas continuam andando.

| Família | Estilo | O corpo faz | Skills |
|---|---|---|---|
| Projétil | `thrust` | estoca com a ponta; a segunda abre de dentro para fora | Projétil, Jato, Bolha, Lança de Pedra |
| | `swing` | varre de lado, e volta na próxima | Lâmina de Vento, Linha de Ley |
| | `lob` | ergue com a carga na ponta e arremessa | Bola de Fogo |
| Conjuração | `raise` | ergue, roda a ponta e derruba para a frente | Redemoinho, Tornado, Ira de Thor, Enxame |
| | `slam` | ergue com as duas mãos e crava o pé do cajado | Tremor, Esmagar, Explosão, Lamaçal |
| Auxiliar | `ward` | planta o cajado em pé, a outra mão aberta | Barreira, Piscar |

- **Skill nova:** `"cast_style": "oldstories:<estilo>"` no JSON dela (e no `skill()` da forja). Sem isso, conjura parada.
- **Dados:** `cast_style/<estilo>.json` (o laço da conjuração e as solturas, que se alternam). Java: `skill/CastStyle.java`. Só toca com cajado ou de mão vazia.
- **Forja:** `art/forge/melee/golpes/staff.py`; `python -m forge.melee build staff`, depois `python -m forge.melee.olho` (onde o cajado cai na tela em
  1ª pessoa) e `python -m forge lab foto gestos` (no jogo).

## 9. Dados

- `data/oldstories/oldstories/class/novice.json`: Aprendiz, sem barra e sem árvore. Passa a ser o
  `ClassDefinition.DEFAULT` (hoje o Mago).
- `class/mage.json`: ganha `"tree": "oldstories:mage"`, `"evolutions"` (classe + pré-requisitos) e a barra sugerida.
- `data/oldstories/oldstories/skill_tree/mage.json`: nós com skill, posição na tela, rank máximo e pré-requisitos
  (`[{"skill": ..., "rank": n}]`), e trava opcional por flag de quest.
- Skill JSON: `power` no lugar de `base`/`per_int`, bloco `ranks` (seção 5).
- Jogador: classe, pontos de skill livres, rank de cada skill, barra montada. Saves antigos: quem é Mago hoje
  continua Mago, recebe os pontos do nível dele e a barra sugerida.
- Saem do kit do jogador: **Jato d'Água** (os arquivos ficam; um mob pode usar), `v2_test_zone`, e `mud_pool` como
  skill (continua como efeito da reação).

## 10. Balanço

### 10.1 Calculadora (C3)
`python -m forge lab calc`: lê os JSON das skills, os ranks e uma build de referência (pontos por nível). Simula a
rotação ideal, sem mob, respeitando recarga, recarga global (12 ticks), mana e regeneração. Para cada nível dá:
- dano sustentado (60 s) e pico (10 s gastando as recargas);
- tempo até secar a mana;
- fatia de cada skill no dano;
- com e sem combos.

Roda em segundos: os números das seções 4 e 6 são ajustados por ela antes de ir para o laboratório.
Feita na C3 (`art/forge/lab/calc.py`): build em `art/forge/lab/builds/mage.json`, números propostos em
`art/forge/lab/propostas/mage.json` (`--proposta mage`); registro na seção 13.

### 10.2 Metas
- **Nenhuma skill acima de ~40% do dano** da luta (o laboratório já mede por conjuração).
- **Mana:** as metas da seção 4.
- **Trocar de elemento rende mais que repetir:** a rotação com combos dá claramente mais que o spam da melhor skill
  sozinha.
- **Alcance:** a regra da seção 6.3.
- Vida dos mobs e duração de luta: **não são meta desta reforma**.

### 10.3 Laboratório (C6)
- O personagem de referência passa a ser o **Mago com build por nível** (pontos de skill distribuídos, como hoje os
  de atributo em `art/forge/lab/personagens/`). O "Elementalista com o kit básico inteiro" de hoje sai.
- O cérebro do bot aprende: segurar para carregar (Lança de Pedra), Bolha como defesa, trocar de elemento para
  combar (Esmagar depois da Bolha ou do Tremor; Incêndio depois da Bola de Fogo), cargas.
- Relatório com as metas da 10.2 por mob e por nível.

## 11. Fases

| Fase | O quê | Pronto quando |
|---|---|---|
| **C0** | Esta spec | aprovada pelo usuário |
| **C1** | Motor: Aprendiz, pontos de skill, ranks no JSON, árvore e pré-requisitos, Poder Mágico, mana nova em JSON, barra do jogador, comandos de teste (dar pontos, trocar classe, resetar) | JSON validado, log limpo |
| **C2** | HUD: tela da árvore, barra montável, dicas, HUD de combate | navegável no jogo |
| **C3** | Calculadora | números das seções 4 e 6 calibrados |
| **C4** | Skills que já existem: Projétil, Explosão e Barreira com ranks e repintura branca/rúnica; Lança de Pedra refeita (segurar); Tremor com ranks | uma por vez, pela `/forge-skill` |
| **C5** | Skills novas: Piscar, Bola de Fogo, Bolha d'Água, Lâmina de Vento, Redemoinho; passivas; estados Queimando e No ar; reações Incêndio e Esmagar | uma por vez, pela `/forge-skill` |
| **C6** | Laboratório com o Mago novo (bot, referência por nível, relatório) e ajuste pela calculadora | metas da 10.2 |
| **C7** | Quests: Aprendiz 1–5 e quest de classe do Mago (pelo `/quest`); evolução no 20 como esqueleto | jogável do nível 1 ao 20 |

Depois: **Elementalista** (santuários, gelo, trovão, gravidade) e **Arcanista**, cada um com a sua seção aqui, um de
cada vez. A F5 do laboratório (o laço dos mobs) volta depois da C6.

## 12. Decisões e pendências

Decidido em 2026-12-20 (respostas do usuário à C0):
1. Entrada na 2ª classe: Tremor 1 ou Redemoinho 1 (Elementalista); Projétil 5 + Piscar 1 (Arcanista).
2. Gastar todos os pontos do Mago antes de evoluir.
3. Queimando é estado próprio.

Pendente:
4. ~~Os quatro mobs com `follow_range` 9–10~~: decidido em 2026-12-22, regra na seção 6.3.

## 13. Registro das fases

### C1: o motor (2026-12-20, Java sem compilar)

**Feito:**
- **Aprendiz:** `class/novice.json`, o novo `ClassDefinition.DEFAULT`. Evolui para o Mago no nível 5 (sem
  pré-requisito; a quest vem na C7). Save sem classe gravada continua Mago (`LEGACY_DEFAULT`).
- **Classe com árvore:** `ClassDefinition` ganhou `trees` e `evolutions` (classe, nível, `any_of` de grupos de
  pré-requisito). `class/mage.json` aponta para `skill_tree/mage.json` e evolui para Elementalista (Tremor 1 ou
  Redemoinho 1) e Arcanista (Projétil 5 + Piscar 1) no 20. Classe **sem** `trees` (as do laboratório e o
  Elementalista de hoje) continua com a barra fixa do JSON, rank 1, como antes.
- **Pontos e ranks do jogador:** `player/SkillProgress.java`, salvo dentro do `PlayerStats` (campo `skills`): nível
  em que os pontos começaram, pontos extras, rank de cada skill e a barra de 9 slots. Pontos livres = 3 × (nível −
  nível da classe base + 1) + extras − soma dos ranks (nada de contador de gastos que possa desencontrar). Os 3 por
  nível estão em `combat/default.json` (`skill_points_per_level`). Save de Mago antigo ganha os pontos desde o
  nível 1.
- **Ranks no JSON da skill:** `skill/SkillRanks.java` (Java) e `art/forge/fx/v2/ranks.py` (forja), a mesma conta.
  O carregador gera uma definição completa por rank; o resto do código recebe a skill já no rank do jogador
  (`Skills.get(id, rank)`). Caminho errado ou tabela do tamanho errado recusa a skill (log do /reload) e reprova na
  QA da forja.
- **Árvore e regras:** `skill/SkillTree.java` (`skill_tree/*.json`, lido em modo estrito; nó de skill que ainda não
  existe fica "em construção") e `skill/SkillTrees.java` (aprender, pré-requisitos, trava por flag, reset, barra,
  passivas, o que a evolução pede). A skill ativa aprendida entra no primeiro slot vazio da barra.
- **Passivas:** skill com `"passive": {"stats": {...}}` e sem `phases`; os números somam no personagem enquanto
  aprendida (`PlayerStats.setPassives`).
- **Poder Mágico:** `magic_power` deixou de ser "% a mais no dano mágico" (o passo 3 do `DamagePipeline` saiu) e
  virou o valor de que as skills dão uma porcentagem (`"power"` no `Amount`). A INT dá 2 por ponto
  (`attribute/intelligence.json`); o cajado do Véu continua com 15, agora em pontos. A ficha do item mostra sem %.
- **Mana:** `mana_regen` virou número do personagem (base 1/s + 0,2/s por INT, em combate); fora de combate (5 s sem
  levar dano, causar dano ou conjurar) vezes 3 (`combat/default.json`, `out_of_combat`). Saiu a regra fixa de 3% da
  mana máxima por segundo.
- **Concentração (base):** `cast_interrupt_threshold` (% da vida máxima) decide se um golpe interrompe; hoje é 0 para
  todo mundo, a passiva sobe.
- **Projétil Arcano:** o primeiro bloco `ranks` (máx. 5, alcance 6 → 14), pela forja (`arcane_bolt.py`). Dano, custo e
  recarga ficam para a C4.
- **Comandos** (GM): `/oldstories skill tree | points [add n] | learn <id> [vezes] | reset | bar <slot> [id] | second <slot> [id]` e
  `/oldstories class evolve <classe>` (confere nível, pontos gastos e pré-requisitos, como a quest fará).
- **Laboratório:** bot em classe com árvore aprende a barra sugerida no rank 1 (`SkillTrees.labLoadout`), para os lotes
  seguirem iguais até a C6. A F4 continua na classe Elementalista sem árvore.

**Desvios e efeitos colaterais:**
- O multiplicador de % do cajado (+15% no dano mágico) sumiu: as skills de hoje ainda usam `base` + `per_int` e
  ficam ~13% mais fracas até migrarem para `power` na C4.
- A mana em combate regenera menos (o Elementalista de referência do laboratório com INT 10: ~3/s, antes ~5/s) e
  mais fora de combate. É a direção da spec, mas muda os lotes do laboratório.
- Explosão, Barreira, Lança de Pedra e Tremor ainda têm rank máximo 1: a Explosão pede Projétil 2 (alcançável), mas o
  Piscar pede Explosão 3 e o Tremor pede Lança de Pedra 5, que só existem depois da C4. As cinco skills novas
  aparecem "em construção" até a C5.

**Roteiro de teste no jogo:**
1. `/reload` sem erro de skill, classe ou árvore no log (e o aviso de erro de dados não aparece para o op).
2. Personagem novo: nasce Aprendiz, sem barra de combate. `/oldstories setlevel 5` e `/oldstories class evolve
   oldstories:mage`: vira Mago com 3 pontos (`/oldstories skill points`).
3. `/oldstories skill tree`: lista os 12 nós, o que falta para cada um e os "em construção".
4. `/oldstories skill learn oldstories:arcane_bolt`: entra no slot 1 e funciona no modo de combate. Subir até 3 com
   pontos extras (`/oldstories skill points add 10`) e ver o alcance crescer (6, 8, 10 blocos).
5. `/oldstories skill learn oldstories:arcane_blast` sem o Projétil: recusa. Com o Projétil em 1: aprende (pedia 2 até
   2026-12-25).
6. `/oldstories skill bar 5 oldstories:arcane_bolt`: muda de slot. `/oldstories skill reset`: devolve tudo e a barra
   esvazia.
7. `/oldstories class evolve oldstories:elementalist`: recusa (nível 20, pontos livres, Tremor ou Redemoinho).
8. Save antigo de Mago: entra Mago, com 3 × nível pontos livres e a barra vazia até aprender.
9. Mana: em combate enche devagar; parado 5 s, enche ~3× mais rápido.
10. Laboratório: um lote curto do Elementalista e um com `oldstories:mage` rodam como antes (o bot do Mago tem
    Projétil, Explosão e Barreira).

### C2: a tela da árvore (2026-12-21, Java sem compilar)

> A tela mudou em 2026-12-30: hoje é a página Skills do caderno (`client/notebook/SkillsScreen.java`; `INTERFACE_COMBATE.md`, T6).
> As regras da árvore abaixo continuam valendo.

**Feito:**
- **Aba Skills na janela do K:** o K já abria a ficha do personagem, então a árvore virou a segunda aba da mesma
  janela (`client/screen/SkillTreeScreen.java`, abas em `CharacterTabs.java`). O K abre a última aba usada; há uma
  tecla própria "Árvore de skills", sem tecla de fábrica (Opções > Controles). K de novo fecha.
- **Nós:** caixa com o ícone (apagado enquanto não aprendida), bolinhas de rank embaixo, moldura dupla para passiva,
  "?" para skill em construção, cadeado para trava de quest. Cor da borda: dourada no rank máximo, amarela quando dá
  para subir agora, verde-água aprendida, cinza escuro trancada. Linhas dos pré-requisitos (douradas quando
  cumpridas), com o rank pedido escrito quando passa de 1. Sem abas (2026-12-22): zoom e arraste; mais de uma árvore, empilhadas.
- **Gastar ponto:** clique escolhe o nó; o botão "Aprender (1 ponto)" / "Subir ao rank N" gasta. Essa é a
  confirmação. Quando não dá, o rodapé diz o porquê (o mesmo texto do servidor).
- **Dica do nó:** descrição; mana e recarga (atual → próximo rank); os números do `ranks.values` com rótulo (o último
  pedaço do caminho, pelas chaves `skill.oldstories.value.*`); o próximo marco com a nota; pré-requisitos em verde ou
  vermelho; trava; "Combina com".
- **Barra montável:** arrastar um nó aprendido da árvore para os slots 1–9; arrastar entre slots troca; largar fora
  ou botão direito tira. Fica salva no jogador (a barra da C1).
- **Aviso no HUD:** "+3 de skill (K)" ao lado do aviso de pontos de atributo.
- **Estados no corpo dos mobs** (`status_fx/<id>.json`, para todo estado da tag `#oldstories:visual`). A fileira de ícones
  em cima do mob saiu em 2026-12-30, a pedido do usuário; só a Armadura rachada tem um, solto (`StatusIconRenderer`).
- **Rede:** o servidor monta a árvore pronta (`SkillTrees.treeView` → `SyncSkillTreePayload`) e manda ao entrar, a cada
  /reload, a cada recálculo do personagem (nível, classe, rank, reset), ao mexer na barra e quando a tela abre. O
  cliente só pede (`SkillTreeActionPayload`: aprender, barra, pedir de novo); o servidor confere tudo. Protocolo 21.
- **Dados novos:** `ranks.notes` (o texto de cada marco; Java, `ranks.py` e aviso na QA quando falta) e, no nó da
  árvore, `name` (o nome enquanto a skill não existe) e `combos` (as linhas "Combina com"). `skill_tree/mage.json` já
  tem os nomes das sete skills que faltam e os combos da seção 6.2.

**Desvios:**
- **Cargas no ícone e barra de carga da Lança de Pedra ficam para a C4:** o motor de cargas e o "segurar para
  carregar" nascem com essas skills; a HUD entra junto.
- **Estado novo** precisa de ícone (`textures/mob_effect/`, para a tecla acesa e os estados do jogador), de visual no corpo
  (`status_fx()` na forja de efeitos) e de entrar na tag `#oldstories:visual`.

**Roteiro de teste no jogo** (depois do roteiro da C1):
1. K abre a janela; as abas Personagem e Skills trocam; K fecha. A janela cabe inteira na escala de interface
   automática.
2. Aprendiz na aba Skills: "Aprendiz ainda não tem skills: a classe vem no nível 5."
3. Mago no nível 5: 12 nós, linhas a partir do Projétil, sete com "?" (em construção), "Pontos de skill: 3" e
   "+3 de skill (K)" no HUD.
4. Passar o mouse no Projétil: descrição, "No rank 1:", mana, alcance 6. Clicar e "Aprender": rank 1, entra no slot 1
   da barra; a dica passa a mostrar "Alcance (blocos): 6 → 8".
5. Clicar na Explosão com o Projétil em 1: o rodapé diz "Precisa de Projétil Arcano no rank 2" e o botão fica apagado;
   a linha até ela está cinza e com "2".
6. Arrastar o Projétil para o slot 5; arrastar do 5 para o 2; botão direito no 2 esvazia. No modo de combate (H) a
   barra segue a da tela.
7. `/oldstories skill reset` com a tela aberta: tudo volta e a barra esvazia.
8. Estados no corpo: `/effect give @e[type=!player,distance=..10] oldstories:wet 20` perto de um mob. Ele pinga e fica
   azulado, e volta ao normal quando o efeito acaba. Com `oldstories:muddy` junto, fica sujo também. Nada em cima da cabeça.

### C3: a calculadora (2026-12-21)

**Feito:** `python -m forge lab calc [--build mage] [--proposta mage] [--niveis 5,10,15,20] [--alvos 3] [--abrir]`
(`art/forge/lab/calc.py`, testes em `tests/test_calc.py`). Roda em ~2 s e escreve a página
`art/forge/out/lab/calc/<build>-<proposta>/index.html` (tabela por nível, fatias, gráfico da mana) e o `resumo.txt`.
- **Personagem igual ao do jogo:** a mesma conta do `CharacterStats` (base, por nível, por ponto de atributo,
  equipamento, passivas, tetos) com o personagem de referência do laboratório (`personagens/mage.json`: 2/3 dos
  pontos em INT, cajado do Véu). Nível 5: INT 9, Poder Mágico 19 (33 na escala velha), mana 154, +2,8/s. Nível 20: INT 39, 40 (93), 439, +8,8/s.
- **Skills lidas do JSON no rank da build** (os ranks pela conta da forja, `ranks.py`): dano de cada acerto (as
  formas do `Amount`: `base`, `per_int`, `per`, `power`), quantos acertos o mesmo alvo leva (`every`, `until`,
  `hit_interval`, como o `SkillRun`), conjuração (com a velocidade de conjuração), recarga, mana, estados que deixa.
- **Rotação ideal tick a tick:** solta a skill pronta e pagável de maior dano esperado; recarga global de 12 ticks; a
  Barreira gira na recarga (gasta mana, como a seção 4 pede: "todas as skills na recarga"); o Piscar é situacional e
  fica fora. Com combos, as reações (`reaction/*.json` e as da proposta) somam o dano delas e a rotação prepara o
  estado.
- **Saída por nível:** pico (10 s), luta (60 s), regime (300–600 s, só a regeneração), tempo até secar, fatias,
  spam de cada skill sozinha, com e sem combos, e as metas da 10.2 como avisos (a fatia de 40% só com 3 skills de
  dano ou mais: com 2, uma passa de 50% sempre).
- **Proposta:** `propostas/<classe>.json` troca os números do JSON só na conta (por rank, em segundos e `power`),
  inclusive de skills que ainda não existem e de reações novas. É por ela que a C4 e a C5 chegam com os números já
  calibrados.
- **Build de referência** (`builds/mage.json`): a ordem dos pontos; a entrada que não dá é pulada. Com os números de
  hoje sobram 40 pontos no nível 20 (quase tudo com rank máximo 1 ou em construção).

**O que a calculadora diz do Mago de hoje** (números do JSON): o Projétil faz 64–82% do dano, a rotação não passa
do spam dele, a mana seca em 18 s no nível 5 e nunca mais do nível 15 em diante (é o achado do laboratório, agora em
segundos). "Hoje" na tabela abaixo é esse Mago, com a Barreira girando na recarga.

**Proposta calibrada** (`propostas/mage.json`, rank 1 → rank 5; `power` = % do Poder Mágico):

| Skill | Dano | Mana | Recarga | Conjuração | Deixa / outros |
|---|---|---|---|---|---|
| Projétil Arcano | 40 → 44 → 48 → 49 → 52 % | 7 → 7 → 8 → 8 → 9 | 2 → 1.9 → 1.8 → 1.8 → 1.8 s | — |  |
| Barreira Arcana | — | 25 → 25 → 24 → 23 → 22 | 15 → 14 → 13 → 12 → 12 s | — | escudo |
| Explosão Arcana | 35 → 38 → 41 → 42 → 44 % área + 35 → 38 → 41 → 42 → 44 % área | 14 → 14 → 15 → 15 → 16 | 7 → 6.5 → 6 → 6 → 6 s | 0.5 s |  |
| Piscar | — | 40 → 36 → 32 → 28 → 25 | 20 → 18 → 16 → 14 → 12 s | — |  |
| Lança de Pedra | 110 → 120 → 130 → 133 → 140 % | 14 → 15 → 16 → 17 → 18 | 4 → 4 → 3.5 → 3.5 → 3.5 s | 1 s |  |
| Tremor | 170 → 190 → 210 → 216 → 230 % área | 32 → 34 → 36 → 38 → 40 | 12 → 12 → 11 → 11 → 11 s | 1 s | airborne 1 s |
| Bola de Fogo | 90 → 97 → 104 → 106 → 111 % área + 8 → 9 → 10 → 10 → 11 % × 4 área | 16 → 17 → 19 → 20 → 22 | 5 s | 0.75 s | burning 4 s |
| Bolha d'Água | 40 → 45 → 50 → 52 → 55 % área | 18 | 10 → 9.5 → 9 → 9 → 9 s | — | airborne 2 → 2.25 → 2.5 → 2.75 → 3 s, wet 8 s |
| Lâmina de Vento | 40 → 44 → 48 → 49 → 52 % | 7 → 7 → 8 → 8 → 8 | 1.5 s | — |  |
| Redemoinho | 12 → 13 → 14 → 14 → 15 % × 8 → 9 → 10 → 11 → 12 área | 35 → 36 → 37 → 38 → 40 | 18 → 17 → 16 → 16 → 16 s | 0.5 s | airborne 4 s |
| Fluxo de Mana | — | — | — | — | mana_regen 0.4 → 0.8 → 1.2 → 1.6 → 2 |
| Concentração | — | — | — | — | cast_interrupt_threshold 3 → 6 → 9 → 12 → 15, cast_speed 2 → 4 → 6 → 8 → 10 |
| ↳ Incêndio (burning + wind) | 36 % área | — | — | — | consome o estado |
| ↳ Esmagar (airborne + earth) | 60 % | — | — | — | consome o estado |

Estados: `airborne` = No ar, `burning` = Queimando, `wet` = Molhado. O Projétil perde o spam pela recarga própria
(2 → 1,8 s) e pela mana (7 → 9); a seção 6.1 falava em 50 → 70% de dano, ficou 40 → 52% para ele não passar de
40% da luta a partir do nível 9.

**Fim baixado (decisão do usuário, 2026-12-21):** a primeira proposta deixava o nível 20 em 117/s (hoje 79/s). Nos
ranks 4 e 5 o dano agora sobe pouco (30% e 50% do passo de antes) e a recarga para no valor do rank 3: esses ranks
dão mais marco, alcance, duração e raio (C4 e C5 decidem qual, skill por skill). Combos a 60% (Incêndio 36%,
Esmagar 60%). Mesmo com os ranks 4–5 sem dano nenhum, o nível 20 não desce de ~94/s: o que sobra acima de hoje vem
de ter a árvore inteira (mais skills com recarga girando), não dos ranks.

Resultado (um alvo, build de referência):

| Nível | Luta 60 s (hoje) | Luta 60 s (proposta) | Regime (proposta) | Seca em (meta) | Maior fatia |
|---|---|---|---|---|---|
| 5 | 14,4/s | 9,5/s | 5,3/s | 35 s (20–30) | Projétil e Lança, 2 skills |
| 6 | | 12,5/s | 7,5/s | 26 s (20–30) | Projétil 57% |
| 8 | | 19,3/s | 11,9/s | 22 s (20–30) | Projétil 49% |
| 10 | 37,0/s | 28,1/s | 17,0/s | 27 s (20–30) | Projétil 33% |
| 12 | | 40,0/s | 22,9/s | 28 s (25–36) | Projétil 23% |
| 15 | 60,9/s | 61,1/s | 38,0/s | 40 s (32–45) | Lança 22% |
| 20 | 78,7/s | 99,7/s | 60,9/s | 51 s (45–60) | Bola de Fogo 22%; combos 12% |

O Mago de hoje no nível 20 tem regime de 83/s (a mana nunca seca); a proposta, 61/s. A rotação passa do spam da
melhor skill em todo nível. Com 3 alvos (`--alvos 3`), a luta do nível 20 vai a 220/s (Bola de Fogo, Tremor e
Explosão crescem; Projétil e Lança não).

**Decidido:** baixar o fim (acima). **Para o usuário decidir:**
1. **Ainda mais baixo no 20?** Só cortando as skills que chegam tarde (Tremor, Redemoinho, Bola de Fogo) ou os combos,
   não os ranks.
2. **O Projétil como tapa-buraco nos níveis 6–8** (49–57% do dano): no começo o kit é curto e ele é a única skill de
   recarga curta. Aceitar a meta dos 40% a partir do nível 9, ou subir Lança e Explosão no rank 1?
3. **A proposta como base da C4 e da C5:** os números vão para os `ranks` de cada skill pela `/forge-skill` e depois o
   laboratório (C6) confere contra os mobs.

### C4: as skills que já existem (começou em 2026-12-21; uma por vez, pela `/forge-skill`)

**Projétil Arcano** (instalado 2026-12-21, Java sem compilar; ficha `art/forge/fichas/skill_arcane_bolt.md`):
- **Repintura:** seta rúnica branca com sombra lilás (paleta da família arcana decidida com o usuário: branco +
  violeta pálido, sem azul). Voo: a runa girando, fio fino, glifos no caminho. Acerto: carimbo rúnico no plano e
  lascas. Rank 5: lascas ao atravessar. Rank 3+: uma runa orbitando a mão enquanto as cargas estão cheias.
- **Números** (proposta da C3, por rank): dano 40 → 52% do Poder Mágico, mana 7 → 9, recarga 2,0 → 1,8 s, alcance
  6 → 14; marcos com nota (rank 3: 2 cargas; rank 5: atravessa 1). **Velocidade 0,9 bloco/tick** (era 1,4: o usuário
  pediu, rápido demais para o olho). Som mais grave (`arcane` com `soft=1`, pedido do usuário).
- **Motor novo:** cargas (`"charges"`, `"charge_fx"`; a recarga enche uma por vez; o mapa de recargas guarda quando
  todas estarão cheias), o número de cargas e o filete de recarga no ícone da barra, atravessar (`"pierce"`,
  `"fx_pierce"` no projétil), giro na camada `light`.
- **Efeitos colaterais:** o kit do bot do laboratório lê `power` (senão o Projétil valia zero para ele); a Explosão e
  a Barreira seguem com a paleta e o som antigos (`arcane_legacy.py`) até a vez delas. O Elementalista de hoje (barra
  fixa, sem árvore) usa o Projétil no rank 1: 7 de mana, 2 s de recarga, mais lento; os lotes do laboratório mudam.

**Roteiro de teste do Projétil:**
1. `/reload`: log sem erro de skill; `/oldstories skill list` mostra `oldstories:arcane_bolt (V2)`; `/osfx list` mostra
   os cinco efeitos (`arcane_bolt_cast`, `_flight`, `_impact`, `_pierce`, `_charge`).
2. Mago com o Projétil no rank 1, zumbis a 4–6 blocos: a runa girando dá para seguir com o olho; carimbo no plano
   atingido; ~13 de dano com INT 9 e o cajado (40% de 33); 7 de mana; ícone escuro por 2 s.
3. `/oldstories skill points add 10` e aprender até o rank 3: o ícone mostra **2**; dois tiros seguidos: 0, vermelho;
   um filete lilás enche e a carga volta em 1,8 s. Com as duas cheias e o modo de combate ligado, a runa pequena dá a
   volta na altura da mão (F5); some no tiro.
4. Rank 5: dois zumbis em fila a ~6 blocos: o primeiro solta lascas e o tiro acerta o segundo; o alcance chega a 14.
5. A dica da árvore (C2): "Dano (% do Poder Mágico): 40 → 44", "Alcance (blocos): 6 → 8", "Marco no rank 3: Duas
   cargas...".
6. O som: disparo e acerto graves, sem tinido agudo; `/osfx qualidade baixa`: runa, fio e carimbo ficam.


**Explosão Arcana** (instalada 2026-12-21, Java sem compilar; ficha `art/forge/fichas/skill_arcane_blast.md`):
- **Repintura:** um **selo rúnico** no chão com o traço do carimbo do Projétil.
  - **Conjuração (a telegrafia):** o selo abre no raio exato e a faixa de runas gira.
  - **Pulso:** o selo se parte, e as rachaduras e as lascas rúnicas correm até a borda e pairam lá.
  - **Eco (0,6 s):** as lascas voltam e o selo se fecha num clarão branco.

  A mecânica é a de antes: pulso empurra, eco puxa.
- **Números** (proposta da C3, por rank): dois golpes de 35 → 44% do Poder Mágico, mana 14 → 16, recarga 7 → 6 s.
- **Marcos, todos com nota:**
  - **Rank 3:** o pulso empurra mais (`max_speed` 0,8) e o eco quase não puxa.
  - **Ranks 4 e 5:** raio 4,5 e 5 (o fim baixado dá área, não dano).
  - **Rank 5:** Lento II por 1,5 s em quem o pulso pegou.
- **Som:** `soft=1`, grave, sem o tilintar de experiência do eco.
- **Motor novo:** `phases.<fase>.radius` (`SkillTimeline.Phase`, `SkillRun`), para o selo da telegrafia acompanhar o raio
  por rank. Os eventos `fx` já aceitavam `radius`.
- **Forja:** `compose seq` mostra a skill inteira com som (vários efeitos no seu tick).
- **Efeitos colaterais:**
  - **Barreira:** o círculo e a lavagem antigos foram para o `arcane_legacy.py`; a Barreira os lê de lá, sem mudança.
  - **Elementalista de hoje:** usa a Explosão no rank 1, com o dano em `power` (antes 3 + 0,6 por INT).

**Roteiro de teste da Explosão:**
1. **Carregar:** `/reload` sem erro de skill (o campo `radius` novo nas fases); `/osfx list` mostra `arcane_blast_cast`,
   `_pulse` e `_echo`.
2. **Rank 1:** Mago com Projétil 1 aprende a Explosão: 14 de mana e 7 s de recarga.
3. **A skill inteira:** com zumbis e porcos em volta, a ordem esperada é:
   - **Conjuração:** 0,5 s de selo lilás abrindo no chão, que se vê de fora.
   - **Pulso:** o selo estala, as lascas correm até a borda e os mobs são empurrados com ~35% do Poder Mágico de dano.
   - **Eco, 0,6 s depois:** as lascas voltam, os mobs são puxados de leve, levam o segundo golpe, e o selo fecha
     branco.
4. **Rank 3:** o empurrão joga mais longe, e o eco não traz de volta quem saiu.
5. **Ranks 4 e 5:** o selo abre maior e bate com a área (um mob a 4,4 blocos é pego no rank 4; a 4,9, no rank 5).
   No rank 5, os empurrados ficam lentos por ~1,5 s.
6. **Leitura e som:** `/osfx qualidade baixa` mantém o selo, as lascas e os anéis. De noite brilha sem estourar.
   O som é grave, sem tinido.

### C5: as skills novas (começou em 2026-12-22; uma por vez, pela `/forge-skill`)

**Lâmina de Vento** (instalada 2026-12-22, visual e som aprovados na 3ª prévia; o Java passa no `javac`, sem teste no jogo;
ficha `art/forge/fichas/skill_wind_blade.md`):
- **Motor:** `pierce_falloff` e `knockback` no projétil (padrão 0: as outras skills não mudam).
- **Mobs:** a perseguição e a coleira novas da seção 6.3, para todos.
- **Ícone:** `skill_wind_blade`, com a moldura nova `vento` (para as skills de ar).

**Roteiro de teste:**
1. **Carregar:** jogo reiniciado (Java e sons novos), log sem erro de skill ou de mob.
2. **Aprender:** Mago com Projétil 1; `/oldstories skill points add 10` e `/oldstories skill learn oldstories:wind_blade`.
3. **Fila:** quatro mobs em linha: um tiro corta os quatro, com o dano caindo (100, 80, 64, 51%); em paredes, para e se abre.
4. **Primeira pessoa e som:** a lâmina se lê saindo da mão, sem tapar a mira; som de rajada, sem metal nem tapa.
5. **Rank 3:** empurra. **Rank 5:** o dano é igual em toda a fila e chega a 16 blocos.
6. **Perseguição:** `mud_boar` ferido a 16 blocos vem até você. Afastar-se mais de 32 dele, ou puxá-lo mais de 32 além da
   zona: desiste, cura e volta, sem perder vida no caminho.
7. **Sem ferir:** um bandido que só viu você ainda larga ao passar do `follow_range` dele.

**Queimando e Incêndio** (instalados 2026-12-22, a pedido do usuário, antes da Bola de Fogo; ícone = a 1ª versão, preferida pelo usuário; no corpo só línguas e fumaça na pele do modelo (forma `body`), sem anel ("parece um buff"); aguarda teste no jogo; módulo
`art/forge/fx/skills/wildfire.py`):
- **Queimando** (`oldstories:burning`, `effect/BurningEffect.java`): dano mágico a cada segundo. O nível n vale n% do Poder
  Mágico de quem pôs: a Bola de Fogo escolhe o seu pelo `amplifier` (8 a 11% = 7 a 10) por 80 ticks. Molhado ou mergulho
  apaga; chuva não. Chamas no corpo e tinta laranja.
- **Incêndio** (`reaction/wildfire.json` → skill `wildfire`): qualquer golpe de ar em quem está Queimando consome o estado e, 3
  ticks depois, dá 36% do Poder Mágico em 3 blocos e deixa Queimando por 1,2 s. É menos que a recarga da Lâmina (1,5 s) de
  propósito: sem isso a Lâmina sozinha mantinha o fogo para sempre.
- **Tipo de dano** `oldstories:burn`: mágico, sem empurrão e fora da janela de invulnerabilidade (o Incêndio vem 3 ticks depois
  do golpe da Lâmina e o jogo o ignoraria).
- **Falta:** o redemoinho de fogo, com o Redemoinho.
- **Som do corpo em chamas** (2026-12-22): rugido baixo no lugar dos estalos ("ovo no óleo").
- **Visual do Incêndio refeito** (2026-12-22): labaredas do mesmo fogo da Bola no lugar das línguas e paredes 2D; o jogo não mudou.

**Roteiro de teste:** quatro mobs juntos; `/effect give @e[type=!player,distance=..12] oldstories:burning 10 7`. Ver chamas e
o dano por segundo. Lâmina de Vento em um: o fogo salta para os vizinhos num raio de 3 blocos. De novo, sem pôr mais fogo: não
se repete para sempre. Jato d'Água num que queima: apaga.

**Bola de Fogo** (instalada 2026-12-22; visual e som aprovados na 2ª prévia, ícone refeito depois; o Java passa no `javac` e o
JSON no codec, sem teste no jogo; ficha `art/forge/fichas/skill_fireball.md`):
- **Jogo:** 0,75 s de conjuração, a mira trava **ao soltar**, voo de 0,5 a 0,8 s em arco. Estouro de 90 → 111% do Poder Mágico em
  2 → 3 blocos, mais Queimando por 4 s. O chão queima 4% por segundo por 3 s (5 s do rank 3 em diante); no rank 5 o chão também
  põe Queimando.
- **Motor novo (vale para qualquer skill):** `arc` no projétil, fase `land` (começa onde o projétil cai) e `target.lock:
  "release"`. Sem esses campos, nada muda nas outras skills.
- **Decisão:** é fogo puro. Rocha incandescente fica para o Meteoro, skill futura do Elementalista.

**Roteiro de teste:**
1. **Carregar:** jogo reiniciado (Java, sons e item novos), log sem erro de skill nem de efeito; `/osfx list` mostra os cinco
   `fireball_*`.
2. **Aprender:** Mago com Projétil 1; `/oldstories skill points add 10` e `/oldstories skill learn oldstories:fireball`. O ícone
   aparece na árvore e na barra.
3. **Mira:** conjure andando com a mira; a bola vai para onde você olha **ao soltar**, e o círculo aparece nesse momento.
4. **Arco:** por cima de um muro de 2 blocos, acerta quem está atrás. Num corredor de 3 de altura, o arco se achata e não estoura
   no teto logo à frente.
5. **Mob no caminho:** a bola estoura nele, e o fogo fica no chão embaixo. Num mob voando alto, estoura no ar, sem fogo no chão.
6. **Área:** o círculo é a área exata; quem está na borda leva o estouro e fica Queimando.
7. **Combo:** Lâmina de Vento em quem está Queimando faz o Incêndio.
8. **Ranks:** no 3, o chão dura 5 s; no 5, quem só pisa no chão depois do estouro também fica Queimando.
9. **Leitura e som:** primeira pessoa (a bola na mão não tapa a mira), `/osfx qualidade baixa`, `/osfx claroes reduzir`; nenhum estalo.

**Linha de Ley e Enxame Rúnico** (instalados 2026-12-25; fichas `skill_ley_line.md` e `skill_rune_swarm.md`; compila com `javac`, sem teste no jogo):
- **Árvore:** Linha de Ley exige Projétil 3; Enxame Rúnico exige Explosão Arcana 1. Nenhum entra na barra sozinho.
- **Calculadora** (`--build mage_arcano`, nível 20): 67/s com um alvo e 133/s com três. O build elemental faz 118/s com um alvo, 92/s sem os combos: o arcano
  fica atrás no alvo único. Com três alvos a Linha de Ley faz 47% do dano (meta: até 40%). Números da ficha mantidos até o teste no jogo.

**Roteiro de teste:**
1. Jogo reiniciado, log sem erro de skill nem de efeito. `/oldstories skill points add 20`, aprender as duas e pôr na barra.
2. **Linha de Ley:** riscar uma fila de zumbis reto, em curva e na vertical; câmera parada (corte de 4 blocos atravessado); mob atrás de outro; perto de
   parede e do chão; levar dano riscando (corta e não cobra mana). Rank 3: Lento II. Rank 5: segundo corte.
3. **Enxame:** um, três e cinco mobs; correndo de costas; alvo que morre no caminho (rank 3 procura outro); alvo atrás de parede; sem ninguém na mira;
   levar dano na conjuração (as setas somem); rank 5, a última maior e com o dobro do dano.
4. **Com outro jogador:** ele vê a runa e a linha pronta, mas não o risco; vê todas as setas.
