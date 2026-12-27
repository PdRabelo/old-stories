# Ficha: Campeão Caído (`fallen_champion`)

> Revisão: https://claude.ai/artifact/Wm7Kojg8QhtYFXzfApKcFV (folha das animações; `python -m forge revisao fallen_champion`)
>
> **Em reforma (2026-12-05): ver docs/CAMPEAO_REFORMA.md.** Status anterior: ficha e forma aprovadas em 2026-12-04; animações, JSON e bloco 1 de Java feitos e instalados em 2026-12-04,
> aguardando compilar e testar. Blocos 2 e 3 escritos em 2026-12-04.
> Nome provisório: o campeão e a casa ainda não têm nome (ATO_1 §9). As falas usam `<Casa>` como marcador.

## Conceito
- **Uma frase:** o campeão de torneio que chegou tarde demais, ainda lutando com a técnica de antes, enquanto a
  sombra do herói que a Igreja inventou se levanta atrás dele e luta por ele.
- **Papel:** boss, o fechamento do Ato 1, depois do Vigia do Sepulcro. **Nível:** 20 (era 15; decisão do usuário, 2026-12-27).
- **Impressão no jogador:** respeito na fase 1 (um duelo justo contra alguém melhor que você), inquietação na fase 2
  (a técnica continua, mas alguma coisa usa o corpo dele), tristeza e urgência na fase 3.
- **Onde vive:** só no Eco do campeão (instância, ATO_1 §5.3): o castelo como ele lembra da noite da queda. Um por
  instância, nunca em zona de spawn.
- **Natureza (GDD §9.1):** Corrompido (primária) + Abissal (secundária). O corpo é a vítima; a entidade está dentro.
- **Lore:** ATO_1 §5. Ele estava na capital ganhando um torneio quando a filha da casa morreu de febre. Desceu à
  cripta imperial para trazê-la de volta, e quem respondeu foi a entidade: "não posso devolvê-la, posso tirar a dor".
  Possuído, matou o castelo numa noite. A Igreja fez dele uma estátua de herói. No punho da espada ainda há uma fita
  azul da filha; ele não lembra por que a usa.
- **Referências:** `C:\Users\pedro\.claude\uploads\7ac3cc0d-3e61-592b-824d-9c43bd0ad6c3\1cee57a3-image.png`
  (Samurai Encarnado, Ragnarok): só a composição de homem na frente com uma sombra armada atrás, desfiando para cima
  em névoa. Nossa proporção é outra (homem maior, sombra menor), a espada é dele e não da sombra, e o desenho é
  ocidental. Visual decidido pelo usuário: mistura das variações A (campeão de torneio) e C (duelista de capa), mais
  leve que a A.

## Forma

> **Estilo revisto em 2026-12-04 (pedido do usuário):** a primeira forma (rosto em meio pixel, 48 px de autoria) ficou
> detalhada demais e não parecia Minecraft. Agora o corpo é o do **jogador** (cabeça 8x8x8, tronco 8x12x4, braços e
> pernas 4x12x4, 32 px), pintado em pixel de 1 px como uma skin, com o **rosto pintado** na cabeça. O detalhe a mais que
> um NPC vem só de peças simples por cima (peitoral, ombreira, manopla, braçal, joelheiras, cinto, capa, espada,
> bainha). Braços e pernas em dois trechos para animar. A sombra é um humanoide grande no mesmo estilo em bloco, com
> manto e farrapos. ~85 cubos, ~30 ossos.
>
> **Revisão 2 (2026-12-04, pedido do usuário):** a sombra ganha mais detalhe que ele (meio pixel, sem destoar):
> peitoral gravado, gola, lâminas da cintura, escarcelas, ombreiras em três lâminas, elmo de boca de sapo com viseira
> gravada, crista e penacho, cotoveleiras com aba, manoplas, e **a espada da estátua** (montante pálido, ponta para
> baixo) na mão direita; a mão esquerda fica aberta. O Eco da Sombra corta com essa espada (some a lâmina de fumaça).
> O **rosto dele muda por fase** (uma textura por fase, `_p2` e `_p3`): já na fase 1 a pele é acinzentada, com olheira
> e uma veia escura no lado esquerdo; na 2 as veias tomam o lado esquerdo e o olho esquerdo acende (Ferida, brilho);
> na 3 o lado esquerdo racha em abismo, os dois olhos acendem e escorrem lágrimas negras. ~150 cubos no total. O que vem abaixo vale como intenção; onde fala de meio pixel, rosto
> esculpido ou contagem de cubos, vale este parágrafo.

### O campeão
- **Plano de corpo e tamanho:** bípede humano, ~2,0 blocos de altura, ombros ~0,8 bloco. Nas três fases ele
  mantém o tamanho humano.
- **Silhueta:** homem esguio de capa longa rasgada, uma ombreira só (a esquerda, do lado da guarda) e a espada
  longa sempre visível, apontada para baixo em repouso. De longe, o que se reconhece é a capa e a espada.
- **Proporções:** humano realista, um pouco alongado (cabeça ~1/7,5 da altura), cintura fina e pernas longas de
  duelista. Postura ereta e leve na fase 1; na fase 3, ombro direito caído e cabeça baixa.
- **Roupa (A + C, leve):** gibão acolchoado escuro com costuras, peitoral de placa curto (só o peito, não a barriga),
  ombreira e manopla na esquerda, braço direito livre com braçal de couro, grevas finas, botas de cano alto. Por cima,
  o tabardo vinho desbotado da casa (brasão rasgado) vira a **capa**: presa no ombro esquerdo, comprida até a
  panturrilha, a borda em farrapos.
- **Ponto focal:** o rosto na fase 1: magro, sem elmo, olhos fundos, barba por fazer, cabelo escuro preso. É gente.
  Da fase 2 em diante o foco passa a ser a fresta do elmo da sombra (ver abaixo), e o rosto dele fica mais escuro
  (olhos com um ponto violeta pequeno no fundo, como no wendigo: ponto aceso, não olho todo aceso).
- **Onde vai o detalhe:** (1) cabeça e rosto, (2) a espada com a fita azul no punho (cards de fita que balançam),
  (3) a capa em farrapos (cards com alpha e física `dangle`).
- **A espada:** longa de mão e meia, guarda reta simples, lâmina de 1,1 bloco, gasta. Em k=2 (regra das armas).
- **Orçamento:** ~200 cubos, ~45 ossos, k=2.

### A sombra
- **Tamanho:** ~3,5 blocos do quadril aos ombros (a referência exagera; a nossa fica um terço acima dele, não o
  dobro). Não tem pernas: some em névoa na cintura, a ~1 bloco do chão.
- **Silhueta:** o **herói da estátua da catedral**, magro e alto: elmo de torneio fechado com crista (a mesma da
  estátua), ombros largos de placa, o resto é capa em farrapos subindo em fiapos de névoa. Leve e vazia, não
  blindada. A ironia: o que assombra o campeão é o mito que fizeram dele.
- **Sem espada:** a mão da sombra fica aberta. Só no instante do Eco da Sombra uma lâmina de fumaça se forma na mão
  dela e se desfaz depois do golpe.
- **Ponto focal:** a fresta do elmo, com uma brasa abissal (violeta) e um halo pequeno.
- **Render:** translúcida (alpha ~0,55), cinza-violeta frio, mais clara nas bordas. Pede uma camada nova no render
  (ver Java).
- **Fase 2:** presa aos ombros dele (ossos no mesmo modelo, `shade_*`), acompanha os gestos com atraso.
- **Fase 3:** se solta e vira uma entidade própria (`champion_shade`, voadora), com a mesma geometria.
- **Orçamento:** ~140 cubos, ~25 ossos.

## Cor
- **Rampas da casa:** primária Ferro (placas, lâmina), secundária Terra dessaturada (gibão, couro, botas), acento
  Vinho (capa e tabardo, a única cor quente dele).
- **Derivações (modo `free`):** aço frio e gasto, com riscos claros nas bordas; gibão quase preto puxado para o
  marrom; vinho desbotado e manchado, mais escuro nas dobras e quase cinza nos farrapos. Pele pálida e cansada.
- **A fita:** azul claro suave. É o único azul dele, pequena, e não brilha.
- **Sombra:** cinza-violeta (Mácula com croma bem baixo), clara nas bordas e escura no miolo; brasa violeta na fresta.
- **Brilho:** fresta da sombra (halo), olhos dele da fase 2 em diante (ponto mínimo, glowmask), cicatrizes no ar e
  a lâmina na guarda (lampejo branco, halo curto). Na fase 1 **nada nele brilha**.
- **Evitar:** armadura pesada de cavaleiro completo (o usuário achou a A pesada demais); sombra opaca ou do mesmo
  tamanho da referência; vermelho vivo na capa; olhos acesos grandes.

## Articulações
**Campeão:** `root` → `pelvis` → `spine` → `chest` → `neck` → `head` (+ `jaw` para a fala e a respiração) ·
`shoulder_l/r` → `arm_l/r` → `forearm_l/r` → `hand_l/r` (`hand_r` → `sword` → `ribbon_1..3`) · `scabbard`
(na cintura, para o Iai) · `pauldron_l` · `leg_l/r` → `shin_l/r` → `foot_l/r` · `cape_1..4` (segmentos, `dangle`)
· `cape_l`, `cape_r` (abas).

**Sombra (fase 2, no mesmo modelo):** `shade_root` (preso no `chest`) → `shade_body` → `shade_head` (`shade_visor`)
· `shade_arm_l/r` → `shade_forearm_l/r` → `shade_hand_l/r` (`shade_blade` na direita, escala 0 fora do Eco) ·
`shade_tatter_1..6`.

## Animações
| Nome | Duração | O que acontece |
|---|---|---|
| perch (à espera) | loop | de pé no centro do salão, espada cravada à frente, as duas mãos no pomo, cabeça baixa. Só a capa e a fita se mexem |
| wake (saudação) | 3,0 s | levanta a cabeça, arranca a espada do chão, ergue-a diante do rosto (lâmina vertical), reverência curta, assume a guarda |
| idle | 3 s, loop | guarda de duelista: peso na perna de trás, espada baixa à frente, respiração, a ponta da espada desenha um oito pequeno |
| strafe_l, strafe_r | 1,2 s, loop | passos laterais cruzados sem perder a guarda, olhos no alvo (marcha lateral) |
| walk | 1,2 s, loop | passo de duelista, a espada acompanha |
| run | 0,7 s, loop | corrida baixa, espada para trás, capa esticada |
| backstep | 0,5 s | salto curto para trás, braço livre de contrapeso |
| combo_thrust | 2,0 s | três golpes: diagonal descendente, revés horizontal e estocada longa com o corpo todo. Na penúltima pose a ponta recua para a cintura (aviso da estocada) |
| combo_sweep | 2,0 s | os dois primeiros iguais; a penúltima pose leva a espada acima do ombro (aviso da varrida) e o final é uma varrida baixa giratória |
| delayed_cut | 2,3 s | abaixa a espada atrás do quadril, se curva, arranca num risco; desliza parado do outro lado com a espada já estendida; o corte acende atrás dele e ele endireita |
| wind_fan | 2,3 s | agacha, salta (~2 blocos), três cortes no ar (diagonal, revés, vertical), cai de joelho e levanta |
| guard | até 2,0 s, loop curto | espada na horizontal à frente do rosto, ponta para a frente, peso nas duas pernas |
| riposte | 0,8 s | desvia para o lado e corta de volta (resposta da guarda) |
| guard_broken | 1,2 s | a espada é jogada para cima, ele recua cambaleando, braço aberto (janela) |
| pillar_leap | ~2,2 s + corrida | corre ao pilar, pé na parede, segundo passo mais alto, vira no ar e desce com a espada em ponta: cravada |
| pillar_ricochet | ~1,4 s por pilar | chega de lado ao pilar, pés na parede, agacha contra ela e dispara na horizontal: corte atrasado |
| possession (fase 1→2) | 3,0 s | trava no meio de um golpe, a cabeça cai de lado como se alguém a soltasse, os braços pendem; a sombra sobe das costas em névoa; ele endireita num tranco só, olhos acesos |
| cross_cut | 3,0 s | dois passos-relâmpago em X |
| fissure | 1,8 s | gira a espada para baixo e a crava com as duas mãos; a sombra crava a dela 0,5 s depois |
| the_void (fase 2→3) | 3,5 s | a sombra puxa para cima, ele é erguido na ponta dos pés e jogado de joelhos; a sombra se solta e sobe; ele levanta devagar, apoiado na espada |
| iai | 5,0 s | embainha a espada, abaixa o corpo, mão no punho, imóvel (só a respiração e a fita); no último tempo, um saque só, giro de 360° e ele fica de costas, espada estendida |
| tired_idle (fase 3) | 3 s, loop | o mesmo idle com o ombro direito caído e a respiração mais pesada |
| hurt | 0,5 s | recua o ombro atingido, a cabeça vira, volta à guarda |
| kneel (fim) | 4,0 s | dá dois passos sem firmeza, a espada escorrega e crava, cai de joelhos com as duas mãos no pomo (a pose do `perch`), cabeça baixa |

**Fala:** `jaw` abre e fecha nas falas dele (não há boca animada além disso).

**Eco da Sombra (fase 2):** os ataques da fase 2 são variantes `*_echo` das animações da fase 1. Os ossos do homem
fazem o mesmo; os ossos `shade_*` repetem os gestos do braço da espada **0,6 s depois**, ampliados, com a
`shade_blade` em escala 1 do começo ao fim do gesto dela. A forja gera essa parte copiando as chaves do braço com
atraso, nunca à mão.

## Ataques e habilidades
Os ticks de impacto são constantes únicas no script, usadas na animação e no JSON. Dano em múltiplos do `damage`.

### Fase 1, "O Campeão" (100% a 60%)
Luta de duelista: mantém 3 a 5 blocos e circula de lado (`strafe`). Recua com `backstep` quando o jogador ataca
duas vezes seguidas. Se o jogador para longe, fecha com `run` ou usa um golpe de distância. Nunca repete o mesmo
golpe duas vezes seguidas.

| Ataque | Preparação (s) | Impacto (s) | Recuperação (s) | Alcance / arco | Dano | Telegrafia | Efeitos |
|---|---|---|---|---|---|---|---|
| `combo_thrust` | 0–0,35 | 0,45 · 0,85 · 1,35 | até 2,0 | 3 / 110°; estocada 4,5 em linha | 0,6 · 0,6 · 1,1 | pose da ponta na cintura antes do terceiro | tinido a cada golpe, sopro curto |
| `combo_sweep` | 0–0,35 | 0,45 · 0,85 · 1,40 | até 2,0 | 3 / 110°; varrida 3,5 / 360° | 0,6 · 0,6 · 1,0 | espada acima do ombro antes do terceiro | varrida derruba um pouco (empurrão) |
| `delayed_cut` (**assinatura**) | 0–0,80 (linha aparece em 0,30 e trava em 0,60) | dash 0,80–1,00 (até 9 blocos); **corte em 1,50** em toda a linha | até 2,3 | linha de 0,8 de largura | 1,6 | linha fina no chão, aço raspando a pedra, clique da bainha; a linha acende 0,2 s antes do corte | rastro de luz pela linha, fiapos de poeira |
| `wind_fan` | 0–0,50 (agacha e salta) | crescentes em 0,75 (3), 1,05 (5), 1,35 (1 rápido) | até 2,3 | crescentes até 14 blocos; leques de 40° e 70° | 0,5 por crescente (cada um acerta uma vez) | agachamento, assobio subindo | meia-lua de vento (malha FX), rajada de ar no chão por onde passa |
| `guard` | entra em 0,2 | resposta `riposte` 0,25 s depois de aparar | até 2,0 sem ser atingido | resposta 3 / 90° | resposta 1,2 | lampejo na lâmina, nota metálica alta | aparar: faíscas e choque metálico; quebrar: estalo grave e a espada sobe |
| `pillar_leap` | corrida + 0–0,90 na parede | **queda em 1,60** | até 2,2 | anel de 4 blocos (`ground_slam`) | 1,4 + empurrão | pé batendo na pedra 2 vezes, sombra dele marcada no chão onde vai cair | chão levantando em anel (`ground_wave`), poeira |
| `pillar_ricochet` | chegada + 0–0,35 na parede | dash 0,35–0,55; **corte 0,5 s depois** do dash | até 1,4 | linha | 1,4 | linha no chão a partir do pilar, estalo de pedra no impulso | igual ao corte atrasado |

**Guarda:** golpe básico que acerta durante a guarda é aparado (sem dano) e ele responde. Ataque pesado ou skill
quebram a guarda: `guard_broken`, 1,2 s de janela com dano ×1,25 recebido. Recarga de 10 s. Na fase 1, no máximo uma
guarda a cada dois golpes.

**Pilares (flexível):** só entram no sorteio se houver um "pilar" ao alcance: coluna de blocos sólidos de pelo menos
3 de altura, a até 10 blocos dele, com espaço livre na frente. Sem pilar, `pillar_leap` vira um salto alto com a
mesma queda e `pillar_ricochet` vira um `delayed_cut` comum. Com 2+ pilares na fase 2, o ricochete passa por 2 ou 3
pilares antes do corte (0,35 s de parede em cada).

### Transição 1→2, "possession" (aos 60%)
3,0 s sem levar dano. Empurrão em volta no tranco (2,4 s). A sombra aparece, a trilha muda e as falas da seção
Falas aparecem. Ao fim, invoca os **soldados sem rosto** (ver abaixo).

### Fase 2, "A Noite" (60% a 25%)
A técnica continua; o que muda é o ritmo. Cada golpe tem uma **trava**: ele para por 0,15 a 0,25 s no meio do
gesto e completa de repente. Intervalo entre golpes ×0,75. Os golpes ficam um pouco mais pesados (dano ×1,15).

| Ataque | Preparação (s) | Impacto (s) | Recuperação (s) | Alcance / arco | Dano | Telegrafia | Efeitos |
|---|---|---|---|---|---|---|---|
| `combo_*_echo` | como na fase 1 | os da fase 1 + **sombra em +0,6** de cada um | até 2,7 | sombra: 5,5 / 140° | homem como antes; sombra 0,8 cada | **sussurro invertido que cresce** antes de cada golpe da sombra; lâmina de fumaça se formando | fumaça cortante, cicatrizes no ar |
| `cross_cut` (**assinatura da fase 2**) | 0–0,70 (as duas linhas aparecem juntas, em X) | dash 1 em 0,70–0,90, dash 2 em 1,30–1,50; **X explode em 2,20** | até 3,0 | duas linhas de 9 blocos | 1,0 por linha; o centro do X 1,6 | X no chão, dois raspados, clique da bainha | o X acende e estoura em fumaça violeta |
| `fissure` | 0–0,70 | 3 fendas em 0,80; 3 da sombra em 1,30 | até 1,8 | fendas de 12 blocos, 30° entre si, 10 blocos/s; as da sombra deslocadas 15° | 0,9 por fenda | espada erguida com as duas mãos, rangido de pedra | chão rachando em linha (`ground_wave` em linha), pó |
| `wind_fan_echo` | como antes | homem 3 · 5 · 1; sombra repete em leque mais aberto 0,6 s depois | até 2,9 | 14 blocos | 0,5 | assobio + sussurro invertido | crescentes da sombra em fumaça |
| `pillar_*` | como antes, com ricochete múltiplo | | | | ×1,15 | | |

**Cicatrizes no ar:** nos golpes `*_echo`, a lâmina de fumaça deixa 2 ou 3 riscos suspensos no caminho do corte,
que explodem 1,0 s depois (raio 1,5, dano 0,6). Brilho violeta e som de vidro rachando enquanto esperam.

**Soldados sem rosto** (uma vez, no fim da transição): 4 homens do castelo levantam do chão em volta da arena, como
se repetissem a própria morte (sobem de joelho, cambaleiam). Cada um anda até o jogador mais perto, dá **um** golpe
telegrafado (0,8 s de preparação, dano 0,7) e desaba em cinza. Se ninguém for atingido, desabam depois de 10 s.
Elmo de soldado com a viseira aberta e, dentro, pele lisa sem feição. **Mob à parte (`faceless_soldier`), forjado
na R8 (2026-12-25); ficha `faceless_soldier.md`.**

### Transição 2→3, "the_void" (aos 25%)
3,5 s sem levar dano. A sombra se solta das costas e vira o `champion_shade`. Falas. A trilha cai para a versão
quebrada.

### Fase 3, "O Vão" (25% até o fim)
São dois atacantes. **O homem** está cansado (`tired_idle`), circula menos, intervalo entre golpes ×0,9 (mais lento
que a fase 2, porque agora a sombra também ataca), mantém os combos, o `delayed_cut` e os pilares, sem travas.
**A sombra** voa pela arena (`flight.combat`, já existe), sem levar dano, e ataca sozinha:

| Ataque da sombra | Preparação (s) | Impacto (s) | Recuperação (s) | Alcance | Dano | Telegrafia | Efeitos |
|---|---|---|---|---|---|---|---|
| `shade_cleave` | 0–0,90 | 1,00 | até 1,8 | 5,5 / 150° | 1,0 | sussurro invertido, lâmina de fumaça se formando, mergulho de cima | fumaça cortante |
| `memory_bite` | 0–0,80 | 0,90 | até 1,5 | 3 | 0,4 + **Esquecimento** 5 s | a mão abre e a fresta do elmo acende | ícones de skill da hotbar somem 5 s (efeito novo; retornos decrescentes, não reaplica em 15 s) |

A sombra ataca no máximo a cada 4 s e **nunca junto com o homem**: um avisa e bate, e só então o outro arma. São
dois ritmos alternados, não dois ao mesmo tempo.

**Iai do Vão (assinatura da fase 3)**, inevitável, desviável e **não cancelável**: primeiro golpe da fase 3,
depois a cada 25 s.

| Tempo | O que acontece |
|---|---|
| 0,0 | ele embainha a espada (clique). **A trilha e os sons da luta param.** A sombra volta para trás dele e abre os braços sobre a arena |
| 0,0–3,0 | a caixinha de música toca **6 notas desacelerando** da canção; um batimento grave entre elas. Ele fica imóvel; nada o interrompe (sem knockback, dano normal) |
| 0,4 | um círculo de luz fraca de **2 blocos** em volta dele: o único lugar seguro |
| **3,0** | **a sexta nota e o corte saem juntos:** acerta tudo a até 24 blocos que não esteja dentro do círculo de 2 blocos |
| 3,0–5,0 | ele fica de costas, espada estendida, imóvel: **janela de 2 s** para revidar |

Desvios: rolar na sexta nota (a esquiva já tem 6 ticks de invulnerabilidade; a nota é sempre no mesmo tempo, então
dá para aprender) ou estar colado nele. Dano 2,2. A sexta nota é o aviso que não depende de olhar.

### Fim, "kneel"
Quando a vida chegaria a zero, ele não morre: fica com 1 de vida e sem levar dano, toca `kneel`, e a sombra é
arrancada para cima com um grito (o `champion_shade` some em névoa). Fala final. O mob fica ajoelhado, sem IA, até a
quest resolver a escolha (diálogo com o item recebido antes da luta, fora desta ficha). O jogo registra um fato
(`fallen_champion_defeated`) para a quest.

Habilidades de `MobAbilities`: nenhuma das existentes; os soldados viram uma habilidade nova `summon`.

## Falas
Desenhadas no cliente, presas a quem fala, palavra por palavra (R7; antes eram um `text_display`), ~3 s cada. **Duas vozes:**
- **o campeão:** branco-osso, letra normal, sem som de voz (a fala é a respiração e o queixo);
- **a entidade:** violeta, letra que treme (caracteres com leve deslocamento), sempre com o **sussurro invertido** tocando junto.

| Momento | Quem | Fala |
|---|---|---|
| Saudação (`wake`) | campeão | "Chegaste tarde." · (pausa) · "Chegamos todos tarde. Em guarda." |
| Primeira guarda aparada | campeão | "A mão cai antes do golpe. Corrige." |
| Primeiro dano grande nele | campeão | "Bom. Ela teria gostado de ver isto." · (ele franze, não sabe quem é "ela") |
| `possession`, 0,5 s | campeão | "Não... agora não. Ainda não terminei—" |
| `possession`, 1,8 s | entidade | "Terminaste há muito, campeão. Eu só seguro a dor longe de ti." |
| `possession`, fim | entidade | "Ele não lembra por que luta. Eu lembro por ele." |
| Soldados levantam | entidade | "Olha, campeão. Eles também voltaram." |
| Soldados levantam, +2 s | campeão | "...perdoem-me." |
| `the_void`, início | entidade | "Tu também tens um vão, tocado. Que gosto terá?" |
| primeira música do Iai | campeão | "Essa canção... quem cantava essa canção?" |
| logo depois | entidade | "Ninguém. Nunca houve canção." |
| Iai seguintes (alterna) | campeão | "Um corte. Só mais um." / "Mais um e paro." |
| `kneel` | campeão | "...ela tinha uma fita azul." |
| `kneel`, +1,5 s | entidade | (grito, sem palavras: uma linha de caracteres ilegíveis que se desfaz) |

A fala da fita amarra com o card da espada e com o fragmento da quest de "devolver a memória". Versão em inglês
escrita junto no lang.

## Som (prioridade da luta)
Sons sintetizados na forja de efeitos (`art/forge/sound`), salvo os indicados como vanilla.

> Desde 2026-12-25 a trilha é tocada por instrumentos gravados; o que vale está em `docs/CAMPEAO_REFORMA.md` (R6, a trilha). A canção é a mesma.

**A trilha, uma canção de ninar original** (8 compassos, caixinha de música, tonalidade menor, melodia simples que
uma criança cantaria). É o tema da luta e o mesmo material nas três fases:
- **fase 1:** caixinha quase limpa, baixa, com o ar do salão vazio (reverb longo). Mal se ouve;
- **fase 2:** a mola gasta: desafinada (±20 cents oscilando), mais lenta, com um zumbido grave de corda por baixo;
- **fase 3:** faltam notas (silêncio onde deviam estar, cada volta faltam outras), o tom afunda devagar ao longo da
  volta; batimento cardíaco grave;
- **Iai:** só as 6 notas da frase final, cada vez mais espaçadas, a sexta é o corte;
- **kneel:** a caixinha completa a frase uma única vez, limpa, e para.

**Lâmina e corpo:**
| Som | Onde |
|---|---|
| tinido de lâmina, curto | cada golpe dos combos (3 variações de tom) |
| aço raspando a pedra | preparação do `delayed_cut`, `cross_cut` e ricochete (cresce até o dash) |
| clique da bainha | antes dos passos-relâmpago e no começo do Iai |
| rasgo de ar seco | o corte atrasado acendendo na linha |
| assobio subindo | preparação do `wind_fan` |
| sopro em meia-lua | cada crescente (o mais rápido é mais agudo) |
| nota metálica alta | entrada da guarda |
| choque metálico + faíscas | aparar (vanilla `anvil` agudo misturado) |
| estalo grave | guarda quebrada |
| pé na pedra, duas batidas | subida no pilar |
| impacto pesado + pedra rolando | queda do `pillar_leap` |
| armadura rangendo | passos (baixo, com `trigger="steps"`) |
| respiração pesada | `tired_idle` e entre golpes na fase 3 |

**A sombra e a entidade:**
| Som | Onde |
|---|---|
| **sussurro invertido que cresce** | 0,5 s antes de cada golpe da sombra e com cada fala da entidade: a telegrafia de ouvido |
| sussurros em camadas | `possession` e `the_void` |
| vidro rachando, baixo | cicatrizes no ar esperando para explodir |
| rangido de pedra, longo | `fissure` |
| grito sem voz (ar rasgando) | sombra arrancada no `kneel` |
| silêncio | início do Iai: tudo para |

## Atributos e drops
- Vida 5000, dano 42 (fase 2 ×1,1; fase 3 ×1,35), defesa 20, resistência mágica 30, evasão 0,05, `follow_range` 40, XP 2300, moedas 80–140.
  Números de 2026-12-27, nível 20 e escala nova (BALANCO_COMBATE, seções 9 e 10); moram em `art/forge/lab/balanco/numeros.json`, com o porquê.
- Velocidade: andar ~ o jogador andando; `run` ~ o jogador correndo; passos-relâmpago 9 blocos em 0,2 s.
- Hitbox 0,8 × 2,0. Não leva knockback. `render_scale` 0,5 (k=2).
- Sombra (`champion_shade`): sem vida própria (não leva dano), some no `kneel` ou se o campeão sumir.
- Drops: nenhum por ora. A recompensa vem da escolha da quest (candidata: a espada dele, que muda conforme a escolha).

## Spawn
Nenhuma zona. Ele nasce no salão do Eco (instância, ainda não existe), dormindo no `perch`, e acorda a 10 blocos ou
ao levar dano. A arena ideal tem uns 24 × 24 blocos, pé-direito de 8 ou mais e de 0 a 6 pilares. Para testar:
`/oldstories spawn oldstories:fallen_champion` num salão com 2 pilares.

## Java novo (o usuário compila e testa)
1. **IA de duelista no chão** (`DuelistCombatGoal`): distância preferida, passo lateral com marchas `strafe_*`,
   `backstep` quando apanha em sequência, escolha de golpe por distância sem repetir.
2. **Passo-relâmpago com corte atrasado:** campo `dash` no ataque (destino travado, tempo, distância máxima) e
   `line_hits` (dano ao longo do caminho num tick posterior, com largura). Serve a `delayed_cut`, `cross_cut`,
   `pillar_ricochet` e às fendas.
3. **Crescentes de vento:** campo `projectiles` no ataque (tick, quantidade, leque, velocidade, alcance, dano, FX
   de malha), cada um acertando uma vez por alvo.
4. **Guarda e resposta:** estado de guarda no mob (apara básico, quebra com pesado ou skill, animação de resposta).
5. **Pilares:** achar coluna sólida ao alcance, correr até ela, pé na parede e salto/ricochete; recuo para a versão
   sem pilar.
6. **Várias fases:** hoje `model.phases` é uma fase só; vira uma lista (limiar, transição, golpes que entram e
   saem, multiplicadores). A animação `phase2` vira `phase_<n>`.
7. **Sombra translúcida:** camada de render para os ossos `shade_*` com alpha, e textura própria.
8. **Cicatrizes no ar:** golpes que deixam pontos de dano atrasado no caminho da lâmina.
9. **Habilidade `summon`:** invoca N mobs em volta, com animação de entrada e tempo de vida.
10. **Separar a sombra (fase 3):** a transição cria o `champion_shade` (voador, sem dano), preso ao campeão e
    alternando a vez de atacar com ele.
11. **Efeito Esquecimento:** esconde os ícones de skill da hotbar por N segundos (mais o shader de tela leve).
12. **Iai:** golpe de área com raio seguro interno (`safe_radius`), sem knockback na preparação, e "silêncio"
    (para a trilha e os sons do mob).
13. **Trilha do boss:** cliente toca um laço por fase enquanto o jogador está na luta, com troca suave, e as frases
    curtas do Iai e do fim.
14. **Falas flutuantes:** `lines` no JSON do mob (gatilho, atraso, voz, chave de lang), desenhadas com
    `text_display`, com estilo por voz.
15. **Fim ajoelhado:** `model.defeat` (fica com 1 de vida, animação, para a IA, grava o fato para a quest).

Ordem sugerida: 1, 2, 6, 7 (a fase 1 e a 2 jogáveis), depois 3, 4, 5, depois 8 a 15. É Java demais para uma tacada;
vou escrever em blocos com pausa para você compilar, conforme você preferir.

## Bestiário
O campeão da casa caída, que ganhou um torneio na capital na noite em que deveria estar em casa. A Igreja diz que ele
morreu lutando contra uma horda. No Eco da noite da queda ele ainda saúda quem chega, ainda luta como campeão, e
alguma coisa alta e vazia luta com ele.

## O que mudou ao construir (2026-12-04)
- 34 animações (fase 1, 2 e 3, controlador de fase `phase1`, `phase_break2`, `phase2`, `phase_break3`, `phase3`).
- Marchas: `walk` 1,37 bloco/ciclo em 0,9 s, `run` 2,39 em 0,55 s; passeio 2,2 b/s, perseguição 5,6 b/s.
- A sombra fica presa à raiz (não ao peito, que a tombava); o Eco copia só o que o golpe muda em relação à guarda.
- Fase 3: a sombra some do modelo (fica para a `champion_shade` do bloco 3).
- **Bloco 1 de Java (escrito, sem compilar):** `model.boss` (`mob/BossKit.java`): sombra translúcida, IA de duelista
  (`DuelistCombatGoal` + `DuelMoveControl`), fases em lista com `idle_anim`, `damage_mul` e `restore_attacks`, e golpes
  com passo-relâmpago, corte em linha, marca da linha no chão e sons marcados (`BossMoveRunner`).
- **Sem Java ainda (o JSON já traz, e o jogo ignora):** meias-luas do leque, fendas, guarda e resposta (o `riposte`
  saiu da lista de golpes até lá), pilares (os dois golpes de pilar viram salto e corte atrasado comuns), cicatrizes,
  soldados, sombra solta, Esquecimento, raio seguro e silêncio do Iai, falas, trilha e o fim ajoelhado (por ora ele
  morre). Os sons da caixinha e do sussurro são do vanilla, provisórios.

## Bloco 2 de Java (2026-12-04, escrito, sem compilar)
- **Meias-luas do leque** e **fendas** (`boss.moves.*.projectiles` / `fissures`, `entity/BossHazards.java`): ondas que
  viajam do mob, acertam cada jogador uma vez e param em parede; a fenda corre pelo chão subindo e descendo degraus.
  Na fase 2 a sombra solta o segundo leque, mais aberto, em fumaça violeta.
- **Cicatrizes no ar** nos combos com eco: 2 riscos no primeiro golpe da sombra e 3 no último, que explodem 1 s depois.
- **Guarda e resposta** (`boss.guard`): entre golpes, perto, ele às vezes entra na guarda (recarga 10 s, até 2 s).
  Golpe comum pela frente é aparado e ele responde em 0,25 s; skill ou **crítico (golpe pulando)** quebram a guarda:
  1,2 s parado levando ×1,25. (O jogo não tem "ataque pesado"; ficou o crítico.)
- **Pilares** (`entity/PillarFinder.java`, `goal/PillarRoutine.java`): acha colunas finas de 3+ blocos; no salto,
  corre até o pilar, sobe com um pulo (`pillar_hop`), às vezes pula para 1 ou 2 outros pilares, e mergulha em arco
  até o alvo (o chão levanta no pouso). No ricochete, encosta no pilar do lado do alvo e dispara o corte atrasado.
  Sem pilar, o salto sai do chão e o ricochete vira corte atrasado comum. O ricochete em vários pilares ficou para
  depois (só o salto pula entre pilares).

## Bloco 3 de Java (2026-12-04, escrito, sem compilar)
- **Sons sintetizados** (`art/forge/mobs/fallen_champion_sounds.py`, receitas `music_box`, `whisper_rev`, `heartbeat`):
  a canção de ninar original em caixinha de música em três laços (fase 1 limpa; fase 2 desafinada, lenta, corda
  grave; fase 3 com notas faltando, tom afundando e coração), as 6 notas do Iai, a frase final, o sussurro invertido
  e os sussurros em camadas. O `SoundSpec` passou a aceitar ids não registrados (`oldstories:fx.*`).
- **Trilha** (`client/BossMusic.java`): o laço da fase para quem está a até 40 blocos, troca suave, some no
  silêncio do Iai e toca a frase final no fim; a música do vanilla para.
- **Iai**: raio seguro de 2 blocos, silêncio, sem empurrão.
- **Falas flutuantes** (`entity/BossLines.java`, `text_display`): 16 falas em pt e en, as da entidade em violeta,
  itálico, tremendo e com o sussurro.
- **Fim ajoelhado** (`boss.defeat`): no zero ele fica com 1 de vida, ajoelha, a sombra some com os sussurros, e quem
  lutou (40 blocos) recebe o "kill" das quests. Fato: `fallen_champion_defeated`.
- **Sombra solta** (`champion_shade`, `art/forge/mobs/champion_shade.py`): voa, não leva dano, alterna a vez com o
  campeão, corte de cima com a espada da estátua e **Esquecimento** (efeito `oldstories:forgetting`: os ícones da
  barra de skills viram "?" por 5 s; não reaplica em 15 s).
- **Soldados sem rosto**: forjados na R8 (2026-12-25).
- O efeito de tela do Esquecimento entrou na R7.

## Sombra macabra (2026-12-04, pedido do usuário: "parece skill, não possessão")
- Contorno aceso removido (no jogo virava aramado). Brilho só na fresta, na fenda do elmo, no núcleo, nas rachaduras
  (poucas e finas) e no fio da espada.
- Elmo rachado com olhos no fundo da fenda, viseira de baixo arrancada (boca escura, dentes de agulha, mandíbula que
  abre e fecha), chifres torcidos; costelas e espinha no lugar das lâminas da cintura, com o núcleo pulsando (halo);
  garras longas; quatro tentáculos nas costas; postura curvada e torta, ombro esquerdo caído, tranco de cabeça.
- Capa e farrapos em faixas articuladas com onda viajante (laço no controlador de fase); tentáculos se contorcendo.
  "Ondulação dos pixels" de verdade (textura animada) o motor de mob não tem; a onda é da geometria.


## IA de combate, R3 da reforma (2026-12-10)
Detalhe em `docs/CAMPEAO_REFORMA.md` ("R3"). Para a ficha: golpe novo **`rising_cut`** (corte ascendente, 1,1 s,
impacto em 0,5 s, alcança 2,6 para cima, ergue): fora do sorteio comum, só sai contra quem pula muito ou contra alvo
mais alto; runas piscam três vezes. O comportamento ganhou `boss.ai`: curva por fase (antecipação da mira 0 / 0,5 /
0,8; armação 1,0 / 1,2 / 1,1; recarga 1,0 / 0,75 / 0,85; paciência de rodeio; emenda, finta, trava; ricochete em 0 /
2 / 1 pedras a mais; golpes 25% mais abertos na fase 3), o papel de cada golpe (que hábito do jogador pune), emendas
depois de acertar, fintas e travas por golpe e o contra-ataque de quem fica colado. Os golpes dos combos valem numa
janela e varrem o arco (diagonal da direita para a esquerda, revés ao contrário). O `cooldown_mul` das fases saiu
(virou `recovery` da curva).
