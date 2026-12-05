# Ficha: as peças da ferraria em 3D (O5b-5)

> **2026-12-05 (O8-1):** sem tensão, a peça em obra perdeu as variantes de trinca: ficam os 4 estágios em 3D.

Revisão O5b da ferraria (docs/OFICIOS_FERRARIA.md seções 19 e 20). O usuário pediu para fazer tudo e testar no fim,
então as duas paradas da skill (ficha e forma) ficaram para o teste no jogo.

- **Para que serve:** a peça que pousa no ninho do braseiro, na bigorna e na bancada deixa de ser um ícone chapado
  deitado e vira um objeto de verdade. O ícone continua no inventário e na moldura (`held3d`, `separate_transforms`;
  o 3D sai no contexto `NONE` que os renderizadores usam).
- **Peças:**
  - `workpiece` (peça em obra): 4 estágios (barra, alongada, lâmina bruta, lâmina) × 3 de trincas, em pé (+Y) com a
    espiga embaixo; carepa preta nas faces largas da peça crua, sulco na lâmina, trincas em zigue-zague com um lume de
    metal vivo. Família `blade`; `head` e `plate` ganham arte quando tiverem receita.
  - `crucible` (cadinho): pote em três anéis abrindo para cima, borda queimada, bico na frente; boca vazia escura,
    torrões de minério passando da borda, ou metal líquido com brilho (o estado 3, escória, desenha como derretido).
  - `veiled_iron_ingot`: trapézio de lingote em ferro escuro azulado com veios ciano que pulsam e brilham.
  - O lingote de ferro do jogo base não tem 3D próprio: no apoio ele aparece como a barra da peça em obra (tag
    `oldstories:smith_bar_stand_in`).
- **Pouso** (`client/render/SmithPieceRender`): tags `oldstories:smith_upright` (cadinho, em pé, 2× a escala do
  ícone) e `oldstories:smith_lying_3d` (peça e lingote velado, deitados na diagonal do ícone).
- **Braseiro:** o ninho (a cratera) agora é desenhado em todo bloco da fileira, não só na ponta.
- **Ver no jogo:** escala e altura do pouso foram calculadas, não vistas; o calor ainda não muda a cor do 3D (a peça
  quente só ganha luz cheia).
