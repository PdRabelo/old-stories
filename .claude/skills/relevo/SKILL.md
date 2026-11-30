---
name: relevo
description: Esculpe um relevo da mesa do Old Stories a partir de um pedido em palavras (R1 de docs/MESA_RELEVO.md) — lê o lugar (ficha), conduz uma entrevista curta de múltipla escolha, traz 2 ou 3 variações de verdade com croqui da prévia e ganchos que fazem o lugar viver, escreve os pincéis como proposta, itera pela prévia (segundos) com autocrítica pela carta de estilo e só leva ao jogo o que o usuário aprovou. Use quando o usuário digitar /relevo ou pedir um morro, montanha, vulcão, serra, paredão, platô, cânion, gaveta, caverna grande, patamar, baixada ou "um relevo aqui" na vitrine, ou falar de uma área 'relevo' rabiscada na mesa. Não serve para casa ou vila em cima (use /lote), para blocos (/forja-item) nem para mobs (/forge).
---

# /relevo — do pedido em palavras ao chão aprovado

O usuário quer **dizer o relevo que quer e iterar até dar certo**. Você lê o lugar, entrevista pouco, **traz ideias**
(variações e ganchos, não só perguntas), mostra a prévia e corrige até ele aprovar. Só então o jogo.

Leia antes de esculpir (todo o tempo que a prova de conceito perdeu foi por descobrir regras tarde):
- [`docs/MESA_RELEVO_LICOES.md`](../../../docs/MESA_RELEVO_LICOES.md): **leia primeiro**: os erros já cometidos, o fluxo
  certo com o custo de cada passo e a cola das formas (caverna, arco, lábio, prateleira, pele, queda).
- [`docs/MESA_PINCEIS.md`](../../../docs/MESA_PINCEIS.md): o ciclo rápido, cada pincel e **a pegadinha dele**, a
  pele (neve, cinza, rocha por altura e inclinação), **as regras da água**;
- [`docs/MESA_RELEVO_ESTILO.md`](../../../docs/MESA_RELEVO_ESTILO.md): a carta de estilo (piso, não molde) e as
  referências do usuário em `docs/referencias/relevo/` — olhe as imagens (Read);
- [`docs/MESA_RELEVO.md`](../../../docs/MESA_RELEVO.md) seção 7: a prova do vulcão e da gaveta (o que deu errado).
- O formato dos campos de cada pincel: [`docs/MESA_TERRENO.md`](../../../docs/MESA_TERRENO.md), seção 2.

Comandos rodam de `worldgen/`. Regras do projeto o tempo todo:
- **Não rode Gradle** nem faça commit sem pedido (exceto a regra de commit por feature, quando o usuário pedir).
- **osw é motor, não referência**: use as contas dele (câmara, pacote), nunca como modelo de forma.
- **Sem reward hacking na carta**: não encolha nem amanse o relevo para calar um aviso; aviso aceito tem causa
  verificada e dita ao usuário.
- **Mundo alterado: você faz o rebuild** (`construir` + `instalar --esperar`) e só chama o usuário quando ele já
  pode entrar no servidor.

## As paradas

Três paradas esperam o usuário: a **entrevista** (com as variações e os ganchos), a **ficha do relevo** e a
**aprovação da prévia**. A quarta (o jogo) é dele. Entre as paradas, não pare.

### 1. Ler o lugar (sem parar)

O alvo é uma marca da mesa (de preferência uma área `classe: relevo`, com o pedido na nota; tecla A na mesa,
classe "relevo"), um item de terreno (`colina_oeste`) ou uma caixa `x0 z0 largura profundidade`. O `<id>` é o nome
do relevo (pasta em `out/relevo/`); curto, em português, minúsculas (`mirante_do_oeste`).

```
python -m mesa relevo lista                       # pedidos (áreas relevo), propostas e rascunhos
python -m mesa relevo ficha <id> [alvo]           # ~15 s: out/relevo/<id>/ficha.md, ficha.json, mapa.png, atual/
```

Leia o `ficha.md` inteiro e olhe `mapa.png` e as 4 oblíquas de `atual/` (Read). Anote: o pedido, o chão
(mediana, queda, a grade de alturas), os patamares e paredões que já existem, a água (rios, lagos, níveis), **os
pincéis que já moldam a área** (o que você vai substituir ou respeitar), **o que não pode mexer** (estradas, rios,
lotes, obras: marcados na ficha), por onde o jogador chega, as medidas da carta de hoje. Se o lugar guardado é velho
(a ficha diz a data e o comando), avise.

### 2. Entrevista — PARADA 1

Roteiro em [`entrevista.md`](entrevista.md): **poucas rodadas de múltipla escolha** (a ferramenta de perguntas,
até 4 por vez), pulando o que o pedido já respondeu, recomendação sempre como primeira opção. Depois das rodadas,
**as ideias**: 2 ou 3 variações diferentes de verdade, cada uma com croqui, e os ganchos. É a parte que agrega.

Para os croquis, escreva `out/relevo/<id>/proposta.yaml` (formato no topo de `worldgen/mesa/relevo/proposta.py`):
`pedido`, `alvo` ou `caixa`, `de` (o lado de onde o jogador chega), e `variacoes` com `titulo`, `frase`, `silhueta`,
`foco` e os `itens` (pincéis com **ids novos**; para trocar um pincel que já vale, `substitui: [id]`).

```
python -m mesa relevo croquis <id>                # ~10 s por variação: out/relevo/<id>/croquis.png
```

Olhe o `croquis.png` (Read) **antes** de mostrar e corrija o que a carta e o seu olho acusam (seção 4). Mostre a
folha ao usuário (a imagem, com o caminho completo), uma linha por variação e os ganchos. Ele escolhe, mistura,
recusa ou pede outra rodada.

### 3. A ficha do relevo — PARADA 2

Em texto, curta, para ele só corrigir:
- a variação escolhida (ou a mistura) em uma frase, a silhueta, o ponto focal, de onde se vê primeiro;
- os pincéis previstos (id, pincel, o que cada um faz) e o que eles substituem;
- as câmaras (vão), se houver; a água (lagoas, saltos, rio que nasce ali) e onde ela vai;
- a pele (neve, rocha, cinza: as áreas de `vegetacao/chao.yaml` com `acima`/`ingreme`) e **a pele das faces**
  (`paredes:` + área `parede:`, `MESA_PINCEIS.md` seção 2): paredão só de pedra é feio, toda face alta leva faixas,
  manchas e verde, e a prévia já mostra;
- os ganchos aceitos (estrada, ponte, mirante, lote-rascunho, alfinete) e o porquê de cada um;
- o que muda em volta (o que sai, o que se move) e o que fica intocado;
- a autocrítica pela carta (o que ainda acha fraco).

Com o "ok", escreva `escolhida:` e `ganchos:` no `proposta.yaml` (ganchos: `tipo` linha/area/alfinete, `classe`,
`pontos` ou `x`/`z`, `por_que`; lote-rascunho é `tipo: area, classe: lote` com o programa no `texto`).
O lote-rascunho entra na mesa como lote de verdade (etapa `rabisco`, `relevo: <id>`, `por_que`): depois do `aceitar`,
o próximo passo dele é o `/lote <id>` (a lista e o `aceitar` dizem quais nasceram).

**Chamado pelo `/lote` (R3).** Quando um lote não tem patamar bom, o `/lote` roda `mesa relevo patamar <lote>`
(um rascunho com 2 variações de `nivelar`, `destaque: false`) e só pede o `/relevo` inteiro se o usuário quiser mais
que um patamar. Nesse caso o alvo é o lote; a entrevista pode ser curta (o programa do lote já diz o que vai em
cima) e as variações têm de deixar patamar para a obra principal. Os avisos da carta de destaque não valem para um
patamar de lote.

### 4. Propor e iterar

```
python -m mesa relevo propor <id> [--variacao a]  # terreno/relevo_<id>.yaml (estado: proposta) + ganchos na mesa
                                                  # + a prévia dos 4 lados em out/relevo/<id>/proposta/
python -m mesa relevo previa <id ou caixa> --de todos   # rodadas seguintes (~5-15 s); o delta é o da proposta
```

Os pincéis propostos **só existem para a prévia** (e a tecla E da mesa): o `construir` não os vê até o `aceitar`.
Na mesa, o usuário vê a proposta no **modo relevo** (tecla `M`: só o terreno, os contornos dos pincéis tracejados
em laranja e, na vista de cima, curvas de nível a cada 5 blocos) e em "propostas de terreno", no topo da lista, com
**aceitar**, **descartar**, **prévia** e **croquis** (os botões fazem o mesmo que os comandos). Se ele aceitar
pela página, siga do passo 5 sem rodar o `aceitar` de novo (`mesa relevo lista` mostra o estado).
Para iterar, mude o `proposta.yaml` e rode `propor` de novo (troca os pincéis e os ganchos não aceitos), ou edite
`terreno/relevo_<id>.yaml` direto e rode a `previa`.

**Autocrítica antes de cada mostra** (olhe as imagens você mesmo; a carta é piso, não molde):
- os avisos da carta (protagonista, paredão, morno, raso) — cada um resolvido ou justificado;
- **cara de caixa**: contorno circular, laterais retas, pontas quadradas, anéis iguais; curve as pontas para dentro
  do vizinho, use `recorte`;
- **degrau seco** onde devia haver transição; **transição morna** (rampa longa e sem graça) onde devia haver escarpa;
- planalto alto com degrau sozinho no meio (faltou `patamar: false`?); `serra` levantando o que está em volta (faltou
  `dentro`?); `topo` que não desceu (só sobe);
- **água** (olhe a prévia, que desenha a água, e rode `mesa relevo agua`): queda tapada, encontro em alturas
  diferentes, escada de pocinhas, foz solta, água pendurada numa face (seção 3 do `MESA_PINCEIS.md`); poço debaixo
  de teto de câmara; **a água não pode desmanchar o relevo** (salto com `vale: 1`; lagoa de beira com `recorte: 0.15`
  e inteira sobre rocha firme); **rio com cara de canaleta** (confira poços, estreitos, ilhas e pedras; não zere
  `variacao` nem `meandro` fora de um salto);
- **junção**: nível alto encostado em nível baixo sem degrau intermediário (use `patamar` ligado, ombros de
  altura média, `largura_borda` 6); **vãos** entre pincéis vizinhos (o `recorte` puxa as duas bordas para dentro:
  sobreponha os contornos e confira a grade de alturas, não só a imagem);
- face sem pele de parede (cinza liso);
- a proposta respeita o que não pode mexer (a estrada não ganhou um barranco, o lote não ficou pendurado).

Se a proposta tem água que cai, rode também `python -m mesa relevo quedas <rios>` e olhe **cada queda na vista do
jogador** antes de mostrar (critérios na seção "O cenário de cada queda" do `MESA_PINCEIS.md`): não basta a água
descer, o relevo em volta tem de explicar a queda.

**Regra 0: irregularidade é melhor do que padrão** (referências 6 e 7 da carta). Se a prévia avisar `ESCADA` ou
`RETO`, refaça antes de mostrar. Se o pedido só sai com padrão (paredão alto e longo só com mapa de alturas, muro
reto de montanhas), **avise o usuário antes de fazer** ("alerta: assim fica chapado/em escada") e proponha a forma
irregular.

**O portão é o lugar inteiro, não a peça nova** (retorno do R2, 2026-11-29): antes de mostrar e antes de levar ao
jogo, rode `python -m mesa relevo lugar <id>` e olhe as vistas de chegada e as de dentro (se há vão). Uma peça boa
num lugar ruim não serve. Caverna ou gaveta: use `salao` (com `boca`), não câmaras grandes soltas; a caverna viva e
a emenda da pedra pendurada vêm sozinhas, mas confira na vista de dentro.

Se a proposta tem **pedra no ar** (`arco`, `beiral`, `cogumelo`), rode `python -m mesa relevo rochas <ids>` e olhe
cada uma na vista do jogador: o arco tem vão de verdade e emoldura algo (a chegada, uma queda, a boca de uma câmara);
o lábio aparece de lado (paredão alto pede `avanco` de 18+; tire a linha de `relevo beira`, e a da
prateleira de `relevo beira --y`); nenhum lábio em cima de cachoeira; pés no patamar, não
na beira de um degrau. Pedra no ar também é ótimo **gancho** ("um arco sobre o rio na chegada").

Mostre a prévia com o que mudou e o que você ainda acha fraco. O usuário corrige em palavras; refaça **só o que foi
pedido**. Pincel novo (quando as classes não bastam) segue a receita da seção 1 do `MESA_PINCEIS.md` e precisa do
exemplo na galeria (o teste de fumaça falha sem ele).

### 5. Ao jogo — PARADA 3 é a aprovação

Quando ele aprovar a prévia:

```
python -m mesa relevo aceitar <id>                # os pincéis passam a valer; os substituídos saem do arquivo de
                                                  # origem (comentados no fim do relevo_<id>.yaml); ganchos aceitos
```

Então a água e a pele, se a proposta pede: itens em `agua/*.yaml` (lagos, rios, cachoeiras) e áreas em
`vegetacao/chao.yaml`. Depois, em ordem:

```
python -m pytest tests/test_relevo_fumaca.py -q   # ~15 s (sempre que mexeu em pincel)
python -m mesa relevo agua <id>                   # ~7 s: as regras da água na caixa
python -m mesa validar
python -m mesa construir                          # ~3 min
python -m mesa instalar --esperar                 # se o servidor estava ligado
```

A bateria inteira (`tests/test_mesa_e3.py tests/test_mesa_e3_vegetacao.py`, ~5 min) uma vez, no fim. Diga ao
usuário o `/tp` (está na ficha), de onde olhar primeiro (a chegada da entrevista) e o que conferir de perto (saltos,
boca da câmara, emenda com a campina). O resultado no jogo tem de bater com a prévia; o que não bater, anote e conte.

Desistiu? `python -m mesa relevo descartar <id>` tira os pincéis propostos e os ganchos ainda não aceitos (o que já
foi aceito se desfaz à mão: os substituídos estão comentados no fim do `relevo_<id>.yaml`).

## Limites que você deve dizer ao usuário

- A prévia mostra a forma do chão, a pele aproximada e a água: **sem árvores nem obras**. A queda aparece como
  lâmina reta; no jogo a água escorre pela física do Minecraft. O jogo é o teste final.
- Pedra no ar existe em três formas (arco, que com pés em alturas diferentes é ponte de pedra; beiral; cogumelo).
  Outras formas (agulha inclinada, ilha de pedra presa por um fio) ainda não: proponha como gancho para depois, não
  finja com mapa de altura.
- O teto das câmaras é liso, salvo com `aspero: N` na câmara.
