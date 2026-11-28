# Mob Maker: aprendizados do pilote (Lobo Corrompido)

Documento escrito depois de fazer um mob inteiro (modelo, textura, 4 animações, export) via Blockbench + MCP + GeckoLib. A ideia é servir de base para uma pipeline agêntica e para uma futura skill `mob-maker`, e também para `block-maker`, `npc-maker` e `sprite-maker`. Está organizado em: o que funcionou, o que custou caro, fatos técnicos que eu gostaria de ter sabido no início, e como eu orquestraria da próxima vez.

Tudo aqui vale para qualquer mob. Onde cito o lobo, é só como exemplo.

---

## 1. Resumo executivo

- **Resultado:** o pipeline funciona de ponta a ponta. Saem `.geo.json`, `.animation.json` e PNG, e o `.bbmodel` editável, tudo validado pelo `geckolib_validate_model`.
- **O que deu certo:** descrever o mob como dados (uma spec em Python) e gerar tudo a partir dela. Geometria, UV e textura saem do mesmo arquivo e nunca ficam inconsistentes.
- **O que mais custou:** convenções de eixo e de sinal do Blockbench que eu só descobri errando (seção 4), e pastas/respostas do MCP que dão timeout mas executam.
- **Nada disso foi testado dentro do Minecraft.** O GeckoLib não está no `build.gradle`. Sinais de rotação, pivôs e escala foram validados só no preview do Blockbench. Tratar como "provavelmente certo".
- **Aprovação por etapa foi boa.** Blockout, textura, animações e export, com screenshots em cada parada. Evitou retrabalho grande. Manter.

---

## 2. O fluxo que funcionou

```
conceito (arte/paleta/lore)
   -> spec do mob (grupos, pivôs, cubos, rotações)       [dados]
   -> gen_geo.py  -> .geo.json  -> from_geo_json no Blockbench
   -> gen_texture.py -> PNG 64x64 -> create_texture(data=caminho)
   -> animações: script gera keyframes -> create_animation
   -> screenshots (view offscreen) -> aprovação
   -> geckolib_validate_model -> export geo + animation + PNG
```

Arquivos de referência em `art/tools/`:
- `wolf_spec.py`: **fonte única da verdade**. Grupos (osso, pai, pivô, rotação de repouso), cubos (from/to/origin/rot), packing de UV.
- `gen_geo.py`: gera o `.geo.json` (já compensando o espelhamento de X, ver seção 4).
- `gen_texture.py`: pinta a textura por coordenada de mundo, com a paleta travada.
- `gen_anim.py`: gera curvas senoidais de idle/walk.

Ferramentas MCP que realmente usei:

| Para quê | Ferramenta |
|---|---|
| Criar projeto | `create_project` (format `geckolib_model`) e `geckolib_set_project_settings` |
| Geometria | `from_geo_json` (ver 4.1, é muito melhor que `place_cube`) |
| Textura | `create_texture` com `data` = caminho absoluto do PNG; `delete_texture` |
| Inspeção | `list_outline`, `get_cube_uv`, `get_project_info` |
| Câmera/screenshots | `create_offscreen_view` + `set_camera_angle` |
| Animação | `create_animation`, `manage_keyframes`, `geckolib_set_keyframe_easing`, `animation_timeline` (set_time) |
| Salvar | `export_model` com `codec_id: project` |
| Exportar | `geckolib_export_model`, `geckolib_export_animations`, `geckolib_validate_model` |
| Desfazer import | `undo` |

Não precisei de `risky_eval` nem de `emulate_clicks` em nenhum momento. Dá para fazer o fluxo inteiro sem eles.

---

## 3. Coisas que eu gostaria de ter sabido antes de começar

### 3.1 Sobre as ferramentas
1. **Os schemas do MCP são carregados sob demanda.** Chamar uma ferramenta sem carregar o schema falha. Carregar em lote no começo: `create_animation`, `manage_keyframes`, `geckolib_set_keyframe_easing`, `geckolib_export_*`, `geckolib_validate_model`, `export_model`, `set_camera_angle`, `capture_screenshot`, `list_outline`, `get_cube_uv`, `undo`, `delete_texture`, `from_geo_json`.
2. **Quase todas as ferramentas ficam desabilitadas até existir um projeto aberto.** `get_capabilities` com `include_tools: true` mostra o estado, mas antes do projeto quase tudo aparece `enabled: false`. Não é erro.
3. **Alguns schemas "somem" e voltam durante a sessão** (aparecem avisos de ferramenta indisponível). Recarregar com ToolSearch quando acontecer, não procurar outra via.
4. **A resposta do MCP dá timeout em chamadas pesadas** (`from_geo_json`, às vezes `get_project_info` logo depois). A operação **completa mesmo assim**. Nunca repetir a chamada de cara: isso duplica geometria. Conferir com `list_outline`/`get_project_info` (contagem de cubos e grupos) e, se ainda falhar, com um screenshot offscreen.
5. **`capture_app_screenshot` pode mostrar imagem velha** quando a janela do Blockbench está escondida ou coberta (o aviso aparece na resposta). Para ver o estado real, usar sempre uma **view offscreen** (`create_offscreen_view` + `set_camera_angle`). Ela renderiza sob demanda.
6. **A resolução do projeto nasce 16×16** e `create_texture` com 64×64 **não** muda isso. Quem define a resolução é o `texture_width/height` do geo importado por `from_geo_json`. Sem isso o box UV sai errado.
7. **Importar um geo nomeia todos os cubos com o nome do osso** (vários cubos chamados `body`). `get_cube_uv` e `modify_cube` por nome falham ("not found"). Usar o UUID de `list_outline`.
8. **Não existe ferramenta MCP para importar animação de arquivo.** `create_animation` só aceita JSON inline com todos os ossos. Para animações grandes isso significa colar 5–8 KB de JSON na chamada. Funciona, mas é frágil e caro em tokens (ver 6.3).
9. **`create_animation` só cria keyframes lineares.** Easing do GeckoLib é uma segunda chamada por osso e canal (`geckolib_set_keyframe_easing`). Planejar poucos easings, só onde o feel importa.
10. **`create_texture` recusa o mesmo arquivo duas vezes** ("This image path is already loaded"). Para recarregar uma textura retocada: apagar a antiga primeiro (`delete_texture`) e criar de novo, ou versionar o nome do arquivo.

### 3.2 Sobre o ambiente Windows
- **Python em Git Bash:** caminhos `/c/dev/...` salvam, mas o mesmo Python não os abre de volta pelo `Image.open`. Usar sempre `C:/dev/...` em scripts Python.
- **`python -I` (modo isolado) remove a pasta do script do `sys.path`.** Imports locais (`from wolf_spec import ...`) quebram. Só usar `-I` para código que lê dados não confiáveis, não para os scripts do projeto.
- O `cwd` do shell reseta a cada comando. Usar caminhos absolutos.

### 3.3 Sobre o contexto do projeto
- A escala vanilla de referência: o lobo vanilla tem corpo de 6×6×9 e ombro a ~14 px do chão. "Um pouco maior" = ombro entre 16 e 18 px e comprimento total (focinho à ponta da cauda) por volta de 35–40 px. Meu primeiro blockout tinha 45 px e parecia um estegossauro.
- Dimensões de cubo **inteiras** (largura/altura/profundidade) deixam o box UV limpo. Posições podem ser fracionárias.
- Orçamento de textura: 39 cubos ocuparam 60 das 64 linhas em 64×64. Para um mob com mais de ~45 cubos, ou subir para 128×128 ou compartilhar UV entre cubos pequenos. Decidir isso **antes** do blockout.

---

## 4. Convenções técnicas verificadas (a parte mais valiosa)

Tudo abaixo foi **medido em screenshots**, não suposto. Coordenadas: Y para cima, a frente do mob é **−Z** (norte), e **+X é o lado direito do mob** (leste).

### 4.1 Importar geometria: usar `from_geo_json`, não `place_cube`
`place_cube` exige uma chamada por grupo mais uma por conjunto de cubos, e o box UV precisa de `uv_offset` calculado à mão. Gerar um `.geo.json` Bedrock 1.12.0 com todos os ossos e cubos e importar de uma vez foi uma ordem de grandeza mais rápido. Também fixa `texture_width/height`.

### 4.2 A importação Bedrock espelha o eixo X
Um osso em `x = +3` no geo aparece em `x = −3` no Blockbench. Isso inverte também o sinal de rotações em Y e Z. Descobri depois do primeiro import (as costelas "da direita" apareceram na esquerda). Compensação no `gen_geo.py`:

```
pivô:       x' = -x
cubo:       origin_x' = -(to_x)
rotação:    (rx, ry, rz) -> (rx, -ry, -rz)
```

Assim a spec fica escrita nas coordenadas "como eu quero ver no Blockbench".

### 4.3 O sinal da rotação em X também é invertido na importação
Um osso com `rotation: [-25, 0, 0]` no geo vira **+25** no Blockbench. Consequência prática: escrevi a cauda e os jarretes com o sinal errado duas vezes. Regra para a spec (valores como o Blockbench os mostra):

| Rotação X positiva em... | Efeito |
|---|---|
| osso cuja ponta está em +Z (cauda) | a ponta **desce** |
| osso cuja ponta está em −Z (cabeça, focinho) | a ponta **sobe** |
| perna (pé abaixo do pivô) | o pé vai para **frente** (−Z) |
| mandíbula articulada atrás | abrir a boca = rotação X **negativa** |

No geo exportado o GeckoLib/Bedrock aplicam a conversão de volta. **Isso não foi verificado dentro do jogo.**

### 4.4 Mapa de faces do box UV (verificado com `get_cube_uv`)
Para um cubo de tamanho `w × h × d` com `uv_offset = (u, v)`:

| Face | Retângulo na textura | Direção do pixel x |
|---|---|---|
| `east` (+X) | `(u, v+d)` tamanho `d × h` | cresce para a **frente** (−Z) |
| `north` (frente, −Z) | `(u+d, v+d)` `w × h` | cresce para −X |
| `west` (−X) | `(u+d+w, v+d)` `d × h` | cresce para **trás** (+Z) |
| `south` (trás, +Z) | `(u+2d+w, v+d)` `w × h` | cresce para +X |
| `up` | `(u+d, v)` `w × d` | esquerda = +X, parte de baixo da imagem = frente |
| `down` | `(u+d+w, v)` `w × d` | invertida; raramente visível |

O pixel y cresce para baixo nas faces laterais. Com isso dá para pintar por **coordenada de mundo** (X, Y, Z do centro do pixel), que é o que o `gen_texture.py` faz: manchas, cavidades e feridas continuam coerentes entre faces vizinhas.

### 4.5 Animações
- **Valores são aditivos ao pose de repouso do osso.** Uma perna com rotação de repouso +20 e keyframe +10 fica em +30. Pensar sempre em deltas.
- **Posição:** em ossos do mob olhando para −Z, mover para **frente = Z negativo**. Confirmado no bote do ataque.
- **Pernas na raiz, não filhas do corpo.** Assim o corpo balança sem arrastar as patas, mas aí os ossos das pernas precisam receber a mesma `position` do corpo em animações de deslocamento (bote, recuo do `hurt`).
- **Crescimentos pulsantes:** `scale` uniforme em um osso por crescimento, com pivô na base. Cada um com fase diferente, senão pulsam todos juntos e parece máquina.
- **Loop fechado:** primeiro e último keyframe de um loop devem ter valores idênticos (a senoide amostrada em N pontos + o ponto N+1 igual ao ponto 0).
- **Idle e walk gerados por script** (senoides amostradas em 8 pontos por ciclo) ficaram bons e são reproduzíveis. **Attack e hurt são melhores à mão**, porque dependem de tempos e de leitura.
- **Telegrafia do ataque:** a regra do GDD é "recuo e abaixar 0,5 s antes do bote". Funcionou como uma sequência com sinais redundantes: corpo desce, cabeça baixa, mandíbula entreaberta, cauda sobe, crescimentos incham, tremor leve. O jogador lê o ataque por vários canais ao mesmo tempo.

### 4.6 Textura procedural
- **Paleta travada:** a spec contém as 35 chaves e o script faz `assert` de que só cores da paleta foram usadas. Pegou erros de graça.
- **Estrutura que funcionou:** `fur()` base (ruído em faixas na direção do corpo) + `corruption()` (campo contínuo `0.14 + 0.40·lado + ruído`) + overrides por peça (olhos, dentes, costelas, cavidade, osso exposto).
- **Assimetria vem do campo, não de desenho manual.** O fator de lado `(X + 1.5)/6` faz o lado +X apodrecer mais, de forma consistente.
- **Eu errei a luminosidade na primeira passada:** o escurecimento de "embaixo" (`Y < 10.5`) pegou as pernas inteiras. Resultado: lobo preto-arroxeado ilegível. Escurecer só a face `down` e a faixa inferior do **tronco**.
- **Detalhes pequenos (olho, narina) somem em 64×64** quando o cubo da cabeça tem 6 px de largura. Um olho com 1–2 px e uma ferida pingando ao lado leu melhor do que tentar desenhar um olho "completo".
- **A cor "acesa" (Ferida #c25a8c)** foi usada só em olhos e feridas, como manda a direção de arte. Se for emissiva em jogo, isso pede uma máscara separada (não feito).

---

## 5. Erros que eu cometi e que custaram ciclos

| # | O que aconteceu | Custo | Como evitar |
|---|---|---|---|
| 1 | Primeiro import sem compensar o espelho de X | 1 undo + reimport | Usar a transformação da 4.2 desde o início |
| 2 | Sinal de rotação em X (cauda subindo em vez de cair; jarrete ao contrário) | 1 undo + reimport | Tabela da 4.3 no topo da spec |
| 3 | Mob grande demais (45 px) com cauda reta | Reescrever as dimensões da cauda e corpo | Definir comprimento total alvo antes dos cubos |
| 4 | Textura escura demais, pernas todas "podres", osso exposto invisível | 1 ciclo de retexturização | Rodar uma passada de previsão em PNG ampliado **antes** de carregar no Blockbench |
| 5 | `from_geo_json` deu timeout e eu quase repeti a chamada | Risco de geometria duplicada | Conferir contagem de cubos primeiro (ver 3.1, item 4) |
| 6 | Ler a spec com `-I` e quebrar import | 1 comando perdido | Não usar `-I` em scripts próprios |
| 7 | Mandíbula com pivô no topo do cubo: aberta parece solta | Visual ruim no quadro do bote | Pivô da mandíbula no centro **traseiro** do cubo, não no topo |
| 8 | Preview do app com imagem velha | Cheguei a duvidar do resultado | Só view offscreen |
| 9 | Nomes de cubo duplicados (`body` x3) | Perda de tempo com `get_cube_uv` | Usar UUIDs desde o começo |

---

## 6. Melhorias propostas para a próxima

### 6.1 Spec como dado (JSON), não como código Python
O `wolf_spec.py` mistura dados e código. Para uma pipeline, a spec do mob deve ser um **`mob.json`** (alinhado com a regra do projeto de que defaults ficam em JSON):
```
mob.json: { id, nature, scale_target, texture_size,
            bones: [{name, parent, pivot, rotation, cubes:[{name, from, to, rot, rot_pivot}]}],
            paint: { side_bias, parts: {part_name: rule_name, ...} },
            animations: { idle: {...}, walk: {...}, attack: {...}, hurt: {...} } }
```
E ferramentas genéricas (`gen_geo`, `gen_texture`, `gen_anim`) que só leem o JSON e uma biblioteca de regras de pintura.

### 6.2 Biblioteca de partes e regras reutilizáveis
Os blocos que reaproveitaria em qualquer quadrúpede: cadeia de cauda segmentada, par de pernas com jarrete, cabeça com mandíbula articulada, grupo de crescimentos com pulso. Regras de pintura: `fur`, `corruption`, `bone`, `cavity`, `gradient_growth`. Para bípedes (NPC, Humanoide) a biblioteca precisa de braços e torso, e a tabela de sinais da 4.3 muda (membro vira "pé abaixo do pivô").

### 6.3 Animações: tirar o JSON gigante do prompt
Hoje a animação passa pelo contexto do modelo (colar 7 KB). Opções, da mais simples à mais ambiciosa:
1. Gerar os keyframes por script e, em vez de colar à mão, **dividir em várias chamadas por grupo de ossos** (corpo+cabeça, pernas, cauda, crescimentos). Menos risco por chamada.
2. Pedir/criar uma ferramenta MCP para `import_animation(path)`. Seria o ideal.
3. Gerar o **`.bbmodel` direto por script** (é JSON), incluindo textura embutida e animações, e abrir o arquivo no Blockbench. Não verifiquei se há ferramenta para "abrir arquivo" sem usar diálogo. **Em aberto.**

### 6.4 Checagens automáticas (QA) antes de pedir aprovação
Adicionar um passo de verificação que não depende do meu olho:
- Validar com `geckolib_validate_model` (já uso).
- Checar **todas** as cores do PNG contra a paleta (já faço no script).
- Checar que as bounding boxes batem com a escala-alvo.
- Checar que os pés tocam o chão (`min Y` dos cubos das patas = 0 no repouso, depois do jarrete). Hoje os pés da pata traseira ficam ~0,4 px acima do chão.
- Renderizar uma folha de contato padronizada (frente, lado, 3/4 dos dois lados) automaticamente e anexar à aprovação.

### 6.5 Documentar a decisão de assimetria
No lobo, o "lado arruinado" é uma decisão de design que atravessa geometria (costelas, espinhos), textura (campo de corrupção) e animação (pata dianteira direita manca). Isso precisa estar no `mob.json` como um campo (`ruined_side: +X`) para que as três etapas concordem sem eu ter que lembrar.

---

## 7. Como eu orquestraria (para a sua pipeline agêntica)

### 7.1 O Blockbench é um recurso singleton
Só existe **um projeto ativo** e as chamadas MCP agem sobre ele. Dois agentes não podem editar modelos diferentes ao mesmo tempo no mesmo Blockbench. O que dá para paralelizar é a **geração de arquivos** (spec, geo, PNG, keyframes), que é só Python. A etapa que usa o Blockbench (importar, renderizar, validar, exportar) tem que ser serializada.

### 7.2 Etapas e responsáveis sugeridos
| Etapa | Entrada | Saída | Paralelizável? | Gate humano |
|---|---|---|---|---|
| 0. Briefing | lore, paleta, silhueta | `mob.json` (rascunho) | não | **sim** (aprovar silhueta e escala) |
| 1. Blockout | `mob.json` | `.geo.json` + previews | gera em paralelo, importa em série | **sim** |
| 2. Textura | `mob.json` + blockout aprovado | PNG + previews | **pode rodar ao mesmo tempo que 3** (só geração) | **sim** |
| 3. Animação | `mob.json` + blockout aprovado | keyframes | idem | **sim** |
| 4. Export + validação | tudo | arquivos em `art/export/` + relatório | não | resumo |

Texturas e animações dependem do blockout aprovado, mas **não uma da outra**. Aprovar o blockout e liberar os dois em paralelo reduz o tempo total.

### 7.3 Gates que mantenho
- **Blockout** é o gate mais importante: mudar a silhueta depois custa refazer UV, textura e animação.
- Screenshots em **quatro ângulos fixos** e o mesmo enquadramento em todos os mobs, para a aprovação ser rápida e comparável.
- Cada etapa salva o `.bbmodel` e um preview numerado (`01_blockout.png`, `02_texture.png`, `03_animations.png`), como fiz.

### 7.4 O que a skill `mob-maker` deveria conter
1. Os fatos técnicos da seção 4 (como referência, não para eu redescobrir).
2. Um checklist de pré-voo: carregar schemas, abrir view offscreen, criar projeto, definir settings, ler a paleta e o GDD.
3. Os templates/scripts de `art/tools/`.
4. As regras de segurança: não usar `risky_eval`/`emulate_clicks`, não mexer em `src/` nem em `build.gradle` sem aprovação, não rodar Gradle.
5. O formato do relatório final (o que foi feito, nomes de ossos e animações, o que falta para integrar).

As skills `block-maker`, `npc-maker` e `sprite-maker` compartilham parte disso: **paleta travada**, **geração por script a partir de dados**, **aprovação por etapa com preview**. Vale extrair uma camada comum (`art-common`) com a paleta em JSON, o gerador de folha de contato e as regras de validação, e deixar cada skill só com o que é específico (UV de cubo, grids 16×16, skins 64×64).

---

## 8. O que ainda não sei (riscos abertos)

- **Funciona no jogo?** Não testei. Itens a verificar na integração: o modelo aparece do lado certo, os sinais de rotação/posição do `.animation.json` estão corretos, o bote não atravessa o chão, a pose de repouso (jarretes, cauda) não está torta.
- **Emissivo:** olhos e feridas em Ferida deveriam brilhar (a direção de arte diz que só Lume e Ferida podem). Exige uma máscara e uma camada de glow no renderer. Não feito.
- **Hitbox e escala real** (blocos × pixels): precisa de conferência no mod.
- **Plugin MCP:** versão fixada `1.10.1`. Se mudar, reconferir o comportamento de `from_geo_json` e das convenções de sinal.
- **Qualidade da textura procedural:** ficou legível e coerente com a direção de arte, mas é "limpa" demais. Retoque manual ainda melhoraria. Decidir se a pipeline aceita isso ou se prevê uma etapa humana de retoque.

---

## 9. Checklist rápido para o próximo mob

```
[ ] ler GDD (lore, natureza) e a arte conceitual; definir ruined_side/assimetria
[ ] definir escala-alvo (comprimento, ombro) e tamanho de textura (64 ou 128)
[ ] escrever mob.json: ossos, pivôs, cubos inteiros, rotações NA CONVENÇÃO DO BLOCKBENCH
[ ] gerar geo com compensação de X; importar via from_geo_json; conferir contagem
[ ] screenshots (view offscreen) frente/lado/3-4 x2 -> aprovação do blockout
[ ] pré-visualizar a textura em PNG ampliado ANTES de carregar; carregar; apagar a antiga
[ ] screenshots -> aprovação da textura
[ ] animações: idle/walk por script, attack/hurt à mão; easing só onde importa
[ ] quadros-chave por set_time + screenshot -> aprovação
[ ] geckolib_validate_model; exportar geo + animation + PNG; salvar .bbmodel
[ ] resumo: ossos, animações, o que falta no código do mod
```
