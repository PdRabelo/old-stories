---
name: forja-item
description: Cria um item, ícone, bloco, peça 3D de bloco ou ponto de coleta do Old Stories pelas forjas de código (art/forge/pixel e art/forge/block): entrevista, ficha aprovada, silhueta e forma, pintura com cor livre, textura animada, QA, instalação no mod e roteiro de teste. Use quando o usuário digitar /forja-item ou pedir para criar, forjar, desenhar ou repintar uma arma, cajado, poção, comida, ferramenta, ícone de skill ou de efeito, bloco, família de blocos, móvel, placa, lanterna, textura conectada, minério, cristal ou erva coletável. Não serve para mob (use /forge), NPC, partícula ou efeito de skill.
---

# /forja-item — criar um item, bloco ou ponto de coleta do começo ao fim

Cinco fases com **duas paradas** para o usuário aprovar (a ficha e a forma). O resto você verifica sozinho
pelas prévias e pelo `qa.txt`. Mesma estrutura do `/forge` dos mobs; a especificação que fundou esta forja é
`docs/FORJA_ITENS_V3.md` (seção 9 e o "Feito", que conta o piloto).

Arquivos de apoio nesta pasta (leia quando a fase pedir):
- `entrevista.md` — banco de perguntas, a escala de investimento e como escolher o tipo da peça.
- `ficha_modelo.md` — modelo da ficha (`art/forge/fichas/item_<id>.md`).
- `licoes.md` — referências de qualidade e armadilhas do piloto. **Leia antes da fase 3** e acrescente o que
  aprender no fim.

Regras do projeto que valem o tempo todo:
- **Não rode Gradle** (build, runClient, runServer). O usuário compila e testa no jogo.
- **Não faça commit** a menos que o usuário peça.
- Padrões de jogabilidade moram em JSON, nunca fixos no Java. O mundo é indestrutível (sem quebra de bloco).
- Guardrails enxutos: o QA reprova só o que você não enxerga (limites do formato, z-fighting, elemento solto,
  regra de lore); aviso é para julgar olhando o cartão, e o que não se aplica se dispensa com justificativa.
- Textos do jogo e das fichas em pt-br primeiro; ids, arquivos e código em inglês.
- Comandos da forja rodam a partir de `art/` (`cd art; python -m forge.pixel ...`).

Modelo recomendado: peça 3D (item na mão, móvel, ponto de coleta) é raciocínio espacial pesado. Se a sessão
estiver num modelo leve, avise no começo que o resultado tende a sair pior e deixe o usuário decidir.

---

## Fase 0 — Contexto (sem perguntar nada)

Leia, nesta ordem:
1. O README do módulo que a peça vai usar — **a API vem daqui, não deste arquivo** (o motor evolui; este texto
   não repete nomes de função):
   - item, ícone de skill ou de efeito: `art/forge/pixel/README.md` (V3, tipos, `held3d`, animação, molduras);
   - bloco, peça, família, textura conectada, ponto de coleta: `art/forge/block/README.md` e
     `art/forge/block/RECEITAS.md` (o checklist "Antes de qualquer peça" vale sempre).
   Na dúvida sobre um parâmetro, o docstring do módulo (`parts.py`, `materials.py`, `pieces.py`, `node.py`,
   `elements.py`) é a fonte; o desenho ASCII de cada parte está lá.
2. `docs/GDD.md`: §3 (lore: Véu, Antigo Império, Mácula, Imutáveis), §4 (reinos, raças, biomas) e §5
   (facções). A peça é de alguém e vem de algum lugar.
3. `art/palette.json` — direção de matiz da casa (espinha, não gaiola).
4. Se for bloco do Reino/Campina: `docs/VITRINE_1_BLOCOS.md`. Se o id pedido tem ficha lá, ela já responde
   quase toda a entrevista (para que serve, o que transmite, como errar); use-a e pergunte só o que falta.
5. O que já existe, para não repetir conceito e manter coerência: `art/forge/pixel/items/`,
   `art/forge/block/blocks/` e `src/main/resources/oldstories_items.json` / `oldstories_blocks.json`.
6. As referências de qualidade de `licoes.md` do tipo mais próximo do pedido: abra o arquivo e o cartão em
   `art/forge/out/` (se não existir, rode o build dele). São o **piso**: estude o que fazem bem, não copie.

Se o usuário já veio com uma descrição (`/forja-item uma lanterna de ferreiro que...`), aproveite tudo o que
ela responde e não pergunte de novo.

## Fase 1 — Entrevista e proposta

Siga `entrevista.md`: até três rodadas curtas de múltipla escolha (resposta livre sempre possível). A
primeira pergunta que importa é **como a peça vai ser vista no jogo** (na mão, no slot, na parede a 8 blocos,
de cima no mapa, passando a 40 blocos/s); ela decide o tipo e onde vai o detalhe.

Depois, **proponha 2 ou 3 conceitos** diferentes de verdade (silhueta ou leitura, não só cor), cada um com
nome e id, uma frase, silhueta, ponto focal, tipo da forja e uma ideia de cor e material. O usuário escolhe,
mistura ou pede outra rodada.

Tipo que o motor não tem (porta, bloco de 2 de altura, item com comportamento novo, efeito de encantamento):
**não invente Java por conta própria**. Diga o que seria preciso (classe nova, o usuário compilando e
testando) e pergunte se quer agora ou se troca por um tipo que já existe.

## Fase 2 — Ficha (PARADA 1)

Escreva `art/forge/fichas/item_<id>.md` a partir de `ficha_modelo.md`. A ficha deixa decidido: tipo da
forja, como é visto, silhueta escolhida, ponto focal, materiais, direção de cor, investimento **em palavras**
(nunca um rótulo de raridade), perspectivas e, conforme o tipo: estágios, arranjos, faces e regras de coleta
(ponto de coleta); faces e suporte (peça de bloco); partes da conexão (móvel, coluna, viga); animação e quando
ela toca (item); família da moldura (skill).

Mostre a ficha resumida e **pare até o usuário aprovar**. Ajuste aqui custa quase nada.

## Fase 3 — Silhueta e forma (PARADA 2)

Leia `licoes.md` antes de começar.

1. **Silhueta primeiro.** Item: `silhouettes()` com 2 a 4 opções e `python -m forge.pixel silhouettes <id>`.
   Peça de bloco ou ponto de coleta: as caixas grandes com uma pintura qualquer, build, e olhe a linha
   "6 blocos" do cartão. Se não lê ali, detalhe nenhum salva.
2. Escreva a forma no arquivo do módulo (`pixel/items/<id>.py` ou `block/blocks/<id>.py`), começando de um
   exemplo do mesmo tipo (lista em `licoes.md`). Item 3D: o ícone e o `model3d()` usam as mesmas rampas
   (constantes do arquivo), para o QA de cor ícone × 3D bater.
3. Build (`python -m forge.pixel build <id>` / `python -m forge.block build <id>`) e critique você mesmo:
   cartão (slots ao lado do vanilla; perspectivas do 3D; fundos, distâncias e luz baixa da peça), silhuetas e
   avisos do QA. Bloco que só se julga montado (telhado, calçamento, chão, planta de campo): instale em ensaio
   (`python -m forge.block install --ensaio <id>`) e olhe a cena do olho (`cd worldgen; python -m mesa olho
   cena:telhado|rua|campo --blocos <id> --ensaio`). Escreva a crítica em 3 linhas: *lê como o quê de longe? o que está mais genérico? o que eu
   mudaria com mais uma passada?* — e faça essa passada antes de mostrar.
4. Mande ao usuário o cartão, o close e a comparação com o vanilla (e a vitrine, se for peça de construção) e
   **pare até ele aprovar a forma**. Não pinte fino nem anime antes: detalhe em cima de forma errada é
   trabalho jogado fora.

## Fase 4 — Pintura, animação e QA (sem parada)

1. Materiais, desgaste nas bordas e onde a mão pega, ponto focal com o maior contraste da peça e o resto um
   ou dois tons mais calmo.
2. Animação de textura, se a ficha pediu: item mágico vivo = **pulso na textura** (padrão); halo só com o
   usuário pedindo (ver `licoes.md`). Consumível que balança só quando quem segura anda.
3. Itere sozinho pelas prévias até o QA não ter erro e cada aviso estar resolvido ou justificado. O QA é
   necessário, não suficiente: o cartão tem que convencer.
4. Lacuna do motor (falta uma parte, material ou opção): se for genérica, ela vai para a biblioteca
   (`parts.py`, `materials.py`, com docstring e desenho ASCII), sem mudar o comportamento de quem já usa;
   nunca reescreva no arquivo da peça o que a biblioteca devia dar. Mudança em `forge/color.py` exige o teste
   de byte idêntico dos mobs (spec, passo 1). Registre a lacuna no relatório.

## Fase 5 — Instalação e relatório

1. **Id novo:** `python -m forge.pixel install <id>` ou `python -m forge.block install <id>` (ver o README:
   o install escreve modelo, textura, blockstate, loot, lang e os JSONs de registro). **Id que já existe no
   jogo:** copie antes o que está instalado para `art/forge/out/<pixel|block>/_installed_before_v3/` e diga
   ao usuário; nunca apague um bloco ou item antigo sem perguntar.
2. Lang: o install junta `name`/`name_en`; confira `en_us.json` e `pt_br.json` e acrescente o que mais a peça
   precisar (tooltip, mensagem de coleta).
3. Ponto de coleta: o install grava `harvest_node/<id>.json` e a loot table; colocar âncoras e veios no mundo
   é da sessão de worldgen (spec 6.9), não daqui. Bloco da vitrine: marque ✔ na ficha do
   `docs/VITRINE_1_BLOCOS.md`.
4. Acrescente em `licoes.md` o que deu errado e como resolveu (só o que serve a outras peças).
5. Relatório final: cartão e prévias, a crítica de 3 linhas, o que ficou abaixo da ficha, lacunas do motor,
   Java mudado (sem compilar) e o **roteiro de teste no jogo**:
   - item: `/give @s oldstories:<id>`; inventário, moldura, chão, 1ª e 3ª pessoa, mão esquerda, animação;
   - bloco/peça: criativo para pôr, `/setblock` com os estados (`face`, `facing`, `stage`, partes), fileira de
     1, 2 e 4 para o que conecta, de perto, a 8 e a 16 blocos, de dia e de noite, contorno de seleção, colisão,
     luz, sentar;
   - ponto de coleta: aventura para colher com a ferramenta certa, canalização e cancelamento, sumir e renascer
     (baixar `delay`/`grow` no `harvest_node/<id>.json` e `/reload`).
