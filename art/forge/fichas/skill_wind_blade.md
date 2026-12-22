# Ficha: Lâmina de Vento (`wind_blade`), C5 da reforma do Mago

> Status: rascunho 2026-12-22 (a skill foi escolhida pelo agente, a pedido do usuário; conceito e números vêm de
> `docs/CLASSES_MAGO.md` 6.1 e da proposta da C3) | 1ª prévia 2026-12-22: som reprovado ("péssimo"), lâmina a melhorar |
> 2ª: "rajada" foi o melhor som, mas metálico e sem vento; os outros "chicote ou tapa"; faltou vento no visual |
> 3ª prévia aprovada (som `ventania`) | **instalada 2026-12-22**, aguarda teste no jogo

## Conceito
- **Uma frase:** uma **meia-lua de ar comprimido**, deitada e afiada, sai da mão e corta a fila inteira de inimigos,
  com as duas pontas riscando o ar atrás dela.
- **Quem conjura:** Mago (nó `wind_blade` da árvore, pede Projétil Arcano 1; no rank 5 abre o Redemoinho).
- **Elemento e fantasia:** ar. Não é energia: não acende o lugar. Branco-acinzentado com sombra verde-musgo pálida
  (água é azul-petróleo, arcano é lilás). Só o fio brilha, para se ler de noite.
- **Papel em combate:** o maior alcance da árvore, dano baixo, recarga curta. Pune fila e mob que fica longe.
- **Momento-assinatura:** a meia-lua atravessando o primeiro mob sem parar, com um risco horizontal no corpo dele.

## Jogo (o `skill()`), por rank (números da C3)

| Rank | Dano (% do Poder Mágico) | Mana | Recarga | Alcance | Marco |
|---|---|---|---|---|---|
| 1 | 40 | 7 | 1,5 s | 12 | — |
| 2 | 44 | 7 | 1,5 s | 13 | — |
| 3 | 48 | 8 | 1,5 s | 14 | empurra de leve (`knockback` 0,5) |
| 4 | 49 | 8 | 1,5 s | 15 | — |
| 5 | 52 | 8 | 1,5 s | 16 | não perde dano ao atravessar (antes: −20% por alvo) |

- **Alvo:** projétil reto na mira, 1,1 bloco/tick, sai da mão, instantâneo. Atravessa 3 alvos e para no 4º.
- **Largura:** 1,5 bloco. O projétil acerta ~0,3 bloco além do corpo do mob: a ponta que encosta é a que acerta.
- **Incêndio** (Queimando + ar): o elemento já é `wind`; a reação existe (`fx/skills/wildfire.py`); quem põe fogo será a Bola de Fogo.

## Linha do tempo
| Fase | Ticks | Jogo | Visual | Som |
|---|---|---|---|---|
| disparo | 0 | projétil nasce | `wind_blade_cast`: leque de ar deitado na mão | disparo |
| voo | 0 a 11 (rank 1) | — | `wind_blade_flight`: a lâmina abre em 3 ticks; lua crescente, ar correndo do fio para trás, arcos de esteira, riscos das pontas, palha | nenhum (dura meio segundo) |
| atravessa | tick do acerto | dano, segue | `wind_blade_pierce`: risco horizontal e o corte continua num arco para a frente | corte |
| acerto final | tick do acerto | dano | `wind_blade_impact`: risco, disco de ar, poeira | corte e sopro |
| fim do alcance | tick 11+ | some | a lâmina alarga e se desfaz (5 ticks) | — |

## Visual
- **Essential:** folha, cunha e fio no voo; risco, arco e disco nos acertos.
- **Vento em volta** (3ª prévia): cinco correntes compridas atrás da lâmina, volutas (traço que corre e se enrola), pó do
  chão, jato na mão.
- **Enfeite:** ar correndo, esteira, riscos das pontas, palha, poeira.
- Tudo no acerto é deitado, no plano da lâmina.
- **Ícone:** `skill_wind_blade` (lua crescente com correntes), moldura `vento`.

## Som
Receita `airblade` (rajada: enche em 20 a 110 ms, passa por meio segundo; sem estalo, baque ou metal) com gravações do
Breeze. Aprovado: `ventania`, a gravação com o nosso vento por cima (`SONS`).

## Java (escrito 2026-12-22, passa no `javac`; sem teste no jogo)
1. `"knockback"` no projétil: empurrão a mais no alvo, no sentido do voo (rank 3). Padrão 0.
2. `"pierce_falloff"` no projétil: fração do dano perdida a cada alvo atravessado (0,2; 0 no rank 5). Padrão 0.
3. O mob não larga quem o feriu: `docs/CLASSES_MAGO.md` 6.3.
