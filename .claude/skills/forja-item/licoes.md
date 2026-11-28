# Lições da forja de itens e blocos

Leia antes da fase 3. Acrescente no fim de cada peça o que aprendeu **e que serve a outras peças** (uma linha
ou duas, com o porquê). Não repita aqui o que já está nos READMEs ou no `RECEITAS.md`. As lições abaixo saíram
do piloto da V3 (2026-11-25 e 26); o detalhe de cada uma está no "Feito" de `docs/FORJA_ITENS_V3.md`.

## Referências de qualidade (piso, não teto)
Peças que o usuário aprovou no jogo. Estude **o que fazem bem**; não copie forma, cor nem script. Se uma peça
nova ficar melhor, o usuário decide trocar a lista: não troque por conta própria.
- **Item simples:** `pixel/items/guild_sword.py` (ícone + 3D): poucos materiais bem pintados, contorno da
  própria cor escurecida, ponto focal onde o contraste cai de fato (a guarda).
- **Item mágico:** `pixel/items/veil_staff_pulse.py`: silhueta "garra" que lê como cajado, não como lança;
  o cristal pulsa na textura (luz de dentro, mais no núcleo que nas facetas), igual no ícone e no 3D.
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
- **Item mágico vivo = pulso na textura** (padrão). O **halo** (cartões aditivos, `veil_staff`) foi reservado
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
