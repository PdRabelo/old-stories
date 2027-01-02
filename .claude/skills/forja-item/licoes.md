# Lições da forja de itens e blocos

Leia antes da fase 3. Acrescente no fim de cada peça o que aprendeu **e que serve a outras peças** (uma linha
ou duas, com o porquê). Não repita aqui o que já está nos READMEs ou no `RECEITAS.md`. As lições abaixo saíram
do piloto da V3 (2026-11-25 e 26); o detalhe de cada uma está no "Feito" de `docs/FORJA_ITENS_V3.md`.

## Referências de qualidade (piso, não teto)
Peças que o usuário aprovou no jogo. Estude **o que fazem bem**; não copie forma, cor nem script. Se uma peça
nova ficar melhor, o usuário decide trocar a lista: não troque por conta própria.
- **Armas e cajados: sem referência.** O usuário (2026-12-21) disse que a `guild_sword` NÃO é
  referência de qualidade. Não compare arma nova com ela nem copie o que faz.
- **Consumível:** `pixel/items/potion_life.py`: onda de 1 px no líquido, só quando quem segura anda.
- **Blocos (piso escolhido pelo usuário em 2026-11-26; só estes três):**
  - `block/blocks/stained_glass.py` (vitral, `ctm` translúcido): padrão multibloco com roseta centrada na
    janela isolada, borda de chumbo e madeira conectada, uma camada só (`composed`), sem tremer.
  - `block/blocks/wooden_railing.py` (parapeito, `connected`): emenda sem costura, poste só nas pontas.
  - `block/blocks/wall_lantern.py` (lanterna de parede, `shape`): suporte visível, ferro contra vidro aceso,
    lê de dia e de noite.
- Bons, mas **abaixo do piso** (ponto de partida, não régua): `dark_log_pillar`/`dark_log_beam`,
  `tavern_table`/`tavern_bench`, `barrel`, `smith_sign` (placa de rua), `half_timber`, `archipelago_plank`
  (a textura sozinha é nota 5–6, ver "Blocos") e o ponto de coleta `iron_outcrop` ("excelente" na usabilidade).
- Exemplos ainda sem veredito (usar como ponto de partida, não como piso): `veil_druse`, `field_herb`,
  `skill_tremor`, `skill_arcane_bolt`, `effect_wet`.

## Antes de desenhar
- **Pergunte como a peça é vista no jogo** (velocidade, distância, tempo na tela). O projétil `veil_bolt` foi
  feito como item 3D e desfeito: a 40 blocos/s nenhum modelo aparece, só o rastro, e o item obrigou a gerar
  ícone, pose na mão e no chão para algo que nunca vai ao inventário. Projétil de skill é forja de efeitos.
- **A forma pesa mais que a textura**, em item e em bloco. Os blocos de textura limpa do lote C levaram 5–6
  ("limpo, mas básico, sem ar de fantasia"); o que deu caráter foi forma: tora com ponta de anéis, coluna,
  viga, lanterna, móveis, placa. O usuário quer blocos com personalidade estilo Chisel, não só cubos bem
  pintados.

## Itens
- **Rampa da casa por nome começa na Tinta** (regra dos mobs): em item dá sombra quase preta. Use lista de
  chaves (`["a", "b", "c", "d", "e"]`) ou RGB explícito; metal polido precisa de rampa até o quase branco.
- **Item mágico vivo = pulso na textura** (padrão). O **halo** (cartões aditivos; hoje sem item que o use) foi reservado
  pelo usuário para **efeito de encantamento** (pedra encantada no equipamento), ainda não implementado: não
  ponha halo fixo num item sem o usuário pedir. O brilho que corre (`glint_band`) foi rejeitado: abrupto, o
  cristal "fica igual".
- **Líquido que balança parado não faz sentido:** `META["animate"]["when"] = "moving"`.
- **1ª pessoa:** o cajado em escala 0,6 tomava a tela; ficou 0,42. Olhe a 1ª pessoa do cartão com o vanilla
  ao lado e ajuste no `display` do `model3d()`, nunca no JSON instalado.
- **Ícone e 3D com as mesmas rampas** (constantes do arquivo); o QA de cor compara o 3D renderizado, não a
  média da textura.
- **Ícone de skill:** anel em perspectiva (metade atrás do orbe) lia como um "X" a 16 px; vista de frente lê.
  Moldura com placa de fundo = 3 camadas (placa, conteúdo, aro).

- **Lote corrido não serve para a peça que importa (`short_sword`, 2026-11-28):** 14 itens feitos numa leva, sem
  entrevista nem conceitos, passaram nos simples (martelo, tenaz aprovados) e falharam na espada ("péssima").
  Lâmina em folha larga com `metal` de faixa alta virou uma placa branca em degraus; e no 3D, lâmina de uma caixa
  só é um tijolo. Arma e item de destaque: skill inteira, um por vez, com a Espada da Guilda ao lado.

## Pontos de coleta
- **Só o que aponta para fora da pedra é interativo.** O veio colhível (rachadura em segmentos) saiu; veio
  virou bloco decorativo que acende perto de um ponto fresco (pista de área, com falsos positivos).
- **O ponto some ao ser colhido** e renasce num raio fixo da âncora; minério e cristal nascem maduros, erva
  cresce. Não desenhe toco nem base de colhido para minério.
- **Cristal:** a primeira drusa "parecia um foguete", a segunda "uma mamadeira" (corpo quadrado liso, ponta
  redonda clara, apagava no escuro). O que funcionou: seção chanfrada (dois prismas cruzados), corpo em dois
  gomos com quebra para fora, ponta em degraus deslocados (bisel), lascas na base, inclinações e alturas
  desencontradas; corpo com luz parcial (`light:9`) e só as pontas acesas (corpo todo aceso fica chapado).
- **Faísca de indicação:** `wax_off` lia como pólvora preta; `electric_spark` funcionou para o ferro.

## Blocos e peças
- **Faces coplanares tremem** (no mundo e na mão). O QA pega caixas sobrepostas com a mesma rotação, não com
  rotações diferentes: no `parts.ring` as diagonais encolhem 1/32 px para a reta ganhar; no `ctm` com padrão e
  borda o install compõe uma folha só. Peça com caixas giradas cruzando caixas retas: encoste, não cruze.
- **Vidro em modelo de elementos é opaco** (o jogo recorta alfa < 0,5): vidro translúcido é `ctm`.
- **Limite do formato:** elemento de −16 a 32 px; nada passa de 2 blocos do bloco dono. Placa de 2 de largura
  só como duas peças.
- **Placa de loja = placa de rua grande**, perpendicular à parede, emblema nas duas faces (`parts.hanging_sign`),
  vista da rua dos dois lados; nunca uma plaquinha colada na parede.
- **Enxaimel:** reboco branco puro lia como "branco demais"; creme, viga de 3 px com veio, sombra de 1 px,
  cavilhas e sujeira na base. Travessa no meio com padrão 2×2 virou escada; buraco de reboco a 16 px lia como
  mancha.
- **Barril:** aros grossos ficaram pesados; aro fino (k=2, 1 px, 0,5 px para fora) lê melhor. Deitado é a face
  `lying` (agachando), não parede. Contorno de seleção numa caixa só (`META["outline"] = "bounds"`).
- **Repetição:** tijolo 8×4 lia como chuvisco e 16×8 é a pedra lavrada vanilla; 16×4 corrido ficou. Hera de
  um tile só repete visível numa parede grande: dê variantes.
- **Prova da fábrica:** o agente que fez o barril reescreveu no arquivo da peça o que a biblioteca devia dar
  (aduelas em outro eixo, tampa). Lacuna genérica volta para `parts.py`/`materials.py`; o arquivo da peça só
  compõe.
- **Tora que empilha (`rounded_log_*`):** diâmetro menor que 16 px deixa vão entre toras e deixa ver o interior
  (a `dark_log_*` tem 12 px). Octógono chanfrado de 2,5 px lê como caixa; `parts.log(profile=[(3,8),(5,7),(7,5),(8,3)])`
  (círculo de 16 px em degraus) lê redondo e continua opaco, pois toda faixa tem largura > 0. Faixas todas até a
  ponta: com recuo de 1 px a ponta mostra uma risca escura. Sem pé alargado na coluna (passaria do bloco).
- **Banqueta (`bar_stool`):** o modelo só gira cada elemento em UM eixo, então perna em três não é radial: a da
  frente gira em X e as de trás em Z (com o topo num círculo, os pés ficam quase num círculo). Sinais, conferidos
  no jogo: com o pivô no topo, rot=(+22.5,0,0) leva o pé para -Z (norte) e rot=(0,0,+22.5) leva o pé para +X.
  **O cartão enganou:** a perna do fundo (norte) fica escondida atrás das outras duas e inclinada para dentro
  parecia certa; o jogo mostrou o erro. Em peça com perna inclinada, confira também pela conta (pés no mundo:
  `elements_render._element_matrix` sobre from/to) e não só pelo cartão. `shape` agora senta (`seat`,
  `seat_height`) sem emendar: banqueta e tamborete são `shape`, móvel de fileira é `connected`.
- **Uma peça, vários apoios (`wall_lantern`):** o `shape` troca o desenho pela face. Além de floor/wall/ceiling
  há `wall2/wall4/wall6`: a mesma parede com o hospedeiro fino (tora de 12 px, muro de 8, cerca de 4), em que a
  face dele fica 2, 4 ou 6 px depois do limite do bloco. O `ShapeBlock` mede a forma do bloco de trás
  (`min`/`max` no eixo) e escolhe a mais próxima entre as que a peça declara; sem elas, é sempre `wall`.
  Desenhe a variante de poste como o desenho da parede deslocado (`wall_z = 8 + gap`), não de outro jeito: a
  chapa toca a face do poste e o corpo mantém o mesmo vão. Elementos de 16 a 32 px são válidos (aviso "sai do
  bloco" esperado); a seleção recorta a 0..16, então use `outline="bounds"` ou o alvo vira uma lasca.
- **Objeto pequeno em móvel (`bottle_shelf`):** a 1ª forma (duas prateleiras, garrafas de 3-4 px) foi recusada:
  "pequenas, parece frasco de qualquer coisa". Uma prateleira, objetos com o dobro da altura e a silhueta do que
  são. Julgue o tamanho pelo que o jogador precisa reconhecer, não por quantos cabem. Receita em `RECEITAS.md`.
- **Corrente até o teto:** pendure até y = 18, não 16: o trecho acima de 16 some dentro de bloco cheio e encosta
  numa viga fina (face de baixo em 18). Chapa de teto de 0,5 px, fora das fronteiras dos elos (z-fighting).
- **Espantalho (`scarecrow`):** a 1ª versão (sorriso, botões, amarelo vivo) foi recusada por "infantil, boba": para
  peça de lore de campo, rosto inexpressivo, cores apagadas e desgaste (tiras rasgadas, remendos com pontos, mato
  seco no pé) leem melhor que "simpático". Peça de 2 blocos de altura é só `shape` com elementos até 32 px, sem
  Java; o `ShapeBlock` usa a mesma forma para contorno e colisão, então colisão só do poste exigiria Java novo
  (ficou sem colisão). O QA de z-fighting conta até face escondida dentro de outra caixa (mesmo sentido e plano):
  dê a cada caixa sobreposta uma medida diferente (ex.: tufo de palha 0,5 px mais fundo que o poste).
- **Cor que some na peça (`ale_keg`):** o corte de cores padrão das peças (median cut em sRGB) apaga cor rara e
  saturada: a torneira de latão saiu bege e o verde da marca, cinza. Use `quantize="lab"` quando a peça tem um
  detalhe pequeno de cor própria. No `metal` pequeno, `reflection=False` (a faixa escura vira cor de outra coisa).
- **Marca numa tampa:** a tampa são 3 caixas; use `lid(..., deco=lambda p: decal(p, img, at=(x, y, z)))`.
- **Peças lado a lado:** nada que repete (aro) pode passar de x = ±8, senão duas vizinhas tremem.
- **Peça maior que um bloco (`ale_tun`):** cabe até 2x2x2 sem Java (autoria x, z de -8 a 24, y de 0 a 32), com
  `collision_box` e `texture=128`; as outras casas seguem ar (ver o docstring de `blocks/ale_tun.py`). O cartão
  padrão corta o que passa do bloco: monte vistas próprias com `scene.render_scale`.
- **Balcão em L (`bar_counter`):** o cartão mostra a fileira só por um lado; para julgar a frente, renderize uma cena
  própria (fileira com as banquetas, e os dois L de perto). Foi ela que mostrou o latão lendo como madeira e a
  canelura lendo como puxador. Receita em `RECEITAS.md`, "Balcão que dobra".
- **Direção visual incerta (placas):** antes da ficha, um estudo com 3 direções renderizadas (script no
  rascunho, `pieces.build` com um módulo em memória) decidiu em uma rodada. Numa família, o motor comum vai para
  um módulo (`block/signs.py`) e cada peça só desenha o que muda.
- **Desenho a tinta (cartazes, `forge/poster`):** o usuário prefere ícone e retrato no mesmo sépia monocromático.
  Sem cor, a leitura depende de tom e contorno: desenhe já nos tons (cabo escuro × lâmina clara). Objeto com
  partes finas (feixe de trigo) só ficou legível pixel a pixel; elipses e polígonos viraram "árvore". Pacote com
  laço lê como presente: barbante em cruz, nó curto e rótulo.
- **Retrato de mob:** o osso `head` de frente resolve a maioria; textura picada ou corpo plano não vira retrato.
- **`install` com outra sessão na mesma pasta:** o `oldstories_blocks.json` é refeito com todo bloco que tenha
  build em `out/`, inclusive o inacabado dos outros (sem blockstate nem textura no mod). Compare o registro antes
  e depois e tire o que não é seu.
- **Cepo (`kingdom_anvil`):** pé alargado em anel inteiro + dois aros lia como três cintos (barril); raízes soltas
  de tamanhos diferentes alargam o pé sem listrar. A seção octogonal (`log` sem `profile`) lê como caixote; a redonda
  em degraus fica, ainda com um resto de ripa. Detalhe de 2×2 texels com quatro pontas vira cruz (lê como Igreja).
- **Brasa (`forge_hearth`):** pedras grandes e escuras leem como "caixas queimadas"; o que lê como fogo são pedras
  miúdas, baixas e acesas na frente e as apagadas, mais altas, atrás. Branco no leito inteiro apaga o ponto focal:
  esfrie o resto e deixe o branco num lugar só. Peça que emenda com miolo cheio de objetos precisa de arranjos.
- **Peça baixa troca o vanilla de bloco cheio:** confira a construção: o que ficava na frente passa a escondê-la, e o
  papel pode estar sendo usado com outro sentido (a lareira de uma casa usava o papel `braseiro`).
- **Nada saindo do bloco para a frente** em peça de encostar: o inspetor acusa que ela entra no vizinho.
- **Sanfona (`forge_bellows`):** peça que se mexe é `META["motion"]` (README da forja de blocos). O couro lê com
  cristas finas e claras e vincos 0,5 px recuados em tom próximo; recuo de 1 px e tons muito afastados viram
  persiana. Borda gasta de 1 texel na face de cima desenha um contorno que caixas em degraus não mostram; borda e
  cinta claras e grossas roubam o ponto focal.
- **Cristal, versão que o usuário aprovou (drusas `veil_druse*`, 2026-11-28):** poucos volumes GROSSOS (3 a 14
  cristais, mestre de 3 a 10 px), hierarquia clara e pedras agarrando as laterais com a frente aberta. Substitui a
  receita antiga de gomos e degraus. **Ponta em bisel sem Java:** um cubo de lado largura/√2 a 45° do corpo, meio
  enterrado no topo (corpo a ±22,5° usa o cubo a ∓22,5°; a ±45°, a 0°). De lado a cumeeira é reta: quem inclina para
  a frente usa o eixo z. Pedra em anel regular vira bandeja ou fogueira; crista alta em peça pequena vira coluna.
- **Cor que precisa ir do fundo ao claro** (cristal): o material `crystal` manda na cor e o topo estoura num ciano
  chapado; tire a cor da própria rampa no `post` (`druse._ramp`), com t por altura e por face, e deixe os detalhes em
  `shade`. Face grande lisa: linhas de crescimento em V e um **fantasma** (cristal menor por dentro) que pulsa; o
  reflexo diagonal não pode cruzar o fantasma.
- **Ponto de coleta maior que o bloco:** `big=True` (ver o README). A união de caixas envolventes funde cristais
  inclinados num bloco maciço; por isso a forja usa cubinhos de 4 px. `build`/`install` de um id não pode apagar por
  `glob(f"{nome}_*")`: `veil_druse` levava junto `veil_druse_small` (agora casa o padrão `_s<n>_a<n>`).
- **Fogo com estados (`forge_hearth`, "Cratera"):** o que faz uma coroa de carvão ler como cratera são as faces
  viradas para o miolo acesas; pedra alta e fina lê como estaca preta. Labareda é `card` com alfa recortado por
  coluna: poucas línguas largas e claras (muitas e escuras viram gravetos) e sem interpolar. Nível "pouco" precisa
  passar do aro, senão some. A cratera só lê de cima: de frente, a 6 blocos, o que diz o estado é cor e labareda.
- **Marcador em prévia:** objeto de mentira numa vista (a peça no ninho) precisa ter cara do que representa; um
  bloco branco liso o usuário leu como defeito.
- **Peça que gira (`grindstone_wheel`, aprovada na 1ª forma):** entre duas pernas, a calha de água sumia embaixo da
  pedra; o que se vê é o trecho que avança para a frente. Disco liso esconde o giro: ponha uma marca fora de simetria
  (veio, lasca). Julgue movimento num GIF, não só nos quadros do cartão. Para a prévia contra o vanilla, o modelo
  vanilla tem várias texturas: junte numa folha só e refaça o uv antes de pôr na `Scene`.
- **Superfície de couro (`assembly_bench`):** couro claro com grão picado leu como cortiça, e costura clara e densa
  como jogo americano. Funcionou: couro fundo e avermelhado, poucos tons em formas grandes (polido, vincos, mancha),
  costura miúda. O que prova que é couro é a sobra ENROLADA e amarrada na ponta, com mais altura que a manta (uma
  ripa baixa lê como madeira).
- **Uma rampa nova rouba cor das outras:** com o corte em `lab`, um couro grande puxou cavilhas, panos e o desgaste
  claro da madeira para o laranja. Antes de subir `max_colors`, reaproveite rampas (cavilha = madeira de topo) e faça
  o desgaste tender a um tom da própria rampa em vez de multiplicar o brilho.
- **Peça baixa sobre apoio (`ingot_mold`):** dois apoios finos com vão largo leem como pernas de banquinho; pilhas
  largas com vão estreito leem como calços. Recipiente visto de pé precisa de boca larga e conteúdo a 0,5 px da
  borda: a 1 px num molde pequeno, o conteúdo some a 6 blocos. Líquido × sólido se distingue pela forma (encher até a
  parede × encolher com fresta e degrau). Veio em peça de 12 × 8 texels é UM fio fino; ruído de pontos vira confete.
- **Emblema minúsculo (`kingdom_anvil`, 12 x 7 texels):** dois objetos cruzados viram um X; um só, de perfil e de
  formas largas, lê a 6 blocos. Desenhe a plaqueta inteira (campo, aro, emblema) no sprite: a faixa do `metal`
  cortava o fundo em dois tons e engolia o cabo. Com `quantize="lab"`, cinza raro cai na caixa de uma cor quente
  (marcas de martelo alaranjadas): conte os texels quentes na face lisa somando TODOS os elementos dela.
- **Arma é sempre k=2 (`short_sword`, "Gládio de forja"):** a versão em k=4 com degradê foi achada excelente sozinha,
  mas destoava do resto do mod. "3D de brinquedo" vinha de proporção curta e gorda, listras lisas, guarda em escada e pomo em bloco.
- **Lâmina curva em k=2:** em vez de caixas em escada, três camadas finas (fio, corpo recuado, crista) recortadas por
  alpha nas faces norte/sul, laterais transparentes, com o perfil numa lista de meia largura por fileira de texels.
  Marca de punção em V espelhado vira carinha: use um talho só, atravessado.
- **Meça a arma na mão** (altura do modelo exportado) contra o tamanho que a ficha pede antes de aprovar: o
  gládio, que devia ser curto, saiu com 31,5 px por falta dessa conta.
- **Estados por propriedade (O5 da ferraria):** a forja faz variantes por UMA propriedade; para dois eixos (estágio e
  trincas da peça em obra) o Java devolve um número combinado (`estágio + 4 × trincas`) e a lista de variantes segue
  essa ordem. Marca escura sobre metal escuro some: trinca precisa de um lume claro de 1 px de um lado. Fio que corre
  ao longo da peça vira risco ou sinal de menos; de través, em zigue-zague curto, lê como trinca.
- **Peça presa na ferramenta (`smith_tongs` cheia):** barra atravessando dos dois lados da mandíbula vira cruz de perfil
  (símbolo da Igreja); presa pela ponta, saindo para um lado só, lê como "segurando". Ícone que importa a 1×: barra fria
  num tom mais claro que a ferramenta, senão some.
- **Sucata genérica (`metal_scrap`):** leque simétrico de retalhos virou o símbolo "i" e a espiral, um caracol; pilha de
  lascas com borda serrilhada e uma apara espetada e curvada lê como retalho. Lasca de borda reta lê como chapa.
- **Item que usa função de outro (`workpiece` usava `short_sword.fuller`):** refazer um item quebra o build dos que
  importam dele; prefira copiar o detalhe pequeno para o próprio arquivo.
- 2026-11-29 (peças da ferraria em 3D): `surface("stone", ...)` não aceita `band=` (só os metais); caixas só em
  múltiplos de 0,5 px no k=2 (0,75 de espessura falha). Peça que o jogo deita no apoio: autore em pé (+Y) com as
  faces largas em ±Z e a pega no meio; quem deita é o renderizador. `held3d` muda a pilha padrão para 1: ponha
  `stack=64` no META do que empilha (lingote).
- **Material que se carrega (`steel_ingot`, 2026-12-07):** o `held3d` põe o 3D na mão e no chão; um lingote autorado
  como placa fina em pé ficou "feio demais, principalmente no chão, mal dá para entender". Item que só precisa do 3D
  num apoio (lingote no ninho e na bigorna): `META["icon_in"]` com todas as perspectivas menos `none`, e o 3D com
  volume de verdade (lingote de 2 px, não 1,5). O cartão do 3D não mostra o `icon_in` nem a peça deitada: julgue numa
  cena própria (apoio + o 3D deitado; chão com o ícone ao lado do vanilla). Revenido em faixas no topo inteiro leu
  como pincel; só nas rampas de uma ponta e misturado ao tom da face, lê como aço.
- **Cor de assinatura em faixa pequena (`steel_short_sword`, revenido na base):** quatro cores (palha, bronze, púrpura,
  azul) em 6 a 9 texels de ícone viraram confete; três bastam. A faixa segue a borda irregular que já existia (a da
  carepa) em vez de uma reta. Variante de arma por material: troque só a região que carrega a identidade, reaproveite
  forma e cabo do original (`short_sword` exporta `icon_pixels`, `blade_rgb`, `layer`, `hilt_boxes`).
- **Armas de ofício (2026-12-22, seis de uma vez, sem parada, a pedido do usuário):** o comum da linha mora em
  `pixel/items/_oficio.py` (rampas do gládio copiadas, placa recortada `plate`/`plate_local`, ícone em (a, b), pomo em
  roda, `display_scaled`), não importado de outro item. O que se aprendeu:
  - **Degraus das camadas alinhados viram antena de encaixe:** a lâmina de folha + corpo recuado com o MESMO perfil
    menos 1 soma os degraus nas mesmas fileiras. Dê ao corpo o perfil deslocado 2 a 4 fileiras (`BODY[j] = HALF[j-k]-1`):
    os contornos se desencontram e a lâmina afina em chanfro.
  - **Lâmina triangular curta em degraus iguais vira pagode** (adaga, katar). Ou degraus longos (4 px ou mais), ou o
    perfil da peça real: base larga que estreita rápido e ponta longa e fina.
  - **Detalhe fino como recorte da placa some** (ganchos do espadão, de 0,5 px de espessura): vira caixa própria, de
    ferro claro, encostada na lâmina; confira na silhueta que nada ficou solto (o botão do gancho flutuou na 1ª vez).
  - **Cabeça de machado:** o que faz ler "barbado" é o pescoço estreito (a cabeça só encosta no alvado num trecho) e a
    barba que desce em gancho bem abaixo dele (`x_inner` com raiz quadrada); com o pescoço do tamanho do fio, leu cutelo.
  - **Maça de aletas:** oito aletas = quatro placas que se cruzam no eixo (0, 45, 90, -45; a de 90 é a placa larga em Z,
    pintada em leste/oeste); placa girada pinta na coordenada local (`plate_local`). Cabeça pequena para a haste leu
    osso; a cabeça manda na silhueta. No ícone, um vão escuro entre as aletas separa as lâminas.
  - **Folha de lança no ícone:** em (a, b), meia largura 4 para 15 de comprimento leu colher; ficou meia largura 3 para
    17. A largura em b conta meio pixel: meça a razão largura/comprimento em pixels, não em passos.
  - **Arma maior que o formato (espadão, lança):** autore dentro de -16..32 a partir do punho e suba a escala na pose
    (`display_scaled`, mantém o punho no lugar). Meça contra a escala da animação da família (`golpes/<família>.py`,
    `ITENS`): o espadão a 1,1 ficou maior que a animação supôs; ficou 0,95.
  - **Katar:** a pose de espada envolve o eixo da lâmina com a mão e a pega da katar é atravessada; barras laterais
    curtas para o H não espetar para fora do punho.
- **Armas do vau (madeira, 2026-12-22, forma aprovada de primeira menos o machado):**
  - Madeira é caixa cheia com as seis faces pintadas, não placa: a espessura é o que separa do ferro.
  - Corda em cabo oitavado vai sem inclinação (`tilt=0`); inclinada vira xadrez.
  - Remo largo leu pá de pedreiro, estreito leu vara: o que faz o remo é o ombro que afina devagar até a haste.
  - **Arma de um gume só (machado): confira o gume parado E no golpe**, são coisas separadas. Machado usa
    `display=EDGE_DOWN` e as animações da família devolvem o giro (`giro_d`); mudar um sem o outro bate com as costas.
- **Escudo (`ford_shield`, 2026-12-22):** empunhadura `shield` da forja e `shield_preview` (mão esquerda, duas poses).
  - Peça reta e escura num lado lê como mastro com bandeira; curvada até a ponta, em trechos de 1 a 2 px, fecha a
    silhueta de escudo.
  - Remendo com dois pontos ou dois escorridos vira rosto, no ícone e no 3D: um de cada, fora do centro.
  - Peça assimétrica: veja que lado fica perto da mira na mão esquerda e ajuste só a pose erguida.
  - Ripa que monta sobre outra: a dobra da beirada é a mais de fora das duas tábuas, senão as frentes coincidem e tremem.
    O QA de item não pega faces coincidentes: confira por conta (mesmo plano, mesmo sentido, áreas que se cruzam).
  - O braço passa por lugares diferentes parado e erguido: calcule os dois antes de pôr a alça.
- **Ícone de fogo (`effect_burning`, 2026-12-22):** o usuário preferiu a versão de três camadas `flat` (fora, meio, núcleo),
  gráfica e limpa, à refeita com volume e muitas línguas. Ícone pequeno pede forma simples; "fogo muito 2d" falava do
  efeito no mundo. Sombra de um lado só não serve: dá metade marrom.
- **Ícone de skill de ar (`skill_wind_blade`, moldura `vento`): "ótimo"** (2026-12-22). Traços soltos e paralelos liam como clipe
  de papel; ficou bom encostando-os na forma principal e deixando um só se enrolar.
- **Ícones de skill do Guerreiro (moldura `ferro`): aprovados** (2026-12-22). Cada um é uma peça da armadura (elmo, greva, manopla,
  couraça); vermelho = ativa, âmbar da barra de stamina = passiva. Espiral no peito leu arroba e couraça estreita leu torre de
  xadrez; órgão reconhecível (pulmões) com recorte escuro em volta lê. Sopro de grossura igual lê como mangueira: use `fita()` de
  `_guerreiro.py` (grossura por ponto, pontas finas). Fenda laranja no chão lê como lava: fenda de golpe é escura.
- **Ícone de estado com estrelas (`effect_stunned`, 2026-12-30):** estrela pequena calculada por ângulo sai torta; desenhe a de cinco pontas à mão,
  pixel a pixel. Entre a cabeça de olhos em xis com as estrelas e só as estrelas, ficou a cabeça: quem sofre o estado aparece.
- **Conjunto do Vau (2026-12-30, seis blocos em paralelo, a pedido do usuário; falta o veredito dele):**
  - **Chapa sem espessura (`m.card`)** saía com uma face só e sumia no jogo vista de trás, sem o cartão mostrar. O motor agora
    põe as duas; quem foi instalado antes (as labaredas da `forge_hearth`) só muda num novo `install`.
  - **Folhagem em chapa:** cada folha se separa por tom chapado, pé escuro, ponta clara e um vão até a próxima do mesmo lado.
    Sombra por texel vira chuvisco. Em k=1, folha estreita vira rede.
  - **Peça que empilha com arranjos:** um conjunto fixo de elementos cruza a borda, igual em todos; só o miolo é sorteado.
  - **Luz atrás de pele** em retângulo por face lê como janela de lanterna: calor escuro e irregular, e o claro só no ponto focal.
  - **Tecido de folha:** a nervurinha é mais clara que a almofada; escura, o chão lê como calçada de pedra.
  - **Relevo em peça fina (corda):** capa com os sulcos recortados por alfa sobre um miolo escuro 0,25 px para dentro.
  - **Objeto pendurado:** nada preso pelo pescoço (a boneca pende pela mão). Uma caixa a 22,5 graus vale mais que degraus.
  - `IndexError` no `paint_texture` é a textura cheia: use `texture=128`.
  - **Flor:** pétala de ombro reto e comprimento igual lê como engrenagem: afine em 3 ou 4 passos e varie o comprimento. Miolo que
    acende com contraste forte lê como pedra lapidada: dois tons vizinhos.
- **Cajados (2026-12-31):**
  - **O item cabe no momento da história.** Os dois primeiros (lasca pendurada num gancho de ferro; esfera armilar de latão que girava) foram
    reprovados no mesmo dia, bem feitos mas requintados demais para o Ato 1. Régua: as armas do vau. Pergunte quem fez, com o
    que tinha à mão. Os que ficaram: `gnarled_staff` (galho sem trabalho nenhum) e `scorched_staff` (vara usada por aprendizes).
  - A magia aparece em uma coisa só, pequena: folha viva em galho morto, lasca crua. Personalidade vem do uso, não do enfeite.
  - Curva (gancho, anel) = trechos retos com `_cajado.limb`, que escolhe sozinho o eixo e deixa o giro em 22,5 ou 45.
  - Cristal pendurado em bloco único leu saco: precisa de ponta que afina em 3 passos e de uma lasca menor ao lado.
  - Anel graduado com traço na altura toda leu abelha: a escala fica só na fileira de baixo.
  - Cabeça larga corta na borda da tela na 1ª pessoa, e o cartão não mostra: confira com `python -m forge lab foto cajados`.
- **Refino (2026-12-31):**
  - Todo equipamento refinável precisa da versão quebrada. A instalação já a gera; se mexer no ícone à mão, rode `python -m forge.pixel broken`.
    `test_refino.py` acusa a que faltar.
  - **Nada do Véu** (cristal verde-água, lasca) em item de começo: é tema de nível muito mais alto. A lasca do `scorched_staff` virou corisco.
- **Varal (`river_laundry`, 2026-12-31):** roupa em chapa inclinada leu como papelão. Sanfona de tiras verticais a +-22,5 graus,
  cada uma um recorte do mesmo molde (`cloth_paint` em s, v), dá dobra com sombra de verdade e serve a cortina, toldo e bandeira.
  Barriga que depende do vão é desenho do cliente (`block/sag.py` + `Sag.java`), não estado de bloco; o balanço padrão gira a
  peça inteira, então o que tem de ficar firme precisa de modelo separado.
- **Armadura (`scout_vest` 2026-12-31; os seis conjuntos 2027-01-01, `_veste.py`):**
  - **Rente (parecer do usuário: "um pouquinho gordo demais"):** a roupa é a caixa do corpo com inflate 0,3 e a segunda camada é placa de 0,5 encostada, com inflate
    0,1. Os braços engordam mais que o tronco: punho, corda e ombro somam dos dois lados. Um detalhe saliente por peça.
  - **O básico é o que alguém veste todo dia** (pelego, túnica, avental); peça com três histórias já é do segundo degrau.
  - **Conjunto:** uma cor própria que volta em duas ou três peças (o azul da manta, o latão do vigia, o mostarda). Cada conjunto com a sua.
  - **Chapéu e lenço deixam o cabelo aparecer:** touca fechada de 8x8 lê como capacete gordo. Nada abaixo de y 28,5 na frente: tapa o olho.
  - Tufo de lã em fiada alinhada vira parede de pedra: só a curva de baixo de cada cacho, desencontrada, e um em cada cinco some.
  - Duas riscas cruzadas em pano leem como cruz. Mancha de tinta redonda em 2 texels também: faça escorrer.
  - Dois segmentos da mesma placa que se encostam tremem na emenda: inflates diferentes em pelo menos 0,02.
  - **Comece pelas costas:** em 3ª pessoa é o lado que se vê o tempo todo. O ponto de maior leitura (a manta enrolada) fica lá.
  - **Um ombro só** quebra a simetria do corpo melhor que qualquer enfeite no peito.
  - Marca de uso em mancha redonda no couro lê como camuflagem: riscos de 1 texel de altura, raros.
  - Rolo (octógono) = quatro caixas de 4 x 1,5 em 0, 90 e 45 graus; duas caixas quadradas cruzadas leem como engrenagem. Espiral da ponta pintada pelo
    raio, para as quatro casarem.
  - No ícone, um vão no meio da barra lê como par de calças.
  - **Uma cor por peça (parecer: "monocolor, não dá pra entender o que é o quê"):** capuz, túnica, manga e calça se separam pelo matiz e pelo claro/escuro, não
    pela costura. Teste: a foto reduzida a 60 px de altura ainda separa as quatro peças? Uma coisa grande nas costas (o livro) vale mais que quatro miudezas.
  - **Prévia de vários conjuntos sempre com o nome escrito em cada um** (parecer: "não entendi qual é qual").
- **Drusa de Corisco (2026-12-31):**
  - **Miolo aceso** com beira âmbar larga leu como tábua laranja. Vire geodo: 1 px de casca escura, âmbar torto e estreito, o claro só num veio.
  - Pedra em andares ainda lê como caixa: um ombro e um pé fora do eixo quebram o contorno. Risco pintado só nas pedras grandes.
  - Ponto de coleta pode reagir ao tempo (`rain`: efeito V2 na chuva) e nascer sozinho no mapa (`harvest.sky`), sem a Mesa.
- **Lote do rio (`hanging_fish`, `hanging_herbs`, `rope_coil`, `upturned_canoe`, `willow_rope_line_red`, 2026-12-31):**
  - **Peça da mesma família nasce do mesmo módulo** (`_rope.py`): a corda esticada, o rolo no chão e a da balsa têm a mesma torção, e por isso leem como a mesma corda.
  - **Dois lados diferentes** (carne e pele) dão vida a uma peça pendurada sem animação: quem anda em volta vê a troca.
  - Objeto maior que um bloco, em peças com `look`: escreva na ficha a ordem e o `facing` das pontas. Sem isso quem constrói monta a canoa com duas popas.
  - Textura do mesmo verde em muita folha não substitui recorte: o que lê de longe é o vão entre as coisas.
- **Peça que cobre o chão às centenas** (folha de nenúfar gigante, 2027-01-01): um bloco bonito repetido em 500 vira feltro. Arranjos com a orla igual e o miolo diferente, os raros
  (`weights`) com a marca do tempo, e o tom na família da vegetação em volta, não no verde da paleta da peça. Julgue com shader, no lugar, a 500 blocos de uma vez; o cartão mostra 7.
