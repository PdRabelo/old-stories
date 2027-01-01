# Interface de combate: teclas, personagem, mochila e as telas do jogo

> Status: visual do caderno e regra da segunda skill (3.2) **aprovados pelo usuário** (2026-12-30). **T1 a T6 no jogo**, conferidas no laboratório; falta o usuário jogar (seção 10).
> **Só UX.** O usuário tirou o balanceamento do Campeão deste plano (2026-12-30): aqui não se mede nem se muda número de chefe ou de skill.
> **Texto de tela é só rótulo** (usuário, 2026-12-30): nada de frase que explica, dica nem "deixe vazio". O que a tela não mostra sozinha, o desenho resolve.
> Esboços: `docs/referencias/interface/` (`python -m forge.gui.rascunho_caderno`, de `art/`). São para conversar, não são arte final.
> Arte da T3: `docs/referencias/interface/pecas/` (`python -m forge.gui.pecas`, de `art/`). É a que vai para o jogo.

## 0. Em uma frase

O jogador luta sem tirar a mão do WASD, nunca troca de modo, e tudo o que ele lê é papel e tudo o que ele olha lutando é metal.

## 1. O problema

O jogo de ação está preso às teclas do Minecraft: as skills de 1 a 9 ficam longe do WASD, e tudo que não é bater pede sair do modo de combate.

| Fato | De onde vem |
|---|---|
| Guerreiro e Mago têm **12 skills ativas** cada. No 50 sobram pontos para todas (138 ganhos; as árvores custam 115 e 70). | `skill_tree/*.json` |
| Da mão no WASD, 1 a 4 são alcançáveis, soltando um dedo do andar. De 5 a 9 a mão sai. | geometria do teclado |
| Beber poção pede sair do modo de combate, escolher o slot, segurar o botão por 1,6 s e voltar ao modo. | `CombatMode.onRightClickItem`, `HealingPotions` |
| O Mago não esquiva; a fuga dele é o Piscar, que é uma skill de slot. | `CLASSES_MAGO.md` §2 |

**Conclusão:** faltam teclas perto da mão, sobram skills, e os menus tiram o jogador da luta.

## 2. As três ideias

| Ideia | Veredito | Por quê |
|---|---|---|
| **1. Tecla livre, sem modos** | **A base** | Resolve o problema na raiz. Q, E, R, F, C, V, Z e X estão ao lado do WASD, e só não servem hoje porque o jogo do Minecraft as ocupa. |
| **2. AION 2: a mesma tecla solta outra skill** | **Entra por cima, adaptada** | 12 skills em 8 teclas. O jogo já tem o par natural: uma skill **abre** e outra **arremata**. |
| **3. Invoker e Hwei: combinar elementos** | **Não para todos. Guardar para o Elementalista** | Abaixo. |

**Por que não a 3 para todo mundo.** No Dota e no LoL quem anda é o mouse, então a mão esquerda está livre para combinar. Aqui três dedos seguram o WASD.
Cada skill passaria de um toque para dois ou três, e o ritmo medido é de uma skill a cada 1,3 a 1,8 s. O problema de hoje ficaria maior. Como **identidade de
uma classe** ela é ótima: o GDD já diz que o Elementalista combina elementos. Decide-se quando a 2ª classe chegar.

**Por que não copiar a 2 inteira.** Uma corrente fixa (A, depois B, depois C) é receita, e a regra do projeto é não obrigar a variar (`BALANCO_COMBATE.md` 8.2).
Aqui quem monta o par é o jogador, e qualquer abertura continua servindo para qualquer arremate. O próprio AION 2 tem 12 slots e o mesmo problema: um
[guia de teclas](https://allthings.how/aion-2-keybindings-how-to-change-and-customize-your-controls/) manda tirar da fileira de números tudo do 5 em diante.

## 3. As teclas

![Página de teclas](referencias/interface/teclas.png)

### 3.1 O sugerido
| Tecla | O que faz |
|---|---|
| Botão esquerdo | golpe; segurar = golpe forte (como hoje) |
| Botão direito | escudo; **sem escudo, vira um lugar de skill** (o Mago ganha um) |
| Q E R C V 1 2 3 | os 8 lugares de skill |
| Botões laterais do mouse | soltam **também** a 2 e a 3; o teclado continua valendo. Quem não tem não perde nada, e ninguém precisa configurar (decisão do usuário, 2026-12-30: "tem que funcionar pra ambos") |
| F | usar: falar, abrir, colher (com o aviso na tela: "F Falar") |
| Z X 4 5 | itens do cinto; **um toque bebe**, sem trocar de mão |
| Alt | a fuga da classe: esquiva; **em classe que não esquiva, vira um lugar de skill** (o Mago põe o Piscar) |
| Tab | o caderno; I, K e J abrem direto na mochila, nas skills e no diário |

São 8 lugares mais o botão direito: os mesmos 9 da barra de hoje, então a barra salva continua valendo. O Alt é um décimo, só em classe sem esquiva.

### 3.2 A segunda skill da tecla
**A regra que o jogador aprende:** *a tecla solta a primeira; enquanto ela recarrega, solta a segunda.*

- Usou a segunda, ou a primeira voltou: a tecla mostra a primeira de novo.
- Skill com cargas (Investida 5, Projétil 3): depois de um toque a tecla fica 3 s na segunda, o tempo do Desequilibrado. Sem isso a segunda nunca viria.
- **A tecla só muda pelo que o jogador fez nela**, nunca pelo que acontece com o alvo. Tecla que troca sozinha faz sair a skill errada.
- O estado do alvo aparece de outro jeito: com o alvo aberto, os arremates **acendem**.
- A segunda é opcional. Uma skill por tecla continua valendo.
- **Não soma dano nenhum.** É só menos dedo, então o balanço das classes não muda.

**O que vai em segundo: a skill que se guarda para depois da primeira.** Enquanto a primeira está pronta, a segunda não sai. Por isso skill de uso solto
ou de emergência fica em tecla própria: a Lâmina de Vento (recarga de 1,5 s), a Lança de Pedra, a Barreira, o Piscar.

Pares prontos:

| Classe | Pares |
|---|---|
| Mago | Bola de Fogo → Redemoinho; Bolha d'Água → Tremor; Explosão Arcana → Linha de Ley |
| Guerreiro | Investida → Golpe Esmagador; Arremesso → Salto Esmagador; Arrastão → Golpe de Sangue |

As 12 ativas do Mago são 3 pares e 6 soltas: 9 lugares. Ele tem 10 (8, o botão direito e o Alt), então ainda sobra um.

#### Quando há várias opções para combinar

![Três momentos da barra](referencias/interface/combos.png)

**Quem escolhe é o jogador. O jogo mostra, nunca decide.** As combinações do jogo já não são pares de skills: são **um estado no alvo e o tipo do golpe que
o aproveita** (`reaction/*.json`: Queimando + ar, No ar + terra, Molhado + terra; e o Desequilibrado com os arremates). A tela usa a mesma conta:

- **Acende toda tecla cuja skill aproveita o estado do alvo**, com o ícone desse estado no canto. No mob, o estado se lê no corpo.
- Só acende o que sairia **agora**: a skill que a tecla mostra, já recarregada.
- Duas ou três acesas ao mesmo tempo é o normal. Todas acendem igual, sem ordem de prioridade.
- O par põe a combinação favorita na mesma tecla. As outras ficam a uma tecla de distância, também acesas.
- Vale o alvo na mira; sem ninguém na mira, o último acertado.
- Cada skill fica num lugar só, para a mão decorar.

**Por que o jogo não escolhe a "melhor".** Com um estado só parece fácil; com dois estados, ou três mobs em estados diferentes, ele teria de adivinhar, e a
tecla mudaria embaixo do dedo. Também tiraria do Mago justamente a decisão que faz a classe.

**Por que aguenta crescer.** Skill nova declara o estado que deixa ou o elemento que tem, e já acende com tudo o que combina. Ninguém escreve lista de pares,
e o jogador aprende poucos estados em vez de dezenas de pares.

**Onde a prioridade entra:** ao montar as teclas. Escolhida a primeira, a lista da segunda põe na frente o que combina com ela, com o nome da combinação
("Incêndio"). Se a escolhida for de uso solto, a página avisa: "enquanto a Bola de Fogo estiver pronta, esta tecla solta ela".

No código: ver a T2 na seção 10.

### 3.3 Onde fica guardado
- **A skill de cada lugar** (e a segunda) é do personagem, no servidor, junto da barra de hoje (`SkillProgress`).
- **A tecla de cada lugar** é da máquina (`KeyMapping`): quem joga no Mac e no PC tem mouses diferentes.

### 3.4 Cuidados do código
- O pedido (`UseSkillPayload`) leva **qual das duas** o jogador viu na tecla. Com atraso de rede, o servidor não pode adivinhar.
- Em lugar com par, só o aperto novo conta (a regra `fresh` que já existe): segurar a tecla gastaria as duas.
- Skill que se usa de novo (Bolha): sozinha na tecla, o segundo toque estoura, como sempre. **Em par, ela não segura a tecla**: com o alvo preso a tecla já
  mostra a segunda (o Tremor, que quer o alvo no ar). Depois da segunda, a tecla volta para a Bolha e o toque estoura, se ainda houver alguém preso.
- Skill de segurar fica na tecla até sair.
- As teclas do Minecraft que saem (largar, trocar de mão, 1 a 9, roda do mouse) só ficam ativas no criativo.
- **A câmera de ombro** (`CAMERA_OMBRO.md`) não usa tecla além do F5 nem olha o modo de combate (decisão do usuário, 2026-12-30): o V está livre.

## 4. Sem modos

O R deixa de existir. O que o jogo precisa saber, ele descobre pelo lugar:

| Situação | O que muda sozinho |
|---|---|
| **Sempre** | arma na mão, skills nas teclas |
| **Colher** (F num minério ou erva) | a ferramenta certa vai à mão, colhe e volta |
| **Oficina** | as teclas viram tenaz, martelo, peça e carvão. O modo oficina **já troca a hotbar sozinho** (`WorkshopSessions.arrangeTools`) e devolve ao sair |
| **Construir** (só no lote com escritura) | uma tecla põe blocos no cinto |
| **Criativo e espectador** | **tudo do Minecraft como é hoje**: é com ele que o mapa é feito |

## 5. O personagem e a mochila

![Personagem e mochila](referencias/interface/personagem.png)

Uma tela só: o personagem na página esquerda, a mochila na direita, arrastar de uma para a outra. No meio, o **modelo 3D vivo** do jogador, com a
aparência dele, as armas 3D na mão e as armaduras no corpo.

![O modelo girando, em três conjuntos](referencias/interface/girar.gif)

**O modelo**
- **Arrastar gira**, com um resto de embalo ao soltar; dois cliques voltam para a frente. A rosa a tinta no chão gira junto e é a alça.
- **Provar antes de vestir:** passar o mouse num item de equipar da mochila já o mostra no corpo. Tirou o mouse, volta o que está vestido.
- Os lugares de equipar ficam **na frente** do modelo. De lado, um espadão passa por cima deles, e não pode esconder nem roubar o clique.
- A luz é presa à tela, não ao corpo: a frente nunca fica no escuro ao girar.
- No código, `InventoryScreen.renderEntityInInventory` já desenha o jogador numa tela em qualquer ângulo. A câmera de ombro esconde o corpo em canto
  apertado por `shouldRender`, que esse caminho não usa: as duas coisas não brigam.

- **Lugares:** mão direita, mão esquerda, cabeça, peito, pernas, pés, amuleto e dois anéis. Vazio, mostra a silhueta da peça a tinta.
- Arma de duas mãos e katar ocupam os dois lugares das mãos (a esquerda aparece apagada).
- **Mochila:** 27 lugares, com filtros (tudo, equipar, consumir, material, missão) e botão de arrumar. Cresce com bolsas da Alfaiataria (GDD §14).
- **Cinto:** 4 itens rápidos e 4 ferramentas.
- Botão direito equipa. Passar o mouse mostra a ficha, comparada com o que está no corpo.

**Atributos.** A página esquerda tem a barra de experiência e o botão **Atributos**, com os pontos livres. Ele vira a página direita para o **hexágono**: uma
ponta por atributo, a área pintada a tinta cresce com os pontos. O + de cada ponta gasta um. Mouse num atributo mostra na ficha a conta de antes e depois do ponto.

![Atributos na página direita](referencias/interface/pecas/atributos.png)

### 5.1 Por baixo, o inventário do Minecraft continua
Trocar o armazenamento quebraria combate, loja, quests, ferraria e o laboratório, que leem a mão e o inventário do jogo. **Só a tela é nova; cada
lugar do inventário antigo ganha um papel fixo:**

| Lugar do Minecraft | Vira |
|---|---|
| hotbar 1 (sempre a escolhida) | mão direita |
| hotbar 2 a 5 | cinto: itens rápidos |
| hotbar 6 a 9 | cinto: ferramentas |
| os 27 de dentro | mochila |
| armadura e mão secundária | os mesmos lugares |
| dado novo no jogador | amuleto e anéis (o Minecraft não tem) |

Com isso o equipamento **aparece na mão sozinho**, para o jogador e para os outros. O bot do laboratório já usa este desenho: arma no primeiro, garrafas nos outros.

O que precisa de cuidado:
- Item pego do chão procura primeiro a hotbar: um mixin no `Inventory` tem de pular os lugares com papel fixo.
- A troca da oficina usa os 4 primeiros lugares, e o primeiro passa a ser a arma: desloca um.
- Loja e entrega de quest contam a hotbar como mochila (`MainInventory`): a arma da mão não pode ser vendida nem entregue sem querer.
- Baú mostra a hotbar antiga: precisa de tela própria já nesta etapa.
- Save antigo: o que estava na hotbar vai para a mochila; o que não couber fica numa lista de sobra, nunca no chão.

### 5.2 Falta conteúdo
O mod tem armas, escudo, cajados e **seis conjuntos de armadura** (cabeça, peito, pernas e pés; 2027-01-01, `docs/REFINO.md` 6.3). Não existe amuleto nem anel: 6 dos 9
lugares nascem vazios.

## 6. A cara das telas

**Papel para ler, metal para lutar.** As duas linguagens já existem no jogo e foram aprovadas: o cartaz da Guilda e a barra do Campeão.

- **Papel: o caderno do tocado.** Ele foi achado no rio sem memória, e o GDD §6.3 já chama o diário de "o caderno do personagem". Todas as telas viram páginas
  dele, com fitas de marcar no lado: Personagem, Skills, Teclas, Diário, Ofícios (e o Mapa um dia). Papel, tinta sépia, letreiro, selo e carimbo dos cartazes.
- **Metal: a HUD de luta.** Aço e latão da barra do Campeão. Papel claro na tela atrapalharia ver os golpes.

![HUD de luta](referencias/interface/luta.png)

**Símbolo ou ícone.** Ícone colorido na tela é sempre **um item ou uma skill de verdade**. O que é da interface (fitas, golpe, guarda, alvo aberto, lugar
vazio) é **símbolo de uma cor só**, sem item, arma nem classe: pessoa, estrela, teclado, pena, martelo. O Mago nunca vê coisa de Guerreiro no menu. Passar o
mouse numa fita mostra o nome.

**Regras da HUD de luta**
- O olho está no chefe. **Fôlego perto da mira**, e só quando não está cheio.
- Recarga em número grande; skill pronta de novo dá um brilho curto.
- Arremate aceso quando o alvo está aberto; no alvo, o estado se lê no corpo dele, sem ícone em cima.
- XP, nível e pontos livres saem da luta e vão para o caderno.

**Telas de fora do caderno, na mesma linguagem:** loja (o livro-caixa do mercador), diálogo (uma tira de papel com o retrato), baú, morte.
**Ficam do Minecraft:** opções, menu de pausa e tudo do criativo.

### 6.1 Como fazer
- **Forja primeiro, Java depois**, como nos cartazes: `art/forge/gui` desenha página, moldura, lugar, botão, fita e ícone; escreve um `layout.json` que a prévia e o
  jogo leem; o usuário aprova a imagem antes do Java.
- **Uma caixa de peças no cliente** (`client/ui`: `InterfaceArt` e `InterfaceLayout`): página, lugar de item, lugar de skill, botão, fita, rolagem, ficha. Nenhuma tela usa mais o `Button` do Minecraft
  nem retângulo de cor chapada, que é o que as telas de hoje são.
- **Fonte de corpo própria:** o letreiro só tem maiúsculas. Falta desenhar minúsculas e acentos. A fonte do Minecraft é o que mais denuncia "tela de mod".
- **Tamanho próprio:** as telas escolhem a escala inteira que cabe na janela, sem depender da escala de interface do Minecraft, para o pixel nunca sair torto.
  A tela é desenhada em 960×540: 2 vezes em 1080p e 1440p, 4 em 4K, 1 num notebook de 1366×768.
- **Janela menor que 960×540** não cabe nem em 1 vez. O jogo passou a **abrir maximizado** quando a janela é a de fábrica do Minecraft (854×480); numa janela
  pequena por escolha, a tela encolhe com o pixel torto.
- Português e inglês desde o começo.

## 7. Etapas

Cada uma termina compilada, com commit e roteiro de teste. A ordem põe o alívio na luta antes da beleza.

| Etapa | O que entra | Portão |
|---|---|---|
| **T1. Alívio** | Tecla própria para cada lugar de skill e para o item rápido (a poção sem sair do modo), com a cara de hoje. O modo ainda existe; a tecla dele vai do R para o H. | O usuário joga uma luta inteira sem tirar a mão do WASD. |
| **T2. Duas skills por tecla** | A regra da 3.2, na barra e na árvore. | Joga-se com 8 teclas sem pensar nelas. |
| **T3. Forja da interface** | Página, metal, peças, símbolos, fonte de corpo. Só prévia. | O usuário aprova as imagens. |
| **T4. O caderno e o fim dos modos** | Personagem com o modelo 3D, mochila, cinto, teclas e baú; a seção 4 inteira. É a maior. | Uma sessão de jogo sem abrir tela do Minecraft: lutar, colher, forjar, vender. |
| **T5. HUD de luta** | A seção 6, metal. | Uma luta lida sem desviar o olho do alvo. |
| **T6. As outras telas** | Skills, diário, ofícios, loja, diálogo, morte. | Nenhuma tela antiga sobra. |

## 8. Fora daqui
- Balanceamento do Campeão, dos mobs e das skills.
- Controle de videogame. Com 8 lugares e pares ele cabe um dia.
- Mira travada no alvo.
- Guardar a arma nas costas fora de luta.
- O jogo de elementos do Elementalista (seção 2).

## 9. Em aberto
Nada por agora: as duas perguntas (botões laterais e a regra da segunda skill) foram respondidas em 2026-12-30.

## 10. Feito

### T1. Alívio (2026-12-30)
| Tecla | No modo de combate |
|---|---|
| 1 2 3 Q E R C V | skills 1 a 8 |
| Botão direito | skill 9; com escudo na outra mão, é o escudo, e o lugar da barra mostra o escudo |
| Botões laterais | também soltam a 2 e a 3 |
| Z X 4 5 | usam as casas 2 a 5 da hotbar: um toque bebe ou come, e a arma volta sozinha |
| F | usa bloco ou criatura: baú, porta, NPC |
| Roda do mouse, 6 a 9, largar, trocar de mão | não fazem nada |

O H liga e desliga o modo. O I abre o inventário dentro e fora dele. Fora do modo as teclas são as do Minecraft. Tudo se troca em Opções > Controles.

**Regras do item rápido**
- Esquivar ou soltar uma skill no meio do gole desiste, e o item fica. Skill em recarga não atrapalha o gole.
- O clique de ataque não desiste. No meio de um golpe, o toque espera até 15 ticks pelo fim dele.
- O tempo de beber e a recarga da poção não mudaram.

**Como foi feito**
- As teclas são `KeyMapping` do mod (`FightKeys`), que dividem a letra com as do Minecraft. No modo de combate o mod gasta o clique antes do jogo
  (`silenceSharedKeys`). O menu de Controles pinta de vermelho as letras divididas: é esperado.
- O item rápido (`ClientQuickUse`) é o uso de item do jogo com a casa escolhida por um instante. O servidor só passou a deixar beber e comer no modo.
- **Prova:** `python -m forge lab foto teclas_luta` aperta cada tecla no cliente de verdade e confere no cliente e no servidor (20 conferências).

**Ficou para depois**
- O bot do laboratório ainda paga o tempo antigo de sair e voltar ao modo para beber; ele fica um pouco pior que um jogador.
- Alt como lugar de skill em classe sem esquiva: seria o décimo lugar. Com os pares o Mago cabe em nove, então espera a página de teclas (T4).
- Colher com o F trocando a ferramenta sozinho: T4.

### T2. Duas skills por tecla (2026-12-30)
**Para o jogador**
- K, aba Skills: a barra tem duas fileiras, **Primeira** e **Segunda**. Arrasta-se da árvore ou de um lugar para o outro; os dois trocam.
- Em cima de cada lugar da barra de luta, à direita, fica a **outra** skill da tecla, pequena; escura enquanto recarrega.
- A tecla **acende** com moldura dourada e o ícone do estado quando a skill que ela mostra aproveita o estado do alvo e sairia agora (recarga e mana).
- Mouse num lugar vazio da segunda fileira: a dica lista o que combina com a primeira, e a árvore apaga o resto. Arrastando, os lugares que combinam
  ficam com moldura dourada.
- Skill aprendida entra sozinha só na primeira fileira. A segunda é sempre escolha do jogador.

**Como foi feito**
- São 18 lugares (`ClassDefinition.SKILL_PLACES`): 0 a 8 as primeiras, 9 a 17 as segundas. No save, `bar` e `bar_second` (`SkillProgress`).
- A regra da tecla mora no cliente (`ClientSkillState.shown`), e o pedido leva o lugar que o jogador viu. O servidor não adivinha.
- **O que a skill deixa e aproveita sai do JSON dela** (`SkillTraits`: elemento dos golpes, estado, molhado, prender, `combo`) cruzado com as reações.
  Skill nova acende sem ninguém escrever nada. O que está dentro de uma condição (`if`) não conta.
- O alvo é `ClientTarget`: na mira até 24 blocos; sem ninguém, o último acertado nos últimos 5 s.
- GM: `/oldstories skill second <tecla> [id]`; `/oldstories skill tree` mostra o que cada skill deixa e aproveita.
- **Prova:** `python -m forge lab foto duas_skills`. O que foi lido do JSON bate com os textos de combinação escritos à mão nas duas árvores (24 skills), e mais
  20 conferências no cliente de verdade: a troca, as cargas, segurar, sem mana, o acender, o save e o arrastar.

**Ainda não**
- O ícone do Atordoado foi feito depois (T3) e ainda não foi visto no jogo aberto.
- Em janela pequena (interface de 240 de altura) as abas da janela do K ficam cortadas em cima. Já era assim; some com o caderno (T4).

### T3. Forja da interface (2026-12-30, aprovada)
| Prévia | O que mostra |
|---|---|
| [personagem](referencias/interface/pecas/personagem.png), [atributos](referencias/interface/pecas/atributos.png), [teclas](referencias/interface/pecas/teclas.png), [luta](referencias/interface/pecas/luta.png) | as telas montadas, em 1080p |
| [notebook](referencias/interface/pecas/notebook.png) | a tela do personagem em 1366×768, tamanho real |
| [papel](referencias/interface/pecas/papel.png), [metal](referencias/interface/pecas/metal.png), [letra](referencias/interface/pecas/letra.png) | cada peça em cada estado |

**Como foi feito** (`art/forge/gui/pecas/`)
- Cada peça é um sprite no formato que o próprio Minecraft estica (`.mcmeta` com `nine_slice` ou `tile`): botão, lugar e ficha servem em qualquer tamanho sem
  código nosso. O livro aberto é uma imagem só.
- **A prévia lê o mesmo pacote que o jogo vai ler** (`art/forge/out/gui/pecas/pack/`: sprites, fonte e `layout.json`). O aprovado é o que entra; a T4 só instala.
- Papel, couro, aço e latão são pintados por altura e luz, com a paleta da barra do Campeão no metal.
- **A letra de texto** é nossa: serifada, com minúscula e acento, na mesma linha de base do letreiro. O comando confere que ela cobre todos os textos do jogo
  em português e inglês, e avisa o que faltar.
- Símbolos são brancos, e o código pinta: o mesmo desenho serve no papel e no metal.

**Os números das prévias são de exemplo**, e as telas são montadas em Python: tamanho de texto comprido, mouse e arrastar só se provam na T4.

**Junto veio** o ícone do Atordoado (`art/forge/pixel/items/effect_stunned.py`), que faltava para a tecla acesa.

### T4. O caderno e o fim dos modos (2026-12-30)
Fotos do jogo: [mochila](referencias/interface/jogo/mochila.png), [atributos](referencias/interface/jogo/atributos.png),
[teclas](referencias/interface/jogo/teclas.png), [baú](referencias/interface/jogo/bau.png).

**Para o jogador**
| Tecla | Abre |
|---|---|
| Tab | o caderno, na última página |
| I, K, J, O | mochila, skills, diário, ofícios |
| fita lateral | personagem, skills, teclas, diário, ofícios |

- **Personagem e mochila:** o modelo gira com o mouse, e a peça da mochila debaixo do mouse aparece no corpo antes de vestir. Arrastar ou clicar leva; o botão
  direito faz a ação escrita na ficha (equipar, tirar, usar, dividir, guardar); Z X 4 5 em cima de um item o põe naquele lugar do cinto.
- **Baú:** abre na página direita, com "Pegar tudo".
- **Teclas:** as skills se arrastam para as teclas, e o botão direito tira. Clicar na letra troca a tecla; se ela já era de outra, as duas trocam. Andar, pular e
  atacar não se perdem.
- **Alt:** nas classes que não esquivam é a 10ª skill.
- **Sem modos:** o jogador está sempre pronto para lutar. Colher põe a ferramenta certa na mão e devolve a arma. O H só existe no criativo e no lote.
- Pegar do chão põe cada coisa no lugar dela: arma na mão vazia, comida e poção no cinto, ferramenta nas ferramentas, o resto na mochila.

**Saiu junto com o inventário do Minecraft**
- A grade de fabricar 2×2. A bancada continua.
- A lista de jogadores do Tab: só volta para quem puser as duas em teclas diferentes.
- Os avisos de receita nova e de tutorial.

**Como foi feito**
- Os papéis dos lugares são do servidor (`player/Places`): 0 mão direita, 1 a 4 cinto, 5 a 8 ferramentas, 9 a 35 mochila. O que cair num lugar que não é dele
  volta para a mochila; sem espaço, espera, e nunca vai para o chão.
- As telas moram em `client/notebook/`. `NotebookScreen` é a folha, as fitas, a escala inteira e as áreas de clique; `BagScreen` e `KeysScreen` são as páginas.
  Todas leem `interface/layout.json`, o mesmo da prévia.
- São 20 lugares de skill (`ClassDefinition.SKILL_PLACES`): 0 a 9 as primeiras, 10 a 19 as segundas. O save não mudou de formato.
- **Prova:** `python -m forge lab foto lugares,caderno,pagina_teclas,teclas_luta,duas_skills`, clicando e arrastando no cliente de verdade.

**Ainda não**
- Amuleto e anéis aparecem fechados: o jogo não tem nenhum (5.2).
- A vara de pesca tem lugar nas ferramentas, e a pesca ainda não usa.

### T5. A HUD de luta (2026-12-30)
Fotos do jogo: [luta](referencias/interface/jogo/luta.png), [Mago](referencias/interface/jogo/luta_mago.png),
[chefe](referencias/interface/jogo/chefe.png), [vida baixa](referencias/interface/jogo/vida_baixa.png), [oficina](referencias/interface/jogo/oficina.png).

**Para o jogador**
| Onde | O que mostra |
|---|---|
| Embaixo da mira | o arco do fôlego, só quando não está cheio, e vermelho quando não dá para esquivar; a barra do que está em curso (conjurar, segurar, beber); a tecla de usar com o verbo ("F Falar") |
| Em cima da placa | a vida, com o rastro do que acabou de perder e o escudo continuando a vida; à direita o que a classe gasta, mana ou fôlego; em cima da vida, os estados do próprio jogador, com moldura vermelha nos ruins e o tempo escorrendo |
| A placa | 9 casas no Guerreiro, 10 no Mago; recarga em número grande, brilho quando volta, cargas em pinos na lateral |
| Ao lado | o cinto, com a recarga da poção em segundos |
| Beiradas da tela | vermelhas abaixo de 35% da vida, mais fortes quanto menos resta |
| No alvo | o estado se lê no corpo (tabela abaixo); nenhum ícone emoldurado em cima dele |

- **Saiu da luta:** nível, experiência e pontos. Fora de luta por 10 s e com ponto para gastar, aparece a tecla do caderno com um lacre.
- **Construindo ou na oficina** a mesma placa mostra os nove lugares da mão. A hotbar do Minecraft só existe no criativo.
- **Missões** no canto direito, na letra do caderno; somem enquanto há um chefe na tela. O aluguel da forja e o painel da oficina ganharam o mesmo metal.
- O chat fica em cima das barras. Os recados do jogo ("sem mana", "precisa de uma picareta") e o nome do item que vem à mão (só fora da luta) têm
  cada um a sua linha no meio, na nossa letra.

**Os estados no corpo do mob** ([foto](referencias/interface/jogo/estados.png)). A primeira versão da T5 punha os ícones em cima do mob, cada um na sua
moldura; o usuário achou horrível, e com razão: o corpo já contava quase tudo.

| Estado | Como se lê |
|---|---|
| Molhado, Enlameado, Queimando, Rachado, No ar, Desequilibrado, Provocado | como antes: pinga, está sujo, pega fogo, a pele racha, vento nos pés, riscos na cintura, coroa vermelha |
| Atordoado | o Redemoinho em miniatura rodando em cima da cabeça |
| Sangrando | sangue respingado no corpo e gotas que escorrem e caem |
| Armadura rachada | o único ícone: a couraça partida, solta em cima da cabeça, sem moldura nem fundo |

- Módulo `art/forge/fx/skills/weapon_states.py`; ícone `art/forge/pixel/items/effect_armor_crack.py`. O estado pede o ícone solto com `"icon": true` no
  `status_fx/<id>.json`; `tint.film` é o pó entre as manchas (0 no sangue).
- As bolinhas de poção do Minecraft saíram desses três: o corpo já diz.
- **Prova:** `python -m forge lab foto estados`.

**Como foi feito**
- `HudSheet` é a folha de 960x540 presa ao alto, ao meio ou ao pé da janela, na mesma escala inteira do caderno: a escala de interface do Minecraft não
  muda o tamanho da HUD.
- `SkillBarHud` (placa, casas, cinto), `StatsHud` (vida, gasto, estados, ar, beiradas), `AimHud` (o que fica embaixo da mira), `UsePrompt` (o verbo),
  `NoticeHud` (o recado e o nome do item).
- A barra da direita é escolhida pelo que as skills da barra gastam: nenhuma classe está escrita no código.
- O medidor de golpe do Minecraft embaixo da mira foi desligado: ele media a espada do jogo, não a nossa.
- **Prova:** `python -m forge lab foto hud,hud_mago`.

**Ainda não**
- Sangrando não tem ícone: no próprio jogador ele aparece no corpo, não na fila de estados em cima da vida.

### T6. As outras telas (2026-12-30)
Fotos do jogo: [skills](referencias/interface/jogo/skills.png), [diário](referencias/interface/jogo/diario.png), [contrato](referencias/interface/jogo/contrato.png), [ofícios](referencias/interface/jogo/oficios.png),
[loja](referencias/interface/jogo/loja.png), [conversa](referencias/interface/jogo/conversa.png), [cartaz](referencias/interface/jogo/cartaz.png), [morte](referencias/interface/jogo/caiu.png), [ferraria](referencias/interface/jogo/ferraria.png).

**Para o jogador**
| Tela | O que faz |
|---|---|
| **Skills** (K) | a árvore a tinta, com as teclas embaixo. O + do nó gasta o ponto; a skill se arrasta da árvore para a tecla. A página da direita mostra a skill debaixo do mouse, com o que muda no próximo rank |
| **Diário** (J) | as quests à esquerda e, embaixo, os contratos como os cartazes arrancados do quadro. Abertas, Concluídas e Facções nas abas. Um contrato abre na página da direita, com Desistir |
| **Ofícios** (O, tecla nova) | a coleta numa página e o ofício na outra: nível, o que cada nível abre, receitas e ligas |
| **Loja** | o livro-caixa: à esquerda o que se vende e o que se compra, à direita a conta. Compras e vendas na mesma conta, quantidade digitada, Máx, Vender tudo, e quanto sobra antes de fechar |
| **Conversa** | refeita em 2026-12-31: a câmera vai até quem fala, com o mundo desfocado atrás e as respostas à direita ([CONVERSA.md](CONVERSA.md)). Antes era uma tira de papel no pé da tela |
| **Cartaz da parede** | o mesmo cartaz de perto, com o que pede, quem recebe e o que paga |
| **Morte** | uma página arrancada com o que derrubou o jogador, Levantar e Sair. Os botões demoram 1 s: quem morre clicando não levanta sem querer |
| **Mini-jogos da ferraria** | os alvos da passada, a tecla do mergulho e o ângulo do rebolo no metal da HUD |

**Saiu**
- A janela de abas do K (Personagem, Skills), o diário antigo com a aba Ofícios e a lista de fala com botões do Minecraft.
- Nenhuma tela do mod usa mais botão do Minecraft. Continuam dele: opções, pausa, criativo e as bancadas que ele já tinha (fabricar, fornalha).

**Como foi feito**
- `client/ui/SheetScreen` é a folha de 960x540 de que saem o caderno, a loja, a conversa, o cartaz e a morte; `TextColumn` é a coluna de texto que mede,
  rola e quebra; `PosterNote` é o cartaz com o que se escreve ao lado, usado no diário e na parede.
- `SkillPage` guarda o arrastar para as teclas, que a página de Skills e a de Teclas dividem.
- O ícone do ofício vem do JSON (`profession/<id>.json`, `icon`). Sem esse campo, o caderno mostra um livro. O prêmio do cartaz vai em peças (moedas, experiência, itens), e o nome de
  quem recebe também: a tela é que monta.
- Protocolo 30: cliente e servidor atualizam juntos.
- **Prova:** `python -m forge lab foto telas`. Os mini-jogos foram conferidos só no desenho, com a passada, o mergulho e o rebolo ligados pelo laboratório.
