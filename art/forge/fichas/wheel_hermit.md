# Ficha: Ermitão-roda (`wheel_hermit`)

> Status: ficha aprovada pelo usuário (2026-12-17), com a defesa da concha; forma aprovada (2026-12-17); as 13 animações aprovadas e instalado em 2026-12-17;
> aguarda teste no jogo e a zona de spawn.
> Revisão: https://claude.ai/artifact/3hbrnXz6pCWbvVqfaxG5yz (slug 15dd82a6-463f-41e1-af89-295a83cba561)
> Variação escolhida: "concha-roda" (1 de 3; as outras eram o Búzio alto e a Concha de destroços).

## Conceito
- **Uma frase:** um ermitão do tamanho de um cachorro que carrega nas costas uma concha enrolada em disco, em pé como
  uma roda; enterrado na praia, é só uma concha velha meio coberta de areia, até alguém passar perto.
- **Papel:** comum. **Nível:** 3.
- **Impressão no jogador:** estranhamento. A praia parece cheia de conchas de enfeite, e algumas têm dois olhinhos de
  fora. Depois do primeiro susto o jogador passa a desconfiar de toda concha.
- **Onde vive:** Campina, litoral oeste (zona de nível 1 a 5): a prainha do naufrágio, a areia perto da Gruta da maré
  e do Farol da ponta. De 2 a 4 por trecho de praia, uns enterrados, outros passeando.
- **Natureza (GDD §9.1):** Bestial. Bicho da praia, sem magia; o estranho é o jeito dele, não a origem.
- **Lore (gancho do naufrágio):** o ermitão-roda enfeita a concha com o que a maré traz, e o que a maré traz para a
  prainha vem do casco encalhado: corda, caco de garrafa, moeda velha, rede. Os pescadores da foz dizem que, quem quer
  saber o que o navio levava, olha as conchas. Gancho para o marcador 2 (Naufrágio da prainha) de
  `docs/CAMPINA_PONTOS.md`: uma side quest pode pedir os enfeites (ver Drops).
- **Referências:** nenhuma imagem. Base anatômica: o caranguejo-ermitão (*Paguroidea*): dois pares de patas de andar,
  pinça direita maior, olhos em pedúnculo, antenas longas. A concha é inventada: espiral plana como a de um amonite.
- **Lição:** desconfiar do chão (o bote da areia) e sair de lado da roda (a investida reta), batendo na janela em que
  ele fica tonto.

## Forma
- **Plano de corpo e tamanho:** `multileg`. Cerca de 1 bloco de altura (o topo da concha) × 1,3 de comprimento
  (concha mais o caranguejo saindo na frente) × 1 de largura (patas abertas). Hitbox 0,9 × 0,95.
- **Silhueta:** de perfil, uma roda grande com um caranguejo agarrado embaixo, na frente. De frente, um disco estreito
  e alto sobre patas abertas e duas pinças. De longe lê como "uma roda que anda".
- **Proporções:** a concha é ~70% do volume. Disco de ~15 px de diâmetro, em pé no plano do movimento (eixo da espiral
  na horizontal, de lado a lado). A volta mais externa tem ~6 px de grossura e as de dentro afinam, então os lados do
  disco mostram a espiral em relevo, em degraus. A boca da concha fica embaixo e na frente; o caranguejo sai dela.
  A concha fica a ~1 px do chão, sustentada pelas patas.
- **Ponto focal:** os **olhos em pedúnculo**: hastes finas e altas, cada olho uma bolinha escura e brilhante com um
  texel de brilho, que viram cada um para um lado. Junto deles, a **boca da concha** em nácar rosado, a parte mais clara
  do bicho. O resto da concha é mais escuro que esse par.
- **Onde vai o detalhe:** (1) a cara: pedúnculos com olho e pálpebra de anel, dois pares de antenas (as longas em
  `taper_chain` com dobra, as curtas em forquilha), as peças da boca (maxilípedes) que mexem, a frente da carapaça com
  espinhos; (2) as pinças: a direita grande e grossa (dedo fixo e dedo móvel com dentes, punho com tubérculos), a
  esquerda menor e mais fina, ambas com cerdas; (3) a concha: espiral em segmentos com costelas e o lábio da boca
  saliente.
- **Elementos marcantes:** a roda, os olhos em haste, a pinça grande, os enfeites do naufrágio presos na concha.
- **Enfeites (penduricalhos):** peças de geometria que só aparecem em algumas variantes (alpha 0 nas outras, como os
  anzóis do Bocudo): corda enrolada na concha com uma moeda furada pendurada (balança com `hang` + `follow_through`),
  um caco de garrafa verde encravado, um pedaço de rede com bóia de cortiça, cracas.
- **Orçamento:** ~100 a 130 cubos (acima do comum por causa da espiral e dos enfeites), ~35 ossos, k=2.

## Cor
- **Rampas:** cor livre, derivadas da casa.
  - Concha: creme de osso (Pergaminho, croma baixo) com faixas espirais marrom-terra que acompanham as voltas; as
    costelas mais claras, os vãos mais escuros. Gasta e esbranquiçada no ponto que roça a areia.
  - Boca da concha: nácar rosado, com um reflexo frio (Pergaminho puxado para o Véu, bem claro).
  - Caranguejo: laranja-coral apagado (Chama dessaturada e escurecida), mais claro nas juntas e nas pontas das patas,
    pontas das pinças escuras (Tinta + Terra), cerdas em creme.
  - Olhos: quase pretos com o texel de brilho; pedúnculo coral claro.
- **Variantes** (sorteadas ao nascer; 6 texturas):
  1. creme com faixas, sem enfeite;
  2. creme com faixas, corda e moeda;
  3. coral rosado, sem enfeite;
  4. coral rosado, caco de garrafa;
  5. cinza-azulado escuro (concha velha, achada no fundo) coberta de cracas;
  6. cinza-azulado escuro, cracas, rede e bóia.
- **Brilho:** nenhum. Só o texel claro dos olhos e o nácar claro da boca.
- **Evitar:** caranguejo vermelho-vivo de desenho; concha lisa sem espiral nos lados (vira disco de plástico); olho
  grande e redondo (fica fofo).

## Articulações
`root`; `shell` (a roda inteira, pivô no centro da espiral: gira na rolada e balança na marcha), com `trinket_*`
(enfeites; a moeda em `hang`); `body` (o caranguejo, pivô na boca da concha: recolhe para dentro) com `head` →
`stalk_l`/`stalk_r` (pedúnculos) → `eye_l`/`eye_r`, `ant_l`/`ant_r` (antenas longas, 4 gomos) e `antule_l`/`antule_r`
(curtas), `mouth_l`/`mouth_r` (maxilípedes); `claw_r` (grande: `arm_r` → `wrist_r` → `palm_r` → `finger_r`) e `claw_l`
(pequena, mesma cadeia); patas de andar `leg_1l`, `leg_2l`, `leg_1r`, `leg_2r`, cada uma com 3 segmentos e a ponta.

## Animações
| Nome | Duração | O que acontece |
|---|---|---|
| idle | 3,0 s, loop | os olhos viram cada um para um lado e às vezes se cruzam; as antenas varrem; a pinça pequena belisca a areia e leva à boca; os maxilípedes mexem; a concha assenta e balança de leve |
| walk | ~0,9 s, loop (marcha de passeio) | 4 patas em passo alternado (`step_cycle`); a roda balança de lado a lado (±6°) e dá um tranco a cada passo; pinças erguidas à frente |
| run | ~0,5 s, loop (marcha de perseguição) | correria de caranguejo: passos curtos e rápidos, corpo baixo, a roda balançando mais; olhos baixos e para a frente |
| perch | 2,0 s, loop | enterrado: só o arco de cima da concha (~4 px) e as pontas dos olhos ficam fora da areia; os olhos viram devagar, às vezes somem e voltam |
| emerge | 1,4 s | o bote da areia (ver Ataques); começa na pose de `perch` |
| bury | 1,8 s | as patas cavam para os lados, a roda balança e afunda em trancos, os olhos descem por último; termina na pose de `perch` |
| pinch | 1,0 s | a pinçada (ver Ataques) |
| roll | 2,6 s | a roda (ver Ataques) |
| guard | 1,5 s | fecha-se na concha (ver Defesa): o caranguejo recolhe num tranco e a pinça grande tampa a boca; a roda assenta, treme a cada golpe que leva |
| roll_counter | 2,1 s | a roda emendada da defesa: já fechado, balança para trás uma vez e rola (sem a fase de recolher) |
| hurt | 0,45 s | recolhe para dentro da concha num tranco e volta |

## Comportamento (Java novo: `burrow`)
- **Nasce enterrado ou andando:** cerca de 60% nascem enterrados, 40% passeando.
- **Enterrado:** parado, sem IA (é o dormente que já existe). Acorda quando um jogador chega a ~4 blocos (na
  horizontal) ou quando apanha. O despertar é o golpe `emerge`.
- **Andando:** passeia devagar pela praia da zona. É hostil: se vê um jogador a até 10 blocos, ataca.
- **Volta a se enterrar onde estiver:** depois de 20 a 40 s sem alvo, se o bloco embaixo for areia (areia, areia
  vermelha, areia branca), toca `bury` e vira dormente ali mesmo. Fora da areia continua andando até achar.
- **Às vezes sai sozinho:** enterrado e sem ninguém por perto, depois de 1 a 3 minutos, desenterra (sem golpe) e vai
  passear. É isso que dá vida à praia: sempre tem algum andando.
- **Partículas de cavar, como a tartaruga do vanilla** quando bota ovo: a cada 5 ticks de `bury` e da preparação do
  `emerge`, sai o efeito de bloco quebrando com o bloco que está embaixo dele (areia, areia branca...), com o som de
  areia.
- **Enterrado, a caixa de acerto encolhe** para a altura do que aparece (~0,3 bloco), para o jogador não bater em ar.

## Ataques e habilidades
| Golpe | Preparação | Impacto | Recuperação | Alcance / arco | Dano | Telegrafia | Efeitos |
|---|---|---|---|---|---|---|---|
| Bote da areia (`emerge`, é o despertar) | 0,75 s (15 ticks) | tick 15 | 0,65 s | área em volta, raio ~1,6 bloco | 6 | os olhos somem na areia, a areia borbulha e salta em volta dele (partícula de bloco + som de areia a cada 5 ticks) e o arco da concha treme | sobe de pinças para o alto, areia em leque; empurra para cima de leve (`lift` 0,25). Quem saiu do círculo na preparação escapa |
| Pinçada (`pinch`) | 0,5 s (10 ticks) | tick 12 | 0,4 s | colado, até ~1 bloco; arco 70° | 6 | a pinça grande abre e sobe, o corpo recua sobre a perna de trás, **estalo de pinça** (som) | fecha num tranco à frente; empurrão curto |
| A roda (`roll`) | 0,8 s (16 ticks) | ticks 16 a 32 (um acerto só) | 1,0 s tonto | de 3 a 8 blocos; investida reta de ~6 blocos | 8 | o caranguejo **recolhe inteiro para dentro da concha** (som do tatu se enrolando), a roda balança para trás duas vezes e espirra areia | rola reto, mira travada no disparo; quem encosta leva dano e é jogado de lado (`knockback` 0,25, `lift` 0,2). No fim tomba meio de lado, o caranguejo sai tonto, olhos rodando: ~1 s de janela para bater |

- **Contra-ataque (`roll_counter`):** é a roda emendada do fechamento (ver Defesa). Como ele já está fechado, a
  preparação é só uma balançada para trás (0,5 s, 10 ticks) e rola reto mirando em quem o fez fechar, de perto ou de
  longe; acerto do tick 10 ao 26, mesmos dano, empurrão e tontura da roda. A balançada é o aviso para sair da linha.
- **Escolha pela distância:** colado, pinçada; a 3 a 8 blocos, a roda. Depois da pinçada ele recua uns passos
  (`spacing`) para abrir espaço para a roda: não fica só beliscando.
- **Os instantes de impacto** (15 do bote, 12 da pinçada, 16 a 32 da roda) são constantes únicas no script, usadas na
  animação e no JSON.
- **Sem habilidade** (`MobAbilities`): o comum não precisa.

### Defesa: fechar na concha (`guard`, aprovado pelo usuário em 2026-12-16)
Resistência, nunca imunidade (GDD §9.3). Recarga única de 8 s para os dois gatilhos.
- **Corpo a corpo:** 3 golpes recebidos em 3 s fazem ele fechar (`guard`, ~1,5 s). Fechado, passa só 30% do dano e
  não é empurrado; cada golpe que leva faz a concha tremer e soar oca.
- **Projétil ou magia de longe** (atacante a 4 blocos ou mais): fecha na hora e aquele golpe passa só 50%.
- **Nos dois casos termina em contra-ataque:** ao fim do fechamento ele não abre, emenda a `roll_counter` contra quem
  o fez fechar (o último que bateu). Lição: martelar sem parar ou atirar parado de longe é punido; quem para de bater
  e sai da linha na balançada ganha a janela do tonto.
- O segundo golpe dentro da recarga entra cheio.

- **A rolada gira a concha 2 voltas.** A troca de animação depois de um giro de 720° desenrolaria a roda; a animação
  desacelera, tomba e acerta o ângulo na volta do tonto (detalhe da fase 4).

> **Ajustes da fase 4 (2026-12-17), contra a ficha:** `perch` tem 4 s (com 2 s os olhos sumiam toda hora); a corrida tem ciclo de 0,40 s;
> a roda começa de 3 a 6,5 blocos (de 8 ela parava antes do alvo); `lift` da roda 0 e do bote 0,06 (o dano do vanilla já ergue 0,4, e
> 0,2 jogava o jogador ~2 blocos para cima). Entraram duas animações: `surface` (sair sozinho, 1,6 s) e `guard_hit` (a concha treme a
> cada golpe). Golpe levado enquanto ele está tonto não conta para fechar a concha.

## Java novo: `burrow` (aprovado pelo usuário na entrevista)
Extensão do mob dormente (`model.dormant`), num bloco novo `burrow` no nível de cima do JSON (como o `swim`), para valer
para os próximos mobs que se enterram (escorpião de areia, verme, caranguejo do Arquipélago):
- `start_buried_chance` (0..1): a chance de nascer enterrado; os outros nascem acordados, passeando.
- `blocks`: tags e blocos onde ele pode se enterrar (padrão `#minecraft:sand`, mais `oldstories:white_sand`).
- `rebury_after_ticks` [mín, máx]: tempo sem alvo para se enterrar **onde está** (o poleiro passa a ser ali), no lugar
  de voltar ao ponto onde nasceu.
- `surface_after_ticks` [mín, máx]: enterrado e sem jogador perto, sai sozinho para passear (toca `surface_anim`, sem
  golpe). 0 desliga.
- `dig_particles_every` (ticks): efeito de bloco quebrando (o da tartaruga) com o bloco de baixo, durante o enterrar e o
  despertar.
- `buried_height`: altura da caixa de acerto enterrado.
- `wake_hits`: golpes do despertar (a mesma estrutura dos `hits` dos ataques), contados do começo do despertar, para o
  `emerge` ser um ataque de verdade; o mob vira para quem o acordou no começo do despertar.
- A coleira (`leash_range`) passa a contar de onde ele estava quando acordou.

## Java novo: `guard` (defesa ativa, genérico)
Bloco `guard` no JSON, para servir também ao besouro-bigorna e a outros bichos de carapaça:
- `anim`, `ticks`: a pose de defesa e quanto dura.
- `melee_hits`, `melee_window_ticks`: quantos golpes recebidos em quanto tempo fazem fechar.
- `ranged_min_distance`: atacante a esta distância ou mais (projétil ou magia) faz fechar na hora.
- `damage_taken` (fração que passa fechado), `trigger_damage_taken` (fração do golpe que fez fechar de longe),
  `knockback_immune`.
- `cooldown_ticks`, `hit_sound` (o som oco a cada golpe fechado).
- `follow_up`: o golpe (`anim` de um dos `attacks`) que sai ao fim, mirando no último atacante, ignorando o
  `min_range`/`max_range`.

## Atributos e drops
- Vida 44, dano 6, defesa 4 (a concha), velocidade 0,24 (passeio lento, a corrida dá a perseguição), alcance de
  perseguição 10, XP 26, moedas 1 a 3.
- Drops: concha de náutilo (12%), pepita de ouro como "moeda velha" (20%), linha como "corda" (15%), garrafa de vidro
  (10%). Quando existir item próprio (enfeite do naufrágio para a quest), ele entra no lugar.

## Sons
- Ambiente: estalinhos (som do tatu espiando, agudo), a cada ~10 s.
- Pinçada: estalo seco (madeira de bambu batendo, agudo) na preparação.
- Roda: o tatu se enrolando na preparação; areia rolando durante; batida de pedra no tombo.
- Bote: areia quebrando a cada 5 ticks e um estalo no impacto.
- Dano: tatu batendo na carapaça; morte: concha quebrando.

## Spawn
Zona sugerida (`<mundo>/oldstories/spawn_zones/praia_do_naufragio.json`): na prainha do naufrágio, até 4 ermitões,
recarga de 2 minutos, só em areia. Só gravo em save com você autorizando.

> **A decidir (2026-12-17):** a "prainha do naufrágio" é da Campina antiga (`CAMPINA_PONTOS.md`). Na nova
> (`CAMPINA_FANTASTICA.md`) o navio está preso na Onda de vidro, em (115, 1100), e só se chega de barco. Falta escolher a praia.
> O filtro "só em areia" já é do Java: quem tem `burrow` só nasce em cima de um dos `blocks`. Entrada pronta, faltando `from` e `to`:
> `{"name": "Praia do ermitão", "from": [x, y, z], "to": [x, y, z], "max_mobs": 4, "respawn_seconds": 120, "leash_range": 16,
> "mobs": [{"mob": "oldstories:wheel_hermit"}]}`

## Bestiário
Ermitão do litoral que carrega uma concha em disco, em pé como uma roda. Enterra-se na areia e deixa só o arco da concha
e a ponta dos olhos de fora; quem passa perto leva o bote. Também anda pela praia e se enterra de novo onde estiver.
De perto belisca com a pinça grande; de longe se fecha na concha e rola como uma roda: sai de lado e bata enquanto ele
está tonto. Enfeita a concha com o que a maré traz do naufrágio.
