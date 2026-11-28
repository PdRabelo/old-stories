# Ficha: <Nome> (`<id>`)

> Status: rascunho | aprovada em <data> | prévia aprovada em <data> | instalada em <data> | testada no jogo em <data>

## Conceito
- **Uma frase:**
- **Quem conjura:** classe / sem dono (só comando) — **barra:** sim (qual posição) | não
- **Elemento e fantasia:**
- **Papel em combate:**
- **Momento-assinatura:** o quadro que o jogador vai lembrar.
- **Referências:** caminhos das imagens/GIFs e o que se tira de cada uma.

## Jogo (o `skill()`)
- **Custo e recarga:** mana/stamina, `cooldown_ticks`.
- **Alvo:** tipo, alcance, raio, altura do cilindro.
- **Afeta:** quem (regra de afetar padrão: jogador não fere jogador nem NPC) e o que cada evento faz.
- **Números** (ponto de partida; o usuário ajusta no JSON): dano base e por atributo, tipo de dano
  (`bypasses_cooldown` se acerta mais de 2× por segundo), `hit_interval`, status (id, chance, ticks, nível), puxão.
- **Terreno** (só Elementalista): fonte, escala, o que muda por nível. Nunca dano.

## Linha do tempo
Todos os ticks são constantes do `CONST`. Tick 0 de cada fase = início dela.

| Fase | Ticks | Jogo (eventos) | Visual (camadas) | Som |
|---|---|---|---|---|
| telegrafia | | — | círculo/área exata | |
| conjuração | | | no conjurador | |
| chegada | tick N | dano de impacto | clarão, tremor | estouro |
| sustentação | | a cada N ticks | laço visual (`sustain`) | laço |
| cauda | | — | saída | cauda |

## Visual
- **Camadas `essential`** (a leitura que nunca some em qualidade baixa):
- **Camadas de enfeite** (somem primeiro):
- **Cor e luz:** paleta, o que é somado (brilha) e o que é translúcido (luz do mundo).
- **Texturas e sprites novos:**
- **Orçamento:** pico de partículas vivas esperado (aviso acima de 2000 por instância).
- **Avisos aceitos de propósito:** (ex.: "1 transição forte de clarão na chegada"; justificar).

## Som
| Som | Receita / estilo | Categoria | Quando toca | Variantes |
|---|---|---|---|---|

Sons do vanilla em camada (pelo nome, com tom e volume):

## Lacunas do motor
O que a skill pediria e o motor não tem (Java novo, decisão do usuário).

## Teste no jogo
O que esperar em cada fase, com segundos, e o que conferir (área lida, dano no quadro do impacto, regra de afetar,
qualidade baixa, reduzir clarões, tremor 0, dois clientes).
