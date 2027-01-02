---
name: lugar
description: Transforma um conceito em lugar pronto no mundo do Old Stories (docs/LUGAR_METODO.md) — escreve a ficha de pontos (o que importa, em ordem, e o que o jogador faz em cada um), decide posição e tamanho por conta (evidência, escala, ritmo, travessia), faz as cenas na bancada com rigor de casa, monta, confere leis e fotos num comando só e leva ao jogo. Use quando o usuário digitar /lugar ou pedir uma passagem, ilha, praça, mirante, travessia, ponto de interesse, uma cena no mundo, ou "arruma este trecho" com prints do jogo. Não serve para casa ou lote com moradores (/lote), relevo grande (/relevo), bloco (/forja-item) nem quest (/quest).
---

# /lugar: do conceito ao lugar

O método, com as fórmulas e de onde vem cada número, está em `docs/LUGAR_METODO.md`. Leia as seções 2 a 6 uma vez. Aqui está só a ordem.
Comandos de `worldgen/`: `python -X utf8 -m mesa --vitrine <v> ...` (sem `--vitrine`, `conferir`, `planta`, `pontos`, `leis`, `avaliar` e `ciclo` usam a região oficial; os outros, inclusive `construir`, `terreno` e `validar`, usam o `ensaio`).

Regra que manda nas outras: **a conta decide onde e quanto, a lei não deixa quebrar, o olho decide se presta.** Lei limpa e número bom não querem dizer bonito.

## 1. Conceito

1. Leia o que já existe ali: `docs/CAMPINA_PEDIDO.md`, a ficha do lugar em `avaliacoes/<v>/pontos/`, `mesa planta <lugar>`.
2. Escreva ou mude `avaliacoes/<v>/pontos/<lugar>.yaml`: o `percurso` e os `pontos` do mais ao menos importante, cada um com `papel` e `faz`.
   Ponto sem `faz` é recusado. Ilha pede `ilhado`; ponte, cais e barco que servem para passar pedem `encurta`.
3. Diga em duas ou três frases ao usuário o que o lugar é e por que cada ponto existe. Só pergunte se o pedido dele não decidir.

## 2. Onde e quanto, antes de desenhar

- `mesa planta <lugar>` (2 s): distância, água entre as coisas, fundura, quem encosta em quem. Olhe a imagem (Read).
- `mesa pontos <lugar> --onde <largura> <altura>` (15 s): os lugares em que algo daquele tamanho seria mais visto.
- O ponto em que o jogador acorda, desembarca ou sai do túnel é a **primeira imagem** (seção 15 do método): escolhe-se o lugar pelo que se vê dele, com um destino a 30 a 60 blocos.
- Altura de um destino ≥ distância ÷ 3. Além de 64 blocos um bloco sozinho some: lá só contam massa e cor.
- O que separa dois pontos também é cena. Água, barranco e vazio pedem alguma coisa no meio.

## 3. A cena, na bancada

`cenas/<id>/<id>_a.py` e `_b.py` (2 a 4 versões de verdade) e `cena.yaml`. No cabeçalho: quem usa, o que faz, a silhueta.
Forma por curva (`casco.py`, `forma.py`, `telhado.py`, `gigantes.py`; tronco caído, pedra, clareira e poço: `natureza.py`), madeira em réguas por ruído, `o.posto` e `o.chegada`, `VISTAS` na altura de quem chega,
de dia e à noite. Na água, `agua_de_teste`; em barranco, termine com `rejunte(o)`. Antes de escolher bloco, rode `mesa blocos`: o catálogo do mod com papel,
cor e uso. O que o mod não tem vira `o.falta`, nunca uma escada fazendo de banco, e **se
forja no meio da obra**: um subagente sonnet por bloco (Agent em primeiro plano), e você julga o resultado dentro da cena. Quando um bloco novo se justifica: seção 14 do método. Cômodo em cena também conta história (`o.vida`, `mobilia`, `arrematar`): `docs/MESA_PERTO.md`.
Bloco se escolhe pela cor medida (`mesa paleta <bloco>`), não pelo nome. Obra grande: `porte.py` e `coroa.py`, "Obra grande" e "A coroa" em `docs/MESA_OBRA.md`. Água que corre ou cai: `cascata.py` (seção 11), nunca fontes
empilhadas. Arco, arcada, agulha e pedra que avança: `formacao.py` (seção 12), porque o relevo só sabe fazer morro.

`mesa cenas ver <versão>` (15 s) devolve inspetor, leis, cor (onde a troca de bloco é remendo) e a folha de fotos. Rode as versões em paralelo. **Olhe a folha** e escreva
para você o que está feio antes de seguir. Ficou parecido com uma caixa? Refaça a forma, não o enfeite.

## 4. No mundo

1. Marca `posicao` em `distritos/<d>/marcas.json`, com `alvo: cena:<versão>`. Mude terreno, água e plantas nas fichas do distrito.
2. `mesa construir --sem-regiao` (~48 s se só uma cena mudou; 3 a 4 min se mudou `mesa/obra` ou as leis). Junte as mudanças numa montagem só.
3. `mesa conferir <lugar> --fotos` (40 s): leis, pontos, planta e fotos de uma vez. Leia tudo e olhe a folha.
4. `mesa densidade <lugar>`: nenhum trecho `VAZIO` e nenhum `NADO` (água no caminho que não se salta: pede prancha, folha ou pedra; `nado: true` na linha do percurso só quando nadar é a graça) nem `TROPEÇO` (cubo de barro em pé na trilha: `degrau` no tipo do chão, `nt.meio_degrau` na cena). A régua (`densidade: regua` na ficha) é o trecho que o usuário aprovou.
   No fim ele mede a natureza do lugar: `FUNDO` (água vazia), `CORTINA` (queda reta), `IGUAL` (mata de uma árvore só), `BREU` (estrada escura) e `REPETE`. Seções 11 a 14.
5. `mesa passeio <lugar> --cada 11`, olhe a folha, e **entregue as fotos embaralhadas a dois críticos cegos** (Agent em primeiro plano, os dois na mesma mensagem, só com o caminho
   da pasta neutra que o comando imprime). É obrigatório, em toda volta e sem o usuário pedir: seção 6.1 do método. Consertou, rode de novo com críticos novos.
6. Conserte na origem. Exceção de propósito vai na ficha da coisa: `aceita: {<lei>: "<motivo olhado>"}`. Nunca encolha nem esconda uma coisa para o número passar.

## 5. Defeito que o usuário achou

O caso dele é um exemplo de uma classe. Nesta ordem: teste que reproduz → conserto no gerador ou no ofício → a classe vira lei ou conta → `mesa --vitrine ensaio leis`
para ver se acusa o que já foi aprovado → trava ou apaga. Acrescente a linha na tabela da seção 7 do método.
Se ele disser que algo ficou bom, também anote: é o que calibra os limites marcados como palpite.

## 6. Entrega

`mesa construir` inteiro, sem `--sem-regiao` (recusa com infração; se acusar edição à mão, `mesa recolher`, nunca `--descartar-edicoes`), depois
`mesa avaliar <lugar> --motor --exigir` e `mesa foto --lugar <lugar> --shaders` (o jogo de verdade, as mesmas câmeras). `mesa testar` (2 min), commit e push. Só chame o usuário com o mundo instalado: diga aonde ir, o que olhar, o que você
ainda acha fraco e se precisa reiniciar o jogo (bloco ou textura nova precisa).
