# Ficha: Bancada de montagem (`assembly_bench`)

> Status: ficha e forma aprovadas em 2026-11-28; instalado no mesmo dia, aguarda o teste no jogo. Avisos do QA aceitos:
> passa de um bloco (2 de largura) e 81 elementos. Etapa O3 de `docs/OFICIOS_FERRARIA.md`.
> **Peça incompleta de propósito:** o uso fica para a O4 e a O5: ver "Voltar nesta peça".

## Conceito
- **Uma frase:** a bancada comprida do armeiro, de pranchas grossas, com uma morsa de perna numa quina, uma manta
  de couro no meio onde a lâmina deita e os punções da marca na outra ponta.
- **O que é e para que serve:** onde lâmina, guarda e cabo viram arma e onde entra a marca do ferreiro (spec 8.6).
- **De quem é e de onde vem:** o ferreiro da vila, Reino central. Feita na vila, riscada e oleada de anos de uso.
- **Investimento (em palavras):** de ofício: carvalho escuro com cavilhas, ferro batido, couro gasto. Sem latão e
  sem enfeite.
- **Referências:** `quench_barrel`, `forge_bellows` e `grindstone_wheel` (mesmo carvalho e mesmo ferro da oficina),
  `ale_tun` (peça de 2 blocos sem Java), `wooden_railing` e `wall_lantern` (piso de qualidade). Itens que um dia
  vão em cima: `short_sword`, `sword_guard`, `sword_grip`, `workpiece`.

## Como é visto no jogo
- **Trabalhando:** a 1 a 3 blocos, de pé, olhando para baixo, pela frente. O tampo é o que o jogador olha.
- **Da porta e do terreiro:** a 4 a 12 blocos, de frente e de três quartos, de dia e de noite. De longe a morsa tem
  que dizer "ferreiro", não "mesa".

## Forma
- **Tipo da forja:** `shape`, face `floor`, `k=2`, 2 blocos de largura (como o `ale_tun`, sem Java).
- **Silhueta escolhida:** "Prancha de armeiro": tampo grosso e comprido sobre dois pares de pés pesados, vazado
  embaixo, com a **morsa de perna** saindo na quina da frente, à esquerda de quem olha: mordentes acima do tampo,
  fuso com alavanca atravessada e a haste de ferro descendo até o chão.
- **Ponto focal:** a manta de couro no meio do tampo, a área mais clara e lisa, emoldurada pela madeira escura.
- **Onde vai o detalhe:** (1) a morsa (mordentes, fuso, alavanca com bolas na ponta, haste); (2) o tampo: duas
  pranchas com junta funda, cintas de ferro nas pontas, riscos de lima e a manta com a borda costurada;
  (3) o canto da marca: toco de madeira com 3 ou 4 punções de aço fincados e a marreta pequena deitada ao lado.
- **Embaixo:** travessa e prateleira baixa com tiras de couro enroladas e um pano dobrado: pouco e quieto.
- **Área livre:** o miolo do tampo (a manta, cerca de 18 × 8 px) não tem nada em cima: na O5 as partes aparecem ali.
- **Medidas (alvo):** 31 px de comprimento, 12 a 13 px de fundo; tampo com o topo a cerca de 13 px e 2,5 px de
  espessura; mordentes até cerca de 16 px. Nada sai das duas casas, nem para a frente (o tampo recua para a morsa
  caber).
- **Orientação:** o jogador fica na frente (`facing`). O bloco posto é o da direita de quem olha; a peça cresce
  para a esquerda.
- **Orçamento:** até ~80 elementos; textura 128.
- **Colisão e contorno:** uma caixa só (`collision_box`). Não senta, não dá luz. Só no chão.
- **Limite conhecido (sem Java de multibloco):** a segunda casa é ar para o jogo: o contorno só é mirado pela casa
  do bloco posto, e dá para pôr um bloco dentro da outra metade.

## Cor e material
- **Materiais:** `wood` (tampo, pés, toco), `leather` (manta, tiras), `metal_forged` (morsa, cintas, punções,
  marreta), pano.
- **Rampas:** carvalho da oficina (o tampo um tom mais claro que os pés, gasto onde se trabalha); ferro do barril;
  couro castanho claro e fosco; o aço batido (cabeça dos punções, face dos mordentes) é o único metal claro.
  `quantize="lab"`.
- **Brilho:** nenhum. **Animação:** nenhuma.
- **Evitar:** parecer a `tavern_table` ou a mesa de ferraria vanilla; tampo cheio de tralha; morsa pequena que lê
  como puxador; manta que lê como toalha ou almofada; ferramenta ou espada pintada fixa no tampo (confunde com as
  partes que vão aparecer na O5).

## Motor
- Nenhuma lacuna prevista e nenhum Java novo: `shape` com `collision_box` já existe.

## Voltar nesta peça (O4 e O5)
**O4:** [x] ligado ao núcleo (braseiro) a até 4 blocos e contado como estação da oficina (2026-11-29). Ainda sem clique; o direito de uso entra com ele, na O5. O nível de equipamento na nota é da O6.

**O5:**
- [ ] Mostrar lâmina, guarda e cabo em cima da manta (block entity).
- [ ] Tela de montagem com três encaixes e o resultado; calcular a nota e gravar a marca do ferreiro.
- [ ] Gesto de montar e de bater o punção; sons.
- [ ] Rever se a segunda casa precisa virar multibloco de verdade (clique e bloco dentro da peça).

## Regras de jogo
- Nesta etapa é decorativa.

## Lang
- pt-br: Bancada de montagem · en: Assembly bench

## Teste no jogo
`/give @s oldstories:assembly_bench`; os quatro `facing` (a peça cresce para a esquerda); contorno e colisão nas
duas metades; de cima a 1 a 3 blocos e a 6 e 12 blocos, de dia e de noite; ao lado do braseiro, da bigorna, do
barril, do rebolo e da `tavern_table`; encostada na parede e num canto.
