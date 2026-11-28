# Ficha: Bigorna do Reino (`kingdom_anvil`)

> Status: aprovada em 2026-11-28 | forma aprovada em 2026-11-28 | instalado em 2026-11-28 (falta o teste no jogo)
>
> Desvios: altura de 16,5 px; o pé alargado virou raízes soltas (o aro inteiro lia como um terceiro cinto); os dois
> furos da mesa são quadrados de tamanhos diferentes (o redondo lia como cruz); fendas de secagem e queimados no
> topo do cepo. 57 elementos.

## Conceito
- **Uma frase:** bigorna de ferro escuro, de chifre longo, sobre um cepo de tronco cintado de ferro, com o martelo
  encostado no cepo.
- **O que é e para que serve:** o centro da oficina da ferraria. Só objeto: decora e colide, sem interação.
- **De quem é e de onde vem:** do ferreiro de vila do Reino central. Peça de trabalho, velha e bem cuidada.
- **Investimento (em palavras):** de ofício. Ferro e madeira, sem brasão. Os detalhes são de ferreiro: o furo
  quadrado e o redondo na mesa, e os rebites nos aros.
- **Afinidade e lore:** nenhuma.
- **Referências:** `docs/VITRINE_1_BLOCOS.md` §3.1; papel `bigorna` em `worldgen/mesa/obra/kit.py` (hoje usa a
  vanilla). Ponto de partida de código: `blocks/ale_keg.py` (`shape` de chão com várias partes).

## Como é visto no jogo
- **Onde e de que distância:** no chão da oficina aberta, a 4–10 blocos, de dia e à luz do braseiro.
- **Perspectivas que importam:** de lado (o perfil com o chifre), de três quartos e de cima para baixo (a altura
  do jogador mostra a mesa).

## Forma
- **Tipo da forja:** `shape`, só a face `floor`, quatro direções.
- **Silhueta escolhida:** "cepo cintado". De baixo para cima: cepo grosso, quase redondo, com casca e um pouco mais
  largo no pé; pé da bigorna largo; cintura estreita; mesa comprida. O chifre afina em degraus para um lado e o
  talão quadrado sai curto para o outro.
- **Ponto focal:** o topo polido da mesa e a ponta do chifre, onde o ferro bate e brilha. É o claro mais forte da
  peça, contra o corpo quase preto.
- **Onde vai o detalhe:** (1) o perfil da bigorna: chifre em degraus, degrau entre chifre e mesa, talão com os
  furos; (2) o cepo: casca, anéis na ponta cortada, dois aros com rebites, marcas de queimado no topo; (3) o
  martelo: cabeça de ferro no chão e cabo de madeira clara apoiado no cepo.
- **Tamanho e orçamento:** `k=2`. Eixo comprido em X: a frente da peça (norte) é o lado com o martelo, e quem olha
  de frente vê o perfil. Altura total de uns 15–16 px (cepo 7, ferro 8–9), mais alta que a leitura da vanilla.
  Comprimento do ferro de ponta a ponta: 16 px, sem passar do bloco, para duas lado a lado não tremerem. Alvo de
  até 60 elementos.
- **Peça:** face `floor`; o chão segura o cepo, o cepo segura a bigorna, e o martelo toca o chão e o cepo.
  Colisão ligada, contorno numa caixa só (`outline="bounds"`). Sem luz e sem assento.

## Cor e material
- **Materiais:** `metal_forged` no ferro; `bark` e `end_grain` no cepo (`parts.log` ou aduelas e `lid`); madeira
  clara no cabo.
- **Rampas:** ferro preto-azulado da paleta do Reino com bordas gastas mais claras; a mesa vai até quase o branco
  frio. Cepo de carvalho escuro, café, com o topo cortado um tom acima. Cabo cor de mel. Aros num ferro um tom
  acima do corpo e mais quente, para não se fundirem com a casca.
- **Brilho:** nenhum. O foco de luz da oficina é o braseiro.
- **Animação:** nenhuma.
- **Evitar:** a silhueta da vanilla (cinza médio, simétrica, sem chifre); ferro e casca no mesmo tom, que viram
  uma mancha escura (a peça mais arriscada neste ponto); martelo em pé, que funde com o cepo; enfeite ou latão.

## Regras de jogo
Só decoração. Nenhum Java novo (tipo `shape` que já existe).

## Lang
- pt-br: Bigorna do Reino · en: Kingdom anvil

## Teste no jogo
Criativo para pôr nas quatro direções; ver a 4, 8 e 16 blocos, de dia e à noite; colisão e contorno; duas lado a
lado; na ferraria da mesa, o papel `bigorna` passa a usar este bloco.
