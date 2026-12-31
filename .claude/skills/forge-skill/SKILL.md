---
name: forge-skill
description: Cria uma skill (magia, golpe especial, habilidade de classe) completa do Old Stories pela forja de efeitos V2 (art/forge/fx) — entrevista sobre a fantasia e o papel em combate, ficha aprovada com fases e ticks, visual desenhado no cliente (partícula, malha, decalque, raio, luz, tela, tremor), som sintetizado, comportamento em JSON (dano, puxão, status, zona, reação), instalação e roteiro de teste no jogo. Use quando o usuário digitar /forge-skill ou pedir para criar, forjar, desenhar ou refazer uma skill, magia, feitiço, golpe especial ou efeito de skill. Não serve para mob (use /forge) nem para item, bloco ou ícone (use /forja-item). O ícone da própria skill faz parte desta entrega.
---

# /forge-skill — criar uma skill do começo ao fim

Cinco fases com **duas paradas** para o usuário aprovar (a ficha e a prévia com som). O resto você verifica
sozinho pelas prévias e pelo `qa.txt`. Mesma estrutura do `/forge` dos mobs; a especificação que fundou esta forja
é `docs/FORJA_EFEITOS_V2.md` (seções 1 a 10 e o "Feito", que conta o piloto: Lamaçal, Furacão, Ira de Thor).

Arquivos de apoio nesta pasta (leia quando a fase pedir):
- `entrevista.md` — banco de perguntas e como conduzir a conversa.
- `ficha_modelo.md` — modelo da ficha (`art/forge/fichas/skill_<id>.md`).
- `licoes.md` — exemplos do piloto e armadilhas já encontradas. **Leia antes da fase 3** e acrescente o que
  aprender no fim.

Regras do projeto que valem o tempo todo:
- **Não rode Gradle** (build, runClient, runServer). O usuário compila e testa no jogo.
- **Não faça commit** a menos que o usuário peça.
- Padrões de jogabilidade moram em JSON (o `skill()` do módulo), nunca fixos no Java.
- **O servidor guarda o jogo, o cliente desenha** (decisão 1): dano, puxão e status no `skill()`; tudo o que é
  visual no `fx()`. Visual nunca bloqueia skill (decisão 7): orçamento se resolve com qualidade e `essential`.
- **Tempos compartilhados:** todo tick (conjuração, impacto, cadência, duração) é uma constante do `CONST`, lida
  pelo `fx()`, pelo `skill()` e pelos sons. Nunca dois números independentes. O QA recusa dano sem visual no mesmo
  tick.
- Guardrails enxutos: o QA reprova só o que você não enxerga; aviso é para julgar olhando a prévia, e o que não se
  aplica se dispensa com justificativa.
- **Toda magia tem gesto:** ponha `"cast_style"` no `skill()` (os seis estilos estão em `docs/CLASSES_MAGO.md` 8.1). Skill de arma não usa: tem
  animação própria.
- **Toda skill nasce com o próprio ícone** (regra do usuário, 2026-12-22): ele é feito nesta mesma sessão, pela forja de
  pixel (regras e comandos em `/forja-item`), entra na ficha, na prévia da parada 2 e na instalação. Item do vanilla como
  ícone provisório não é entrega; skill sem ícone próprio não está pronta.
- **Skill com arma na mão: a prévia mostra todas as armas** (regra do usuário, 2026-12-22): espada, espadão, machado,
  maça, lança, adaga, adagas duplas, katar, e arma com escudo quando ele muda o gesto. Cada uma com o modelo de verdade na
  mão e o próprio vídeo, mesmo que duas usem o mesmo gesto. Nunca agrupar ("uma mão") nem mostrar só uma de exemplo.
- Textos do jogo e das fichas em pt-br primeiro; ids, arquivos e código em inglês.
- Comandos da forja rodam a partir de `art/` (`cd art; python -m forge.fx.v2 ...`).

Modelo recomendado: o visual de efeito é raciocínio espacial e temporal pesado (camadas em 3D ao longo do
tempo). Se a sessão estiver num modelo leve, avise no começo que o resultado tende a sair pior e deixe o usuário
decidir.

---

## Fase 0 — Contexto (sem perguntar nada)

Leia, nesta ordem:
1. `art/forge/fx/README.md`, seção "Motor V2" e as subseções dos passos 5, 6 e 7 — **a API vem daqui, não deste
   arquivo** (o motor evolui; este texto não repete nomes de campo). O vocabulário exato de cada camada está no
   `SCHEMA` de `art/forge/fx/v2/api.py` e no javadoc da classe Java dela (`fx/client/Fx*Layer.java`).
2. `art/forge/sound/README.md` — receitas, estilos, categorias de volume e as **lições de ouvido** (o usuário já
   reprovou sons; não repita o erro).
3. O que o servidor sabe fazer hoje: o javadoc de `src/main/java/com/oldstories/spell/SpellActions.java` (tipos de
   evento e campos), `SkillTimeline.java` (alvo, telegrafia, fases) e `affect_rule/default.json` (quem afeta quem).
4. `docs/GDD.md`: classes, elementos e combate (telegrafia, papéis). A skill é de alguém e cabe num combate.
5. As skills que já existem: `src/main/resources/data/oldstories/oldstories/skill/*.json` e as barras em
   `class/*.json`, para não repetir fantasia nem papel.
6. O exemplo do piloto mais parecido com o pedido (lista em `licoes.md`): abra o módulo em
   `art/forge/fx/skills/` e o cartão em `art/forge/out/fx/<id>/` (se não existir, rode o `build` dele). Estude o que
   fazem bem; não copie a estrutura de camadas: a skill nova tem leitura própria.

Se o usuário já veio com uma descrição ou uma referência (`/forge-skill uma chuva de meteoros...`, GIF de outro
jogo), aproveite tudo o que ela responde e não pergunte de novo. Referência em vídeo ou GIF: **leia quadro a quadro
em fases** (como a Ira de Thor foi lida do GIF do Ragnarok, seção 10.3) antes de perguntar qualquer coisa.

## Fase 1 — Entrevista e proposta

Siga `entrevista.md`: até três rodadas curtas de múltipla escolha (resposta livre sempre possível). A pergunta que
mais decide é **como a skill se lê no meio de uma luta**: o inimigo (e o aliado) vê onde vai doer antes de doer? O
jogador sente o impacto (luz, tremor, som)? Isso escolhe a telegrafia, a forma de alvo e as camadas.

Depois, **proponha 2 ou 3 conceitos** diferentes de verdade (forma de jogo ou leitura, não só cor), cada um com
nome e id, uma frase, fases em uma linha (conjuração → chegada → sustentação → cauda), o momento-assinatura (o
quadro que o jogador vai lembrar), papel em combate e uma ideia de som. O usuário escolhe, mistura ou pede outra
rodada.

Lacuna do motor (camada que não existe, tipo de evento novo, mecânica de classe): **não invente Java por conta
própria**. Diga o que seria preciso (classe nova, o usuário compilando e testando) e pergunte se quer agora ou se
troca por uma combinação do que já existe. Decisões que a especificação deixou em aberto (mecânica do
Elementalista, PvP, skills que exigem fonte de terreno, decisão 10) não se fecham aqui: pergunte.

## Fase 2 — Ficha (PARADA 1)

Escreva `art/forge/fichas/skill_<id>.md` a partir de `ficha_modelo.md`. A ficha deixa decidido: fantasia e papel,
quem conjura e onde fica (barra de classe ou só comando), custo e recarga, alvo e área, **a linha do tempo com
ticks** (fases, eventos de jogo por tick, camadas visuais e de som por fase), telegrafia, o que é `essential`,
números de jogo como ponto de partida, e o que o QA deve avisar de propósito (ex.: clarão forte na chegada).

Mostre a ficha resumida (a linha do tempo numa tabela) e **pare até o usuário aprovar**. Ajuste aqui custa quase
nada; os números de jogo ele ajusta depois no JSON.

## Fase 3 — Visual e som (PARADA 2)

Leia `licoes.md` antes de começar.

1. Crie `art/forge/fx/skills/<id>.py` com `CONST`, `fx()`, `textures()`/`world_textures()`, `PREVIEW`, `sounds()` e
   `skill()` (o README diz o que cada um devolve). Comece pelas **camadas que carregam a leitura** (o que o jogador
   precisa ver para entender a área e o tempo), marque-as `essential`, e só depois o enfeite.
2. Sons: receita nova em `art/forge/sound/receitas/`, feita de **gravações em camadas** da biblioteca CC0
   (`python -m forge.sound.acervo buscar ...`; método e lições em `art/forge/sound/README.md`). Nada de som do Minecraft por cima,
   salvo o do bloco pisado ou quebrado.
3. `python -m forge.fx.v2 build <id>` e critique você mesmo: cartão (8 instantes), GIF, vista de cima contra a área
   de jogo, gráfico de vivas nas três qualidades, avisos do `qa.txt`. Escreva a crítica em 3 linhas: *a área se lê?
   qual é o momento-assinatura e ele aparece no cartão? o que está mais genérico (parece partícula do vanilla)?* —
   e faça essa passada antes de mostrar.
4. **Ícone da skill:** desenhe pela forja de pixel, no estilo dos ícones de skill que já existem, e olhe em tamanho de
   barra ao lado dos outros da classe.
5. Mande ao usuário o ícone, o cartão, o `<ident>.mp4` (prévia com som) e a vista de cima, e **pare até ele aprovar**. Diga
   o que a prévia não mostra (brilho somado real, shaders, tremor, luz do mundo: só no jogo).

## Fase 4 — Comportamento e QA (sem parada)

1. `skill()` lendo o mesmo `CONST`: fases, eventos, tipo de dano (muitos acertos por segundo = tipo com a tag
   `minecraft:bypasses_cooldown` e `hit_interval`; nunca zerar invulnerabilidade à mão), status pelo id do
   `MobEffect`, puxão com `max_speed`. Elemento existente (`Element`); elemento novo é Java.
2. Status com visual no corpo: `status_fx()` e a tag `#oldstories:visual`. Reação entre elementos: `reactions()`
   (só se a ficha pediu; a mecânica de classe está em aberto).
3. Itere até o QA não ter erro e cada aviso estar resolvido ou justificado na ficha.
4. Lacuna genérica do motor (forma de emissor, receita de som, textura comum): vai para a biblioteca
   (`fx/v2/`, `sound/recipes.py`), com o espelho Java quando houver (`sim.py` é a mesma conta do Java: mexeu num
   lado, mexa no outro e rode `python -m forge.fx.v2 selftest`). Registre a lacuna no relatório.

## Fase 5 — Instalação e relatório

1. **Id novo:** `python -m forge.fx.v2 install <id>` (efeitos em `assets/oldstories/fx/`, texturas, sons e
   `sounds.json`, legendas, `skill/<id>.json` em `data/`). **Id que já existe** (as skills antigas `tremor`,
   `water_jet`, `arcane_*`, `stone_lance` refeitas na V2 mantêm o id, decisão 14): copie antes o JSON instalado para
   `art/forge/out/fx/_installed_before_v2/` e diga ao usuário.
2. Barra de classe (`class/<classe>.json`, `skill_bar`): **pergunte** antes de pôr ou trocar uma skill numa barra.
   Ícone: instale o próprio, aprovado na parada 2, e aponte o `icon` do JSON para ele.
3. Lang: o install junta legendas de som; confira nome da skill e mensagens de morte do tipo de dano novo em
   `pt_br.json` e `en_us.json`.
4. Marque a ficha como instalada e acrescente em `licoes.md` o que deu errado e como resolveu (só o que serve a
   outras skills).
5. Relatório final: cartão, vídeo com som, a crítica de 3 linhas, o que ficou abaixo da ficha, lacunas do motor,
   Java mudado (sem compilar) e o **roteiro de teste no jogo**:
   - `/reload` e F3+T; log sem erro da skill; `/oldstories skill list` mostra `oldstories:<id> (V2)`; `/osfx list`
     mostra os efeitos;
   - mobs perto (`/summon zombie`, uns porcos), mirar e `/oldstories skill test oldstories:<id>`; o que esperar em
     cada fase, com os segundos;
   - `/osfx play oldstories:<efeito> <raio> loop 4` para olhar em câmera lenta; `/osfx debug` para o custo;
   - você dentro da área (regra de afetar), de longe (sem tela e sem tremor), em degraus, de noite;
   - `/osfx qualidade baixa`, `/osfx claroes reduzir`, `/osfx tremor 0`: a leitura continua;
   - na barra de uma classe (se o usuário quiser): custo, recarga e interrupção levando dano na conjuração;
   - dois jogos abertos: mesma forma nos mesmos lugares; com shaders, se tiver.
