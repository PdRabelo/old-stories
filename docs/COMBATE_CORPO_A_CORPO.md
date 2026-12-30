# Combate corpo a corpo: o golpe, as armas, o escudo e a stamina

> Status: spec escrita em 2026-12-20, a partir da conversa com o usuário. **CC0 a CC5 implementadas em 2026-12-21**
> (seção 14), aguardando o teste do usuário no jogo. É a base comum de toda classe física (Guerreiro primeiro, depois
> Ladino, Monge, Caçador de perto). As skills e a árvore do Guerreiro estão em `CLASSE_GUERREIRO.md`.
> Depende de: `EQUIPAMENTO.md` (faixa de dano, crítico, requisitos, durabilidade), `FORJA_EFEITOS_V2.md` (formato de
> skill em linha do tempo), `LAB_COMBATE.md` (quadros, jogador falso, D6 e D10).

## 0. Em uma frase

Clique é o golpe da arma, segurar é o golpe forte, o golpe acerta quem estiver na área dele, o escudo bloqueia
gastando stamina, e quem faz o jogador parar de bater é o mob, nunca uma barra.

## 1. Decisões do usuário (2026-12-20, não rediscutir)

- **C1. Nada do clique vanilla.** O golpe é de ação: área de verdade, golpes em sequência, peso.
- **C2. O golpe básico nunca gasta recurso.** Nem stamina, nem nada. O jogador para de bater porque o mob contra-ataca
  ou porque a recuperação do golpe o deixou aberto; nunca porque uma barra acabou.
- **C3. Stamina é fôlego de defesa:** esquiva, bloqueio com escudo e um pouco nas skills (mais nas fortes). Skill
  também tem recarga.
- **C4. Só o escudo bloqueia.** Sem escudo, o jogador esquiva. Nada de bloquear com espada, nada de postura de guarda.
- **C5. Sem barra de equilíbrio e sem posturas.** Regras que o jogador precisa aprender são poucas, cada uma cabe numa
  frase e aparece na tela. A lição da ferraria: realismo demais virou chatice.
- **C6. O efeito ao acertar é da arma,** não da skill: a maça atordoa, o machado faz sangrar. A skill fortalece o efeito
  da arma que estiver na mão.
- **C7. Arma livre, como no Ragnarok.** Qualquer classe usa qualquer arma (se tiver o requisito de atributo). A
  maestria da classe dá bônus; arma sem maestria funciona normal, sem penalidade e sem aviso de "fora da classe".
- **C8. Adagas duplas: dois golpes por clique,** um logo depois do outro (pá-pá). O da mão secundária bate mais fraco.
- **C9. Golpe telegrafado em vermelho = não dá para bloquear.** Aprovado sem entusiasmo: entra quando fizer falta.

## 2. Princípios

- **Poucas regras, muito acabamento.** Separar o que o jogador aprende (seção 3: quatro regras) do que ele só sente
  (seção 10: pausa no impacto, fila de comando, rastro, som). O acabamento não conta como regra.
- **O servidor decide o acerto e o dano** (GDD §2). O cliente mostra a animação e manda o comando.
- **Código comum (D10 do laboratório).** A máquina de estados do golpe (sequência, carga, fila, cancelamento) roda em
  código comum, chamado pelo cliente e pelo `BotPlayer`. A classe corpo a corpo nasce obedecendo isso.
- **Números em JSON,** nunca no Java: golpes por família de arma, efeitos, escudo, stamina.
- **Resistência, nunca imunidade** (GDD §9.3), também nos efeitos de arma.

## 3. As quatro regras que o jogador aprende

1. **Clique = golpe; segurar = golpe forte.** O golpe acerta todo mundo que estiver no arco dele. O golpe forte deixa o alvo
   **Desequilibrado** por 2,5 s, e os arremates do Guerreiro doem mais em quem está assim (2026-12-25,
   `CLASSE_GUERREIRO.md` 3.2).
2. **Esquiva** (já existe; só das classes que a têm, seção 8): tecla, gasta stamina, janela de invulnerabilidade fixa para todos.
3. **Escudo na mão secundária: segurar o botão direito bloqueia pela frente,** gastando stamina. Sem escudo, não há
   bloqueio.
4. **Skills no modo de combate, em 1 2 3 Q E R C V e no botão direito** (`INTERFACE_COMBATE.md` 3): recarga e, nas físicas, um pouco de stamina.

## 4. O golpe

### 4.1 Anatomia (um JSON por família de arma, seção 5)
Cada golpe da sequência e o golpe pesado têm:

| Campo | O que é |
|---|---|
| `windup` | ticks de preparo até o golpe começar a acertar |
| `active` | ticks em que a área acerta |
| `recover` | ticks de recuperação depois do último tick ativo |
| `power` | % do dano físico sorteado (100 = um golpe cheio) |
| `shape` | `arc` (ângulo e alcance), `line` (largura e alcance), `circle` (raio, centro à frente) |
| `max_targets` | quantos alvos o golpe pode pegar |
| `step` | quanto o jogador anda para a frente durante o golpe (blocos) |
| `cancel_at` | a partir de que tick da recuperação a esquiva cancela o golpe |
| `effect_bonus` | chance extra do efeito da arma (o golpe final e o pesado costumam ter) |

20 ticks = 1 segundo.

### 4.2 Como acerta
- A área é medida no servidor, a partir da direção do olhar no início do `active`. Cada alvo leva o golpe uma vez só.
- **Todo alvo dentro da área leva o dano cheio**, até `max_targets`. O `sweep_fraction` de hoje (o arco vanilla que
  pegava vizinhos a 25%) deixa de existir.
- Arcos são horizontais, na altura do corpo (do pé até 1,5 bloco acima da cabeça). Linhas (estocadas) seguem também
  a inclinação do olhar.
- **O puxão (2026-12-21):** quando o golpe começa, o mob mais perto à frente (até 50° do olhar) que está até 2,5 blocos
  além do alcance puxa o jogador até ficar 0,8 bloco dentro do alcance (passo de no máximo 2,5 blocos). Roda do lado de
  quem controla o movimento (`MeleeLunge`), números em `melee_rules` → `lunge`.
- **Tomar dano não cancela o golpe do jogador.** Só os efeitos de controle (atordoar, derrubar, empurrão forte)
  cancelam.

### 4.3 Sequência, carga e fila
- **Sequência:** cada clique dentro da recuperação do golpe anterior encadeia o próximo. Depois do último, volta ao
  primeiro. Parar de clicar por mais de 10 ticks depois da recuperação reinicia a sequência.
- **Fila de comando:** um clique dado até 5 ticks antes do fim da recuperação fica guardado e sai na hora certa.
- **Golpe pesado:** segurar o clique por pelo menos `charge` ticks (por família) e soltar. Soltar antes sai o golpe
  leve. Enquanto carrega, o jogador anda a 40% da velocidade e pode esquivar (perde a carga).
- **Durante o golpe,** o jogador anda a 50% da velocidade (o `step` soma por cima).

### 4.4 O número
```
dano = faixa física (EQUIPAMENTO §3.4: piso..teto, sorteio) × power/100 × (1 + maestria%/100)
```
- O crítico continua como no `EQUIPAMENTO.md` §3.4: não sorteia, é o teto mais o `crit_bonus`, ignora a defesa.
- **Velocidade de ataque** (`attack_speed`, AGI e arma): divide o `windup` e o `recover` por `1 + attack_speed/100`,
  arredondando, mínimo 1 tick cada. O `active` não muda.
- **Durabilidade:** 1 de desgaste por golpe que acerta alguém (não por alvo).
- O golpe que passa pelo `DamagePipeline` leva a defesa do mob, a natureza (só se tiver propriedade) e o resto como
  hoje.

### 4.5 O que acontece com o código de hoje
`PhysicalAttack.java` intercepta o clique vanilla e troca o número. Ele vira legado: o clique vanilla em mob é
cancelado sempre, o golpe novo chama o mesmo cálculo (requisito, faixa, crítico, desgaste) de código comum.

## 5. As armas

> **Números de hoje (2026-12-25):** depois do balanço no laboratório, valem os JSON instalados e a camada
> `art/forge/lab/balanco/numeros.json`, que diz o porquê de cada um ([BALANCO_COMBATE.md](BALANCO_COMBATE.md), seção 7).
> As tabelas daqui são a proposta original.
>
> **O golpe básico é o elo entre as skills, não a fonte do dano** (pedido do usuário, 2026-12-25): a sequência vale metade
> destas tabelas e o pesado 62%. A força da arma nas skills tem número próprio (`skill_power` na família), então
> enfraquecer o clique não enfraquece as skills. Ver a seção 8 do mesmo documento.

### 5.1 As famílias
| Família | Mãos | Efeito ao acertar (6) | DPS relativo alvo |
|---|---|---|---|
| Espada | 1 (libera escudo) | sangramento leve | 1,00 (régua) |
| Espadão | 2 | derrubar / empurrar | 1,15 |
| Machado | 1 (libera escudo) | sangramento forte, acumula | 1,05 |
| Maça / martelo | 1 (libera escudo) | atordoar | 0,95 |
| Lança | 1 (libera escudo) | perfurar | 0,95 |
| Adaga | 1 (libera escudo) | crítico maior; pesado pelas costas ×2 | 0,90 |
| Adagas duplas | 2 adagas | o efeito de cada adaga | 1,15 |
| Katar | par, ocupa as 2 mãos | rachar armadura | 1,00 |

**A regra do DPS:** arma de uma mão fica perto de 1,0 porque libera o escudo; quem abre mão do escudo (espadão,
adagas duplas) ganha uns 15%. Os efeitos e o alcance compensam o resto. O laboratório confere essas razões (seção 11);
os ticks abaixo são o primeiro chute.

### 5.2 Os golpes de cada família
Formato: `preparo/ativo/recuperação` em ticks, potência, forma e alcance em blocos. **Alcances revistos em 2026-12-21:**
o alcance do Minecraft (3 blocos) é curto para um RPG de ação; tudo subiu ~1,1 bloco e o golpe ganhou o puxão (4.2).

**Espada.** Rastro fino de aço, faísca ao acertar.
| Golpe | Ticks | Potência | Forma |
|---|---|---|---|
| L1 corte horizontal | 4/3/6 | 100% | arco 100°, 4,2 |
| L2 corte de volta | 4/3/6 | 100% | arco 100°, 4,2 |
| L3 estocada | 5/2/10 | 140% | linha 1,0 × 4,8 |
| Pesado (carga 12): corte de cima com passo | 3/3/12 | 220% | arco 60°, 4,2, passo 1 |

**Espadão.** Rastro largo, poeira em linha, tremor leve no pesado.
| Golpe | Ticks | Potência | Forma |
|---|---|---|---|
| L1 arco largo | 7/4/9 | 190% | arco 180°, 4,5 |
| L2 arco de volta | 7/4/12 | 200% | arco 180°, 4,5 |
| Pesado (carga 18): golpe de cima que racha o chão | 5/3/16 | 320% | linha 1,5 × 5,3 |

**Machado.** Lasca de sangue, som seco.
| Golpe | Ticks | Potência | Forma |
|---|---|---|---|
| L1 diagonal | 5/3/7 | 110% | arco 90°, 4,2 |
| L2 diagonal de volta | 5/3/7 | 110% | arco 90°, 4,2 |
| L3 por cima | 6/2/11 | 150% | arco 45°, 4,2 |
| Pesado (carga 14): golpe que crava | 4/2/14 | 280% | arco 30°, 4,2, 1 alvo; sangramento garantido +1 acúmulo |

**Maça / martelo.** Anel de poeira e rachadura (decalque) no pesado.
| Golpe | Ticks | Potência | Forma |
|---|---|---|---|
| L1 pancada | 6/3/8 | 120% | arco 70°, 3,9 |
| L2 pancada de volta | 6/3/11 | 140% | arco 70°, 3,9 |
| Pesado (carga 16): martelada no chão | 4/3/14 | 240% | círculo raio 3,0 a 2,6 blocos à frente; atordoa garantido |

**Lança.** Rastro reto, vento.
| Golpe | Ticks | Potência | Forma |
|---|---|---|---|
| L1 estocada | 4/2/7 | 100% | linha 0,8 × 5,0 |
| L2 estocada | 4/2/7 | 100% | linha 0,8 × 5,0 |
| L3 estocada longa | 5/2/10 | 130% | linha 0,8 × 5,5 |
| Pesado (carga 12): estocada com avanço | 4/4/12 | 200% | linha 1,0 × 5,5, avança 3, atravessa até 4 alvos |

**Adaga.** Rastros curtinhos e rápidos.
| Golpe | Ticks | Potência | Forma |
|---|---|---|---|
| L1 a L3 cortes | 3/2/4 | 65% | arco 80°, 3,4 |
| L4 corte final | 3/2/8 | 100% | arco 80°, 3,4 |
| Pesado (carga 10): estocada | 2/2/10 | 200% (×2 pelas costas) | linha 0,8 × 3,6, 1 alvo |

"Pelas costas": o jogador está a mais de 120° da frente do mob.

**Adagas duplas.** Dois rastros alternados; no pesado, cruzados.
- **Cada clique solta dois golpes:** a mão principal no `active` e a secundária 3 ticks depois (C8).
- **A mão secundária faz 35% do dano dela** (a faixa física com a adaga da secundária) e aplica o efeito **da adaga da
  secundária**. Dá para levar duas adagas com efeitos diferentes.

| Golpe | Ticks | Potência |
|---|---|---|
| L1, L2 (pá-pá) | 3/2+3/5 | 65% + 35% |
| L3 (pá-pá final) | 3/2+3/8 | 65% + 35% |
| Pesado (carga 10): corte em X | 3/2/12 | 180% + 35%, arco 90°, 3,4 |

**Katar.** Brilho na ponta.
| Golpe | Ticks | Potência | Forma |
|---|---|---|---|
| L1, L2 estocada-soco | 3/2/4 | 75% | linha 0,8 × 3,6 |
| L3 estocada dupla | 3/2/9 | 100% | linha 0,8 × 3,6 |
| Pesado (carga 12): três estocadas | 3/9/10 | 3 × 90% | linha 0,8 × 3,6; +3 acúmulos de rachar armadura |

### 5.3 Itens
Hoje só existe a família `sword` (`short_sword`, `guild_sword`...). Cada família nova é item pela `/forja-item` (arma
3D em k=2, como manda a memória das armas), com `family` no JSON de equipamento. O **escudo** é uma família nova de
mão secundária (seção 7).

## 6. Os efeitos de arma

Cada família tem um efeito. A chance base vem da família, soma o `effect_chance` do personagem (SOR) e o
`effect_bonus` do golpe. Os efeitos são `MobEffect` do mod.

| Efeito | De quem | Chance base | O que faz |
|---|---|---|---|
| Sangramento leve | espada | 20% | 30% do dano do golpe em 3 s; não acumula (renova) |
| Sangramento forte | machado | 35% | 30% do dano do golpe em 4 s; acumula até 3 |
| Atordoar | maça | 15% (pesado: garantido) | 10 ticks parado, sem atacar |
| Derrubar | espadão | último golpe e pesado: garantido | empurrão de 1,5 bloco; mob pequeno cai (10 ticks) |
| Perfurar | lança | sempre | ignora 30% da defesa do alvo |
| Crítico | adaga | sempre | +10 de `crit_chance` com a adaga |
| Rachar armadura | katar | 50% | −3% de defesa por 5 s; acumula até 5 (−15%) |

- **Naturezas por cima** (GDD §9.4): Construto resiste a sangramento (metade da chance e da duração). Resistência,
  nunca imunidade.
- **Retornos decrescentes no controle** (GDD §8): o mesmo alvo atordoado de novo em menos de 5 s fica atordoado pela
  metade; a terceira vez, um quarto; depois volta ao normal.
- **Porte do mob** (campo novo no JSON do mob: `small`, `medium`, `large`, `boss`): derrubar e arrastar só valem até
  `medium`. Atordoar em `large` e `boss` dura a metade.
- Mais tarde, os afixos de item (GDD §12) podem pôr um segundo efeito na arma (espada flamejante). Fora desta spec.

## 7. Escudo, bloqueio e stamina

### 7.1 O escudo
Item de mão secundária, família `shield`. Números do item:
| Chave | O que é | Faixa |
|---|---|---|
| `block` | % do dano evitado num bloqueio | 60 a 90 |
| `block_cost` | multiplica o custo de stamina do bloqueio (%) | 70 a 130 |
| `block_arc` | ângulo coberto à frente | 120° (padrão) |

Primeiro escudo do mod: `ford_shield` (Costado de bote, 60 / 100 / 120°, tier 0; ficha `art/forge/fichas/item_ford_shield.md`,
2026-12-22, aguarda teste no jogo). Item da forja com `"class": "shield"` levanta com o botão direito. O escudo do jogo segue
valendo.

### 7.2 Bloquear
- **Segurar o botão direito com escudo na mão secundária.** Enquanto bloqueia: anda a 50%, não ataca, a stamina não
  regenera.
- **Bloqueia o que vem pela frente:** golpes de mob, projéteis, o impacto de skills de mob. Zonas no chão (poças,
  fogo) não.
- **Custo:** `5 + 0,5 × dano antes do bloqueio`, vezes `block_cost`. Um golpe de saqueador (9) custa ~10; um golpe
  pesado de chefe (40), ~25.
- **Stamina zerada no bloqueio = guarda quebrada:** escudo abaixado e jogador atordoado por 20 ticks.
- **Golpe imbloqueável** (C9): o mob marca no JSON do golpe `"block": "unblockable"`; o telegrafado fica vermelho; o
  bloqueio não segura nada. Padrão de todo golpe: bloqueável.

### 7.3 Stamina
| Número | Valor (hoje, `combat/default.json`) |
|---|---|
| Máxima | 100 + 3 por ponto de AGI |
| Regeneração | 25/s + 0,5 por ponto de AGI |
| Esquiva | 30 (já existe, com fadiga de esquivas seguidas) |
| Pausa da regeneração | 10 ticks depois de esquivar, bloquear um golpe ou usar skill (novo) |

- **Golpe básico e golpe pesado: 0.** Bater não pausa a regeneração (C2).
- **Skill física:** custo no `cost.stamina` do JSON da skill (o `SkillCost` já tem o campo). Sem stamina, a skill não
  sai e a barra pisca; o golpe básico continua disponível.

## 8. Esquiva
**É da classe** (pedido do usuário, 2026-12-24): só esquiva quem tem `"stats": {"can_dodge": 1}` no JSON da classe. Hoje, só o
Guerreiro; Mago e Aprendiz não. O resto não muda (`DodgeImpulse`, `combat/default.json`). Duas ligações novas: a esquiva cancela a recuperação do golpe a
partir do `cancel_at` dele, e esquivar durante a carga perde a carga.

## 9. Maestria (mecanismo; os números são da classe)
- A classe declara as maestrias no JSON dela; cada uma aponta para uma família de arma e é um nó passivo da árvore,
  com ranks (sistema de `CLASSES_MAGO.md` §5).
- Por nível: +% de dano e +% de velocidade de ataque com aquela família. No nível máximo, o efeito da arma fica mais
  forte (a classe diz como).
- Arma sem maestria: números normais. **Sem penalidade** (C7).

## 10. O acabamento (o jogador sente, não aprende)
- **Pausa no impacto:** 2 ticks de animação congelada no cliente de quem bateu (3 no pesado). Só visual; o servidor
  não para, por causa do multiplayer.
- **Tremor de tela** leve no pesado e nas skills de impacto (o `/osfx` e a configuração de cliente já existem na forja
  de efeitos).
- **Rastro da arma** pela forja de efeitos (malha), cor por família de material; **som** por família (forja de som).
- **Reação do mob:** piscar vermelho em todo golpe; o golpe pesado interrompe o preparo de mob `small`. Golpe leve não
  interrompe ninguém.
- **Animação do jogador** em 1ª e 3ª pessoa, por golpe da sequência. É o maior custo desta spec (seção 12, CC0).

## 11. O laboratório
- Os golpes do jogador ficam no mesmo formato de quadros que o laboratório já usa para os mobs (`LAB_COMBATE.md` §3.2).
  A sonda corpo a corpo da §6.9 vira a classe de verdade: a janela de ataque de cada mob passa a ser medida com um
  golpe real.
- O `BotPlayer` usa a mesma máquina de estados do golpe (D10). O cérebro ganha o kit físico: sequência, pesado,
  bloquear, esquivar.
- Personagem de referência do Guerreiro: em `CLASSE_GUERREIRO.md` §9.
- As razões de DPS da §5.1 entram como checagem da conta (camada 0) e do lote, por família de arma.

## 12. Fases

| Fase | O que entra | Portão |
|---|---|---|
| **CC0. Animação e um golpe** | Escolher a animação do jogador (biblioteca com versão NeoForge 1.21.1 ou sistema próprio). A sequência da espada de ponta a ponta: comando, máquina de estados comum, área no servidor, dano, animação nas duas câmeras, pausa no impacto, rastro, som. Clique vanilla cancelado. | O usuário bate num saqueador e o golpe tem peso. |
| **CC1. Todas as famílias** | JSON das 8 famílias, golpe leve e pesado, velocidade de ataque, fila, cancelamento na esquiva. Itens pela `/forja-item`. | Trocar de arma muda o jeito de lutar. |
| **CC2. Escudo** | Item de escudo, bloqueio, custo, guarda quebrada, pausa da regeneração, `block: unblockable` nos mobs e telegrafado vermelho. | Lutar de espada e escudo contra o Campeão. |
| **CC3. Efeitos de arma** | Sangramento, atordoar, derrubar, perfurar, crítico da adaga, rachar armadura; porte do mob; retornos decrescentes; naturezas. | Maça contra construto, machado contra fera. |
| **CC4. Adagas duplas e katar** | Os dois golpes por clique, a secundária com o efeito dela; katar ocupando as duas mãos. | Pá-pá. |
| **CC5. Laboratório** | Quadros do jogador, kit físico no cérebro, sonda §6.9 trocada pela classe, razões de DPS no relatório. | Um lote do Ceifador com o Guerreiro de referência. |

As skills do Guerreiro começam depois da CC2 e do motor da árvore do Mago (`CLASSE_GUERREIRO.md` §12).

## 13. Em aberto
- **Erro por dado:** o `EQUIPAMENTO.md` §3.4 decidiu que o golpe físico pode errar contra a evasão do mob, com
  animação. Com área de verdade, errar o espaço já é errar. Proposta: manter a evasão só em mobs que aparam com
  animação (o Campeão, duelistas), não como dado em todo mob.
- **Mira:** o golpe sai para onde a câmera olha. Falta decidir se tem um puxão leve para o alvo no início do golpe ou
  uma trava de alvo. (Em terceira pessoa a mira tem câmera própria: `docs/CAMERA_OMBRO.md`.)
- **Mob voando:** arco horizontal não pega mob alto; lança e estocada pegam pela inclinação. Ver se basta.
- **PvP** (GDD §8: em aberto): bloqueio e efeitos em jogador.
- **Peso da armadura** (placas mais lentas na stamina): não entrou; só se fizer falta.

## 14. Feito (2026-12-21)

Tudo de CC0 a CC5 numa entrega só (o usuário testa no fim). Compila (`gradlew compileJava`); nada foi testado no
cliente ainda.

### 14.1 Decisões tomadas na implementação (o que a spec deixava em aberto)
- **Animação: sistema próprio, sem biblioteca.** Um mixin no fim do `HumanoidModel.setupAnim`
  (`mixin/client/HumanoidModelMixin`, config `oldstories.mixins.json`) põe a pose do golpe por cima da do jogo; as
  mangas e a armadura acompanham. As poses são JSON (`assets/oldstories/melee_poses/<família>.json`, F3+T recarrega),
  escritas por `art/forge/melee/poses.py` a partir da direção da mão e da lâmina (`python -m forge.melee poses`). Os
  braços giram pelo caminho mais curto entre as poses (quatérnio): ângulo a ângulo o braço dava voltas. Na arma do
  jogo a lâmina é quase perpendicular ao braço (braço baixo = lâmina para a frente), por isso o corte horizontal tem
  uma pose do meio e a estocada vem com o braço baixo.
- **Rede: o cliente manda só "apertou" e "soltou"** (`MeleeInputPayload`). A mesma `MeleeMachine` (código comum, D10)
  roda no cliente (a animação sai na hora, o passo e a lentidão são do cliente, como a esquiva) e no servidor (o acerto
  e o dano). Quem vê o jogador recebe o começo de cada golpe e a carga (`MeleeAnimPayload`).
- **Fila (4.3), lida junto:** o clique dado na recuperação, ou até 5 ticks antes do fim do golpe, sai quando ele acaba.
  Segurando o botão até o fim de um golpe, começa a carga do pesado (a carga conta desde o aperto).
- **Clique em mob com arma de corpo a corpo: cancelado sempre**; o golpe é o novo, dentro e fora do modo de combate.
  Sem arma de corpo a corpo (mão vazia, cajado) o clique antigo (`PhysicalAttack`) continua: o mago não muda.
- **No modo de combate, a arma de corpo a corpo e o escudo ficam à vista** (o resto da mão continua escondido).
- **Dano do golpe:** tipo novo `oldstories:melee`, sem o empurrão do jogo e sem os 10 ticks de invulnerabilidade do
  motor (que engoliriam a sequência e a mão secundária); passa pelo `DamagePipeline` com o número já feito. O erro
  contra a evasão do mob continua (EQUIPAMENTO 3.4; a seção 13 segue em aberto).
- **Escudo = o uso de item do jogo** (o escudo levantado aparece para todos, a prioridade de porta e NPC fica a do
  jogo), com o bloqueio do jogo desligado: a conta é a da seção 7 (`ShieldBlock`). Guarda quebrada = escudo abaixado
  com recarga e 20 ticks de atordoamento.
- **Efeitos:** `MobEffect` novos `stunned`, `bleeding`, `armor_crack` (o atordoado é controle: a `cc_reduction` vale).
  O sangramento conta fora do efeito (o dano depende do golpe): 30% do dano do golpe em pingos de meio segundo, como
  dano físico de quem cortou (tipo `oldstories:bleed`).
- **Porte e natureza** no JSON do mob (`"size"`, `"nature"`, junto das defesas); todos os mobs ganharam porte (o
  Campeão e a Sombra são `boss`; gárgulas são `construct`). Golpe de mob com `"block": "unblockable"` passa pelo
  escudo e solta faíscas vermelhas no começo (C9).
- **Armas por família:** as de treino (`training_*`) saíram em 2026-12-22. O primeiro patamar são as **armas do vau**,
  em madeira (`ford_*`: tier 0, ataque 3, sem requisito, durabilidade 120); depois as de ferro (`iron_*`, tier 1). O
  escudo ainda é o do jogo (`data/minecraft/oldstories/equipment/shield.json`).
- **Som e rastro:** os rastros usam a camada `blade` da forja de efeitos, presa à mão do jogador
  (`player:main`/`player:off`, conta da pose em `PlayerAnim.handPoint`). Os sons são do jogo, provisórios, até a forja
  de som.

### 14.2 Onde está
- Java: `combat/melee/` (`WeaponFamily`, `WeaponEffect`, `MeleeRules`, `WeaponFamilies`, `MeleeMachine`,
  `MeleeServer`, `MeleeStrike`, `WeaponEffects`, `ShieldBlock`, `MeleeTrails`), `client/melee/` (`ClientMelee`,
  `MeleePoses`, `PlayerAnim`), `mixin/client/HumanoidModelMixin`, os pacotes `Melee*Payload`/`SyncMeleePayload`.
  Ganchos pequenos em `DamagePipeline` (2, 4b e 6), `PlayerStatsManager` (pausa da stamina), `CombatMode`,
  `CombatModeHandRenderer`, `ClientKeys` e `ModNetwork` (esquiva), `DodgeImpulse` (atordoado), `GeoRpgMob`
  (atordoar, interromper preparo, golpe comum, imbloqueável), `MobDefinition`/`MobAttack` (porte, natureza, bloqueio).
- Dados: `weapon_family/*.json` (as 8 famílias com os números da seção 5), `melee_rules/default.json`, os efeitos
  `fx/melee_*.json`, as poses, as armas de treino, os tipos de dano `melee` e `bleed`.
- Laboratório: `InputFrame` ganhou `attack` e `block`; o `BotPlayer` roda a mesma máquina e manda as mesmas entradas
  (o escudo pelo pacote de usar item); o cérebro ganhou o golpe (aproxima até o alcance, clica 5 vezes por segundo,
  segura o pesado sem ameaça à vista, bloqueia quando a esquiva não dá ou quando o estilo gosta de ficar colado). O
  Guerreiro de referência é `personagens/lab_guerreiro.json` (classe `lab_guerreiro`, só do pacote do laboratório,
  sem skills: a classe de verdade vem com a `CLASSE_GUERREIRO.md`). `python -m forge lab golpes [<mob>]` mostra os
  quadros dos golpes, as razões de DPS e a janela de cada mob; `lab cerebro ... --classe lab_guerreiro` roda o lote.

### 14.3 O laboratório (portão da CC5)
- **Razões de DPS** (`lab golpes`, camada 0): com os números da seção 5, todas as famílias ficam dentro de ±10% do
  alvo; o machado no limite (0,95× a espada contra 1,05×, −9%) e a maça perto (0,89× contra 0,95×, −6%).
- **Janela do Ceifador** (6.9 com golpe de verdade): depois do `reap` ele fica 40 ticks sem ameaçar; cabem 3 golpes de
  espada (2 de espadão, 4 de adaga). Depois do `stake`, 22 ticks: 1 golpe de espada.
- **Lote `cc5-ceifador`** (Guerreiro de referência, espada e escudo, nível do mob; novato, médio e bom × colado,
  esquivador e punidor × 3 sementes, mais o inerte): 30 lutas válidas em 20 s. O Guerreiro vence 26 de 27 (uma
  derrota do novato punidor) em 20 a 34 s, com 26% a 100% da vida; o inerte morre em ~33 s. O colado bloqueia
  (8 a 17 bloqueios por luta), o esquivador esquiva, o punidor sai do alcance e espera a janela. Ordem dos níveis e
  plausibilidade passam. O veredito do Ceifador acusa "ar morto" (60% da luta do bot médio sem golpe ao alcance) e
  "habilidade importa" 1,78 (limite ≥ 2): achado de balanço para o piloto do laço (F5), não erro do corpo a corpo.
  Para comparar: o mago de referência mata o Ceifador em ~11 s.

### 14.4 Falta (não é desta entrega)
- As armas de verdade de cada família e o escudo do mod pela `/forja-item` (as de treino saem aí).
- Os sons de cada família pela forja de som.
- Afinar as poses no jogo (os números saem de `art/forge/melee/poses.py`).
- A barra de stamina piscando quando a skill física não sai por falta de stamina (hoje a mensagem é a de mana).

## 15. Segunda volta (2026-12-21): a primeira entrega foi reprovada
O usuário achou a entrega da seção 14 muito ruim: **animações porcas, alcance baixíssimo, armas fora da forja**. O
alcance do Minecraft é curto para um RPG de ação. A espada da Guilda e o cajado **não são referência** de qualidade
(nem para arma nova, nem para escala).

### 15.1 Alcance e puxão (feito)
- Todos os alcances subiram ~1,1 bloco (tabelas da 5.2); o círculo da maça foi para raio 3,0 a 2,6 blocos.
- O puxão (4.2, `MeleeLunge`, `melee_rules` → `lunge`).
- Laboratório, lote `cc6-alcance` contra o Ceifador (mesmo desenho do `cc5-ceifador`): o tempo para matar caiu de
  ~26 s para ~19 s e a vida perdida caiu à metade (bom 0,28 → 0,14; novato 0,55 → 0,30); 27/27 vitórias. O "ar morto"
  do relatório subiu (60% → 69%): é medida de pressão do mob, não de alcance; fica para o balanço do Ceifador.

### 15.2 Animações: biblioteca + forja (decidido)
- **Biblioteca:** Player Animation Library (zigythebird, MIT), `PlayerAnimationLibNeo 1.1.7+mc.1.21.1`, repositório
  `repo.redlance.org/public`. Vai como mod à parte (a documentação proíbe jar-in-jar); no build, sem transitivos (o
  núcleo pede gson/netty/fastutil mais novos que os travados do 1.21.1). Dá: quadros-chave com easing (inclui bezier e
  catmull-rom), corpo inteiro (cabeça, tronco, braços, pernas, posição do corpo), ossos do item na mão (`right_item`,
  `left_item`: o pulso), primeira pessoa com o modelo de terceira, transições com fade, camadas com prioridade.
- **Limite conferido no jar:** o `bend` existe em todo osso, mas o desenho só dobra o tronco; **o braço não dobra no
  cotovelo** e a perna não dobra no joelho.
- **Forja:** as animações saem de código na forja (o mesmo `Anim` dos mobs: quadros-chave, easing, follow-through),
  com o quadro do golpe casado aos ticks do `weapon_family` (preparo, ativo, recuperação), e passam por uma folha de
  revisão (GIFs de perfil e 3/4, com a arma e o rastro) aprovada antes do jogo.

### 15.3 Feito na segunda volta
- **A1 (biblioteca ligada, compila):** `client/melee/MeleeAnimator` registra a camada `oldstories:melee` (prioridade
  1600) e toca `<família>_1..n`, `<família>_heavy`, `<família>_charge`. O relógio é a máquina: a cada quadro o tempo da
  animação é o ponto do golpe, fase a fase (a velocidade de ataque e a pausa no impacto entram aí). Entrada do descanso
  em 2 ticks, emenda entre golpes em 2 ticks a partir da pose na tela, saída em 3 ticks, tudo pelo caminho mais curto
  de cada ângulo. Primeira pessoa: o modelo de terceira com os dois braços. Canhoto: espelhado. Saíram o mixin de
  poses, o `PlayerAnim`, o `MeleePoses` e `assets/oldstories/melee_poses`. O rastro agora lê onde a arma foi desenhada
  (`MeleeHandFrames` + mixin no `ItemInHandRenderer.renderItem`), no espaço do modelo do item.
- **A2 (forja):** `art/forge/melee/` — `rig.py` (as contas do desenho do jogo e da biblioteca), `golpe.py` (autoria:
  quadris, tronco, mão + lâmina com pulso resolvido até 80°, pernas; cozimento a 40 quadros/s, ângulos contínuos),
  `previa.py` (o jogador desenhado a partir do arquivo exportado, com a pele padrão e a espada de ferro; forma do golpe
  no chão, caminho da ponta). `python -m forge.melee revisao <família>` escreve
  `assets/oldstories/player_animations/<família>.json` e a folha `art/forge/out/melee/<família>/index.html`.
- **Lição da autoria:** a lâmina sai perpendicular ao braço (é assim que o jogo segura o item). Mão e lâmina na mesma
  direção não existe; o pulso só vai de 10° a 170°. Para corte, a lâmina vai na frente do giro (`guia(mão, eixo)`).
- **A3 espada:** as cinco animações aprovadas no jogo (2026-12-21).
- **A4 as outras famílias (2026-12-21):** espadão, machado, maça, lança, adaga, adagas duplas e katar escritos em
  `art/forge/melee/golpes/<família>.py`, cada um com a sequência, o pesado e a carga, casados aos ticks do JSON; folhas
  em `art/forge/out/melee/<família>/index.html` e a página de todas em `art/forge/out/melee/index.html`. A prévia
  desenha a arma de cada família com um item do jogo em escala (só para ler o tamanho; a arma de verdade sai da
  `/forja-item`) e a segunda arma na mão esquerda (adagas duplas, rastro laranja no tempo do `offhand.delay`).
  - Espadão: as duas mãos no cabo (`junto`: a mão esquerda vai até onde a reta do braço deixa, logo abaixo da direita).
  - Lança, katar e a estocada da adaga: a lâmina é dada no mundo (`GolpeMundo`), para ficar na linha do alvo enquanto o
    tronco gira.
  - Katar (2026-12-22, pedido do usuário): um item só, uma katar em cada mão. `"paired": true` na família: o jogo desenha a
    mesma arma na secundária, e o que estiver lá não aparece, não é usado e não soma atributo. O 2º golpe da sequência
    virou gancho de **esquerda**.
- **Lições da autoria (A4):** arco largo não se acha pelo eixo entre dois pontos (`eixo(de, para)` entorta a mais de
  ~120° e a lâmina sobe); use `eixo_por(frente, para_onde_vai)` e `arco(eixo, ângulo)`, que põe a mão num cone em volta
  do eixo. Estocada com o tronco girando: lâmina no mundo, não no tronco. Curva de aceleração desconhecida agora é
  erro (antes caía em linear sem avisar).

### 15.5 Teste no jogo (2026-12-21): alcance invisível e preso na animação
As animações de corpo e golpe foram aprovadas. Dois problemas de uso:
- **Não dava para saber se o mob estava no alcance.** Agora: (1) **aviso na mira** (`MeleeReachHud`): quatro cantos
  em volta da mira, cheios e vermelhos quando um mob está dentro da forma do próximo golpe (a mesma conta do servidor,
  mirando agora; laranja e mais abertos quando a carga encheu e sai o pesado), finos e apagados quando nenhum está
  dentro mas o puxão chega até ele; nada quando o golpe sai no vazio. (2) **O rastro vai até o alcance**: a ponta do
  rastro é o alcance do golpe menos ~0,4 bloco (a mão), não o comprimento da arma; a faixa desenha a área que acerta.
- **Preso na animação.** Regras novas em `melee_rules` → `cancel`: a esquiva cancela o golpe **no preparo** (finta) e
  **na recuperação desde o primeiro tick**; só o ativo (2 a 4 ticks) não cancela. Na recuperação anda-se a 85%
  (`recover_move`), no preparo e no ativo continua 50%. O escudo levantado já cancelava em qualquer fase.
- Laboratório, lote `cc7-cancelar` (mesmo desenho do `cc6-alcance`): 27/27 vitórias, tempo para matar igual (~20 s),
  vida perdida menor (novato 0,30 → 0,21; bom 0,14 → 0,10), o dobro de esquivas aproveitadas.

### 15.6 Teste no jogo das sete famílias (2026-12-21): rastro torto
O usuário testou as famílias da A4: os rastros saíam tortos, e no espadão saíam **para trás**. O puxão de alcance
(4.2) foi aprovado como função. Conserto (compila, falta ver no jogo):
- O rastro **só grava no ativo** do golpe (com folga de 0,25 tick antes e 0,6 depois), não no preparo nem na volta,
  que eram o que desenhava o risco para trás nos golpes largos.
- O ponto do rastro (`MeleeHandFrames.world`) sai **do peito na direção da ponta da arma**, até o alcance. O desvio
  para os lados fica preso ao ângulo da forma, e a inclinação fica entre −30° e +40° (o golpe acerta na altura do
  corpo). Estocada: uma faixa atravessada, da largura da linha, que avança do punho até o alcance.
- O próprio jogador toca o rastro **no cliente**, no tempo da animação dele (`FxClient.playOnBoneLocal`); o servidor
  manda só para quem está vendo (`FxNet.playOnBoneToOthers`). Antes o atraso da rede deslocava o rastro.

### 15.6b Machado: gume para baixo parado, na frente no golpe (2026-12-22)
O gume ficava para cima com o jogador parado, mas ia certo na frente nos golpes: virar só o modelo faria bater com as
costas. Por isso são duas peças que andam juntas:
- **Modelo:** todo item da família `axe` usa `display=EDGE_DOWN` (`art/forge/elements.py`), a pose girada 180° no cabo.
- **Animação:** o canal `giro_d` (`melee/golpe.py`) roda a arma na mão em volta do cabo sem mexer em punho nem ponta. Do
  descanso ela vira no preparo e fica virada até o fim do golpe (o seguinte só começa quando a recuperação acaba); quem
  desvira é a saída para o descanso, no `MeleeAnimator`, que mistura o osso do item por quaternião.

### 15.7 Alcance por arma (2026-12-21): a lança kitava
O usuário achou que dava para kitar com a lança como com magia. Laboratório: `python -m forge lab armas` (o guerreiro
de referência com a arma de treino de cada família, só o golpe básico, contra bandido, lobo, javali, lobo corrompido,
Ceifador e capitão bandido; relatório em `out/lab/armas/<lote>.txt`). Estilo novo no bot, **`kite`**: fica na ponta
do alcance, um clique por vez, sem o pesado (que avança), e recua reto quando o mob encurta.
- Antes (lote `armas-kite`): lança e espadão eram os melhores em tudo (11,2 s e 8% da vida perdida, contra 11,9 s e
  9% da espada; adagas e maça entre 15 e 16 s e entre 10 e 17%).
- Corte: **lança** 5,8 → 5,0 (estocada longa e pesado 6,3 → 5,5); **espadão** 4,8 → 4,5 (pesado 6,0 → 5,3). A lança
  continua a de maior alcance.
- Depois (lote `armas-b`, kite e colado, níveis médio e bom, 576 lutas): no kite a lança fica igual à espada (12,0 s
  e 9%); colado fica com machado e espada. O espadão segue um pouco à frente (duas mãos, sem escudo).
- **Qualquer arma (2026-12-22):** `lab armas --armas <item, padrão ou conjunto>`, ex.: `--armas ferro,madeira`,
  `--armas iron_*`, `--armas iron_dagger+iron_dagger`; `--listar` mostra o que há. Os conjuntos moram em
  `art/forge/lab/conjuntos_armas.json`; arma nova com JSON de equipamento entra sozinha. O personagem é o mesmo; quando
  a arma pede atributo que o nível não dá, os pontos mudam de lugar (total igual, `*` na tabela), porque sem o
  requisito ele não golpeia. `lab cerebro --arma <item>` faz o mesmo com um personagem só. As armas de treino deixaram
  de ser a referência; os lotes de antes continuam legíveis com `--so-relatorio`.
- Fica para depois: o capitão bandido vence adaga, katar e maça colados (é o mob, não o alcance). O alcance das magias
  pode subir um pouco (ideia do usuário, depois).

### 15.8 Sons por família (2026-12-22): versão B instalada, aguarda o jogo
- **1ª prévia reprovada** ("muito ruim, blunt e genérico") em espada, espadão, machado e maça; adaga, adagas duplas, katar
  e em parte a lança "ok mais ou menos". A receita `weapon` ficou só para adaga e katar até 2026-12-22, quando o usuário reprovou as duas ("meio ruim"): agora também são `arms`, sem nota nem baque que desce, com gravações por baixo (`sons.py`, `GRAVADO`).
- **Causa medida** contra gravações: o limitador esmagava o ataque (crista ~10 dB contra 20 a 25), grave demais e corte
  em 6 kHz. Era o mesmo ruído com outro tom.
- **2ª prévia:** receita `arms` (`art/forge/sound/arms.py`), cada golpe uma história curta com o material da arma, e um
  **pesado próprio por família** (`melee_heavy_<família>`). Duas versões: **A**, só a forja; **B**, a forja com gravações
  do jogo por baixo, em outro tom, tocadas pelo id.
- **Veredito da 2ª:** "melhorou muito"; a espada ainda "meio looney tunes". Espada refeita sem tom deslizando, em dois
  caminhos (`ESPADA` em `melee/sons.py`: `seca` ou `aco`). O usuário escolheu a **versão B** para todas; não escolheu o
  caminho da espada, então ficou o padrão (`seca`).
- `python -m forge.melee sons todas` escreve a folha; `... instalar b` reinstala (já feito: 21 sons, 7 rastros, 14
  acertos). Trocar a espada: `ESPADA = "aco"` e reinstalar.

### 15.4 Ordem
1. **A1 ligar a biblioteca:** camada por jogador, estados da máquina → animação, velocidade casada com a velocidade
   de ataque, primeira pessoa; sai o mixin de poses e o `PlayerAnim`.
2. **A2 forja de animação do jogador:** o esqueleto do jogador (pivôs do modelo vanilla), o osso do item, exportação no
   formato que a biblioteca lê (`assets/oldstories/player_animations/`), prévia offline e folha de revisão.
3. **A3 espada:** três golpes, pesado e carga; aprovação na folha; depois teste no jogo.
4. **A4 as outras famílias**, uma por vez, com a mesma aprovação. *(Escritas 2026-12-21; aguardam a folha e o jogo.)*
5. **Armas** de cada família e **escudo** do mod pela `/forja-item` (uma ficha aprovada por arma). *(2026-12-22: as seis que faltavam feitas numa linha só, `art/forge/fichas/item_armas_oficio.md`: `iron_greatsword`, `iron_war_axe`, `iron_mace`, `iron_spear`, `iron_dagger`, `iron_katar`; a espada é a `short_sword`. Falta o escudo.)*
6. **Sons** de golpe e impacto pela forja de som.
