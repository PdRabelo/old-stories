# Ficha: Projétil Arcano (`arcane_bolt`)

> Status: aprovada e prévia aprovada em 2026-11-27 | instalada em 2026-11-27 (migração V2) | aguardando teste no jogo

## Conceito
- **Uma frase:** o Elementalista solta uma centelha arcana instável: uma esfera de luz fria, rápida e nervosa, que risca
  o ar com um fio de luz e se desfaz num estalo geométrico no alvo.
- **Quem conjura:** Elementalista. **Barra:** sim, 1ª posição (já está lá; id mantido, decisão 14).
- **Elemento e fantasia:** arcano; "poder bruto, frágil" (GDD): energia que mal se contém. Luz **somada** (brilha), azul-
  esverdeada, com arestas duras. É o oposto do Jato: o Jato é água translúcida e pesada; a centelha é luz, fina e
  tremida, sem gravidade, sem gota.
- **Papel em combate:** o "jab" sem recarga e sem conjuração, o mais barato e o mais rápido da barra; gasta mana, não
  tempo. Não prepara reação nenhuma (arcano é neutro).
- **Momento-assinatura:** o fio de luz fino e tremido atrás da esfera, e o estalo no alvo: um anel e uma runa de luz
  que abrem e somem em meio segundo.
- **Referências:** o projétil de hoje (rastro do vanilla por elemento + `fx/arcane_burst` V1, anel de poeira ciano).
  Paleta herdada do V1: `#9be3d6` (claro), `#4fb0b3` (corpo), `#2a6f7f` (fundo).

## Jogo (o `skill()`): igual ao de hoje, no formato V2
- **Custo e recarga:** 4 de mana, **sem recarga**, instantâneo (como hoje).
- **Alvo:** projétil na direção da mira, sem gravidade, velocidade **2,0** bloco/tick (a de hoje), vida 40 ticks;
  acerta um alvo (raio 0).
- **Dano:** 5 + 1,0 por INT, elemento arcano, `indirectMagic` (como hoje). Sem status.
- **Afeta:** regra padrão.
- **Saída da mão:** `muzzle` (0,5 / 0,32 / 0,32) como o Jato (a fita colada na câmera já deu problema lá).

## Linha do tempo
| Fase | Ticks | Jogo | Visual | Som |
|---|---|---|---|---|
| disparo | 0 | projétil nasce | `arcane_bolt_cast`: faísca curta na mão (estrelinhas somadas + um anel pequeno virado para a frente) | estalo cristalino curto, agudo |
| voo | 0 até acertar (≤ 40) | — | `arcane_bolt_flight`, preso ao projétil: **núcleo** somado (esfera de luz pulsante, `essential`), **fio de luz** (`ribbon` somada, ~4 blocos = 2 ticks de caminho, fina, que **treme** de lado), 2 runas pequenas girando em volta do núcleo, **faíscas** que soltam e somem sem cair (`along_path`), luz pontual que acompanha (enfeite) | zumbido agudo em laço, baixo |
| impacto | tick do acerto | dano | `arcane_bolt_impact` virado pela face: **clarão** somado curto, **anel** que abre, **runa** (decalque somado, gira e some em ~10 ticks) no chão/parede, estilhaços de luz em leque, poeira ciano | estalo cristalino + `entity.experience_orb.pickup` grave baixo |
| cauda | ~6 ticks após o fim | — | o fio encolhe até o ponto final | — |

## Visual
- **Essential:** o núcleo e o fio (a leitura do projétil em voo, rápido a 2 blocos/tick), e o anel do impacto.
- **Enfeite:** runas em volta, faíscas, luz pontual, runa no chão, estilhaços, o disparo na mão.
- **Cor e luz:** tudo **somado** (arcano brilha): claro `#9be3d6`, corpo `#4fb0b3`, fundo `#2a6f7f`; miolo quase branco
  `#eafffb`. Poeira do impacto translúcida (não soma). Com shaders, o pacote faz o brilho; sem, a soma própria.
- **Texturas e sprites novos:** `arcane_core` (núcleo: disco com borda dura e miolo), `arcane_rune` (4 runas
  angulosas), `arcane_spark` (estrela de 4 pontas), `fx/arcane_bolt_trail` (fio com pulso correndo), `fx/arcane_glyph`
  (círculo com cortes, para o decalque).
- **Orçamento:** baixo (< 150 partículas vivas por tiro; o jab é usado muito).
- **Avisos aceitos de propósito:** clarão curto no impacto (1 transição, pequeno); sem tremor de tela (jab).

## Som
| Som | Receita / estilo | Categoria | Quando | Variantes |
|---|---|---|---|---|
| `arcane_bolt_shot` | receita nova `arcane` kind `shot` (estalo cristalino) | impact | disparo | 4 |
| `arcane_bolt_hum` | `arcane` kind `loop` | sustain | voo (laço, baixo) | 1 |
| `arcane_bolt_hit` | `arcane` kind `hit` | impact | impacto | 4 |
Receita `arcane` é nova: vai para audição antes (é a primeira vez do arcano; o Arcano precisa ser reconhecível de
olhos fechados e diferente de elétrico, que foi reprovado: nada de chiado). Se o usuário não quiser a receita nova,
o fallback é vanilla em camada (`entity.experience_orb.pickup`, `block.amethyst_block.chime`).

## Lacunas do motor
Nenhuma esperada: encanamento de projétil, `ribbon`, `along_path` e luz já existem. Dúvida a testar na prévia:
**tremido do fio** (deslocamento lateral por noise no `ribbon`). Se a camada não tiver, aproximo por faíscas e
largura variável; só peço Java novo se ficar visivelmente reto.

## Teste no jogo
1. `/oldstories skill list` mostra `oldstories:arcane_bolt (V2)`; `/osfx list` mostra os três efeitos.
2. Disparar contra zumbis a 10–30 blocos: faísca na mão; esfera clara com fio tremido ~4 blocos; runas girando; faíscas
   no caminho que somem no ar.
3. No mob: dano no quadro do impacto, clarão, anel, estilhaços; no chão e na parede, a runa de luz no plano atingido.
4. Sem recarga: segurar o botão dá uma centelha a cada clique, mana cai 4 por vez.
5. `/osfx qualidade baixa`: núcleo, fio e anel ficam. `/osfx claroes reduzir`: o clarão some, o anel fica. Noite: o
   brilho se destaca. Com shaders: o brilho vira bloom do pacote.
6. Os outros projéteis (Explosão Arcana, Lança de Pedra) seguem com o visual antigo, sem erro.
