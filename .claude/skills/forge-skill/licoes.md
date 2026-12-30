# Lições da forja de skills

Leia antes da fase 3. Acrescente no fim de cada skill o que aprendeu **e que serve a outras skills** (uma linha ou
duas, com o porquê). Não registre aqui o que já está no `art/forge/fx/README.md` ou no `art/forge/sound/README.md`.

## Referências de qualidade

**Golpes de mob e de boss: os da Sombra do Campeão** (`shade_blows.py`, `champion_rites.py`, `_ink.py`), piso escolhido pelo usuário em
2026-12-26 ("guarda esse como o novo piso de qualidade pros novos mobs, especialmente bosses"). É mínimo a superar, não molde. O que medir:
o aviso sai da origem do golpe; todo elemento principal tem volume visto de lado; há um quadro de pico borrado; o som é gravação da própria
coisa e passa no juiz. **Skills de jogador: ainda não escolhidas pelo usuário.** Quando ele aprovar uma no jogo como "o nível mínimo",
registre-a aqui; não escolha por conta própria. Situação do piloto (2026-11-27):
- **Furacão** (`tornado.py`, `tornado_march.py`): visual e destroços aprovados no jogo ("ficou muito bom"); o puxão
  precisou de ajuste (ver abaixo).
- **Ira de Thor** (`thor_wrath.py`): funciona no jogo; três ajustes visuais depois do primeiro olhar e um depois do
  segundo; aguarda o veredito final.
- **Lamaçal** (`mud_pool.py`): aguarda teste no jogo; o som de lama ainda espera o estilo escolhido.

## Exemplos por tipo de skill
- **Zona parada no chão, controle sem dano, status no corpo, reação:** `mud_pool.py` (decalque que segue o relevo,
  passos de quem anda dentro, laço de som, `status_fx()`, `reactions()`).
- **Zona que anda, puxão e ergue, malha, destroços:** `tornado.py` (errante no ponto mirado) e `tornado_march.py`
  (sai do conjurador e avança em linha; reaproveita visual e números do `tornado.py` por import).
- **Conjuração longa, telegrafia, chegada com impacto, muitos acertos:** `thor_wrath.py` (círculo mágico, conjurador
  que acende, raio, luz, tela, tremor, fogo onde o raio toca).
- **Projétil rápido, golpe barato:** `water_jet.py` (efeito de voo preso ao projétil com fita e gotas no caminho,
  acerto virado pelo ricochete, mancha no chão).
- **Esqueleto mínimo** (telegrafia + zona + dano por tick): `v2_test_zone.py`.

## Leitura e tempo
- **A linha do tempo começa na conjuração.** O alvo é fixado ali, então a telegrafia mostra a área exata. A
  telegrafia é uma zona (some na interrupção); efeito pontual não tem como parar, por isso o brilho do conjurador
  usa sustentação + `FxReleasePayload` (solto no fim, parado na interrupção).
- **Laço de zona = só o trecho estável.** A zona vive um ou dois ticks além da fase no cliente; se o `sustain`
  incluir o crescimento, ele volta a tocar (o círculo da Ira de Thor "aparecia, sumia e reaparecia"). Crescimento
  fora do laço, `sustain` só na parte que se repete.
- **Dano e visual no mesmo tick** (o QA cobra). O momento-assinatura também: o golpe forte da chegada é o tick do
  raio grosso, do clarão e do tremor.

## Desenho (o que quebra no jogo e a prévia não mostra)
- **Nunca usar o `energySwirl` do jogo para soma com textura:** ele escreve profundidade até onde a textura é
  preta; um quadrado de luz perto da câmera escondia tudo atrás (o círculo no chão sumia). Toda soma com textura usa
  o tipo próprio (`FxRenderTypes.meshAdditive`). Textura somada: preta onde é transparente.
- **Luz grande atravessa o chão como retângulo** se testar profundidade: use `depth=False` no clarão e nas luzes
  grandes (efeito colateral aceito: atravessam morro e parede).
- **Ordem na lista importa:** raio antes das camadas que usam `strikes()`/`anchor="strikes"`. Nuvem que esconde a
  raiz do raio: malha com `depth=True` (o motor fecha translúcidos antes das somas).
- **Luz presa ao conjurador não aparece em primeira pessoa** (como o corpo do próprio jogador); em terceira pessoa e
  para os outros, sim. Não conte com ela para o próprio jogador ler a conjuração: use chão, mão ou som.
- **Lama, poeira, nuvem são translúcidas com a luz do mundo** (de noite escurecem); só o que é energia (raio, fogo,
  faísca, chão aceso) é somado. Brilho molhado é passe translúcido rolando, não aditivo.
- **Malha translúcida sem escrever profundidade** (padrão) deixa ver a poeira de dentro do funil.
- **Shaders:** o passo 8 ainda espera o teste (Complementary e um leve). Até lá, cada skill nova herda os mesmos
  riscos da tabela do passo 8 na especificação; a chave `/osfx particulas translucida` é o desvio para partícula
  somada que some.

## Jogo
- **Erguer mob precisa vencer a gravidade:** ela tira ~0,08 por tick; um `pull` que toca a cada N ticks precisa de
  `lift` > 0,08 × N em toda a parte de dentro, não só no eixo (onde o giro não deixa ninguém ficar). `lift_height`
  faz quem sobe flutuar numa altura em vez de sair pelo topo. No ar não há atrito: giro e `max_speed` menores, senão
  o giro cospe o mob para fora.
- **Puxão e dano até a altura de quem é erguido** (`height` do cilindro); quem passa disso cai.
- **Muitos acertos por segundo** = tipo de dano com `bypasses_cooldown` (`oldstories:storm`, `vortex`) e
  `hit_interval` por alvo. O `spell` comum respeita a janela de 10 ticks.
- **Zona que avança** precisa de `blocked` no `move_zone` (`end` para "se desfaz na parede"; o errante vira).

## Som
- O agente mede, o usuário ouve. Sempre entregue o `.mp4` da prévia com som e registre o veredito na ficha e nas
  lições de ouvido do README da forja de som.
- Elétrico irrita fácil (o usuário reprovou "parece mosca"): sem tom periódico no médio, agudos contidos, silêncio
  entre as rajadas. Lama é viscosa: bolhas raras, lentas e graves, nada de "plim". O vento é a referência de acerto.
- Laço: sorteio por evento só por `scatter`/`per_event` (senão a emenda estala). Impacto se mede pelo máximo
  momentâneo; ficar 0,2 LUFS fora da faixa é aviso aceitável, não motivo de refazer.

## Prévia (o que ela não julga)
Brilho somado real, bloom, shaders, tremor (aparece só como deslocamento do quadro), luz do mundo, colisão com
relevo de verdade. O aviso de clarão mede a média do quadro inteiro: piscar local de raio quase não mexe nela, e só
a chegada da Ira de Thor passou. O veredito de fotossensibilidade é no jogo, com "reduzir clarões".

## Por skill

- **Tremor** (migração, 2026-11-27): o que precisa ficar no chão enquanto a zona anda vai como **efeito pontual**
  (`"type": "fx"`), não como visual da zona (que arrasta tudo junto); a zona leva só o que acompanha a crista. A forma
  `line` reparte as partículas do tick por igual (os mesmos pontos todo tick): taxa fracionária subindo faz a linha se
  encher. "Bloco genérico" incomodou o usuário: chão que se mexe tem que ser o modelo do próprio bloco
  (`ground_wave`).
- **Queda da gárgula** (2026-11-27): o impacto ainda usava o `shockwave` antigo (blocos falsos do servidor) e a terra
  saía com outra textura que a do Tremor. Virou `ground_wave` com `"mode": "ring"` (`gargoyle_slam`), e o código
  antigo (`Tremors`, o lamaçal `MudPools`, todo o `BlockDisplays`, efeito `tremor` V1) foi apagado. Chão levantando,
  de skill ou de mob: sempre `ground_wave`; coisa no chão: `decal`. Nunca entidade `BlockDisplay`.

- **Jato d'Água** (migração, 2026-11-27): projétil a 1,8 bloco/tick não se lê por partícula na cabeça; quem lê é a
  **fita** (`ribbon`) e as partículas com `along_path` (sem buracos no caminho). Visual de projétil vai no evento
  (`"fx"` do `projectile`), não em fase. Decalque pequeno (< 1 bloco) com `subdiv` 2 sai em forma de estrela na
  prévia: use 4. Efeito pontual só vira no plano: para "espirrar para cima" num acerto no chão, some uma camada
  `dir="up"` (a coroa) ao leque virado pelo ricochete.
  Projétil saindo do olho estraga a leitura em primeira pessoa (borrão na cara, fita de ponta): use `muzzle` (sai da
  mão e mira no ponto da mira). Velocidade acima de ~1,2 bloco/tick fica difícil de acompanhar com o olho.

- **Projétil Arcano** (migração, 2026-11-27): "fio tremido" sem camada nova = textura de zigue-zague (ciclo inteiro
  na altura) numa `ribbon` aditiva rolando. Sprite/textura aditivos: preto onde é transparente, e o decalque aditivo
  não leva `rim` no passe. Receita de som com FM de cristal passou de 12% de energia acima de 12 kHz: `lowpass` em 8 kHz
  na saída resolve. Laço de seno: frequências arredondadas a ciclos inteiros por laço.
- **Skill básica e muito usada (Projétil Arcano, 2026-11-27):** o usuário reprovou o primeiro desenho por chamativo
  demais (luz grande presa ao tiro enche a tela perto da câmera; som alto). Para jab: sem `light` no voo, clarão curto,
  sons a ~0,4–0,5 de volume. E todo projétil leva `range` explícito (nível 1 = 6 blocos), nunca o padrão de 40 ticks.

- **Explosão Arcana** (migração, 2026-11-27): **o decalque só escala a máscara, não a textura** (`map: local` fixa a
  textura no raio da instância). Anel que abre/fecha = borda da máscara: `rim` com largura em blocos + passe de textura
  lisa branca com cor preta e `rim: "tint"` (só a borda acende) + um passe baixo de lavagem para o disco. Segundo golpe
  no mesmo alvo: `spell` comum só acerta de novo depois da janela de 10 ticks (eco no tick 12). O QA exige um evento
  `fx` no tick de cada dano: golpe em momento diferente = efeito pontual próprio, não camada tardia do mesmo.

- **Barreira Arcana** (migração, 2026-11-27): efeito que fica **segundos no jogador** (escudo, aura) precisa de som
  quase subliminar: receita grave sem tinido (`arcane` kind `hum`), volume ~0,12, nada de sino; o arcano acumulado de
  várias skills fica agudo, então baixe também o `brightness` dos sons curtos. A forma segue o **corpo** (esfera
  esticada: raio ~0,6, altura ~2,0), não uma bolha: bolha larga deixa o mob "entrar" nela e tapa a câmera em primeira
  pessoa; alfa baixo e `fade` macio no topo (a câmera fica dentro, no alto).

## Grito de chamada das gárgulas (gargoyle_rally, 2026-11-27)
- **Habilidade de mob também usa a forja de efeitos:** sem `skill()`, só `fx()`; o JSON do mob aponta o id (`"fx"` do `ground_slam`/`rally_cry`) e o Java toca com `FxNet.play` no impacto. Bufe visível = efeito de status próprio (`ModEffects`, tag `#oldstories:visual`, `status_fx()`, ícone em `world_textures()` `mob_effect/<nome>`, lang): nunca prender o visual ao efeito vanilla (Força), senão todo mundo com Força ganha a aura.
- **O motor não liga duas entidades** (nenhuma camada lê duas posições). O fio de brasa do líder até cada atendida saiu como poeira e faíscas do servidor (`rally_cry.link`); se virar necessidade geral, a lacuna é uma camada `link` (cliente lê as duas entidades por quadro).
- **Anel no chão:** `mesh` `form="ring"` com `inner` alto e uma textura de faixa (preto = nada) lê bem como onda; dois anéis (laranja e branco-quente mais fino) dão profundidade. Aura de corpo pequeno precisa de mais brasas e luz maior do que parece (primeira versão sumia no cartão).

## Iai do Campeão (champion_iai, 2026-12-17)
- **Efeito de arena se julga em primeira pessoa** (`python -m forge.fx.v2.pov <mob> <golpe> <skill> --dist N`): o cartão
  visto de cima aprovou um plano branco que, do olho do jogador, cobria metade da tela, e marcas no chão que a 12
  blocos viram um risco. Marca que precisa ser contada de longe fica **em pé** (camada `light` com textura fina).
- **Linha de parede a parede** = `mesh` `cylinder` fino visto de dentro. O raio tem de caber na sala (a parede esconde
  o resto); vários aros viram radar.
- **Contagem presa a um tempo musical:** um passe de decalque por nota, com a curva em ticks (`_steps`), e o
  `apply_champion` confere os ticks do JSON contra o `CONST`.
- **Traço na tela:** camada `screen` com `vignette=1.0` e a textura do traço, um quadro por camada.
- `column`, `ring` e `disc` repartem o ângulo por igual entre as que nascem no mesmo tick: taxa baixa sai em raios.
  Para cinza espalhada, poucas levas grandes com `yaw` diferente.
- Tick do JSON = segundo da animação × 20 + 2 (transição do controlador): prévia em cima do mob precisa descontar.
- **Parecer do usuário (Iai):** golpe de área tem de mostrar a **forma** três vezes: antes (o chão marcado até onde pega),
  no golpe (o gesto percorre a área; em volta = algo que dá a volta) e depois (a marca no chão). Um lampejo só não diz se
  é para a frente ou em círculo.
- **O golpe tem de soar mais que a carga:** medir a trilha do golpe inteiro (`mix.track` + `dsp.loudness` por janela); um
  arquivo só já sai no teto, então o clímax pede duas camadas tocando juntas (gume e peso), ~5 dB acima da carga.
- **Cortante sem destoar:** o corte vem do contraste. Fio quase branco de um texel, halo da cor do tema e preto por fora,
  na própria textura; apagar a tela no impacto em vez de clarear. Branco em tudo destoou do boss corrompido.
- Arcos concêntricos e parelhos no chão parecem disco ou radar: cada talho com o próprio centro, falhas e lascas.

## Projétil Arcano, C4 (arcane_bolt, 2026-12-21)
- **Coisa que gira presa a um projétil:** partícula renasce a cada tick (o ângulo e o quadro são pela idade dela), então
  não gira contínuo. Um quadro só que acompanha e gira = `light` com textura e `spin` (rad/tick). Sem luz grande: a
  `light` aqui é a própria runa, pequena, com `depth`.
- **Uma coisa só dando a volta no corpo:** `mesh` `cylinder` (faixa baixa) com a textura preta e a runa num trecho, e
  `spin`. Partículas num anel com `vortex` viram um punhado no arco, não "uma runa orbitando".
- **Repintar um membro de família que divide textura:** os outros importam do módulo (cores, sprites, funções). Mova
  a parte antiga para um módulo `<familia>_legacy.py` e aponte os outros para ele, até a vez deles.
- **Som:** o usuário achou o cristal arcano estridente (centro em ~3 kHz, metade da energia acima de 2 kHz). Para jab,
  mire o centro em ~1 kHz e quase nada acima de 2 kHz (`arcane` com `soft=1`). Meça com o centroide antes de mandar.
- **Velocidade de projétil:** 1,4 bloco/tick some do olho; 0,9 (18 blocos/s) se lê na prévia em vários quadros. Ao
  baixar a velocidade, aumente o `age` do `ribbon` para o fio continuar do mesmo tamanho em blocos.

## Explosão Arcana, C4 (arcane_blast, 2026-12-21)
- **Partícula que freia e para num raio:** no simulador (e no Java) o arrasto vem antes do passo, então a distância
  total é `v·d/(1-d)`, não `v/(1-d)`. Para parar em `D`: `v = D·(1-d)/d`. A primeira prévia parou as lascas a meio raio.
- **Área que cresce por rank:** os efeitos de evento já aceitam `radius`; o da fase (telegrafia) ganhou
  `phases.<fase>.radius`. Ponha `radius` explícito no JSON base (o `values` dos ranks só troca campo que existe) e
  escale todos juntos (`target.radius`, fase, cada `fx`). Curvas de puxão e empurrão são por distância/raio: valem igual.
- **Selo grande em textura aditiva:** traço branco com halo lilás **na textura** (como a runa) e cor de passe no lilás e
  violeta; branco puro com cor de passe clara sai tudo branco por cima do chão. Branco só nos clarões.
- **Prévia de uma skill em vários efeitos** (conjuração, pulso, eco por cima): monte a sequência somando as
  diferenças de cada efeito sobre o fundo, na mesma câmera, com os sons nos ticks da skill:
  `python -m forge.fx.v2.compose seq arcane_blast arcane_blast_cast@0:12 arcane_blast_pulse@10 arcane_blast_echo@22`
  (`:12` corta a conjuração onde o servidor a solta). O cartão de um efeito só não mostra o eco por cima do pulso.

## Lâmina de Vento, C5 (wind_blade, 2026-12-22; prévia ainda sem o parecer do usuário)
- **Forma que voa deitada** (lâmina, disco): uma folha chapada some em primeira pessoa, porque a câmera está no plano do
  voo. Faça uma cunha: `mesh` `funnel` baixo, `profile` com o raio maior no meio, textura só no arco da frente (a
  frente é `u = 0`, na emenda da textura). A malha gira com o rumo, mas não inclina quando o tiro sobe ou desce.
- **Lâmina que lê como prato:** o problema é o miolo cheio. Lua crescente com borda de dentro nítida e chifres afiados
  resolve, mesmo com arco aberto.
- **Fiapo de ar:** um traço só por quadro, quase reto, com `roll=False`. O padrão gira cada partícula ao acaso: o leque
  de um corte horizontal virava asterisco. Arco de `ring` já é centrado na frente (não precisa de `yaw`).
- **Skill de vento precisa de vento em volta, não só da forma:** a lâmina limpa foi "faltou vento". Correntes (fitas compridas de
  idades diferentes), volutas (traço que se enrola, `frames="life"`), pó do chão.
- **Ar correndo sobre uma forma:** máscara só em `u` na textura e riscos repetindo em `v`, com `scroll`; `fade` cuida das bordas.
- **Projétil se julga contra uma fila de mobs e por trás:** `compose shot ... --behind`.

## Investida, G1 do Guerreiro (warrior_charge, 2026-12-22)
- **Passo é som gravado, nunca sintetizado:** os passos feitos em código foram reprovados ("não parecem passos"). Use o
  som do bloco pisado e cale o passo automático do jogo durante a corrida, para não dobrar.
- **Skill com a arma na mão:** use `dash`, `weapon_strike` e `forms` (`FORJA_EFEITOS_V2.md`, "Skills corporais"); não
  escreva Java novo. O que muda por arma vai em `forms`; o que cresce por rank fica no `values`.
- **O golpe sai um tick depois da parada:** no mesmo tick não dá para ver o golpe sair.
- **Nunca gire a câmera do jogador:** quem atravessa o alvo gira só o corpo, na animação (volta completa, de frente
  para o alvo no meio dela).
- **Antes de entregar, sem Gradle:** `javac` do projeto inteiro para uma pasta temporária (menos de um minuto) e o JSON
  lido por `SkillDefinition.CODEC`, imprimindo cada rank e forma. Pega erro de API e de caminho sem abrir o jogo.

## Incêndio, C5 (2026-12-22)
- **Raio de malha é fração do raio do efeito**; posição e tamanho de partícula são em blocos. Num efeito de raio 3, `radius` 3 na
  malha desenhou um anel de 9.
- **Dano atrasado pede um efeito no tick dele** (o QA cobra): separar em dois, o que corre (`burst`) e o que pega (`catch`).
- **Reação que renova o próprio estado vira laço infinito:** o estado que ela deixa tem de durar menos que a recarga de quem
  a dispara.

## Brado, G1 do Guerreiro (war_cry, 2026-12-22)
- **Gesto sem golpe é `gesture`, provocação e redução de dano é `taunt`**; não escreva Java novo.
- **Cadência:** duas batidas a 3 ticks uma da outra viram um borrão. Recuo grande, queda em pouco mais de 1 tick, trava de 2 e
  8 ticks entre elas.
- **Espadão não bate no chão de gume:** ninguém entende. Ponta para baixo, duas mãos, cravado e arrancado. A prévia esconde o
  que está sob o chão (`_corpos(..., chao=True)`), senão a lâmina enterrada parece torta.
- **Agrupar armas esconde defeito:** com um vídeo por arma apareceu que a câmera olhava a lâmina de ponta no brado e a arma
  sumia. Confira o momento-chave de cada arma lado a lado; se sumir, compare a direção da lâmina com a da câmera antes de
  mexer no gesto.
- **Vermelho translúcido sobre grama vira laranja ou marrom:** tinta leve no chão, vermelho forte só na parede e nas
  partículas.
- **Malha grande em pente na prévia** era o limite de amostras do `preview.py` (já subiu para 4096), não o efeito.

## Golpe Esmagador, G1 do Guerreiro (crushing_blow, 2026-12-22)
- **Golpe com preparo é `windup_strike`**; não escreva Java novo. O que muda por arma vai em `forms`, o que cresce por
  rank em `heavy`, `area` e `effect.mul`.
- **Potência relativa ao pesado da arma**, nunca um número só para todas: em três armas o número único da spec batia
  menos que o pesado, que é grátis. Confira também os alcances contra as armas de hoje.
- **A animação tem o preparo fixo; o jogo estica essa parte.** Escreva uma só, com o preparo do rank 1.
- **Pose de pancada em graus do mundo:** copiar as chaves do pesado e exagerar jogava a arma para trás do corpo.
- **`ground_wave` não cresce com o raio:** a área maior de um rank pede um segundo efeito (`_wide`).
- **Prévia com o modelo de verdade na mão** (`forge/melee/esmagador.py`): foi o que mostrou a lança apontando para baixo e o
  brilho solto da adaga.
- **Confira os números pelo codec**, imprimindo cada rank e arma ao lado da tabela da ficha: pega forma que esqueceu um
  campo.
- **Fogo "muito 2d":** língua de uma cor só, virada para a câmera, é recorte de papel. Volume = malha em pé (`funnel` com a
  textura de línguas, duas paredes de raios diferentes girando ao contrário), partícula com o calor pintado dentro do desenho
  em duas camadas (escura atrás, clara na frente), luz no chão e fumaça. Pé da língua redondo: reto, lê como cartão.
- **Estado ruim não cerca o corpo:** a gola de fogo em volta de quem estava Queimando "parece um buff". Anel ou parede em volta
  = proteção; dano sai de dentro do corpo (línguas na pele e um fio de fumaça).
- **Efeito preso ao corpo: ver em cima dos mobs antes de entregar.** `python -m forge.fx.v2.onbody <skill> <efeito> --gif` põe o
  efeito em 12 corpos (peixe, lobo, sapo, gigante...) com o modelo escondendo a partícula. O Queimando em `column` tinha
  ficado enterrado (89% no olho da cripta). Use a forma `body` (`body_skin()`): nasce na pele do modelo e cresce com ele.
- **`column`, `ring` e `disc` com menos de 2 partículas por tick nascem sempre no mesmo lado:** o ângulo é repartido entre as
  do tick, não sorteado. Para gotejar em volta, `sphere` ou `body`.
- **Estado que dura é aspecto, não chuva de partícula:** gotas do Molhado a 1,6 por tick ficaram "muito freneticas" (agora 0,12,
  lentas) e pingo de barro lia como pedra. Lama virou mancha na pele (`dirt` no `status_fx`). Conte as gotas visíveis por vez:
  uma ou duas bastam.

## Bola de Fogo, C5 (fireball, 2026-12-22)
- **Fogo que o usuário aprova é o da Ira de Thor:** labareda aditiva, girada, somada em focos irregulares. Vale no lugar das
  línguas e paredes do Incêndio, que ele achou "muito feio, 2D". Peças: `_flames` e `billow_frames` em `fireball.py`.
- **Aditivo estoura em branco:** cor com pouco azul e verde contido, alfa ~0,6. A labareda de 16 px da Ira de Thor ampliada mostra o
  recorte; para tamanho grande, use `fire_billow`. Lóbulos a passo igual leem como flor.
- **Esfera de malha sozinha lê como sol:** malha pequena no miolo e labaredas em volta fazem a silhueta.
- **Sem estalos no fogo** ("ovo no óleo"): `fire_roar`, não `fire_crackle`, nem o `fire.extinguish` do jogo.
- **Não gaste a fantasia de outra skill:** pedra rachada em brasa é do Meteoro.
- **Ícone conta o que a skill é, não o elemento:** a bola de frente, sem cauda, virou "um fogo genérico"; de lado, com cauda, lê.
- **Projétil em arco:** `arc` + fase `land` + `lock: "release"`; prévia da skill inteira com `compose lob`.
- **`javac` do projeto:** use `-sourcepath` numa pasta vazia, senão ele recompila as fontes do NeoForge de dentro do jar e dá erros
  que não são do mod.

## Primeiro teste das classes no jogo (2026-12-24)
- **Contagem presa ao equipamento, visível nas duas posições.** As brasas do Revide sumiam com o escudo abaixado: y = 8 já é a beira de
  baixo da tela. O usuário não quis contador na HUD; quis o do escudo, só que visível.
- **Golpe carregado × comum:** faísca a mais não basta. A diferença tem de estar na altura dos olhos e na beira da tela, porque em
  primeira pessoa o escudo tapa o chão. Compare as cargas lado a lado (0, 1, 2, 3) antes de entregar.
- **Efeito preso à arma:** a prévia usa um campo de visão só e não mostra o descolamento; no jogo a mão tem outro. E arma mais curta que a
  família precisa do próprio `weapon_points`.
- **Som de skill mede-se contra o golpe pesado da mesma arma:** o Golpe Esmagador saiu igual ao pesado (0 a 4 dB acima) e abafado.

## Linha de Ley e Enxame Rúnico (ley_line, rune_swarm, 2026-12-24; 1ª prévia reprovada, 2ª sem parecer)
- **Prévia em primeira pessoa com mobs:** `forge/fx/v2/stage.py` (`Stage`, `Play`, `View`); o módulo da skill define `stage()` e
  `python -m forge.fx.v2.stage <skill>` grava os vídeos com som. Serve para mira que se move, projétil que faz curva e vários alvos.
- **Efeito esticado entre dois pontos:** camada `sheet` (origem no meio, raio = meio comprimento). `plane="face"` não some de ponta; a folha
  em pé some. Com a linha apontada para longe do jogador, quem mostra o corte é o talho em cada mob.
- **`offset` cresce com o raio da instância:** em efeito de tamanho variável, altura fixa vai em `lift` (sheet e particle).
- **Lilás claro somado vira branco sobre a grama:** para ler violeta, use um tom mais saturado (`#a98be6`).
- **Contorno aceso numa forma cheia lê como arco ou bolha;** corte é um eixo branco e fibras que somem para as beiras.
- **Mira em dois passos é travada** (marca, arrasta, solta: "parece o E do Viktor"). O usuário quer o gesto direto: aperta e a câmera desenha.
- **Impacto de corte:** escurecer 3 ticks antes, sombra translúcida por baixo do branco (aditivo sozinho some no céu), gume largo que afina depressa,
  farpas abrindo para os lados e tranco de câmera. Clarão de tela acima de 0,2 lava o próprio corte.
- **Risco livre:** `path` no `Play` do palco e na camada `sheet`. Página num arquivo só para o celular: `python -m forge.fx.v2.celular`.
- **Som curto precisa das mesmas camadas do longo:** o acerto da seta com um fio, uma nota e cauda cortada ficou abaixo do corte da linha. Encolha a
  duração, não o número de camadas. Som aprovado é piso para o próximo, não modelo.
- **Som parte de gravação, não de ruído:** ver "Produção: gravação primeiro" em `art/forge/sound/README.md`.
- **Comparar estilos de som em vídeo:** `FORGE_SOM=<estilo> python -m forge.fx.v2.stage ...`. Trocar a variável do módulo não adianta (o palco recarrega o módulo);
  confira que as trilhas saíram diferentes.
- **Campo de evento não pode se chamar `every`, `tick`, `until`, `phase` ou `if`:** são da linha do tempo e o jogo os lê antes (o `every` do Enxame repetiria o
  evento; virou `gap`).
- **Tipo de dano novo entra em quatro lugares:** `data/oldstories/damage_type`, a tag `oldstories:magic` (sem ela conta como físico), as do Minecraft
  (`bypasses_armor`, `bypasses_cooldown`, `no_knockback`) e a mensagem de morte nos dois idiomas.
- **Gesto da câmera roda no cliente:** ele amostra por tempo, não por quadro, e manda o resultado; o servidor confere e tem uma saída se nada chegar.

## Ritos, sombra e soldado do Campeão (champion_rites, shade_blows, champion_words, faceless_soldier, 2026-12-25; sem teste no jogo)
- **Veja a cena inteira, com o mob:** `python -m forge.fx.v2.cena <mob> <golpe|fase2|fase3|fim|sumir|acordar> <skill>`. Primeiro em terceira
  pessoa, depois sem `--terceira`, `--side 0`, `--dist 2.4` a `3.6`: metade dos defeitos só aparece dos olhos de quem apanha.
- **A linha no chão tem de ser onde o dano acaba.** O `reach` do JSON não é essa distância: some meia largura do mob e 0,83 da caixa de
  ataque do Minecraft (`shade_blows.area`). Desenhe a partir do centro do mob e tire o `reach` da conta; assim ninguém apanha fora da marca.
- **"A sombra chega antes":** aviso = mancha escura no alcance e no arco exatos, com uma linha clara fina na borda. `follow` na deixa e
  `Fx(turn=True)`: ele gira enquanto o mob mira. O desenho muda por golpe; a gramática, não.
- **Marca debaixo do pé de quem é o alvo não se vê em primeira pessoa.** Alguma coisa precisa crescer em volta e entrar pelos cantos de baixo.
- **`hit_fx` nasce no peito da vítima:** um risco de malha ali vira uma lança na cara dela. Traga 0,85 bloco para o lado de quem bateu e afine.
- **Sprite comprido gira sozinho:** partícula tem rotação sorteada; fio, lasca e tira pedem `roll=False`, senão viram porco-espinho.
- **`along_path` é onde nasce, não para onde aponta.** `spread` é sorteio somado à velocidade, em blocos por tick: poeira pede 0,05, não 0,35.
- **`offset` numa deixa de osso conta em unidades do geo** (32 por bloco com k=2), não em pixels do modelo: o rastro saía na metade da lâmina.
- **Decalque não encolhe com a curva de raio** (`tile` em `local`/`forward` são os raios da instância). Para um desenho que abre ou fecha, use
  malha chata em disco com textura polar.
- **Fio aceso somado lê como néon:** alpha de 0,05 a 0,2, e nunca uma malha acesa maior por cima de um corpo preto (ele fica roxo).
- **Anel fino no ar é bambolê; ponta quadrada em pano é bandeira; linha grossa ondulada na tela é minhoca.** Parede em pé, tiras de ponta
  desencontradas, feixes de fios que afinam.
- **Rachadura:** 0,05 a 0,13 bloco de largura. Mais larga, é tinta.
- **Deixa de `wake_fx`/`vanish_fx` começa no tick 1:** a do tick 0 nunca toca.
- **A forja corta o silêncio do começo do som:** se a primeira camada entra depois de 0, tudo adianta. Ponha algo em t = 0.
- **Fala desenhada no mundo:** não passe de 22° acima dos olhos de quem lê, ou ela sai da tela e bate na barra do chefe.
- **Textura de decalque se repete:** num desenho em anel, 6% de folga deixa a borda vizinha aparecer do lado de fora. Folga de 25% e raio do
  decalque logo depois do anel (`champion_leap.py`).
- **Riscos em intervalos iguais viram mostrador de relógio.** Tamanho, ângulo e espaço sorteados.
- **Área que se escapa andando:** quem não tem esquiva anda uns 2,7 blocos em 20 ticks, já descontada a reação. Marca maior do que isso só
  avisa que você vai apanhar. O laboratório mostra: resposta `sem_saida` alta no golpe.
- **Som de outra sessão esperando parecer:** `art/forge/pendente.py` segura os sons já instalados na exportação e se desliga sozinho.

## Golpes do Campeão, 2ª versão (champion_rift, wind, steel, quake, 2026-12-26; sem teste no jogo)
- **Efeito repetido bloco a bloco lê como fogos em fila.** Um golpe em linha é um objeto só: nasce, espera e abre inteiro.
- **Aviso bom mostra o tempo fechando,** não uma marca que pisca: beiras que se encontram, sombra que ganha foco, talho que bate mais depressa.
- **Figura chapada (sprite grande, `roll=False`) é o defeito que mais volta.** Procure em todo golpe, de lado e de perto: na revisão ainda havia três.
  Troque por malha achatada com `rim`.
- **Miolo branco de um talho: até 12% da largura.** Com 30% vira diamante.
- **Corte rápido precisa de três coisas no quadro do impacto:** a lâmina deformada, a lua inteira do rastro e a marca no alvo. Uma só não se lê.
- **Risco vertical (queda, chuva de luz) vira barra branca** em quem está embaixo: `clear` de 3 a 4,5 blocos.
- **Som de pano rasgando:** a gravação corrida, crescendo, com um sopro junto. O começo do rasgo sozinho o juiz ouve como tiro; o mesmo pano uma oitava
  abaixo, como metralhadora. Teste camada por camada (tirar uma de cada vez) antes de reescrever a receita.
- **O que os cortes aprovados têm em comum:** quase toda a energia abaixo de 2 kHz e um corpo que se sustenta uns 0,3 s.
- **Antes de instalar um módulo, veja se os sons dele esperam parecer.** Para levar só alguns efeitos, escreva o JSON deles e mais nada.
- **Som com impacto (Iai, 2026-12-27):** silêncio de verdade antes, grave que nasce junto do golpe, e a música só volta depois da cauda. O resto está em
  `art/forge/sound/README.md`, "Golpe com impacto". Nada de pedra batendo nem caco na frente: soa a bloco do jogo quebrando.
- **Depois de instalar, procure `minecraft:` no JSON do mob.** Som do jogo original escondido (bigorna no aparo) tapa o som novo.
- **Estado no mob se lê no corpo (2026-12-30).** Ícone emoldurado em cima dele foi reprovado ("um quadradão"). `status_fx()`: tinta, manchas (`dirt`, com
  `film: 0` para respingo solto), efeito preso ao corpo e, para o que é da cabeça, `"head": True`. `"icon": True` (o desenho solto) só para o que o corpo não conta.
- **Funil pequeno: nem véu nem fita grossa.** Com véu entre as faixas ele lê como taça de vidro; com uma fita opaca de três voltas, como bandagem rasgada. O que lê
  como vento são correntes finas que afinam nas pontas (as `_bands` do Redemoinho), em dois funis, um dentro do outro. Antes de inventar um vento novo, encolha o que
  já foi aprovado.
- **Malha clara que aparece marrom no jogo é a luz do Minecraft.** Ela sombreia pela direção da face, mesmo com `bright`. `"flat": true` desliga; a prévia da forja não
  mostra a diferença, a foto do laboratório mostra. No céu, some também com as nuvens por cima: `"depth": true`.
