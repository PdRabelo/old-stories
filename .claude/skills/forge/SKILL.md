---
name: forge
description: Cria um mob (monstro) completo do Old Stories pela forja de código (art/forge) — entrevista sobre o conceito, ficha aprovada, geometria e textura, animações, comportamento em JSON (ataques, habilidades, loot, spawn), instalação no mod e entrada no bestiário. Use quando o usuário digitar /forge ou pedir para criar, forjar ou desenhar um mob, monstro, criatura ou boss novo. Não serve para NPC; para item, ícone, bloco, peça de bloco ou ponto de coleta, use /forja-item.
---

# /forge — criar um mob do começo ao fim

Você vai conduzir a criação de um mob em cinco fases, com **três paradas** para o usuário aprovar
(a ficha, a forma e a folha de revisão das animações). O resto você verifica sozinho pelas prévias e pelo `qa.txt`.

Arquivos de apoio nesta pasta (leia quando a fase pedir):
- `entrevista.md` — banco de perguntas e como conduzir a conversa.
- `ficha_modelo.md` — modelo da ficha do mob.
- `bestiario_modelo.md` — modelo da entrada no `docs/BESTIARIO.md`.
- `licoes.md` — armadilhas já encontradas. **Leia antes da fase 3** e acrescente o que aprender no fim.

Regras do projeto que valem o tempo todo:
- **Não rode Gradle** (build, runClient, runServer). O usuário compila e testa no jogo.
- **Não faça commit** a menos que o usuário peça.
- Padrões de jogabilidade moram em JSON, nunca fixos no Java.
- Guardrails enxutos: o `qa.txt` reprova só o que você não enxerga (e as regras de lore); avisos são
  para julgar olhando a prévia.

Modelo recomendado: geometria e animação são a parte de raciocínio espacial mais pesado do projeto.
Se a sessão estiver num modelo leve, avise o usuário no começo que o resultado tende a sair pior e
deixe ele decidir se troca.

---

## Fase 0 — Contexto (sem perguntar nada)

Leia, nesta ordem:
1. `art/forge/README.md` — **a API do motor vem daqui, não deste arquivo** (o motor evolui; este
   texto não repete nomes de função). Inclui o modo de cor, marchas, plano de corpo, avisos e prévias.
2. `docs/GDD.md`: §9.1 (naturezas), a tabela de regiões/biomas e a seção de combate (ataques
   telegrafados, mobs com papéis).
3. `art/palette.json` — direção de matiz da casa (não é mais gaiola de cor, ver README).
4. `docs/BESTIARIO.md` — o que já existe, para não repetir conceito e manter coerência de mundo.
5. `src/main/java/com/oldstories/mob/MobDefinition.java` e `mob/ability/MobAbilities.java` — o que o
   JSON de mob e as habilidades **já suportam hoje**.
6. As referências de qualidade e um mob de exemplo com o plano de corpo mais parecido com o pedido (lista em
   `licoes.md`: "Referências de qualidade" e "Outros exemplos por plano de corpo"). As referências são o **piso**:
   estude o que fazem bem, não copie forma, cor nem script; o mob novo precisa de silhueta própria.

Se o usuário já veio com uma descrição (`/forge um lagarto de lava que...`), aproveite tudo o que ela
responde e não pergunte de novo.

## Fase 1 — Entrevista e proposta

Siga `entrevista.md`. Em resumo: três rodadas curtas de perguntas de múltipla escolha (com resposta
livre sempre possível), e depois **você propõe 2 ou 3 variações do conceito** — com nome, uma frase,
silhueta e golpe assinatura — para o usuário escolher ou misturar. Traga ideias; não seja só
questionário.

O papel do mob define o **orçamento de detalhe** (ordem de grandeza, não regra):

| Papel | Cubos | Animações |
|---|---|---|
| comum | 40–100 | idle, walk, 1–2 ataques, hurt |
| elite | 100–180 | + run, 3–4 ataques |
| mini-boss / boss | 180+ | + habilidades especiais, intro/rugido, fases se fizer sentido |

## Fase 2 — Ficha (PARADA 1)

Escreva `art/forge/fichas/<id>.md` a partir de `ficha_modelo.md`. A ficha tem que deixar decidido:
silhueta e proporções, **ponto focal**, direção de cor, lista de articulações (derivada das
animações), cada animação com o que acontece nela, cada ataque com **preparação / impacto /
recuperação** em segundos, habilidades, drops, spawn e o que vai para o bestiário.

Mostre a ficha resumida ao usuário e **pare até ele aprovar**. Ajustes aqui custam quase nada.

Habilidade que o motor não tem (ver `MobAbilities`): **não invente Java por conta própria**. Diga ao
usuário o que seria preciso (uma classe nova de habilidade, ele compilando e testando) e pergunte se
quer isso agora, ou se troca por uma combinação das habilidades e ataques que já existem.

## Fase 3 — Forma (PARADA 2)

1. Crie `art/forge/mobs/<id>.py` com geometria e pintura, seguindo o README (k=2, meio pixel, modo de
   cor livre, plano de corpo declarado, referência para a prévia lado a lado quando houver imagem).
2. `python -m forge build <id>` a partir de `art/`. Ao iterar, use o build parcial: `--anim <nome>` (QA e prévias só de uma
   animação) ou `--no-previews`; o build completo com `--gif` fica para a conferência final.
3. Critique você mesmo: `01_contact.png`, close da cabeça/foco, silhuetas, comparação com a
   referência e os avisos do `qa.txt`. Itere até a forma bater com a ficha. Aviso que não se aplica
   ao conceito se dispensa com justificativa (como o README explica), não se ignora calado.
4. Mande ao usuário o contato, o close e a comparação, e **pare até ele aprovar a forma**. Não
   anime antes: animação em cima de geometria errada é trabalho jogado fora.

## Fase 4 — Animação, marchas e comportamento (PARADA 3: folha de revisão)

1. Escreva as animações da ficha. Ataques de corpo inteiro: antecipação → ação → continuação →
   acomodação; peso numa perna, pé plantado, quadril que prepara, braço livre de contrapeso, cabeça
   que mantém o olhar.
2. **Tempos compartilhados:** o instante de impacto de cada golpe é uma constante única no script,
   usada tanto na animação quanto no `tick` do dano/efeito no JSON. Nunca dois números
   independentes.
3. Marchas: declare as animações de locomoção como marchas (README). Mob que às vezes é rápido
   precisa de uma marcha de corrida; o `qa.txt` avisa quando falta.
4. Comportamento no mesmo script (o build emite o mob JSON): atributos coerentes com o papel e o
   nível, ataques, habilidades, drops, sons e partículas.
5. Build e confira os `03_anim_*.png` (pé deslizando, membro atravessando o corpo, cabeça
   enfiando no chão) e os avisos de marcha. Corrija sozinho o que enxergar. Com `--gif`, os GIFs
   dos golpes trazem as partículas do JSON, um boneco-alvo do tamanho de um jogador e a área de acerto no chão (`forge/mobfx.py`): confira se o efeito sai
   onde a arma está e se o golpe pega onde a arma chega. O `qa.txt` traz uma linha `alcance` por golpe (modelo
   contra caixa de acerto) e, nos golpes com efeito preso à arma, uma linha `mira` (a lâmina passa por quem está na frente na hora do acerto?). Primeiro
   corrija a pose até a `mira` ficar OK; só depois acerte o `reach`.
6. **Folha de revisão (sempre, todo mob):** `python -m forge revisao <id>` (README, "Folha de revisão das
   animações"). Escreva antes o roteiro `art/forge/fichas/<id>.revisao.json` com grupos na ordem da luta, uma nota
   curta do que acontece em cada animação, a camada de fase (boss) e os companheiros (mob que nasce deste). Leia a
   régua de escorregão e o aviso de joelho invertido (bípede de gente: declare `m.human_knees`) e corrija o
   vermelho que for defeito seu antes de mostrar.
   Publique a página como artifact com `publish_files` usando a lista de `out/<id>/revisao/arquivos.json`
   (título "<Nome>, animações", ícone `film`) e anote o endereço na ficha (linha "Revisão:"); nas rodadas
   seguintes republique no **mesmo** artifact (slug e versão), nunca um novo. Mande o link e **pare até o parecer**.
7. **Parecer:** o usuário cola o texto do botão "Copiar parecer". Antes de mexer em qualquer animação, salve o texto
   num arquivo e rode `python -m forge revisao <id> --parecer <arquivo>` (grava `fichas/<id>.parecer.json` com o
   hash de cada animação). Resuma a lista de refazer em grupos de causa comum (ex.: "sombra sem vida" em várias) e
   registre na ficha ou no doc do mob. Refaça, rode `revisao` de novo (só os GIFs que mudaram são refeitos;
   aprovada e sem mudança já vem marcada) e republique. Repita até tudo aprovado; aprovação condicional ("aprovada,
   contanto que...") vira tarefa anotada para a etapa que a cumpre (efeitos, som), não bloqueia a instalação.

## Fase 5 — Instalação, bestiário e relatório

1. Só com a folha de revisão aprovada: `python -m forge build <id> --install` (id novo; nunca sobrescreva outro mob
   sem o usuário pedir).
2. Lang (`en_us.json` e `pt_br.json`) se o mob precisar de texto além do `name`.
3. Spawn: zonas de spawn moram no save do mundo (`<mundo>/oldstories/spawn_zones/<id>.json`, ver
   `zone/SpawnZone.java`). Escreva na ficha a entrada sugerida e **pergunte** antes de gravar em
   qualquer save.
4. Acrescente a entrada em `docs/BESTIARIO.md` (modelo em `bestiario_modelo.md`). Lore só se o
   conceito tiver; mob que é "só um monstro" fica com a entrada curta.
5. Acrescente em `licoes.md` o que deu errado e como resolveu (só o que serve a outros mobs).
6. Relatório final ao usuário: o link da folha de revisão aprovada, o que ficou abaixo da ficha, e o roteiro de teste no
   jogo: `/reload`, `/oldstories spawn oldstories:<id>`, o que conferir (pé no chão passeando e
   perseguindo, troca de marcha, dano no quadro do golpe, brilho, hitbox).
