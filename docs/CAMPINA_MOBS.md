# Campina: lista de mobs

> Lista de trabalho dos mobs da Campina do Reino ([`VITRINE_1_CAMPINA.md`](VITRINE_1_CAMPINA.md)). Cada mob é feito pelo
> `/forge`, **um de cada vez até o fim**. O que o mob é e como luta fica no [`BESTIARIO.md`](BESTIARIO.md); aqui fica só o
> andamento. Os nomes e ids dos mobs não começados são provisórios: a ficha decide.

**Status:** ⬜ não começado · 🟨 em progresso (da ficha até o teste no jogo) · ✅ feito (testado no jogo e aprovado)

Etapas de um 🟨, escritas ao lado dele: ficha → ficha aprovada → forma → forma aprovada → animação e comportamento →
instalado, aguarda teste.

## 1. Lote atual: mobs iniciais (níveis 1 a 3, mais o Capitão)

Aprovado em 2026-11-29. Um é fácil e cada um dos outros ensina uma lição. A ordem é a da tabela.

| # | Status | Mob | id | Nível | Atitude | Lição | Precisa de Java |
|---|---|---|---|---|---|---|---|
| 1 | 🟨 instalado, aguarda compilar e testar | Lobo | `wolf` | 2 | neutro (rosna antes) | escolher a briga: bater em um chama a alcateia | temperamento neutro, sons próprios |
| 2 | 🟨 instalado, aguarda teste | Lobo Corrompido (**do zero**) | `corrupted_wolf` | 3 | hostil | esquivar do bote e revidar no erro | — |
| 3 | ⬜ | Lebre-galhada (o fácil) | `antlered_hare` | 1 | neutro | primeira luta: um aviso longo, um golpe | comportamento neutro |
| 4 | 🟨 instalado, aguarda teste | Javali-de-barro | `mud_boar` | 2 | hostil, territorial (percepção curta) | esquivar de lado da investida reta | — |
| 5 | 🟨 instalado, aguarda teste | Sapo-boi do brejo | `bog_toad` | 2 | hostil (percepção curta) | sair da área marcada no chão | — |
| 6 | ⬜ | Saqueador (**remake**) | `bandit` | 2 | hostil | ler a postura: corte rápido ou pancada pesada | — |
| 7 | ⬜ | Arqueiro Saqueador (**remake**) | `bandit_archer` | 3 | hostil | quebrar a linha de tiro; matar primeiro quem atira | flecha em mob com modelo próprio |
| 8 | ⬜ | Capitão Saqueador (**remake**) | `bandit_captain` | 5 | hostil, elite | junta as lições: pancada no chão e grito que fortalece o bando | — (`ground_slam` e `war_cry` já existem) |

**Saqueadores (6 a 8), decisão do usuário:** não podem destoar dos NPCs comuns, que usam o corpo do jogador vanilla com
skin. Então: proporções do jogador, **menos detalhe** que um monstro (poucas peças a mais: capuz, ombreira, aljava, arma)
e pintura na densidade de uma skin. A régua de 200+ cubos e membros finos **não** vale para eles. Os três são um kit só.

**Troca sem quebrar:** os remakes mantêm o id. Quests, contratos da Guilda, o `covil_da_mesa` e os lugares do `osw` usam
`bandit`, `bandit_archer`, `bandit_captain` e `corrupted_wolf`; o modelo antigo sai quando o novo é instalado.

Sem imagem de referência: a forma é proposta na ficha e aprovada na prévia.

## 2. Hostis para um próximo lote

| Status | Mob | id | Nível | Lição | Precisa de Java |
|---|---|---|---|---|---|
| ⬜ | Ratazana de celeiro (trio) | `barn_rat` | 1 | bando fraco; contratos das granjas | — |
| ⬜ | Corvo ladrão | `thief_crow` | 2 | bater no voador na descida | — (voo já existe) |
| ⬜ | Vespão do pomar (dupla) | `orchard_hornet` | 2 | não deixar o debuff acumular | a conferir na ficha |
| ⬜ | Besouro-bigorna | `anvil_beetle` | 3 | contornar: a carapaça segura golpes de frente | defesa por lado |
| 🟨 instalado, aguarda compilar e testar | Ceifador de Restolho (elite, 2 fases) | `stubble_reaper` | 6 | achar o lugar seguro de cada golpe: atrás dele na fase 1, fora do alcance na fase 2 | — |
| 🟨 instalado, aguarda compilar e testar | Bocudo do Vau (cardume, no rio) | `ford_pike` | 2 | ler o bote (guelras vermelhas) e revidar no que passou; ou sair da água | nado (`swim`), feito nele e valendo para os próximos mobs de água |
| 🟨 forma aprovada, animações aguardando o parecer | Ermitão-roda (enterrado na praia) | `wheel_hermit` | 3 | desconfiar do chão (bote da areia) e sair de lado da roda | enterrar-se (`burrow`) e defesa ativa (`guard`) |

## 3. Inofensivos

Não atacam nem revidam: dão vida ao lugar. Todos precisam de um comportamento **pacífico** novo em Java (passear, fugir
quando assustado, ficar perto de casa), feito uma vez só; vale juntar com o do comportamento neutro. Voo, nado e bando
entram na ficha de cada um. Os nomes são ideias, para cortar ou trocar. Para os que o Minecraft já tem (galinha, ovelha,
vaca, sapo, peixe), falta decidir se fazemos modelo próprio ou usamos o vanilla.

### 3.1 Normais

| Status | Mob | id | Onde | O que faz de vivo |
|---|---|---|---|---|
| ⬜ | Ovelha da granja | `meadow_sheep` | Granja das Ervas, pastos | pasta em grupo, bale |
| ⬜ | Boi de tração | `draft_ox` | vila pastoril, lavouras | rumina, deita à tarde |
| ⬜ | Cabra | `goat` | encostas e muros de pedra | sobe nos muros e degraus |
| ⬜ | Galinha | `hen` | quintais | cisca, corre quando alguém chega |
| ⬜ | Pato | `duck` | rio e lagos | nada em fila, mergulha a cabeça |
| ⬜ | Cão de fazenda | `farm_dog` | sítios | acompanha o dono, late para estranhos |
| ⬜ | Gato | `village_cat` | vila, taverna, telhados | dorme em lugar alto, se esfrega |
| ⬜ | Cervo | `deer` | bordas de mata | levanta a cabeça, foge em saltos |
| ⬜ | Raposa | `fox` | campo ao entardecer | espreita e some no capim alto |
| ⬜ | Ouriço | `hedgehog` | sebes e jardins | vira bola quando alguém chega |
| ⬜ | Esquilo | `squirrel` | árvores | sobe no tronco para fugir |
| ⬜ | Pardal | `sparrow` | estradas e praças | bando que levanta voo junto |
| ⬜ | Garça | `heron` | beira do rio | parada numa perna, pesca |
| ⬜ | Borboletas | `butterflies` | flores | enxame leve (talvez só partícula) |
| ⬜ | Peixes do rio | `river_fish` | rio e lagos | cardume, salta na cachoeira |

### 3.2 De fantasia

| Status | Mob | id | Onde | O que faz de vivo |
|---|---|---|---|---|
| ⬜ | Caracol-jardim | `garden_snail` | campos úmidos | leva um canteiro com flores na concha e se recolhe |
| ⬜ | Broto andarilho | `wandering_sprout` | campo florido | se planta e vira muda quando alguém olha de perto |
| ⬜ | Vaga-lume de lanterna | `lantern_bug` | brejo e rio, à noite | grandes, acendem em ritmo |
| ⬜ | Ovelha-dente-de-leão | `dandelion_sheep` | campo alto | solta sementes ao se sacudir |
| ⬜ | Cágado de musgo | `moss_turtle` | margens | parece pedra do rio até se mexer |
| ⬜ | Coruja-vela | `candle_owl` | torres e ruínas, à noite | brilho fraco no peito, vira a cabeça para quem passa |
| ⬜ | Rato-escriba | `scribe_mouse` | biblioteca, ruínas | carrega páginas rasgadas (gancho de rumor) |
| ⬜ | Esporinho | `puff_spirit` | sombra das árvores | bolinha tímida que flutua e se esconde |
| ⬜ | Cervo de flores | `bloom_stag` | longe das estradas, raro | a galhada floresce; o capim se mexe por onde passa |
| ⬜ | Zelador enferrujado | `rusty_caretaker` | ruína do Império | construto pequeno que ainda varre um chão que não existe |

## 4. Já feitos antes deste lote

| Status | Mob | id | Nível | Onde | Falta |
|---|---|---|---|---|---|
| 🟨 | Gárgula de Torre | `tower_gargoyle` | 7 | torres e portões | confirmar o teste no jogo |
| 🟨 | Gárgula de Beiral | `eave_gargoyle` | 4 | beirais das torres | confirmar o teste no jogo |
| 🟨 | Vigia do Sepulcro | `crypt_watcher` | 8 | catacumbas | compilar e testar |

**A decidir:** a Guilda da Campina tem contratos para o Wendigo (9), o Escorpião de Cinzas (4) e o Espírito de Cristal
(5), que são de outras paisagens (pinheiral, cinzas, grutas). Falta decidir se eles têm lugar na Campina ou se os
contratos saem do quadro dela.
