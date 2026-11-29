# Ficha: Fole de ferreiro (`forge_bellows`)

> Status: aprovada em 2026-11-28 | forma aprovada em 2026-11-28 | instalado em 2026-11-28 (sem loop, bombeado por clique), falta compilar e testar no jogo (94 elementos, acima dos ~60 previstos)

## Conceito
- **Uma frase:** um fole grande de oficina, em forma de gota, com o bico no braseiro, bombeado à mão.
- **O que é e para que serve:** o objeto assinatura da ferraria; diz "aqui mora um ferreiro" antes de qualquer NPC.
- **De quem é e de onde vem:** ferreiro da vila do Reino; feito na própria vila, gasto de uso.
- **Investimento (em palavras):** de ofício: carvalho, couro e ferro, com tachas prendendo o couro. Sem latão e sem
  enfeite.
- **Referências:** `docs/VITRINE_1_BLOCOS.md` §3.1 (ficha da vitrine); `block/blocks/ale_keg.py` (peça `shape` em
  `k=2` sobre cavalete).

## Como é visto no jogo
- **Onde e de que distância:** em cima da lareira de pedra, ao lado do braseiro, sob a coifa; a uns 6 blocos,
  visto pela boca da oficina, quase sempre **de lado** (na ferraria atual o bico aponta para oeste).
- **Perspectivas que importam:** de lado e de três quartos, dia e noite; de perto; item no inventário.

## Forma
- **Tipo da forja:** `shape`, face `floor`, `k=2`, **com partes móveis** (novo, ver "Animação").
- **Silhueta escolhida:** gota em cavalete. De lado, uma cunha: fina e fechada no bico, aberta atrás, com a
  sanfona em dentes entre as duas tábuas. De cima, a gota.
- **Ponto focal:** o couro da sanfona, mais claro e quente que as tábuas escuras, com os vincos marcados.
- **Onde vai o detalhe:** os vincos do couro; a borda das tábuas com tachas; a ponta do bico com a braçadeira.
- **Tamanho e orçamento:** um bloco; o bico pode avançar até 2 px no bloco da frente (o braseiro). Altura máxima de
  16 px com o fole todo aberto, porque há coifa em cima. Até ~60 elementos.
- **Partes:**
  - parado: cavalete baixo, tábua de baixo, charneira e bico de ferro;
  - móvel: tábua de cima com a alça, e a sanfona em 4 ou 5 gomos que abrem em leque a partir do bico.
- **Colisão e contorno:** com colisão, uma caixa só (`outline="bounds"`). Não senta, não dá luz.

## Cor e material
- **Materiais:** `wood` (tábuas e cavalete de carvalho escuro), `leather` (sanfona), `metal_forged` (bico,
  braçadeiras e tachas).
- **Rampas:** carvalho escuro (`WOOD_DARK`, um tom acima nas bordas gastas); couro castanho-avermelhado em RGB
  explícito; ferro preto-azulado com bordas claras. `quantize="lab"` se o couro fundir com a madeira.
- **Brilho:** nenhum; quem brilha é o braseiro.
- **Evitar:** sanfona lisa (vira caixa), couro no mesmo tom da madeira, tábuas retangulares (vira baú).

## Animação (pede Java novo)

**Movimento:** a tábua de cima gira na charneira, junto do bico, e os gomos do couro giram a mesma charneira, cada
um uma fração do ângulo. Assim a sanfona abre e fecha em leque, sem esticar textura.

**Ritmo (mudado em 2026-11-28, etapa O3 de `docs/OFICIOS_FERRARIA.md`: acabou o loop):** parado, fica todo aberto
(28°). Cada clique direito é uma bombeada: sopra em 20 ticks (até 6°) e reenche em 30. Clicado enquanto reenche, dá
um sopro curto, proporcional ao quanto estava aberto (mais rápido e mais baixo); durante o sopro o clique não faz
nada. A ordem é sopro e depois reenchimento, para o sopro responder ao clique. Tempos, ângulos e som em
`META["motion"]` (mudar pede reinstalar e reabrir o jogo). O som é provisório (vanilla). Desde a O4 (2026-11-29) a
bombeada pede braseiro a até 4 blocos e direito de uso, sobe o calor e solta faísca no ninho (cinza sem carvão ou
com o fogo apagado).

**Na forja (genérico, serve a outra peça móvel):**
- `META["motion"]` na peça: pivô, eixo, ângulo mínimo, máximo e de repouso, fração por parte, ciclo.
- O arquivo desenha o corpo parado e as partes móveis em separado; o install grava um modelo por parte e o campo
  `motion` em `oldstories_blocks.json`.
- O item no inventário usa o fole inteiro na pose de repouso (28°, todo aberto).
- O cartão ganha os quadros fechado, meio e aberto, e o QA confere a altura no ângulo máximo.

**No Java (eu escrevo, você compila e testa):**
- `AnimatedShapeBlock`: o `ShapeBlock` com `BlockEntity`; o corpo parado continua sendo modelo comum do bloco.
- `AnimatedPieceBlockEntity`: guarda só o último acionamento; não salva nem roda por tick.
- `AnimatedPieceRenderer`: no cliente, desenha cada parte girada no ângulo do momento, com a luz do bloco.
- Registro: o `ModBlocks` usa a classe nova quando a linha do JSON tem `motion`; o `OldStoriesClient` registra o
  renderizador e os modelos das partes.

**Limites:** as partes móveis têm sombreamento um pouco diferente do corpo parado. A colisão não acompanha o
movimento. O olho da mesa (`worldgen`) lê só o modelo do bloco: preciso ensiná-lo a somar as partes em repouso,
senão a prévia mostra o fole sem a tampa.

## Lang
- pt-br: Fole de ferreiro · en: Forge bellows

## Teste no jogo
- `/give @s oldstories:forge_bellows`; pôr nas 4 direções; ver de lado, de três quartos, de perto e a 8 blocos, de
  dia e de noite.
- Parado, não se mexe. Clicar: sopra e reenche, sem frestas na charneira nem partes tremendo. Clicar durante o
  reenchimento: sopro curto, mais baixo, sem salto na tampa. Vale com a mão vazia, com item e em aventura.
- Sair e voltar ao mundo, e afastar até descarregar o chunk: o fole volta parado e aberto, e ainda bombeia.
- Contorno, colisão e item (inventário, mão, chão, moldura).
- Na ferraria: bico no braseiro e nada atravessando a coifa.
