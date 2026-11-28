# Ficha: Drusas do Véu (`veil_druse_small`, `veil_druse`, `veil_druse_large`, `veil_druse_giant`)

> Status: aprovada em 2026-11-28 | forma aprovada em 2026-11-28 | instalado em 2026-11-28 (Java conferido só com
> `javac`; aguarda compilar e testar no jogo)

## Conceito
- **Uma frase:** quartzo do Véu em pontas de bisel, grosso e assimétrico, agarrado por pedra escura da caverna.
- **O que é e para que serve:** ponto de coleta de cristal do Véu em quatro tamanhos; quanto maior, mais rende,
  mais demora a colher e a renascer. Substitui a drusa atual, que não lia como minério (palitos, "mamadeira").
- **De quem é e de onde vem:** natural, das cavernas de cristal sob as montanhas (GDD, bioma das cavernas).
- **Investimento (em palavras):** cresce com o tamanho. A pequena é um broto discreto; a gigante é um achado, o
  ponto de referência da câmara onde está.
- **Referências:** imagem do usuário (2026-11-28: cristais grossos, hierarquia clara, cor saturada; é a meta a
  superar). Estudo aprovado (direção B): `art/forge/out/block/estudo_drusas_tamanhos.png` e o script
  `estudo_tamanhos.py` ao lado (pasta ignorada pelo git).

## Como é visto no jogo
- **Onde e de que distância:** brotando da pedra em cavernas escuras; a grande e a gigante têm de ser
  reconhecidas a 16 blocos ou mais, a pequena a 6.
- **Perspectivas que importam:** de perto na coleta (olho do jogador), a 6 e a 16 blocos, no escuro e com
  tocha, no chão, na parede e no teto.

## Forma
- **Tipo da forja:** `node` (quatro blocos).
- **Silhueta:** um cristal mestre grosso de ponta em bisel (cubo a 45° meio enterrado no topo), satélites
  inclinados (22,5° e 45°) de alturas desencontradas e pedras irregulares agarrando o pé, mais altas nas
  laterais e abertas na frente, com seixos soltos.
- **Ponto focal:** o cristal mestre: o único com o reflexo diagonal forte e o pulso de luz.
- **Onde vai o detalhe:** pontas (quase brancas), arestas claras das faces do mestre, colar de pedra.

| | pequena | média | grande | gigante |
|---|---|---|---|---|
| Id | `veil_druse_small` | `veil_druse` (o atual) | `veil_druse_large` | `veil_druse_giant` |
| Altura | ~6 px | ~12 px | ~20 px | ~31 px (quase 2 blocos) |
| Largura | ~9 px | ~13 px | ~22 px | ~42 px (cerca de 2,5 blocos) |
| Mestre | 3 px | 5 px | 7,5 px | 10,5 px |
| Cristais | 3 | 5 | 7 | 14, com paredões e brotos na pedra |
| Elementos (estudo) | 14 | 21 | 29 | 57 |
| Arranjos (pesos) | 3 (1/1/1) | 3 (2/2/1) | 2 (1/1) | 2 (1/1); fica 1 se o 2º não estiver no mesmo nível |
| Faces | chão, parede, teto | chão, parede, teto | chão, parede | chão |

- Arranjos diferem de verdade: mestre em pé; par de gêmeos; cacho puxado para um lado.
- A gigante tem desenho próprio (três torres, cristais caídos, paredões, brotos), não é a grande ampliada.
- Limite do formato: o modelo cabe em 3×2×3 blocos (−16 a 32 px).
- Parte das pontas inclinadas para a frente é girada, para o bisel não ler como topo reto visto de frente.

## Cor e material
- **Materiais:** `crystal` com pintura própria de lapidação (chapas calmas por face, aresta clara, veios de
  clivagem); `stone` na rocha. A pintura e o colar de pedra são comuns aos quatro: vão para um módulo da
  família (como `block/signs.py`); cada peça só desenha o seu arranjo. A base serve a outros minerais depois.
- **Rampas:** cristal: azul-petróleo fundo no pé → verde-água → quase branco na ponta. Rocha: cinza-arroxeado
  escuro. Mais contraste de pé a topo e entre faces do que no estudo.
- **Brilho:** corpo com luz parcial (as faces continuam distintas no escuro), pontas acesas. Luz do bloco:
  pequena 4, média 6, grande 9, gigante 12.
- **Animação:** pulso lento por dentro do mestre, sempre; satélites parados.
- **Evitar:** cristais finos, listras verticais, corpo em gomos, ponta redonda clara, rocha em bandeja ou em
  anel regular, tudo igualmente aceso (fica chapado).

## Regras de jogo
Todas em JSON (`harvest_node/<id>.json` e loot table). Ferramenta: picareta de coleta, nível 1, nas quatro.

| | pequena | média | grande | gigante |
|---|---|---|---|---|
| Cristal do Véu | 1 | 2–3 | 5–7 | 12–16 |
| Canalização | 30 ticks (1,5 s) | 40 (2 s) | 80 (4 s) | 160 (8 s) |
| XP | 1 | 3 | 6 | 15 |
| Renascimento (ticks) | 3600–6000 | 6000–9000 | 14400–21600 | 36000–54000 |
| Cintilância | `minecraft:glow` | idem | idem | idem |

- Renascimento: raio, hospedeiros, regra de vista e veio como na drusa atual (raio 10, `seen_range` 20,
  `veil_vein_rock` num raio de 6). Cada tamanho renasce em volta da própria âncora, no mesmo tamanho.
- Colisão em todos. Efeito e som da coleta: os atuais (`fx oldstories:veil_druse_harvest`,
  `block.amethyst_cluster.break`); efeito maior para a gigante fica para a forja de efeitos, se pedido.

### Partes (grande e gigante), Java novo aprovado
- Bloco invisível de parte nas casas vizinhas que o desenho ocupa; sobra de poucos pixels não cria parte.
- Clicar em qualquer parte colhe a drusa inteira; contorno e colisão acompanham o desenho; colher ou remover o
  centro apaga as partes (e remover uma parte remove a drusa).
- Só nasce, renasce ou é colocada onde todas as casas estiverem livres.
- A forja escreve as caixas por casa em `oldstories_blocks.json`; o Java não fixa tamanho nenhum.
- Posta por `/setblock` ou pelo worldgen, o centro cria as próprias partes.
- Não é compilado por mim: o usuário compila e testa.

## Fora deste pedido
- Espalhar os tamanhos novos no mundo (sessão de worldgen).
- Outros minerais na mesma base.
- `veil_cluster` e `veil_crystal_vein` (os cristais antigos): apagados em 2026-11-28, a pedido do usuário.
- Afloramento de ferro: não muda.

## Lang
- pt-br: Broto de drusa do Véu · Drusa do Véu · Drusa grande do Véu · Drusa colossal do Véu
- en: Small veil druse · Veil druse · Large veil druse · Colossal veil druse

## Teste no jogo
- `/setblock` de cada id em cada face permitida; os arranjos em posições vizinhas.
- De perto, a 6 e a 16 blocos; no escuro e com tocha; contorno de seleção e colisão.
- Grande e gigante: mirar e colher pelo topo e pelas laterais; tentar atravessar; pôr em espaço apertado.
- Aventura: ferramenta certa, canalização e cancelamento, quantidade colhida, XP, sumir por inteiro (sem parte
  fantasma), renascer (baixar `delay` e `/reload`), não renascer onde não cabe.
- Fechar e reabrir o mundo com uma gigante posta e com renascimento pendente.
