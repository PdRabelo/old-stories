# Ficha: Bigorna do Reino (`kingdom_anvil`), versão da oficina "Ponte"

> Status: **ficha e forma aprovadas em 2026-11-28**; instalada, Java sem compilar, aguarda o teste no jogo.
>
> Desvios na forma: um aro só por cepo (dois liam como barril), com raízes cortadas no pé; o chifre vai até x = 13
> (`collision_box` de -4 a 21); 53 elementos. **Aprovado com a forma:** o selo passa a ter só o martelo
> (martelo cruzado com tenaz em 12 x 7 texels lia como um X); paleta de 48 para 96 cores (com 48, as marcas de
> martelo da mesa saíam alaranjadas; o aviso de cores do QA é aceito por isso). Redesenho completo para a ferraria nova (O3/O4 de
> `docs/OFICIOS_FERRARIA.md`). A versão anterior ("cepo cintado", 16 px, só decoração) foi aprovada e instalada em
> 2026-11-28 sem teste no jogo; sai do mod, com cópia em `art/forge/out/block/_installed_before_v3/kingdom_anvil_cepo/`
> (e no git). Estudo de silhueta aprovado: opção C do estudo de 2026-11-28 (A "dois chifres" e B "touro" descartadas).

## Conceito
- **Uma frase:** bigorna de mesa longa, de ferro preto-azulado, apoiada em dois pés com um vão no meio, sobre dois
  cepos de carvalho cintados de ferro, com um selo de latão do mestre na frente.
- **O que é e para que serve:** o centro da etapa de martelar. A peça quente deita sobre a mesa, o jogador martela
  (O5) e as faíscas saltam dali. É o bloco onde o mini-jogo de ritmo acontece.
- **De quem é e de onde vem:** do ferreiro de vila do Reino central. Peça de trabalho, herdada, bem cuidada.
- **Investimento (em palavras):** de ofício, um degrau acima do "cuidado": ferro e carvalho, forma própria (o vão),
  e **uma** cor quente só, o latão do selo. Sem brasão, sem magia.
- **Afinidade e lore:** nenhuma. O ferro é o `FERRO_FORJA` do lote de itens da ferraria, para a bigorna, o martelo e
  a tenaz parecerem do mesmo fogo.
- **Referências:** a versão anterior (cepo, chifre, furos na mesa); `forge_hearth` ("Cratera") e `forge_bellows` (a
  oficina inteira tem que ler como uma família); `ale_tun` (peça maior que o bloco com `collision_box`).

## Como é visto no jogo
- **Trabalhando:** de pé, de cima, a 1–2 blocos. A mesa e a peça quente precisam ler com contraste: **a mesa não
  pode ser quase branca** (no estudo a lâmina quente sumia no aço claro); o ponto de batida, desenhado por cima
  pelo cliente na O5, precisa de fundo escuro e neutro.
- **Da porta e do terreiro:** a 4–12 blocos, de dia e à luz do braseiro. O vão entre os pés é o que diz
  "bigorna" de longe, junto com o chifre.
- **Perspectivas que importam:** de frente (o perfil com o vão e o chifre), de três quartos e de cima (a mesa).

## Forma
- **Tipo da forja:** `shape`, só a face `floor`, quatro direções. **Passa do bloco**: ver "Tamanho".
- **Silhueta escolhida:** "Ponte". De baixo para cima: dois cepos de carvalho esquadrejados, afastados, com uma
  viga que os trava por baixo do vão; sobre cada um um pé de ferro (base, perna que sobe estreitando, joelho); os
  dois pés se juntam numa cintura sob a mesa; a mesa é longa e plana, com o chifre afinando em degraus para um lado
  e um talão curto, com o furo quadrado da forja, para o outro. De frente vê-se o vão entre os pés, de lado só um
  corpo.
- **Ponto focal:** a mesa (topo polido do talão até o chifre) e o selo de latão na frente (só o martelo).
- **Onde vai o detalhe:** (1) o perfil: vão, degraus do chifre, lábio do talão; (2) o topo da mesa: faixa polida onde
  bate o martelo, furo quadrado e furo redondo no talão (pequenos, a 4 e 5 px, nunca onde a peça pousa); (3) o selo
  de latão com o martelo de perfil; (4) os cepos: casca, aros com rebites, topo cortado com anéis.
- **Tamanho e orçamento:** `k=2`. Eixo comprido em X (chifre para +X, talão para -X), frente para o norte (-Z).
  Ferro de ponta a ponta: 24 px (x de -12 a 12), largura da mesa 7 px, altura total 16 px (cepo 6,5 + pé 4,5 + corpo
  5). `collision_box` em x de -4 a 20, y de 0 a 16, z de 0,5 a 15,5 (a bigorna sai 4 px de cada lado do bloco; o
  vizinho pode ser posto ali, a sobreposição é só visual). Alvo de até 60 elementos.
- **Peça:** face `floor`; o chão segura os cepos, que seguram os pés, que seguram a mesa. Colisão ligada, contorno numa
  caixa só (`outline="bounds"`). Sem luz e sem assento. Nada de martelo encostado: o martelo é item na mão (lote de
  itens da ferraria).

### Lugar da peça em obra (o que o bloco mostra)
- **Pouso:** mesa, y = 16, centro em x = -1, z = 0; o eixo da peça deita em X (a ponta da lâmina para o chifre);
  cabe uma peça de até 14 px (x de -8 a 6), à direita dos furos do talão. A pose (posição, escala, giro) fica no
  `META` e vai para o JSON, não no Java.
- **Estágios e calor:** o desenho vem do item `workpiece` (4 estágios, em outra ficha). O calor (vermelho a branco)
  é pintado por cima na O4/O5; esta etapa mostra o item como ele é.

## Cor e material
- **Materiais:** `metal_forged` na bigorna (rampa `FERRO_FORJA`); `bark` e `end_grain` nos cepos; ferro quente e
  gasto (`HOOP`) nos aros, mais quente que o corpo para não fundir com a casca; latão (`BRASS`) só no selo.
- **Rampas:** ferro preto-azulado com bordas gastas mais claras; **topo da mesa em aço médio** (L abaixo do da
  versão anterior), com a faixa polida de 2 a 3 px de aço claro só no meio. Carvalho escuro, café, topo cortado um
  tom acima. Latão gasto, com o relevo do selo em tom mais escuro.
- **Brilho:** nenhum no bloco. O brilho é da peça e do braseiro.
- **Animação:** nenhuma de textura. Faíscas são partículas (ver Regras).
- **Evitar:** bigorna da vanilla (cinza, simétrica, sem vão); ferro e casca no mesmo tom; mesa clara demais; latão
  espalhado (é um selo); martelo apoiado (compete com o do jogador); vão tão estreito que lê como um bloco só.

## Regras de jogo (Java mínimo, sem compilar até o teste)
Classe nova `AnvilBlock` (um `ShapeBlock` com `BlockEntity` que segura 1 item), registrada pelo `ModBlocks` quando a
linha de `oldstories_blocks.json` tem `anvil` (como o `motion` do fole). Tudo configurável em JSON.

- **Pôr a peça:** clique direito com um item da tag `oldstories:anvil_workable` e a mesa vazia: pousa 1 (sai da
  mão). Hoje a tag lista `oldstories:workpiece` (opcional) e `minecraft:iron_ingot`, só para testar.
- **Tirar a peça:** clique direito de mão vazia. Só peça fria: quente queima (O4). Com a tenaz pega e pousa,
  quente ou fria.
- **Pancada de teste:** clique direito com um item da tag `oldstories:forge_hammers` (hoje `smith_hammer`) com peça
  na mesa: som metálico e faíscas no ponto de pouso, com um intervalo mínimo. Não mexe na peça: forma, tensão e
  notas são da O5.
- **Desenho da peça:** o cliente desenha o item deitado na mesa (renderer de BlockEntity), com a pose do `META`.
- **Persistência:** o item salva no NBT do bloco e sai junto se o bloco for tirado do mundo (loot table).
- **O4 (2026-11-29):** só funciona ligada a um braseiro e com direito de uso; a peça quente brilha na mesa.
- **O que ainda não faz:** anel e notas de batida, câmera travada. É da O5 e vai ler o mesmo BlockEntity.
- **JSON do bloco** (`META["anvil"]`, vai para `oldstories_blocks.json`): pouso (`x`, `y`, `z`, giro, escala), tags,
  som e `pitch`, partículas e quantidade, intervalo mínimo entre pancadas em ticks.

## Lang
- pt-br: Bigorna do Reino · en: Kingdom anvil
- Mensagens (a confirmar no jogo): "Não cabe na bigorna." (item errado), "Está quente demais. Use a tenaz." (O4).

## Teste no jogo
Criativo para pôr nas quatro direções; ver a 2, 4, 8 e 16 blocos, de dia e à noite; colisão e contorno (a mesa
passa 4 px do bloco de cada lado); duas lado a lado em fila e em frente; `/give` do `iron_ingot` e do
`smith_hammer`: pousar, tirar, pancada (som e faísca); reiniciar o servidor com a peça na mesa; na ferraria da mesa,
o papel `bigorna` passa a usar este bloco.
