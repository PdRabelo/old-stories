# Balanço do combate: mobs e classes ao mesmo tempo

Plano e registro do balanço (2026-12-25). O laboratório ([LAB_COMBATE.md](LAB_COMBATE.md)) já roda lutas de verdade no
motor do jogo com um jogador falso. Este documento diz como usar isso para balancear os dois lados, com que medidas, e
o que mudou no jogo por causa delas.

## 1. O problema e a saída

Mob só se mede contra jogador, e jogador só se mede contra mob. Mexer num até o outro "ficar bom" não converge, porque
nenhum dos dois é a régua. A saída usada em jogos de número grande é pôr a régua **fora** dos dois:

1. **Contrato de desfecho** (seção 5): quanto tempo cada papel de mob deve durar e quanto tempo o jogador parado deve
   aguentar, por papel (bando, comum, elite, mini-boss, boss). É decisão de projeto, escrita antes de olhar os números.
2. **Régua do jogador**: uma curva por nível do dano que um jogador **médio** tira de verdade em luta (não o da
   planilha: conta o tempo andando, esquivando e sem mana) e da vida que ele tem. As classes são comparadas com a
   curva, não entre si, e os mobs são escritos a partir dela: `vida do mob = dano real por segundo × duração do papel`.
3. **Laço amortecido**: mede, corrige os mobs com as classes paradas, mede, corrige as classes com os mobs parados, e
   repete com correções menores até nada sair da faixa.
4. **Diversão é outra medida** (seção 4): uma luta na duração certa pode ser chata. Os números de duração não aprovam
   nada sozinhos.

## 2. O que a pesquisa diz e o que ficou dela

| Fonte | O que diz | O que ficou aqui |
|---|---|---|
| Jaffe e outros, [restricted play](https://digital.lib.washington.edu/researchworks/handle/1773/22797) (2012, tese 2013) | Mede quanto um elemento importa pela taxa de vitória de um agente **proibido** de usá-lo, ou obrigado a só usar ele. Também: agente previsível, agente que não reage, e o "pato manco" (partida decidida muito antes de acabar). | Jogo restrito: **só a skill X**, **sem a skill X**, sem esquiva, sem bloqueio, sem andar. É o detector de skill quebrada. |
| Holmgård, Green, Liapis, Togelius, [personas procedurais](https://arxiv.org/pdf/1802.06881) | Jogadores-tipo que só diferem nos pesos da decisão servem de críticos do conteúdo. | As personas (seção 3). |
| Zhao e outros, EA, [Winning Isn't Everything](https://arxiv.org/abs/1903.10545) | Agente de teste se avalia por habilidade **e** estilo, não só por vencer. | Nível (novato, médio, bom) separado do estilo. |
| Roohi e outros, [CHI PLAY 2021](https://arxiv.org/abs/2107.12061) | A taxa de sucesso do agente acompanha a de pessoas (ρ de 0,80 no jogo deles). | O bot serve para **ordenar** lutas por dificuldade; o valor absoluto só o jogo dá. |
| Riot, [Champion Balance Framework](https://www.leagueoflegends.com/en-us/news/dev/dev-champion-balance-framework/) | Olha por faixa de habilidade: forte demais em **qualquer** faixa é forte demais; fraco só se for fraco em **todas**. | A mesma regra para classe e skill, com nossos três níveis. |
| Schreiber e Romero, [Game Balance](https://www.routledge.com/9781498799577) | Curva de custo para o que é transitivo, matriz de confronto para o que não é; estratégia dominante apaga o resto. | Curva do jogador por nível, e a matriz persona × mob. |
| Ely, Frankel, Kamenica, [Suspense and Surprise](https://econpapers.repec.org/RePEc:ucp:jpolec:doi:10.1086/677350) (2015) | Suspense é a variação da crença no resultado do próximo instante. | Tensão: a chance de vitória ao longo da luta, e quanto da luta já estava decidido. |
| Booth, [AI Director do Left 4 Dead](https://steamcdn-a.akamaihd.net/apps/valve/2009/ai_systems_of_l4d_mike_booth.pdf) (2009) | Pico de 3 a 5 s, alívio de 30 a 45 s: intensidade constante cansa. O chefe fica fora dessa regra. | Ritmo medido por alternância entre perigo e janela, não por média. |
| Zhang, [anatomia de um golpe em Dark Souls 3](https://www.gamedeveloper.com/game-platforms/anatomy-of-an-enemy-attack-in-dark-souls-3) | Aviso + golpe de pelo menos ~340 ms; a pose final é a janela do jogador, e menos janela é mais difícil. | Preparo mínimo do contrato, e janela depois do golpe. |
| Kubodera, [legibilidade em ARPG](https://www.gamedeveloper.com/game-platforms/designing-for-difficulty-readability-in-arpgs); Stout, [telegrafia](https://www.gamedeveloper.com/design/enemy-attacks-and-telegraphing) | Quanto mais tempo parado entre padrões, mais fácil; golpe justo é o que dava para saber que vinha. | O tempo morto do mob é o primeiro botão de dificuldade, antes de dano e vida. |
| id Software, [push-forward combat](https://gdcvault.com/play/1024940/Embracing-Push-Forward-Combat-in) (GDC 2018) | Combate que paga quem fica perto não deixa o jogador recuar para sempre. | Fugir sem perder nada, com o mob atrás sem alcançar, é defeito. |
| Eric Williams, [Combat Canceled](https://www.gamedeveloper.com/game-platforms/combat-canceled-i-god-of-war-i-action-game-design) (God of War) | Quase todo golpe básico pode ser cancelado em qualquer ponto, e o comando apertado cedo fica guardado. Os golpes fortes só cancelam depois de acertar. | A skill corta a recuperação do golpe e da skill anterior, e a apertada cedo demais entra na fila (8.2). |
| Jogadores de Path of Exile 2, no fórum oficial ([fluidez](https://pathofexile.com/forum/view-thread/3625755), [combo obrigatório](https://webcdn.pathofexile.com/forum/view-thread/3884151)) | Golpe básico que prende o corpo não se mistura com skill. Combo de receita única vira tarefa, e em chefe não sai. É opinião de jogador, não estudo. | Qualquer abertura serve para qualquer arremate, e tudo vale em chefe. |
| Harvey Smith, [Orthogonal Unit Differentiation](https://slidetodoc.com/orthogonal-unit-differentiation-harvey-smith-witchboyionstorm-com-intro/) (GDC 2003) | Peças que diferem no **tipo** de efeito, e não só no número, combinam sozinhas. | Cada skill tem um papel (abre, arremata, controla), não só um dano. |
| id Software, [recursos agressivos no Doom Eternal](https://www.gamedeveloper.com/design/the-aggressive-resource-management-of-i-doom-eternal-i-) | Quando cada ferramenta resolve uma necessidade diferente, o jogador troca sem ninguém mandar. | A variedade vem da recarga e do papel, sem multa por repetir. |
| Blizzard, [Diablo IV](https://news.blizzard.com/en-us/diablo4/23938756/) | A skill básica não custa nada e ganha efeitos ao lado, em vez de dano. | O golpe básico segue de graça e perde dano; o pesado ganha a função de abrir. |
| Tabelas de TTK de autores de RPG ([Mythstead](https://mythstead.com/game-balancing)) | Enxame 1–3 s, comum 4–8 s, elite 15–20 s, fase de chefe 45–90 s. São alvos de autor, não dado medido. | Ponto de partida das faixas da seção 5, alargado para a variedade que queremos. |

**O que a pesquisa não dá.** Não existe um número de "diversão". A ideia de que o melhor é vencer metade das vezes não se
repetiu num teste controlado grande (2023), e a ligação entre incerteza e prazer em jogos de tabuleiro foi descrita pelo
próprio autor como "um sim muito cauteloso". Por isso as medidas daqui **acusam defeito** (repetição, tempo morto,
luta já decidida, uma skill só); elas não dão nota de diversão. Quem aprova é o usuário jogando.

**Prova das medidas.** O usuário já disse o que é chato: o Ceifador de Restolho e as fases 1 e 2 do Campeão Caído. Se as
medidas não acusarem esses três, estão erradas, e se corrige a medida antes de mexer em qualquer número.

## 3. O jogador falso

**Fiel ao jogo.** A build de cada persona é uma lista de pontos na ordem em que um jogador gastaria. O servidor gasta um
a um pela mesma regra da tela (`SkillTrees.labBuild` → `learn`): nível em que a classe veio, pré-requisitos, rank
máximo. Recusa aparece no relatório como erro da build. Elementalista não tem Piscar porque a build dele não chega lá.

| Persona | Classe e build | Como joga |
|---|---|---|
| `aprendiz_escudo` | Aprendiz (níveis 1 a 4), espada e escudo do vau | cola e bloqueia |
| `aprendiz_lanca` | Aprendiz, lança do vau | bate da ponta e recua |
| `aprendiz_afoito` | Aprendiz, machado do vau | vai para cima e ignora metade dos golpes |
| `elementalista` | Mago, ramo dos elementos | mantém distância e monta as reações (Molhado → Lança, fogo → vento) |
| `arcanista` | Mago, ramo arcano | distância média, guarda mana para a Barreira |
| `mago_afoito` | Mago, build misturada | "porra-louca": cola, solta tudo que está pronto, ignora ~70% dos golpes |
| `guardiao` | Guerreiro, ramo do escudo | cola, bloqueia e contra-ataca |
| `sangue` | Guerreiro, espadão, ramo do Sacrifício | espera a janela, bate pesado |
| `berserker` | Guerreiro, machado, ramo do Ímpeto | "porra-louca" do corpo a corpo |
| `impeto` | a mesma build do berserker | joga com técnica: a diferença entre os dois é só o jeito de jogar |

Cada uma roda em três níveis de habilidade (novato, médio, bom; reação, mira e erro humanos, de LAB_COMBATE 6.5).

**Jogo restrito.** A mesma persona com uma proibição: `so:<skill>`, `sem:<skill>`, `sem_esquiva`, `sem_bloqueio`,
`sem_andar`, `sem_combo` (aperta o que está pronto, sem planejar a ordem).

## 4. As medidas da luta

Por luta, e agregadas por mob, persona e skill (`art/forge/lab/balanco/medidas.py`):

| Medida | O que é | Acusa quando |
|---|---|---|
| **Orçamento de ação** | % do tempo do jogador atacando, defendendo (esquiva, bloqueio, sair), reposicionando, e parado sem ter o que fazer | parado demais, ou um lado só |
| **Ar morto** | sem ameaça e sem oportunidade ao mesmo tempo | acima do limite do papel |
| **Ação do mob** | % do tempo golpeando, perseguindo, e perseguindo **em vão** (atrás do jogador sem encurtar) | mob que não consegue brigar |
| **Fatia da skill** | dano por origem: maior fatia e concentração | uma origem com mais de 60% havendo 3 ou mais |
| **Repetição do jogador** | maior sequência da mesma skill e entropia das ações | mesma ação seguida o tempo todo |
| **Repetição do mob** | entropia dos golpes, golpe mais comum, e **segundos por golpe novo** (a novidade acaba quando?) | luta longa com o repertório esgotado cedo |
| **Tensão** | chance de vitória estimada tick a tick (de lutas parecidas); suspense; % da luta depois de decidida | luta decidida cedo que continua |
| **Ritmo** | alternância perigo ↔ janela por minuto | nunca alterna |
| **Recursos** | mana e stamina no fundo, menor vida | recurso que nunca importa |
| **Escada de habilidade** | dano levado e vitória: novato → médio → bom | igual para todos |
| **Golpe básico** | fração do dano que é sequência, pesado ou o sangramento da arma | mais de 35% (Guerreiro) ou 20% (Mago) |
| **Ritmo de skill** | segundos entre uma skill e a outra, e o maior trecho só clicando | mais de 2,5 a 3 s; mais de 5 s |
| **Prêmio do combo** | fração do dano que só existe por emendar: o a mais do arremate e as reações | abaixo de 6% é enfeite; acima de 25% vira obrigação |
| **Planejar a ordem** | quem aperta o que está pronto contra quem planeja a abertura e o arremate | planejar rende menos |

## 5. O contrato de desfecho

Decisão de projeto; mora em `art/forge/lab/balanco/metas.json`. Duração é a mediana do jogador **médio**; "parado" é
quanto tempo o jogador que não reage aguenta.

| Papel | Duração da luta | Parado, morre em | Vitória do novato / médio / bom |
|---|---|---|---|
| bando (o grupo inteiro) | 6 a 20 s | 15 a 45 s | ≥ 80% / ≥ 95% / 100% |
| comum | 5 a 16 s | 15 a 45 s | ≥ 85% / ≥ 97% / 100% |
| elite | 18 a 45 s | 12 a 30 s | 40 a 95% / ≥ 85% / ≥ 97% |
| mini-boss | 40 a 100 s | 10 a 25 s | 15 a 75% / 55 a 95% / ≥ 85% |
| boss | 200 a 360 s | 20 a 40 s | 0 a 35% / 20 a 70% / ≥ 60% |

- **Confronto pode ser desigual, classe não.** Uma persona pode levar até 2,2× o tempo de outra no mesmo mob; na média
  de todos os mobs, cada uma fica entre 0,75× e 1,33× da curva.
- Mini-boss conta 2 poções de cura e boss conta 4. O Vigia tem o "parado" dele (25 a 65 s): quem não reage fica longe e só
  leva raio.
- **As builds porra-louca não contam em elite, mini-boss e boss.** Elas ignoram os avisos de propósito, e esses papéis
  existem para cobrar a leitura. Aparecem separadas no relatório: matar rápido ou morrer é o certo para elas.
- **Luta sem dano levado não é defeito** (LAB D13, decisão do usuário). Vida perdida nunca é alvo.
- **Só uma skill**, ou só o golpe básico, não pode passar de 60% do resultado do kit inteiro (era 85% na primeira rodada).
- **Variedade** (seção 8): quanto do dano pode ser golpe básico, de quanto em quanto tempo sai uma skill, e quanto o combo
  paga.

## 6. Fases

| Fase | Entrega | Portão |
|---|---|---|
| **B0** | Pesquisa e este plano | — |
| **B1** | Bot fiel: build legal por nível, todas as skills do Mago e do Guerreiro, reações, personas, jogo restrito, dano por origem | nenhuma build recusada; toda skill ativa usada em luta |
| **B2** | Medidas, contrato, relatório, `python -m forge lab balanco` | o Ceifador e o Campeão 1 e 2 saem acusados |
| **B3** | Linha de base: todos os mobs × personas × níveis | tabela "antes" guardada |
| **B4** | Comportamento: Ceifador, Campeão 1 e 2, e os que a base acusar | as acusações somem sem amaciar golpe |
| **B5** | Números: curva do jogador, classes e mobs no laço | contrato cumprido |
| **B6** | Skills: jogo restrito em cada uma | nenhuma dominante, nenhuma inútil |
| **B7** | "Antes e depois", documentos, roteiro de teste no jogo | teste do usuário |

Regras que continuam valendo: número mora no JSON e na forja que o gera; não se tira golpe de assinatura nem se troca a
lição de um mob para passar (LAB D13); combate simples, sem sistema novo.

## 7. Feito (2026-12-25)

Tudo medido no laboratório; **nada testado no jogo de verdade ainda** e nada commitado. A página com o antes e depois é
`art/forge/out/lab/balanco/final.html` (refeita com o comando de 7.5).

### 7.1 Antes e depois

Duração = mediana do jogador médio. Vitória = novato / médio / bom, sem as builds porra-louca de elite para cima. É o
fim da primeira rodada; os números de hoje estão em 8.5. Saqueador, Arqueiro, Capitão, Escorpião de Cinzas e Espírito de
Cristal eram mobs de teste e saíram do jogo na segunda rodada.

| Mob | Vida | Duração | Vitória | Ameaças por minuto |
|---|---|---|---|---|
| Sapo-boi do Brejo (nível 2) | 50 → 50 | 7,7 s → 7,0 s | 100% / 100% / 100% → 100% / 100% / 100% | 12 → 11 |
| Bocudo do Vau (nível 2) | 12 → 48 | 1,4 s → 10 s | 100% / 100% / 100% → 100% / 100% / 100% | 0 → 26 |
| Javali-de-barro (nível 2) | 60 → 60 | 8,7 s → 8,8 s | 100% / 100% / 100% → 100% / 100% / 100% | 8 → 8 |
| Lobo (nível 2) | 45 → 52 | 5,0 s → 6,0 s | 100% / 100% / 100% → 100% / 100% / 100% | 17 → 16 |
| Lobo Corrompido (nível 3) | 75 → 75 | 11 s → 9,8 s | 100% / 100% / 100% → 100% / 100% / 100% | 11 → 10 |
| Ermitão-roda (nível 3) | 44 → 62 | 4,2 s → 7,6 s | 100% / 100% / 100% → 100% / 100% / 100% | 9 → 9 |
| Gárgula de Beiral (nível 4) | 55 → 110 | 8,7 s → 20 s | 100% / 100% / 100% → 100% / 100% / 100% | 18 → 31 |
| Ceifador de Restolho (nível 6) | 210 → 400 | 13 s → 22 s | 100% / 100% / 100% → 90% / 100% / 100% | 9 → 10 |
| Gárgula de Torre (nível 7) | 240 → 310 | 17 s → 21 s | 100% / 100% / 100% → 100% / 100% / 100% | 15 → 18 |
| Vigia do Sepulcro (nível 8) | 480 → 950 | 26 s → 55 s | 100% / 100% / 100% → 60% / 80% / 100% | 23 → 18 |
| Wendigo (nível 9) | 260 → 260 | 12 s → 11 s | 100% / 100% / 100% → 100% / 100% / 100% | 13 → 14 |
| Sino-do-Céu (nível 12) | 38 → 186 | 1,9 s → 6,2 s | 100% / 100% / 100% → 100% / 100% / 100% | 0 → 9 |
| Campeão Caído (nível 15) | 1500 → 7200 | 46 s → 190 s | 100% / 100% / 100% → 40% / 60% / 70% | 12 → 16 |

Da build técnica mais rápida à mais lenta (tempo para matar os mesmos mobs): 1,93× → 1,58×.
O Campeão varia bastante de lote para lote: 205 e 244 s em dois lotes com 5 sementes por célula (vitória 36 / 60 a 68 / 76 a 80%).

**O "antes" não é uma comparação perfeita.** Ele foi medido no começo do trabalho, com três diferenças:
- Os jogadores simulados eram piores: não viam raio, onda nem linha no chão. Parte da mudança em vitória e ameaças é deles.
- Os três bandos (Bocudo, Gárgula de Beiral, Sino-do-Céu) lutavam com **um** mob; agora é o grupo que aparece no jogo.
- O corte da vida do Campeão em 1024 já estava corrigido. No jogo de antes ele caía ainda mais rápido que os 46 s.

### 7.2 O que a medição achou de errado no jogo (e foi corrigido)

| Achado | O que mudou |
|---|---|
| O Campeão tinha 1500 de vida no JSON e **1024 no jogo**: o atributo do vanilla corta sem avisar. | O teto subiu (`RangedAttributeAccessor`). |
| Nas fases 1 e 2 o Campeão escolhia golpes com distância mínima de 3 blocos enquanto rodeava a 2, e ficava até **4 s sem fazer nada**. É o "entediante". | Sem espaço, troca de golpe na hora. Paciência e recargas menores. |
| O segundo golpe de um combo rápido, do mob ou do mago, sumia na invulnerabilidade do vanilla. | Golpes de skill e de sequência não dependem mais dela. |
| Com isso, o leque de vento de perto acertava 5 vezes em 1 s. | Ondas a menos de 10 ticks uma da outra ferem a mesma pessoa uma vez. |
| Quem batia de longe se curava 2% por segundo **durante** a luta. | A vida só volta fora de combate. |
| As poções de cura do vanilla (4 e 8 pontos) não valiam nada com 100 a 400 de vida. | Passaram a uma fração da vida máxima (`combat/default.json`, `potion`); desde a segunda rodada, aos poucos (8.3). |
| Mob que se afastava sozinho além da coleira desistia e se curava inteiro com o jogador do lado (Vigia, Gárgula de Beiral). | Só desiste se o jogador também estiver fora (`pulledBeyond`). |
| Com uma **quina** entre os dois, mob e jogador colados: o mob ficava parado para sempre, e o jogador se curava ali. | O mob dobra a quina (`GeoRpgMob.stepIntoSight`). |
| O combo **Esmagar era impossível**: No ar durava 30 ticks (15 em mob grande) e a Lança mais rápida depois do Tremor cai 29 a 36 ticks depois. | Tremor deixa 40 (rank 5: 50) e mob grande fica 75% do tempo. |
| Combinar elementos não rendia mais que soltar tudo na recarga. | Incêndio 36% → 48%, Esmagar 60% → 85%, e a Lança sozinha um pouco menos. Sem combinar, o Elementalista rende 0,89 (32 lutas de cada lado; em lotes de 6 o número oscila de 0,87 a 1,11). |
| O golpe básico do machado sozinho valia o kit inteiro do Ímpeto, e o Arrastão piorava a luta. | Machado −11%, Arrastão, Salto e Arremesso para cima. Só o golpe básico: 0,66 do kit (porra-louca) e 0,84 (técnico). |
| O Arcanista de nível 5 era 84 a 100% Projétil: a Explosão pedia Projétil 2 e comia os 3 pontos. | A Explosão pede Projétil 1. |
| A Robustez 5 e a Lâmina Faminta davam ao Sacrifício o dobro da cura das outras builds: 15 vitórias em 15 no Campeão, até no nível novato. | Regeneração em combate de 50% para 10%; cura da Lâmina até 10%. |
| O Guardião apanhava igual a quem não tem escudo, batendo menos. | A Maestria de Escudo também segura mais dano (+3 a +15 pontos); Golpe de Escudo mais forte. |
| 86 a 90% dos raios do Vigia se resolviam andando em círculo. | Metade deles mira onde o jogador vai estar: escapa quem muda o passo na trava. |
| O Ceifador perseguia mais devagar que o jogador andando, e na fase 1 só a Ceifa cabia. | Persegue correndo, a Passada puxa e emenda, a Ceifa trava por um tempo sorteado, a Roda entra na luta. |

### 7.3 Peças novas no JSON dos mobs e das skills

- `next` (num golpe): emendas, com `on` (`hit` ou `miss`), `chance`, `delay_ticks` e `window_ticks`.
- `hold` (num golpe): trava no meio da armação por um tempo sorteado, para o ritmo não ser decorado.
- `push: "pull"` (num impacto): puxa em vez de empurrar.
- `lead` (num raio): 0 mira onde o jogador está, 1 onde ele vai estar.
- `spell_rules/default.json`: quanto No ar dura por porte.
- `potion` e `out_of_combat.health_regen_percent` em `combat/default.json`.
- `block_bonus` (atributo de passiva): pontos a mais na % que o escudo segura.

### 7.4 O que a medição acusava no fim da primeira rodada

- **Vigia do Sepulcro contra mago** é um confronto ruim: o mago leva o dobro do tempo do guerreiro, e o mago de nível
  novato quase nunca vence. Pode ser a graça do mob; a decisão é de projeto.
- **Campeão:** o tempo morto ainda passa um pouco do limite contra os magos, que esperam a recarga de longe.
- **Guardião e Ímpeto técnico** faziam 84 a 85% do resultado só com o golpe básico, bem no limite de 85% da época
  (resolvido na seção 8). Bloquear e esquivar valem o mesmo para o Guardião: um substitui o outro.
- **Sem item:** espadão e machado não têm arma da segunda faixa de nível.
- **As lutas são poucas por célula** (2 ou 3 sementes; 5 nos chefes): uma vitória a mais ou a menos muda 20 a 30 pontos
  numa build. As conclusões acima vêm de somas maiores.

### 7.5 Como rodar

Da pasta `art/`:

```
python -m forge lab balanco base --lote NOME                 todos os mobs × builds × níveis (~6 min)
python -m forge lab balanco restrito stubble_reaper --lote R  só uma skill, sem cada skill, sem esquivar...
python -m forge lab balanco ver r3a --contra final --restritos rr3a --abrir
python -m forge lab balanco chefe fallen_champion --lote C   a bateria de um chefe com fases (seção 9)
python -m forge lab balanco armas --lote A                   a mesma build com cada arma (seção 10.3, ~5 min)
python -m forge lab balanco compara antes depois             duas linhas de base lado a lado
python -m forge lab balanco aplicar                           repõe os números depois de rodar uma forja
```

Um número novo entra em `art/forge/lab/balanco/numeros.json`, com o porquê, e `aplicar` escreve no JSON do mod sem mexer
no resto do arquivo. A forja chama a mesma camada ao gravar, então refazer a arte não desfaz o balanço.

O roteiro de teste no jogo das duas rodadas está em 8.6.

## 8. Segunda rodada: skill e combo no lugar do clique (2026-12-25)

O usuário leu o relatório da primeira rodada e pediu mais: o golpe básico ainda mandava na luta, e um RPG de ação tem de
ser de skills e combos. A regra dada: **a variedade tem de ser a melhor escolha, sem sistema que obrigue a variar**.

### 8.1 O que estava errado

- Só com o golpe básico, o Guerreiro fazia de 66 a 85% do resultado do kit inteiro. Aprender skill mudava pouco.
- Depois de uma skill, o corpo ficava preso até o fim da animação. Emendar duas era mais lento do que clicar no meio.
- Nenhuma skill física fazia diferença para a seguinte. A ordem não importava.

### 8.2 O desenho

1. **O golpe básico é o elo, não o prato.** A sequência bate metade do que batia e o pesado 62%. Continua de graça e sem
   recarga. A força das skills que usam a arma saiu do golpe pesado e virou um número próprio (`skill_power` na família
   da arma), então cortar um não corta o outro.
2. **Abertura e arremate.** Algumas skills, e o golpe pesado de qualquer arma, deixam o alvo **Desequilibrado**. Outras
   cobram: doem mais em quem está Desequilibrado, atordoado ou no ar, e gastam a abertura.

   | Papel | Guerreiro | Mago arcano |
   |---|---|---|
   | Abre (3 s) | Investida, Golpe de Escudo, Arrastão, Arremesso, Avanço de Muralha; o pesado, por 2,5 s | Explosão Arcana, Linha de Ley, a última seta do Enxame |
   | Arremata | Golpe Esmagador, Golpe de Sangue, Salto Esmagador (+50%) | Linha de Ley, Enxame Rúnico (+35%) |

   O Mago dos elementos já tinha o combo dele, as reações.
3. **As skills se emendam.** Uma skill corta o fim da anterior 3 ticks depois do impacto. A apertada cedo demais entra numa
   fila de 8 ticks e sai sozinha. A espera entre skills de arma caiu para 4 ticks.
4. **Recargas menores no Guerreiro:** Investida 6 s, Golpe de Escudo 5 s, os arremates 7 s no rank 1.
5. **O Aprendiz fica só com o golpe básico** (decisão do usuário). Uma versão desta rodada lhe dava Investida e Golpe
   Esmagador; saiu. Como o golpe básico bate metade, a vida dos mobs dos níveis 1 a 4 caiu junto (8.5), e ele fica fora do
   contrato de variedade.

**O que ficou de fora de propósito**, por ser o tipo de regra que obriga a variar: multa por repetir a mesma skill, bônus
por usar skills diferentes em seguida, barra de combo, e golpe básico que custa stamina. A variedade sai da recarga e do
papel de cada skill. O Desequilibrado é um estado que uma skill deixa e outra aproveita; não há barra de equilíbrio.

### 8.3 A poção

Regeneração grande no lugar de vida na hora: a poção de cura devolve 35% da vida máxima em 10 s, e a forte 50%. Recarga de
20 s. Quem bebe com o golpe já vindo morre igual: bebe-se antes de precisar. Mora em `combat/default.json`, `potion`.

### 8.4 O contrato de variedade

`metas.json`, bloco `variedade`, conferido em toda bateria:

| Medida | Limite | Antes | Agora |
|---|---|---|---|
| Resultado jogando só com o golpe básico, sobre o do kit inteiro | até 60% | 66 a 85% (Guerreiro) | 21 a 28% (Guerreiro) |
| A melhor skill sozinha, sobre o kit inteiro | até 60% | 59% (Lança de Pedra) | até 48% nas builds técnicas; 64% no mago porra-louca, só com a Bola de Fogo |
| Dano que é golpe básico | 35% Guerreiro, 20% Mago | 27 a 39%, 0% | 9 a 20%, 0% |
| Uma skill a cada | 2,5 s | 1,9 a 2,6 s (Guerreiro), 1,3 s (Mago) | 1,6 a 1,8 s, 1,3 s |
| Maior trecho só clicando | 5 s | até 4,5 s | até 3,4 s |
| Dano que só existe pelo combo (builds técnicas) | 6 a 25% | 0 a 6% | 6 a 12% |

- O **teto** do combo é a parte que protege a regra do usuário: acima de 25%, quem não decora a ordem fica sem classe.
- As duas primeiras linhas comparam lotes com mobs parecidos, não idênticos: o de antes tinha a Gárgula de Torre no lugar do
  Lobo e do Javali.
- Quem aperta o que está pronto rende praticamente igual a quem planeja a ordem (0,99 a 1,08 do resultado; a oscilação
  de 12 lutas fica por volta de 0,1). A primeira versão da regra exigia que planejar rendesse 8% a mais, e foi trocada: jogar
  variado já abre e arremata sozinho, e era isso que se queria. O que se mede agora é se o combo paga e se planejar não
  atrapalha.

### 8.5 Os mobs depois da mudança

Duração do jogador médio e vitória novato / médio / bom. "Antes" é o fim da primeira rodada, com a régua de hoje. A
página é `art/forge/out/lab/balanco/r3a.html`.

| Mob | Vida | Duração | Vitória |
|---|---|---|---|
| Lobo (nível 2) | 52 → 32 | 6,0 s → 7,5 s | 100 / 100 / 100% |
| Javali-de-barro (nível 2) | 60 → 32 | 8,8 s → 8,9 s | 100 / 100 / 100% |
| Sapo-boi do Brejo (nível 2) | 50 → 30 | 7,0 s → 7,8 s | 100 / 100 / 100% |
| Bocudo do Vau (bando de 4, nível 2) | 48 → 28 | 10 s → 10 s | 100 / 100 / 100% |
| Lobo Corrompido (nível 3) | 75 → 41 | 9,8 s → 10 s | 100 / 100 / 100% |
| Ermitão-roda (nível 3) | 62 → 35 | 7,6 s → 8,8 s | 100 / 100 / 100% |
| Gárgula de Beiral (par, nível 4) | 110 → 50 | 20 s → 20 s | 100 / 100 / 100% |
| Ceifador de Restolho (nível 6) | 400 → 400 | 22 s → 24 s | 90 / 100 / 100% |
| Gárgula de Torre (nível 7) | 310 → 310 | 21 s → 17 s | 90 / 100 / 100% |
| Vigia do Sepulcro (nível 8) | 950 → 950 | 55 s → 59 s | 60 / 93 / 100% |
| Wendigo (nível 9) | 260 → 260 | 11 s → 9,8 s | 100 / 100 / 100% |
| Sino-do-Céu (trio, nível 12) | 186 → 315 | 6,2 s → 6,2 s | 100 / 100 / 100% |
| Campeão Caído (nível 15) | 7200 → 8400 | 190 s → 263 s | 20 / 80 / 100% |

- **Arcanista:** era a build mais lenta, 1,27 a 1,34 da mediana. Linha de Ley e Enxame batem uns 10% mais, a Explosão 18%
  e o Projétil 5%. Ficou em 1,13, igual ao Elementalista (1,14) e entre os Guerreiros técnicos (0,84 a 1,29).
- **Sino-do-Céu:** voava mais devagar do que um mago andando para trás, e o trio morria sem dar um golpe. Agora alcança.
- **Lança de Pedra:** recarga de 4 para 5 s no rank 1; a Bola de Fogo e a Lâmina de Vento batem uns 8% mais. O
  elementalista ganha rodando os elementos, não esperando a Lança.
- **Ceifador:** a Passada tem recarga maior, para não ser sempre ela.

**O que a medição ainda acusa:**
- **Campeão:** medido de novo com os soldados em campo (R9 da reforma, 2026-12-25; lote `cr9j`, arena `salao_campeao`, 10 sementes por
  célula). Vida 8400 → 7600, dano 25 → 28,5: **249 s, vitória 34 / 58 / 72%**; tempo morto de 16% na fase 3 e abaixo do limite nas outras.
  No nível médio os magos vencem de 70 a 100% e os Guerreiros de 30 a 50%: a distância entre as classes ficou para decidir. Contas e motivos em CAMPEAO_REFORMA.md, "R9".
- **Vigia:** 18 a 20% de tempo morto, e o elementalista leva três vezes o tempo do Sacrifício.
- **Guardião** é o Guerreiro mais lento (1,29 da mediana): troca dano por bloqueio.
- **A luta do Campeão** oscila muito entre baterias: com os mesmos números, o médio
  venceu 67% numa e 47% na outra, em 15 lutas.

### 8.6 Roteiro de teste no jogo

A página com o antes e depois: `art/forge/out/lab/balanco/r3a.html`.

**Combo e golpe básico**
1. **Aprendiz** contra lobos e javalis, só no clique: a luta dura uns 8 s. Está curta, longa ou boa?
2. **Guerreiro de nível 5** com Investida e Golpe Esmagador, uma em seguida da outra: aparece o sinal de desequilíbrio no
   mob, o som do arremate e o número laranja com "!"?
3. **Segure o ataque** com cada arma: o golpe pesado desequilibra?
4. **Guerreiro:** Investida, Golpe Esmagador, Arrastão, Salto, sem esperar a animação acabar. Emendam sem engasgo? Aperte a
   segunda skill cedo demais: ela sai sozinha?
5. **Só clicando** contra o Ceifador: tem de parecer claramente pior.
6. **Arcanista:** Enxame e depois Linha, e o contrário. As duas ordens arrematam?
7. O sinal de desequilíbrio atrapalha a visão num bando? O som do arremate está baixo demais ou alto demais?

**Mobs e recursos**
8. **Poção de cura** com metade da vida: a barra sobe aos poucos por 10 s. Beber antes do perigo parece natural?
9. **Campeão Caído** (`/oldstories setlevel 20`, no salão): sobra tempo com ele parado nas fases 2 e 3?
10. **Ceifador de Restolho** (nível 6): corra dele. A Passada puxa você de volta? A Ceifa às vezes demora mais para sair?
11. **Vigia do Sepulcro** (nível 8): ande em círculo. Parte dos raios tem de pegar; mudar de lado quando o fio trava salva.
12. **Sino-do-Céu** (nível 12) com um mago: o trio alcança você?
13. **Elementalista:** Tremor e, em seguida, Lança carregada. O Esmagar sai sem pressa sobre-humana?
14. **Guardião:** segure o escudo num combo. O dano que passa parece pequeno o bastante para valer o escudo?

## 9. O chefe com fases: Campeão Caído no nível 20 (2026-12-27)

Pedido do usuário: nível 20, balanço final com builds, níveis e jeitos de jogar diferentes, das duas classes, e a resposta golpe a golpe (o
que repete, o que erra, o que não dá para desviar, o que não aparece, se a sombra serve para alguma coisa).

### 9.1 A bateria
`python -m forge lab balanco chefe <mob>` (de `art/`) junta cinco perguntas num lote só e escreve a ficha no terminal e a página
`out/lab/balanco/<lote>_chefe.html`:

| Parte | O que responde |
|---|---|
| principais | as builds da árvore em novato, médio e bom |
| extras | builds tortas (tudo em força, tudo em vida, sem rumo) e armas menos comuns |
| níveis | o médio chegando 5 e 2 níveis abaixo e 2 acima |
| oráculo | quem reage perfeito: o que ainda acerta é golpe sem saída |
| variantes | a mesma luta sem uma peça (`variantes_mob.json`: sem a sombra, sem os soldados) |

Opções: `--lote <nome>`, `--contra <lote antigo>` (põe o antes em cinza), `--achados <arquivo>` (uma linha por achado), `--ver` (só lê o lote já
lutado), `--abrir`.

**Medidas novas** (`chefe.py`): parte de cada golpe por fase; vaivém A-B-A; diferentes a cada cinco; acerto por uso e por corte; **desviado**
(o jogador leu e saiu) separado de **no vazio** (não tinha ninguém ali); chance de levar o golpe por resposta (esquiva, andar, escudo); e, da
sombra, golpes por minuto, quanto ameaça, o que vira cada investida e o maior tempo parada.

### 9.2 Resultado
> Medido na escala velha de números (vida 11500). A escala mudou no mesmo dia, com mais lutas por build: o resultado que vale está em 10.4.

Lote `campeao_final` (441 lutas) contra `n20a` (351 lutas, números antigos), builds jogadas com técnica.

| | antes | agora |
|---|---|---|
| Vitória novato / médio / bom | 100 / 100 / 100% | **13 / 61 / 80%** |
| Médio: Mago e Guerreiro | 100 e 100% | **61 e 62%** |
| Duração (médio) | 141 s | 213 s (Mago 249, Guerreiro 196) |
| Ar morto | 11% | 10% (Mago 14 / 12 / 12% por fase; Guerreiro 7 / 7 / 8%) |
| Vaivém A-B-A por fase | 22 / 16 / 20% | 8 / 7 / 10% |
| Vitória sem a sombra (71% com ela) | | 96% |

- **Por build (médio):** Guardião 79%, Arcanista 71%, Sacrifício 57%, Elementalista 50%, Ímpeto 50%. São 14 lutas por build: diferença de menos de uns 20
  pontos é ruído.
- **Por nível (médio):** 15 = 0%, 18 = 20%, 20 = 61%, 22 = 90%.
- **Cada fase aperta mais:** a vida perdida por minuto sobe de 40 para 49 e 70% no Mago, e de 53 para 78 e 89% no Guerreiro.

### 9.3 Erros do jogo que a medição achou
| Erro | Conserto |
|---|---|
| em 1 de cada 15 lutas ele saltava do pilar para dentro de uma parede | `BossMoveRunner.clearLanding`: confere se cabe no pouso e se o arco está livre |
| a sombra **esquecia o jogador** atrás de um pilar e ficava parada até 8 s | `GeoRpgMob.ownerTarget`: o invocado caça quem o chefe caça |
| a sombra prendia na quina do pilar (os olhos veem, o corpo não passa) | `ShadeCombatGoal.detour`: 5 ticks parada, contorna |
| cada magia erguia e empurrava o Campeão | `knockback_resistance` no JSON do mob |

### 9.4 Números
Todos em `numeros.json`, com o porquê. Vida 7600 → 11500 (5000 na escala nova, seção 10), dano 28,5 → 42; os combos doem menos por corte e os golpes de longe mais; leque e fenda só de mais
longe; a sombra aperta junto (`press`) e fica menos atordoada; `memory` (o golpe recém-usado pesa menos no sorteio). **Golpe de Sangue:** custo 6% → 4% da vida, e
o espadão bate cheio (era 85%).

### 9.5 O que continua desigual
- **Lança e maça** venciam menos que as outras armas. Resolvido em 10.3.
- **Corte atrasado** é o golpe mais usado (19 a 25%) e acerta pouco (6% no Mago, 27% no Guerreiro). É lido e desviado, quase nunca no vazio: serve para encurtar a distância.
- **Contra-ataque da guarda** sai em até 1% dos golpes: só quando o jogador bate na guarda dele com golpe fraco.
- **Soldados:** 71% de vitória com eles, 80% sem. A diferença cabe no ruído.
- **Tudo em vida** (Mago resistente) nunca vence: a luta passa de 7 minutos e as poções acabam.

### 9.6 Roteiro de teste no jogo
Compilar servidor e cliente. `/oldstories setlevel 20`, no salão.
1. **Do começo ao fim, com cada classe.** Deu uns 3 a 4 minutos? Perder parece justo?
2. **Fase 1:** ele alterna os golpes, ou você sente que repete o Corte atrasado?
3. **Fase 1 e 2, Guerreiro:** o leque e a fenda de perto dão para rolar?
4. **Fase 3:** fique atrás de um pilar. A sombra vem atrás de você, sem parar no ar?
5. **Fase 3:** a sombra aperta na medida, ou vira bagunça com os dois ao mesmo tempo? É o que o laboratório não sabe dizer.
6. **Sacrifício:** o Golpe de Sangue a 4% ainda parece uma troca?

## 10. A escala dos números, e as armas (2026-12-27)

Pedido do usuário: 11.500 de vida já no primeiro ato é número demais. Manter as proporções e diminuir os números absolutos; e acertar a lança e a maça.

### 10.1 De onde vinha o inchaço
Do que cada ponto de atributo soma. Um ponto de FOR dava 1 de ataque e um de INT dava 2 de Poder Mágico, então o ataque ia de 8 no nível 1 a 49 no 20, e a vida dos mobs
tinha de correr atrás. Dividir tudo por um número só não resolve: o começo ficaria com espada de 1 de ataque, e a subida seria igual. A saída foi **achatar a subida**:

| | antes | agora |
|---|---|---|
| FOR, por ponto | 1 de ataque | **0,35** |
| INT, por ponto | 2 de Poder Mágico | **0,7** |
| VIT, por ponto | 10 de vida | **8** |
| Vida por nível | 5 | **7** |
| Arma de ferro / aço | 5 / 8 | **4 / 5** |
| Cajado do Véu | 15 | **13** |

O que isso dá, com 2 pontos por nível no atributo principal:

| Nível | Ataque físico | Poder Mágico | Vida (sem VIT) |
|---|---|---|---|
| 1 | 8 → 6 | 17 → 14 | 100 → 100 |
| 5 | 16 → 9 | 33 → 19 | 120 → 128 |
| 20 | 49 → 20 | 93 → 40 | 195 → 233 |
| 50 | 109 → 41 | 213 → 82 | 345 → 443 |

No nível 50, um chefe com a duração do Campeão pediria uns **10 mil** de vida; na escala velha, uns 26 mil.

**Vida dos mobs** (o dano deles não mudou): cada um desceu o tanto que o dano do jogador desceu no nível dele.

| Mob | antes | agora | | Mob | antes | agora |
|---|---|---|---|---|---|---|
| Bocudo do Vau | 7 | 5 | | Sino-do-Céu | 105 | 51 |
| Gárgula de Beiral | 25 | 16 | | Wendigo | 260 | 135 |
| Sapo-boi do Brejo | 30 | 22 | | Gárgula de Torre | 310 | 170 |
| Lobo | 32 | 25 | | Ceifador de Restolho | 400 | 225 |
| Javali-de-barro | 32 | 24 | | Vigia do Sepulcro | 950 | 485 |
| Ermitão-roda | 35 | 26 | | Soldado sem Rosto | 130 | 57 |
| Lobo Corrompido | 41 | 31 | | Sombra do Campeão | 200 | 90 |
| | | | | **Campeão Caído** | 11500 | **5000** |

**Foi junto, para não mudar de força:** a Barreira Arcana (o escudo era uma fatia do Poder Mágico), a cura da Lâmina Faminta (uma fatia do dano), a guarda do Campeão e o
atordoamento da sombra (contam dano), as magias antigas com INT na conta e o tamanho do número de dano na tela. A ficha do personagem mostra o ataque com uma casa decimal.

**A primeira tentativa** achatava mais (0,25 por FOR, 0,5 por INT, chefe em 4.400). Aí quem punha tudo em vida e escudo vencia sempre: o dano era quase todo da arma, e a força não
valia o ponto.

### 10.2 As lutas continuaram as mesmas?
`balanco compara escala_antes escala_final2`, 467 lutas de cada lado: por mob, a duração ficou entre 0,90 e 1,06 da antiga e a vitória não saiu do lugar nos mobs comuns.

### 10.3 As armas
`python -m forge lab balanco armas`: a mesma pessoa, a mesma build e os mesmos atributos em 9 mobs; só muda a arma e a maestria dela. É dano por segundo dividido pela mediana.

| | Aprendiz, vau | arma solta | com escudo |
|---|---|---|---|
| Espada de ferro | 0,97 → 0,93 | 1,04 → 1,00 | 1,03 → 1,00 |
| Machado | 1,28 → **1,21** | 1,10 → 1,10 | 1,02 → 0,99 |
| Lança | 0,86 → 0,90 | 1,09 → 1,06 | 1,01 → 1,02 |
| Maça | 0,90 → **1,02** | 0,82 → **0,96** | 0,72 → **0,93** |
| Espadão | 1,08 → 1,03 | 0,90 → **0,97** | |

- **Maça:** era fraca em todas as lutas, não só no chefe. Golpe básico +33%, pesado +24%, força nas skills 240 → 290, e o Golpe Esmagador ganhou reforço com ela.
- **Lança:** só era fraca do nível 1 ao 4, quando tudo é golpe básico. Básico +20%, pesado +8%. Os 19% contra o Campeão (9.5) eram mais da
  build que da arma: o Lanceiro põe um quinto dos pontos em Agilidade e luta sem escudo. Continua perdendo (0 de 9) batendo quase o mesmo que o Ímpeto: morre antes.
- **Espadão:** o Golpe Esmagador bate cheio (era 85%).
- **Machado:** golpe básico 6% menor (sobrava no Aprendiz) e força nas skills 250 → 270 (faltava no Ímpeto, 10.4).

### 10.4 O Campeão na escala nova
Lote `campeao_5000`, 511 lutas. Depois dele, dois retoques para aproximar as classes, o machado acima e a defesa mágica 25 → 30, conferidos em `campeao_i` (120 lutas, só o médio).

| | resultado |
|---|---|
| Vitória novato / médio / bom | 27 / **60** / 76% (o médio já com os retoques) |
| Médio: Mago e Guerreiro | **69 e 54%** (antes dos retoques, 73 e 53%) |
| Médio, por build | Arcanista 71, Guardião 71, Elementalista 67, Ímpeto 50, Sacrifício 42% |
| Duração (médio) | 203 s |
| Por nível, 15 / 18 / 20 / 22 | 5 / 10 / 61 / 85% |
| Sem a sombra | 89%, contra 71% com ela |
| Sem os soldados | 79%, contra 71% com eles |

Com 24 lutas por build, diferença de menos de uns 15 pontos entre builds é ruído. **O Mago ainda vence mais que o Guerreiro**; os 61 e 62% da seção 9 foram sorte de poucas lutas.
XP 1500 → 2300: no nível 20 cada nível pede mais XP, e assim a vitória continua valendo cerca de um quarto de nível, como valia no 15.

### 10.5 Para escrever conteúdo novo nesta escala
- **Arma:** o tier soma pouco (vau 3, ferro 4, aço 5). Quem faz a arma é a sequência, o pesado e a força nas skills, em `weapon_family`.
- **Skill:** dano em `power` (porcentagem do ataque). Dano fixo ou somado por INT envelhece quando a escala muda.
- **Escudo, cura ou limite que conta dano:** refazer a conta se o dano mudar de escala. Não aparece em busca por "dano".
- **Vida de mob:** pelo tempo de luta (seção 5), com `balanco base <mob>`. Não copiar números de documento antigo.
- **Arma refinada:** `--refino N` luta com todas as armas em +N. Números e resultado em `REFINO.md`, seção 1.
- **Arma nova:** entra em `ARMAS` (`balanco/armas.py`) e passa pelo teste; de 0,9 a 1,1 está boa.

### 10.6 Roteiro de teste no jogo
Compilar servidor e cliente. Personagem antigo se ajusta sozinho: os pontos ficam, só vale menos cada um.
1. **Ficha e números na tela:** o ataque com casa decimal incomoda? O número de dano está de um tamanho bom?
2. **Lobo e Javali-de-barro no nível 1 a 3**, com as armas do vau: a luta parece a mesma de antes?
3. **Maça**, solta e com escudo: agora dá vontade de usar?
4. **Mago com a Barreira:** ela segura o mesmo que segurava?
5. **O Campeão** no nível 20 (roteiro 9.6).

## 11. Os dois cajados (2026-12-31)

O Cajado do Véu e a cópia pulsante saíram do jogo. Os dois eram tier 2 com os mesmos números e pediam só INT 3: o mago pegava no nível 2 o que
usaria até o 20. No lugar deles:

| | Poder Mágico | Mana | Pede | Runa |
|---|---|---|---|---|
| Galho Retorcido (tier 1) | **11** | 10 | INT 3 | 0 |
| Cajado Chamuscado (tier 2) | **13** | 20 | INT 10 | 1 |

- **O Chamuscado fica com o 13 antigo**, porque a vida dos mobs e do Campeão foi medida com ele. As personas do balanço trocam de cajado no nível 8.
- **Quanto vale a troca:** 11,6% de Poder Mágico no nível 5, 9,3% no 8 e 5,2% no 20.
- **A mana do cajado quase não pesa**; o poder pesa. Jogador médio, 24 lutas por linha, Ceifador no nível 6 e Gárgula de Torre no 7:

| Poder / mana | Elementalista (Ceifador, Gárgula) | Arcanista | Vitória dos dois |
|---|---|---|---|
| **11 / 10** | 24,8 e 24,5 s | 25,7 e 20,0 s | 92 a 100% |
| 11 / 20 | 24,4 e 22,7 s | 25,8 e 20,0 s | 100% |
| 12 / 10 | 22,0 e 23,1 s | 23,2 e 19,1 s | 100% |

- O contrato da elite (18 a 45 s, médio ≥ 85%) segue valendo. No lote `cajados_1` (10 lutas por linha), o Guerreiro levou de 17 a 25 s no Ceifador e de 10 a 28 s
  na Gárgula. O mago fica do lado lento dessa faixa até trocar de cajado.
- O mago porra-louca passa quase 30% da luta sem mana e vence metade na Gárgula; ele não conta em elite (seção 5).
- **Não medido:** o Campeão com o Chamuscado. Os números são os do cajado antigo, então vale a seção 10.4.
- **Falta no jogo:** nenhum baú, loja ou missão entrega um cajado; hoje, só criativo ou `/give`.
