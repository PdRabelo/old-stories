# Lições da forja de mobs

Leia antes de modelar. Acrescente no fim de cada mob o que aprendeu **e que serve a outros mobs**
(uma linha ou duas, com o porquê). Não registre aqui o que já está no `art/forge/README.md`.

## Referências de qualidade (piso, não teto)
Mobs que o usuário aprovou como o nível mínimo esperado (Wendigo e Sino-do-Céu em 2026-11-25; as duas gárgulas em 2026-11-28; Campeão Caído e Sombra em 2026-12-26). Estude **o que fazem bem**; não copie
a geometria, a paleta nem a estrutura do script. Mob novo tem que ter silhueta e ideia próprias e, no mínimo, este
nível de cuidado. Se um mob novo ficar melhor, o usuário decide trocar a lista: não troque por conta própria.
- **Wendigo** (`art/forge/mobs/wendigo.py`, bípede alto): forma refeita em meio pixel e articulada; cabeça
  com o maior investimento de detalhe; pelo, osso, sangue e olhos de órbita funda com pontinho aceso (ponto focal);
  marchas `walk` e `run` com passada proporcional à perna; ataques de corpo inteiro com peso e telegrafia.
- **Sino-do-Céu** (`art/forge/mobs/sky_bell.py`, flutuante): silhueta que lê sem textura (sino, pétalas, fios);
  ponto focal decidido antes (núcleo) e o resto mais escuro que ele; cards com alpha de pétala, fios finos com
  dobra em S, onda viajante e mola; cada golpe com preparação, impacto e recuperação, e o instante de impacto
  como constante única entre animação e JSON; brilho de verdade (`m.halo`) e voo de verdade (`model.flight`).
- **Gárgula de Torre** (`art/forge/mobs/tower_gargoyle.py`, mini-boss voador, 276 cubos) e **Gárgula de Beiral**
  (`art/forge/mobs/eave_gargoyle.py`, minion do mesmo kit): bípede voador de pedra com poleiro dormente, pele de estátua
  que se solta ao acordar, voo de combate com órbita e investida mirada, golpes telegrafados (garra, rasante/dash, lufada,
  queda de torre, cabeçada) e um bando com identidade: grito de chamada com anel de brasa, bufe visível, fichas de ataque
  (no máximo 2 mergulhando), coleira em alerta e morte do líder apagando a brasa dos filhos. A pequena mostra como fazer
  minion da mesma família: kit compartilhado com parâmetros, tamanho por `render_mul`, 3 texturas sorteadas, sem cópia de rig.
- **Campeão Caído e Sombra** (`art/forge/mobs/fallen_champion.py`, `champion_shade.py`; efeitos em `art/forge/fx/skills/shade_blows.py` e
  `champion_rites.py`), **o piso novo desde 2026-12-26**, "pros novos mobs, especialmente bosses". O que carrega esse nível:
  - *O aviso sai de onde o golpe nasce.* Mordida avisa com a boca e com fios que ligam a goela ao peito do alvo; garra, com fios nos
    dedos que esticam até ficar tesos (teso = agora). Marca no chão só em golpe que varre o chão.
  - *Efeito com volume.* Braço de tinta redondo, casca, lente, lasca que tomba: olhe de lado e de primeira pessoa. Folha chapada, fileira
    de bolinhas ou risco de um pixel não passam.
  - *Quadro borrado.* No quadro mais rápido o modelo estica e entorta de verdade (`scale` por 1 ou 2 ticks) e deixa a tinta para trás. Parado
    fica errado; em movimento é o que dá velocidade.
  - *Corpo que arrasta.* Ombro, cotovelo, mão e pano chegam em tempos diferentes; a armação vai para o lado contrário e o fim passa do ponto.
  - *Som da própria coisa,* de gravação, conferido por `python -m forge.sound.juiz` antes de mostrar.
  - *Aviso para quem está de costas* (`shade_side`) e cada golpe com ideia própria: tire a cor e ainda dá para saber qual é.
  - *A arma passa por você.* No tick do acerto a lâmina tem de cruzar a frente, na altura de um corpo. A estocada e a varrida do combo do
    Campeão passaram por várias revisões no olho apontando para o lado, porque de perto o quadro parecia bom: confie na linha `mira` do `qa.txt`, e olhe de lado e de longe.
    Golpe que gira precisa de chave no meio do caminho (atrás, frente, fim): só com começo e fim, a interpolação corta por cima ou por trás. Estocada:
    o quadril e o ombro da arma vão **para dentro** do golpe, e a sobra afunda no mesmo rumo.
  Num boss, **todo** golpe chega aqui, inclusive o básico: a folga entre o melhor e o pior golpe é o que o jogador percebe.
- **Feedback de gameplay (o que o usuário mais elogiou, vale para todo mob):** o jogador precisa de uma pista
  clara e uma chance de reagir, e o mob precisa ser difícil de ignorar.
  - *Telegrafia por mais de um canal, não só visual.* O Sino-do-Céu quase não avisa com o corpo, mas toca um sino
    antes de cada golpe (som de ametista, tom agudo): o jogador ouve e tem tempo de esquivar. Som, partícula,
    postura e marca no chão se somam; escolha pelo menos um que não dependa de olhar para o bicho.
  - *Proatividade.* O Sino-do-Céu voa até você, sobe e mergulha, nunca fica parado esperando ser atacado, então
    não dá para ignorá-lo nem matá-lo "de graça". Mob comum que só espera ou só persegue em linha reta é fraco:
    dê a ele movimento próprio (investida, mudança de altura, recuo) e golpes que escolhem pela distância.
  - *Movimento com personalidade.* Marchas que acompanham o que ele é (pulsos de sino, passada de caçador),
    transição suave entre elas e animação que reage ao dano (`hurt`). O usuário citou a movimentação como uma
    das razões de o Sino-do-Céu ser referência; o Wendigo (versão final) acerta o mesmo com a passada e o peso.
- O que os dois têm em comum e vale mais que qualquer detalhe: o usuário viu a prévia, apontou o que estava
  fraco, e o mob foi refeito até a forma, o brilho e o movimento convencerem. Não pare na primeira versão que
  passa no QA; o QA é necessário, não suficiente.

## Outros exemplos por plano de corpo
- **Muitas patas, comprido e baixo:** `art/forge/mobs/exemplos/ash_scorpion.py`.
- **Espiritual com véu (cards):** `art/forge/mobs/exemplos/espirito_cristal.py`.
- Referência externa de qualidade (só olhar, não copiar código): `wendigo-kit/wendigo-kit/previews/`
  e o método em `wendigo-kit/wendigo-kit/GUIA_PARA_O_CLAUDE.md` (§3, §5, §6).

## Forma
- **A forma pesa mais que a textura.** k=2 numa geometria de pixel inteiro fica pior que k=1: o
  detalhe fino da textura só denuncia a forma tosca (wendigo_a2, golem_a2, cristal v2). O escorpião e
  o wendigo_a3 ficaram bons porque a geometria foi refeita em meio pixel e articulada.
- **A cabeça recebe o maior investimento.** O crânio do wendigo_a3 saiu um bloco grande e liso
  (cubo principal 6×5×6,5) e a galhada de varetas de 1 px: forma certa no corpo, cabeça pobre. Recorte
  órbitas, focinho e maçãs; afine chifres da base para a ponta.
- **Ponto focal antes de pintar.** O acento do Véu do wendigo_a3 ficou em 0% da textura: os olhos
  sumiram e nada puxa o olhar.
- **Bípede magro precisa de massa lateral** (ombros, costelas, pelo em cards) senão vira palito de
  frente.

## Cor
- A rampa Terra é "madeira, couro": pintada com fios verticais regulares, pelo vira tábua. Pelo pede
  rampa derivada dessaturada e fios irregulares (comprimento e tom por fio).
- Sangue uniforme parece luva; use filetes. Muito vermelho no crânio fica sujo. Olho grande e
  brilhante fica cartunesco; ponto pequeno no fundo de órbita funda assusta mais.

## Animação
- **Euler em peito inclinado:** pose de braço não se chuta em ângulos; resolva por FK (sonda no
  scratchpad) para não atravessar o crânio. Torção de tronco vai na pelve, não no peito inclinado.
- **Compensações de repouso:** se a animação endireita um osso que em repouso compensa a inclinação
  do pai, o filho gira junto ("braço de zumbi"). Compense.
- **Curvas somadas:** dobrar pelve, abdômen, peito e pescoço juntos enfia a cabeça no chão;
  distribua e contra-gire o pescoço.
- **Passada proporcional à perna.** A `walk` do wendigo_a3 tinha passada de 7 px num bicho de 64 px
  de altura: o mob desliza. A passada por ciclo tem que ser da ordem do comprimento da perna, e mob
  rápido precisa de marcha de corrida.
- **Ataque de corpo inteiro.** Patada com as pernas paradas foi rejeitada pelo usuário no kit; o
  peso vai para uma perna e o pé planta.

## Flutuante com brilho (sky_bell, 2026-11-25)
- **Sino de cubos não é pirâmide:** camadas de 0,5 px com raio de elipse (múltiplos de 0,25) e o quadrado girado 45° 0,25 px mais baixo (não briga com o topo) dão cúpula redonda; camadas de 1,5 px viram pirâmide escalonada.
- **Card no jogo = uma face só (2026-11-27):** o UV de caixa gera frente e verso no mesmo plano e a passada base do GeckoLib desenha sem culling, então as duas brigavam. O `GeoRpgMobRenderer.renderCube` descarta a face sul/oeste/baixo de todo cubo de espessura zero na passada base; a de brilho (com culling) mantém as duas. Não "conserte" card com caixa de 0,01 px: isso volta a ter duas faces quase coplanares.
- **Halo não pode atravessar a malha (sky_bell, 2026-11-27, visto em vídeo):** o sprite é um plano testado contra a profundidade; dentro da cúpula ele acendia só as camadas atrás do plano, e o corte seguia o contorno das camadas e piscava a cada balanço ("camadas disputando"). Halo largo: `toward_camera` maior que a distância do centro dele até a borda da malha que cobre. Só um halo pequeno pode ficar atrás de uma peça inteira (pétala), nunca fatiando uma superfície de lado.
- **Cards viram pétala só com alpha lanceolado** (largura = f(posição), contorno exato). `ragged` num card pica o contorno em ruído; pétala de caixa fina parece telha.
- **Prévia não mostra brilho.** A forja desenha só a textura iluminada; para julgar mob emissivo, renderize o glowmask por cima (`render(..., flat=True)`, ver o script de prévia emissiva do sky_bell) em fundo escuro. Pintar o bicho todo como emissivo some o contraste do núcleo: deixe a cúpula mais escura que o ponto focal.
- **Brilho de verdade = `m.halo()`** (luz aditiva desenhada pelo jogo, `HaloLayer`), não cor viva na textura. O usuário quer luz, não tinta clara.
- **Fios soltos:** muitos segmentos finos (0,5 px) com dobra em S no repouso (rotação alternada por segmento, ajustada depois de `taper_chain`), onda viajante em cada cadeia e `follow_through` com driver = −rotação do corpo.
- **Loop não pode ter giro contínuo:** o fechamento do loop zera o último quadro; use oscilação (seno) para satélites em órbita e giro de ida e volta nos ataques (um giro de 360° terminaria desfazendo na troca de animação).
- **Fio que toca o chão no repouso:** tire um segmento em vez de deixar afundar em `idle`/`hurt` (o QA acusa pé abaixo do chão).
- **Voo é recurso do motor, não da arte (aprendido no sky_bell):** mob que "flutua/voa" na ficha precisa de `model.flight` no JSON (sem gravidade, navegação aérea, altura de pairo, investida mirada no alvo). Antes de fechar a ficha de um flutuante, diga ao usuário que o motor só voa se `flight` estiver ligado, e peça para ele decidir; pairo só visual com mob de chão foi lido como bug.
- **Sprite aditivo:** degradê no RGB (preto fora) e intensidade na cor; contar com o alfa da textura num `RenderType.eyes` gerou um quadrado branco em volta do mob.

## Gárgula de Torre (tower_gargoyle, 2026-11-27)
- **Meio pixel não é só resolução, é espessura.** A v1 usou k=2 mas desenhou com caixas de 3 a 5 px e saiu um blocão ao lado de Wendigo e escorpião. O nível deles vem de membros de 1,5 a 3 px, muitas peças pequenas (200+ cubos), dedos e garras individuais e volumes que afinam. Antes de modelar, compare a espessura dos membros com a do Wendigo, não só a contagem de cubos.
- **"Largo" não é "porco", "comprido" não é "jacaré".** Crânio largo e curto sem disco de focinho: ponte do nariz em cunha, narinas em fenda nas laterais, sobrancelha pesada inclinada para dentro, maçãs que abrem para fora, lábio arreganhado com presas finas e queixo à frente do focinho. Os olhos têm que ficar acima do focinho, senão o focinho os esconde de frente.
- **Garra é um gancho, não a ponta pintada de escuro.** Cadeia fina de 2 a 3 segmentos que continua o dedo (`taper_chain` com `bend`), marfim com a base fuliginosa. Dedo do pé deitado: a curva para baixo atravessa o chão no repouso (o QA acusa), então eleve o eixo do dedo e meça.
- **Asa de morcego de pedra:** autore no plano horizontal do layout (úmero, antebraço, dedos como `taper_chain` em XZ) e a membrana como UMA carta por osso com alpha por polígono (ponto no polígono vetorizado nas coordenadas locais X, Z) mais distância às varas para as nervuras. Dobrar é rotação de repouso: o osso do braço sobe e o do punho gira a mão para baixo. O tronco inclinado inclina junto o plano da asa: compense o X do osso da asa (o plano só fica horizontal depois de somar a inclinação do peito) e confira as pontas com `FK`.
- **Tronco inclinado escurece a face da frente** (a normal aponta para baixo e a luz da entidade fica no piso de 0,4): peça de frente que precisa ler (brasão) pendure na vertical com `m.hang` ou pinte mais clara.
- **IK de pé e mão preso ao chão** (`leg_ik` com alvo zero) mantém pés e mãos plantados com a pelve se mexendo; peso `w(t)` solta no ar. Em transições (despertar, volta ao poleiro) o IK pode virar para o lado errado partindo das chaves zeradas: guarde as juntas que o IK achou na pose de estátua (`a.baked()`) e use-as como chaves nas pontas.
- **Rabo e pelve baixa:** rabo que cai perto do chão afunda quando a pelve agacha; deixe o repouso levantar a ponta (direção horizontal e curva para cima) e confira a altura mínima do rabo em cada animação.
- **Poleiro dormente é Java:** `model.dormant` (despertar por proximidade ou dano, volta ao poleiro). A lógica roda em `tick()` e não em `customServerAiStep`, e `isImmobile()` desliga os objetivos; a pose `perch` tem nome fixo no cliente.

## Gárgula de Torre: refação do comportamento (2026-11-27)
- **Voador vanilla é lento demais para lutar.** No ar o `FlyingMoveControl` acelera 0,02 × `flying_speed` por tick: com 0,3 o mob
  faz ~1,3 bloco/s e o jogador só andando (4,3) nunca é alcançado. Voador que luta usa `flight.cruise_speed` (blocos/s, `FlyerMoveControl`).
- **Sem IA, o vanilla zera `xxa`/`zza` mas não `yya`.** Um voador que vira estátua com o último comando vertical "subir" sobe para sempre
  na pose parada. O `GeoRpgMob.aiStep` zera os três; quem escrever outro controle não deve deixar comando preso.
- **Voadora não luta como mob de chão.** Ir até o alvo e parar vira "inalvejável andando de lado". Use o `FlyerCombatGoal` (circular,
  investir mirando onde o alvo vai estar, recuar) e `track: true` nos golpes; garra rápida (armação ~5 ticks) e knockback baixo, senão o
  empurrão joga o alvo para fora do alcance e a luta para.
- **`max_range` tem que caber no golpe.** O golpe alcança `reach` + 0,83 entre as bordas das hitboxes; armar de mais longe é errar no ar
  (o `qa.txt` avisa em `reach ...`).
- **Sinais das pernas (medido com `FK`):** neste rig, coxa com X positivo leva a perna para a FRENTE e pé com X positivo levanta os dedos.
  A camada de voo antiga (coxa +22, pé +14) deixava a gárgula "em pé no ar". Pendurada: coxa -50, canela +25, pé -20 (garras a ~45°; com pé -70 elas desciam 12 px abaixo dos pés). Meça com `FK`
  antes de chutar sinal.
- **Acelerar uma animação já autorada:** `Retimed(a, escala)` escala os tempos das chaves; camadas procedurais (`fly_layer`,
  `tail_follow`) vão na animação real com a duração de jogo.
- **Voador encostado no chão se arrasta.** No chão o vanilla troca o atrito do ar (0,91) pelo do bloco (0,6 × 0,91 na
  pedra): o `FlyerMoveControl` compensa com o atrito real do bloco e, com destino, sobe pelo menos 0,18 bloco/tick até sair
  do chão; o fim do despertar dá um impulso de decolagem. Voador não leva dano de queda (`causeFallDamage`).
- **Vigia no alto:** `dormant.wake_range` é horizontal e `wake_height` é a tolerância vertical. Ao aumentar a percepção,
  aumente junto `follow_range` (o vanilla larga o alvo além dele, em 3D) e `leash_range`, senão ela acorda e desiste.

## Gárgula de Beiral: minion de família (eave_gargoyle, 2026-11-27)
- **Minion da mesma família = kit, não cópia.** `eave_gargoyle.py` importa o módulo da grande e muda só o que a ficha pede (parâmetros de `geometry()` com padrão idêntico; reconstruir a grande e comparar os hashes do `out/` prova que ela não mudou). Mudar o padrão da grande muda a pequena junto; peça de uma só (brasão, corrente) vira flag.
- **Tamanho menor sem refazer a geometria:** `m.render_mul` escala o `render_scale` (1/k × mul) e a hitbox vem de `width`/`height` do JSON; a QA da forja mede o tamanho autorado (o `size:` do `qa.txt` fica 1/mul maior que o do jogo).
- **Variantes de textura:** `m.tex_variants` pinta a mesma geometria N vezes; os materiais precisam ler o estado de variante na hora de pintar (`tower_gargoyle.VARIANT`), com o padrão idêntico ao original. Em tamanho pequeno as diferenças somem: exagere musgo, fuligem e rachadura de propósito.
- **Reaproveitar animação com outros tempos:** troque as constantes de tempo do módulo só durante a chamada (`try/finally`); as chaves absolutas da animação original têm que caber no novo comprimento.
- **Avisos de "afunda no chão" em voador são esperados** (os pés ficam pendurados, o corpo paira); a grande tem os mesmos.

## Vigia do Sepulcro: olho flutuante com fases (crypt_watcher, 2026-11-29)
- **Penduricalho de voador que anda de lado e de ré não se anima na marcha.** Arrasto gravado em "walk" aponta para o lado
  errado quando o mob recua. Use `model.dangle` (física no cliente pelo movimento real) com ossos que nenhuma animação
  toca (`*_d1`, `*_dyn`, `lean`); a animação só balança por cima.
- **Três donos de osso.** Pose de fase, física e animação do corpo não podem dividir osso: crie um osso pai para cada um
  (`squint_top` > `lid_top`; `chain_1_mount` > `chain_1_d1` > `chain_1_1`).
- **A prévia da forja mostra uma animação por vez.** Com controlador de fase, renderize a soma (pose da fase por cima da
  do corpo) antes de julgar.
- **Peça que fica parada não vai no osso que fecha.** O cenho preso à pálpebra girava junto e abria um buraco escuro.
- **Pupila que dilata muito vira buraco preto** quando a pálpebra está meio fechada: teto de ~1,5×.
- **Corrente:** argolas em carta (alpha oval), planos alternados, passo 1,75 px com argola de 3 px e um pino fino em cada
  junção. Com passo maior, de um dos lados ela vira pontos soltos.
- **Olho grande:** esclera quase preta, íris escura por fora e anel claro só junto da pupila em fenda, cenho caído sobre o
  topo da íris. Pupila redonda grande com íris pastel ficou fofo.
- **Pose de apontar** (haste, braço): resolva a raiz por busca numérica com `FK` e nivele o olho invertendo a rotação dos
  pais (`aim_pose`, `_eye_level`), em vez de chutar ângulos.

## Lobo: rosto pequeno (wolf, 2026-11-29)
- **Olho tapado pelo focinho é o erro que mais passa:** a ponte do focinho cobria a metade de dentro dos olhos e sobravam dois
  cantos acesos. Aproxime a câmera no rosto (frente reta e 3/4, escala bem maior que a do `04_head`) antes de mostrar.
- **Olho de bicho calmo é carta rente à face** (0,06 px à frente), com desenho por texel e alpha: caixa saliente vira óculos,
  com as laterais pretas. Contorno marrom quente só na pálpebra, pupila de 1 texel; contorno preto em volta toda pesa.
- **Sobrancelha em V é cara de bravo.** Para um neutro, quase reta e da cor do pelo.
- **Focinho inclinado:** mandíbula e língua giram com o MESMO pivô dos cubos do focinho (rotação de cubo, osso zerado), senão a
  boca abre um vão preto. Dentes ficam escondidos dentro da mandíbula; boca fechada não mostra presa.
- **Quando o usuário diz que o rosto está feio, renderize 3 desenhos lado a lado** (uma constante de estilo no script) para ele
  escolher.
- **"Mais parecido com o antigo" e "volta pro formato antigo" são ambíguos:** confirme se é o corpo ou o rosto, e QUAL versão,
  antes de reconstruir. No lobo, uma reconstrução blocuda inteira foi descartada. Guarde cópia do script antes de trocar a forma.

## Quadrúpede e mob neutro (wolf, 2026-11-29)
- **Patas de cachorro:** na passada, a pata da frente precisa dobrar o pulso (`toe_pitch` ≈ −48 só nas dianteiras, −18 nas
  traseiras); com −16 ela viaja chata no ar. Com a ponta para baixo, dê +1 px de `lift` ou o QA acusa pé arrastando.
- **Quatro patas no chão numa ação:** um `plant_feet(a, fn)` com `leg_ik` por pata (offset, pitch) resolve idle, rosnado,
  uivo, mordida e salto; o corpo mexe livre e as patas ficam.
- **Cauda levantada:** corpo que agacha ou empina a traseira enterra a ponta; levante os três gomos, não só o primeiro.
- **Mob neutro:** use o bloco `temperament` (aviso em loop, provocação e uivo da alcateia). A animação de aviso TEM de ser
  `loop=True`: o jogo toca uma vez com duração longa e encerra quando o aviso acaba. Testar no criativo não mostra nada.

## Javali-de-barro: casca em placas e investida reta (mud_boar, 2026-11-29)
- **Casca, crosta ou carapaça não é um monte de caixas.** Caixas de 1 px em ângulos soltos leem como blocos empilhados.
  O que funcionou: polígonos que dividem os mesmos cortes, cada um fatiado em tiras de meio pixel coplanares (`crust`),
  assentados por cima da carne medindo as caixas do corpo no repouso (`body_solids` + `seat`), e a pintura medindo a
  distância ao contorno do POLÍGONO (não das tiras). Fresta: fio de 1 texel; mais grosso vira camuflagem.
- **Peça pequena demais vira ruído:** poucas placas grandes leem melhor que muitas.
- **Pernas por juntas:** descreva as juntas no repouso (z, y) e calcule as rotações (`leg`): o casco nasce assentado.
- **Cartas e caixas com contas:** um ajudante que arredonda os tamanhos para meio pixel evita erro de build a cada número.
- **Investida reta sem Java:** o mob gira só até o primeiro `hit`; ponha o primeiro golpe no tick em que o primeiro
  `lunge` começa e repita os empurrões (0,27 por tick, 11 ticks ≈ 6 blocos). Golpes repetidos dentro de 10 ticks
  contam como um acerto só. Some o atraso da transição (+2 ticks) em golpes, empurrões e partículas.
- **Perna curta tem pouca folga de IK:** meça (soma dos trechos × distância reta) antes de escolher a passada.

## Variante corrompida sobre um mob pronto (corrupted_wolf, 2026-11-29)
- **Kit sem copiar:** importe o módulo do sadio, chame `geometry()` e `paint()`, depois tire, redimensione e acrescente
  peças pelo nome do cubo. A corrupção entra como camada por cima dos materiais prontos (embrulhe `face_paints[nome]` e
  repasse o `alpha`, senão as cartas viram placas). Prove que o sadio não mudou comparando o md5 dos arquivos antes e depois.
- **Peça nova num focinho inclinado** precisa do mesmo pivô e rotação dos cubos do focinho, senão flutua e pisca.
- **O que fica atrás da juba some:** costelas expostas precisam sair para fora (x 4) e ficar atrás do ombro, sem cartas na
  frente.
- **Escala no peito de quadrúpede enterra as patas** (os braços são filhos dele e o IK não vê escala): respire pela juba.
- **Salto de mob de chão não mira a distância.** `lunges.forward` 0,62 anda ~2,2 blocos; 1,15 anda ~2,8 em 4 ticks e ~4,5
  no total. Escolha o tick do golpe pela distância percorrida e o `max_range` por ela.

## Sapo-boi: bicho agachado, papo que infla, língua (bog_toad, 2026-11-29)
- **O que infla por escala precisa nascer redondo.** Caixas escaladas viram um caixote; fatias ovais de meio pixel
  (duas caixas cruzadas por fatia) inflam como balão. Mostre a pose inflada junto com a forma: é parte da silhueta.
- **Pata com dedos longos tomba.** O `leg_ik` não controla yaw nem roll do último osso; em perna que abre para o lado
  os dedos furam o chão. Nivele o pé nos três eixos depois do IK (`level_feet` no script).
- **Perna em 3D:** monte cada trecho reto em −Y e resolva a rotação pelo vetor até a junta seguinte (`limb`/`aim`).
- **Boca grande sobre outra peça abre por cima:** levante a cabeça e contra-gire a mandíbula.
- **Língua-chicote:** haste que estica por escala em Z e ponta separada que viaja por posição, as duas no mesmo ângulo.
  Fina demais some a distância: engrosse haste e ponta durante o golpe.
- **Olho em torre quadrada com tampa chata vira lanterna.** Cúpula em degraus, pálpebra em cruz e sobrancelha só na
  borda de cima; sobrancelha que desce sobre a íris apaga o olho.
- **Esquiva não se faz com `turn_speed` baixo.** O mob começa o golpe com o corpo torto e erra o jogador parado. Gire
  rápido (25) e trave a mira antes do impacto (`lock_ticks` no primeiro golpe); mob baixo precisa de `reach_up`.
- **`max_range` tem que caber no que o golpe alcança**, com o jogador parado: caixa vanilla 0,83 + `reach` + o que o
  mob anda até o tick do impacto. Salto e bote de chão: `"aim": true` no `lunge` (`forward` vira teto). Corrida: um
  impacto por tick até parar, todos com `"once": true`. `trigger_range` de área menor que o `radius`.
- **Mob que cola e só morde parece burro.** O golpe de longe precisa de espaço: `spacing` abre distância depois do
  golpe curto e emenda o longo.
- **Golpe só de longe + habilidade com recarga deixa um buraco:** quem cola no mob bate de graça. Confira o que ele faz
  a distância zero com a habilidade em recarga.
- **Som prometido na ficha tem que virar som no JSON.** O Vigia abria a boca no despertar sem gritar: a prévia é muda e o QA
  não confere. Antes de instalar, passe a ficha linha a linha atrás de cada som (grito, rugido, estalo) e confira o tick.
  Som no meio do despertar usa `dormant.wake_timed_sounds`; `wake_sound(s)` tocam no começo.

## Campeão Caído: humanoide e chefe de várias fases (fallen_champion, 2026-12-04)
- **Humano tem de parecer Minecraft.** A primeira forma (rosto esculpido em meio pixel, 48 px de autoria) foi recusada:
  "não parece Minecraft". Humano/NPC usa o corpo do jogador (cabeça 8x8x8, tronco 8x12x4, membros 4x12x4), pintura em
  pixel de 1 px (`px()` do script arredonda as coordenadas antes do ruído) e o rosto PINTADO; o detalhe extra vem de
  peças simples por cima. Membros em dois trechos (cotovelo, joelho) não mudam a silhueta e deixam animar.
- **O que não é humano pode ter mais detalhe** (a sombra: meio pixel, armadura em camadas), sem destoar do resto.
- **Mudança de aparência por fase = variante de textura** (`m.tex_variants` com um estado lido pelos materiais), não
  geometria nova: o rosto possuído avança em três texturas.
- **Penduricalho que ficaria estático e feio vira cadeia de ossos ondulando** (penacho em 4 segmentos com onda viajante
  no controlador de fase).
- **Eco/cópia de gesto:** copie só a DIFERENÇA em relação ao quadro 0 (`shade_echo`), senão o eco começa já na pose da
  guarda e fica com o braço levantado o golpe inteiro.
- **Algo grande preso ao peito tomba junto quando o peito inclina.** A sombra vai na raiz (`root`), não no `chest`.
- **Pernas no ar (salto feito só na animação):** os alvos do IK dos pés têm de subir junto com o corpo (y do pé ≈ y do
  corpo − encolhimento), senão a perna estica até o chão.
- **Golpes com movimento grande (passo-relâmpago) não andam pela animação:** o servidor move o mob (BossMoveRunner) e a
  animação só faz a pose; o aviso `reach` do qa.txt é esperado nesses golpes.
- **Record do Minecraft tem limite de 16 campos:** `Model` e `MobAttack` já estavam cheios; o kit de chefe entrou como
  um campo só (`model.boss`) e `family` + `family_death_range` viraram um MapCodec solto (`FamilyLink`).

## Campeão Caído, parecer R2 (17 animações refeitas, 2026-12-10)
- **Perna de cachorro vem do IK, não da pose.** De uma perna reta o `leg_ik` escolhia às vezes a solução espelhada
  (pé à frente do joelho): 28 de 36 animações tinham quadros assim, inclusive aprovadas. Bípede de gente declara
  `m.human_knees(...)` (limite na canela e partida dobrada) e a folha avisa o joelho invertido.
- **Tronco inclinado para trás na corrida = desenho animado.** Lembre o sinal: no tronco, rot X + leva o topo para
  TRÁS. Corrida pesada: quadril -17, peito -9, cabeça +24 contra a inclinação; as pernas correm debaixo do corpo.
- **Marchando = pé alto demais no passo curto.** Lift de 4,2 px no andar em guarda subia o joelho; 2,3 arrastava
  (qa: lift medido 0,9 px). Ficou 3,3.
- **Guarda de espada se resolve por FK, não por chute de ângulo.** Mão no ponto, direção da lâmina e do fio, a outra
  mão alcançando o punho (espada de mão e meia = duas mãos): o solver devolve os ângulos (com o giro da espada limitado
  a ±45 em Y e Z, senão a interpolação de Euler gira a lâmina no caminho). Mão junto do rosto com lâmina deitada lê
  como punhal.
- **Espada não entra no chão no pouso nem no agachamento:** com o corpo baixo, qualquer lâmina para baixo crava. Abra
  para fora na horizontal ou leve para trás e para cima (também por FK).
- **Corpo inteiro = quadril, peito, cabeça e os DOIS braços em sentidos opostos** (contrapeso), mais antecipação,
  sobra e assentar; no salto, as pernas encolhem relativas à altura do corpo e tesouram contra o giro do tronco.
- **Quem é dono de cada osso no jogo:** o controlador de fase (registrado depois) vence nos canais que ele anima. Na
  fase 2 ele é dono da cabeça, da mandíbula, da posição da raiz e dos panos da sombra; o golpe só pode mexer no resto.
  Para a sombra olhar e dar bote com a cabeça no golpe, entrou um osso de pescoço sem cubos (`shade_neck`).
- **Sombra viva no Eco:** além de repetir o gesto dele (`shade_echo`), ela se prepara enquanto ele bate (empina, torce,
  a garra livre sobe aberta) e dá o bote com a raiz inteira, o pescoço e a garra (`shade_act`), com recuo trêmulo; entre
  golpes o pescoço procura devagar com um tique torto. Quando a pose de repouso dela difere da dele (a espada dela
  pende), o eco copiado aponta a lâmina errado: aí ela ganha golpe próprio (a fissura de duas mãos).
- **Aparecer sem mudar de tamanho:** escala achatada (poça) lê "tosca, desigual, mudando de tamanho". A sombra sobe do
  chão (toda enterrada no início; o chão a esconde no jogo e, com `clip_ground`, na folha), as garras rompem primeiro.
- **Mordida é da cabeça:** empina com a boca abrindo devagar até escancarar, bote do pescoço (o corpo vai menos), fecha
  num estalo que passa do fechado e quica, e sacode arrancando. A onda da mandíbula sai durante a mordida
  (`quiet_jaw`).


## Lobo lobudo: coiote de desenho (wolf v2, 2026-12-04)
- **Canídeo que lê "Papa-Léguas":** focinho mais comprido que o crânio e estreito (bico), orelhas maiores que a cabeça,
  cabeça pequena na ponta de pescoço longo, perna de palito e cauda rala. Lobo = crânio largo, focinho do tamanho do
  crânio e alto com trufa quadrada, orelha de ~metade da cabeça, pescoço curto na juba, perna de 2 px e pata grande.
  Meça as razões no script (focinho/crânio, orelha/cabeça) antes de julgar a prévia.
- **Carta de pelo em leque vira barbatana de frente.** Juba lateral que sobe até as orelhas com yaw ~20° e tufo de
  bochecha quase horizontal aparecem como aletas ao lado da cabeça. Juba abaixo da linha dos olhos e quase paralela ao
  corpo (≤10°); tufos pendendo. Para achar o culpado, renderize a frente tirando um grupo de cartas por vez.
- **Faixa escura de "boca aberta":** linha de lábio pintada também na face da frente (focinho e queixo) soma com a trufa
  e vira boca escancarada de frente. Linha da boca só nas faces laterais.

## Ceifador de Restolho: boneco travado, foice na mão, 2 fases (stubble_reaper, 2026-12-14)
- **Movimento "parado e estalo" é um ajudante, não um easing.** `snapkeys`/`jerk` no script: cada pose fica IMÓVEL
  até o tempo da próxima menos o estalo (0,05 a 0,1 s, `easeOutCubic`) e pode passar do ponto e corrigir (`over`).
  Poses inteiras num dict por instante; osso ausente volta ao repouso. A palha (e só ela) fica viva: vento em seno e
  uma mola que reage à VELOCIDADE do corpo (derivada da trilha), não ao ângulo: com o ângulo a palha fica torta
  enquanto o corpo segura a pose.
- **Arma longa na mão: mire no mundo, não no braço.** O osso da arma é filho da mão; o valor de animação que dá a
  direção de mundo desejada (cabo para lá, lâmina para cá) sai da rotação acumulada dos pais na pose (`scythe_value`).
  Desconte o `root` se ele gira (a Roda gira o `root`), e escolha o caminho curto entre chaves (±180).
- **O punho que envolve o cabo mora no osso da arma.** Então a arma não desliza na mão (o punho iria junto); para
  alcançar mais, estique o braço.
- **Cabo comprido que vai até o chão afunda** sempre que o corpo abaixa (passada, agachada): deixe o pé do cabo um
  palmo acima do chão no repouso.
- **Perna reta não acompanha pelve alta.** Com a passada medida (stride × apoio), a pelve tem de descer até
  √(perna² − (meia passada)²); acima disso o pé sai do chão e o QA mede apoio baixo (23% em vez de 44%).
- **Golpe duplo:** dois impactos a menos de 10 ticks contam como um. A ficha pedia 0,7 e 1,05 s; ficou 0,7 e 1,3.
- **Fase 2 que tira roupa:** a variante de textura deixa os materiais de pano e palha transparentes (embrulhe
  `face_paints[nome]` e devolva `alpha=0` com a variante ligada); o controlador de fase só faz o voo da palha no
  estouro. A textura troca no `burst_tick`.
- **Nome de partícula não pode repetir nome de cor da pintura** (`DIRT` era a cor de terra e virou dict de partícula:
  o build quebra dentro de um material).
- **"Parado e estalo" só nos golpes.** Na locomoção ele lê como robô (o usuário reclamou do andar e da corrida com
  braço travado e perna fluida). Andar/correr em seno contínuo no corpo todo; o estalo fica na cabeça e nos ataques.
- **Arma de cabo longo: mão no pé do cabo.** Segurar no meio deixa a arma curta e o golpe feio. Ao mudar a pega,
  reângule cada golpe com um script de cinemática direta que imprime a ponta da lâmina e a menor altura por instante
  (rápido, sem build completo); o build só avisa o pior quadro.
- **Cintilação em GIF parece z-fighting.** O pontilhado do GIF muda por quadro. Antes de caçar faces coplanares,
  confira um quadro em PNG; `anim_gif` agora salva sem pontilhado e, para mostrar ao usuário, prefira WebP animado.
- **`reach` é somado a uma caixa que já é grande.** O golpe acerta quem encosta em
  `hitbox + sqrt(2,04) - 0,6 + reach`, um quadrado (1,41 vez mais longe na diagonal). Um `reach` "do tamanho da
  arma" acerta quase 1 bloco além da lâmina. Use a linha `alcance` do `qa.txt` (ponto do modelo mais longe dentro
  do arco, no quadro do golpe) e ajuste até ficar OK.
- **Knockback é velocidade, não distância.** `knockback` vira blocos por tick no jogador, que arrasta 0,91 por tick
  no ar: 1,0 já joga ~10 blocos, 2,4 joga ~24. Para "empurra ~3 blocos", use 0,1 a 0,2; para dar peso, `lift`.
- **Efeito que ninguém vê não existe.** O usuário julga pelos vídeos; o `--gif` agora desenha as partículas do JSON
  (`forge/mobfx.py`). Se a prévia não mostra, ele vai achar que o golpe está sem efeito.
- **Golpe de dois acertos: o 1º não pode empurrar.** O dano vanilla já empurra 0,4 e o `knockback` do 1º acerto
  soma a isso; com 0,5 o jogador sai do alcance antes do 2º e o golpe vira um só. Use 0,05 no 1º (fica em 0,25,
  menos que o vanilla) e uma investida mirada entre os acertos; o empurrão forte vai no último. A linha `combo`
  do `qa.txt` simula isso.

- **Mob que nada: `swim` no nível de cima do JSON** (`MobSwim`, em `Habits`; o `Model` está no limite de 16 campos).
  Ele reaproveita o voo novo: o mob ganha um `Flight` equivalente (`asFlight`), então a investida mirada, o freio
  depois do golpe e a luta em órbita com fichas (`max_divers`) são os do voo. O controle de nado prende todo destino
  na coluna d'água (Y entre o fundo e a lâmina menos `surface_gap`; ponto em terra vira o último ponto com água na
  reta). Sem `FloatGoal`, alvo só na água, salto e debater no seco vêm do JSON (`leap`, `stranded`).
- **A inclinação do corpo no salto não precisa de animação nem de renderer:** um osso vazio entre `root` e `body`
  (`swim_pitch`) com `model.dangle` `dir [0,0,1]` e ganho positivo: o focinho sobe quando o mob sobe e desce quando
  ele cai. O mesmo serve para o voador que mergulha.
- **Deitado de lado (flop), a dobra lateral vira vertical:** a onda da cauda em seno entra no chão metade do tempo.
  Use só o lado que sobe (`0,5·(1−cos)`) e apoie pela parte mais larga (a pá da cabeça), não pelo flanco.
- **`render_mul` encolhe o modelo no jogo; as medidas em blocos do QA precisam dividir por ele.** A linha `alcance`
  media o peixe 1,7× maior. Corrigido em `weapon_reach_qa`. Mob abaixo de ~0,6 bloco fica com o aviso "caixa maior
  que o golpe" mesmo com `reach` 0: a caixa vanilla já passa 0,83 bloco da hitbox. Aceite e conte com a investida
  para encostar.
- **Marcha de quem anda por velocidade direta** (nado, voo com `cruise_speed`): a estimativa de taxa usa
  `cruise_speed × movement`, não o atributo `speed` do chão (`gait_states`).

## Ermitão-roda: concha em espiral e bicho que se fecha (wheel_hermit, 2026-12-17)
- **Espiral = fórmula, não caixas na mão.** Raio de fora, raio de dentro e largura em função do ângulo enrolado; cada gomo é
  uma caixa girada no eixo, e a pintura refaz a mesma conta por texel (`spiral`). Uma faixa larga só, da boca ao umbigo, é o
  que faz o olho ler a espiral; faixas e costelas contrastadas juntas viram xadrez.
- **Peças iguais em leque incham sozinhas.** Gomos vizinhos no mesmo plano lateral levam `inflate` do separador de z-fighting
  (chegou a 1,3 px: contorno serrilhado). Se a forma saiu torta sem motivo, olhe o `inflate` no geo.json. Desloque cada gomo
  1/12 px em ciclo de 3 (um terço do degrau de 0,25 da meia largura) e apoie enfeite na largura REAL, já arredondada.
- **Parede que olha para o eixo acende filete claro** no meio da espiral: pinte-a no tom do sulco.
- **Peça que some ao recolher: escala zero, não 0,1.** Encolhida, as folgas entre as caixas somem e o z-fighting incha o modelo
  inteiro; com zero o verificador ignora. Se um filho precisa continuar visível (a pinça que tampa a boca), o pai fica em 0,3 e o
  filho compensa no mundo, quadro a quadro (`close`).
- **Duas peças paralelas numa pose parada** (pinça rente à boca) espalham conflito: torça 4 a 6 graus.
- **Roda que rola:** meça o ponto mais baixo em cada ângulo (`rest_height`) e apoie ali; no fim, troque -720 por 0 num corte de 1 ms,
  senão a animação seguinte desenrola a roda.
- **Teste as poses extremas junto com a forma** (enterrado, fechado, rolando): o corpo furava a concha e faltava um osso acima
  da concha e do corpo (`wheel`) para os dois rolarem juntos.

## Soldado sem Rosto: gente partida ao meio, lacaio de um golpe só (faceless_soldier, 2026-12-25; sem teste no jogo)
- **Corte limpo num corpo:** tronco em colunas de 1 px cortadas em escada e uma barra reta girada por cima, no ângulo do corte. Só com as
  colunas lê como ameia; só com a barra, como faixa pintada.
- **Elmo de fatias vira zigurate** se cada fatia tiver a sua quina clara. Uma luz só para a cúpula inteira, quina só no gume do bico. A
  viseira levantada a uns 56° é o que dá a silhueta.
- **Golpe de arma comprida: escreva onde está a mão, para onde aponta o cabo e para onde olha o fio** (`hand`/`aim`), e deixe a cinemática
  inversa achar ombro e cotovelo. Ângulo de braço à mão não passa de duas poses.
- **Arma que cai: meça no mundo a altura do cabo e da ponta em cada quadro.** A alabarda afundava 8 px no chão sem o QA acusar.
- **Rosto pálido no escuro: valor perto de 0,56.** Mais claro, vira lâmpada; e miolo aceso com a face de cima à mostra vira uma placa roxa
  quando a parte de cima cai (carvão com a beirada acesa resolve).
- **Pano pendurado numa peça que gira:** calcule a queda no mundo, não no osso.
- **Lacaio de chefe** (`boss.minion`): `max_attacks`, `lifetime_ticks`, `fair_gap` (o perigo dele não cai junto com o do chefe), `wake_fx`,
  `vanish_anim`/`vanish_fx`. Morto antes da hora, ele sai pela mesma animação. Zero XP e zero drop.
- **Mob que bate com a caixa do Minecraft acerta 41% mais longe na diagonal.** Chefe e lacaio com `reach` até 8 usam área redonda.
- **Mob imóvel não roda o passo de IA** (`customServerAiStep`): relógio de saída, de fim ou de despertar mora no `tick()`. O soldado caído
  ficou no mundo para sempre, sem erro no log; só o registro do laboratório mostrou.
- **Balanço com lacaios:** antes de mexer em vida e dano, confira se eles saem do mundo quando deviam (`linhas` de cada mob na luta gravada).
- **`sounds.step`** dá passo próprio a qualquer mob.
