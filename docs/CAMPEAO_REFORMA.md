# Reforma do Campeão Caído (`fallen_champion`)

> Revisão e plano escritos em 2026-12-05, depois do primeiro teste no jogo (servidor de 05/12, 18:48–19:05).
> Ficha atual: `art/forge/fichas/fallen_champion.md`. Nada é cortado da ideia; quase tudo é refeito.
> Este documento é o mapa da reforma: cada etapa registra aqui o que foi feito, desvios e roteiro de teste.

## 0. Resumo

O boss não falhou por uma razão só, falhou em quatro camadas ao mesmo tempo:

1. **Ele nem carregou inteiro.** O log do servidor diz `mob oldstories:fallen_champion inválido` em toda partida.
   O carregador aceita o que conseguiu ler (`resultOrPartial`) e segue calado. O Iai foi o mais afetado.
2. **O que carregou foi feito sem as forjas.** Nenhum golpe passou pela forja de efeitos V2 (`assets/oldstories/fx/`
   não tem nenhum arquivo `champion_*`). São 70+ referências a sons do vanilla e partículas do vanilla (`sweep_attack`,
   `explosion`, `cloud`, `dust`) no lugar do visual desenhado. O Vigia do Sepulcro e as gárgulas usam a V2, por isso
   pareceram mais vivos.
3. **IA e acerto foram escritos sem medir nada.** Não há mira prevista, nada pune quem anda de lado, e o duelista não
   sabe lidar com degrau. Andar de lado vence a luta.
4. **Processo.** ~1.100 linhas de Java em 3 blocos seguidos, nenhum compilado nem testado entre um e outro, e cada
   bloco empilhou campos novos no JSON que o anterior não validava.

A reforma ataca na ordem: **instrumentar e validar** (para nunca mais testar um boss pela metade), depois **forma**,
**movimento**, **IA**, **sombra**, **golpes pela forja V2**, **som**, **falas e interface**, **soldados**, e
**arena + balanço**.

## 1. Diagnóstico: cada queixa e a causa no código

### 1.1 O que quebrou a luta (bugs, com evidência)

| Queixa | Causa | Evidência |
|---|---|---|
| "O Iai nem acontece" | O golpe `iai` tem `reach: 24` e o codec do golpe aceita no máximo 8. A leitura parcial joga fora o golpe (`hit`) e o Iai fica sem dano: ele embainha, fica 5 s parado e nada acontece. O círculo seguro (0,4 s na ficha) nunca foi desenhado. | `run-server/logs/2026-12-05-1.log.gz`: `Value 24.0 outside of range [0.0:8.0]`; `MobAttack.java:181` (`reach` 0..8); `DataDefinitions.java:62` (`resultOrPartial`) |
| Sons do despertar errados ou mudos | `wake_timed_sounds` escrito com `"sound": "id"` solto, e o codec espera objeto | mesmo log: `Not a JSON object: "minecraft:item.armor.equip_iron"` |
| Golpes da sombra nos combos com eco "não batem" | 2 dos 3 golpes da sombra (ticks 41 e 42) caem depois do fim do golpe (`length_ticks` 40): nunca acontecem | mesmo log: `o golpe no tick 42 de 'combo_sweep_echo' acontece depois do fim da animação` |
| "Não teve música nos 3 estágios" | A trilha toca no canal MUSIC, e o seu volume de música é 0 | `client/BossMusic.java:124` (`SoundSource.MUSIC`); `run/options.txt`: `soundCategory_music:0.0` |
| Trilha pobre mesmo se tocasse | Os laços têm 9,6 s, 11,5 s e 13 s: uma frase de caixinha repetindo sem parar | duração dos `champion_music_*.ogg` |
| "Não teve soldados de sombra" | O mob `faceless_soldier` nunca foi forjado | log: `mob invocado oldstories:faceless_soldier não existe` (7 vezes) |
| "Não teve o pulo nos pilares" | O `PillarFinder` só aceita coluna FINA (3 lados livres), de 3 a 9 de altura, com **2 blocos de ar em cima**. Pilar de salão vai até o teto, então nunca é achado e o golpe vira salto comum | `entity/PillarFinder.java` (`column`) |
| Ícone do Esquecimento não existe | Não há `textures/mob_effect/forgetting.png` (só `ember_call`, `muddy`, `wet`) | pasta `assets/oldstories/textures/mob_effect/` |
| Balão de fala "bugando" quando ele anda | A fala é um `text_display` (outra entidade) que o servidor teleporta a cada tick para cima do mob. O mob é interpolado no cliente e o display salta, então os dois se desencontram. A voz da entidade ainda soma tremor aleatório do servidor em cada tick | `entity/BossLines.java:125,160` |
| Sombra "some diminuindo e reaparece" na fase 3 | Foi feito assim de propósito: os ossos `shade_*` vão a escala 0 no `the_void` e o `champion_shade` nasce pronto no fim da troca, 1,5 bloco atrás | ficha §"O que mudou ao construir"; `GeoRpgMob.java:1569-1577` |

### 1.2 IA e acerto ("se eu só andar de um lado pro outro, nenhum dos dois me acerta")

- **Errar com o jogador parado ainda não tem causa provada.** *Correção (R0):* a primeira versão desta revisão dizia
  que o alcance do sorteio (2,6) passava do alcance do primeiro golpe (~2,2). A conta tinha esquecido a caixa de ataque
  do vanilla (+0,83 bloco): o primeiro golpe alcança ~2,8 com o bote, então o alcance fecha. As candidatas são o giro
  (22°/tick, só até o primeiro impacto), o arco de 40° da estocada, o bote empurrando o corpo para o lado do alvo e a
  linha de visão. A telemetria da R0 separa os erros por causa.
- **Sem mira prevista.** Cada golpe acerta onde o jogador estava no tick do impacto, com o corpo girando até 22°/tick só
  durante a preparação (`facingUntilTick`). Existe `predictPosition()` (usado pelos voadores), mas o duelista não usa.
- **Só acerta o alvo da investida** (golpes sem `aoe`) e só se `hasLineOfSight`.
- **Corte atrasado e cruz** travam o destino na posição do alvo e cortam numa faixa de **0,8 bloco** 0,5 s depois. A
  linha já está desenhada no chão: sair de lado é trivial, e nada pune quem sai.
- **Nenhuma reação ao comportamento do jogador:** não lê quem corre de lado, quem foge, quem pula. O sorteio é por peso,
  sem ramificação (combo que muda se o primeiro golpe acertou ou errou), sem finta, sem punir o kiting.
- **Progressão de fase quase invisível:** a fase 2 muda só `cooldown_mul` 0,75 e dano ×1,15, e a fase 3 fica mais
  **lenta** (0,9). Velocidade de preparação, rastreio, agressividade e o movimento são iguais nas três.
- **Degraus.** O passo-relâmpago anda em linha reta **na altura de onde saiu** (`BossMoveRunner.java:201`): num chão
  mais baixo ele flutua, num mais alto um degrau de 1 bloco conta como "parede" (sonda a 0,6) e o passo para. O passo
  lateral usa `MoveControl.strafe`, que não pula: um bloco de desnível prende o duelista.
- **Sombra inútil:** voa em órbita de 5 blocos por 3 a 5 s (`orbit_min/max_ticks` 60-100), tem recarga de 4 s, só 2
  golpes de alcance curto (3 e 2), não ataca enquanto o campeão ataca (`alternate`) e é invulnerável. Na prática
  passa a luta rodando.

### 1.3 Movimento e animação ("patinando")

- **O passo lateral é a causa principal.** É o estado em que o duelista passa mais tempo, e ele é tocado como *ação*
  (`DuelistCombatGoal.java:179`, `playAction(anim, 22)`): ação toca sempre à velocidade 1, sem olhar a velocidade real,
  então os pés não acompanham o chão. Além disso, ela é reiniciada a cada 20 ticks com o laço de 24: a cada segundo,
  um tranco.
- **Golpes com bote** (`lunges`) empurram o corpo por física enquanto os pés da animação ficam plantados: escorrega.
- **Passo-relâmpago e salto** são `setPos` interpolado: o corpo desliza em linha reta. Sem rastro ou imagem
  residual, parece teleporte desajeitado e não corte rápido.
- A animação de ataque do corte reto usa o `sweep_attack` do vanilla como "corte acendendo" na linha.

### 1.4 Visual

- **Z-fighting.** O QA de z-fight da forja (`art/forge/zfight.py:57`) só procura faces coplanares **de mesma direção**.
  O campeão é feito de placas encostadas no corpo (peitoral, cinto, bolsa, joelheiras, gravura do peito da sombra,
  costas da sombra): faces **opostas** no mesmo plano. Como a passada base do GeckoLib desenha **sem culling**, as duas
  faces brigam. A capa (carta em z=2,5) encosta na face de trás do cinto (z=2,5). As separações que o resolvedor dá
  (passos de 0,05 px de modelo, com `render_scale` 0,5) também ficam pequenas demais de longe.
- **Corrupção pouco aparente.** Ficou só na pintura do rosto (veia, olho, rachadura), em pixels de 1 px numa cabeça
  8x8. O resto do corpo (o que mais aparece) é idêntico nas três fases.
- **Sombra quadrada e bugada nos shaders.** É desenhada com `RenderType.entityTranslucent`
  (`GeoRpgMobRenderer.java:77`): cubos translúcidos sobrepostos sem ordem de profundidade, e Iris/Complementary tratam
  entidade translúcida mal. Somado aos pares coplanares, cintila e "quebra". O volume é feito de caixas grandes, contra a
  regra do meio pixel fino (lições da forja de mobs, Gárgula de Torre).

### 1.5 Efeitos e som

- **Nenhum golpe passou pela forja de efeitos V2.** Os "efeitos" são `sendParticles` de partículas vanilla no Java:
  - cicatrizes no ar estouram com `ParticleTypes.EXPLOSION` (`BossHazards.java:223`): a "explosão padrão" que você viu;
  - meia-lua de vento = `sweep_attack` + `cloud`;
  - fenda = partícula de bloco + `smoke`. A skill `tremor` já tem uma camada `ground_wave` com blocos de verdade
    subindo, e não foi usada;
  - linha do corte = `dust` + `sweep_attack`.
  O único efeito V2 da luta é o `gargoyle_slam` emprestado no pouso do salto.
- **Som:** 25 sons vanilla diferentes, usados mais de 70 vezes (`attack.sweep`, `warden.attack_impact`,
  `breeze.shoot`, `anvil`, `grindstone`, `warden.roar`, `wither.spawn`...). Sintetizados, só sussurros, coração, as 6
  notas do Iai e a trilha (que não tocou). Não há som de passo, de roupa, de lâmina cortando o ar sincronizado com cada
  golpe, nem voz da sombra.
- **Não existe ponte entre golpe de mob e efeito V2**: o JSON de ataque não tem uma linha do tempo de efeitos (só
  `land_fx` no salto e `burst_fx` na troca de fase). Sem isso, não há como usar a forja nos golpes. É a peça de Java
  mais importante da reforma.

### 1.6 Processo (por que chegou assim)

- Três blocos de Java (≈1.100 linhas) escritos e commitados no mesmo dia, nenhum compilado ou testado entre si.
- A ficha prometia FX V2 e sons sintetizados; o bloco 1 deixou o vanilla "provisório" e ninguém voltou.
- Carga parcial silenciosa: o boss foi testado sem o Iai e sem metade dos sons, e só o log dizia.
- Nenhuma ferramenta para ver a IA: arcos, alcances, por que errou.

## 2. Regras da reforma

1. **Carga estrita para mob com `boss`.** JSON inválido = o mob não nasce, e o erro aparece no chat de quem tem op
   (não só no log). A forja valida o JSON com os mesmos limites do Java **antes** de instalar.
2. **Zero vanilla no boss.** Todo som vem de `art/forge/sound`, todo efeito de `art/forge/fx` (V2). Exceção só com
   seu ok, por item.
3. **Cada golpe é uma skill.** Cada golpe passa pelo `/forge-skill`: ficha, fases e ticks, visual, som, roteiro de teste.
   O JSON do mob só referencia os efeitos.
4. **Medir antes de afinar.** Telemetria da luta (golpes tentados, acertos, motivo de cada erro) e o modo de depuração
   (arcos, alcances, estado da IA) vêm primeiro. Toda afirmação "agora acerta" vem com número.
5. **Alcance coerente por construção.** O validador recusa golpe cujo `max_range` passe do alcance real do primeiro
   impacto (reach + bote medido).
6. **Uma etapa por vez, compilada (javac) e fechada antes da próxima**, com roteiro de teste curto. Visual e animação
   são aprovados por prévia (folha de contato, GIF) antes de qualquer Java.
7. **Piso de qualidade:** forma no nível de `wendigo_a3_v3` / `sky_bell`; a luta no
   mínimo tão interessante quanto a do Vigia do Sepulcro. Desde 2026-12-26, **todo golpe** no nível dos que você aprovou aqui (mordida,
   garra, grito, varrida, mergulho, fim): é o piso novo do projeto para mobs e bosses (`.claude/skills/forge/licoes.md`).

## 3. Plano em etapas

Ordem linear. Cada etapa termina com javac limpo, commit e um roteiro de teste. As etapas visuais param para você aprovar
a prévia antes do Java.

### R0. Chão firme: validação, telemetria e depuração
- **Carga estrita** para mobs com `boss` (`DataDefinitions` ou um passo de validação próprio): inválido = recusado +
  mensagem para op ao entrar no mundo e no `/oldstories spawn`.
- **Validador na forja** (`python -m forge validate <mob>`): espelha os limites dos codecs (alcances, ticks dentro da
  duração, formato de som, ids de efeito e de som existentes, animações existentes no `.animation.json`), e recusa
  `max_range` maior que o alcance real do primeiro golpe.
- **Telemetria da luta** (servidor, no fim da luta ou por comando): por golpe, quantas vezes saiu, acertou, errou e por
  quê (fora do arco, fora do alcance, sem visão, área segura, esquiva com invulnerabilidade); tempo em cada fase; dano
  feito e recebido.
- **`/oldstories boss debug`** (cliente): desenha arco e alcance do golpe em curso, a linha travada, o ponto previsto do
  alvo e o estado da IA acima do mob (rodeando, fechando, guarda, rotina de pilar, esperando a vez).
- **Trilha:** continua no canal de música (D1); aviso único no chat se o volume de música estiver em 0.
- **Conserto do JSON atual** só para o teste da R0 valer (Iai com alcance próprio fora do `reach`, sons do despertar,
  ticks da sombra).
- **Teste:** uma luta com a telemetria ligada. Ela vira a linha de base para comparar com o fim da reforma.

### R1. Forma: campeão e sombra (forja de mobs, prévia antes do jogo)
- **Z-fight de verdade:** o `zfight.py` passa a pegar faces **opostas** encostadas (placa sobre corpo) e cartas
  coplanares a faces de caixa, em todas as poses das animações. A separação mínima vira regra em unidade de mundo,
  medida a 24 blocos. A passada base desenha **com culling** nas caixas fechadas (as cartas continuam com uma face só, a
  lição de 2026-11-27).
- **Corrupção que se vê de longe, por fase** (pintura + geometria + efeito de corpo):
  - fase 1: o campeão gasto, pele cinza; um fio de Mácula no punho da espada, a fita azul ainda limpa;
  - fase 2: a Mácula sobe pelo braço esquerdo e pelo peito em veios e cristais (ossos `corrupt_*` com escala por fase),
    a capa queima em franja violeta, a lâmina escurece a partir do punho, os olhos acendem;
  - fase 3: metade do corpo tomada, placas rachadas com luz por dentro, cristais rompendo a ombreira, a capa em
    farrapos que se desfazem em cinza;
  - **efeito de corpo V2 por fase** (como `muddy_body`/`ember_call_body`): fiapos de Mácula subindo, gotas pretas, cinza
    caindo da capa.
  Vou trazer 2 ou 3 variações em folha de contato para você escolher a direção antes de pintar tudo.
- **Sombra refeita:** silhueta nova no meio pixel fino (dedos, garras, costelas, farrapos em muitas tiras), **opaca com
  recortes** (pintura com furos e bordas desfiadas, nada translúcido) e brilho só na glowmask. O "fantasmagórico" vem do
  efeito de corpo V2 (fumaça saindo das bordas, rastro quando se move), que funciona com shader.
- **Teste:** prévia aprovada por você; no jogo, olhar com e sem shader, de perto e a 20 blocos.

### R2. Movimento e animação
- **Locomoção por direção, não por ação:** marchas direcionais (frente, trás, esquerda, direita, e corrida), escolhidas
  pela velocidade real em relação ao rosto, com a taxa da animação seguindo o chão (a mesma conta das `gaits`). O passo
  lateral deixa de ser `playAction`. Java: marchas com direção no `trackGait`/controlador.
- **Bote medido pela animação:** a forja calcula quanto os pés andam em cada golpe e emite o bote (`lunges`) com essa
  distância e duração. Sem física solta: o corpo segue a animação.
- **Passo-relâmpago que segue o chão:** amostra a altura do chão ao longo do caminho, sobe e desce até 1,5 bloco, para
  só em parede de verdade. Imagem residual e rastro pela V2 (R5).
- **Degraus no dia a dia:** o rodeio passa a andar por pontos de navegação (o pathfinder pula degrau), não por
  `strafe` cru; preso por 1 s, troca de lado ou fecha com salto.
- **Animações refeitas** com antecipação, peso e acompanhamento: golpes, guarda, resposta, backstep, corrida. **Entrada
  da sombra** de verdade (ela rasga as costas dele, escorre, se ergue; nada de escala zero) e a separação da fase 3 (a
  sombra é puxada para fora, o campeão cai de joelhos, a entidade nasce do mesmo ponto e na mesma pose).
- **Teste:** GIFs aprovados; no jogo, rodear sobre chão irregular e degraus sem patinar nem prender.

### R3. IA de combate do campeão
- **Golpe varrido:** o impacto vale numa janela (do tick a ao b) e varre o arco da lâmina, em vez de um instante.
- **Mira com previsão por fase:** botes, passos e cortes miram onde o jogador vai estar (`predictPosition`), com
  fator de antecipação 0 / 0,5 / 0,8 por fase. Rastreio até um tick de compromisso; depois, trava (legível).
- **Leitura do jogador:** distância, velocidade lateral, quem foge, quem pula, quem cura. Punição para cada hábito:
  - corre de lado → corte em linha travado à frente do movimento, meia-lua cruzando o caminho;
  - foge → fecha com passo-relâmpago ou salto;
  - fica colado → varrida 360°, backstep com contra-ataque;
  - pula muito → corte ascendente.
- **Combos com ramificação:** o segundo golpe depende do primeiro (acertou → emenda; errou → finta ou reposiciona). Na
  fase 2, fintas e a "trava" no meio do gesto.
- **Curva de dificuldade explícita** (tabela no JSON por fase): preparação, recuperação, agressividade, emendas,
  antecipação, golpes liberados. Fase 1 justa e legível, fase 2 rápida e imprevisível, fase 3 desesperada (golpes mais
  abertos, Iai).
- **Desnível:** alvo mais alto ou mais baixo que 1,5 bloco → salto, pilar ou golpe de distância; nada de ficar parado
  embaixo do jogador.
- **Pilares de verdade:** qualquer coluna ou parede próxima serve para correr na parede e saltar dela (sem precisar de
  topo livre). O corte reto do ricochete em vários pilares, como na ficha.
- **Teste:** telemetria comparada com a R0; meta inicial: andar de lado sozinho não pode passar de ~30% de esquiva na
  fase 1.

### R4. A sombra (fase 2 presa, fase 3 solta)
- **Fase 2:** o eco da sombra mira onde o jogador **está** 0,6 s depois. Quem esquiva o golpe do homem para o lado
  errado leva o da sombra: os dois juntos formam uma escolha, não duas esquivas iguais.
- **Fase 3:** IA própria com papéis. Ela **corta a rota de fuga** enquanto o homem arma, **puxa** o jogador para perto
  dele, morde a memória (Esquecimento) e faz golpes em dupla coreografados (um avisa, o outro fecha o lado). Regra de
  justiça: nunca dois golpes inevitáveis sobrepostos; todo par tem uma saída legível.
- Repertório maior: mergulho cortante, garra que puxa, grito que empurra, varrida de farrapos.
- Resposta contra a sombra (D2): golpe forte ou skill a empurra, atordoa ou deixa lenta; ela nunca morre nem some.
- **Teste:** telemetria separada (sombra tem que causar uma fração real do dano da fase 3).

### R5. Golpes pela forja de efeitos (`/forge-skill`, um por um)
- **Java primeiro, uma vez só:** linha do tempo de efeitos nos golpes de mob (`fx: [{tick, id, anchor, dir}]`, com
  âncora no mob, no alvo, na linha travada, no ponto de queda, ou num **osso**). O efeito no osso (rastro da espada,
  brilho do olho) precisa da posição do osso do GeckoLib no cliente. Os perigos do boss (meias-luas, fendas, cicatrizes)
  passam a enviar o visual V2 deles no lugar de `sendParticles`.
- **Golpes e efeitos, cada um com ficha `art/forge/fichas/skill_champion_<id>.md`:**
  - rastro da espada (fita no osso, cor por fase), faíscas e lampejo da guarda e da resposta;
  - corte atrasado: risco no chão que se abre, a linha que acende e rasga, imagem residual do passo;
  - meia-lua de vento: malha em crescente com fita e poeira levantada por onde passa (nada de explosão);
  - fenda: `ground_wave` em linha com blocos reais subindo (a camada do `tremor`), a da sombra em pedra violeta;
  - cicatrizes no ar: rachadura de vidro suspensa que pulsa e estilhaça;
  - cruz: dois cortes que deixam o X aceso no chão e explodem em fumaça violeta;
  - salto do pilar: anel de chão levantando, poeira, tremor de câmera;
  - **Iai:** o círculo seguro no chão, a arena escurecendo, silêncio, um único traço branco atravessando a tela, tremor e
    cinza caindo depois;
  - possessão, vão (separação), fim ajoelhado e a sombra arrancada;
  - golpes da sombra.
- **Teste:** cada efeito pelo `/osfx` isolado e depois na luta.

### R6. Som e trilha (`art/forge/sound`)
- **Paleta própria sem vanilla:** lâmina cortando o ar (por golpe, sincronizada com a animação), tinido, aço raspando a
  pedra, bainha, passos com armadura e roupa, respiração, impacto, pedra rachando, vento, a voz da sombra (respiração,
  rosnado, sussurro invertido, grito sem voz), vidro das cicatrizes, estalos da Mácula.
- **Sons no tempo da animação:** a forja emite os sons nos quadros-chave do golpe, como faz com os ticks de impacto.
- **Trilha de verdade:** 60 a 120 s por fase, em camadas (a caixinha de música como tema; cordas graves e percussão
  entram na fase 2; a fase 3 desmonta o tema), vinhetas nas trocas de fase, silêncio no Iai, a frase final no fim.
- **Teste:** ouvir a luta inteira sem nenhum som do Minecraft.

### R7. Falas e interface
- **Falas desenhadas no cliente**, presas ao mob como o nome flutuante (interpoladas com ele), revelando palavra por
  palavra; a voz da entidade com o tremor e a cor feitos no cliente. Sai o `text_display`.
- **Barra do chefe** com o nome da fase.
- **Ícone do Esquecimento** (`/forja-item`) e o efeito de tela leve que ficou de fora.
- **Teste:** ler todas as falas com ele andando e lutando.

### R8. Soldados sem rosto
- `/forge` do `faceless_soldier` no piso das gárgulas (D3: forjar). A invocação já existe.

### R9. Arena de teste e balanço
- **Arena de teste** no run-server: salão de ~24x24, pé-direito 8, pilares até o teto, um degrau de 1 e outro de 2
  blocos, um patamar. É o lugar fixo onde toda etapa é testada.
- **Balanço** com a telemetria: tempo de luta alvo, dano por fase, quantas mortes até aprender (ver decisão D4).
- Ficha e bestiário atualizados; lições na `.claude/skills/forge/licoes.md` e na `forge-skill/licoes.md`.

## 4. Decisões (respondidas em 2026-12-05)

- **D1. Trilha no canal de música do jogo** (MUSIC, como hoje); o usuário não sabia que estava com a música em 0. O
  pedido é uma **música maneira** de verdade (R6). Na R0 entra só um aviso único no chat quando a trilha do chefe começa
  com o volume de música em 0.
- **D2. A sombra não morre nem se dissipa.** Golpes fortes ou skills podem **afastá-la, atordoá-la ou deixá-la lenta**
  (R4). Nada de sumir e voltar.
- **D3. Soldados sem rosto: forjar** (R8, `/forge`, piso das gárgulas).
- **D4. Dificuldade:** a proposta (2 ou 3 mortes aprendendo, 4 a 6 minutos, fase 3 a mais perigosa) vale como norte,
  mas números ficam para o fim (R9). **Foco nas mecânicas primeiro.**
- **D5. Corrupção = veios e cristais da Mácula rompendo a armadura** (R1, com variações em folha de contato dentro
  dessa direção).

## 5. Tamanho

- Java novo ou refeito: validação estrita, telemetria e depuração (R0); marchas direcionais, bote medido, passo que
  segue o chão (R2); golpe varrido, previsão, leitura do jogador, curva por fase, pilares (R3); IA da sombra (R4); linha
  do tempo de efeitos e efeito em osso (R5); falas no cliente (R7). É a maior parte do trabalho.
- Forja: QA de z-fight, validador, bote medido e sons no tempo da animação (ferramentas que servem a todo mob depois).
- Arte: campeão e sombra refeitos, ~12 efeitos V2, ~30 sons, 3 trilhas, um ícone.

## Feito

### Balanço (2026-12-25; medido no laboratório, sem teste no jogo)
Vida, dano, paciência e recargas mudaram ([BALANCO_COMBATE.md](BALANCO_COMBATE.md), 7.2). O que mais pesou nas fases 1 e 2
paradas: ele planejava golpes com distância mínima de 3 blocos enquanto rodeava a 2, e ficava até 4 s sem fazer nada. A
vida de 1500 do JSON também nunca valeu: o jogo corta em 1024 sem avisar (corrigido).
(cada etapa registra aqui o que foi feito, desvios e o roteiro de teste)

### R0 (2026-12-05, javac limpo, sem teste no jogo ainda)
- **Carga estrita:** `DataDefinitions` ganhou o modo estrito e guarda os erros de cada arquivo; os mobs são estritos (JSON
  com erro = o mob não existe). `DataErrorEvents` mostra os erros de todo conteúdo em JSON a quem tem op ao entrar e
  depois de cada /reload; o `/oldstories spawn` de um mob recusado mostra o motivo. Hoje só o campeão estava inválido.
- **Codecs:** `wake_timed_sounds` (e todo `TimedSound` de mob) aceita as duas formas, aninhada e solta, a causa dos sons
  do despertar perdidos. O `reach` de um impacto vai até 32 (golpe de arena, o Iai); a forja avisa reach > 8 sem `aoe`.
- **Validador da forja:** `python -m forge check [<mob> ...]` (`art/forge/mobcheck.py`). Lê os limites dos próprios codecs
  Java (não há cópia à mão para divergir) e soma as regras do `validate()` e as do chefe: ticks depois do fim do golpe,
  golpes e animações que não existem, sons fora do sounds.json, efeitos V2 que não existem, campo desconhecido (erro de
  digitação), sons e partículas do vanilla num chefe, `max_range` além do alcance do primeiro impacto. O
  `build --install` roda o validador e não instala com erro. Rodado em todos os mobs: só o campeão tinha erro; avisos
  de alcance em `riposte` (corrigido) e `mud_boar.charge`, e um campo ignorado no `crypt_watcher`
  (`melee_patience_ticks`).
- **JSON do campeão:** os combos com eco duram 2,6 s (a sombra termina o terceiro gesto depois que ele volta à guarda);
  `riposte` com `max_range` 2,4. Reinstalado pela forja; geometria e texturas saíram idênticas.
- **Telemetria** (`entity/BossTelemetry.java`): cada golpe que saiu e o desfecho de cada impacto contra o alvo
  (acertou, fora do alcance com quanto faltou, fora do arco com quantos graus, sem visão, zona segura, esquiva, fora da
  linha, altura, sem alvo), inclusive corte em linha, ondas, fendas e cicatrizes; notas da IA (entrou na guarda, aparou,
  guarda quebrada, salto para trás, desistiu de fechar para um golpe, **nenhum pilar achado**); tempo, dano levado e
  causado por fase. A sombra grava no registro do campeão com o prefixo `sombra:`. Sai no fim da luta (ajoelhou, morreu
  ou desistiu) no chat de quem tem op e em `run-server/oldstories/boss_reports/<mob>_<data>.txt`;
  `/oldstories boss report` mostra a luta até agora.
- **Depuração** (`/oldstories boss debug`, liga e desliga): em cima de cada chefe e da sombra, o estado da IA
  ("rodeando, quer combo_thrust", "fechando para delayed_cut", "rotina de pilar", "voo: mergulhando", "esperando a
  vez"...), o golpe e o tick, o resumo da telemetria; no chão, o arco e o alcance do próximo impacto (amarelo, vermelho
  nos 3 ticks antes de bater), o raio seguro do Iai (verde) e as linhas travadas dos passos (ciano). Protocolo de rede 17.
- **Trilha:** continua no canal de música (D1); aviso único no chat se o volume de música estiver em 0.

**Roteiro de teste da R0** (num salão com 2 pilares, com a música do jogo ligada):
1. Abra o mundo como op: não deve aparecer nenhuma mensagem vermelha de "recusado". (Se aparecer, o texto diz o porquê.)
2. `/oldstories boss debug`, depois `/oldstories spawn oldstories:fallen_champion`. Confira o texto acima dele e o arco
   amarelo no chão durante os golpes.
3. Lute as três fases do jeito que você lutou da primeira vez: parado um pouco, andando de lado um pouco. Na fase 3, o
   **Iai** tem que sair (o círculo verde da depuração no chão, a trilha some, o corte na sexta nota).
4. No fim (ou com `/oldstories boss report` no meio), o relatório aparece no chat. Não precisa copiar: eu leio o arquivo
   em `run-server/oldstories/boss_reports/`. Ele é a linha de base da reforma.
5. A música de cada fase tem de tocar (ainda é a caixinha curta; a trilha de verdade vem na R6).

### R1, primeira parte (2026-12-05, prévias)
- **Z-fight na forja, para todo mob:** o resolvedor (`art/forge/zfight.py`) existia, mas só as gárgulas o chamavam; o
  campeão nunca passou por ele (25 pares em repouso, o pior a manopla no mesmo plano do antebraço). Agora o `build` roda
  o resolvedor em todo mob (repouso + instantes de cada animação), as cartas entram (a caixa do par se afasta; carta com
  carta sobra para o script), solas no chão não contam, a persistência conta dentro de uma mesma animação, e a separação
  mínima subiu para valer de longe e com shader (0,12 unidade emitida). O que sobra é FAIL no `qa.txt` e o `--install`
  recusa. A bota do campeão foi corrigida (ponta encostada no pé, meio px de fresta entre os pés).
- **Desvio:** o culling nas caixas fechadas da passada base ficou de fora. Faces encostadas de frente uma para a outra já
  ficam escondidas pela profundidade; o z-fight visível era o de faces de mesma direção, que o resolvedor trata.
- **Mácula no campeão** (`art/forge/mobs/fallen_macula.py`): cristais em osso próprio (`corrupt_*`, escala por fase no
  controlador de fase: rompem no tranco da possessão e no vão), veios pintados por cima de todo material do homem (menos
  a frente do rosto, que tem a própria possessão), a capa queimando em franja violeta e a lâmina escurecendo a partir da
  guarda. Três variantes, A "Ferida à esquerda", B "Coração rachado", C "Espinha e coroa", em
  `art/forge/out/fallen_champion/variantes/` (`python -m forge.mobs.fallen_champion_variants`).
- **Sombra nova** (`art/forge/mobs/fallen_shade.py`, kit do campeão e da `champion_shade`): opaca, o herói esvaziado
  (cascos claros da estátua partidos sobre o vazio, costelas e espinha irregulares, núcleo e cristais, braços longos de
  osso com antebraço de dois ossos, dedos de garra, elmo rachado ao meio com olhos no fundo e mandíbula de agulhas,
  chifres para trás, capa e farrapos em tiras de 1,5 px com ponta em V). Translucidez tirada dos dois JSONs. Z-fight da
  sombra: 0 pares.
- Pendências antes de instalar: escolha da variante; ajuste fino da variante escolhida (um cristal da A encosta na lâmina
  da ombreira); as pernas que se cruzam no passo lateral (refeito na R2) ainda acusam z-fight.

### R1, segunda parte (2026-12-06, instalada; Java não mudou)
- **Variante escolhida: A, "Ferida à esquerda"** (`CORRUPTION = "A"` em `fallen_champion.py`). O cristal do braço
  (`upper_l`) desceu para sair por baixo da lâmina da ombreira, que ele dividia em plano na guarda.
- **Pernas:** o z-fight que sobrava não era do passo lateral, e sim do repouso e do pouso no pilar. Coxa e cano tinham a
  mesma largura, e o joelho só gira em x, então as laterais dos dois ficavam sempre no mesmo plano. O cano ficou meio
  px mais fino que a coxa (a joelheira foi junto). O resolvedor agora diz em que animação cada par sobra
  (`par (animação)` no `qa.txt`) e ignora ossos com escala zero.
- Instalados `fallen_champion` (319 cubos, 0 pares) e `champion_shade` (0 pares). O efeito de corpo V2 por fase fica
  para a R5, junto com os golpes pela forja de efeitos.
- **Teste no jogo (forma):** `/oldstories spawn oldstories:fallen_champion` e lute até a fase 3, olhando de perto e de
  longe, com e sem shader. Nada pode piscar; os cristais rompem a ombreira esquerda no tranco da fase 2 e tomam o peito,
  a têmpora e as costas na fase 3; a sombra opaca sai na fase 3 (a animação de saída ainda é a velha, refeita na R2).

### R2, primeira parte (2026-12-07, prévias; nada instalado, Java não mudou)
- **Marchas com direção** (forja, `art/forge/core.py`): `m.gait(anim, dir="forward"|"back"|"left"|"right")`. A medida
  da passada segue o eixo da marcha (o pé apoiado escorrega contra o lado para onde o corpo vai) e cada direção tem
  a própria lista com enter/exit; o JSON leva `"dir"` nas que não são para a frente. O campeão tem cinco: `walk` e
  `run` (frente), `walk_back` (recuo em guarda, novo), `strafe_l` e `strafe_r` (passo lateral de esgrimista, os pés
  não cruzam; agora são marchas, não ações). Passada medida: frente 1,34 e 2,35, trás 1,10, lados 0,92 bloco/ciclo;
  todas sem aviso de pé arrastando. O `strafe_speed` do duelo sai da marcha de lado (0,547: a passada na taxa 1).
- **Bote medido pela animação (root motion)**: `Anim.set_root` guarda quanto a entidade anda; os pés dos golpes
  são escritos no MUNDO (`at(pose, raiz, pés)`), o `plant` subtrai a raiz e trava o giro do pé no chão (a coxa gira
  em Y; `leg_ik` ganhou a restrição de `yaw`), então o pé plantado não escorrega nem roda quando o quadril torce. O
  JSON ganha `model.root_motion` (`{animação: [[tick, frente, direita], ...]}`, blocos, cumulativo) e os combos perdem
  os `lunges`. Golpes com raiz: os 4 combos (~1 bloco nos três golpes: cada corte é um passo à frente e o pé de trás
  recolhe), `riposte` (de lado e à frente), `backstep` (1,25 bloco, sem empurrão: `backstep_push` 0), `guard_broken`
  (recua 0,5 cambaleando, um pé de cada vez) e `fissure` (passo no golpe). Escorregão medido no espaço da forja com
  os pés plantados: 1 a 3 px em 2 s; o giro do pé plantado: 2 a 5 graus (18 na varrida, onde o pé gira no passo).
- **Peso e antecipação**: o ease de cada quadro molda o trecho (preparação lenta, golpe acelerando até o impacto,
  sobra de 10 a 15% depois do contato, `over()`, e assentar), e a ação sobreposta (`LEAD`): o quadril chega à pose
  0,06 s antes da espada, o peito 0,04, o braço 0,02; o impacto do JSON continua no tempo marcado. A corrida ficou
  mais baixa e pesada (o quadril afunda no apoio, a cabeça firme).
- **Entrada da sombra** (`phase_break2`): rasga as costas dele com as garras abertas, escorre pelas costas até o
  chão como uma poça (achatada) e se ergue dela encurvada até endireitar no tranco dele. **Separação**
  (`phase_break3`): agarra por cima dos ombros e o ergue, puxa para trás com os braços ainda estendidos para ele,
  rompe no tombo (ele cai de joelhos) e volta à pose de repouso pairando atrás dele (`SHADE_SPLIT_POS`, 0,5 acima e
  0,625 atrás). Em `split` (3,35 s) ela some do modelo e a `champion_shade` nasce ali, na mesma pose (diferença
  medida: 0,01 grau); o `emerge` dela parte do repouso e se sacode (grito mudo, braços abertos), e o `perch` dela
  virou o repouso em escala 1. O JSON da fase 3 ganha `shade_spawn` (tick e deslocamento) para o Java.
- **Ferramenta de prévia**: `python -m forge.mobs.fallen_champion_r2 [animações]` grava em
  `art/forge/out/fallen_champion/r2/` um GIF por animação (perfil e 3/4, com a animação de fase por cima) e o CHÃO
  ANDANDO pela raiz ou pela passada da marcha (pé plantado parado no ladrilho = não patina), mais `escorregar.txt`.
- **Campos novos no JSON que só valem com o Java da parte 2** (por isso nada foi instalado): `gaits[].dir`,
  `model.root_motion`, `boss.duel.step_height`, `hop_anim`, `hop_ticks`, `boss.phases[].shade_spawn`.
- **Parte 2 (Java, depois dos GIFs aprovados):** marcha pela velocidade medida contra o corpo (balde por ângulo com
  folga); root motion no servidor para golpe e ação (`move` com colisão, para colado no alvo); passo-relâmpago que
  segue o chão (amostra a altura no caminho, sobe e desce até 1,5, para em parede de verdade ou beirada maior); rodeio
  por pontos de navegação encarando o alvo (`DuelMoveControl` em modo de encarar; `step_height` 1 sobe o degrau sem
  pulo; preso 1 s troca de lado, preso de novo fecha com o pulo `hop_anim`); sombra solta nascendo no `shade_spawn`.
  Nota: o passo lateral de hoje tocava a animação trocada (no vanilla, `strafe` com lado positivo anda para a
  esquerda e o duelista tocava `strafe_r`); com a marcha pela velocidade isso some.

### R2, parecer da folha de revisão (2026-12-07): 25 aprovadas, 17 a refazer
Folha: artifact `Wm7Kojg8QhtYFXzfApKcFV` (`python -m forge revisao fallen_champion`, roteiro em
`art/forge/fichas/fallen_champion.revisao.json`); parecer inteiro em `art/forge/fichas/fallen_champion.parecer.json`.
Aprovadas: strafe_l/r, idle, guard_broken, delayed_cut, hurt, wake, perch, pillar_leap, pillar_hop, phase1,
phase_break2, phase2, phase_break3, phase3, tired_idle, iai, kneel, defeated, shade perch/idle/walk; e com condição
combo_thrust, combo_sweep e riposte ("contanto que o golpe ganhe efeitos de intensidade": vai para a R5, `/forge-skill`).
O usuário não reclamou do escorregão que a régua da folha mede nos combos (12-19 px); a régua fica como aviso.

A refazer, agrupado por causa comum:
1. **Locomoção caricata:** `walk` (marchando, joelho alto demais), `run` ("looney tunes": inclinar o tronco à frente),
   `walk_back` (quase bom; ver 2).
2. **Joelho dobrando para trás** ("perna de cachorro"): `walk_back`, `wind_fan` (no salto), `pillar_ricochet` (às
   vezes). Causa provável no IK das pernas (`leg_ik`/`plant` escolhendo a solução invertida); corrigir no motor,
   com aviso no QA, não pose por pose.
3. **Pouco corpo inteiro:** `backstep`, `wind_fan`.
4. **Guarda de punhal:** `guard` não lê como guarda de espada (segura como punhal); refazer a empunhadura e a pose.
5. **Sombra sem vida** (pouco movimento dela): `combo_thrust_echo`, `fissure`, `combo_sweep_echo`, `wind_fan_echo`,
   `cross_cut`, `the_void` (e mais intensidade no momento da separação), `shade:emerge`, `shade:shade_cleave`. A
   sombra precisa de atuação própria: antecipação e golpe dela defasados dos dele, garras, capa, plumas e chifres
   com acompanhamento, cabeça que olha.
6. **`possession`:** a sombra saindo fica tosca e desigual, mudando de tamanho; trocar a escala por movimento de
   verdade (escorrer e erguer).
7. **`shade:memory_bite`:** não parece mordida (mandíbula, bote da cabeça, fechar com estalo).

### R2, as 17 refeitas (2026-12-10, prévias; nada instalado, Java não mudou)
Folha: `python -m forge revisao fallen_champion` (mesmo roteiro). Por grupo do parecer:
1. **Locomoção:** `walk` com o pé mais baixo (lift 4,2 -> 3,3; o qa ainda avisa "pé arrastando", lift medido 1,9 px
   contra 2,4, aceito: duelista em guarda arrasta o passo); `run` com o corpo caído para a frente a partir do quadril
   (o quadril estava +8, topo para TRÁS: as pernas corriam à frente do corpo); `walk_back` com passo mais baixo.
2. **Joelho invertido, no motor:** `m.human_knees` (forja) limita a canela no `leg_ik` e parte de uma dobra no sentido
   certo; `forge/joelho.py` mede a dobra contra a ponta do pé no export (qa.txt, linha `knees`; cartão vermelho na
   folha). Antes: 28 de 36 animações com quadros de perna de cachorro (inclusive aprovadas: `strafe_r` quase inteira);
   depois: 0. Por isso TODAS as animações do campeão mudam (só as pernas) e voltam marcadas "refeita" na folha.
3. **Corpo inteiro:** `backstep` (agacha enrolando sobre a perna da frente, voa arqueado com espada e braço livre
   abertos de contrapeso, pousa desabando sobre os joelhos, sobra e guarda); `wind_fan` reescrito (agachamento com a
   espada atrás e no alto, decolagem com os braços subindo, torção grande do tronco a cada corte com as pernas
   encolhidas pela altura do corpo e tesourando, arco para trás antes do vertical, pouso de joelho com a espada aberta
   para fora; antes a espada entrava 8,7 px no chão).
4. **Guarda:** duas mãos no punho (espada de mão e meia), mão direita à frente do peito, lâmina em diagonal para cima
   cruzando o corpo, ponta no alvo; ângulos por FK. O primeiro quadro de `riposte` e `guard_broken` (aprovadas) passou
   a ser essa guarda, para a transição não pular.
5. **Sombra viva:** osso `shade_neck` (sem cubos) entre o corpo e a cabeça: no Eco o controlador de fase é dono da
   cabeça, da mandíbula, da posição da raiz e dos panos; o golpe atua pela raiz (rotação), corpo, pescoço, braços e
   garras. `shade_act` nos Ecos (`combo_*_echo`, `wind_fan_echo`, `cross_cut`, `fissure`): prepara enquanto ele bate,
   bote do corpo inteiro com pescoço e garra esquerda, recuo trêmulo, olhar inquieto entre golpes. Na `fissure` ela
   tem golpe próprio de duas mãos (o eco copiado apontava a lâmina dela para trás). `the_void` + `phase_break3`:
   ela agarra os ombros, os dois se debatem num tremor crescente, é arrancada uivando (mandíbula, braços abertos) e
   convulsiona duas vezes antes do repouso exato do `split` (a `champion_shade` continua nascendo na mesma pose).
   `champion_shade`: `emerge` (tremor, punhos, grito com garras espalmadas, a cabeça desce e mira) e `shade_cleave`
   (empina e torce, garra de contrapeso, bote com a raiz e o pescoço, sobra pesada e tremor).
6. **Entrada (`possession` + `phase_break2`):** sem escala; ela sobe do chão atrás dele (toda enterrada no começo): a
   garra esquerda e as pontas dos chifres rompem o chão, ela crava e se iça encurvada olhando para cima, as garras
   pousam nos ombros dele (ele leva dois trancos) e endireita no tranco com um grito mudo. A folha agora corta o que
   está abaixo do chão (`clip_ground`), como o jogo.
7. **`memory_bite`:** bote da cabeça (empina com a boca abrindo devagar, escancara, fecha num estalo que quica, sacode
   arrancando), a garra agarra; sem a escala da mão.
Fora do parecer: `phase_break2` e `phase_break3` (aprovadas sozinhas) mudaram por serem a camada de `possession` e
`the_void`.

### Espadas novas (2026-12-10, prévias; nada instalado)
Pedido: "ele é um boss, um campeão; a espada está sem graça, a da sombra também; mais fantasy", depois "mais sombria,
estética escura com entalhes rúnicos brilhantes, as runas brilham em padrões diferentes para cada golpe (telegrafia)".
Módulo `art/forge/mobs/fallen_swords.py` (prévia `python -m forge.mobs.fallen_swords [runas apagadas]`), variantes
escolhidas por `fallen_champion.SWORD` e `fallen_shade.SHADE_SWORD` (**escolha do usuário: A no campeão, B na sombra**):
campeão A "Coroa do Torneio" / B "Flamberge"; sombra A "Montante da Catedral" / B "Tomada pela Mácula". A cruzeta
passou a abrir no eixo da largura da lâmina (antes cruzava na espessura). Pivô e pomo no mesmo lugar: as animações
aprovadas valem. **Runas:** peças próprias por cima do sulco (ossos `sword_rune_i`, `shade_sword_rune_i`), acesas
(glowmask) em repouso; cada golpe as apaga e acende num padrão (`rune_pattern` em fallen_champion.py): estocada da
guarda para a ponta, varrida alternadas, corte atrasado da ponta para a guarda, leque um par por corte, cruz do meio
para fora, fissura a ponta pulsando, resposta só as da guarda, saltos cintilando; a sombra repete com o atraso do Eco e
tem padrão próprio no talho e na mordida. Cor: brasa no campeão na fase 1, violeta nas fases 2 e 3; violeta na
sombra. **Muda a ficha:** "na fase 1 nada nele brilha" deixa de valer para as runas da espada (pedido do usuário).

### R2, segunda parte (2026-12-10, Java; compileJava limpo; instalado, sem teste no jogo ainda)
Animações aprovadas na folha ("por enquanto", 2026-12-10) e as espadas escolhidas (A no campeão, B na sombra).
- **Marcha pela direção real** (`GeoRpgMob.trackGait`, cliente): a velocidade medida contra o corpo escolhe a direção
  (frente, trás, direita, esquerda, fatias de 90° com 15° de folga) e, dentro dela, a marcha pela velocidade (enter/exit
  como antes). `gaits[].dir` no codec (`MobDefinition.Gait`), padrão "forward". Corrige o passo lateral trocado.
- **Root motion no servidor** (`model.root_motion`, dentro de `FamilyLink`, que virou o lugar dos campos soltos do
  modelo: o record `Model` está no limite de 16): toda ação com root motion (golpe, resposta, salto para trás, guarda
  quebrada, fissura) move o corpo a cada tick pela diferença da animação, girada pela direção em que ele olha, com
  `move` (colisão, degrau), e o avanço para quando as caixas encostam no alvo (folga 0,15). O salto para trás com root
  motion não leva mais o empurrão nem o pulinho.
- **Passo-relâmpago pelo chão** (`BossMoveRunner`): o caminho é amostrado a cada 0,4 bloco; em cada ponto os pés vão
  para o chão dali (sobe até 1,5, desce até 1,5), e o passo para antes de parede ou beirada mais funda. A mira só para
  em parede acima de 1,6 (degrau baixo não segura o passo).
- **Rodeio por navegação** (`DuelistCombatGoal.orbit` + `DuelMoveControl` em modo de encarar): a cada 10 ticks um ponto
  num círculo em volta do alvo, 2,5 blocos de arco adiante no lado da vez, no raio que volta para a faixa min..max; o
  caminho é seguido sem virar o corpo (frente/lado contra quem ele encara). `step_height` (1) é o atributo STEP_HEIGHT:
  sobe degrau sem pular. Preso 1 s: troca de lado; preso de novo em 3 s: pula de lado com `hop_anim` (pillar_hop).
  Modelo sem marchas de lado continua no passo lateral antigo.
- **A sombra solta nasce no `shade_spawn`** (`BossKit.Phase.shade_spawn`): no tick 69 da troca 2→3, deslocada
  (direita 0, cima 0,5, trás 0,625) e olhando para onde ele olha, na pose do último quadro dela no modelo dele.
- **Validador:** `mobcheck.first_hit_gap` soma o root motion até o primeiro golpe (o bote não é mais `lunges`).
- **Runas** (espadas novas): só animação e textura, sem Java.

**Roteiro de teste da R2** (num salão plano com um degrau de 1 bloco, um de 2 e uma parede; com `/oldstories boss
debug` ligado):
1. `/oldstories spawn oldstories:fallen_champion`, acorde-o. Ande em volta dele: ele rodeia de lado SEM virar o corpo,
   tocando o passo lateral do lado certo (esquerda ao ir para a esquerda dele), recua de costas quando você chega perto
   e anda de frente quando você se afasta. Nada de patinar.
2. Fique perto do degrau de 1 bloco: no rodeio ele sobe sem pular. Encoste-o na parede: em 1 s troca de lado; se
   prender de novo, dá o pulinho.
3. Combos, resposta e fissura: cada corte é um passo à frente de verdade (o corpo anda com os pés), parando colado em
   você, sem atravessar. Salto para trás: recua ~1,25 bloco pela animação.
4. Corte atrasado e cruz: o passo-relâmpago sobe e desce o degrau de 1 bloco e para no de 2 ou na beirada.
5. Runas: em repouso acesas (brasa na fase 1); antes de cada golpe grande elas apagam e acendem no padrão dele (a
   tabela das espadas acima). Fase 2: a sombra repete o padrão com o atraso do Eco; fase 3: runas violeta.
6. Troca 2→3: a sombra é arrancada e a `champion_shade` aparece no mesmo ponto e pose, sem pulo.
7. No fim, o relatório (`run-server/oldstories/boss_reports/`) traz as notas "rodeio preso" se ele prendeu; eu leio.

### R3 (2026-12-10, Java + forja; compileJava limpo; instalado, sem teste no jogo ainda)
A R2 ainda não foi testada no jogo; a R3 foi feita em cima dela (pedido do usuário), então o roteiro abaixo cobre as
duas.
- **Golpe varrido** (`MobAttack.Hit`: `window`, `sweep`): o impacto vale do tick até tick + `window`; a cada tick o
  alcance e o arco são medidos de novo (o corpo andou com a root motion, o jogador andou) e cada um leva uma vez. Com
  `sweep` 1/-1 a lâmina varre o arco de um lado ao outro (vale a fatia por onde passou no tick, folga de 12°). Nos
  combos: a diagonal varre da direita para a esquerda (janela 3), o revés ao contrário (3), a estocada vale numa janela
  de 2, a varrida de meia volta 3; os golpes da sombra no Eco, janela 2; a resposta da guarda, 2. A janela começa um
  tick antes do impacto marcado (a lâmina cruza o meio do arco nele). Telemetria: uma linha por impacto, com o desfecho
  mais perto de acertar da janela.
- **Mira com previsão por fase** (`GeoRpgMob.aimPoint`, `faceAim`): na armação ele gira para onde o alvo vai estar no
  primeiro impacto; o passo-relâmpago trava o destino onde o alvo vai estar quando a linha cortar; o salto pousa onde
  ele vai estar no pouso. A antecipação é a da fase (0 / 0,5 / 0,8) ou a da punição, a maior (`lead` do golpe: 0,9 no
  corte atrasado e no ricochete, 0,8 na cruz, 0,6 no leque e no salto). Teto de 30 ticks e 6 blocos. A trava de giro
  (`lock_ticks`) continua: depois dela o golpe fica onde está (legível).
- **Leitura do jogador** (`entity/PlayerRead.java`): média móvel de 3 s de cada hábito: **de lado** (velocidade
  perpendicular à linha entre os dois), **foge** (velocidade para longe, a mais de 2,5 blocos), **colado** (a menos de
  1,2), **pula** (3 pulos em 5 s = cheio) e **cura** (comendo, bebendo poção ou vida subindo 2+ de uma vez). O hábito
  dominante (acima de 0,45) pesa o sorteio: cada golpe que o pune vale `1 + 4 × punish da fase × leitura` vezes mais.
  Quem pune o quê (`boss.ai.tactics`): de lado → corte atrasado, ricochete, cruz, leque (cruza o caminho) e varridas;
  foge → corte atrasado, cruz, leque, fenda, salto; colado → varridas e o **salto para trás com contra-ataque** (a cruz
  na fase 2, o corte atrasado nas outras, logo depois do salto; recarga de 5 s); pula → **corte ascendente** (golpe
  novo, abaixo); cura → corte atrasado e salto.
- **Combos com ramificação:** golpe que acertou → chance (fase) de emendar o primeiro da lista dele que alcança, com a
  recarga em 4 ticks (`chains`: combo → corte atrasado/leque/salto; corte atrasado → combo/corte ascendente; na fase 2,
  combos do Eco → cruz/fenda, cruz → combo do Eco/corte ascendente). Golpe que errou → chance de o próximo começar como
  **finta** (o golpe é largado na armação, antes do primeiro perigo, e vira outro ao alcance, de preferência um que pune
  o hábito; não gasta a recarga do fintado), senão metade das vezes ele se **reposiciona** (troca o lado do rodeio).
  **Trava no meio do gesto** (`hitches`): no aviso do terceiro golpe dos combos (6 ticks), com a espada erguida antes da
  fenda (5) e no corte ascendente (4); a linha do tempo do golpe e a animação param juntas (`DATA_ACTION_RATE` 0).
- **Curva de dificuldade** (`boss.ai.phases`, uma linha por fase): antecipação 0 / 0,5 / 0,8; velocidade da armação
  1,0 / 1,2 / 1,1 (a animação acelera junto, pelo mesmo `DATA_ACTION_RATE`; o Iai fica no tempo da música); recarga
  1,0 / 0,75 / 0,85 (substitui o `cooldown_mul` das fases, que saiu do JSON); paciência de rodeio antes de escolher
  20-50 / 4-20 / 10-30 ticks (zero quando há hábito para punir); emenda 0,25 / 0,55 / 0,4; finta 0 / 0,35 / 0,15; trava
  0 / 0,3 / 0,1; peso da punição 0,6 / 1 / 1; ricochete com 0 / 2 / 1 pedras a mais; abertura dos golpes ×1 / ×1 / ×1,25.
- **Desnível:** alvo mais de 1,5 bloco acima ou abaixo e sem caminho andando até ele → só golpes de altura (salto do
  pilar, corte ascendente); sem nenhum liberado, ele rodeia na altura dele em vez de ficar parado embaixo.
- **Pilares de verdade** (`PillarFinder.faces`, `PillarRoutine`): qualquer face de pedra com 3+ blocos de altura onde
  ele fica de pé encostado serve (parede, coluna até o teto, pilar fino); não precisa de topo livre. Salto do pilar:
  com pilar fino de topo livre, como antes (sobe e pula de pilar em pilar); sem ele, corre até uma parede ou coluna,
  salta para a pedra (`pillar_hop`) a 2,2 blocos do chão, fica encostado nela, vira para o alvo e mergulha de lá.
  Ricochete: encosta numa face virada para o alvo; na fase 2 (e 1 vez na 3) quica de face em face antes do corte, 0,35 s
  encostado em cada, salto rasante de 6 ticks até a próxima, de preferência do outro lado do alvo.
- **Golpe novo, `rising_cut`** (forja, `fallen_champion.py`): agacha com a lâmina baixa atrás do quadril, passo e corte
  em diagonal de baixo para cima; impacto em 0,5 s, janela 3, alcance 1,8 + 2,6 para cima, ergue 0,5. Runas piscam três
  vezes (o único padrão que nenhum golpe usava). Prévia: `art/forge/out/fallen_champion/r2/rising_cut.gif`
  (`python -m forge.mobs.fallen_champion_r2 rising_cut`). **Aguarda o seu olho.**
- **Validador** (`mobcheck`): janela do impacto dentro do golpe; no `boss.ai`, golpes citados existem, hábito
  conhecido, finta dentro da armação, trava antes de algum impacto, paciência mínima ≤ máxima.
- **Depuração:** o texto acima dele mostra a leitura ("rodeando (paciência 12) | de lado 0.62"); um traço de pé no chão
  marca para onde a mira aponta. Telemetria: notas "puniu de lado com delayed_cut", "emenda: a -> b", "finta: a -> b",
  "trava em X", "errou X: reposiciona", "pilar achado / salto pela parede / ricochete em parede (+2)".
- **Desvios:** o salto pela parede usa o `pillar_hop` e o começo do `pillar_leap` (agachado, encostado na pedra); uma
  animação própria de correr na parede fica para depois, se você achar que pede. Sons e partículas dos golpes continuam
  os provisórios (R5, R6).

**Roteiro de teste da R2 + R3** (no salão com um degrau de 1 bloco, um de 2, parede e 2 colunas até o teto; com
`/oldstories boss debug` ligado; faça a R2 primeiro, os passos 1 a 7 dela acima):
1. **Fase 1, parado:** ele rodeia um pouco (paciência) e ataca; os combos acertam quem fica parado.
2. **Fase 1, só andando de lado:** o texto passa a dizer "de lado 0.5+"; ele para de esperar e escolhe corte atrasado
   ou leque; a linha no chão aparece à frente de onde você está indo (o traço de pé marca a mira). Meta: andar de lado
   sozinho não esquiva mais que ~30% (o relatório diz).
3. **Colado nele:** salto para trás e, logo depois, o corte atrasado.
4. **Pulando muito** (3 pulos em 5 s): o corte ascendente (agacha, sobe em diagonal; as runas piscam).
5. **Fugindo para longe:** ele fecha com o passo-relâmpago ou o salto.
6. **Em cima de um bloco alto** (2+ blocos, sem escada): ele não fica embaixo; salta ou dá o corte ascendente.
7. **Fase 2:** mais rápido na armação; às vezes larga um golpe no começo e faz outro (finta); às vezes a espada para no
   alto do combo antes do terceiro golpe (trava); o ricochete quica em 2 ou 3 pedras antes do corte.
8. **Fase 3:** a mira bem adiantada; golpes mais abertos.
9. No fim o relatório (`run-server/oldstories/boss_reports/`): eu comparo com a linha de base de 06/12.

### R4 (2026-12-10, Java + forja; compileJava limpo; instalado, sem teste no jogo ainda)
A sombra deixou de alternar a vez com ele: virou **parceira**. R2 e R3 ainda não foram testadas no jogo; o roteiro
abaixo vem depois dos delas.
- **Fase 2, Eco com mira própria** (`boss.moves.<combo>_echo.echo`: `hits` 4, 5, 6 repetem `from` 1, 2, 3): no
  impacto do homem a sombra trava a mira onde o jogador vai estar quando o dela cair (0,6 s, pelo passo dele, `lead` 1,
  teto de 4 blocos); o impacto dela mede o arco a partir dessa direção, não da frente dele, e o arco caiu de 140° para
  80° (`ECHO_ARC`). Quem esquiva o homem e segue para o mesmo lado leva o dela; quem para ou volta, escapa. Telegrafia:
  uma marca violeta no ponto travado (partícula provisória, V2 na R5) e os ossos da sombra presa giram para lá
  (`DATA_ECHO_YAW` → `GeoRpgMobModel.echo`, gira o `shade_root`).
- **Fase 3, IA própria** (`ShadeCombatGoal`, ligada por `boss.partner` no JSON dela):
  - **sanduíche**: fora de golpe, ela rodeia o jogador do lado oposto ao homem (o jogador fica entre os dois);
  - **corta a rota**: enquanto ele arma ou golpeia, ela fica 3,5 blocos atrás do jogador, do lado oposto a ele,
    adiantada 0,5 s pelo passo do jogador;
  - **duplas** (`partner.duos`, ele avisa e ela fecha): corte atrasado → mergulho cortante; leque → mergulho; combo de
    estocada → varrida de farrapos; combo de varrida → garra que puxa. O primeiro perigo dela cai `after` ticks
    (10 a 12) depois do último dele;
  - **pressão**: com ele livre, ela escolhe pelo hábito do jogador lido em relação a ELE: foge dele → garra que puxa;
    de lado → mergulho; colado nele → varrida por trás; cura → mordida da memória;
  - **grito**: quem chega a 1,5 bloco dela é empurrado de volta para ele;
  - **quieta no Iai** (`quiet`): ela se afasta e não ataca.
- **Regra de justiça** (`GeoRpgMob.partnerConflict`, `gap_ticks` 8): nenhum golpe começa (dele ou dela) se um perigo
  dele (impacto com janela, corte de linha, pouso) cair a menos de 0,4 s de um perigo ainda por vir do outro. A finta
  dele é segurada e a trava não arma enquanto a sombra tem perigo pela frente. Telemetria: "dupla: a + b", "dupla
  perdida (motivo)", "finta segurada: a vez da sombra".
- **Golpes novos da sombra** (forja `champion_shade.py`): `dive_cut` (sobe, a linha no chão aparece, se joga deitada
  pela linha e o corte cai no fim; o passo-relâmpago do campeão), `claw_pull` (arremessa a garra a 4 blocos e puxa o
  jogador até 2 blocos DELE: `boss.moves.claw_pull.pull` com `toward: owner`; acertou, ele emenda um combo,
  `partner.after_pull`), `shade_scream` (encolhe, abre num grito mudo, empurra em 360° para longe dela) e `rag_sweep`
  (torce e gira rente ao chão, 300° numa janela de 4 ticks).
- **D2, a sombra nunca morre** (`boss.minion.stagger`): golpe de 6+ de dano, crítico ou skill → empurrão e 1,5 s
  atordoada (`shade_reel`: larga o golpe, fica pendurada no ar com as runas apagadas), depois 4 s em que golpe forte só
  empurra; todo golpe soma lentidão (12% por golpe, até 60%, some em 3 s): voo e gesto mais lentos.
- **Telemetria**: o dano da sombra sai separado em cada fase ("causou X (sombra Y, Z%)").
- **Validador** (`mobcheck`): pares do Eco existem e o dela cai depois do dele; puxão com âncora conhecida; resposta da
  dupla existe; `after` ≥ `gap_ticks`; golpes do dono citados existem (procura quem solta a sombra).
- **Prévia**: os 5 golpes novos em `art/forge/out/champion_shade/revisao/index.html`
  (`python -m forge revisao champion_shade --anim dive_cut,claw_pull,shade_scream,rag_sweep,shade_reel`).
  **Aguardam o seu olho.**
- **Desvios**: sons e partículas dos golpes novos são os provisórios (sussurros dela e fumaça violeta); a V2 é da R5.
  A conta da regra de justiça usa a linha do tempo na velocidade 1: a armação acelerada da fase 3 (1,1) adianta o
  perigo dele e só aumenta a folga; a sombra lenta atrasa o dela (os 8 ticks cobrem o comum).

**Roteiro de teste da R4** (no mesmo salão; `/oldstories boss debug` ligado; depois dos roteiros da R2 e da R3):
1. **Fase 2, Eco:** fique parado no combo com Eco: o homem acerta e a sombra também. Esquive o primeiro golpe dele
   andando para um lado e siga andando: a marca violeta aparece à frente de onde você vai, a sombra gira para lá e o
   dela acerta. Repita esquivando e parando (ou voltando): o dela erra.
2. **Fase 3, posição:** ande em volta dele: a sombra fica do outro lado de você (o texto acima dela diz "sanduíche").
   Quando ele arma, ela vai para trás de você ("cortando a rota").
3. **Duplas:** o corte atrasado dele, e logo depois a linha dela no chão cruzando para onde você foi; o combo dele, e a
   varrida dela atrás. Nunca os dois perigos juntos: sempre dá para esquivar um, depois o outro.
4. **Fuja para longe dele:** a garra puxa você até ele, e ele emenda um combo ("emenda do puxão" no relatório).
5. **Chegue colado nela:** o grito empurra você de volta para ele.
6. **Iai:** a sombra se afasta e não ataca enquanto ele faz o Iai.
7. **Bata nela:** golpe comum = ela recua um pouco e fica lenta; golpe forte, crítico ou skill = ela é jogada para trás
   e fica pendurada, atordoada, com as runas apagadas; logo depois um segundo golpe forte só empurra. Ela nunca morre.
8. **Relatório:** "Fases" da fase 3 traz "(sombra X, Y%)": a meta é a sombra causar uma fração real do dano dela (um
   terço é o norte). Eu leio as notas de dupla perdida e de finta segurada.

### R5, parte 1: o Java dos efeitos (2026-12-10; compileJava limpo; nenhum efeito novo ainda, nada muda no jogo)
A R4 foi conferida contra a seção R4 do plano: tudo entrou (b1784d4). A R5 começa pelo "Java primeiro, uma vez só".
Nenhum JSON de mob mudou: sem os campos novos, o boss continua com as partículas provisórias.
- **Linha do tempo de efeitos nos golpes** (`boss.moves.<golpe>.fx`, `BossKit.FxCue`, tocada pelo `BossMoveRunner`):
  `{"tick": 6, "id": "champion_trail_{phase}", "anchor": "bone", "bone": "sword", "offset": [0, -42, 0]}`.
  - `anchor`: `mob` (os pés dele), `bone` (um osso do modelo, seguido quadro a quadro no cliente), `target` (os pés
    do alvo), `aim` (a mira adiantada do próximo impacto), `line` (um efeito por trecho de `spacing` blocos ao longo
    da linha do passo `dash`), `landing` (o ponto de queda travado do salto).
  - `offset`: no osso, pixels no espaço do osso; nos outros, blocos [frente, cima, direita].
  - `dir`: `facing`, `target` ou `line`. `radius`: 0 = o de projeto.
  - `follow`: o efeito acompanha quem o segura (padrão só no osso). `cancel` (padrão sim): golpe largado antes do fim
    (finta, atordoado, troca de fase) para na hora os efeitos presos dele.
  - `{phase}` no id vira 1, 2 ou 3: a cor por fase sai de três efeitos irmãos, sem Java de cor.
- **Efeito preso a osso** (`FxPlayPayload.bone`/`boneOffset`, `FxNet.playOnBone`, `client/render/BoneAnchors`): o
  renderer liga as matrizes do GeckoLib só nos ossos pedidos e guarda uma cópia por entidade (o osso é o mesmo objeto
  para todos os mobs do modelo); a posição é a da entidade no quadro mais a matriz guardada. Fora da tela, o último
  quadro desenhado; antes do primeiro, os pés.
  - Pontas medidas no modelo instalado: lâmina do campeão `sword` [0, -42, 0] (punho em [0, 0, 0]); lâmina da sombra
    `shade_sword` [0, -53, 0] (no campeão e na sombra solta).
- **Perigos com visual V2** (no lugar das partículas; sem o campo, como antes):
  - meias-luas e fendas (`Wave.fx`, `end_fx`): o visual vai preso a uma `SpellZone` que anda com a onda (o cliente
    desliza com ela; quando ela acaba, a zona some e o efeito toca a saída); `end_fx` na parede ou no fim do alcance;
  - cicatrizes (`Scar.fx`, `blast_fx`): o risco suspenso numa zona parada até o estouro; `blast_fx` com o raio do
    estouro (e sem o som de vidro vanilla);
  - corte atrasado: `line_marker.fx` (um efeito por trecho de `fx_spacing`, uma vez, quando a linha trava; a
    `particle` virou opcional e só desenha a linha que ainda segue o alvo) e `line_hits[].fx` (por trecho, um
    `fx_delay` ticks depois do outro: o rasgo corre pela linha; fila nova `BossHazards.playLater`);
  - marca do Eco: `echo.marker_fx`, uma vez no ponto travado.
- **Validador** (`mobcheck`): ids sem namespace e com `{phase}` (confere cada fase), `end_fx`/`blast_fx`/`marker_fx`,
  âncora e direção conhecidas, osso que existe no `.geo.json` instalado, passo existente para `line`, aviso de
  `landing` sem salto.
- **Limite conhecido:** a fita (`ribbon`) guarda um ponto por tick; um golpe de 3 ticks vira uma fita de 3 ou 4
  segmentos (quebrada). Para o rastro da espada ficar liso precisa de camada nova (ver abaixo).

**R5, parte 2: os efeitos, um por vez pelo `/forge-skill`** (duas paradas cada: ficha e prévia com som). Ordem
proposta, do que aparece em toda luta para o que aparece uma vez:
1. rastro da espada (campeão e sombra, cor por fase) e faíscas/lampejo da guarda e da resposta;
2. corte atrasado: risco no chão (`line_marker.fx`), o rasgo (`line_hits.fx`), imagem residual do passo;
3. meia-lua de vento (`projectiles.fx`/`end_fx`);
4. fenda (`fissures.fx`, `ground_wave` com blocos reais; a da sombra em pedra violeta);
5. cicatrizes no ar (`scars.fx`/`blast_fx`);
6. cruz (o X aceso no chão e a fumaça violeta);
7. salto do pilar (anel de chão, poeira, tremor) e o `land_fx` dos saltos;
8. Iai (círculo seguro, arena escura, silêncio, o traço branco na tela, cinza depois);
9. possessão, vão (separação), fim ajoelhado e a sombra arrancada;
10. golpes da sombra (mergulho, garra, grito, varrida, marca do Eco).

### R4, os 5 golpes da sombra refeitos (2026-12-10; prévias; nada instalado)
O usuário achou os golpes da sombra "travados" (corpo rígido, sem arrasto, pose a pose). Refeitos em
`champion_shade.py` sem mudar os tempos (o Java e o JSON da R4 continuam valendo): ação sobreposta (`LEAD`: raiz,
tronco e cabeça puxam; antebraço, mão, garras e lâmina chegam por último), pausas que continuam indo (`deeper`),
antecipação curta ao contrário antes de cada armação e sobra depois, e molas em farrapos, capa, tentáculos e penacho
reagindo à velocidade do corpo (`drag`) e no cotovelo e nas garras (`whip`). Prévia:
`python -m forge revisao champion_shade --anim dive_cut,claw_pull,shade_scream,rag_sweep,shade_reel`. Aprovados,
instala com `python -m forge build champion_shade --install` e a R4 fecha.
**Aprovados e instalados em 2026-12-10: a R4 está fechada** (falta só o teste no jogo, pelo roteiro da R4).

### R5, efeito 1: os golpes (2026-12-10; Java compileJava limpo; instalado, sem teste no jogo ainda)
Ficha `art/forge/fichas/skill_champion_strikes.md` (proposta B, "a lâmina que sangra Mácula"), módulo
`art/forge/fx/skills/champion_strikes.py`. Java novo: camada `blade` (`FxBladeLayer`: o leque entre punho e ponta do
osso, amostrado a cada quadro), `hits[].hit_fx` (o acerto só quando o dano entra, no peito, virado do mob para o
alvo) e `guard.parry_fx` (um cue como os da linha do tempo). A forja dos dois mobs escreve os cues
(`champion_strikes.apply_champion`/`apply_shade` no fim do `mob_json`). Prévia na animação de verdade:
`python -m forge.fx.v2.onmob <mob> <golpe> --phase N` (rastros e sons; partículas nos cartões).

**Roteiro de teste do efeito 1** (no salão; F3+T depois de compilar; `/osfx list` mostra os `champion_*` e `shade_*`):
1. `/osfx play oldstories:champion_blade_1 1 loop 4`: a varrida de demonstração em câmera lenta (sem osso).
2. Fase 1: cada golpe do combo deixa o leque claro do lado certo; estocada = risco reto com lampejo na ponta; com a
   vida caindo, faíscas no seu peito; de escudo, sem faísca. Resposta da guarda e corte ascendente também.
3. Bata nele na guarda: lampejo branco na lâmina e faíscas (sem as partículas vanilla de antes).
4. Fase 2: borda violeta e fiapos; no combo com Eco, o rastro escuro da sombra presa nas costas dele.
5. Fase 3: leque escuro, cinza e brasas violeta que ficam no ar; a sombra solta com rastro desfiado, os três riscos
   da garra e o acerto de fumaça violeta.
6. De perto, encostado: o leque não pode tapar a tela; `/osfx qualidade baixa`: leque e faísca continuam; com
   shaders, se tiver.

### R5, efeitos 2 a 8: perigos e Iai (2026-12-17; aprovados e instalados; compileJava limpo, sem teste no jogo ainda)
Perigos: `champion_hazards` (ficha `skill_champion_hazards.md`). Iai: `champion_iai` (ficha `skill_champion_iai.md`, com a
segunda prévia pelo parecer do usuário; atrás de um pilar continua salvando). Prévias: `forge.fx.v2.pov` (primeira
pessoa no salão) e `onmob` corrigida (a animação saía 2 ticks adiantada em relação aos efeitos).
Falta da R5: 9 (possessão, vão, fim ajoelhado e sombra arrancada) e 10 (golpes da sombra e a marca do Eco). Os sons do
vanilla que sobram (17, o `mobcheck` lista) são da R6.

**Roteiro de teste** (compilar; F3+T; `/osfx list` mostra os `champion_*`; no salão, `/oldstories spawn fallen_champion`
e `/oldstories boss debug`):
1. **Corte atrasado** (fase 1): o risco no chão nasce quando a linha trava e acende até o corte; o rasgo corre sem
   emendas. No passo, a fita e a poeira atrás dele.
2. **Meia-lua:** o crescente se lê de frente e de lado; desfaz-se na parede.
3. **Salto do pilar:** o anel de chão levanta no pouso, com tremor curto.
4. **Fenda** (fase 2): o chão sobe os 12 blocos inteiros, na velocidade em que machuca.
5. **Cicatrizes** (fase 2): pulsam cada vez mais rápido e estouram 1 s depois, no lugar onde estavam.
6. **Cruz** (fase 2): as duas linhas se leem antes de explodir juntas.
7. **Iai** (abre a fase 3, depois a cada ~25 s): contar as seis notas pelas chamas; as rachaduras correm pelo chão e param
   no anel; entrar no anel = sem dano; rolar na sexta = sem dano; atrás do pilar = sem dano. O golpe se lê em volta
   inteira? O corte soa mais forte que a carga? A pedra que levanta depois não dá dano nem empurra.
8. Matá-lo no meio do Iai: anel, rachaduras e escuro somem na hora.
9. `/osfx qualidade baixa`, `/osfx claroes reduzir`, `/osfx tremor 0`; com shaders, se tiver. Se o quadro cair no Iai,
   `/osfx debug` (o chão de 24 blocos é o decalque maior do mod).

### R5, efeito 9: os ritos (2026-12-25; Java compileJava limpo; instalado, sem teste no jogo ainda)
Ficha `art/forge/fichas/skill_champion_rites.md` (proposta B, "de baixo para cima"), módulo
`art/forge/fx/skills/champion_rites.py`, dez efeitos e nove sons próprios. Possessão, vão, fim ajoelhado (com a fita azul que
cai na última fala) e a sombra arrancada, que agora tem **animação de saída** (`torn`, 1,9 s) em vez de sumir.

**Java novo:** linhas do tempo de efeito fora de golpe (`phases[].fx`, `defeat.fx`, `minion.vanish_fx`, `minion.wake_fx`),
saída animada do lacaio (`minion.vanish_anim`/`vanish_ticks`) e `stagger.hit_fx`/`stun_fx`. O `mobcheck` confere os ticks
e os ids.

**Ferramentas novas:**
- `python -m forge.fx.v2.cena <mob> <golpe|fase2|fase3|fim|sumir|atordoar|acordar> <skill>`: a cena em perspectiva, com o mob
  animado, o efeito, o salão e o som, em mp4 e folha de quadros.
- `art/forge/pendente.py`: enquanto a reforma dos sons espera parecer, a exportação do campeão e da sombra mantém os sons já
  instalados (id, volume e tick) e anota em `out/<mob>/pendente.json` o que falta. Quando os sons entrarem no jogo, o
  enxerto se desliga sozinho.

**Desvio do plano:** as partículas `minecraft:` das trocas de fase e do fim saíram já aqui (eram da R6).

**Roteiro de teste** (compilar, F3+T, `/osfx list` mostra `champion_possess_*`, `champion_void_*`, `champion_kneel_*`,
`champion_torn_*`; no salão, `/oldstories spawn fallen_champion`):
1. `/osfx play oldstories:champion_void_rip` e `/osfx play oldstories:champion_possess_snap`: a fenda e a coroa isoladas.
2. **Possessão** (60% de vida): o buraco abre atrás dele antes do barulho; o chão levanta três vezes; a coroa chega até
   onde o empurrão pega (4 blocos).
3. **Vão** (25%): a íris fecha, a fenda abre em pé, o vidro estoura. Dá para ver que são dois agora? O branco do Iai logo
   depois ainda impressiona?
4. **Fim:** espada, joelhos, cinza, a fita azul pousa ao lado dele. A sombra leva três trancos e sobe esticada.
5. Matá-lo no meio da fase 2 e no meio da 3 (`/kill` não vale: use dano): nada de efeito preso no ar.
6. `/osfx qualidade baixa` e `/osfx claroes reduzir`: a coroa, a fenda e os fios continuam.

### R5, efeito 10: os golpes da sombra e a marca do Eco (2026-12-25; Java não mudou; instalado, sem teste no jogo ainda)
Ficha `art/forge/fichas/skill_shade_blows.md` (proposta B, "a sombra chega antes dela"), módulo
`art/forge/fx/skills/shade_blows.py`, dezoito efeitos e treze sons próprios. Todo golpe dela começa por uma sombra no chão,
no alcance e no arco **de verdade** do acerto, com uma linha clara fina onde ele acaba: línguas (talho), boca (mordida), dedos
(garra), sol negro (grito), farrapos em 300° com a saída nas costas (varrida). O aviso gira com ela enquanto ela mira e some
se o golpe for cancelado. O exportador confere tick, alcance e arco contra o JSON: se o golpe mudar, a forja reclama.

- **Marca do Eco:** sai o `minecraft:dust`; entra um talho deitado no chão com lâminas que fecham em 12 ticks e quatro
  pontas negras que crescem em volta, para quem está em cima da marca também ver.
- **Atordoada:** vidro racha para longe de quem bateu, e os fios de marionete aparecem frouxos até ela voltar.
- **Desperta:** ela se desdobra do pano na separação da fase 3.

Com isto a **R5 está fechada** e não sobra partícula `minecraft:` no JSON do campeão nem no da sombra.

**Roteiro de teste** (F3+T; `/osfx list` mostra `shade_*`):
1. `/osfx play oldstories:shade_scream_draw`, `shade_rags_lash`, `shade_echo_mark`: isolados, em primeira pessoa.
2. **Fase 2:** levar um Eco de propósito: as pontas negras aparecem nos cantos da vista? Dá tempo de sair (0,6 s)?
3. **Fase 3:** cada golpe dela pela mancha no chão, sem olhar para cima. Ficar um passo fora da linha clara = sem dano.
4. **Varrida:** o vão nas costas dela salva? **Garra:** os dedos vêm até o seu peito e o puxão vai para o lado dela?
5. Bater nela até atordoar: vidro, fios frouxos por 1,5 s, fios retos, ela volta.
6. Empurrá-la no meio de um aviso: a mancha some junto.
7. `/osfx qualidade baixa`: manchas, linhas e a marca continuam.

### R6, o que cabe a esta sessão (2026-12-25)
A R6 foi dividida. **Voz, corpo, armadura e lâmina** do campeão e da sombra são da sessão de reforma dos sons
(`docs/PROMPT_SONS.md`), prontos e à espera do parecer do usuário. **Matéria dos efeitos** (pedra, ar, vidro, aço, pano)
é daqui: 9 eventos nos ritos e 13 nos golpes da sombra, instalados. A **trilha** ficou fora daquele prompt e foi refeita à parte (fim desta seção).

- Partículas: o gerador não cita mais nenhuma `minecraft:` (antes eram criadas e depois apagadas; o JSON final saiu idêntico
  byte a byte depois da limpeza).
- Sons do Minecraft que ainda tocam no campeão, e só somem quando aquela sessão for aprovada e instalada (a lista viva
  está em `art/forge/out/fallen_champion/pendente.json`): ferimento e morte (`entity.player.hurt/death`), despertar,
  saque e saudação (`block.grindstone.use`, `item.armor.equip_iron`, `entity.player.attack.strong`), guarda, aparo e quebra
  (`block.anvil.place`, `block.anvil.land`, `item.shield.break`), aviso do leque de vento (`entity.breeze.charge`), aviso da
  fenda (`block.deepslate.break`) e o salto do pilar (`block.stone.step/break`, `entity.player.attack.sweep`). A sombra não tem mais nenhum.
- Quando aprovar: instalar os sons e rodar `python -m forge build fallen_champion --install` e
  `python -m forge build champion_shade --install`; o enxerto sai sozinho.

**Roteiro de teste:** depois da aprovação, a luta inteira de olho fechado: nenhum som conhecido do Minecraft.

### R6, a trilha (2026-12-25; Java novo, compileJava limpo; tudo instalado, sem teste no jogo)
Sai o laço de caixinha sintetizada; entra uma trilha com instrumentos gravados (orquestra VSCO 2 e VCSL, coro e caixinha do Freesound, tudo CC0). O tema de
todas as peças é a mesma canção de ninar (`LULLABY`). Página de ouvir: `art/forge/out/sound/trilha_campeao/index.html`.

| Peça | Duração | O que acontece |
|---|---|---|
| Entrada | 3,6 s + cauda | a caixinha começa a canção enquanto ele acorda |
| Fase 1, ré menor, 100 bpm | 86 s | pulso, canção na caixinha, pergunta nas trompas, orquestra, respiro com flauta, subida |
| Troca 1→2 | 3 s | a canção quebra num semitom; a pancada cai no estalo (tique 50) |
| Fase 2, dó menor, 120 bpm | 96 s | cordas graves em 3+3+2+2+2, a canção em notas longas nos metais, golpes, coro, vazio, volta |
| Troca 2→3 | 3,5 s | sobe até o rasgo (tique 34) e só sobra um violino |
| Fase 3, ré menor, 150 bpm | 96 s | a canção em pedaços, em cânone, sozinha num violino, clímax, escada, desmonte |
| Fim | 31 s | a canção inteira e limpa; a melodia entra aos 3 s, quando ele desata a fita; o último acorde vira maior |

- **Camadas:** cada fase tem a base e uma **tensão** (tambores, metais e cordas curtas) que sobe com a vida dele caindo e recua nos respiros.
- **No jogo** (`client/BossMusic.java`, `client/ScoreStream.java`): a mesa soma vinheta, laço e tensão amostra por amostra, então a fase entra no compasso.
  No Iai a música cala; depois volta no começo de um trecho (o mesmo, se mal tinha começado; senão o próximo). Os campos novos do bloco `music` são todos
  opcionais: um chefe só com `tracks` funciona como antes. Os tiques saem da partitura (`obra.ficha()`), nunca digitados.
- **Medidas:** base de −15 a −14 LUFS, −13,3 a −12,9 com a tensão (os laços antigos: cerca de −26); pico −1,2 dBTP; afinação mediana a até 5 centésimos;
  70 a 73% da energia entre 150 e 900 Hz e 1 a 2% entre 2 e 5 kHz; a emenda do laço não passa dos degraus comuns da própria música.
- **Contra os avisos** (`medidas_avisos.txt`): na faixa em que cada som é mais forte, com a música em 16% e os efeitos em 100%, todos passam da música cheia por
  uns 12 dB ou mais. Com os dois em 100%, nove ficam de 0 a 4 dB abaixo dos picos dela (o pior aviso é `shade_creep`). Se isso incomodar, há `"volume"` no bloco `music`.
- **O que cada rodada de autocrítica mudou:** (1) fase 1 larga demais e grave solto: reflexos coerentes e grave no centro; ré contra dó sustenido no compasso 2: acorde novo.
  (2) Choques de até 1,5 s no tema alongado: a harmonia passou a andar com a canção; coro 8 a 10 centésimos alto e cordas 26 a 38 ms atrasadas: corrigidos.
  (3) A mesa segurava até 11 dB: alvo mais baixo, agora perto de 0 na mediana. (4) Trechos calmos sumiam (−21): a mão sobe neles. (5) Essa mão subia também a tensão e
  cobria o violino sozinho: a tensão ganhou volume próprio por trecho e o solo ficou 4,6 dB acima dela. (6) Vinheta mais primeiro golpe cortavam 11 a 19 amostras: joelho na mesa do jogo.

**Roteiro de teste** (depois de `python -m forge build fallen_champion --install`):
1. Acordar o Campeão com a vida cheia: a caixinha toca e a fase 1 entra sem buraco.
2. Ficar 90 s na fase 1: dá para perceber onde ela recomeça?
3. As duas trocas: a pancada cai junto do estalo e do rasgo?
4. **Iai:** silêncio, seis notas, e a música volta depois do baque.
5. Vida baixa: os tambores crescem sem esconder os avisos da sombra?
6. O fim: a canção começa quando ele desata a fita.
7. Pausar o jogo e recarregar com F3+T no meio da luta: a música volta.
8. Se estiver baixa, subir "Música" nas opções antes de julgar: em 16% ela toca 16 dB abaixo dos efeitos.

### R7. Falas e interface (2026-12-25; Java novo, compileJava limpo; instalado, sem teste no jogo ainda)
**Falas** (`client/render/BossSpeech.java`, `entity/BossLines.java`, pacote `BossLinePayload`): sai o `text_display`. O
servidor só decide o que se diz e quando; o cliente desenha, preso a quem fala e interpolado com ele, uma palavra por vez.
- Ele: branco-osso com contorno, cada palavra assenta e fica. O som é só o fôlego (`champion_say`), como a ficha pedia.
- A entidade: violeta, sai da cabeça **da sombra** (presa ou solta), cada letra treme sozinha e chega embaralhada; no fim as
  letras se soltam e sobem. Som: um cochicho ao contrário (`shade_say`). O grito do fim nunca vira letra e se abre.
- Uma fala por vez: a próxima espera, menos as marcadas `cut`. É assim que ela corta o "Ainda não terminei..." dele. A fala sobre
  "lembrar por ele" foi para 16 s depois da troca, porque antes três falas se atropelavam em 3 s.
- O fim foi reordenado: ela grita no primeiro tranco dos fios (1,2 s), e a frase dele chega quando a fita azul começa a cair (3 s).
- Perto dele a fala não sobe além de 22° dos olhos, para não sair da tela nem bater na barra; longe, ela cresce.
- Ritmo, tempo, osso, corte e som de cada fala no JSON (`boss.lines[]`: `word_ticks`, `cut`, `bone`).

**Barra do chefe** (`client/hud/BossBarHud.java`, textura de `art/forge/gui/boss_bar.py`): a espada dele deitada no alto da
tela; a lâmina é a vida e encolhe da ponta para o cabo. Dois dentes no gume marcam onde a luta muda. Fase 1, aço limpo ("O
Campeão"); fase 2, veios da Mácula sobem pela lâmina ("A Noite"); fase 3, a lâmina está partida e os cacos flutuam no lugar ("O
Vão"). O nome da fase chega grande e assenta. O dano recente fica claro meio segundo e escorre. JSON: `boss.bar`.

**Esquecimento:** ícone próprio (`effect_forgetting`, uma cabeça de perfil que se desfaz pela nuca) e efeito leve
(`champion_words.py`, `forgetting_body`): metade da cor do mundo escorre, só o violeta fica, e mechas claras se soltam pelos
cantos da tela. Quem olha de fora vê os fios saindo da cabeça da vítima. A cor volta quando passa. Dois sons próprios.

**Ferramentas:** `python -m forge.gui.falas fallen_champion fase2|fase3|fim|acordar champion_words` (falas e barra por cima da
cena, com a fonte do jogo) e `python -m forge build <mob> --install`, que agora também instala os textos do mob
(`lang_entries`).

**Roteiro de teste** (compilar; o protocolo de rede mudou: cliente e servidor juntos):
1. Acordá-lo e ler as duas falas. Andar em volta: o texto acompanha sem tremer nem atrasar?
2. Colado nele e a 15 blocos: dá para ler nos dois casos? Alguma fala bate na barra?
3. Fase 2: ela corta a frase dele; as falas vêm uma de cada vez. Fase 3: a fala sai da sombra solta.
4. A barra: a lâmina troca nas marcas, o nome da fase aparece grande e assenta, o rastro do dano se lê.
5. Levar a mordida: ícone, cor escorrendo, mechas nos cantos, tudo volta em 5 s. Dá para lutar assim?
6. O fim: a frase da fita com a fita caindo; a barra apaga.
7. `/osfx claroes reduzir`: o Esquecimento continua legível.

### R8. Soldados sem rosto (2026-12-25; Java novo, compileJava limpo; instalado, sem teste no jogo ainda)
Ficha `art/forge/fichas/faceless_soldier.md` (proposta "o Cortado"), mob `art/forge/mobs/faceless_soldier.py` (240 cubos, 60
ossos, 8 animações), nove efeitos (`fx/skills/faceless_soldier.py`) e dez sons (`sound/receitas/faceless_soldier.py`), sem nada
do Minecraft. Quatro guardas se levantam em volta no fim da possessão; cada um dá **um** golpe (reto ou ceifa) e desaba em
cinza pelo mesmo corte que o matou. Aparecem uma vez por luta; os que sobram caem quando a fase 3 começa.

**Java novo, tudo ligado pelo JSON:**
- `minion.fair_gap`: o perigo de um lacaio não cai a menos de N ticks de um perigo do dono, da sombra ou de outro lacaio. Quem não
  pode bater espera andando. Antes a regra só existia entre o campeão e a sombra.
- O lacaio nasce em chão livre (2 blocos para cima ou para baixo), à vista do campeão e nunca em cima de um jogador, e já virado para
  ele. Com `wake_fx`, sem a fumaça do Minecraft.
- Morto antes da hora, ele sai pelo mesmo `vanish_anim`; nada de tombar de lado.
- Som de passo próprio (`sounds.step`), para qualquer mob.

**Erro antigo achado aqui, também na sombra do efeito 10:** o `reach` do JSON não é a distância do acerto. O motor soma meia
largura do mob e a folga da caixa de ataque do Minecraft (0,83 bloco), então o jogador levava dano 1 a 1,4 bloco **fora** da
linha desenhada. Agora o desenho dita a área e o JSON sai da conta. Os cinco golpes dela ficaram com área de 3,6 / 2,6 /
4,6 / 4,2 / 4,0 blocos do centro. Nos chefes e lacaios a área também virou redonda: a caixa do Minecraft alcança 41% a mais na
diagonal.
De quebra: a sombra girava até 45° ao se soltar na fase 3 (arredondamento de poleiro); não gira mais.

**Desvios:** nenhum soldado tem voz (não têm boca). Andam a 2,5 blocos por segundo, mais devagar que o jogador: fugir é uma saída
de verdade, e a pressão vem de serem quatro.

**Roteiro de teste** (compilar; F3+T; `/osfx list` mostra `soldier_*`):
1. `/oldstories spawn faceless_soldier` longe do Campeão: levanta, anda, dá um golpe e desaba. O corte no peito se lê?
2. Os dois golpes pela mancha no chão: ficar um passo fora da linha clara = sem dano. Lado no reto, trás na ceifa.
3. **Luta, 60% de vida:** os quatro se levantam depois da coroa da possessão. Dá para ver de onde vem cada um?
4. Matar um no meio da armação: ele desaba, a mancha some, nada fica no ar.
5. Fugir de todos por 12 s: desabam sozinhos.
6. Lutar perto de um pilar e em cima do patamar: nenhum nasce dentro da parede ou no ar.
7. Reparar se um golpe dele e um do Campeão caem no mesmo instante (não pode).

### R9. Arena de teste e balanço (2026-12-25; Java novo, compileJava limpo; medido no laboratório, sem teste no jogo ainda)
**A arena.** O salão da R9 virou função do jogo, gerada por `python -m forge lab salao` da mesma planta da arena `salao_campeao` do
laboratório: 25 × 25 por dentro, pé-direito 8, quatro pilares até o teto, degrau de 1 a oeste, de 2 a leste, patamar no fundo. O que o
laboratório mede é o que o usuário testa. Nada toca no save: as funções só rodam quando chamadas. Conferidas no servidor do laboratório.

| Comando | O que faz |
|---|---|
| `/function oldstories:teste/salao_campeao` | ergue o salão em volta de quem chama e põe a pessoa na porta. **Chame voando, longe de tudo**: apaga os blocos daquele espaço |
| `/function oldstories:teste/campeao_fase2` | põe a vida dele logo abaixo dos 60% |
| `/function oldstories:teste/campeao_fase3` | logo abaixo dos 25% |
| `/function oldstories:teste/campeao_fim` | um de vida: o próximo golpe leva ao fim ajoelhado |
| `/function oldstories:teste/salao_campeao_apagar` | apaga o salão, chamado do centro dele |

`/oldstories spawn` agora aceita a posição do comando (`execute positioned ...`), não só a do jogador.

**Dois erros graves que só apareceram medindo:**
1. **Quem ficava imóvel nunca terminava de sair.** Mob imóvel não roda o passo de IA do Minecraft, e era lá que moravam o relógio do soldado
   que desaba e o do fim ajoelhado. O soldado caído ficava no mundo para sempre, sem levar dano e **ainda servindo de alvo**
   (no laboratório, o dano no Campeão caía de 39 por segundo na fase 1 para 15 na 2, e continuava baixo na 3; com o conserto, 27 e 24). No fim, a sombra arrancada não ia embora, e os
   efeitos e a fala da fita azul não saíam. Agora esse relógio é próprio (`GeoRpgMob.tickStill`). Conferido no servidor: os soldados somem
   em 2 s, a sombra some no fim, ele fica de joelhos com 1 de vida.
2. **O salto do pilar não avisava onde ia cair**, e era o golpe que mais machucava. Ganhou a sombra dele no chão
   (`champion_leap_mark_1/2/3`, ficha `skill_champion_hazards.md`, "7b") e o som da capa no ar. O ponto trava 20 ticks antes do pouso, e
   a borda do dano desceu de 3,0 para 2,4 blocos: quem não tem esquiva (o Mago) via a marca, corria e ainda levava.

**Os soldados aparecem uma vez só, como na ficha.** Testei fazê-los voltar, dois a cada 30 s: com o erro 1 consertado, a luta mede igual
(`cr9i`, 300 lutas: 271 s, 24 / 57 / 69%). Fica o mais simples. Quem quiser que voltem põe `"every_ticks": 600, "again": 2` no `summon` da fase
2. Os que ainda estiverem de pé caem quando a fase 3 começa.

**Os números** (camada `art/forge/lab/balanco/numeros.json`, com o porquê):

| | Antes (lote `r3a`, sem soldados) | Agora (`cr9j`, no salão, 10 sementes) | Arena `pilares`, com dano 27 e soldados voltando (`cr9g_p`) | Meta |
|---|---|---|---|---|
| Vitória novato / médio / bom | 20 / 80 / 100% | **34 / 58 / 72%** | 34 / 68 / 92% | 0–35 / 20–70 / 60 ou mais |
| Duração (médio) | 263 s | **249 s** | 255 s | 200–360 s |
| Tempo morto, fases 2 e 3 | 18 a 22% | **abaixo de 15% na 2, 16% na 3** | 19 e 18% | até 15% |
| Golpe novo na fase 1 | a cada 12 a 13 s | **menos de 12 s** | menos de 12 s | até 12 s |
| Quem fica parado aguenta | 50 s | 47 s | 44 s | 20–40 s |

- Vida 8400 → 7600; dano 25 → 28,5; multiplicador de dano da fase 2 de 1,15 para 1,0 e da 3 de 1,0 para 1,2 (D4: a última é a mais perigosa).
- Fase 3: ele emenda sempre e recupera mais rápido. Sombra: dano 20 → 26 e paciência curta. Soldado: 70 de vida.
- As porcentagens são das cinco builds técnicas. As duas "porra-louca", que quase não se defendem, perdem quase sempre, como deve ser.

**Desvios e limites:**
- **A luta oscila de bateria para bateria** (os soldados nascem em pontos sorteados): com dano 27, o médio venceu 34 de 50 numa e 10 de 10 na
  seguinte. Por isso o dano final é 28,5, medido em duas baterias grandes (500 lutas).
- **Quem fica parado aguenta 47 s, não 40.** Subir o dano para isso derrubaria quem luta. Só duas lutas medem esse número.
- **No corpo a corpo é bem mais difícil** que de longe: no nível médio os magos vencem de 70 a 100%, o Guardião 50%, o Ímpeto 40% e o
  Sacrifício 30%. É a diferença entre as classes, não um golpe do Campeão; mexer nele não resolve.
- A arena `pilares` (aberta, cheia de pilares) tem mais tempo morto; o número que vale é o do salão. Ele também pode cair da borda dela num
  salto: 1 luta em 210. No salão não acontece.
- `lab balanco` usa `pilares` por padrão (`metas.json`); para medir de novo no lugar certo, `--arena salao_campeao`.
- O laboratório também achava que a borda de todo salto era 0,8 bloco menor do que é (`FightRun.onLeapAimed`); corrigido, vale para todo mob que salta.

**Roteiro de teste** (compilar; F3+T; servidor e cliente juntos, o protocolo mudou na R7):
1. Voe alto, longe da base: `/function oldstories:teste/salao_campeao`. `/oldstories setlevel 20`. No patamar do fundo,
   `/oldstories spawn oldstories:fallen_champion`; volte à porta e ande até ele.
2. **Fase 1:** dá para fugir do salto olhando só para o chão? A sombra diz onde e quando?
3. `campeao_fase2`: a possessão e os quatro soldados. É pressão ou é bagunça?
4. `campeao_fase3`: a sombra solta aperta mais do que antes? Continua dando para saber de quem é cada golpe?
5. `campeao_fim` e um golpe: a sombra é arrancada, some, ele fala da fita azul e fica de joelhos.
6. **Uma luta inteira, sem atalho:** quantas mortes até vencer? A meta é 2 ou 3, em 4 a 6 minutos.
7. Mande o arquivo de `run-server/oldstories/boss_reports/`: ele diz de que golpe você morreu e onde ele ficou parado.

### Parecer do jogo, 1ª volta (2026-12-25; Java novo, compileJava limpo; instalado, sem teste no jogo ainda)
O usuário jogou a luta: "no geral tá muito, muito bom". **Aprovados: varrida e mergulho** (não mexer). O que ele criticou e o que mudou:

| Crítica | O que mudou |
|---|---|
| Os espinhos preto e roxo que saem do chão são "muito 2D" (mordida, quando a sombra aparece) | viraram **braços de tinta**: tubos que nascem do chão, se curvam e viram, com fio claro na silhueta (`fx/skills/_ink.py`). Valem no despertar, na possessão e na marca do Eco. Na mordida não sai mais nada do chão |
| A mordida não parece mordida; aviso no chão não faz sentido; o som não é de mordida | sem aviso no chão. O elmo racha em mandíbula, o pescoço estica, a boca abre maior que a cabeça e suga fiapos da sua lembrança; ela recua e, por um quadro, o corpo inteiro é um **borrão esticado** até você; os dentes fecham dentro da sua vista. Som de goela abrindo e de mordida gravada |
| O aviso da garra no chão é estranho | sai do chão. **Dois fios** vão das pontas dos dedos ao seu peito, frouxos; quando ficam tesos, é a hora de sair |
| O grito soa como tijolo quebrando | grito humano gravado, desafinado e trêmulo, com o próprio grito engolido de trás para a frente antes; anéis de som no chão e no ar |
| (achado) os seis golpes dela avisavam com o mesmo sussurro | mordida, garra e grito têm aviso próprio; e **aviso de fora da vista**: a beirada da tela escurece do lado de onde ela vem |
| Enterrar a espada pode melhorar | cena nova de 5,4 s: bengala, falha, levanta com as duas mãos, crava com o peso, racha a laje, tenta se erguer e não consegue |
| A fita caindo no fim | não é mais partícula: é a fita da espada, que se desata, cai em S (queda simulada) e pousa na frente dele; a mão dele vai até ela |
| Falta uma parte mais musical | R6, a trilha, acima |

- **Motor:** efeito preso entre dois corpos (`tether` no cue: a ponta solta segue o alvo), silhueta acesa em malha (`rim`), malha que some
  perto da câmera e camada de tela que sabe de que lado ela está (`from_side`). O **protocolo de rede mudou** (`FxPlayPayload`): cliente e
  servidor juntos.
- **Ferramentas novas:** `forge.sound.juiz` (um classificador diz com o que o som se parece), `cena --virar` (a câmera olha para outro
  lado, para ver o aviso de fora da vista), IK 10 vezes mais rápido e prévias em paralelo (a build do Campeão caiu de 6 para 2 min).
- **Números da luta não mudaram** (dano, alcance, ticks dos golpes). Só o fim ficou 28 ticks mais longo.
- **Cuidado ao instalar:** `forge.fx.v2 install champion_strikes` põe no jogo os sons de lâmina da reforma dos sons que ainda esperam parecer
  (e tira o som do acerto da varrida, aprovada).
  Enquanto isso, instale só `shade_blows` e `champion_rites`.

**Roteiro de teste** (compilar; F3+T; servidor e cliente juntos). Aumente o volume de Música antes: com a música em 16% a trilha some.
1. `campeao_fase3`. **Mordida:** dá para saber que é mordida sem olhar o chão? Você vê a hora de sair?
2. **Garra:** os fios dizem que é com você? O teso avisa a tempo (3 ticks antes de sair a mão)?
3. **Grito:** é grito? Assusta sem virar bicho?
4. Fique de costas para ela: a beirada da tela diz de que lado ela vem, ou atrapalha?
5. `campeao_fase2`: os braços de tinta ainda parecem papel de algum ângulo? Ande em volta.
6. `campeao_fim` e um golpe: a espada crava com peso? A fita se lê como fita?

### Parecer do jogo, 2ª volta: as skills que já estavam prontas (2026-12-26; instalado, sem teste no jogo)
Depois das animações novas ("ficou perfeito"), o usuário pediu a revisão dos golpes entregues antes da sombra, com o mesmo piso. **Varrida e mergulho da
sombra não mudaram**, nem os sons deles.

| O que estava abaixo | O que é agora | Módulo |
|---|---|---|
| Linha do passo e cruz: risco no chão com fogos de artifício em fila, um bloco por vez | o corte **fica parado no ar** fechando, uma fresta acesa; no tick do dano abre inteiro de uma vez, vidro negro, e deixa um sulco. O chão mostra as duas beiras do dano fechando | `champion_rift` |
| Cicatriz do Eco: figura chapada em cruz | talho torto com corpo, que bate cada vez mais depressa; a casca mostra o alcance; estoura em cacos | `champion_rift` |
| Meia-lua: leque de fitas finas | lâmina de vento com miolo, véu e gume, que enverga e se desfaz. Antes de sair, a espada **junta** o vento | `champion_wind` |
| Passo-relâmpago: uma fita roxa | pano, riscos de ar e o vulto dele; e o corpo **se estica** no passo e amassa ao frear | `champion_wind` + animação |
| Rastro dos cortes: faixa translúcida igual em todos, sumia de perfil | lua que afina, com fiapos e gume, visível de qualquer lado; a lâmina **engorda por um quadro** no golpe | `champion_steel` + animação |
| Acerto: faíscas e um risco que virava tábua branca na cara de quem apanha | corte no corpo para quem vê de fora; para quem leva, um talho na tela | `champion_steel` |
| Aparo: lampejo e 16 faíscas | o fio dele acende onde o seu aço bateu e a luz corre até a ponta; riscos quentes saltam para fora; faísca que quica | `champion_steel` |
| Estocada final do combo: a espada apontava 31 graus para o lado e para o chão, e quem estava na frente apanhava mesmo assim | o quadril e o ombro entram no golpe: vai reta ao peito e chega 0,6 bloco mais longe no olho | animação |
| Varrida final do combo: na hora do acerto a espada ainda estava acima do ombro, e descia pela esquerda sem passar na frente | cai atrás, à direita, cruza baixa pela frente **no tick do acerto** e acaba à esquerda. O aviso (espada no alto) é o mesmo | animação |
| Fenda: blocos lisos subindo, sem causa | rachadura que corre com luz por baixo, pedra de verdade empurrada por braços de tinta | `champion_quake` |
| Pouso: disco de poeira | riscos da queda, coroa de laje, cratera; ele cai esticado e amassa no chão | `champion_quake` + animação |
| Talho da sombra: aviso em lâmina roxa no chão | a **sombra da espada erguida**, que ganha foco até o golpe, e a linha do limite | `shade_blows` |
| Eco no chão, rasgo da fase 3, fim: figura chapada de fenda | a mesma lasca com volume (`_ink.split`) | `shade_blows`, `champion_rites` |
| Iai: o traço na tela parecia tubo de néon | fio de navalha com um rasgo negro aberto por baixo | `champion_iai` |

- **Sons novos** (gravação CC0 em camadas): o rasgo no ar, a cruz, a trava, o pulso e o estilhaço do talho, a lâmina entrando, o talho da sombra, o pouso.
- **Som:** o que faltava entrou em 2026-12-27 (seção "Som do Iai e fim dos sons do Minecraft", abaixo). **Não rode** `forge.fx.v2 install` em
  `champion_strikes` nem `champion_hazards`: eles ainda trazem versões dos sons de lâmina e de linha que ninguém aprovou.
- **Prévia:** antes e depois de cada golpe em `art/forge/out/fx/revisao_campeao/index.html` (fora do git).
- **Laboratório:** 58 lutas na versão final, jogador médio vence 57% (o balanço pedia e media 58%).
- **Números da luta não mudaram:** dano, alcance e ticks dos acertos são os mesmos. Só a hesitação da varrida (fases 2 e 3) para um tick antes, com a
  espada ainda no alto; dura o mesmo.
- **Checagem nova:** o `qa.txt` traz uma linha `mira` por golpe: a lâmina passa por quem está na frente, na altura de um corpo, na hora do acerto? Rodada nas
  animações antigas ela acusa só esses dois golpes.

**Roteiro de teste** (compilar; F3+T):
1. Fase 1: fique parado na linha do passo. A fresta no ar diz **quando** vai cortar? As duas beiras dizem de onde sair?
2. Deixe o combo inteiro acertar em primeira pessoa: o talho na tela diz de que lado veio, ou atrapalha?
3. `campeao_fase2`: a espada juntando vento dá para ver antes do leque? E o salto: ele cai com peso?
4. `campeao_fase3`: a cruz, o talho da sombra (olhe a sombra da espada no chão) e o combo com o Eco.
5. Ataque enquanto ele está na guarda e olhe o aparo. Depois o Iai, do começo ao fim.
6. O fim do combo: a estocada vem no seu peito? A varrida, com a espada no alto antes, dá para pular ou sair para trás?

### Som do Iai e fim dos sons do Minecraft (2026-12-27; instalado, sem teste no jogo)
Pergunta do usuário: "Esse é o som do Iai final e correto?" **Não era.** O que ele pediu em 25/12 (mais trovão, pedras, grave de 808) só existia como ensaio, e a
trilha nova tinha trocado as seis notas por outras uma oitava acima.

| Queixa | Causa medida | O que é agora |
|---|---|---|
| as notas pioraram | a trilha de 25/12 instalou por cima as notas em 880 a 440 Hz | voltaram as aprovadas em 17/12 (440 a 220 Hz), num volume que deixa espaço para o corte; `receitas/champion_iai.notas`, e a trilha instala por ali |
| sem impacto | o corte saía só 1,5 dB acima da carga: notas, coração e ar enchiam o instante antes dele | a carga baixa, tudo cala no tick 60 e há 80 ms de silêncio de verdade (−46 dB; antes −11) |
| sem grave | quase nada abaixo de 60 Hz no corte e no baque | soco de 808 (55 Hz) e bumbo gravado junto da lâmina, e o 808 inteiro no baque (`champion_iai_sub`). Sem passar do teto de volume: +3 dB de 30 a 250 Hz no corte; no baque, +5 dB abaixo de 60 Hz, e o grave dura mais |
| "só um estrondo" | pilha de explosões | um trovão real inteiro, um rasgo claro por cima, outro que responde de longe e as pedras do salão caindo; 1 s depois do baque ainda está 5 dB mais alto que antes |
| a música tapava o baque | `silence_to_tick` 68, o mesmo tick | 94: ela volta depois do trovão |
| som de bloco quebrando na fenda | `block.deepslate.break` no aviso e pedras batendo na fenda | o chão treme, geme e a laje arrasta (`champion_quake`, sem pedra solta) |

- **Nenhum som do Minecraft toca mais no Campeão.** Também saíram: vento do Breeze no leque, bigorna na guarda e no aparo (tapava o aparo novo), escudo
  quebrando, passo de pedra no pilar, gemido e morte de jogador, amolar e vestir armadura no despertar.
- **Meias-luas:** vento que enche e passa; as da sombra, mais graves (`champion_wind`). **Talho do Eco:** estoura em ar e pano, sem caco de vidro.
- **Sombra atordoada** (`shade_limp`): o rangido lia como pum; virou madeira esticada. Varrida e mergulho não mudaram.
- **Sussurro antes dos golpes do Eco e da cruz:** acabava depois do golpe; agora cala em cima dele (`WHISPER_LEAD`).
- **Prévia:** `art/forge/out/som/iai_final/index.html` (fora do git).

**Roteiro de teste** (compilar; F3+T; volume da Música e o de Criaturas Hostis ligados):
1. `campeao_fase3`: o Iai inteiro. As notas são as que você gostava? Dá para sentir o silêncio logo antes do corte? O grave bate junto?
2. O trovão: soa a trovão ou a estrondo? A música volta na hora certa?
3. `campeao_fase2`: a fenda. Alguma coisa ainda soa a bloco quebrando? E as meias-luas?
4. Bata na guarda dele até quebrar, e deixe ele aparar um golpe seu.

### Balanço final no nível 20 (2026-12-27; Java novo, compileJava limpo; medido no laboratório, sem teste no jogo)
Método, tabela inteira e motivos: [BALANCO_COMBATE.md](BALANCO_COMBATE.md), seção 9.

- **Nível 20** (os soldados também). Dano 42. Vida 11500 na medição, **5000 depois da escala menor de números** do mesmo dia (seção 10 de lá): o dano do jogador
  desceu junto e a luta dura o mesmo. Vitória 27 / 60 / 76% (novato / médio / bom); médio: Mago 69%, Guerreiro 54%; cerca de 3min30. XP 2300 (era 1500).
- **Consertado:** salto do pilar para dentro da parede; sombra que esquecia o jogador atrás do pilar ou prendia na quina; Campeão erguido e empurrado por magia.
- **Varrida e mergulho da sombra:** visual e som não mudaram, só recarga e mira.
- **Falas no chat:** as do Campeão e as da sombra saem também no chat, com o nome e a cor de cada um (`BossSpeech`).
- **Fita azul do fim:** ela existia, mas ninguém via, por dois motivos. Era fina (1,5 px) e pousava rente ao chão, por baixo do desenho da laje partida; e o relatório
  da luta enchia o chat na hora em que ela cai. Agora tem o dobro da largura, acende sozinha, pousa em ondas na frente dele e solta fios de luz; o relatório
  virou uma linha só, com o caminho do arquivo. Conferido em foto no cliente de verdade (`python -m forge lab foto campeao_fim`).

**Roteiro de teste** (compilar servidor e cliente; F3+T):
1. O fim da luta: a fita cai e dá para ver dali onde você está?
2. As falas no chat: dá para ler a conversa inteira depois? Atrapalham durante a luta?
3. O resto está na seção 9.6 do BALANCO_COMBATE.
