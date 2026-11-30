# Ficha: Javali-de-barro (`mud_boar`)

> Status: aprovada em 2026-11-29 | forma aprovada em 2026-11-29 | instalado em 2026-11-29

## Conceito
- **Uma frase:** o javali do brejo, coberto de lama seca, que defende o lamaçal dele correndo em linha reta.
- **Papel:** comum — **nível:** 2
- **Impressão no jogador:** peso. Ele avisa, vem como uma pedra rolando e não consegue fazer curva.
- **Onde vive:** margens de rio, lagoas e brejo da Campina; sozinho ou em dupla.
- **Natureza (GDD §9.1):** Bestial. A lama é a casca que ele ganha ao se espojar, sem magia.
- **Lore:** só um animal.
- **Referências:** nenhuma imagem.
- **Lição:** sair de lado. A investida trava a direção quando começa; quem anda para o lado escapa e bate nele
  enquanto ele freia. Recuar em linha reta não adianta.

## Forma
- **Plano de corpo e tamanho:** quadrúpede. Cernelha ~16 px (1 bloco), anca ~12 px, ~30 px do focinho à anca,
  ~13 px de largura nos ombros. Hitbox 1,0 × 1,1.
- **Silhueta:** uma **cunha**. Cupim alto sobre os ombros, lombo que desce até uma anca estreita, cabeça comprida e
  baixa que continua a linha do corpo, quase encostando no chão na ponta.
- **Proporções:** a cabeça tem cerca de um terço do comprimento. Pernas curtas, mas finas e articuladas abaixo de um
  tronco pesado, com cascos fendidos. Não pode parecer o porco do Minecraft: nada de corpo em caixa nem de focinho
  curto.
- **Ponto focal:** olhos pequenos, cor de âmbar, no fundo de uma testa escura e funda, com as duas presas de marfim
  curvando para cima logo abaixo. As presas são a parte mais clara do bicho.
- **Onde vai o detalhe:** (1) cabeça: focinho em cunha com disco achatado e narinas fundas, sobrancelha pesada,
  mandíbula, presas maiores de baixo e menores de cima, orelhas peludas em ponta; (2) cupim: placas de lama rachada em
  peças separadas, sobrepostas como telhas, com cerdas saindo pelas frestas; (3) pernas: escápula, joelho, jarrete
  marcado, boleto, cascos partidos em dois e esporões.
- **Elementos marcantes:** placas de barro; crina curta de cerdas em cards, do alto da testa ao meio das costas;
  torrões pendurados na barriga; rabo fino com tufo.
- **Orçamento:** ~150 a 190 cubos (pernas de 1,5 a 3,5 px), ~40 ossos, k=2.

## Cor
- **Rampas:** cor livre. Couro e cerdas derivados de Terra e Tinta (marrom quase preto, croma baixo). Lama seca
  derivada de Terra e Pergaminho (ocre acinzentado, fosco, mais clara que o couro). Presas em Pergaminho. Disco do
  focinho em um rosado pardo apagado.
- **Gradiente:** lama úmida e escura nas pernas e na barriga; seca, clara e rachada no alto do cupim.
- **Variantes:** três sorteadas ao nascer: barro claro (base), barro avermelhado e lama escura com um pouco de limo.
- **Brilho:** nenhum.
- **Evitar:** placas que pareçam tijolos ou escamas regulares; barro tão claro que dispute com as presas; rosa de porco.

## Articulações
Anca e peito separados; pescoço curto; cabeça, mandíbula, disco do focinho, 2 orelhas; crina em 3 trechos (para
eriçar); 3 grupos de placas e torrões (para sacudir); 4 patas com 4 ossos; rabo em 3.

## Animações
| Nome | Duração | O que acontece |
|---|---|---|
| idle | 4,0 s, loop | respira fundo, fuça o chão, bate uma orelha, abana o rabo fino |
| walk | ~1,0 s, loop | passo pesado de quatro tempos, cabeça baixa balançando de leve |
| run | ~0,55 s, loop | trote curto e socado, o cupim sobe e desce |
| charge | 2,4 s | raspa o chão duas vezes com a pata da frente, bufa, baixa a cabeça e recua o peso; dispara em galope rente ao chão; freia derrapando de traseira, sacode a cabeça e se recompõe |
| gore | 0,9 s | abaixa a cabeça de lado, dá um tranco para cima com as presas e volta |
| hurt | 0,5 s | encolhe o ombro, guincha, sacode a lama |

## Comportamento (territorial)
Hostil, mas com percepção curta (10 blocos): dá para contornar o lamaçal. Quem foge além disso é deixado em paz.

## Ataques
| Ataque | Preparação | Impacto | Recuperação | Alcance (blocos) | Dano | Telegrafia | Efeitos |
|---|---|---|---|---|---|---|---|
| charge | 1,0 s | de 1,0 a 1,5 s (ticks 20 a 30), um acerto só | 0,9 s freando | de 3 a 7; corre ~6; arco 60° | 10 | raspa o chão (terra voa e há som a cada raspada), bufo alto e cabeça baixa | corre em linha reta, empurra forte; recarga de 6 s |
| gore | 0,45 s | 0,45 s (tick 9) | até 0,9 s | até 1,0; arco 100° | 7 | cabeça baixa e um ronco curto | joga o jogador um pouco para o alto |

- **Direção travada:** o javali gira para o jogador durante a preparação e para de girar quando a corrida começa
  (tick 20). O impacto de cada golpe é uma constante única no script, usada na animação e no JSON.
- **Janela para revidar:** os ~0,9 s da freada mais a pausa depois do golpe.
- Habilidades (`MobAbilities`): nenhuma.

## Java
**Nada novo.** A investida usa os empurrões (`lunges`) que o motor já tem.
- Fica de fora: atordoar ao bater em parede ou árvore (pediria código novo).
- Sons de javali no parado, na dor e na morte dependem do bloco `sounds` que o lobo (outra sessão) vai criar. Se ele
  estiver pronto na hora da instalação, o javali usa os sons de porco e de hoglin em tom grave; senão, fica sem por
  enquanto e os sons dos ataques já funcionam.

## Atributos e drops
- Vida 60, dano 7 (a investida multiplica para 10), defesa 2, velocidade 0,27, alcance de perseguição 10.
- XP 24. Sem moedas (é um animal).
- Drops: carne de porco crua (80%, 1 a 2), couro (40%, 1).

## Spawn
Sugestão: zonas nas margens e no brejo, `max_mobs` 2, recarga de 60 s. Só gravar no save com autorização.

## Bestiário
O javali-de-barro passa a manhã se espojando no brejo, e a lama seca no lombo dele até virar casca. Não vai atrás de
ninguém, mas não divide o lamaçal. Quando raspa o chão com a pata, já escolheu a direção da corrida: quem sabe disso
dá um passo para o lado.

## O que mudou na construção
- **Cubos:** 265 (previsto 150 a 190): a casca é um mosaico de placas poligonais montadas em tiras.
- **Sons:** o bloco `sounds` do lobo ficou pronto a tempo, então o javali usa porco grave, e hoglin na dor e na morte.
- **Som da raspada:** o ataque só tem um som, no começo (o bufo bravo de hoglin). As raspadas têm terra voando, sem som
  próprio, porque as partículas do JSON não tocam som.

## Ajuste de combate (2026-11-29, aguarda compilar e testar)
- A investida causa dano do tick 22 ao 34 (um acerto só, `once`; arco 80°).
- Depois da chifrada, com a investida carregada, ele recua até ~4 blocos e investe (`spacing`).
