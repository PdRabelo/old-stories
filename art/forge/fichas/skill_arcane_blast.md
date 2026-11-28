# Ficha: Explosão Arcana (`arcane_blast`)

> Status: aprovada em 2026-11-27 | prévia aprovada em 2026-11-27 | instalada em 2026-11-27 (migração V2) | aguardando teste no jogo | refeita do zero na V2: **muda de projétil para pulso em volta do conjurador** (id mantido, decisão 14)

> Desvios da prévia: o eco vem no tick **12** (não 10): a janela de invulnerabilidade do jogo é de 10 ticks e o `spell`
> comum só acerta de novo depois dela. Visual em três efeitos (`cast`, `pulse`, `echo`): o QA exige um efeito no
> tick de cada dano, então o eco é um evento `fx` próprio. Anéis são a borda do decalque (`rim`), não textura que escala.

## Conceito
- **Uma frase:** o Mago desenha um círculo arcano aos pés e o detona em dois tempos: um **pulso** de luz afasta o
  enxame, e um **eco** volta e o junta de novo no centro.
- **Quem conjura:** Mago (e Elementalista, que herda a barra) — **barra:** sim, 2ª posição do Mago (já está lá).
- **Elemento e fantasia:** arcano, "poder bruto, frágil": luz e geometria somadas (círculo, anéis, runas), nada de
  terra nem água. Mesma paleta do Projétil Arcano (`#9be3d6` claro, `#4fb0b3` corpo, `#2a6f7f` fundo, miolo `#eafffb`).
- **Papel em combate:** primeira skill de área do jogo, de early game, para lidar com enxame. Dano baixo, empurrão
  leve, **não é arma de matar, é de respirar**. Decisão que ela cria: recuar na janela entre pulso e eco, ou ficar e
  acertar o aglomerado que o eco junta. Arcano é neutro: não prepara reação.
- **Momento-assinatura:** o anel que abre até a borda e **volta**, com o círculo arcano no chão fechando e
  acendendo no meio.
- **Referências:** a Explosão de hoje (projétil com explosão de raio 3, poeira ciano V1). Mesma família visual do
  Projétil Arcano, mas pesada e larga em vez de nervosa e fina.

## Jogo (o `skill()`)
- **Custo e recarga:** 14 de mana (era 20), 140 ticks (7 s; era 120). Conjuração **10 ticks**, interrompível (era 30).
- **Alvo:** `self`, raio **4** blocos, cilindro de altura 3 centrado nos pés. Não é projétil (o evento `projectile`
  sai da skill).
- **Pulso** (tick 0 da fase ativa): dano 3 + 0,6 por INT, elemento arcano, `indirectMagic`; empurrão para fora
  (`push`, força 0,45 mais forte perto do centro e decaindo até a borda, `lift` 0,1, `max_speed` 0,55), uma vez por alvo.
- **Eco** (tick 10): dano 3 + 0,6 por INT (de novo, uma vez por alvo); puxão para o centro (`pull`, força 0,2 mais
  forte na borda, `max_speed` 0,35, sem `lift`), **sem arremessar ninguém para dentro do conjurador** (a força vai a
  0 perto do centro).
- **Soma:** 6 + 1,2 por INT contra um alvo que fica na área (menos que o Projétil + recarga). O Projétil Arcano dá
  5 + 1,0 por INT por 4 de mana, então a skill vale pela área e pelo controle, não pelo dano por alvo.
- **Afeta:** regra padrão (não fere jogador nem NPC; criativo nunca). O conjurador nunca é empurrado.
- **Status:** nenhum.

## Linha do tempo
Todos os ticks são constantes do `CONST`.

| Fase | Ticks | Jogo | Visual | Som |
|---|---|---|---|---|
| conjuração | 0–9 | — | **telegrafia** (visível a todos): círculo arcano no chão com o raio exato (4), traçando-se em sentido horário e acendendo; runas subindo pelas pernas do conjurador; anel fino na borda que pulsa | zumbido agudo crescendo, curto |
| pulso | ativa 0 | dano 1, empurrão para fora | clarão no centro, **anel de luz** abrindo do centro à borda em ~5 ticks (essential), estilhaços e runas em leque raso, decalque do círculo que acende e gira | estalo cristalino grave + onda |
| entre | ativa 1–9 | — | o círculo no chão continua aceso, pulsando mais rápido; faíscas puxadas para dentro | zumbido que sobe |
| eco | ativa 10 | dano 2, puxão para o centro | **anel de luz** correndo da borda ao centro em ~4 ticks (essential), fecha num clarão menor no centro, estilhaços para dentro | estalo mais agudo, "sucção" curta |
| cauda | recuperação ~8 ticks | — | círculo apaga girando, runas caem, poeira ciano baixa | — |

## Visual
- **Essential:** o círculo de telegrafia (a leitura da área), os dois anéis (pulso e eco) e o decalque no chão.
- **Enfeite:** estilhaços, runas em leque, faíscas puxadas, clarões, poeira.
- **Cor e luz:** tudo **somado** (arcano brilha), poeira translúcida. Sem luz pontual nova além do clarão central.
- **Texturas e sprites novos:** reaproveitar `arcane_core`, `arcane_rune`, `arcane_spark`, `arcane_glyph`; um
  **anel largo** novo (`fx/arcane_ring`, aro fino com marcas) para o decalque dos anéis, e uma variante do círculo
  com raio marcado para a telegrafia (`fx/arcane_circle`).
- **Orçamento:** baixo (< 400 partículas vivas no pico).
- **Avisos aceitos de propósito:** clarão no pulso e no eco (duas transições curtas); sem tremor de tela (skill
  de early game; no máximo uma batida leve a decidir na prévia).

## Som
| Som | Receita / estilo | Categoria | Quando | Variantes |
|---|---|---|---|---|
| `arcane_blast_charge` | receita `arcane`, kind `loop` (mais grave/longo que o do projétil) | sustain | conjuração | 1 |
| `arcane_blast_pulse` | `arcane`, kind `hit` pesado | impact | pulso | 4 |
| `arcane_blast_echo` | `arcane`, kind `shot` com queda de tom | impact | eco | 4 |
Vanilla por cima: `block.amethyst_block.chime` (tom 0,6) no pulso; `entity.experience_orb.pickup` (tom 0,7, baixo) no eco.
A receita `arcane` já existe (usada no Projétil Arcano).

## Lacunas do motor
Nenhuma esperada: `damage`, `push`, `pull`, `fx` em `caster` e telegrafia na conjuração já existem (Tremor).
Dúvida a testar: se o `pull` perto do centro some sem jogar o alvo no conjurador (curva `[[0,0],[0.4,0.1],[1,0.2]]`).
Não precisa de zona viva: o raio vem de `target.radius`, em `shape: "area"`.
Bug conhecido fora desta skill: o Tremor funciona no ar; a Explosão Arcana também deve valer no ar (cilindro de
altura 3 ao redor do conjurador).

## Teste no jogo
1. `/reload`; `/oldstories skill list` mostra `oldstories:arcane_blast (V2)`; `/osfx list` mostra os efeitos.
2. Rodear-se de zumbis/porcos e rodar `/oldstories skill test oldstories:arcane_blast`: 0,5 s de círculo aceso no
   raio 4; pulso: anel sai, mobs afastados e levemente machucados; ~0,5 s depois o eco os junta de novo.
3. Mob a 5 blocos não é afetado; a 3,9, sim. O conjurador não se move.
4. `/osfx play oldstories:arcane_blast_pulse 4 loop 4` para olhar em câmera lenta; `/osfx debug` para o custo.
5. `/osfx qualidade baixa`, `/osfx claroes reduzir`, `/osfx tremor 0`: círculo e anéis continuam legíveis.
6. Na barra do Mago: 14 de mana, 7 s, conjuração interrompida ao levar dano. Dois clientes: mesma leitura.
