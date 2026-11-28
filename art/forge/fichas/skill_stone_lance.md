# Ficha: Lança de Pedra (`stone_lance`)

> Status: aprovada e instalada em 2026-11-27 (migração V2, seção 11; última do Elementalista) | aguardando teste no jogo
> Desvios: a lança em voo é uma `ribbon` virada para a câmera (não gira no eixo); a cravada é um cone vertical (só lê bem no chão); velocidade 1,3 e alcance 8 como na ficha.

## Conceito
- **Uma frase:** o Elementalista arranca uma estaca de pedra do ar e a arremessa; ela voa reta girando devagar,
  largando poeira e lascas, e crava no que encontrar, rachando o chão em volta.
- **Quem conjura:** Elementalista. **Barra:** sim, 3ª posição (já está lá; id mantido, decisão 14).
- **Elemento e fantasia:** terra; pedra bruta e pesada, não cristal nem gelo. Cor vem do chão do lugar
  (`ground_tint`), com a lança em cinza-pedra quente.
- **Papel em combate:** golpe pesado à distância, mais lento e mais forte que o Jato (o "cruzado" da barra). Alvo
  de terra não molha: com Molhado no alvo vira Lamaçal pela reação `mud`.
- **Momento-assinatura:** a lança cravada no ponto do impacto, com a rachadura abrindo no chão a partir dela.
- **Referências:** a Lança de hoje (projétil sem modelo, `stone_burst` V1); estrutura do `water_jet` (cast, flight,
  impact). Cada projétil mantém o visual próprio: aqui **sem fita**, a leitura é a pedra girando e o rastro de poeira.

## Jogo (o `skill()`)
- **Custo e recarga:** 14 de mana, 80 ticks (os mesmos de hoje). Sem conjuração (instantâneo).
- **Alvo:** projétil na direção da mira, sem gravidade, velocidade **1,3** bloco/tick (era 1,6; mais pesada e
  legível), alcance **8** blocos no nível 1, vida até 40 ticks; acerta um alvo (raio 0). Sai da mão (`muzzle`).
- **Dano:** 12 + 2 por INT, elemento terra, `indirectMagic` (os mesmos de hoje). Sem status.
- **Afeta:** regra padrão (não fere jogador nem NPC; criativo nunca).
- **Números a ajustar no JSON depois:** velocidade, alcance, dano.

## Linha do tempo
Tick 0 = disparo. Constantes no `CONST`.

| Fase | Ticks | Jogo | Visual | Som |
|---|---|---|---|---|
| disparo | 0 | projétil nasce na mão | `stone_lance_cast` (pontual, na mão): pedras pequenas se juntando e poeira, puxadas para a frente | estalo de pedra arrancada + `block.stone.break` baixo, tom 0,8 |
| voo | 0 até acertar (≤ 40) | — | `stone_lance_flight` (preso ao projétil): **a lança** (malha de pedra irregular, essential, girando devagar no próprio eixo), cauda de poeira ao longo de todo o caminho (`along_path`) e lascas soltas que caem e quicam | laço grave de pedra rolando, baixo, preso ao projétil |
| impacto | tick do acerto | dano | `stone_lance_impact` (virado pela face atingida; no mob, contra o voo): lança cravada por ~1,5 s e depois se desfaz em pó (essential), leque de lascas, anel de poeira, **rachadura no chão** que some em 2 s, tremor curto perto | batida pesada + estilhaço de pedra |

## Visual
- **Essential:** a malha da lança em voo e a lança cravada no impacto.
- **Enfeite:** poeira do rastro, lascas, anel, rachadura, tremor curto.
- **Cor e luz:** tudo translúcido com a luz do mundo, nada somado, sem clarão (pedra não brilha). Lança em cinza
  `#8d8a84` com face clara em cima e sombra embaixo; poeira e lascas com cor do chão (`ground_tint`).
- **Texturas novas:** textura da lança (pixel duro, veios e lascas), reuso de `stone_chip`, `dust_puff` e
  `tremor_crack` do Tremor.
- **Orçamento:** baixo (< 250 partículas vivas por lança).
- **Avisos aceitos de propósito:** nenhum previsto.

## Som
| Som | Receita / estilo | Categoria | Quando | Variantes |
|---|---|---|---|---|
| `stone_lance_throw` | `impact_heavy` + `whoosh` curto | impact | disparo | 4 |
| `stone_lance_roll` | `debris` loop, grave | sustain | voo (laço) | 1 |
| `stone_lance_hit` | `impact_heavy` peso 1,2 + `debris` clatter | impact | impacto | 4 |
Vanilla por cima: `block.stone.break` no disparo (tom 0,8) e no impacto (tom 0,6). Sem receita nova de som: reaproveita
as do Tremor (o usuário julga na prévia).

## Lacunas do motor
- **Nenhuma pedida.** Usa o encanamento de projétil V2 que o `water_jet` criou (`fx`, `fx_impact`, `along_path`).
- A lança como **malha** depende de a camada `mesh` aceitar um modelo próprio com giro (a verificar na fase 3 lendo
  `FxMeshLayer`). Se não aceitar, volto aqui antes de escrever Java.
- O impacto segura a lança cravada alguns ticks (efeito pontual com cauda): vira a malha no mesmo plano do
  ricochete, como o `water_jet`.

## O QA deve avisar de propósito
- Nada de clarão nem fita. Se avisar "área visual > área de jogo" no impacto, é poeira (área de jogo = 1 alvo).

## Instalação
- Mesmo id: copiar `skill/stone_lance.json` instalado (inclui o ícone novo e o `fx_impact` já modificados) para
  `art/forge/out/fx/_installed_before_v2/` antes. `fx/stone_burst` V1 fica até a limpeza final (seção 11.3).
- Barra de classe não muda (já está na 3ª posição).

## Teste no jogo
- `/reload`; log sem erro; `/oldstories skill list` mostra `oldstories:stone_lance (V2)`; `/osfx list` mostra os 3 efeitos.
- Mirar num zumbi a ~6 blocos: disparo na mão (0 s), lança girando com poeira atrás (~0,25 s de voo), cravada no impacto
  com rachadura (some em ~2 s); dano 12 + 2 por INT no mesmo quadro.
- Mirar no chão e em parede: cravada na orientação da face. `/osfx play oldstories:stone_lance_impact 2 loop 4` em
  câmera lenta; `/osfx debug` para o custo.
- `/osfx qualidade baixa`, `/osfx tremor 0`: a lança e a cravada continuam lendo. Dois clientes: mesma forma.
