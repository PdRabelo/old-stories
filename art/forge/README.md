# Forja: mobs em código (sem Blockbench)

> Estado geral, lições e próximos passos (tarefas 2 e 3): [`docs/PIPELINE_ARTE.md`](../../docs/PIPELINE_ARTE.md).

Um arquivo Python por mob descreve geometria, textura e animações. A forja gera os três arquivos que o GeckoLib lê, roda o QA e renderiza prévias **offline**, com as mesmas regras de transformação do GeckoLib 4.9.3 (copiadas do código-fonte dele: `BakedModelFactory`, `RenderUtil`, `BakedAnimationsAdapter`).

```
cd art
python -m forge build <mob>             # gera em art/forge/out/<mob>/ + qa.txt + prévias PNG
python -m forge build <mob> --gif       # + um GIF por animação
python -m forge build <mob> --install   # copia geo/anim/png(+glowmask, _stone) e o JSON do mob para src/main/resources
python -m forge build <mob> --anim claw # iterando numa animação: QA e prévias só dela (qa_anim_claw.txt)
python -m forge build <mob> --no-previews  # só arquivos e QA, sem PNG/GIF
python -m forge revisao <mob>           # folha de revisão das animações (HTML + GIFs), ver abaixo
python -m forge ref <geo> <anim> <png>  # renderiza um modelo já existente (ex.: a referência do Blockbench)
python -m forge lab conta [<mob> ...]   # laboratório de combate, a conta: coerência dos golpes (docs/LAB_COMBATE.md);
                                        # página em out/lab/conta/index.html; os avisos também saem no "check"
python -m forge lab corpo [--cliente]   # o corpo: jogador falso × cliente real na suíte de conformidade (liga o
                                        # servidor de laboratório; --cliente abre a janela do jogo uns minutos)
python -m forge lab velocidade [<mob>]  # ticks por segundo do servidor de laboratório com 1, 8 e 32 lutas
```
Velocidade: `baked()`/`export()` ficam em cache por animação; o z-fight fica em cache em `out/_cache/` (refeito só quando a
geometria ou as poses mudam); o chão das prévias é desenhado uma vez por câmera. Ao iterar, use `--anim` ou `--no-previews` e deixe o
build completo (com `--gif`) para a conferência final.
Revisão lado a lado: `art/forge/out/review.html` (pasta `out/` não vai para o git; é regenerável).

### Folha de revisão das animações (`revisao`, 2026-12-07)
Todo mob passa por ela antes da instalação: `python -m forge revisao <mob>` (depois do `build`) grava
`out/<mob>/revisao/` com `index.html`, um GIF por animação em duas vistas (perfil e 3/4) e `arquivos.json` (a lista
`[{"as", "path"}]` para publicar a página como artifact). Em cada GIF o chão anda pela raiz do golpe
(`model.root_motion`) ou pela passada da marcha (`gaits`), a camada de fase toca por cima, e o cartão traz quanto o pé
apoiado escorrega (régua da revisão: ponto fixo da sola enquanto está a até 0,3 px do chão; vermelho acima de 4 px).
O usuário marca aprovar/refazer com nota e copia o parecer.
- **Só o que mudou:** um cache por hash (animação + camada + raiz + passada + geo + textura) refaz só os GIFs que
  mudaram; `--todas` força tudo; `--anim a,b` (ou `rotulo:nome` de companheiro) restringe.
- **Efeitos:** com `"efeitos": true` no roteiro, os GIFs trazem as partículas do JSON, o boneco-alvo, a área de acerto e o avanço das
  investidas (`mobfx.py`). Use em todo mob novo: foi aí que apareceram um empurrão alto demais e areia tapando o bicho.
- **Parecer:** `--parecer <arquivo com o texto colado>` grava `fichas/<mob>.parecer.json` com o hash de cada animação
  naquele momento (grave **antes** de mexer nas animações). A página seguinte mostra o veredito anterior, marca
  "refeita" o que mudou e já traz aprovada a que foi aprovada e não mudou.
- **Roteiro opcional** `fichas/<mob>.revisao.json` (sem ele: marchas, golpes do JSON, transições de fase e o resto):
  `titulo`, `intro`, `grupos` (`[{id, titulo, texto, anims}]`), `notas` (`{anim: texto}`), `camada`
  (`{"*": anim de fase padrão, "<anim>": outra ou null}`) e `companheiros`
  (`[{id, rotulo, titulo, texto, anims, notas}]`, mobs que nascem do principal, como a sombra do campeão).
  Exemplo: `fichas/fallen_champion.revisao.json`.
- O build grava `out/<mob>/forja_info.json` (`k`, os ossos de pé e as pernas de `m.human_knees`) para as réguas; sem
  ele vale k=2 e os ossos com foot/paw/tarsus/hoof no nome.
- **Arquivo único** (2026-12-10): `--arquivo-unico` grava também `out/<mob>/revisao/<mob>_revisao.html` com os GIFs
  embutidos (abre sozinho, no celular inclusive; o do campeão dá ~34 MB). Para ver fora do PC sem ferramenta de
  artifact: link temporário (litterbox.catbox.moe, 72 h), só com o OK do usuário.
- **Joelho invertido** (2026-12-10): nas pernas declaradas com `m.human_knees([coxa, canela, pé], ...)` o cartão
  avisa em vermelho quando o joelho dobra para trás da ponta do pé (perna de cachorro), com quadros e dobra máxima;
  o `qa.txt` ganha a linha `knees <anim>` e `python -m forge.joelho <mob> [anim ...]` mede à mão.
- **O chão esconde** (2026-12-10): os GIFs cortam o que fica abaixo de y = 0 (`render(..., clip_ground=True)`), como
  a terra no jogo, e o enquadramento ignora essa parte: um mob que sobe do chão aparece só no que já saiu. A régua
  do qa (`lowest=... dips`) continua avisando o que afunda.

## Arquivos
- `render.py`: lê os arquivos **exportados** e desenha como o jogo (rasterizador numpy, luz de entidade do Minecraft, chão quadriculado). Validado contra as capturas do Blockbench do lobo de referência.
- `core.py`: `Model` (ossos, cubos, espelho, UV automático, `plant()` para apoiar pés no chão), pintura por posição de mundo com paleta travada, `Anim` (keyframes com easing, camadas procedurais, `follow_through` com mola, bake a 24 fps + decimação).
- `mobs/*.py`: um mob por arquivo. `exemplos/ash_scorpion.py` (fora do jogo) é o exemplo completo (o lobo refeito validou o motor e foi apagado por ser idêntico ao original).

## Forja V3: cor livre, marchas e autoria (2026-11-25)

> Especificação e o que foi feito: [`docs/FORJA_MOBS_V3.md`](../../docs/FORJA_MOBS_V3.md). Exemplos
> completos: `wendigo.py` (bípede, pelo, osso, sangue, olhos, walk + run de quatro; importa a base
> `wendigo_a3.py`), `exemplos/ash_scorpion.py` (quitina, 8 patas; base `ash_scorpion_base.py`),
> `exemplos/espirito_cristal.py` (passada informada à mão, brilho dominante; base `espirito_cristal_base.py`) e `sky_bell.py`
> (flutuante, halo e voo, arquivo único). **Mob novo usa `color="free"` e nasce num arquivo só, sem importar outro mob.**

### Cor livre (a paleta é espinha, não gaiola)
```python
from forge.core import (Model, Paint, ramp_color, mix, shade, tint, lab_of, to_rgb, strands, drips, band,
                        eye, edge_ao, face_shade)

m = Model("x", texture=256, nature="bestial/espiritual", k=2, color="free")   # max_colors=None|64..256
m.ramp("pelo", "terra", chroma=0.45, light=-0.06)        # rampa derivada (OKLab): chroma, light, hue, warm
m.ramp("osso_sujo", "pergaminho", chroma=0.55, light=-0.12)

@m.face_material("pele")
def _(c):
    col = ramp_color(c, "pelo", 0.4 + 0.2 * c["fy"])      # cor CONTÍNUA da rampa (OKLab, (h, w, 3))
    col = mix(col, ramp_color(c, "osso_sujo", 0.7), 0.3)  # mistura
    col = shade(col, 1.6 * edge_ao(c, 0.12) + face_shade(c))   # AO/luz multiplicativos
    col = tint(col, lab_of((70, 72, 92)), 0.2)            # puxa o matiz (geada, sujeira)
    return [Paint(rgb=to_rgb(col)), Paint(0.5, chain="osso_sujo", mask=c["fz"] < 0.2)]
```
- `Paint(v, chain)` em modo free amostra a rampa sem arredondar para degrau; `Paint(rgb=..., glow=...)`
  dá cor explícita (só em free). Modo `"ramp"` (padrão) é o de antes, byte a byte.
- Rampa derivada guarda a **base**: a regra de lore (Imutável só em Sagrado, Mácula só em Corrompido e
  Abissal) é checada pela base das cadeias usadas, não pela cor final. É a única regra dura de cor;
  desvio de valor, saturação, cor média e dominantes são **aviso**. `qa.txt` mostra `colors: N distinct`.
- Brilho em free: `Paint.glow`, ou âncora mais próxima em `glow_keys`, ou a tag `"glow"` do cubo. Uma cor
  `rgb` explícita só acende por `glow=` ou pela tag (não tem âncora).
- Utilitários de pintura (devolvem campo ou máscara): `strands` (pelo em fios, sem veio de madeira),
  `drips` (filetes escorrendo), `band` (faixa de pintura de guerra), `eye` (órbita funda em campo 3D,
  pupila acesa com halo e um texel de brilho: o ponto focal).

### Marchas (a passada acompanha o chão)
```python
from forge.core import step_cycle, leg_ik, FK
a = m.anim("walk", 1.0, loop=True)
step_cycle(a, [dict(chain=["thigh_r", "shin_r", "hock_r", "foot_r"], phase=0.0),
               dict(chain=["thigh_l", "shin_l", "hock_l", "foot_l"], phase=0.5)],
           stride=28.0, lift=4.0, stance=0.62, toe_pitch=-8)   # stride = avanço do CORPO por ciclo (px)
m.gait("walk")            # mede stride/ciclo nos pés e escreve model.gaits no JSON do mob
m.gait("run")             # da mais lenta para a mais rápida; enter/exit automáticos
m.gait("walk", stride=2.7)   # sem pé no chão (flutua, rasteja, voa): blocos por ciclo, obrigatório
```
- `step_cycle` serve para N patas (bípede, quadrúpede, 8 patas): cada pata é uma cadeia de 2 a 4 ossos
  com sua fase; `end` (ponto da pata, ex. ponta do tarso), `base`, `dofs` e `pitch` são opcionais.
  `leg_ik` é o IK por trás (pós-processo nos quadros assados).
- **Joelho de gente:** `m.human_knees(["thigh_r", "shin_r", "foot_r"], ["thigh_l", "shin_l", "foot_l"])` antes de
  animar. O `leg_ik` limita a rot X da canela a `<= 0` (na autoria, X positivo leva o pé para a frente do joelho) e
  parte de uma dobra de 15 graus; sem isso, de uma perna reta o solver escolhia às vezes a solução espelhada (perna
  de cachorro no recuo, no passo lateral, nos saltos). Opt-in: perna de jarrete (gárgulas, wendigo) dobra ao
  contrário de propósito. `leg_ik` aceita também `limits` por perna (`{(osso, "rot", eixo): (lo, hi)}`).
- O motor mede: contato = ponto mais baixo no chão **e** a mancha de contato indo para trás; stride =
  velocidade do pé no apoio × ciclo (o deslize ÷ fração de apoio). `qa.txt` mostra stride, lift, apoio e a
  taxa que o jogo vai usar no passeio e na perseguição (velocidade do vanilla no chão ≈ 43,2 ×
  (atributo × modificador)² blocos/s). Avisos: `lift` < 1 px ou < 4% da altura (pé arrastando); taxa fora
  de 0,6–1,8 (falta marcha).
- No JSON do mob: `model.gaits` (o Java escolhe a marcha pela velocidade real e ajusta a taxa a cada
  quadro) e, opcional, `"movement": {"stroll": 0.8, "chase": 1.15, "return_home": 1.2}`.

### Autoria: corpo, prévias e avisos
- `Model(body="biped"|"quadruped"|"multileg"|"serpent"|"floating"|"amorphous")`: escopo dos avisos.
- `Model(head="head", focus=None, reference="../caminho.png")`, `Model(waive={"aviso": "justificativa"})`
  (dispensa sem justificativa é erro).
- Prévias novas: `04_head.png` (close da cabeça ou do foco), `05_silhouette.png` (frente, perfil, topo),
  `00_vs_ref.png` (com `reference`).
- Avisos (`qa.txt`, linhas `authoring`): `focal_point` (todo mob: pixels acesos/acento visíveis, ou
  contraste da pintura concentrado; com cabeça/foco, o ponto tem que cair na caixa dele),
  `head_contrast` e `skull_block` (com cabeça), `thin_front` (só bípede, silhueta de massa frente/perfil),
  `gait_lift` e `gait_rate` (marchas).
- Geometria: `m.taper_chain(parent, nome, início, direção, segmentos, base, ponta, bend, branches,
  paint, length)` (galhada, chifre, cauda, dedo, tentáculo) e `m.hang(osso)` (pendura na vertical apesar
  dos pais; combine com `follow_through`).

### Checklist de autoria
1. A **cabeça** recebe o maior investimento de detalhe (mais peças, mais contraste que o corpo).
2. Defina o **ponto focal** antes de pintar (olhos com `eye()`, um núcleo aceso, uma marca); se o
   conceito põe o foco fora da cabeça, declare `focus=` ou dispense `focal_point` com justificativa.
3. A cada iteração confira `04_head.png` e `05_silhouette.png` (a silhueta tem que ler sem textura).
4. Penduricalhos com `m.hang` + `follow_through`; cadeias que afinam com `m.taper_chain`.
5. Locomoção com `step_cycle` + `m.gait`; o `qa.txt` não pode ter aviso de marcha.
6. Cor: `color="free"`, rampas derivadas da casa, `shade` multiplicativo em vez de somar em `v`.

### Brilho de verdade: halos (2026-11-25)
`m.halo(bone, offset, radius, color, alpha, pulse, period, toward_camera)` declara uma luz suave que o JOGO desenha em volta
de um osso (sprite aditivo virado para a câmera, `client/render/HaloLayer.java`): acompanha as animações, escala com o mob e
pulsa. Escreve `<id>_halo.json` no build; `--install` copia para `textures/entity/`. Use além do `glowmask` (a textura só tem cor).
Valores em px de autoria; offset a partir do pivô do osso, no referencial do próprio osso. Exemplo: `mobs/sky_bell.py` (`halos()`).
As prévias da forja NÃO desenham halo nem glowmask: julgue o brilho no jogo.

### Mob dormente (poleiro): `model.dormant` (2026-11-27)
O mob nasce "estátua": toca a animação `perch` (nome fixo) em loop, sem IA nem alvo. Acorda por proximidade (`wake_range` na HORIZONTAL, e até `wake_height` acima ou abaixo: vigia no alto de muralha) ou dano
(`wake_on_damage`): toca `wake_anim` por `wake_ticks` e depois luta, com quem o acordou como alvo. Com `rest_ticks` > 0 volta andando ao
ponto de nascimento depois desse tempo sem alvo e toca `rest_anim`. Também desiste se for puxado a mais de `leash_range` blocos (padrão 24)
do poleiro; voltando, regenera `regen_per_second` da vida por segundo, ignora alvos novos e só volta a lutar se for atacado ou se um jogador
chegar a `wake_range` do poleiro. Pousa na posição e direção exatas, com vida cheia. Mob com `dormant` não usa a coleira da zona.
`wake_sound` e `wake_particles` tocam no começo do despertar.

### Família, chamada e variantes (2026-11-27, `tower_gargoyle` + `eave_gargoyle`)
- `model.family` (ex.: `"gargoyle"`): o alerta por dano e o `rally_cry` só atingem a mesma família; mob sem família só alerta mob sem família.
- `model.family_death_range` > 0 faz do mob o **líder**: quando morre, os outros da família a até esse raio viram pedra e morrem em 1–3 s
  (XP e drops normais, creditados a quem mais machucou o líder).
- Habilidade `rally_cry` (`mob/ability/RallyCryAbility.java`): o líder chama os da família ao alcance e fora de luta (`radius` horizontal,
  `vertical`, `max_answers`, `wake_dormant`, `answer_delay_ticks`). Quem atende entra em **alerta** (`alert_seconds`, renovado enquanto vê o
  alvo) e usa `dormant.leash_range_alert` no lugar de `leash_range`; se o líder desiste ou morre, o alerta acaba.
- `dormant.family_wake_range`: acorda quando um da família apanha de um jogador a menos dessa distância (a grande acorda se uma menor apanha).
- **Variantes de textura:** `m.tex_variants = [(sufixo, setup)]` (+ `m.tex_base_setup`): o build pinta a mesma geometria várias vezes e grava
  `<id>_<sufixo>.png` com `_glowmask`, `_stone` e `_halo.json`; o `--install` copia todos. No JSON, `model.texture_variants` lista as extras
  e o mob sorteia uma ao nascer. `setup()` muda o estado lido pelos materiais (ver `tower_gargoyle.VARIANT`).
- `m.render_mul` (padrão 1): escala visual extra além de 1/k (a Gárgula de Beiral é a grande a 0,52 com a mesma geometria).
- Kit de família: `eave_gargoyle.py` importa `tower_gargoyle.py`, cujos `geometry()`, `paint()` e animações têm parâmetros com padrão
  idêntico; mudar o padrão da grande muda a pequena junto.

### Mob voador: `model.flight`
`hover_height`, `max_height` e `combat_height` dão as alturas. Use **`cruise_speed`** (blocos/s; voo por velocidade direta, `FlyerMoveControl`)
com `accel` (blocos/s²) e `turn_rate` (graus/tick); os modificadores de `movement` multiplicam o cruzeiro (chase 1,15 × 6,5 = 7,5 b/s, acima
do jogador correndo, 5,6). Sem `cruise_speed` vale o voo vanilla (`flying_speed`, `climb_speed`), que não passa de ~1,3 bloco/s no ar.

Com `cruise_speed` o voador luta pelo `FlyerCombatGoal` (bloco `flight.combat`): circula o alvo (`orbit_radius`, `orbit_height`,
`orbit_min_ticks`..`orbit_max_ticks`), escolhe o golpe e investe mirando onde o alvo vai estar (`lead_ticks`), e recua depois do golpe
(`recover_*`: a janela do jogador). Nos ataques: `"track": true` segue mirando durante a armação (até o primeiro golpe ou a primeira
investida); `"follow_up": "<anim>"` emenda outro golpe sem circular (combo). Investidas (`lunges` com `forward` > 0) miram onde o alvo
vai estar e o embalo freia depois do golpe. O `qa.txt` avisa (`reach ...`) golpe sem investida com `max_range` maior que o alcance real
(`reach` + 0,83 da caixa de ataque vanilla): ele armaria no ar e erraria.

### Mob que se enterra: `burrow` (2026-12-17, `wheel_hermit`)
Bloco no nível de cima do JSON (`mob/MobBurrow.java`), junto com `model.dormant`: enterrado é o dormente (`perch`, `wake_range`, `wake_anim`).
Nasce enterrado ou andando (`start_buried_chance`), enterra-se **onde está** depois de `rebury_after_ticks` sem alvo, só em `blocks`, e às
vezes sai sozinho (`surface_after_ticks`, `surface_anim`). O despertar pode ser um golpe em volta (`wake_hits`). A areia voando
(`dig_particles_every`) e a hitbox baixa (`buried_height`) são do Java. A zona de spawn só o põe em cima de um dos `blocks`.
Animações: `perch` (loop), a de `wake_anim` e `surface` começam na pose de `perch`; a de `rest_anim` termina nela.

### Carapaça que se fecha e responde: `guard` (2026-12-17, `wheel_hermit`)
Bloco no nível de cima (`mob/MobGuard.java`; não é o `boss.guard` do duelista): fecha com `melee_hits` golpes seguidos ou um acerto de longe
(`ranged_min_distance`), passa só `damage_taken` do dano, treme (`hit_anim`) e abre com o golpe `follow_up`, que fica fora do sorteio. Golpe
levado na recuperação de um ataque dele não conta: é a janela do jogador. A `hit_anim` começa e termina fechada.

### Sons e empurrão dos golpes (2026-12-17)
- `attacks[].sounds`: lista de sons com `tick` (a areia enquanto rola, a batida do tombo). O `sound` antigo continua tocando no começo.
- `hits[].push`: `"forward"` (padrão), `"side"` (para o lado da linha: investida que passa) ou `"out"` (para longe do centro).
- O dano do motor já ergue 0,4 e empurra 0,4 na horizontal antes do `knockback` do JSON, que corta isso pela metade e
  soma: no servidor, a velocidade vira **0,2 + knockback**.
- Mas o jogador só recebe essa velocidade 2 ticks depois, já com um passo de atrito do "fantasma" do servidor (0,546 no
  chão). Medido no jogo real (laboratório, F2), jogador parado: knockback 0,05 voa 0,5 bloco; 0,35 voa 1,4; 0,8 voa
  2,6; 0,8 com `lift` 0,2 voa 3,0 e sobe 1,8. Para "de leve", `lift` 0 a 0,06.
- Dois impactos a menos de 10 ticks no mesmo alvo: o segundo cai na invulnerabilidade do motor (só entra o dano acima
  do primeiro, sem o empurrão do dano). A conta do laboratório (`python -m forge lab conta <mob>`) mostra onde cada
  golpe deixa o alvo e avisa as emendas que não fecham.

### Impacto do `ground_slam`
`hit_sounds` (lista, toca junto com `hit_sound`) e `fx` (id de um efeito V2, ex.: `"oldstories:gargoyle_slam"`): tocado no ponto do
impacto, virado para onde o mob olha. É por ele que o chão levanta: camada `ground_wave` com `"mode": "ring"`, feita na forja de
efeitos (`art/forge/fx/skills/gargoyle_slam.py`), que desenha o modelo de verdade de cada bloco. O antigo `shockwave` (blocos falsos
do servidor, `Tremors.startRing`) foi apagado em 2026-11-27: a grama saía com outra cor e outro giro que o chão em volta. Não recriar.

### Raios, fases e balanço (2026-11-29, `crypt_watcher`)
- Golpe de longe: `attacks[].rays` (`aim_tick`, `lock_tick`, `tick`, `origin` [direita, cima, frente] em blocos, cor, efeitos; ver
  `mob/MobRay.java`) e `attacks[].beam` (feixe que gira atrás do alvo; `mob/MobBeam.java`). `hits` fica opcional. A origem sai da própria
  animação por `FK` (ver `_front_of`). `recharge_ticks` dá recarga própria a um golpe.
- Voadora que atira: `flight.combat.ranged` (`min_distance`, `max_distance`, `strafe_ticks`) troca o `FlyerCombatGoal` pelo `GazerCombatGoal`.
- Segunda fase: `model.phases` (`mob/MobPhases.java`) e as animações de nome fixo `phase1`, `phase_break`, `phase2`, tocadas por um segundo
  controlador por cima do corpo. A troca de textura usa uma variante (`m.tex_variants`), que NÃO entra em `texture_variants`.
- Balanço pelo movimento real: `model.dangle` (`mob/MobDangle.java`, `client/render/DanglePhysics.java`), em ossos sem animação.

### Pele de estátua: `m.stone_skin`
Função `img -> img` (ex.: `petrify` em `mobs/tower_gargoyle.py`): o build grava `<id>_stone.png` e o `--install` copia. No jogo
(`StoneSkinLayer`) a pedra cobre o mob dormente e some durante o despertar (segura os primeiros 30% do `wake_ticks`, o grito), voltando no
pouso; brilho e auréolas só acendem com a pedra saindo. Em `dormant`: `wake_sounds` (lista, toca junto com `wake_sound`) e
`wake_particles` com `tick` (ondas contadas do começo do despertar).
Campos em `MobDefinition.Dormant`; lógica em `GeoRpgMob` (roda em `tick()`, não em `customServerAiStep`). Exemplo: `mobs/tower_gargoyle.py`.
Dica de autoria: as animações `wake` e `recover` começam/terminam na pose de `perch`; com IK nos braços guarde as juntas resolvidas (`a.baked()`).

## Pintor contínuo, K e natureza (2026-11-24)

> Plano e decisões: [`docs/FORJA_MOBS_PLANO.md`](../../docs/FORJA_MOBS_PLANO.md). Mob novo usa isto;
> `exemplos/ash_scorpion.py` já usa (fase C, exemplo completo: crosta porosa, fissura com espessura em texel,
> calor nas juntas). Os A1/A2 antigos (Golem de Magma por inteiro, wendigo e espírito de teste) foram apagados
> em 2026-11-25; só ficam as bases que os mobs atuais importam (`*_base.py`, `wendigo_a3.py`).
> Com `k > 1` a textura pode sair não quadrada (altura = próxima potência de 2 que cabe as linhas de UV).

```python
from forge.core import Model, Paint, edge_ao, face_shade, grain, fbm3, worley3, ragged

m = Model("lobo_x", texture=128, nature="bestial/espiritual", k=2)   # k = texels por pixel de modelo
m.glow_keys = {"w"}                                                   # Lume acende (âncora mais próxima)
m.box("body", "torso", (-3.5, 6, -6), (3.5, 12.5, 6), "pelo")         # meio pixel vale com k=2
m.card("body", "juba", (0, 12.5, -6), (0, 16, 4), "juba")             # plano de espessura zero

@m.face_material("pelo")              # chamado UMA vez por face, com arrays
def _(c):
    n = fbm3(c["wx"], c["wy"], c["wz"], (1.2, 0.2, 1.2), 3, seed=4)   # frequência por eixo: fio ao longo de Y
    v = 0.25 + 0.45 * n + 0.35 * c["fy"] + face_shade(c) + edge_ao(c) + grain(c, 3)
    f1, f2, cid = worley3(c["wx"], c["wy"], c["wz"], 0.35, seed=7)
    return [Paint(v),                                                  # cadeia padrão = Tinta + Terra
            Paint(0.3 + 0.5 * cid, chain="pergaminho", mask=(f2 - f1) < 0.05)]

@m.face_material("juba")
def _(c):
    return Paint(0.15 + 0.5 * c["fy"], alpha=ragged(c, 1 - c["fy"], 0.35, seed=5))
```

- **`Paint(v, chain=None, alpha=None, mask=None)`**: `v` em 0..1 é a posição na rampa densa (0 = mais
  escuro). `chain`: `None` = primeira rampa da natureza primária; um nome de rampa (`"ferro"` = Tinta +
  Ferro); uma chave solta (`"0"`, `"H"`); ou uma lista de chaves. **Uma rampa por material**: rampas não
  se concatenam (a ponta clara de uma é mais escura que a ponta escura da outra). Lista de `Paint` =
  camadas na ordem, cada uma só nos texels da sua `mask`; todo texel tem que ser coberto.
- **`ctx`**: `cube`, `face`, `w`, `h` (texels), `px`, `py`, `X`/`Y`/`Z` (locais, px de modelo),
  `wx`/`wy`/`wz` (mundo na pose de repouso, px de modelo), `fx`/`fy`/`fz` (0..1 dentro do cubo), `n`
  (normal), `edge` (texels até a borda), `k`, `chain`, `model`. Coordenadas em px de modelo: a mesma
  frequência de ruído vale em qualquer `k`.
- **Utilitários** (devolvem deslocamento em `v`, nunca RGB, para não sair da rampa): `edge_ao` (largura em
  px de modelo), `face_shade`, `grain` (jitter pequeno por texel — não é dithering), `ragged` (máscara de
  borda recortada). Ruído em arrays: `noise3`, `fbm3`, `cell_rand`, `worley3`, `smoothstep`.
- **Rampas densas**: `PAL.dense(chain)` interpola em OKLab entre as cores da paleta (âncoras, sempre
  exatas); `palette.json` não muda. Degraus: `max(12, 3 por intervalo + 1)`, ou `Model(steps=...)`.
- **Natureza** (GDD 9.1) é validada no build: `"bestial"`, `"bestial/corrompido"`, `"elemental:fogo"`,
  `"corrompido:bestial"`. Elemental exige subtipo. Tabela em `NATURES` (`core.py`).
- **K=2**: autore em px como sempre (tamanhos múltiplos de 1/k). A exportação multiplica geometria e
  posição de animação por k, a textura fica k² mais densa, e o JSON do mob ganha
  `model.render_scale = 1/k` (só visual; a hitbox continua em `width`/`height`). Prévias e QA já
  descontam o k.
- **Cards**: pinte as duas faces iguais (o jogo mostra só uma das duas dos dois lados); alpha corta em 0,5.
- **Guardrails enxutos**: o conceito do mob decide as cores; só se trava o que o agente não enxerga nas
  próprias prévias.
  - **Erro de build:** rampa reservada fora da natureza dona — Imutável/Auréola só em Sagrado,
    Mácula/Ferida só em Corrompido e Abissal (`RESERVED` em `core.py`).
  - ~~Reprova o QA~~ (até a V3): desvio de valor > 55 (chuvisco) e saturação abaixo de 60% da cadeia da
    assinatura. **Desde a V3 os dois são aviso** e a saturação não reprova mais (ver seção V3 acima). Pé
    no chão: até 0,3 px.
  - Passar no QA é necessário, não suficiente. Os mobs atuais da forja não são referência de qualidade:
    não afrouxe uma regra para um deles passar.
  - **Aviso** (`<- aviso`, julgar na prévia): cor média longe da assinatura (ΔE > 0,15), rampas
    dominantes a 16 px fora da tabela da natureza, acento (natureza secundária) acima de 25%.

## Espaço de autoria (= espaço do jogo)
+Y para cima, o mob olha para **−Z**, **+X é o lado direito do mob**. Unidade: pixel de modelo (16 = 1 bloco).
Rotação em graus, ordem Z→Y→X, regra da mão direita:

| Rotação positiva em | Efeito |
|---|---|
| X | o que aponta para frente **sobe**; o pé da perna vai para **frente**; a cauda (+Z) **desce**; mandíbula abre com X **negativo** |
| Y | o focinho vira para a **esquerda** do mob (−X) |
| Z | o topo inclina para a **esquerda** (−X); a ponta de algo que aponta para +X **sobe** |

Posição de animação: −Z = frente. Valores de animação somam ao repouso. Camadas de escala são **deltas** (0 = sem mudança). O exportador converte para o formato do arquivo (x negado, rotação (−x, −y, z)), então não há "inversões do Blockbench" para lembrar.

## Boas práticas (do lobo)
- Osso `root` carrega deslocamento (bote, recuo); agachar vai no quadril, senão as patas afundam (o QA acusa).
- Espinha em dois ossos (quadril → peito) para agachar, esticar e comprimir de verdade.
- Filhos são definidos no referencial **não rotacionado** do pai; pivô da mandíbula no centro traseiro.
- Pés: use `m.plant(osso, eixo)` em vez de chutar ângulos.
- Poses-alvo difíceis (onde o ferrão bate): resolva numericamente com o renderizador (ver histórico do escorpião).
- Telegrafia por vários canais: corpo, cabeça, mandíbula, orelhas, cauda, crescimentos, tremor.
- Cor acesa (Ferida/Lume) em `m.glow_keys` vira `_glowmask.png`; o `OptionalGlowLayer` só desenha se a máscara existir.
- Rocha rachada/basalto: use ruído celular (Worley, ver `worley3` em `core.py`); fissuras ficam conectadas e cada placa ganha seu tom. Ruído fbm em faixa vira pontinhos soltos.
- Camadas `a.add(...)`: `fn(t, i)` recebe o índice do osso; `fn(t, ph=ph)` mantém o valor padrão (para fixar fase/lado num laço).
- Tamanho no jogo: o campo `"scale"` do JSON do mob (atributo SCALE) aumenta modelo e hitbox juntos; autore em ~2 blocos e escale no JSON. Divida `walk_anim_speed` pela escala (passadas maiores).
- Variante de um mob: parametrize o `build()` do original e crie um arquivo que só chama ele com outro id.
- Mob grande cortado nas prévias: `m.preview = {"center": ..., "scale": ..., "view": ..., "size": ...}`.
