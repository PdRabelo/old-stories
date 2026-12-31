# Laboratório de combate: conta, jogador falso, arena, cérebro e o laço de melhoria

> Especificação para um agente implementador. Escrita em 2026-12-18, depois de cinco rodadas de discussão com o
> usuário. Leia o documento inteiro antes de mexer em código. As decisões da seção 1 não se rediscutem: se uma
> delas parecer errada, reporte ao usuário.
>
> **Produto final:** um motor que testa o combate de qualquer mob sem o usuário entrar no jogo. Ele mede bugs,
> justiça, ritmo e agência; diz por que cada problema acontece; e um agente fecha o laço: mede, diagnostica, corrige
> e mede de novo, até o mob cumprir o seu contrato ou precisar de uma decisão de design do usuário. No fim, o motor
> entra na `/forge`, para todo mob novo nascer testado. Cada fase entrega uma parte usável, mas o objetivo é o motor
> inteiro com o laço funcionando.
>
> **Leitura prévia:**
> - `docs/CAMPEAO_REFORMA.md`: a R0 (telemetria e depuração) e a decisão D4, que já é um contrato.
> - `art/forge/mobcheck.py`: o validador atual do JSON de mob.
> - Java: `entity/BossTelemetry.java`, `entity/GeoRpgMob.java` (impactos: `applyPush`, `reachShort`, `inArc`),
>   `skill/SkillManager.java`, `client/ClientKeys.java` (a esquiva).
> - Regras de combate: `data/oldstories/oldstories/combat/default.json`.
> - Tabelas de mobs: `docs/BESTIARIO.md` (coluna Papel = patamar) e `docs/CAMPINA_MOBS.md` (coluna da lição de
>   cada luta).
> - `docs/FORJA_MOBS_V3.md`: marchas e velocidade.

### Como usar este documento (para o agente implementador)

- **Ordem:** siga as fases da seção 11, na ordem. Cada fase tem um portão, e a fase seguinte não começa sem ele.
  Uma fase pode levar mais de uma sessão. As sessões andam em linha: o paralelismo é da CPU (muitas lutas ao mesmo
  tempo), não de sessões.
- **Registro:** ao fim de cada sessão, registre o que foi feito na seção "Feito", no fim deste arquivo, com os
  desvios e o porquê.
- **Fonte de verdade técnica:**
  - fontes decompilados do Minecraft e do NeoForge em
    `~/.gradle/caches/neoformruntime/intermediate_results/sourcesWithNeoForge_*_output.zip`;
  - o código do mod;
  - para o que o jogo de fato faz, o próprio jogo rodando.

  O que este documento chama de "conferido" saiu dessas fontes. O que não foi conferido está marcado **verificar**.
- **Exceção à regra de não compilar** (aprovada em 2026-12-18), só neste laboratório:
  - o agente compila e roda o servidor de laboratório sem tela;
  - o agente roda o cliente sozinho apenas para a suíte de conformidade (seção 4.8), quando o corpo do bot ou a
    versão do jogo mudar.

  Os testes de jogo continuam com o usuário.
- **Regras do projeto que continuam valendo:**
  - commit só quando o usuário pedir (`CLAUDE.md`);
  - padrões em JSON, nunca fixos no Java;
  - textos em pt-br;
  - guardrails enxutos: erro só para o que o agente não enxerga, o resto é aviso;
  - prévias e relatórios numa página HTML local aberta no navegador, nunca num serviço externo.

---

## 0. Contexto

### 0.1 O problema

O usuário vê três coisas:
- bugs de combate, de pathing e de navegação dos mobs em terreno com desnível;
- lutas sem bug, mas chatas ou sem acontecimento;
- o Ceifador de Restolho tirando o jogador do alcance dos próprios golpes.

São muitos mobs, e ele não tem tempo de testar todos à mão. As lutas do Campeão Caído (ainda em reforma) e do
Ceifador estão **ruins hoje**: são as primeiras âncoras de calibração.

### 0.2 O que já existe

- **Frame data no JSON do mob** (`model.attacks`):
  - `length_ticks`, `cooldown_ticks`, `weight`, `min_range` e `max_range`;
  - `turn_speed`, `lunges` (`tick`, `forward`, `aim`);
  - `hits` (`tick`, `damage`, `reach`, `arc`, `knockback`, `lift`, `lock_ticks`, `aoe`, `push`);
  - mais `spacing`, `phases`, `abilities` (ex.: `ground_slam`) e o kit de chefe (`boss`).
- **`BossTelemetry`:** só para chefes e lacaios. Conta, golpe a golpe, o desfecho de cada impacto: acertou, ou
  errou por alcance, arco, visão, zona segura ou esquiva.
- **`BossDebug`:** o modo de depuração no jogo.
- **`mobcheck`:** valida o JSON pelos codecs do Java. Avisa quando o `max_range` passa do alcance do primeiro impacto.
- **`gameTestServer`:** configurado no `build.gradle`, mas sem nenhum teste registrado.
- **Classes:** só o Elementalista e o Mago. O ataque físico de hoje (`PhysicalAttack`) é o clique do vanilla com
  números do mod. A futura classe corpo a corpo será de ação, não vanilla.

### 0.3 A sonda do Ceifador (2026-12-18)

Foi feita com um script descartável fora do repositório, com a física do motor do jogo, chão plano de grama e o
jogador sem apertar tecla. A distância de partida é a do alcance de cada golpe.

| Golpe | `knockback` do JSON | Empurrão real | O jogador voa | Consequência |
|---|---|---|---|---|
| `reap`, o mais sorteado (peso 3) | 0,8 e lift 0,2 | 1,0 | cerca de 6 blocos e cai a uns 8 do mob | fora de todos os alcances; o maior é o gancho, até 7 |
| `whirl`, impacto 2 | 0,9 e lift 0,2 | 1,1 | cerca de 6,5 blocos | idem |
| `kick` | 0,35 | 0,55 | cerca de 3 blocos e cai a uns 4 | a emenda planejada (`spacing.next: reap`) pede de 1,2 a 2,6: nunca fecha |
| `reap_double`, impacto 1 | 0,05 ("quase nada") | 0,25 | cerca de 1 bloco | — |

- **O empurrão escondido (conferido):** todo impacto de `hits` chama `victim.hurt(damageSources().mobAttack(...))`.
  Dentro do `hurt()`, o motor aplica `knockback(0.4)` a partir do atacante, porque o dano `mob_attack` não tem a tag
  `minecraft:no_knockback`. Depois o `applyPush` do mod chama `knockback(k)`, que corta pela metade a velocidade
  anterior e soma `k`. Na mesma direção, o empurrão real é **0,2 + k**. Isso vale para todos os mobs da forja.
- **A perseguição:** o Ceifador persegue a cerca de 3,6 blocos/s (velocidade 0,24 × perseguição 1,2). O jogador anda a
  4,32 e corre a 5,61.
- **O efeito somado:** depois de cada reap, há uns 2 s em que nada acontece. Quem anda de costas só é alcançado pelo
  gancho.

> **Correção da F2 (2026-12-18, conferida no jogo):** a sonda acima e a conta da F1 aplicavam o golpe direto na
> velocidade do jogador. No jogo, o golpe mexe na velocidade do "fantasma" do servidor, e o corpo do cliente só a
> recebe 2 ticks depois, já com um passo de atrito (seção 4.1). O reap joga o jogador parado a **3,04 blocos**, não
> 6; o chute a 1,42. Com isso, a emenda chute → reap fecha em 100% e o reap deixa o alvo no alcance do gancho. Os
> números da tabela ficam como registro do erro; a conta atual (F1 corrigida) é a da seção "Feito".

**Decisão D13:** o Ceifador não é consertado à mão. Ele é o caso-piloto do laço (F5).

---

## 1. Decisões tomadas com o usuário (não rediscutir)

- **D1. O produto final é o motor completo, com laço e feedback de melhoria.** Nenhuma fase é um fim em si.
- **D2. O motor do jogo é o simulador.**
  - As lutas rodam no servidor do Minecraft sem tela, com o código real do mod.
  - Não existe simulador à parte. Reescrever o `GeoRpgMob`, o pathing e a colisão testaria a cópia, e os bugs moram
    justamente aí.
  - Nenhum LLM controla um cliente ou decide a cada tick: quem luta é código. O agente fica um nível acima, lendo
    resumos.
- **D3. Vanilla não é referência de design.**
  - A régua é a coerência do mod consigo mesmo e o contrato de cada mob.
  - O motor do jogo (gravidade, atrito, como um empurrão soma com outro, o 0,4 do `hurt()`) só importa porque é ele
    que executa os números do mod.
  - A conta (camada 0) tem de **prever o que o jogo faz**, e o juiz é o próprio jogo. Se o mod mudar uma regra do
    motor, a conta muda junto.
- **D4. A fidelidade do jogador falso é pré-requisito.** Se o corpo não passar na suíte de conformidade, nada que
  dependa dele começa.
- **D5. Dano zero não é sinal de luta ruim.**
  - Um jogador mais forte, muito habilidoso ou de uma classe boa naquela situação pode sair ileso, e isso é esperado.
  - O laboratório mede a agência do mob (as ameaças que ele cria) e se as decisões do jogador importam.
  - Dano só entra como teto para o novato no nível certo e como ameaça mínima contra o bot inerte.
  - Trapaça é uma política de pouca habilidade que tira do mob a capacidade de agir, não "o jogador não tomou dano".
- **D6. Ainda não existe classe corpo a corpo.** A futura será de ação, não vanilla. O laboratório opera com esse gap
  (seção 6.9):
  - a metade defensiva da luta é universal e é testada inteira com o mago;
  - a metade ofensiva é medida só com o mago, marcada assim, e o laço não a otimiza sozinho;
  - as janelas de ataque são medidas sem classe;
  - uma sonda corpo a corpo paramétrica gera curvas informativas.
- **D7. A referência do usuário (as gravações dele) é só bônus.**
  - O projeto não depende dela.
  - Os níveis do cérebro vêm de limites humanos da literatura, em faixas.
  - Toda conclusão passa por análise de sensibilidade.
  - As gravações, quando vierem, só estreitam as faixas.
- **D8. A exceção à regra de não compilar** é a descrita em "Como usar".
- **D9. O agente não maquia o mob para passar no teste.**
  - Ele não tira nem amansa golpe da assinatura.
  - Não muda o patamar nem a lição do mob.
  - Não muda o contrato: isso é só com o usuário.
  - Métrica não é nota a maximizar (é a lição do inspetor da Mesa).
- **D10. Lógica de jogo que roda no cliente fica em código comum,** chamado pelo cliente e pelo bot. Hoje só o impulso
  da esquiva viola isso. A classe corpo a corpo precisa nascer com essa regra.
- **D11. Cada mob tem um contrato.** Os padrões ficam por patamar, num JSON. Os números iniciais são chute e se
  calibram com o usuário. O D4 do Campeão (2 a 3 mortes aprendendo, 4 a 6 minutos, fase 3 a mais perigosa) já é um
  contrato.
- **D12. O laboratório é para teste,** então pode ser pesado. No jogo normal, a telemetria e o gravador só existem
  quando ligados na configuração.
- **D13. O Ceifador é o piloto** (seção 0.3).

---

## 2. Arquitetura

```
   ficha + JSON do mob                 contrato (padrão do patamar + o do mob)
          │                                        │
  Camada 0: A CONTA (Python, segundos) ────────────┤  quadros de cada golpe, checagens de coerência
          │                                        │
  Camada 1: A ARENA (servidor de laboratório)      │
     mob(s) reais  ×  BotPlayer (o corpo) ← o cérebro (percepção, memória, decisão, motor)
          │   telemetria em JSONL                  │
  Camada 2: MÉTRICAS + RELATÓRIO (Python) ─────────┘  página HTML + resumo curto para o agente
          │
  Camada 3: O LAÇO (skill do agente) → correção no JSON ou no Java → volta à camada 0
```

| Onde | O quê |
|---|---|
| `art/forge/lab/` (Python, `python -m forge lab <comando>`) | `fisica.py` (o motor do jogo em conta), `quadros.py` (frame data), `conta.py` (checagens), `contrato.py`, `metricas.py`, `relatorio.py` (página), `lote.py` (monta os lotes e chama o servidor), `conformidade.py`, `busca.py` (F6) |
| `art/forge/lab/contratos/` | `patamares.json` (padrões) e `<mob>.json` (o que o mob sobrescreve) |
| `art/forge/lab/arenas/`, `roteiros/`, `personagens/`, `kits/` | descrições de arena, roteiros de teclas, personagem de referência por classe e nível, dicas de uso das skills |
| `com.oldstories.lab` (Java) | `BotPlayer`, `BotConnection`, `InputFrame`, `corpo/ClientInputPort`, `cerebro/*`, `arena/*`, `LabRunner`, `LabCommands` |
| `com.oldstories.lab.telemetria` | `CombatRecorder` (todo mob e todo jogador); a `BossTelemetry` continua e passa a sair dele |
| `com.oldstories.combat.DodgeImpulse` | o impulso da esquiva em código comum (D10) |
| `com.oldstories.client.lab` | `ConformanceRunner` (roteiro no cliente real) e `Gravador` |
| `build.gradle` | run `labServer` (pasta `run-lab/`, sem tela) e run `labClient` (pasta `run-lab-cliente/`, só para a conformidade). As pastas do usuário (`run/` e `run-server/`) não são tocadas. |
| saídas | telemetria em `run-lab/oldstories/lab/<lote>/`; páginas em `art/forge/out/lab/` |

---

## 3. Camada 0: a conta (F1)

### 3.1 O motor do jogo em conta (`fisica.py`)

Tudo conferido no código do NeoForge 21.1 (MC 1.21.1). Cada regra vira uma função com teste.

- **Empurrão** (`LivingEntity.knockback(s, x, z)`): primeiro `s ← s × (1 − resistência a empurrão)`. Depois a
  velocidade fica `(v.x/2 − dir.x·s, noChão ? min(0,4; v.y/2 + s) : v.y, v.z/2 − dir.z·s)`.
- **O empurrão do dano:** o `hurt()` aplica `knockback(0.4)` a partir do atacante, salvo com `no_knockback`. Depois
  vem o `applyPush` do mod (`push`: frente, para fora ou de lado) e o `lift` somado ao `v.y`.
- **O fantasma (conferido no jogo na F2):** tudo isso acontece na velocidade que o *servidor* tem do jogador, a de um
  fantasma sem teclas (~0 na horizontal, `-0,0784` em pé). No fim do tick, o fantasma anda um passo de física
  (atrito pelo estado de antes, gravidade). No tick seguinte, o `ServerEntity` manda essa velocidade ao cliente
  (quantizada em 1/8000), e ela **substitui** a do corpo a partir do tick t + 2. Na conta: `fisica.recebido()`,
  `ATRASO_EMPURRAO = 2`; a resistência do personagem base é 1% (VIT 1).
- **Passo de física** (`travel`, por tick):
  - O atrito é `f = noChão ? atrito_do_bloco × 0,91 : 0,91`, decidido com o estado de antes do passo. Na grama,
    `0,6 × 0,91 = 0,546`.
  - Na ordem: anda `v`, multiplica `v.x` e `v.z` por `f`, e calcula `v.y ← (v.y − 0,08) × 0,98`.
  - Componentes abaixo de 0,003 viram 0.
- **Andar do mob:** a aceleração é `0,98 × speed²`, com `speed = atributo × modificador` (o MoveControl usa
  `zza = speed`). No chão de atrito 0,6, a velocidade final é de cerca de `43,2 × speed²` blocos/s (bate com a
  calibração da FORJA_MOBS_V3).
- **Andar do jogador:** a aceleração é `0,98 × atributo` (entrada de tamanho 1). Isso dá 4,317 blocos/s com 0,1 e
  5,612 correndo (+30%). No ar, a aceleração é 0,02, ou 0,026 correndo.
- **Pulo** (`jumpFromGround`): `v.y = jump_power` (0,42 por padrão, altura de 1,2522). Correndo, soma 0,2 na direção
  do olhar.
- **Esquiva** (`ClientKeys.tryDodge`):
  - impulso horizontal de `speed × (1 + dodge_distance/100)` na direção das teclas, ou para trás sem tecla;
  - `v.y = 0,15` no chão, ou mantém o `v.y` no ar;
  - invulnerável por `invulnerable_ticks`, com recarga de `cooldown_ticks`;
  - o custo e a fadiga vêm do `combat/default.json`.
- **Degrau:** atributo `step_height` (0,6 no jogador; o mob tem o dele).
- **Fora da conta:** relevo complexo, pathing e IA. Esses ficam com a arena.

### 3.2 Os quadros de cada golpe (`quadros.py`)

Para cada golpe de `model.attacks`, `abilities`, fases e kit de chefe:
- **preparo:** ticks até o primeiro impacto;
- **impactos ativos**, com as janelas;
- **recuperação:** `length_ticks` menos o último impacto;
- **recarga;**
- **alcance real de cada impacto:** a caixa do mob mais o `reach`, contra a caixa do alvo, como em `reachShort`;
- **arco;**
- **avanço do mob:** `lunges` e o movimento de chefe;
- **giro durante o golpe:** `turn_speed` e `lock_ticks`;
- **o que o impacto faz com o alvo:** a trajetória do empurrão, com o ponto e o tick do pouso.

O kit de chefe (`boss.moves`, perigos) tem cobertura parcial na F1 (golpes e perigos simples). O resto vai para a
arena e fica marcado no relatório.

### 3.3 Checagens de coerência (`conta.py`)

A régua é o próprio mod (D3). Toda checagem é **aviso**. Só continua erro o que o `mobcheck` já trata como erro.

| | Checagem | Como se calcula |
|---|---|---|
| C1 | Emenda fecha | Para cada emenda declarada (`spacing.next`, combos, emendas do chefe), toma uma faixa de posições iniciais do alvo dentro do alcance do golpe A. Aplica o empurrão de A. Verifica se, no tick em que B pode impactar (com a aproximação do mob se B tiver avanço), o alvo está no alcance de B. Resultado: % de casos que fecham. |
| C2 | Ejeção | Golpe que deixa o alvo fora de todos os alcances do mob por mais de N ticks. Soma por minuto, ponderada pelos pesos: é o ar morto teórico. |
| C3 | Perseguição | Velocidade de perseguição contra o andar e o correr do jogador. Se for menor que o andar, lista os golpes que fecham distância e quanto cobrem (alcance, recarga). |
| C4 | Preparo contra reação | Preparo de cada golpe, em ms, contra as faixas de reação dos níveis (seção 6.7) e o atraso padrão. Avisa quando um golpe tem preparo abaixo do mínimo do contrato e dano acima do limite. |
| C5 | Escapabilidade | Impacto: existe resposta (esquiva em alguma direção que sai do volume nos ticks de invulnerabilidade, ou sair andando dentro do preparo)? Sequência: dois impactos que pedem duas esquivas mais próximas que a recarga e sem saída andando são inescapáveis. Conta também o custo e a fadiga da stamina. |
| C6 | Ameaça teórica | Dano por minuto contra um alvo parado (pesos, recargas, faixas de distância) e o tempo para matar o personagem de referência. |
| C7 | Kit alcançável | Cada golpe tem condição real de sair (faixas, fases, `trigger_range`)? Existem buracos de distância em que o mob só anda? |
| C8 | Caixa contra vão | Altura e largura do mob contra os vãos típicos de onde ele nasce (copa de árvore, porta). O Ceifador tem 2,7 de altura. |
| C9 | Lição possível | A lição do `CAMPINA_MOBS.md` vira uma hipótese geométrica. Exemplo: "atrás dele na fase 1" exige que os golpes da fase 1 deixem as costas fora do arco. |
| C10 | Golpe e lâmina (com a forja, opcional) | Impacto num tick em que o osso da arma está longe do alcance declarado. |

### 3.4 Saída

- `python -m forge lab conta <mob|todos>` gera a página do bestiário (um cartão por mob, com os avisos e os quadros
  de cada golpe) e um resumo em texto.
- O `python -m forge check` passa a mostrar os avisos da conta.

---

## 4. O corpo: `BotPlayer` (F2)

### 4.1 O que o código do jogo mostra (conferido)

- **A física do jogador já roda no servidor.** O `ServerPlayer.doTick()` chama `Player.tick()` →
  `LivingEntity.aiStep()` → `travel()`. No servidor, `Entity.isControlledByLocalInstance()` devolve `isEffectiveAi()`,
  que é verdadeiro.
- **O que torna o cliente dono do movimento** é o `ServerGamePacketListenerImpl.tick()`: depois do `doTick()`, ele faz
  `absMoveTo(firstGoodX, firstGoodY, firstGoodZ)`, a posição do último pacote do cliente.
- **Por isso o servidor tem um "fantasma"** (conferido na F2): o `doTick()` roda com `xxa = zza = 0` (o servidor não
  recebe as teclas) e a posição volta à do cliente. A velocidade do fantasma é a que os golpes leem e mudam
  (`knockback` corta a velocidade *dele* pela metade). O cliente só recebe velocidade quando `hurtMarked` (no
  `ServerEntity.sendChanges` do tick seguinte, depois de um passo do fantasma). Consequência: rodar o `doTick()` com as
  teclas, como esta seção previa, dava um corpo errado no primeiro empurrão. O desenho da 4.3 mudou.
- **A ordem do tick** (`MinecraftServer.tickChildren`):
  1. os mundos (mobs e o `ServerPlayer.tick()` leve);
  2. a rede (`doTick` dos jogadores);
  3. a lista de jogadores.

  Os pacotes do cliente são processados entre um tick e outro.
- **O `FakePlayer` do NeoForge não serve:** `isInvulnerableTo` devolve sempre verdadeiro, `die` e `tick` são vazios.
- **O GameTest do vanilla** (`makeMockServerPlayerInLevel`) cria um `ServerPlayer` com uma `Connection` de
  `EmbeddedChannel` e o coloca com `PlayerList.placeNewPlayer`. Assim os eventos de login disparam.
- **Só no cliente, no vanilla:** a parte de entrada do `LocalPlayer.aiStep`:
  - teclas viram impulso;
  - agachar (atributo `sneaking_speed`);
  - usar item multiplica por 0,2;
  - pulo automático;
  - `moveTowardsClosestSpace`;
  - regras de começar e parar de correr: impulso, fome, colisão horizontal, água.

  O `LocalPlayer.serverAiStep` copia `leftImpulse`, `forwardImpulse` e `jumping` para `xxa`, `zza` e `jumping`.
- **Só no cliente, no mod:** o impulso da esquiva (`ClientKeys.tryDodge`).
- **O resto do combate do jogador já é do servidor:**
  - `UseSkillPayload` leva só o slot;
  - a mira é `Caster.look() = getLookAngle()` no servidor;
  - `SkillManager.tryUse` e `tryDodge` são os pontos de entrada.

### 4.2 A classe

- `BotPlayer extends ServerPlayer`, com um `GameProfile` de nome `lab-<n>` e UUID tirado da semente.
- Entra por `PlayerList.placeNewPlayer(conexão falsa, bot, CommonListenerCookie.createInitial(perfil, false))`. Os
  eventos de login do mod (`PlayerStatsEvents`, `SkillEvents`, `QuestEvents`...) montam classe, atributos e skills
  como montam para uma pessoa.
- A conexão é uma `Connection(SERVERBOUND)` sobre `EmbeddedChannel`. Os pacotes de saída são descartados, ou
  guardados para a percepção (ex.: o início da animação de um golpe).
- **Verificar:** que o `ServerConnectionListener` não tica essa conexão, para nada chamar o `absMoveTo` de volta.
- Não sobrescreve `isInvulnerableTo`, `die` nem `tick` como o `FakePlayer`. `isFakePlayer()` fica falso.
  **Verificar** se algum sistema do mod ou do NeoForge ignora "fake player".

### 4.3 O passo do corpo, a cada tick

O bot refaz as três partes do jogo real, cada uma na fase em que ela acontece (desenho trocado na F2, ver 4.1):

1. **A, a rede do servidor** (`ServerTickEvent.Post`, onde o `ServerConnectionListener` tica as conexões): o
   `ServerGamePacketListenerImpl.tick()` real do bot. Fantasma (o `doTick()` sem teclas, com toda a lógica de jogador
   do servidor), volta à posição do cliente, keep-alive.
2. **B, o tick do cliente** (`ServerTickEvent.Pre`, antes dos mundos):
   - recebe os pacotes que o cliente teria recebido (velocidade, teleporte, explosão, atributos, keep-alive,
     `SyncStatsPayload`), guardados pela `BotConnection`;
   - troca para o estado do corpo (velocidade, chão, colisões, pose, olho na água) e de volta no fim;
   - o `ClientTickEvent.Pre` do mod: rotação, modo de combate, esquiva (`DodgeImpulse`, com a stamina e o
     `dodge_distance` que o cliente conhece), skill;
   - a entrada (`ClientInputPort`: porta de `KeyboardInput.tick` e do começo de `LocalPlayer.aiStep`) e a física do
     corpo: estado de fluido, olho na água, nado, bloco de pulo, `travel`, pose e o empurrão de contato dos mobs (o
     ramo de cliente do `pushEntities`);
   - lê os atributos como o cliente os conhece (os pacotes de atributo e a corrida local) e as regras que só o
     `LocalPlayer` tem (`isHorizontalCollisionMinor`, `isUnderWater`, `isCrouching`).
3. **C, os pacotes do cliente** (logo depois do B): o que o cliente mandou entra pelos handlers reais do servidor
   (`handleMovePlayer`, `handlePlayerCommand`, `handleAcceptTeleportPacket`, `handleKeepAlive`) ou pelos mesmos pontos
   que os payloads do mod chamam (`SkillManager.tryUse`, `tryDodge`, `CombatMode.setActive`), na ordem em que o cliente
   os mandaria. O `tryUse` vê a rotação do pacote anterior, como no jogo.

### 4.4 Atrasos de rede

O parâmetro `ping_ms` controla duas filas:
- a da entrada: o `InputFrame` chega com atraso;
- a da mudança de velocidade feita pelo servidor (empurrão, puxão, marcada por `hurtMarked`): ela chega ao corpo com
  atraso, e enquanto isso o corpo segue com a velocidade anterior, como o cliente real.

O padrão é o atraso do cliente local, medido na suíte de conformidade: **0 tick** (1794 de 1842 quadros chegaram ao
servidor no mesmo tick; 48, todos numa passada, chegaram 1 tick depois, por deriva de fase entre os relógios). Ping de
internet é um parâmetro de cenário (`/lab corpo bot <roteiro> ping=N`).

### 4.5 `InputFrame`

`(tick, up, down, left, right, jump, sneak, sprint, yaw, pitch, skill_slot | -1, dodge)`, em JSONL.

O mesmo formato serve para três coisas:
- é o que o cérebro produz;
- é o que o gravador captura de uma pessoa;
- é o que um replay injeta.

Gente e bot ficam trocáveis nesse ponto.

### 4.6 Regra D10 vigiada

O `python -m forge lab conta` também procura no pacote `client` do mod código que mexa no movimento ou no combate
do jogador fora do código comum: `setDeltaMovement`, `input.*`, envio de payload de combate. Achou, dá aviso de
fidelidade.

### 4.7 Velocidade

- O relógio acelera com `ServerTickRateManager.requestGameToSprint` (conferido).
- A F2 mede quantos ticks por segundo o servidor de laboratório roda com 1, 8 e 32 lutas ao mesmo tempo, e registra
  na seção "Feito".
- Se for lento, as alavancas, nesta ordem: menos sementes por célula, lutas mais curtas, vários processos.
- **Medido na F2** (`python -m forge lab velocidade`; arena plana murada, bot parado e curado a cada tick, 2400 ticks):

  | Mob | 1 luta | 8 lutas | 32 lutas |
  |---|---|---|---|
  | Ceifador | 2350 tps (117× o tempo real) | 1117 tps (56×) | 529 tps (26×) |
  | Lobo | 4717 tps (236×) | 1431 tps (72×) | 533 tps (27×) |

  Em segundos de luta por segundo de relógio: 117 → 447 → 847 (Ceifador) e 236 → 572 → 853 (Lobo). Um processo
  satura perto de 850; para mais, vários processos. Com a ressalva da interferência entre lutas (seção 12).

### 4.8 A suíte de conformidade

- **Roteiros** (`art/forge/lab/roteiros/*.json`): uma sequência de `InputFrame`, uma arena e eventos externos. Exemplo
  de evento: "no tick 20, empurrão 0,8 com lift 0,2 vindo de +x". Ele é aplicado pelo mesmo `applyPush` dos mobs, por
  um mob de teste ou por um comando do laboratório.
- **Lista mínima:**
  - andar nas 8 direções;
  - correr, correr pulando, parar de correr ao bater;
  - degrau de 1, escada, laje, queda de 3 e de 5 blocos;
  - esquiva nas 8 direções, no chão e no ar, e esquivas em cadeia (fadiga);
  - empurrão parado, andando contra, no ar e na rampa;
  - conjurar andando (a lentidão de conjuração);
  - água rasa e funda;
  - encontrão com mob;
  - mira de skill (yaw e pitch → direção).
- **Lado real** (run `labClient`; desvio da F2: o cliente entra no **servidor** de laboratório, o mesmo em que o bot
  roda, em vez de um mundo integrado; o servidor é o mesmo código nos dois casos, e assim a arena e a origem são as
  mesmas):
  1. pede a arena ao servidor (`/lab corpo preparar`) e começa com `/lab corpo comecar`;
  2. troca o `player.input` por um `Input` que lê o roteiro e chama o mesmo caminho da tecla de esquiva e do
     `UseSkillPayload`;
  3. grava, a cada tick, a posição, a velocidade e o `onGround` do `LocalPlayer`, mais os eventos do servidor
     integrado;
  4. fecha.

  São uns 2 minutos de janela aberta. **Verificar** se o HeadlessMC (cliente sem tela) serve.
- **Lado bot:** o mesmo roteiro no servidor de laboratório.
- **Comparação** (`conformidade.py`): erro de posição por tick e tick de cada evento. A página mostra as trajetórias
  sobrepostas.
- **Tolerância:**
  - movimento sem evento externo: erro máximo abaixo de 0,01 bloco;
  - eventos (pouso, corrida, esquiva, invulnerabilidade, dano) no mesmo tick, com folga de 1;
  - depois de um empurrão: pouso a até 0,05 bloco.

  Divergência só passa se a causa for conhecida **e** um roteiro de golpe mostrar que ela não muda quem acerta quem.
- **A conta também é conferida:** nos roteiros de chão plano, a previsão da F1 tem de bater com o motor, com erro de
  até 0,05 bloco.
- **Quando rodar:** quando mudar o corpo, o `ClientInputPort`, a esquiva, ou a versão do jogo ou do NeoForge.

---

## 5. A arena e a telemetria (F3)

### 5.1 Servidor de laboratório

O run `labServer` usa um mundo vazio em `run-lab/`. **Verificar** o melhor jeito: preset plano vazio no
`server.properties`, ou um gerador vazio do próprio mod. Ele tem dois modos:
- **lote:** recebe um lote por propriedade de sistema, roda e fecha com um código de saída;
- **servidor:** fica ligado, vigia uma pasta de lotes e usa `/reload` para mudanças que são só de JSON. Assim cada
  volta do laço custa segundos.

O mesmo motor responde ao comando `/lab` no cliente do usuário, para ele assistir a uma luta quando quiser.

**Como assistir (feito na F3):** o atalho `lab` (`tools\lab.cmd`, com `tools\` no PATH do usuário) faz tudo:
`lab tudo` liga o servidor, abre o jogo já entrando nele (run `labWatch`, a pasta `run/` de sempre) e abre a página;
`lab` sozinho lista os comandos. A página (`lab pagina`) é um arquivo local e não precisa de jogo nem de servidor.
Por partes:
1. `cd art` e `python -m forge lab servidor`: liga o servidor de laboratório e fica ligado (Ctrl+C desliga).
2. Abrir o jogo de desenvolvimento (o run `client` de sempre) e entrar em Multijogador → Conexão direta →
   `127.0.0.1:25599`.
3. Quem entra vira espectador (os mobs não o veem) e operador. **Enquanto houver gente no servidor, o relógio fica
   normal** (20 ticks por segundo); sem ninguém, o lote volta a acelerar.
4. Comandos: `/lab luta <mob> [arena] [bot] [semente]` começa uma luta (bots: `inerte`, `parado`, `fujao`,
   `andarilho`); `/lab assistir [n]` leva até ela; `/lab rever <lote> <luta>` roda de novo, igual, uma luta gravada
   (todo defeito da página traz esse comando); `/tick rate 10` deixa em câmera lenta. A barra de ação mostra o
   desfecho de cada impacto ("reap#1: acertou (ameaça)").

### 5.2 Lote

Uma lista de lutas. Cada luta tem:
- o mob;
- a arena;
- o encontro: quantos mobs e onde ficam;
- o bot: corpo, cérebro, nível e personagem;
- a semente;
- a duração máxima;
- o modo, `replay` ou `estatístico`.

### 5.3 Arenas

- **Doze sintéticas,** descritas em JSON (grade de alturas e blocos): plano, degrau de 1, degrau de 2, rampa, borda,
  buraco, pilares, corredor, teto baixo, água rasa, água funda e árvores.
- **Recortes reais:** o relevo onde o mob nasce, num raio de uns 24 blocos, exportado pelo osw ou pela Mesa (ou do
  save, quando o osw não tiver).
- **Espaçamento:** as arenas ficam no mínimo a 2 × `follow_range` uma da outra no mundo (128 blocos por padrão), e o
  alvo de cada mob fica travado no seu bot. Assim as lutas em paralelo não se misturam.

### 5.4 Personagem de referência

Um JSON por classe e nível, com os atributos distribuídos e o equipamento por faixa. O bot recebe esse personagem
pelo caminho normal do jogo: pontos de atributo e equipamento nos slots. O agente propõe na F3, a partir do GDD e do
`EQUIPAMENTO.md`, e o usuário corrige.

**Proposta da F3 (2026-12-18). Em uso desde a F4 nos lotes com cérebro, até o usuário corrigir
(`art/forge/lab/personagens/mage.json`; os lotes da F3 usaram o provisório da conta: nível do mob, pontos sem gastar,
sem equipamento):**
- **Nível:** o do mob (`level` do JSON). O personagem de referência luta com quem é do nível dele.
- **Pontos:** 3 por nível depois do 1 (`StatFormulas.POINTS_PER_LEVEL`), ⅔ em INT e ⅓ em VIT, arredondando para a
  INT. O mago de nível 6 (Ceifador) fica com INT 10 e VIT 5; o de nível 15 (Campeão), INT 28 e VIT 14.
- **Equipamento:** o Galho Retorcido (`gnarled_staff`, tier 1, pede INT 3) e, com INT 15, o Chamuscado (`scorched_staff`, tier 2, pede INT 10).
  Até 2026-12-31 era um só, o Cajado do Véu, com os números do Chamuscado.
  Não há armadura de mago hoje; entra quando existir.
- **Variações para a sensibilidade (6.8):** "canhão de vidro" (tudo em INT) e "resistente" (metade em VIT). O
  veredito que muda entre as três sai "depende do personagem".

### 5.5 Telemetria (`CombatRecorder`)

Um arquivo JSONL por luta.

- **Estado por tick:**
  - posição, velocidade e yaw de cada participante;
  - vida, stamina e mana;
  - o golpe do mob e o tick dele;
  - a navegação do mob: tem caminho, comprimento, destino, chegou, "querendo andar";
  - a intenção do cérebro.
- **Eventos:**
  - início e fim da luta, com o motivo;
  - início de golpe;
  - impacto: desfecho (acertou, alcance, arco, visão, zona segura ou esquiva), quanto faltou, dano e o **vetor do
    empurrão aplicado**;
  - ameaça (seção 5.6);
  - skill usada, com acerto e dano;
  - esquiva;
  - caminho que falhou, alvo perdido, queda com dano;
  - volta para casa, travado (início e fim), troca de fase.

A `BossTelemetry` continua e passa a sair do `CombatRecorder`. No jogo normal, a telemetria só existe se ligada na
configuração (D12).

### 5.6 Ameaça contrafactual

No tick de cada impacto do mob, o laboratório testa o volume do golpe contra a caixa do alvo na posição que ele teria
se tivesse continuado fazendo o que fazia. A simplificação aceita é uma projeção pela velocidade de N ticks antes do
impacto, com N igual ao tempo de reação do nível.
- Se acertaria, conta como **ameaça**.
- Se não acertou de fato, a ameaça foi **respondida**.

### 5.7 Determinismo

- **Sementes:** no sorteio da entidade (`getRandom().setSeed`), no do mundo e nos sorteios do mod.
- **Auditoria:** procurar `Math.random`, `new Random` e `ThreadLocalRandom` no mod e trocar pelo sorteio da entidade.
- **UUID** dos bots tirado da semente.
- **Modo replay:** uma luta por servidor. A mesma semente rodada duas vezes tem de dar telemetria idêntica, ou o
  tick da divergência fica explicado.
- **Modo estatístico:** lutas em paralelo, sem repetição exata. Todo número sai com intervalo de confiança.

### 5.8 Bots sem cérebro

Medem a agência e os bugs do mob sem depender de inteligência:
- **inerte:** parado, não ataca, não esquiva. Mede a ameaça mínima.
- **parado que ataca:** gira e conjura.
- **fujão:** anda de costas ou corre para longe, em linha ou em círculo.
- **andarilho:** percorre pontos da arena.
- **roteiro:** toca `InputFrame` gravados.

### 5.9 Gravador (bônus, D7)

É o mesmo componente da conformidade. No cliente de dev, quando ligado, grava os `InputFrame`, o estado e o recorte
de blocos em volta de cada luta. Toda luta do usuário vira um replay (as teclas dele no corpo do bot, no mesmo chão)
e uma arena nova. **Nenhum portão depende dele.**

---

## 6. O cérebro (F4)

### 6.1 Interface

- `percepção(estado do servidor) → observação`
- `cérebro(observação, memória) → intenção`
- `motor(intenção) → InputFrame`

Cada camada é separada e testável sozinha.

### 6.2 Percepção: só o que a tela mostraria

- **Atraso visual:** a interpolação de entidades do cliente (**verificar** os passos por tipo de entidade) mais
  metade do ping.
- **Campo de visão:** os 70° padrão, com o horizontal pela proporção de 16:9.
- **Oclusão:** pela linha de visão.
- **Fora da tela:** só som, com erro na direção.
- **Telegrafia:** o início da animação do golpe, como o cliente recebe. Cada golpe tem uma **saliência**: a forja
  mede quanto a silhueta se desloca nos primeiros ticks, e golpe pouco saliente é percebido mais tarde.
- **Distância:** estimada com erro proporcional a ela.

### 6.3 Memória

- **novato:** não conhece o mob. Reage a "começou um golpe", sem saber quando vem o impacto.
- **aprende:** estima o tempo de cada golpe pelas lutas anteriores do mesmo lote.
- **decorou:** conhece o frame data do JSON, como um jogador que estudou o mob.
- **oráculo:** lê tudo, até o sorteio do próximo golpe. Só serve para medir o teto, nunca para julgar se a luta é boa.

### 6.4 Decisão por utilidade

A cada 2 a 4 ticks, ou num evento, o cérebro avalia estas opções:
- conjurar a skill k, no alvo, num ponto ou em si;
- ir para uma distância e um ângulo: fugir atirando, colar, rodear, buscar terreno;
- esquivar numa direção;
- esperar;
- recuar para recuperar stamina e mana.

Cada estilo dá pesos diferentes às opções:
- **kiter:** foge e atira;
- **colado:** fica perto;
- **esquivador:** prioriza esquivar;
- **trocador:** aceita golpe para conjurar;
- **punidor:** espera a janela;
- **terreno:** procura degrau e pilar;
- **caótico:** joga aleatório dentro do kit.

As respostas a uma ameaça são esquivar, sair do alcance ou trocar.

### 6.5 Motor: limites humanos

- **Reação:** distribuição lognormal (mediana e dispersão por nível), mais a lei de Hick:
  `RT = a + b·log2(n + 1)`, com `n` = ameaças percebidas ao mesmo tempo.
- **Câmera:** velocidade angular máxima e aceleração.
- **Mira:** erro gaussiano, com σ por nível, que cresce com a velocidade angular do alvo. O tempo para mirar segue a
  lei de Fitts.
- **Tremor** no tempo das teclas: ±1 tick.
- **Erro de execução:** direção errada, esquiva atrasada, tecla dupla.

### 6.6 Kit da classe

- O kit vem do `class/<classe>.json` (`skill_bar`) e do `skill/<id>.json` (custo, recarga, conjuração, linha do
  tempo).
- O uso de cada skill sai da própria definição:
  - **projétil:** mirar com antecipação;
  - **zona:** no chão, sob o mob ou à frente dele;
  - **defesa:** quando há ameaça percebida;
  - **controle:** puxão ou lentidão.
- Dicas manuais em `art/forge/lab/kits/<classe>.json` só se a derivação não bastar.
- A classe corpo a corpo, quando existir, entra com o kit dela e as primitivas de ação novas, na mesma arquitetura.

### 6.7 Níveis: faixas, não valores (D7)

| Faixa inicial (literatura; registrar as fontes em "Feito") | novato | médio | bom |
|---|---|---|---|
| reação (mediana) | 400–500 ms | 280–360 ms | 200–260 ms |
| erro de mira (σ) | 5–8° | 2–4° | 1–2° |
| giro de câmera | 250–350°/s | 400–600°/s | 600–900°/s |
| memória | novato | aprende | decorou |
| erro de execução | 10–20% | 5–10% | 2–4% |

A base é a literatura de fatores humanos: reação simples de cerca de 200–250 ms em adultos, a lei de Hick para a
escolha e a lei de Fitts para a mira. Além desses, existem os níveis **inerte** (seção 5.8) e **oráculo** (seção
6.3).

### 6.8 Sensibilidade

Cada métrica que depende do jogador roda nos extremos e no meio da faixa de cada nível, ou numa amostra de Monte
Carlo dentro da faixa.
- **robusto:** o veredito do contrato não muda dentro da faixa;
- **depende do jogador:** o veredito muda, e o relatório mostra o intervalo.

O laço só age sozinho em cima de veredito robusto.

### 6.9 O gap do corpo a corpo (D6)

- **A janela é medida sem classe:** um trecho em que o mob não ameaça. Fica guardada como duração × distância ×
  direção. Exemplo: "depois do reap, 16 ticks parado, alvo a 8 blocos". A janela é propriedade do mob; se dá para
  aproveitá-la, depende da classe.
- **Sonda corpo a corpo:** não é uma classe. Para cada alcance R e tempo de ataque S, conta quantas janelas por
  minuto seriam aproveitáveis (dá para chegar e atacar dentro dela). O resultado é uma curva, não um veredito.
- **Métricas que dependem de classe** (duração, dificuldade, estratégias) saem marcadas "medido só com o mago" e
  ficam fora da otimização do laço.

### 6.10 Testes do próprio cérebro

- **Ordem dos níveis:** oráculo ≥ bom ≥ médio ≥ novato ≥ inerte no desfecho, em todo mob. Se falhar, o cérebro tem
  bug.
- **Plausibilidade:** nenhum bot sai da faixa humana em reação, giro de câmera ou ações por minuto.
- **Autoconsistência:** contra um golpe de preparo T, a taxa de esquiva do novato tem de bater com a que a
  distribuição de reação dele prevê.
- **Testes de unidade** de cada camada.

---

## 7. Métricas, contrato e relatório (F3 e F4)

### 7.1 Os quatro estados do ritmo

- **Pressão(t):** a soma, sobre os impactos dos próximos 20 ticks, de dano × probabilidade de acertar se o jogador
  ficasse parado, em fração da vida do jogador.
- **Oportunidade(t):** o dano que o bot conseguiria causar nos próximos 20 ticks (skill pronta, no alcance, mana,
  linha de visão), em fração da vida do mob. Sem bot da classe, vale a janela sem classe.
- **Estados:**
  - **perigo:** pressão alta, oportunidade baixa;
  - **janela:** oportunidade alta, pressão baixa;
  - **troca:** as duas altas;
  - **ar morto:** as duas baixas.

  Os limiares se definem na F4 e ficam registrados. **Definidos na F4** (`art/forge/lab/jogador.py`): pressão alta
  quando os impactos que ameaçam o bot nos próximos 20 ticks somam pelo menos 2% da vida dele; oportunidade alta quando
  o kit pode causar algum dano nos próximos 20 ticks (a coluna `oportunidade` da telemetria, calculada no servidor:
  skill pronta a tempo, mana, alcance, linha de visão para projétil, até duas skills na janela, dano nominal). As
  transições de fase do chefe ficam fora da conta.
- **O que se mede:**
  - % do tempo em cada estado;
  - duração média de cada um;
  - trocas de estado por minuto;
  - maior trecho de ar morto, sem contar troca de fase nem transição declarada no contrato.

### 7.2 As demais métricas

- **Agência do mob:**
  - ameaças por minuto;
  - % do tempo querendo agir e podendo;
  - tempo do aggro até a primeira ameaça;
  - ameaça mínima: tempo para matar o bot inerte.
- **Habilidade importa:**
  - dano levado pelo novato ÷ dano levado pelo bom;
  - tempo para matar, por nível;
  - no boss: lutas até a primeira vitória do médio que aprende.
- **Justiça:**
  - dano vindo de golpes com preparo abaixo do mínimo;
  - inescapáveis observados;
  - acerto durante uma esquiva bem cronometrada;
  - golpe que erra quem está parado no alcance (bug).
- **Variedade:**
  - % do kit que sai de fato;
  - maior sequência do mesmo golpe;
  - entropia dos pares de golpes;
  - entropia das posições (só registra).
- **Navegação** (bugs):
  - **travado:** querendo andar e se deslocando menos de 0,05 bloco em 40 ticks;
  - **oscilação:** 3 ou mais inversões de direção em 20 ticks sem motivo da IA;
  - **caminho que falhou** com o alvo alcançável (o bot chegou lá);
  - **queda involuntária;**
  - **volta para casa sob ataque**, um reset explorável;
  - **impasse:** o bot acerta o mob e o mob não ameaça por mais de 10 s. Só é aceito se o contrato declarar a
    resposta do mob.
- **Lição:** a política que segue a lição declarada (ex.: "atrás dele na fase 1") tem de se sair melhor que a que não
  segue. Se não se sai, a lição não existe na luta.

### 7.3 Contrato

Um JSON com:
- **patamar:** o mesmo do `BESTIARIO.md` (comum, elite, mini-boss, boss);
- **lição:** a mesma do `CAMPINA_MOBS.md`;
- **encontro:** sozinho, bando de N, com lacaios;
- **assinatura:** os golpes que não podem sair nem ser amansados;
- **afinidade de classe** (opcional);
- **números** que o mob sobrescreve do patamar.

Padrões iniciais por patamar. **Todos são chute até a calibração.**

| Número | comum | elite | mini-boss | boss | Dá para testar só com o mago? |
|---|---|---|---|---|---|
| Bugs de navegação e golpe que erra parado | 0 | 0 | 0 | 0 | sim |
| Preparo mínimo de golpe que pede reação | 8 ticks | 8 | 10 | 10 | sim |
| Dano máximo de golpe abaixo do preparo mínimo | 8% da vida | 10% | 10% | 10% | sim |
| Sequências inescapáveis | 0 | 0 | 0 | 0 | sim |
| Emendas que fecham | ≥ 90% | ≥ 90% | ≥ 90% | ≥ 90% | sim |
| Ameaça mínima (tempo para matar o inerte) | ≤ 60 s | ≤ 40 s | ≤ 30 s | ≤ 20 s | sim |
| Ameaças por minuto | 6–20 | 8–24 | 10–28 | 10–30 | sim |
| Ar morto: % da luta / maior trecho | ≤ 15% / 3 s | ≤ 12% / 3 s | ≤ 10% / 4 s | ≤ 10% / 4 s | sim |
| Kit usado | ≥ 80% | ≥ 90% | 100% | 100% | sim |
| Máximo do mesmo golpe seguido | 3 | 3 | 2 | 2 | sim |
| Lição funciona | sim | sim | sim | sim | sim |
| Habilidade importa (novato ÷ bom) | ≥ 2× | ≥ 2× | ≥ 3× | ≥ 3× | parcial |
| Teto do novato (vida perdida média / derrota) | ≤ 60% / ≤ 5% | ≤ 80% / ≤ 20% | derrota ≤ 50% | 2 a 3 mortes até vencer (médio que aprende) | parcial |
| Duração (bot médio) | 8–20 s | 25–60 s | 60–150 s | 4–6 min | não |
| Janelas sem classe | registra | registra | registra | registra | registra |

Não há piso de dano em nenhum nível (D5). O bom zerar o dano passa em "habilidade importa".

### 7.4 Relatório

**Página HTML local**, aberta no navegador:
- **selo de fidelidade:** se o corpo está conforme e desde quando; se o cérebro usa faixas da literatura ou N
  gravações;
- **veredito por item do contrato:** robusto ou depende do jogador, com margem;
- **linha do tempo** da luta: estados, golpes, ameaças;
- **replay visto de cima:** posições por tick, com os arcos e alcances dos golpes;
- mapa de calor;
- curva de pressão × oportunidade;
- **tabela por golpe:** quantas vezes saiu, quantas acertou, por que errou, empurrão médio;
- **defeitos com semente,** e o comando `/lab` para assistir no cliente.

**Resumo em texto para o agente,** de até 80 linhas: os itens reprovados por gravidade, cada um com a evidência e a
semente. O agente lê o resumo. Os dados brutos ficam no disco, para quando ele precisar descer.

---

## 8. O laço (F5)

### 8.1 A skill `/lab <mob>`

1. **Conta.** Se a conta reprova algo estrutural, corrige primeiro.
2. **Instala.**
3. **Arena:** roda o lote padrão do patamar.
4. **Métricas e diagnóstico.**
5. **Proposta de correção.**
6. **Aplica.**
7. **Volta ao passo 1.**

O laço para em três casos:
- o contrato passa, com veredito robusto;
- a correção exige decisão de design (assinatura, lição, patamar, Java grande): então para e chama o usuário com o
  diagnóstico;
- passam N voltas sem melhora: então para e relata.

### 8.2 Pode mexer sozinho

- Números do JSON do mob, dentro dos limites do codec e da ficha: alcances, ticks, empurrão, recargas, pesos,
  velocidades.
- Java, só com o motivo escrito.

Correção em mecânica comum (ex.: o empurrão escondido do `hurt()`) roda o bestiário inteiro para conferir regressão.

### 8.3 Não pode

- tirar ou amansar golpe da assinatura;
- mudar a lição ou o patamar;
- mudar o contrato;
- otimizar métrica que depende de classe medida só com o mago.

### 8.4 Contra a maquiagem

Depois de cada correção, o laço confere:
- o kit usado;
- a assinatura viva: os golpes dela saem e ameaçam;
- a lição funcionando;
- a impressão digital do mob (o vetor das métricas de estilo), que não pode mudar além do limite sem motivo escrito.

### 8.5 Registro

Cada volta grava, em `art/forge/out/lab/<mob>/voltas/`: as métricas antes e depois, o diff do JSON e o motivo.

### 8.6 Piloto

O piloto é o Ceifador. O contrato dele sai do padrão de elite, mais:
- lição: "atrás dele na fase 1, fora do alcance na fase 2";
- assinatura: reap e gancho, a confirmar com o usuário no início da F5.

Depois do piloto entra o Campeão, quando a reforma dele chegar no balanço (R9), com o contrato do D4.

---

## 9. A busca (F6)

- **Espaço de busca:** os parâmetros do cérebro, dentro da faixa humana do nível: distância preferida,
  agressividade, limiar de esquiva, prioridade das skills, uso do terreno e padrão de movimento.
- **Método:** MAP-Elites. Uma grade de estilo (distância mantida × agressividade) guarda a melhor política de cada
  célula. O desfecho e a agência do mob são medidos separados.
- **Trapaça:** uma política de nível novato ou médio que derruba a agência do mob (ameaças por minuto abaixo do limiar)
  enquanto causa dano. Fica registrada com semente e replay.
- **Saída:** um mapa de estratégias por mob (a melhor por estilo) e a lista de trapaças. O laço passa a usar essa
  lista.

---

## 10. A forja (F7)

- A ficha da `/forge` ganha a seção **Contrato** (patamar, lição, encontro, assinatura).
- A skill `/forge` ganha a prova de combate:
  - a conta roda quando o comportamento é escrito;
  - depois da instalação, rodam a arena e o laço;
  - o relatório vai anexado à folha de revisão.
- `/lab <mob>` e `/lab todos` servem para varrer o bestiário existente.
- **Paralelismo:** vários servidores de laboratório ao mesmo tempo, um lote cada, limitados pelos núcleos da máquina.
  As sessões do agente continuam em linha.

---

## 11. Fases, portões e o que o usuário vê

| Fase | Entrega | Portão (o agente verifica sozinho) |
|---|---|---|
| F0 | esta spec | o usuário aprova |
| F1 A conta | seção 3; página do bestiário | conta testada contra comportamentos conhecidos do motor; achados da seção 0.3 reaparecem; 19 mobs sem erro do programa |
| F2 O corpo | seção 4 | suíte de conformidade dentro da tolerância; a conta prevê o motor; velocidade medida |
| F3 A arena | seção 5 e as métricas do mob da seção 7 | determinismo no modo replay; lote completo sem quebrar; todo defeito com semente e replay |
| F4 O cérebro | seção 6 e as métricas do jogador da seção 7 | ordem dos níveis, plausibilidade, autoconsistência, métricas com resposta conhecida |
| F5 O laço | seção 8; piloto no Ceifador | contrato do Ceifador passa (robusto), com assinatura e lição vivas, sem regressão no bestiário |
| F6 A busca | seção 9 | todas as trapaças plantadas num mob de teste são achadas |
| F7 A forja | seção 10 | um mob passa pela `/forge` com a prova de combate |

### F1. A conta

- **Pronto quando:**
  - a conta passa nos testes contra comportamentos conhecidos do motor: andar a 4,317 blocos/s com atributo 0,1,
    correr a 5,612, pulo de 1,2522, e as trajetórias de empurrão no chão plano. Ela é conferida de novo contra o
    jogo na F2;
  - os achados do Ceifador da seção 0.3 reaparecem;
  - os 19 mobs passam sem erro do programa;
  - os avisos aparecem no `forge check`.
- **O usuário vê (opcional):** a página do bestiário. Os problemas apontados no Ceifador e no Campeão batem com o que
  ele sente?

### F2. O corpo

- **Pronto quando:**
  - todo roteiro da suíte fica dentro da tolerância da seção 4.8. Nenhuma divergência sem causa; divergência com causa
    só passa se não muda quem acerta quem;
  - a previsão da F1 bate com o motor nos roteiros de chão plano;
  - a velocidade foi medida e registrada;
  - a esquiva está em código comum, e o cliente continua igual para o jogador.
- **O usuário vê (opcional):** a página com as trajetórias sobrepostas (cliente real × bot) e o número de velocidade.
  `/lab corpo <roteiro>` no cliente mostra o bot fazendo os roteiros.

### F3. A arena

- **Pronto quando:**
  - o modo replay é determinístico: a mesma semente duas vezes dá telemetria idêntica, ou a divergência fica
    explicada e sem efeito nos números;
  - o lote completo (19 mobs × 12 arenas × 5 sementes × os 4 bots sem cérebro) roda sem quebrar;
  - todo defeito tem semente e replay, e o agente conferiu uma amostra de cada tipo no replay visto de cima;
  - a telemetria do Ceifador confirma a F1: o empurrão do reap e o ar morto logo depois dele;
  - o personagem de referência foi proposto ao usuário.
- **O usuário vê (opcional):** a página dos defeitos. No cliente,
  `/lab luta <mob> arena=<arena> bot=<bot>` mostra uma luta ao vivo.

### F4. O cérebro

- **Pronto quando:**
  - a ordem dos níveis vale em todos os mobs;
  - os bots ficam dentro da faixa humana;
  - a autoconsistência da esquiva bate;
  - as métricas acertam as respostas conhecidas: um mob de teste que nunca ataca dá 100% de ar morto, e um combo
    inescapável plantado é achado;
  - toda conclusão sai com o selo robusto ou depende do jogador.
- **O usuário vê (opcional):** 5 minutos assistindo o bot médio lutar. "Parece gente jogando?" é a única pergunta desta
  fase que só ele responde, e ela não trava o portão.

### F5. O laço

- **Pronto quando:**
  - o contrato do Ceifador passa com veredito robusto, assinatura e lição vivas;
  - o bestiário inteiro roda sem regressão;
  - as voltas estão registradas.
- **O usuário testa no jogo:** a luta com o Ceifador novo, com a página de antes e depois. É o primeiro teste de jogo
  obrigatório do laboratório.

### F6. A busca

- **Pronto quando:** um mob de teste com defeitos plantados (não sobe degrau de 2, perde o alvo atrás de pilar, volta
  para casa sob ataque) tem todos os defeitos achados, cada trapaça com replay.
- **O usuário vê (opcional):** a lista de trapaças por mob.

### F7. A forja

- **Pronto quando:** um mob, novo ou remake, passa pela `/forge` com a prova de combate, e o relatório está na folha
  de revisão.
- **O usuário testa no jogo:** o mob, como sempre.

**O tempo do usuário:**
- **obrigatório:** aprovar esta spec, jogar o Ceifador (F5) e jogar o primeiro mob forjado com a prova (F7);
- **opcional:** as páginas de cada fase e o gravador.

---

## 12. Riscos e o que verificar

- **Um tick de diferença no empurrão e na interpolação.** Se muda quem acerta golpes com janela, as filas de atraso
  precisam ser exatas. A suíte mede com um roteiro de golpe.
- **Velocidade do servidor de laboratório.** Medida na F2. As alavancas estão na seção 4.7.
- **Login do bot.** Algum sistema do mod pode depender de cliente (sincronia, telas). Verificar no protótipo da F2.
- **Mundo vazio e carregamento de chunks** no servidor de laboratório. Verificar na F2.
- **Fontes de sorteio fora da entidade.** Auditoria na F3. O modo estatístico protege os números.
- **Cérebro irreal.** Protegido pelas faixas, pela sensibilidade, pela plausibilidade e pela ordem dos níveis. O
  desfecho é comparado com as gravações quando existirem.
- **Lutas em paralelo interferem (achado da F2, resolvido na F3).** Causa: chunks que não ticavam entidades. Com o
  relógio acelerado, o carregamento de chunks (outras threads, relógio de parede) fica para trás, e o mob que chega
  num chunk ainda não pronto congela. Os pacotes dos bots ociosos eram o gatilho: só ao confirmar o teleporte o bot
  pede os chunks em volta dele, e a fila cresce. Conserto: as **vagas** de arena seguram os próprios chunks com um
  ticket (`LabArena`), a luta só começa com a vaga pronta, e todo tick confere se o bot e cada mob ticaram (senão a
  luta sai inválida). Depois do conserto, 8 lutas com 24 extras e 32 lutas juntas dão o mesmo que as sozinhas, sem tick
  congelado. Detalhes em "Feito", F3. O interruptor `sem_segurar` de `/lab velocidade` reproduz o problema antigo.
- **Aproximações do corpo ainda não medidas:** o empurrão de contato usa a posição do mob no servidor (o cliente vê o
  mob interpolado, até ~3 ticks atrás); o cliente aplica os dados de entidade que o servidor ecoa (bandeiras de correr,
  nadar, pose) e o bot não; os efeitos (lentidão, pulo) chegam ao cliente por pacote e o bot os vê na hora. Nenhum
  roteiro da suíte mostrou diferença, mas nenhum os isolou. Roteiro de mob andando entra na F3.
- **Custo em tokens.** Quem luta é a CPU; o agente lê só o resumo.
- **Mobs viciados contra o mago.** O laço não otimiza o que depende de classe (D6).
- **Maquiagem.** D9 e a seção 8.4.

## 13. Fora de escopo agora

- **Vários jogadores (bots em grupo) contra chefe:** depois da F7. O formato do lote já permite.
- **Classe corpo a corpo:** quando existir, entra o kit e as primitivas de ação no cérebro, na mesma arquitetura (D6
  e D10).
- **Aprendizado por reforço:** não. A busca em parâmetros basta e é explicável.
- **LLM jogando:** nunca (D2).
- **Rede de verdade (internet):** só o parâmetro de ping.

---

## Feito

### Balanço de combate (2026-12-25)

O laço da F5 virou `python -m forge lab balanco` ([BALANCO_COMBATE.md](BALANCO_COMBATE.md)): builds compráveis na árvore,
as skills do Mago e do Guerreiro, jogo restrito, contrato de desfecho e a página de antes e depois. No bot e na arena
mudou, entre outras coisas: vê raio, feixe, onda e linha no chão como perigo; dobra quina para ver o mob; a parede da
arena tem 14 blocos (o Vigia voava por cima da de 7).

### Chefe com fases e fotógrafo (2026-12-27)
- **`python -m forge lab balanco chefe <mob>`**: a bateria inteira de um chefe (builds, níveis de habilidade, outros níveis, jogador
  de reação perfeita, a luta sem uma peça) e a ficha dele golpe a golpe, com página. Descrita em
  [BALANCO_COMBATE.md](BALANCO_COMBATE.md), seção 9.
- **`python -m forge lab foto campeao_fim`**: o servidor sem tela não vê fita, chat nem barra. Este comando liga o servidor e o cliente de
  laboratório, monta a cena por RCON (`foto.py`, uma função por cena) e o cliente grava o quadro que o jogador vê (`PhotoRunner.java`) em
  `out/lab/foto/`. Abre uma janela do jogo por uns dois minutos.
- **`python -m forge lab foto teclas_luta`** (2026-12-30): aperta cada tecla de luta no cliente de verdade e confere no cliente e no servidor
  (`INTERFACE_COMBATE.md`, seção 10). O pedido com `"medir"` agora traz a tela aberta, o modo, a casa da hotbar, o item em uso e as recargas.
- **`python -m forge lab foto duas_skills`** (2026-12-30): as duas skills por tecla, as teclas que acendem e a barra na árvore. O pedido ganhou `"mouse"` e
  `"arrastar"` (o cursor do jogo, sem mexer no do sistema); `/lab encher` e `/lab esvaziar` põem a mana e o fôlego de todos no máximo ou em zero. Várias
  cenas separadas por vírgula abrem o cliente uma vez só.
- **`python -m forge lab foto lugares,caderno,pagina_teclas`** (2026-12-30): os lugares do inventário, o caderno e a página das teclas. O pedido ganhou `"clique"`,
  `"tecla_tela"` e `"janela"`, e o `"medir"` traz onde está na tela cada coisa que se clica (`caderno`) e a tecla de cada ação (`teclas`). O cliente do
  laboratório passou a abrir em português.
- **`python -m forge lab foto hud`** e **`hud_mago`** (2026-12-30): a HUD de luta no Guerreiro, com a tecla de usar em cada coisa e a oficina; e no Mago, com as janelas
  pequenas e o chefe. As duas juntas: `foto hud,hud_mago`.
  O `"medir"` traz as teclas brilhando (`brilho`) e o verbo da tecla de usar (`usar`).
- **Suíte de conformidade consertada** (2026-12-30): desde a F3 quem entra no laboratório vira espectador (`LoteRunner.onLogin`), e o jogador
  real da suíte voava sem tomar dano. O `/lab corpo preparar` agora o põe em sobrevivência. Conferidos com as teclas novas: esquiva no
  empurrão, água rasa, conjurar andando e as duas miras, todos com erro de corpo de até 0,11 bloco, que vem da skill chegar 2 ticks depois
  por atraso da rede (chegou junto com a posição do mesmo quadro). **Os outros 25 não foram rodados de novo.**

- **`python -m forge lab balanco armas`** e **`balanco compara A B`**: a mesma build com cada arma, e duas linhas de base lado a lado. Seção 10 do
  [BALANCO_COMBATE.md](BALANCO_COMBATE.md).

### F0 (2026-12-18)

Esta spec, aprovada pelo usuário e commitada (`ebffd45`).

### F1, a conta (2026-12-18; portão passou, aguarda a leitura opcional do usuário)

**O que existe agora:**
- **Código** em `art/forge/lab/`:
  - `fisica.py`: o motor em conta;
  - `quadros.py`: a ficha técnica de cada golpe;
  - `conta.py`: as checagens e o simulador de golpe tick a tick;
  - `contrato.py`, com os contratos em `contratos/` (padrões por patamar, piloto do Ceifador, D4 do Campeão,
    Sombra = patamar do chefe);
  - `relatorio.py`: a página e o resumo;
  - `cli.py`: `python -m forge lab conta [<mob> ...] [--abrir]` e `python -m forge lab ficha <mob>`.
- **Testes:** `art/forge/lab/tests/` com 24 testes (`python -m pytest forge/lab/tests`, da pasta art/).
- **`forge check`** mostra os avisos da conta ("aviso lab ..."), sem mudar o resultado do check.
- **Desempenho:** os 19 mobs rodam em ~1,3 s.
- **Saídas:** página em `art/forge/out/lab/conta/index.html`, resumo em `resumo.txt` e todos os achados em
  `achados.json`.

**Portão:**
- **Conta contra comportamentos conhecidos do motor:** andar 4,317 b/s, correr 5,612, pulo de 1,2522 bloco em 12
  ticks, mob a ~43,2 × speed², knockback (metade + força), empurrão do dano 0,2 + k, atrito do primeiro tick, bote
  igual ao `groundTravel`, custo de esquivas em cadeia. Passa.
- **Achados do Ceifador** (seção 0.3) reaparecem e viraram testes.
- **19 mobs** passam sem erro do programa.
- **Avisos** aparecem no check.

**Conferido no código e somado à spec:**
- A invulnerabilidade do motor (`LivingEntity.hurt`): um dano até 10 ticks depois do anterior só entra no que
  passa dele. Se não passar, `hurt` devolve falso: sem dano e sem empurrão nenhum. Se passar, vem o empurrão do mod,
  mas não o do dano.
- As faixas (`min_range`, `max_range`) medem a distância entre as bordas das caixas (`attackGap`).
- O `cooldown_ticks` é uma pausa global depois do golpe. O `recharge_ticks` é a recarga própria do golpe.
- O mob gira para o alvo a `turn_speed` até o primeiro impacto menos o `lock_ticks`. Daí em diante a direção fica
  travada no golpe inteiro.

**Desvios e o porquê:**
- **C0 (novo):** o motor por baixo do golpe. É o empurrão do dano (info) e a invulnerabilidade do motor entre
  impactos (aviso). Ignora os impactos `once`, que são tentativas do mesmo impacto numa corrida.
- **C7 estendido:** a faixa contra o alcance real, com os botes mirados andando de verdade (o `mobcheck` pula os
  botes). Conta também os golpes que saem e erram na luta contra o alvo parado.
- **Simulação de bolso (C6/C7):** o mob luta contra um alvo parado em chão plano (persegue, sorteia por peso, respeita
  recargas, spacing e slam). Dá o tempo para matar, o uso do kit, os golpes que erram e o tempo pronto sem alcance.
- **Fora da geometria da conta (ficam para a arena):**
  - voadores e nadadores;
  - golpes de chefe com `dash`, `dashes`, `leap`, `pillar`, `projectiles`, `fissures`, `iai` ou `line_hits`;
  - respostas da guarda: a faixa não vale para elas.
- **Root motion (`model.root_motion`)** entra no simulador, só a componente para a frente.
- **C10 (golpe × lâmina):** ficou para depois, era opcional.
- **Personagem de referência provisório:** vida base mais por nível, sem VIT nem defesa. O de verdade é da F3.
- **Atraso da tela:** 2 ticks, hipótese até a F2 medir.

**O que a conta achou no bestiário** (54 avisos; a página tem tudo):
- **Invulnerabilidade do motor comendo o segundo impacto** (dano zero e sem o empurrão do dano):
  - mordida dupla do Lobo Corrompido;
  - garra das duas gárgulas;
  - ferrão do Sino-do-Céu;
  - combos do Campeão (`combo_thrust`, `combo_sweep` e os ecos, até 4 impactos seguidos dentro da janela).
- **Golpes que jogam o alvo para fora de todas as faixas do mob:**
  - reap e estaca do Ceifador;
  - `gore` e `rake_ground` do Wendigo;
  - coaxo do Sapo-boi (8,7 blocos, 1,8 s andando de volta);
  - investida do Javali;
  - bote do Lobo Corrompido.
- **Emendas que não fecham:**
  - chute → reap do Ceifador (60%);
  - segundo impacto do `double_rake` do Wendigo (20%);
  - `rising_cut` → combos do Campeão (40%);
  - primeiros impactos dos combos do Campeão (60%).
- **Golpe que sai de longe demais:** o gancho do Ceifador sai até 7 blocos e só acerta até 5,5. Contra o alvo parado,
  metade dos ganchos erra.
- **Persegue abaixo do andar do jogador, sem golpe que feche distância:** Escorpião (3,86 b/s), Espírito de Cristal
  (2,76), Saqueador (4,16) e Arqueiro (3,86). Fugir andando não custa nada.
- **Lição do Ceifador:** "atrás dele na fase 1" esbarra na estaca (360°), e ele gira para o alvo na armação.
- **Riposte do Campeão:** 300 ms de preparo com 14% da vida de referência.
- **Caixa contra vão:** Ceifador (2,7 de altura), Wendigo, Vigia, Espírito e Sombra não passam por porta nem por baixo
  de copa de 2 blocos.
- **Vigia do cliente (D10):** só o impulso da esquiva (`ClientKeys.java:89`), como esperado. A F2 move para código
  comum.

**Próximo:** F2, o corpo (seção 4). Nada do mod foi alterado na F1: o Ceifador continua como piloto (D13), e os
outros achados esperam o laço (F5) ou a decisão do usuário.

> **Corrigido na F2:** os achados de empurrão acima (ejeções, emendas, o voo de 5,88 do reap) vieram de uma conta sem
> o fantasma do servidor. A lista atual está na F2.

### F2, o corpo (2026-12-18; portão passou, com um achado aberto para a F3)

**O que existe agora:**
- **Java** (`com.oldstories.lab`):
  - `corpo/BotPlayer` (o jogador falso: partes A, B e C da seção 4.3), `corpo/BotConnection`,
    `corpo/ClientInputPort`, `corpo/Roteiro`, `corpo/CorpoRun` (arena, personagem, eventos, rastro);
  - `InputFrame`, `LabRunner` (o relógio), `LabCommands` (`/lab`), `LabHooks` (a mira da skill, no
    `SkillManager.tryUse`), `LabMobs`, `SpeedTest`, `Lab`;
  - `combat/DodgeImpulse` (D10): o impulso da esquiva em código comum, chamado pelo `ClientKeys` e pelo bot;
  - `client/lab/ConformanceRunner`: o lado real da suíte;
  - `GeoRpgMob.applyPush` virou estático (o mesmo empurrão nos eventos de golpe dos roteiros);
  - `SkillManager.resetForLab`.
- **Gradle:** runs `labServer` (`run-lab/`, porta 25599, RCON 25598) e `labClient` (`run-lab-cliente/`).
- **Python** (`art/forge/lab/`): `corpo.py` (os 30 roteiros), `servidor.py` (servidor e cliente de laboratório),
  `rcon.py`, `conformidade.py` (comparação e página); `python -m forge lab corpo [--cliente]` e
  `python -m forge lab velocidade`.
- **Saídas:** página `art/forge/out/lab/corpo/index.html` (trajetórias sobrepostas, erro por tick, eventos), rastros
  em `art/forge/out/lab/corpo/rastros/`, `velocidade.jsonl`.
- **O mundo do laboratório é descartável:** o Python apaga `run-lab/lab` a cada vez que liga o servidor. Os bots entram
  sem arquivo de jogador e saem sem deixar.

**Portão:**
- **Suíte de conformidade: 30 de 30 roteiros com erro zero** (cliente real × bot, tick a tick):
  - andar (8 direções, fora dos eixos, girando), pulo, correr, correr pulando, correr contra a parede e raspando a
    parede, agachar até a borda;
  - degrau de 1, escada, laje, quedas de 3 e 5 (com o mesmo dano);
  - esquiva nas 8 direções, no ar e em cadeia (a stamina que o cliente conhece recusa a mesma esquiva nos dois);
  - empurrão parado, fraco, andando contra, correndo, no ar, duplo (o segundo cai na invulnerabilidade nos dois), na
    rampa e dentro da janela da esquiva;
  - conjurar andando (a lentidão chega no mesmo tick), mira em 5 ângulos e girando;
  - água rasa e funda (pose de nado no mesmo tick); encontrão com mob parado.
- **A conta prevê o motor:** o empurrão de 0,8 com lift 0,2 voa 3,0430 no jogo e 3,0432 na conta; o de 0,35, 1,4162
  e 1,4164 (a sobra é a quantização de 1/8000, que a conta agora também faz). Viraram testes (26 testes).
- **Velocidade medida** (4.7).
- **Esquiva em código comum** (`DodgeImpulse`). O cliente continua igual para o jogador: os roteiros de esquiva passam
  pela tecla de verdade do cliente e batem com o bot.

**Conferido no código e no jogo, e somado à spec:**
- **O fantasma do servidor** (4.1, 3.1): o golpe mexe na velocidade dele; o corpo recebe 2 ticks depois, com um passo de
  atrito. Corrige a conta da F1 e a sonda do Ceifador (0.3).
- **O pacote de atributos** sai no intervalo do jogador (a cada 2 ticks): a lentidão de conjurar chega ao cliente um
  tick depois. O bot lê os atributos que o cliente conhece.
- **Regras só do `LocalPlayer`:** a batida "leve" (`isHorizontalCollisionMinor`, até 8° da direção das teclas, não para
  a corrida); `isUnderWater` pelo estado do tick anterior; `isCrouching`.
- **A mira da skill é a do tick anterior:** o pedido de skill chega antes do pacote de movimento do mesmo tick.
  Girando 6° por tick, o Raio Arcano sai a 54° com o mouse em 60°. Vale para o jogador real.
- **Proteção de entrada:** um jogador que acabou de entrar fica 60 ticks sem levar dano
  (`ServerPlayer.spawnInvulnerableTime`); o bot espera esse tempo antes do roteiro.
- **O Ceifador é um espantalho adormecido** (acorda a 7 blocos): a medição de velocidade o põe a 4.

**Desvios e o porquê:**
- **4.3 trocado** (fantasma): o desenho antigo dava um corpo errado no primeiro empurrão.
- **Lado real no servidor de laboratório** (não num mundo integrado): mesma arena, mesma origem, o servidor é o mesmo
  código.
- **`/lab` no mundo do usuário:** a arena vai para o céu (y = 300) e só se lá for tudo ar; a medição de velocidade só
  roda no servidor de laboratório.
- **HeadlessMC:** não foi preciso. O cliente abre a janela uns minutos e fecha sozinho (`--cliente`).

**A conta corrigida no bestiário** (42 avisos, eram 54):
- **Sumiram** (eram do empurrão sem o fantasma): emenda chute → reap (fecha em 100%); reap e estaca do Ceifador
  jogando para fora de tudo (o reap deixa o alvo a 4,9, no alcance do gancho); `gore` e `rake_ground` do Wendigo;
  investida do Javali; bote do Lobo Corrompido.
- **Mudaram:** coaxo do Sapo-boi, 8,7 → 4,8 blocos (ainda fora de tudo); `double_rake` do Wendigo, 20% → 60%.
- **Ficam:** a invulnerabilidade do motor comendo o segundo impacto (Lobo Corrompido, gárgulas, Sino-do-Céu, combos
  do Campeão); perseguição abaixo do andar (Escorpião, Espírito, Saqueador, Arqueiro); o gancho do Ceifador que sai de
  7 e acerta até 5,5; a lição "atrás dele"; caixa contra vão; e, na fase 2 do Ceifador, `reap_double` e `whirl` deixando
  o alvo a ~3,2 sem golpe que alcance.
- **Do servidor de verdade, de graça:** na medição de velocidade, o Ceifador acorda, bate e termina a ~24 blocos do bot
  parado, no limite do `follow_range`. É o ar morto que a F3 vai medir.

**Aberto para a F3:** a interferência entre lutas em paralelo (seção 12). Ela vem antes do modo estatístico.

> **Resolvido na F3:** a interferência eram chunks que não ticavam (seção 12 e F3 abaixo).

### F3, a arena (2026-12-18; portão: ver abaixo)

**O que existe agora:**
- **Java** (`com.oldstories.lab`):
  - `LabArena`: o ticket que segura os chunks de uma arena e as **vagas** de luta (origens fixas, seguras desde que
    a vaga nasce, todas na mesma faixa de expoente do ponto flutuante);
  - `LabTap`: a escuta dentro dos golpes dos mobs (começo de golpe, geometria de cada tick de impacto, desfecho,
    notas "desistiu" e "voltou ao começo"). Ganchos em `GeoRpgMob` (`beginAttack`, `strike`, `reportOpenSweeps`,
    `giveUp`, `resetPhase`), `BossHazards` e `BossMoveRunner`; sem luta ativa, o ouvinte é nulo (D12);
  - `luta/Arena`, `luta/Luta`, `luta/Cerebros` (inerte, parado, fujão, andarilho), `luta/FightRun` (a luta e a
    telemetria), `luta/LoteRunner` (fila, vagas, relógio acelerado, quem assiste);
  - comandos: `/lab lote <nome>`, `/lab luta <mob> [arena] [bot] [semente]`, `/lab rever <lote> <luta>`,
    `/lab assistir [n]`, `/lab cancelar`; `/lab estado` mostra o lote e as vagas.
- **Python** (`art/forge/lab/`): `arenas.py` (as 12 sintéticas; desde 2026-12-25 também `salao_campeao`, a planta do salão do Campeão, que
  `python -m forge lab salao` grava como função do jogo em `data/oldstories/function/teste/`), `lote.py` (montar, rodar, `determinismo`,
  `paralelo_igual`), `metricas.py` (7.2, a parte do mob), `relatorio_arena.py` (página, resumo, métricas por luta);
  `python -m forge lab arena`, `python -m forge lab determinismo`, `python -m forge lab servidor`.
- **Testes:** 36 (`python -m pytest forge/lab/tests`, da pasta art/), 10 novos das métricas com resposta conhecida.
- **Saídas:** `out/lab/lutas/<lote>/<luta>.json.gz` (telemetria colunar), `out/lab/arena/<lote>/index.html` (veredito
  por mob, tabela por golpe, defeitos com o comando de rever e o replay visto de cima), `resumo.txt`, `metricas.json`.

**A interferência (o aberto da F2), achada e consertada:**
- **Causa:** chunk que não tica entidades congela quem está nele. Com o relógio acelerado, o servidor roda centenas
  de ticks por segundo, e o carregamento de chunks (outras threads) anda no relógio de parede. Os pacotes dos bots
  ociosos eram o gatilho: só ao confirmar o teleporte o bot leva o "ingresso" de chunks dele para a arena e pede
  ~170 chunks. Nos casos "sem efeito" da bisseção (só rede, passivos, sem pacotes), o teleporte nunca era confirmado.
- **Prova:** contando os ticks em que o lobo não ticou, 8 lutas + 24 extras davam 500 a 1000 de 2400 ticks
  congelados (golpes 30 a 42); as mesmas lutas sozinhas, 0.
- **Conserto:** cada arena segura os próprios chunks (`LabArena`), a luta só começa com a vaga pronta, e todo tick
  confere se o bot e cada mob ticaram (senão, luta inválida). Depois: 8 + 24 extras dão 53 a 56 golpes, 32 lutas
  juntas dão 52 a 56, nenhum tick congelado. O interruptor `sem_segurar` reproduz o problema antigo.

**Determinismo (5.7), conferido no jogo:**
- **Replay:** a mesma luta 3 vezes na mesma vaga dá telemetria idêntica (Ceifador: 1025 ticks, 179 eventos; Campeão:
  1233 ticks, 301 eventos).
- **Paralelo:** 6 cópias da mesma luta ao mesmo tempo, em vagas diferentes, saem idênticas (Ceifador × parado,
  Lobo × andarilho nos pilares). **O modo estatístico vale o mesmo que a luta sozinha, e toda luta do lote pode ser
  revista igual no jogo.**
- **O que foi preciso** (cada um achado por uma divergência):
  1. ticks aleatórios de bloco desligados no laboratório (`randomTickSpeed 0`): eles gastam o sorteio do mundo;
  2. **paridade do id do mob fixa** (par): o motor só roda a escolha completa de objetivos nos ticks em que
     `tickCount + id` é par (`Mob.serverAiStep`), então a paridade muda o ritmo das decisões;
  3. vagas com x e z entre 16384 e 32768: em expoentes diferentes, somar velocidade à posição arredonda diferente;
  4. a luta só entra em ticks múltiplos de 20 (o bot fica na mesma fase do relógio: a sincronia de atributos vai
     pelo `tickCount` dele);
  5. sementes na entidade, no bot e no sorteio do mundo logo antes do nascimento;
  6. UUID do bot único por luta (o motor recusa a segunda entidade com UUID repetido). O UUID não muda a luta.
- **Auditoria de `Math.random`/`new Random`/`ThreadLocalRandom`:** nenhum no combate (só `ContractBoards`, que usa
  semente própria).

**Bots sem cérebro (5.8):** `inerte`; `parado` (gira para o mob e conjura por prioridade fixa: barreira com meia
vida, explosão a até 3,5, projétil a até 6,5); `fujao` (semente par: corre em círculo em volta do centro; ímpar: olha o
mob e anda na mesma volta com as teclas mais próximas, sem se encurralar); `andarilho` (os pontos da arena em ordem;
pula o que bater; preso 40 ticks, vai para o próximo ponto). O `roteiro` (quadros gravados) fica para quando houver
gravação.

**Encontro:** o jogador chegando no mob. Mob dormente nasce dentro do alcance de acordar, neutro (com temperamento)
dentro do alcance do aviso; os outros a 14 blocos. Se o mob não cabe na distância pedida (Sombra sob o teto baixo),
nasce no ponto da arena e a luta registra.

**Desvios e o porquê:**
- **Ameaça e erro contados por golpe, não por impacto:** uma investida testa o mesmo impacto a cada tick até encostar
  (o Javali dava 979 "erros" que eram tentativas de golpes que acertaram). O dano de mob que não vem de impacto da
  forja (golpe do motor, flecha) conta como ameaça (os bandidos davam 0 ameaças por minuto).
- **"Erra parado" × "emenda voando":** se o bot ainda voava do golpe anterior, o erro é de emenda (contrato: emendas
  ≥ 90%), não de golpe que erra quem está parado.
- **Kit e repetição medidos com inerte e parado:** contra quem foge só o golpe que fecha distância serve.
- **Alvo perdido:** só conta com o bot dentro do `follow_range` e sem "desistiu" (a guia do poleiro é de propósito).
- **Oscilação:** em pernadas de 5 ticks de 0,25 bloco ou mais, fora de golpe e de empurrão.
- **Ar morto:** a F3 mede só a metade do mob (o maior trecho sem ameaça); a oportunidade do jogador é da F4.
- **Fome:** o bot fica de barriga cheia (o jogador come; correr gastava a fome em 2 min).
- **Arenas reais (recortes do relevo):** não feitas; ficam para quando o laço (F5) pedir o chão de um mob.
- **Telemetria por tick:** sem a "intenção" detalhada do cérebro (só o rótulo do bot); vem com o cérebro (F4).

**Portão:**
- **Determinismo:** passa (replay idêntico; cópias em paralelo idênticas).
- **Lote completo:** 19 mobs × 12 arenas × 4 bots × 5 sementes = 4560 lutas em 27 min, **4560 válidas**, nenhum tick
  congelado, nenhum erro do programa.
- **Todo defeito com semente e replay:** sim (página e `/lab rever f3 <luta>`). Amostras de cada tipo conferidas
  pela telemetria tick a tick (posições, estado da IA, eventos); três tipos se mostraram medição errada e foram
  consertados (investida contada por tentativa, dano do golpe do motor fora das ameaças, tremido na água como
  oscilação), e o bot andarilho que se prendia na quina da piscina ganhou o "preso, próximo ponto".
- **Ceifador confirma a F1:** o empurrão do reap no servidor é 0,99 (a conta dá 0,2 + 0,8 = 1,0, menos 1% da VIT);
  depois do reap a próxima ameaça vem em 2,8 s (mediana; até 6,7 s), com o bot a ~4,5 blocos 1 s depois.
- **Personagem de referência:** proposto (seção 5.4), aguarda o usuário.
- **Não feito:** o agente não entrou com um cliente para ver a página de quem assiste (o login de espectador e o
  `/lab luta` ao vivo); o usuário confere quando entrar.

**O que a arena achou (lote `f3`; a página tem tudo; amostras conferidas):**
- **Escorpião preso pelo empurrão do Projétil Arcano:** contra o mago parado que só atira, não chega a menos de ~5
  blocos; morre em ~15 s sem encostar (impasse em todas as arenas com o bot que conjura). Há impasses também no
  Espírito, no Sino-do-Céu e no Capitão (causa a conferir em cada um).
- **Gárgula da torre:** o rasante (`swoop`) contra o alvo parado **sobe** (de 3 para 5,5 de altura) e erra por ~2,7.
- **Sombra do Campeão:** o `dive_cut` sai andando para o lado/para trás e erra o alvo parado por ~1,8.
- **Sapo-boi:** a língua alterna acerto e erro: o empurrão do acerto tira o alvo, e a próxima língua sai antes de
  ele voltar (emenda que não fecha, 80 vezes).
- **Ceifador larga o alvo a ~14 blocos**, dentro do `follow_range` 24 e da guia 22, sem "desistir".
- **Água:** o Lobo na beira da piscina funda dá bote que não sai do lugar (erra por 1,8, para sempre); o
  Escorpião trava dentro dela; o Bandido cai no poço de 3 e não sai (e larga o alvo).
- **Ameaças por minuto acima do patamar** contra o inerte: Bandido 37,6, Sino-do-Céu 26, Lobo Corrompido 24,6,
  Gárgula do beiral 22,7 (comum: 6–20); Capitão 26 (elite: 8–24). O Sapo-boi e o Sino-do-Céu não matam o bot parado
  em 90 s; o Arqueiro leva 81 s. O Campeão leva 33 s (chefe: ≤ 20) e a Sombra 107 s.
- **Ainda ambíguo (olhar no jogo):** a oscilação da Sombra (345, quase toda no "investindo"), o Capitão que larga o
  alvo a 2,4 blocos entre as árvores.

**Próximo:** F4, o cérebro (seção 6). Antes, o usuário: o personagem de referência (5.4) e, se quiser, assistir
(`python -m forge lab servidor` e `/lab rever f3 <luta>`).

### F4, o cérebro (2026-12-18; portão passou)

**O que existe agora:**
- **Java** (`com.oldstories.lab.cerebro`): `Params` (os parâmetros já sorteados), `Kit`, `Conhecimento` (o que o
  cérebro sabe de cada golpe: tick de cada impacto e alcance), `Percepcao` (6.2), `Motor` (6.5) e `CerebroBot` (a
  decisão, 6.4). Bot novo `cerebro` no lote; os outros continuam. `FightRun` ganhou o personagem de referência (pontos
  pelo `spendPoint` e o cajado na mão), as colunas `oportunidade`, `teclas` e `pitch` no bot, o dano nominal e a
  distância em cada impacto, o evento `esquiva_corpo` (o corpo esquivou de fato) e os eventos do cérebro (`resposta`,
  `esquivou`, `conjurou`).
- **Python** (`art/forge/lab/`): `niveis.json` (as faixas, com as fontes), `cerebro.py` (sorteio dos parâmetros, kit
  derivado do JSON das skills, personagem, conhecimento de quem decorou), `personagens/mage.json`, `mobs_teste.py`
  (`lab_parado`, `lab_inescapavel`, `lab_golpe`, num pacote de dados só do mundo do laboratório), `jogador.py`
  (métricas do jogador e testes do cérebro), `relatorio_cerebro.py`; `python -m forge lab cerebro`.
- **Testes:** 47 (`python -m pytest forge/lab/tests`), 11 novos.
- **Saídas:** `out/lab/cerebro/<lote>/index.html` (testes do cérebro, veredito por mob com o selo, placar por nível,
  estados do ritmo, curva de pressão × oportunidade), `resumo.txt`, `jogos.json`.

**Como o cérebro foi feito (e os desvios):**
- **As faixas ficam no Python.** O lote sorteia os parâmetros de cada luta (`favoravel`, `meio`, `desfavoravel` ou
  Monte Carlo) e o Java recebe valores: cada luta continua determinística pela semente, e a sensibilidade (6.8) é o
  mesmo mob nos três pontos. O oráculo não tem faixa (roda no meio).
- **Memória:** quem decorou recebe o frame data da conta (o alcance em centro a centro, com o avanço da investida);
  o que aprende começa sem nada e aprende tempo e alcance de cada impacto que vê (o que aprendeu sai no fim da
  luta, em `cerebro_fim.aprendido`, para encadear lutas depois); o novato reage ao começo do golpe sem saber quando
  o impacto vem. O oráculo não lê o sorteio do próximo golpe: só não tem atraso, reação nem erro, e sabe o frame data.
- **Compensação de atraso:** quem conhece o golpe compensa o próprio atraso (aprende o tempo pelo relógio do servidor).
  É o jogador que já se acostumou com o ping dele.
- **Teclas com mão de gente:** a combinação de teclas só troca depois de segurada 4 ticks e se a nova for claramente
  melhor (histerese); o movimento é radial contínuo mais a tangente de rodear. Sem isso, rodear um mob dava mais de
  900 ações por minuto.
- **Saliência:** um número só por luta (0); a forja ainda não mede a silhueta de cada golpe. **Terreno:** o estilo só
  procura o ponto mais alto da arena.
- **Limiares do ritmo (7.1):** pressão alta com 2% da vida em ameaças nos próximos 20 ticks; oportunidade alta com
  qualquer dano possível do kit nos próximos 20 ticks (calculada no servidor). O placar que ordena os níveis é
  vitória (1) + a parte da vida que não levou de dano (a vida no fim engana: a regeneração enche a barra de quem
  demorou).
- **Personagem de referência:** a proposta da 5.4, em uso até o usuário corrigir.
- **Não feito:** "lutas até a primeira vitória do médio que aprende" (chefe: precisa encadear lutas; a peça existe),
  a lição (a política que segue a lição) e a sonda corpo a corpo (6.9). Ficam para a F5, quando o piloto pedir.

**Achados do motor do jogo (conferidos no jogo):**
- **A esquiva protege 5 ticks, não 6.** O pedido entra na fase de rede, antes de o relógio do mundo avançar: o servidor
  guarda `agora + 6` e só os impactos dos 5 ticks de mundo seguintes caem dentro. Vale para o jogador real. A conta
  (F1) foi corrigida; os 42 avisos não mudaram. O número no JSON (`invulnerable_ticks: 6`) é decisão de design: fica
  com o usuário se quer 6 de fato.
- **O Campeão derrotado não morre:** fica de pé em "derrotado" e volta à vida cheia (o fim da luta ainda é da
  reforma). O laboratório conta "derrotado" como vitória.
- **Conserto do laboratório:** quem entra no meio da luta (a Sombra) contava como congelado no primeiro registro;
  o servidor que não desligava em 120 s ficava vivo (o Python matava só o Gradle) e o lote seguinte esperava para
  sempre: agora mata a árvore inteira, e o lote para com erro se nada andar em 5 minutos.

**Portão (lote `f4`: 19 mobs + 2 de teste × inerte, novato, médio, bom e oráculo × kiter e esquivador × 3 pontos da
faixa × 5 sementes, mais 24 lutas da autoconsistência = 2229 lutas em 10 min, todas válidas):**
- **Ordem dos níveis:** vale em todos os mobs (inversão só conta se passar de 2 erros-padrão + 0,05).
- **Plausibilidade:** todos dentro da faixa humana (giro até o do parâmetro, até 400 ações por minuto, mediana da
  reação dentro de 1 tick + 2 erros-padrão da pedida).
- **Autoconsistência da esquiva:** o novato contra um golpe de 13 ticks esquiva em 58% (IC95 51–66%, 161
  esquivas); a distribuição de reação dele prevê 56%. Cada esquiva confere com a conta da janela (161/161).
- **Respostas conhecidas:** o mob que nunca ataca dá 100% de ar morto contra o inerte; o combo inescapável plantado
  acerta o oráculo 162 de 162 vezes.
- **Selo:** todo item sai robusto ou "depende do jogador" (13 itens dependem).

**O que o cérebro achou (lote `f4`; achados, não consertos: o laço é a F5):**
- **O mago de referência é forte demais para o bestiário:** o Projétil Arcano dá ~17 de dano (INT + cajado) a cada
  0,6 s, por 4 de mana, sem recarga própria. Duração abaixo do contrato em quase todos (Lobo 5–8 s, Ceifador 12–15 s,
  Gárgula da torre 15–23 s, Campeão 47–55 s contra 4–6 min). Medido só com o mago, fora do laço; é balanço de classe ou
  de contrato, decisão do usuário.
- **Ar morto alto em quem fica longe:** Arqueiro 55%, Sino-do-Céu 53%, Sombra 56%, Vigia da Cripta 40%, Espírito
  31%, Wendigo 27%, Escorpião 20%, Lobo Corrompido 18% (robustos). É o mob fora do alcance do projétil (6) sem
  ameaçar.
- **Inescapáveis (acertam o oráculo):** `wind_fan_echo` do Campeão (3/3), `buffet` da Gárgula da torre (5/7),
  `dive_cut` da Sombra (9/9). Amostras pequenas: conferir no replay.
- **Habilidade importa abaixo do contrato:** Vigia da Cripta 0,9–1,2× (robusto: o novato apanha igual ao bom); vários
  comuns dependem do jogador.
- **A Sombra sozinha não morre nem é derrotada em 300 s** (o bot não chega nela): é lacaia, o lote a trata como mob.

**Próximo:** F5, o laço, com o piloto no Ceifador. Antes, o usuário: o personagem de referência (5.4) e o que fazer com
o mago forte demais (sem isso, a duração reprova em quase todos os mobs).

### Depois da F4: pathing do bot, kit completo e variantes de skill (2026-12-19)

Pedidos do usuário depois de rever lutas no jogo, antes da F5 (que fica para depois do balanço do mago).

- **Pathing** (`lab/cerebro/Caminho.java`): A* na grade de blocos da arena (8 direções, sobe 1 com o teto livre, cai
  até 3 com custo alto a partir de 2, nada na água, sem cortar quina). O cérebro vai reto quando a linha reta é
  andável e pelo caminho quando não é. Sem linha de visão, procura o ponto mais perto **de onde dá para ver** o mob
  (não o mob: o Vigia da Cripta voa por cima das paredes). Detector `bot_preso` (querendo andar e parado 30 ticks),
  contado por luta. Fumaça em 5 arenas: o Lobo e o Ceifador sem prender; o Vigia ainda prende no poço de 3 (de onde
  nem um jogador sai pulando: achado da arena) e por 1 a 2 s atrás de pilares com ele voando a até 15 de altura.
- **Kit completo:** a classe padrão do laboratório passou a ser o **Elementalista**, que tem o kit básico inteiro na
  barra (Projétil, Jato, Lança, Tremor, Explosão, Barreira; as avançadas ficam fora). O Tremor entra como "onda"
  (zona que anda reto 10 blocos, 20 ticks de conjuração). A Explosão vira a ferramenta de afastar quem encostou, em
  todo estilo. O bot usa as seis.
- **Variantes de skill só do laboratório** (`variantes.py`, `relatorio_variantes.py`, `python -m forge lab
  variantes`): cada variante é uma classe `lab_<v>` no pacote de dados do mundo do laboratório; o "sem empurrão" é
  outro pacote, ligado por `/reload` entre dois lotes (põe `minecraft:indirect_magic` em `no_knockback`: vale para os
  três projéteis).

**Resultado das variantes do Projétil** (lote `var`, 2736 lutas, todas válidas; 19 mobs × novato e médio × kiter,
colado, esquivador × 3 sementes):
- **Mexer só no Projétil quase não muda nada com o kit inteiro.** Ele é só ~20–25% das conjurações; Jato e Lança
  fazem o grosso. De mana 4 sem recarga até mana 10 com 40 ticks de recarga, o tempo para matar do médio fica em
  ~8 s (mediana) e só 5 ou 6 dos 19 mobs ficam na duração do contrato.
- **A mana não pesa:** o bot nunca fica sem mana para o projétil (0 a 1% da luta), em nenhuma variante. Com lutas de
  8 s, a reserva (173 + 20 do cajado) cobre tudo; a regeneração (3%/s) nem chega a contar.
- **O empurrão:** sem ele, o ar morto do médio cai de 19% para 15% e as ameaças do mob sobem de 6,3 para 7,4 por
  minuto. Efeito real, mas pequeno perto do dano.
- **Conclusão:** o problema é o orçamento de dano do kit inteiro (e a mana só morde em luta longa), não o Projétil
  sozinho. No Mago (3 skills) o Projétil é quase tudo, e aí ele pesa; no Elementalista, não.
