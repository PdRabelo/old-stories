# Ficha: Bola de Fogo (`fireball`), C5 da reforma do Mago

> Status: **instalada 2026-12-22**, com ícone, som e Java (compila; JSON lido pelo codec do jogo em todos os ranks); aguarda
> teste no jogo. Ficha, Java, visual e som aprovados pelo usuário.
>
> **Mudança pedida na 1ª prévia (2026-12-22), vale sobre o texto abaixo:** a bola é fogo puro, sem casca, rachadura nem cacos (a
> rocha incandescente é do Meteoro, skill futura do Elementalista); o fogo é o da Ira de Thor (labareda aditiva em focos), sem
> línguas 2D; nenhum som com estalos ("ovo no óleo"), inclusive o laço do Queimando. Ícone: a esfera de fogo de lado, com cauda, sem pedra.

## Conceito
- **Uma frase:** uma brasa pesada sobe da mão em arco, pinga fogo no caminho, cai onde você mirou e deixa o chão em chamas.
- **Quem conjura:** Mago (nó `fireball` da árvore, já posto; pede Projétil Arcano 1). Barra montada pelo jogador.
- **Elemento e fantasia:** fogo. É pedra em brasa com fogo em volta, não uma esfera de luz: casca escura rachada, miolo claro
  nas rachaduras, línguas para trás. Mesma paleta do Incêndio e do Queimando.
- **Papel em combate:** artilharia. Área pequena, passa por cima da linha de frente e de muro baixo; prepara o Incêndio.
- **Momento-assinatura:** a brasa no alto do arco, pingando fogo, e o círculo no chão acendendo embaixo dela.
- **Referências:** nenhuma; conceito da entrevista e `docs/CLASSES_MAGO.md` 6.1.

## Jogo (o `skill()`), por rank

| Rank | Estouro (% do Poder Mágico) | Queimando (%/s, 4 s) | Mana | Raio | Chão em chamas | Marco |
|---|---|---|---|---|---|---|
| 1 | 90 | 8 | 16 | 2,0 | 3 s | — |
| 2 | 97 | 9 | 17 | 2,25 | 3 s | — |
| 3 | 104 | 10 | 19 | 2,5 | **5 s** | o chão queima por mais tempo |
| 4 | 106 | 10 | 20 | 2,75 | 5 s | — |
| 5 | 111 | 11 | 22 | 3,0 | 5 s | **quem pisa no chão pega Queimando** |

- **Fixos:** conjuração 0,75 s (dano interrompe), recarga 5 s, alcance 12 blocos.
- **Chão:** 4% do Poder Mágico por segundo em quem está dentro, em todos os ranks.
- **Mira:** o ponto trava quando a bola sai. Mirando além de 12 blocos, ela cai no chão a 12.
- **Voo:** 10 ticks de perto a 16 ticks a 12 blocos; o topo do arco vai de 1 a 3 blocos acima da reta. Bateu em mob ou bloco
  no caminho, estoura ali. Teto baixo: o arco se achata em vez de bater no teto.
- **Afeta:** regra padrão (não fere jogador, NPC nem quem conjurou). Não põe fogo em bloco.
- **Tipos de dano:** estouro `oldstories:spell`; chão `oldstories:burn` (sem empurrão, a cada 20 ticks por alvo).
- **Na conta da C3**, o dano do chão (com o alvo parado dentro) soma no máximo 6% na luta de 60 s nos níveis 10 a 20; o regime
  não muda. A Bola fica em 20 a 25% do dano com um alvo e ~30% com três.

## Linha do tempo

| Fase | Ticks | Jogo | Visual | Som |
|---|---|---|---|---|
| conjuração | 0 a 15 | interrompível | `fireball_cast`: a brasa cresce acima da mão, puxando fagulhas para dentro | brasa enchendo, grave |
| saída | 0 | trava o alvo, o projétil nasce | sopro de fogo na mão; o círculo nasce no chão | sopro grave |
| voo | 10 a 16 | bate no caminho = estoura ali | `fireball_flight`: a brasa gira, fita de fogo, pingos que caem, fumaça; `fireball_mark`: círculo do raio exato que se enche até a queda | crepitar baixo |
| queda | 0 | estouro, Queimando 4 s | `fireball_impact`: clarão curto, coroa de fogo que abre até a borda, lascas de brasa, fumaça, tremor leve | baque surdo com rugido |
| chão | 0 a 60 (100 no rank 3+) | 4% a cada 20 ticks; rank 5 põe Queimando | `fireball_ground`: chão chamuscado, brasas nas rachaduras, línguas baixas espalhadas; pulsa no tick do dano | laço de brasa, baixo |
| cauda | +15 | — | as línguas morrem, sobra fumaça e a mancha | some |

## Visual
- **`essential`:** a brasa e a fita no voo; o círculo; a coroa e o clarão na queda; a mancha e as línguas no chão.
- **Enfeite:** pingos, fagulhas, fumaça, lascas.
- **Cor e luz:** fogo é somado ou aceso; casca da brasa, chamuscado e fumaça são translúcidos com a luz do mundo.
- **Fogo no chão espalhado pela área, nunca em anel:** anel de fogo lê como proteção (lição do Queimando).
- **Texturas novas:** casca da brasa rachada, círculo de brasa, chão chamuscado com rachaduras. O resto vem do Incêndio.
- **Orçamento:** abaixo de 400 partículas vivas na queda.
- **Aviso aceito:** uma transição de clarão na queda.
- **Ícone:** `skill_fireball`, feito pela `/forja-item` depois da prévia aprovada.

## Som
| Som | Receita | Quando toca |
|---|---|---|
| `fireball_charge` | `fire_roar`, curto e crescente | conjuração |
| `fireball_shot` | `fire_roar` com sopro | saída |
| `fireball_impact` | `impact_heavy` + `fire_roar` | queda |
| `fireball_ground` | `fire_crackle`, laço | chão |

Nada sintético de "míssil": sem assobio que desliza de tom (reprovado nas armas como desenho animado).

## Lacunas do motor (Java novo, genérico, em JSON)
1. **Projétil em arco:** `"arc"` no evento `projectile` (tempo de voo e altura do topo, perto e longe).
2. **Fase `land`:** começa quando o projétil cai e tem como alvo o ponto da queda. Estouro e chão ficam nela, na mesma skill,
   e os ranks continuam valendo.
3. **`"lock": "release"`** no alvo: a mira trava ao soltar, e a telegrafia fica do disparo até a queda.

O padrão de cada um mantém as outras skills como estão. Confiro com `javac`; o jogo é o usuário quem testa.

## Teste no jogo
A escrever na instalação: arco por cima de um muro de 2 blocos, teto baixo, mob no caminho, círculo batendo com a área,
Queimando → Lâmina de Vento → Incêndio, chão no rank 1 e no rank 5, qualidade baixa, clarões reduzidos.
