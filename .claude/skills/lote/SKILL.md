---
name: lote
description: Constrói um lote da mesa do Old Stories sob medida para o lugar (E4b, docs/MESA_LOTE.md) — lê a ficha do lugar, conduz a entrevista, propõe a implantação tracejada na página, escreve cada construção para o chão real (o.lugar), mostra a folha do lote para aprovação no olho e só então leva ao jogo. Use quando o usuário digitar /lote ou pedir "constrói o lote <id>", "faz o lote", "implanta o lote" ou falar de um lote rabiscado na mesa. Não serve para pôr uma construção pronta (ferramenta C da mesa) nem para criar blocos (/forja-item) ou mobs (/forge).
---

# /lote — do rabisco ao lugar aprovado

O usuário rabiscou na mesa uma área `classe: lote` (tecla `O`) e escreveu o **programa** (o que quer nela).
Tudo o que ele rabiscou dentro é **dica**, não ordem. Você lê o lugar, entrevista, implanta, desenha cada obra
para aquele chão e só leva ao jogo o que ele aprovou no olho. **Primeiro o relevo, depois a casa**: a obra nasce do
chão, nunca o chão moldado para a obra.

Plano técnico: `docs/MESA_LOTE.md` (o "como ficou" está na seção 7). Formato: `docs/MESA_FORMATO.md`. Kit e
método das obras: `docs/MESA_OBRA.md`, `docs/MESA_INSPETOR.md`. Comandos rodam de `worldgen/`.

Regras do projeto que valem o tempo todo:
- **Não rode Gradle** e **não faça commit** sem pedido.
- Nenhuma casa sem função: toda construção tem ocupante (ou `solitaria: true`) e assinatura.
- As referências do E2 (`construcoes/ferraria.py`, `taverna.py`, `sitio_fazendeiro.py`, `casa_palafita.py`) são
  **piso, não molde**: cada obra do lote tem silhueta própria. Pergunte sempre "isso já existe em outra obra?".
- Silhueta (memória do usuário): telhado-escultura, planta que não é caixa, contorno nas bordas, encaixe no relevo.
- Wynncraft é a referência de qualidade; o usuário julga de longe e de perto.
- Referências de construção do usuário em `docs/referencias/construcao/` (leia o README e olhe as imagens antes de
  desenhar): o santuário afundado é o exemplo de beleza, irregularidade e lore. **Exemplo, não molde**; só o usuário
  troca a lista.

## As etapas e as paradas

A etapa do lote fica na marca (`etapa`): `rabisco → entrevista → implantacao → desenho → aprovado → no_jogo`.
Mude com `python -m mesa lote <id> etapa <e>`. **Três paradas** esperam o usuário: a ficha da entrevista, a
implantação na página e a folha do lote. A quarta (o jogo) é dele.

### 1. Ler o lugar (sem parar)

```
python -m mesa lote                 # os lotes
python -m mesa lote <id>            # programa, partes, lugar, construções
python -m mesa lote <id> ficha      # out/lotes/<id>/ficha.md, ficha.json, iso.png, cima.png
```

Leia o `ficha.md` inteiro e olhe as duas imagens (Read). O `ficha.json` tem `alturas.linhas` (o y de cada
coluna) para quando precisar de um número exato. Sem o lugar guardado, a ficha monta o terreno (~3 min); se o
terreno mudou desde o último `mesa terreno`/`construir`, avise.

Anote para você: os patamares (onde assentar sem corte grande), a queda geral, a água (e de que lado), as
árvores que valem a pena manter, por onde a estrada chega, de onde o lote é visto (a fachada que importa), as
dicas do usuário.

### 2. Entrevista — PARADA 1

Etapa `entrevista`. Confira o programa **contra o lugar** antes de perguntar o resto: "a área é pequena para
ferraria e celeiro: cabe um ferreiro de aldeia, ou aumenta?", "o patamar bom fica longe da estrada: a casa vai lá
em cima e a trilha sobe, ou fica perto da estrada no barranco?". Depois: quem mora (ofício, família), a economia,
a assinatura (o que se vê da estrada), a relação com o rio e a estrada, o que é singular. Poucas perguntas de
cada vez, com a sua proposta já escrita para ele só corrigir.

Saída, depois do "ok" dele:
- `vitrines/<v>/lugares/<lugar>.yaml`: `tipo` (sitio, vila...), `estado: ficha`, `lote: marca:<id>`,
  `posicao` (centro do lote), `ficha` (economia, assinatura, diferenca, quest);
- `construcoes/<id>.yaml` por construção: `lugar: lugar:<lugar>`, `funcao`, `gerador: arquivo`,
  `estado: ficha`, `assinatura`, `singular` (sem `posicao` ainda);
- `ocupantes/<id>.yaml` para quem mora e trabalha.
`python -m mesa validar` tem de passar.

### 3. Implantação — PARADA 2

**Antes, o chão (R3 do relevo, `docs/MESA_RELEVO.md`).** A ficha tem a seção "Assentar e relevo proposto". Se ela
diz **sem patamar bom**, não torça a obra para caber (nem estaca alta, nem casa enterrada): chame o fluxo do relevo.

```
python -m mesa relevo patamar <id>          # out/relevo/<id>/proposta.yaml: (a) um patamar no miolo, (b) dois em
                                            # degrau seguindo a queda; ajuste os contornos e as alturas à mão
python -m mesa relevo croquis <id>          # as variações lado a lado (sem os avisos da carta: destaque: false)
```

Mostre os croquis junto com a pergunta da implantação ("a casa vai no patamar alto, o quintal desce para o
leste?"). Com o ok: `mesa relevo propor <id> --variacao <x>`, o usuário vê na mesa (tracejado laranja no modo relevo,
tecla `M`; "propostas de terreno" no topo da lista), `mesa relevo aceitar <id>` e **`python -m mesa terreno
--sem-regiao`** (~3 min, em segundo plano) para o lugar guardado ter o chão novo; só então refaça a `ficha` e
implante. Se o usuário quiser mais que um patamar (um morro, um paredão atrás da casa), é o `/relevo` inteiro com o
lote como alvo (`/relevo <id>`). Patamar bom na ficha: siga direto, o patamar é opcional.

**Lote que nasceu de um relevo.** Um lote-rascunho vindo de gancho do `/relevo` tem `relevo: <id>` e `por_que` na
marca (`mesa lote <id>` mostra; a ficha também). Leia o `out/relevo/<relevo>/proposta.yaml`: o lote foi pensado para
aquele relevo (a vista, a chegada); a entrevista parte dali.

Escreva `out/lotes/<id>/implantacao.yaml` (o formato está no topo de `mesa/lote/implantacao.py`): uma posição
por construção (origem, rotação, `caixa` aproximada da planta), caminhos, cercas, áreas (plantação, pasto, praça)
e alfinetes, **cada item com o `por_que`** (o patamar, a vista, a água, a estrada). As coordenadas são suas, não
as do rabisco: mova, gire e redesenhe para ficar bonito e assentar no chão.

```
python -m mesa lote <id> implantar          # propostas tracejadas da IA na página; etapa implantacao
```

Peça ao usuário para olhar na mesa (`python -m mesa serve`, http://127.0.0.1:8766): ele aceita (o botão
"aceitar a implantação" no painel do lote aceita tudo), arrasta, gira ou descarta. Pedidos de mudança: reescreva
o yaml e implante de novo (as propostas não aceitas são trocadas). Quando ele aceitar:

```
python -m mesa lote <id> posicoes           # as posições aceitas vão para os construcoes/<id>.yaml
python -m mesa lote <id> etapa desenho
```

### 4. Desenho (sem parar, obra por obra)

Cada construção importante é `construcoes/<id>.py` escrita **para aquele chão** — o modelo:

```python
from mesa.obra.encaixe import escada_de_terreno, fundacao, patamar, estacas
from mesa.obra.kit import Obra, S, mistura, papel
from mesa.obra.lugar import no_lugar

def construir() -> Obra:
    o = Obra("casa_do_fazendeiro")
    L = no_lugar(o)                  # o chão real: posição e rotação do yaml, chão do lugar guardado
    L.assentar(0, 11, 0, 8, como="p75")   # o y=0 (piso) sai do chão de verdade (mediana, min, max, p25, p75)
    L.vestir(o, -12, 24, -12, 20)    # o chão em volta vira o.chao/o.terreno (folha e inspetor veem o lugar)
    ...                              # o.g(x, z) é o chão do lugar; L.molhado / L.agua / L.arvores() / L.vizinhos
```

- Não há `terreno_de_teste` nem assento: o relevo em volta não é mexido. O que a obra muda (patamar, arrimo,
  corte, estacas, escada de barranco) é dela e vai junto.
- Use o kit, os cômodos reservados (`o.comodo`, `with o.em`), as referências do E2 e o método de autocrítica do
  E2 (`docs/MESA_OBRA.md`): silhueta, módulos, interior, desgaste, revisão.
- `python -m mesa lote <id> fotos <obra> --vistas <nomes>` é o laço curto: as VISTAS da obra no lugar, com os avisos do inspetor (~25 s).
- `python -m mesa obra <id>` faz a folha da obra no chão real e roda o inspetor; resolva o que ele acusa (ou
  aceite com motivo). Ajuste `estado` no yaml conforme avança.

### 5. A folha do lote — PARADA 3

```
python -m mesa lote <id> folha              # out/lotes/<id>/folha.png (~2 min); --sem-passeio é mais rápido
```

Antes e depois lado a lado, as 4 isométricas, de cima, os cortes de cada obra e o passeio de perto. Olhe você
primeiro (Read) e faça uma autocrítica antes de mostrar: casa flutuando, degrau seco, trilha que não chega à
porta, obras parecidas entre si, a assinatura que não aparece da estrada. Mostre ao usuário com o que mudou e o
que você ainda acha fraco. Ele dá a nota e pede ajustes: refaça **só o que foi pedido** e gere a folha de novo.

Aprovado no olho: `python -m mesa lote <id> etapa aprovado` e as construções `estado: aprovada`.

### 6. Ao jogo

```
python -m mesa construir                    # só os lotes aprovado/no_jogo entram; o resto do lote fica de fora
python -m mesa instalar --esperar           # se o servidor estava ligado
```

Diga ao usuário onde ir (o `/tp` do centro do lote está na ficha) e o que olhar de longe e de perto. Aprovado
no jogo, ele (ou você, a pedido) passa o lote a `no_jogo`.

Se o terreno mudar depois (rio novo, nivelar em volta), rode a folha de novo: a obra relê o chão; o que deixou de
casar (o inspetor acusa, a fundação exposta aparece) você refaz.

## Qualidade das obras (aprendido no lote u0012, 2026-11-28)

O alvo de qualidade é a arquitetura do **mapa oficial do Minecraft** (casas de fazendeiro, celeiros). O usuário julga no olho,
de longe e de perto; o inspetor é só piso. **Não faça reward hacking no inspetor**: não encolha a obra para uma caixa quadrada
só para passar sem aviso, e não aceite aviso sem verificar a causa.

- **Telhado de qualidade:** nunca um plano reto. Águas em degraus de alturas diferentes (sino, ondulado, mansarda); pontas do
  beiral e da cumeeira levantadas, contorno de pedra, pontas de caibro, remate no alto; vários corpos de telhado encaixados em
  alturas diferentes (cumeeira cruzada, ala mais alta, trapeiras de formas diferentes, torre atravessando o telhado com chapéu
  à parte, alpendre de segundo telhado saindo da empena, telheiros de uma água); variação de bloco em manchas e remendos, com
  folhagem e musgo. Os blocos concretos mudam por lugar (na Campina: tijolo, abeto, tijolo de barro, carvalho escuro, pedra
  musgosa). Ajudantes: `mesa/obra/granja.py` (`telha_viva`, `folhagem_no_telhado`, `pontas_de_caibro`, `coluna`); modelo de torre
  com chapéu: `construcoes/taverna.py`. Compare a folha com as referências do usuário antes de mostrar e diga o que ficou abaixo.
- **Nem toda casa é caixa.** Casa retangular é boa; um lugar só de casas retangulares é que é o problema (queixa do usuário, 2026-12-31). Num lote ou
  vila, ao menos uma em cada três ou quatro casas pede outra forma: planta redonda ou curva, cumeeira que cede, telhado que desce até o chão, chapéu
  torto. A ferramenta é `mesa/obra/forma.py`; o repertório (tirado do Wynncraft), os três estudos e o que se aprendeu estão em `docs/MESA_OBRA.md`,
  "Casa que não é caixa". A forma sai de quem mora e do que aconteceu com a casa, nunca de "vamos fazer uma redonda". `mesa repeticao <lugar>` mostra
  a leitura de cada casa e avisa quando nenhuma sai da caixa.
- **Escolha o bloco pela cor, não pelo nome** (queixa do usuário, 2026-12-31). Um campo (água de telhado, pano de parede) é de uma cor só; a variedade dele é
  relevo. `mesa paleta <bloco>` diz o que mistura e o que desenha linha; `mesa paleta --obra <id>` acha os remendos. Manchas e remendos no telhado valem
  entre tons vizinhos. Contraste forte, só onde a forma quebra. Ofereça duas paletas (`PALETAS` no arquivo) quando a obra for marcante.
- **Obra maior que casa** (torre, ponte, muralha, portão): `mesa/obra/porte.py` e "Obra grande" em `docs/MESA_OBRA.md`; o alto dela em camadas, `coroa.py`
  ("A coroa"); água corrente, `agua.assentar(o)` no fim ("A água"). Uma ideia que se lê de longe, metade
  da altura calma, pilar com fundo de verdade, e coisas do tamanho de gente penduradas nela.
- **Portas:** confira `facing` e `hinge` de TODA porta antes de entregar. Porta dupla tem as dobradiças nas pontas externas e abre
  para os lados; duas `porta()` lado a lado com as dobradiças trocadas abrem para o meio (erro visto na casa do u0012).
- **De perto e com história** (queixa do usuário, 2027-01-01; `docs/MESA_PERTO.md`). Toda construção conta uma história: cada cômodo tem `o.vida` com quem usa, para quê
  e um vestígio visível. Mobílie por cantos (`mobilia`), vista parede, piso e teto (`feicao`), feche com `arrematar(o, guarda=...)`, e antes de mostrar rode
  `mesa percorrer <id>` e olhe as folhas. Escada não é banco, laje não é mesa: o que o mod não tem vira `o.falta`, e o lugar fica vazio.
- **Blocos do mod:** antes de desenhar, rode `mesa blocos` (o catálogo com papel, cor e uso; `--novos` mostra o que nenhuma obra usou) e escolha de lá o que a
  história da casa pede. O inspetor recusa obra com cômodo e menos de 6 tipos. Use os blocos custom (vigas e toras como `dark_log_beam`/`dark_log_pillar`/`rounded_log_*`,
  lanternas de parede, parapeito, enxaimel, reboco...) sempre que encaixarem; só caia para vanilla onde a forma custom
  atrapalha (estrutura de parede de cômodo usa tora vanilla). Confira se o bloco existe antes de citá-lo. Telhado do mod (`kingdom_thatch`, `wet_shingle`,
  `moss_roof`) ganha a cumeeira sozinho no `arrematar`; o beiral e a costela pedem outra cor (`mesa paleta <telha>`, de 15 para cima), ou o telhado some.
- **Colunas e silhuetas:** colunas de portão redondas (seção em cruz), não quadradas; trilhas sinuosas, não retas.
- **Mundo alterado:** quando a obra altera o mundo, rode `construir` + `instalar --esperar` e só chame o usuário quando estiver
  pronto para ele entrar no servidor.

## Armadilhas já vistas

- O rabisco é dica: plantação irregular desenhada pelo usuário vira a área proposta **sua**, já assentada no
  patamar certo; não copie o contorno.
- Sem `posicao` no yaml a obra não roda (`no_lugar` reclama): aceite a implantação e rode `posicoes`.
- A página só mostra a planta de verdade quando a obra tem `.py` e posição; antes disso, a `caixa` da proposta.
- O lugar guardado é o do último `mesa terreno`/`construir`. A ficha diz a data; terreno mudou, refaça.
- Relevo proposto (estado `proposta`) não está no lugar guardado nem no `construir`: a ficha avisa. Aceite e rode
  `mesa terreno --sem-regiao` antes de desenhar as obras em cima.
