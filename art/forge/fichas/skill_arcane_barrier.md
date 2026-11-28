# Ficha: Barreira Arcana (`arcane_barrier`)

> Status: aprovada em 2026-11-27 | Java escrito (javac ok, não testado) | prévia aprovada em 2026-11-27 | instalada em 2026-11-27 (migração V2) | aguardando teste no jogo | refeita na V2 (id mantido, decisão 14); **exige Java novo** (evento `shield`)

> Ajustes depois da prévia 1 (2026-11-27): a casca segue o **contorno do corpo** (elipse de 0,6 de raio e 2,0 de
> altura, não esfera de 1,1) para o mob de corpo a corpo não entrar nela; alfa baixo e topo macio para não tapar a
> vista em primeira pessoa. Som **discreto**: o arcano estava agudo demais e este dura segundos no jogador. Zumbido novo
> (`arcane` kind `hum`, grave, ~165 Hz, nada acima de 900 Hz, volume 0,12), sem sino ao fechar, tudo mais grave e baixo.

## Conceito
- **Uma frase:** o Mago fecha em volta de si uma casca de luz facetada que absorve dano por alguns segundos; quando o
  dano a quebra, ela **estilhaça** e o pulso dos cacos afasta quem está colado nele.
- **Quem conjura:** Mago (e Elementalista, que herda a barra) — **barra:** sim, 3ª posição do Mago (já está lá).
- **Elemento e fantasia:** arcano, "poder bruto, frágil": o escudo é de vidro de luz. Mesma família visual do
  Projétil e da Explosão Arcana: tudo luz somada, `#9be3d6` claro, `#4fb0b3` corpo, `#2a6f7f` fundo, miolo `#eafffb`.
- **Papel em combate:** a única defensiva do Mago, para ganhar tempo no meio do enxame. Reativa, instantânea. A
  decisão que ela cria: **deixar a casca aguentar até quebrar** (e ganhar o pulso, espaço de respiro) ou **sair dela**
  antes. Se ela só expira, não há pulso. Casa com a Explosão Arcana (as duas afastam mobs, uma por escolha, outra por
  risco).
- **Momento-assinatura:** a casca que treme a cada golpe absorvido e, no último, vira cacos de luz que voam para
  fora.
- **Referências:** o escudo de hoje (`shield_cast` V1, anéis de poeira ciano; a barra do HUD e os números de dano
  absorvido já funcionam e ficam).

## Jogo (o `skill()`)
- **Custo e recarga:** 25 de mana, 300 ticks (15 s), **instantâneo** (como hoje).
- **Escudo:** absorve 20 + 4 por INT por **160 ticks (8 s)** (como hoje), pelo `SkillManager.applyShield`.
- **Pulso ao quebrar** (só se o dano zera o escudo, não ao expirar): empurrão para fora, raio **3** em volta do
  conjurador, força 0,5 caindo até 0,15 na borda, `lift` 0,1, `max_speed` 0,5, **sem dano**. Mesma regra de afetar
  da Explosão Arcana (o conjurador nunca é empurrado, jogador e NPC não são afetados).
- **Reaplicar** com o escudo ligado: substitui (como hoje), sem pulso, e o visual antigo é solto.
- **Afeta:** só o conjurador (jogador). Mob com a skill: fora do escopo (o escudo é do jogador).

## Linha do tempo
Todos os ticks são constantes do `CONST`.

| Fase | Ticks | Jogo | Visual | Som |
|---|---|---|---|---|
| fechar | 0–5 | escudo ligado no tick 0 | `arcane_barrier_shell` (preso ao conjurador): círculo arcano sob os pés abre e some em 5 ticks; **casca** de facetas triangulares fecha de baixo para cima em 5 ticks (essential), runas girando | estalo de cristal subindo + `block.amethyst_block.chime` |
| sustentação | até acabar (≤ 160) | absorve dano | a casca gira devagar, pulsa leve; poucas faíscas lentas; segura até o servidor soltar | zumbido baixo em laço |
| golpe absorvido | a cada dano | número de absorvido (já existe) | `arcane_barrier_hit` (pontual no conjurador): a casca "treme": lampejo da faceta, anel curto, 4 faíscas | estalo curto de cristal |
| quebra | escudo zera | pulso de empurrão (tick 0 da quebra) | `arcane_barrier_break` (pontual): a casca vira **cacos** (estilhaços facetados saindo para fora), anel de luz até o raio 3, clarão curto, poeira ciano | vidro estilhaçando + `block.amethyst_cluster.break` (já toca hoje) |
| expirar | 160 | — | a casca se apaga em ~8 ticks, sem cacos | tinido que cai |

## Visual
- **Essential:** a casca (a leitura de "estou protegido") e o anel do pulso na quebra.
- **Enfeite:** runas, faíscas, círculo dos pés, poeira, lampejos no golpe.
- **Cor e luz:** tudo **somado** (arcano brilha), poeira translúcida. Em primeira pessoa a casca se vê por dentro:
  alfa baixo (≤ 0,25) e faces voltadas para dentro com contorno mais forte que o miolo.
- **Texturas e sprites novos:** `fx/arcane_shell` (malha de facetas triangulares com arestas claras e miolo escuro,
  aditiva), `arcane_shard` (caco angular, sprite); reaproveitar `arcane_rune`, `arcane_spark`, `arcane_glyph`.
- **Orçamento:** baixo (< 120 partículas vivas na sustentação; a casca é malha).
- **Avisos aceitos de propósito:** clarão curto na quebra (1 transição); sem tremor de tela.

## Som
| Som | Receita / estilo | Categoria | Quando | Variantes |
|---|---|---|---|---|
| `arcane_barrier_up` | `arcane` kind `shot` (sobe) | impact | fechar | 4 |
| `arcane_barrier_hum` | `arcane` kind `loop` (grave, baixo) | sustain | sustentação | 1 |
| `arcane_barrier_hit` | `arcane` kind `hit` curto, tom alto | impact | golpe absorvido | 4 |
| `arcane_barrier_shatter` | `arcane` kind `hit` pesado + estilhaço (novo kind `shatter`, só se o `hit` não bastar) | impact | quebra | 4 |
Vanilla por cima: `block.amethyst_block.chime` (tom 0,6) ao fechar; a quebra já toca `block.amethyst_cluster.break`
no servidor hoje (mantém, ou passa ao efeito).

## Lacunas do motor (Java novo, você compila)
1. **Evento `shield`** em `SpellActions` (genérico, serve a outras skills): `{ "type": "shield", "amount": {base,
   per int}, "duration_ticks": 160, "fx": "<casca>", "fx_hit": "<golpe>", "fx_break": "<quebra>", "break_push":
   { "radius", "strength", "lift", "max_speed" } }`. Chama o `SkillManager.applyShield` que já existe.
2. **Estado do visual no `SkillState`**: guardar os ids dos efeitos do escudo. Ganchos no `SkillManager`:
   - ao aplicar (inclusive reaplicar): soltar o visual anterior e tocar a casca presa ao conjurador (como a
     conjuração: `FxNet` + `FxReleasePayload`, segurado até soltar);
   - em `absorbWithShield`, a cada golpe: tocar `fx_hit` no conjurador;
   - ao zerar por dano (`clearShield` por dano): soltar a casca com `stop`, tocar `fx_break` e aplicar o empurrão
     de `break_push` na área, com a `AffectRule`;
   - ao expirar (onde `shieldUntil` vence): soltar a casca com saída suave.
   Escudo antigo (`effect: shield` legado) continua funcionando enquanto não migra tudo.
3. **Dúvida a testar no jogo:** casca em primeira pessoa (faces por dentro). Se atrapalhar a mira, baixo o alfa só
   para o dono num ajuste de configuração, não no Java do escudo.

## Teste no jogo
1. `/reload`; `/oldstories skill list` mostra `oldstories:arcane_barrier (V2)`; `/osfx list` mostra os efeitos.
2. Usar a skill: casca fecha em ~0,25 s, a barra branca do escudo no HUD aparece, zumbido baixo; em terceira
   pessoa a casca gira em volta.
3. Levar dano de um zumbi: a casca treme a cada golpe, número de absorvido; ao zerar, cacos saem, anel até 3 blocos,
   mobs colados são empurrados; o conjurador não se move.
4. Esperar 8 s sem levar dano: a casca se apaga sem cacos e sem empurrão.
5. Reaplicar com a casca ligada: substitui sem pulso. `/osfx qualidade baixa`, `/osfx claroes reduzir`: casca e anel
   continuam. Dois clientes: o outro jogador vê a casca e os cacos.
