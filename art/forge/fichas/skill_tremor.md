# Ficha: Tremor (`tremor`)

> Status: aprovada em 2026-11-27 | instalada em 2026-11-27 (migração V2, seção 11) | aguardando teste no jogo
> Aviso aceito: área visual da crista (2,4) > raio da zona (1,5): é poeira; a área se lê pela onda de 3 de largura.

## Conceito
- **Uma frase:** o Elementalista bate o pé e uma onda de terra corre à frente dele em linha, rachando o chão e
  jogando para cima quem estiver no caminho.
- **Quem conjura:** Elementalista — **barra:** sim, 4ª posição (já está lá; id mantido, decisão 14).
- **Elemento e fantasia:** terra; "o chão obedece".
- **Papel em combate:** dano em linha + controle curto (joga para cima, interrompe a investida de um grupo).
  Golpe de terra: em alvo Molhado vira Lamaçal (reação `mud`, continua valendo).
- **Momento-assinatura:** a fileira de chão que estoura para cima correndo à frente, rápida (10 blocos em meio
  segundo), deixando um rastro de rachadura que assenta.
- **Referências:** o Tremor de hoje (`magic/Tremors.java`: blocos falsos que sobem 0,7, param e descem, uma fileira
  por tick, 8 fileiras de 3 de largura, começando 1,5 à frente).

## Jogo (o `skill()`) — igual ao de hoje, no formato V2
- **Custo e recarga:** 30 de mana, 240 ticks. Conjuração 20 ticks (1 s), interrompível.
- **Alvo:** `self`; a zona nasce aos pés e anda reto na direção da mira do começo da conjuração.
- **Onda:** zona de raio 1,5 (faixa de 3 de largura), 1 bloco/tick, 10 ticks; parede ou buraco fundo: para ali
  (`blocked: end`).
- **Dano:** 10 + 2 por INT, uma vez por alvo por onda (`hit_interval` maior que a onda), elemento terra (reação do
  lamaçal), tipo `oldstories:spell`. Do tick 2 ao 9 (a faixa começa ~0,5 à frente, alcance ~10,5; hoje 1,5 a 9,5 +
  meia largura).
- **Jogada para cima:** 0,45 para cima + 0,2 para a frente, **uma vez por alvo** (ver lacuna 1).
- **Afeta:** regra padrão (não fere jogador nem NPC; criativo nunca).
- **Terreno:** nenhum (decisão 8 fica para a mecânica do Elementalista).

## Linha do tempo
| Fase | Ticks | Jogo | Visual | Som |
|---|---|---|---|---|
| conjuração | 0–19 | — | poeira e pedrinhas tremendo no chão **ao longo do caminho** (telegrafia em linha, visível a todos); terra subindo pelas pernas do conjurador | ronco grave crescendo |
| batida | ativa 0 | zona nasce aos pés | estouro de terra nos pés, tremor de câmera curto | pancada no chão |
| onda | ativa 0–9 | dano 2–9 (uma vez), jogada para cima | crista de onda correndo 1 bloco/tick: os blocos reais do chão (modelo de verdade, alinhados na grade, 3 de largura) sobem ~0,6 com leve tombo e voltam; poeira da cor do chão, pedrinhas, rachadura que fica ~2 s; tremor leve perto da crista | estrondo rolando que anda com a onda, estalos de pedra |
| cauda | ~40 ticks | — | rachaduras assentando, poeira baixando | — |

## Visual
- **Essential:** a onda de blocos (é a leitura da faixa) e a rachadura.
- **Enfeite:** poeira, pedrinhas, terra nas pernas.
- **Cor e luz:** tudo translúcido com a luz do mundo (terra não brilha); cor tirada do chão (`ground_tint`;
  a onda é o próprio bloco).
- **Orçamento:** baixo (< 600 partículas vivas no pico).

## Som
| Som | Receita / estilo | Categoria | Quando | Variantes |
|---|---|---|---|---|
| `tremor_charge` | `impact_heavy`/rumble grave | sustain | conjuração (laço) | 2 |
| `tremor_slam` | `impact_heavy` | impact | batida | 4 |
| `tremor_roll` | `debris` + ronco | impact | onda, a cada 2 fileiras | 4 |
Vanilla por cima: `block.rooted_dirt.break` (tom 0,6) nas fileiras, como hoje.

## Lacunas do motor
1. **Empurrão uma vez por alvo e para a frente** (aprovado): `push`/`pull` ganham `hit_interval` (o mesmo controle
   por alvo do `damage`) e `forward` (curva, soma a direção da skill). Java pequeno e genérico.
2. **Camada nova `ground_wave`** (proposta, em resposta ao "parece bloco genérico, não o chão real"): o cliente
   desenha **o modelo de verdade do bloco do chão** de cada coluna (o mesmo desenho do bloco no mundo: textura de
   cada face, topo da grama com a cor do bioma, luz do lugar), alinhado na grade, subindo e descendo como uma
   **crista de onda** que corre: cada coluna sobe ~0,6 quando a crista passa, com um leve tombo para a frente, e
   volta. A planta de cima (grama alta, flor) sobe junto. Embaixo da coluna erguida aparece a lateral do próprio
   bloco, como se o chão fosse empurrado de baixo. Poeira da cor do chão na base e rachadura que fica ~2 s. Um
   pacote só (o caminho é calculado no cliente pela mesma velocidade do `CONST`), sem entidade de bloco falso.
   Espelho na simulação Python para a prévia.

## Teste no jogo
Elementalista com a barra, mobs em fila a 3–9 blocos: conjuração de 1 s com o caminho tremendo; batida; onda
correndo 10 blocos em meio segundo, chão estourando e rachando; cada mob na faixa leva um golpe e sobe ~1 bloco uma
vez. Parede a 4 blocos: a onda para nela. Alvo Molhado: vira Lamaçal. Você na faixa: nada.
