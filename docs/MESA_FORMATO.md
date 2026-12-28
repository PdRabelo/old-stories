# Projeto Mesa: formato de dados da vitrine (formato 1)

> Entrega do E0 de [`MESA_PILOTO.md`](MESA_PILOTO.md). É o que todas as etapas leem e escrevem, e o que o
> painel futuro do mod vai mostrar. Código: `worldgen/mesa/dados.py`. Exemplo vivo:
> `worldgen/vitrines/campina/`.

## Comandos (de dentro de `worldgen/`)

```
python -m mesa validar      # checa a vitrine (erros param; avisos não)
python -m mesa resumo       # lugares -> construções -> ocupantes
python -m mesa postos       # onde os NPCs ficam nas obras do último construir (postos.json)
python -m mesa censo [lugar] [--criar]   # quem mora, a cadeia de ofícios; cria as fichas do censo aprovado
python -m mesa repeticao [lugar]         # casas parecidas demais
python -m mesa cenas [folha|sugerir]     # a biblioteca de cenas pequenas e propostas de lugar
python -m mesa foto [ids]                # fotos do jogo nos pontos de fotos.yaml
python -m mesa recolher                  # o que foi feito à mão no jogo vai para manual/
python -m mesa mundo        # save da vitrine, posição no mundo, bancada
python -m mesa --vitrine <id> validar
```

## Três regras que valem para tudo

1. **`id` estável:** minúsculas, dígitos e `_`, igual ao nome do arquivo. Nunca muda depois de criado
   (nomes de verdade vão no campo `nome`, que pode mudar à vontade).
2. **Referência = `tipo:id`:** `lugar:bancada`, `construcao:ferraria`, `ocupante:ferreiro`. **O filho aponta
   para o pai** (construção → lugar, ocupante → construção). O caminho inverso é calculado pela ferramenta, nunca
   escrito à mão, para não haver duas verdades.
3. **Posição local:** `(0, 0)` é o canto noroeste da vitrine; x cresce para leste, z para sul. A ferramenta
   converte para o mundo. Exceção: a bancada do E2 fica fora da vitrine e usa coordenada de mundo.

## A pasta

```
worldgen/vitrines/campina/
  vitrine.yaml            limites, origem no mundo, nível do mar, bordas, save, bancada
  terreno/formas.yaml     pinceladas de relevo (E3)
  agua/rios.yaml          rios: linha + trechos (largura, profundidade, vau/fundo/corredeira) + margens
  agua/lagos.yaml         lagos: contorno, nível, ilhotas, prainhas, margem
  agua/cachoeiras.yaml    cachoeiras: rio, ponto, altura
  vegetacao/chao.yaml     chão por área: tipos, áreas, praia, margens (E3, sessão 2)
  vegetacao/arvores.yaml  árvores: espécies, avulsas, pomares, bosques, beira d'água, espalhadas
  lugares/<id>.yaml       a ficha do assentamento
  construcoes/<id>.yaml   uma por construção (dados)
  construcoes/<id>.py     o código que constrói (só as "arquivo", a partir da silhueta)
  ocupantes/<id>.yaml     quem mora/trabalha, ofício, quests
  marcas.json             o que se marca na página (E4); escrito pela página e pela IA
  fotos.yaml              pontos fixos de foto do jogo (`mesa foto`)
  manual/<nome>.nbt+.yaml o que foi feito à mão no jogo e recolhido (`mesa recolher`)
  distritos/<d>/          um pedaço da vitrine com a mesma forma de pasta (abaixo)
```

## Distritos (`distritos/<d>/`)

Um distrito é uma pasta com a mesma forma da vitrine (`terreno/`, `agua/`, `vegetacao/`, `lugares/`, `construcoes/`,
`ocupantes/`, `marcas.json`, `fotos.yaml`) mais o `distrito.yaml`. **Um autor por pasta:** dois distritos podem ser
feitos ao mesmo tempo sem tocar no mesmo arquivo. Código: `worldgen/mesa/distritos.py`.

| Campo do `distrito.yaml` | O quê |
|---|---|
| `id`, `nome` | `id` igual ao nome da pasta |
| `contorno` | 3+ pontos locais da vitrine. Dois distritos não podem se sobrepor |
| `lei` | a lei impossível, em uma frase ([`MUNDO_METODO.md`](MUNDO_METODO.md), 2.1) |
| `bioma` | opcional: céu, névoa, cor e som, de `worldgen/design/biomes/`. Troca só a campina: mar, praia e serra ficam |
| `chao` | opcional: o tipo de chão que cobre o distrito todo, por baixo das áreas pintadas |
| `borda` | blocos de mistura do `chao` na fronteira (padrão 40) |

- **Ordem:** o terreno da vitrine primeiro, depois os distritos em ordem de nome. `base`, `mar`, `erosao` e os padrões de
  chão são da região: num distrito dão erro. Rio que atravessa distritos fica no `agua/` da vitrine.
- **Limite:** item de terreno, água, lugar ou construção de um distrito não passa de 96 blocos do contorno.
- **Nomes:** ids são únicos na vitrine inteira; tipo de chão e espécie novos levam o nome do distrito.
- **Marcas:** a página mostra e grava tudo junto; cada marca vai para o `marcas.json` do distrito onde o ponto dela está.
- Na `vitrine.yaml`, `mundo: {oficial: true}` põe a região no mundo oficial (`worldgen/mundo/mundo.yaml`).

## `vitrine.yaml`

| Campo | O quê |
|---|---|
| `formato` | 1 |
| `id`, `nome` | `id` igual ao nome da pasta |
| `tamanho` | `{x: 2048, z: 2048}` |
| `origem_mundo` | canto noroeste no mundo. Campina: `(-1024, -1024)`, centrada no spawn |
| `nivel_do_mar`, `y_min`, `altura` | 63, -64, 384 |
| `bordas` | por lado: `montanha`, `costa`, `aberta` (em aberto) |
| `mundo.save` | pasta do save, relativa à vitrine: `run-server/campina` |
| `mundo.bancada` | área plana de teste do E2, em coordenada de mundo: x 1088..1343, z -128..127, chão y 64 |

## Lugar (`lugares/<id>.yaml`)

| Campo | O quê |
|---|---|
| `tipo` | `capital`, `vila`, `sitio`, `ruina`, `marco`, `dungeon`, `bancada` |
| `nome` | livre; pode ser `null` no piloto |
| `estado` | `ideia` → `ficha` → `aprovada` → `construida` |
| `posicao` | `{x, z}` (centro aproximado) |
| `ficha` | `economia`, `assinatura` (o que se vê do lugar), `diferenca` (o que o separa dos outros), `quest` (a que nasce ali). `aprovada` exige `economia` e `assinatura` |
| `lote` | `marca:<id>` quando o lugar nasceu de um lote da mesa (E4b); a etapa fica na marca |
| `ligacoes` | ver abaixo |

As construções e os ocupantes do lugar **não** são listados aqui: eles apontam para o lugar.

### O censo (`lugares/<id>/censo.yaml`)

Quem mora em cada casa, do que vive, de quem recebe e o que o jogador faz ali. Formato e regras no topo de
`worldgen/mesa/censo.py`; o porquê em [`MUNDO_METODO.md`](MUNDO_METODO.md), seção 5. Lugar com censo só aceita construção
que esteja nele, e nenhuma passa de `ficha` com o censo em `rascunho`.

## Construção (`construcoes/<id>.yaml`)

| Campo | O quê |
|---|---|
| `lugar` | `lugar:<id>` ou `null` (construção solitária) |
| `funcao` | obrigatória: **nenhuma casa sem função** |
| `gerador` | `arquivo` (importante, feita à mão em `<id>.py`) ou `variante` (sai do gerador de casas comuns) |
| `estado` | o ciclo do E2: `ideia` → `ficha` → `silhueta` → `modulos` → `interior` → `desgaste` → `revisao` → `aprovada` → `no_jogo` |
| `assinatura` | o objeto visível de fora ou da porta. Obrigatória a partir de `ficha` |
| `singular` | o que a torna única (o detalhe próprio) |
| `posicao`, `rotacao` | `{x, z, y?}` (sem `y` = assenta no chão); rotação 0/90/180/270, 0 = porta para o sul |
| `nota_olho` | a nota do usuário (0 a 10) comparando com o Wynncraft; alvo do E2: 8 ou mais |
| `solitaria` | `true` para casa bonita sem ocupante (só sozinha no mapa) |
| `ligacoes` | ver abaixo |

`gerador: arquivo` exige o `<id>.py` a partir de `silhueta`. Construção sem ninguém ligado a ela (e sem
`solitaria: true`) gera aviso.

## Ocupante (`ocupantes/<id>.yaml`)

| Campo | O quê |
|---|---|
| `nome` | `null` no piloto; entra na ficha do E5 |
| `oficio` | obrigatório |
| `mora_em`, `trabalha_em` | `construcao:<id>` ou `lugar:<id>` |
| `posto` | opcional: o posto da construção de trabalho onde o NPC fica (padrão: o primeiro; ver abaixo) |
| `quests` | (antigo; as quests do NPC agora saem da história e aparecem na camada História da página) |
| `ligacoes` | ver abaixo |

O NPC de verdade mora na história (`historia/<regiao>/npcs/<id>.yaml`, campo `ocupante: <vitrine>/<id>`,
[`HISTORIA_MODELO.md`](HISTORIA_MODELO.md) seção 9): a história diz quem ele é, o ocupante diz onde mora e
trabalha. A posição no jogo é o **posto** da construção: `o.posto(nome, x, y, z, olhar)` no programa da obra,
ou, sem isso, a porta principal (dois blocos para dentro) ou o meio. `python -m mesa postos` grava os postos das
construções que estão no jogo em `postos.json` (o `mesa construir` já faz isso no fim).

## Ligações (em lugar, construção e ocupante)

```yaml
ligacoes:
  - {para: ocupante:curtidor, tipo: comercio, nota: "compra o couro do pastor"}
```

`tipo`: `estrada`, `trilha`, `quest`, `comercio`, `parentesco`, `vista`, `rio`. É daqui que saem a rede de
quests e as estradas do E5 ("o caminho existe porque alguém anda nele").

## Marcas (`marcas.json`)

Escritas pela página da mesa (E4, [`MESA_PAGINA.md`](MESA_PAGINA.md)) e pela IA. Uma marca por linha.

```json
{"formato": 1, "marcas": [
  {"id": "u0001", "tipo": "alfinete", "autor": "usuario", "estado": "aceita",
   "pontos": [[812, 640]], "texto": "ferraria aqui, de frente para a praça"},
  {"id": "ia0001", "tipo": "area", "classe": "plantacao", "autor": "ia", "estado": "proposta",
   "pontos": [[700, 700], [760, 700], [760, 780]]},
  {"id": "u0002", "tipo": "posicao", "alvo": "construcao:ferraria", "autor": "usuario", "estado": "aceita",
   "pontos": [[812, 640]], "rotacao": 90}
]}
```

| Campo | O quê |
|---|---|
| `id` | `u0001`... para as do usuário (a página numera), `ia0001`... para as da IA |
| `tipo` | `area` (3+ pontos), `linha` (2+), `alfinete` (1), `posicao` (1, uma construção posta no mapa; exige `alvo`) |
| `pontos` | blocos **locais** da vitrine `[x, z]` (0 até o tamanho da vitrine), como nos `.yaml` do terreno |
| `autor` | `usuario` ou `ia`: as propostas da IA ficam numa camada própria |
| `estado` | `proposta` → `aceita` → `feita`, ou `descartada`. O que o usuário marca já nasce `aceita`; o que a IA propõe nasce `proposta` e o usuário aceita ou descarta. A IA põe `feita` depois de construir |
| `classe` | área: `lote`, `assentamento`, `plantacao`, `pasto`, `bosque`, `campo_florido`, `praca`, `nao_construir`, `outra`; linha: `estrada`, `trilha`, `cerca`, `muro`, `rio`, `escarpa`, `costa`, `outra`; área também `lago` (escarpa, costa e lago são traçados do mapa: a página desenha, o `construir` ainda não usa) |
| `chao` | opcional, em `estrada` e `trilha`: o tipo de chão do leito (`vegetacao/chao.yaml`); sem ele, `estrada` ou `trilha` |
| `alvo` | só em `posicao`: `construcao:<id>`, ou `cena:<versão>` para uma cena de `worldgen/cenas/` (`mesa/cenas.py`) |
| `texto` | o que o alfinete diz; nas outras, uma nota |
| `alvo`, `rotacao` | `posicao`: `construcao:<id>` e 0/90/180/270 (horário, como o jogo; 0 = porta para o sul). O ponto é a origem da obra (o `(0, 0)` do `<id>.py`) |
| `caixa` | `posicao`, opcional: `[x0, z0, x1, z1]` relativa à origem; a página desenha enquanto a obra não tem `.py` |
| `sobre` | a marca de que a proposta da IA fala (a obra que ela move, o lote que ela implanta) |
| `poi` | alfinete: `{n, tipo}`, o ponto numerado do mapa (G lugar grande, Q side quest, E exploração, C covil, M maravilha); a página desenha o disco com o número |
| `etapa` | lote (`classe: lote`, programa no `texto`): `rabisco` → `entrevista` → `implantacao` → `desenho` → `aprovado` → `no_jogo`. Só `aprovado`/`no_jogo` vai para o jogo ([`MESA_LOTE.md`](MESA_LOTE.md)) |

## Terreno e água

Listas `itens:` com `id` único entre todos os arquivos de `terreno/` e `agua/`. O formato de cada pincel está
comentado no próprio arquivo e se fecha no E3.

## O mundo da vitrine

- Save novo, só da vitrine: `run-server/<vitrine>` (`level-name=<vitrine>` no `server.properties` quando for usar).
  Desde 2026-12-07 o servidor abre o `ensaio` (a Campina antiga); a Campina nova ganha save na M2 de
  [`CAMPINA_ESCULTURA.md`](CAMPINA_ESCULTURA.md).
  Enquanto não houver pacote de mundo, ele nasce plano com o chão em y=64 (as linhas estão em
  [`MESA_OBRA.md`](MESA_OBRA.md), em "Ver no jogo"), e as obras entram como maquete por `/place template`.
- Sem pacote de mundo, o gerador do mod faz mar raso. O primeiro pacote sai no E2, com a bancada plana; a
  vitrine em si só ganha terreno no E3.
