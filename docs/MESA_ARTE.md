# Direção de arte na Mesa

> Para criar ou refazer um lugar, comece pelo [método do lugar](LUGAR_METODO.md). Esta página é a referência das fichas de vista e das medidas de composição.

A unidade de revisão é uma passagem vista pelo jogador. A [ficha do Vau](../worldgen/avaliacoes/campina/arte/vau.yaml) acompanha a saída da curandeira, a praça e a ilha. O objetivo é perceber o salgueiro à distância, ver o remanso e, ao chegar, procurar objetos entre os galhos. A [ficha técnica](../worldgen/avaliacoes/campina/vau.yaml) cuida do embarque, dos saltos, da posição da câmera da lanterna e da preservação dos pertences.

## Como criar e revisar um lugar

Para uma passagem com vários ofícios, use o [ciclo da Mesa](MESA_CICLO.md) desde a primeira leitura.
Comece com `mesa avaliar <passagem> --previa` para medir ou com `mesa avaliar <passagem> --externa --guardar <nome>` para ver a montagem texturizada no Olho e verificar o recorte sem cliente. As duas opções leem o último terreno guardado. Remonte depois de editar. O modo externo preserva as imagens em `out/avaliacoes/<vitrine>/<passagem>/olho/<nome>/`.
O painel de direção mostra o responsável e a próxima ação de cada série local.

1. **Antes dos blocos**, definir em uma frase o que o jogador percebe, para onde quer ir e o que descobre ao chegar. Marcar o volume do protagonista e as aberturas que precisam continuar livres. Copiar a estrutura da ficha para `worldgen/avaliacoes/<vitrine>/arte/<lugar>.yaml`. Pode existir sem ficha técnica. Os arquivos de avaliação ficam fora do pacote de terreno.
2. **Antes de mudar uma área existente**, guardar a leitura da montagem e, se os chunks já existem, a do save. Usar um nome diferente para cada base. Uma ficha nova precisa de uma leitura inicial nas mesmas condições. Para projeto novo, o primeiro esboço é a referência.
3. **Enquanto procura a forma**, usar `mesa avaliar <lugar> --rascunho [vista ...]`. Em cerca de 30 segundos ele refaz os gigantes, os arcos e as rochas pela ficha de agora, sobre o último chão montado, e desenha as vistas pedidas em meia resolução. Serve para errar barato. O ciclo não aceita rascunho como leitura.
4. **Durante a construção**, rodar o comando de terreno habitual com vegetação e marcas. O relatório aparece no terminal e no painel **direção de arte**. O clique em uma vista centraliza o mapa na câmera. Expandir a variação para avaliar o entorno. Se aparecer um aviso, localizar a causa na imagem e testar uma mudança de cada vez. Exemplos incluem recuar a borda da copa, abrir um reflexo ou afastar um paredão do marco.
5. **Depois do `construir`**, rodar `mesa avaliar <lugar> --motor --exigir`. Um servidor sem tela gera, numa cópia, só os chunks que as duas fichas leem, e a medição sai do que o jogo de fato escreve, com a decoração e a camada manual. Leva cerca de 40 segundos, não abre cliente nem toca no save. Se os números diferem dos da montagem, a causa está entre o pacote e o motor.
6. **Na volta ao jogo**, fotografar os pontos da ficha e andar pelo trecho. Após os chunks estarem completos, comparar o save com a base. Antes de olhar o diagnóstico, o crítico escolhe qual imagem comunica melhor a ideia. Depois, registrar a hipótese, a mudança, o efeito e se o aviso ajudou. Seguir o [ciclo do projeto](MUNDO_METODO.md#95-o-ciclo-de-cada-entrega).
7. **Na entrega**, indicar a vista que decidiu, as pendências e as regressões. Um agente pode ler `--json`. As diferenças de composição ficam em `comparacao.arte`, as falhas técnicas em `falhas` e os avisos em `avisos` e `arte.avisos`. Só falhas técnicas mudam o retorno para 2 com `--exigir`. Erro de leitura retorna 1. Não somar esses indicadores numa nota.

## Exemplo do Vau

Na raiz, em PowerShell. As leituras ficam em `worldgen/out/avaliacoes/campina/vau/`, só na máquina que as fez. Em outro ambiente, usar `--guardar` com o nome da base no lugar de `--comparar` na primeira leitura. Mudou a ficha, a base antiga deixa de valer.

```powershell
.\mesa.cmd --vitrine campina validar
.\mesa.cmd avaliar vau --rascunho entrada alto noite
.\mesa.cmd avaliar vau --externa --guardar minha_mudanca --comparar base_arco --exigir
.\mesa.cmd avaliar vau --motor --exigir
.\mesa.cmd avaliar vau --json --exigir
```

- `mesa avaliar` e `mesa ciclo` usam por padrão a primeira região do mundo oficial. Para validar, montar ou fotografar, passar `--vitrine campina` antes do subcomando.
- `terreno` e `construir` calculam as vistas automaticamente após montar o chão, as árvores e as peças, inclusive se o pacote ficar pendente. A avaliação de montagem é consultiva. Uma ficha defeituosa gera um aviso, corrigível com `validar`. Os modos sem vegetação ou sem marcas pulam essa revisão.
- `avaliar vau --previa` usa o último lugar guardado, sem regenerar o mundo. A data do cache aparece no terminal. Depois de editar terreno, marcas ou vegetação, remontar antes de comparar. O relevo esculpido usa as definições atuais de câmaras e saliências. A prévia omite decoração do jogo, edições manuais e parte do acabamento de cavernas.
- `avaliar vau` lê os blocos instalados. Exige mapa, fontes e pacote na mesma revisão. O relatório não substitui um teste em jogo. O mundo pode ainda não ter gerado todos os chunks após uma exportação. Dados ausentes geram erro: nesse caso, `--motor` mede sem esperar ninguém entrar no mundo. Ele não vê o que foi mexido no save depois da última `recolher`.
- `mesa --vitrine campina foto --fonte montar vau_primeira_imagem vau_remanso vau_achados vau_noite` usa o fotógrafo habitual e abre o cliente. Após a captura, o relatório de cada foto fixa configurada aparece no painel. Fotos avulsas ficam fora da comparação.
- O painel reúne a última leitura de cada fonte e suas diferenças para a leitura anterior compatível. Os arquivos ficam em `out/avaliacoes/<vitrine>/<lugar>/arte/`. Bases com nome permanecem separadas. A hora de medição e a data da montagem podem ser diferentes. Trocar a ficha invalida deltas artísticos. Alterar a câmera, hora, tamanho ou fonte da foto invalida o delta fotográfico.

## A ficha técnica

`worldgen/avaliacoes/<vitrine>/<lugar>.yaml` responde se o lugar funciona. Cada parte é opcional e serve em qualquer região.

| Parte | O que prova |
|---|---|
| `piso` | Um tablado tem faixa livre de ponta a ponta, em cota única, com dois blocos de ar em cima |
| `travessia` | A distância entre manchas de um mesmo bloco, como as folhas sobre a água. Só avisa |
| `caminhos` | Uma pessoa de 1 × 2 blocos anda de parada em parada, **na ida e na volta**. Sobe 1, desce até 3, pula até `salto` blocos sem chão, também na diagonal. Água, lava, cacto e fogueira não contam como chão. Sem passagem, é falha |
| `foco` | Quantas peças do marco continuam presas ao que devia segurá-las, e quantas aparecem de cada câmera |
| `foto` | A câmera de uma cena ainda aponta para ela |

```yaml
caminhos:
  lanterna:                          # da trilha até o tablado da canoa
    paradas: [[962, 1998], [977, 1998]]
    caixa: [955, 1984, 984, 2008]    # onde ele pode andar
    y: [62, 76]
    salto: 1
```

Todo caminho que o jogador é obrigado a fazer ganha o seu. O teste trata laje, escada e folha gigante como bloco inteiro. Ele acha o que tapa a passagem e não prova um pulo no limite. No Vau original, ele teria mostrado sozinho que a escada da lanterna não chegava a lugar nenhum.

## O que se mede

As coordenadas são locais à vitrine em X e Z. Y é absoluto. A caixa do marco usa `[x0,y0,z0,x1,y1,z1]`, com fim exclusivo. Apenas os materiais listados dentro dela pertencem ao marco. Escolher materiais que não confundam o ícone com o chão. A vegetação conta folhas e os blocos declarados em `flora_local`. Uma planta regional também pode pertencer ao marco.

Cada vista tem olho, alvo, intenção e campo vertical opcional de 70° por padrão. O [leitor geométrico](../worldgen/mesa/composicao.py) projeta 160 × 90 raios, com amostras a cada meio bloco. O primeiro contato dá a classe e a distância. O mesmo raio continua até o marco ou o limite de leitura. Blocos são aproximados por cubos, com pequenas plantas e luzes ignoradas. Nem transparência fina nem desenho de textura entram nessa projeção.

| Indicador | Leitura |
|---|---|
| marco | Fração da tela ocupada pelo marco, em dourado no diagrama |
| visivel | Fração da projeção isolada do marco que aparece na cena. Se ele nunca interceptar o quadro, fica sem leitura |
| recorte | Fração das arestas do contorno aparente contra vista livre ou um vizinho pelo menos oito blocos atrás. Uma borda encoberta pelo primeiro plano perde contraste de profundidade |
| perto, meio, fundo, aberto | Tela dividida pelas duas distâncias de `planos` e pelo alcance. A área em aberto pode conter paisagem além desse alcance. Tons mais escuros no diagrama indicam proximidade |
| agua, vegetacao, flora_local | Cobertura aparente de água exposta, de vegetação e das espécies locais. Todas usam a tela inteira como denominador |
| ganho | Variação da ocupação do marco entre duas vistas em pontos percentuais |
| metas_juntas | Percentual das posições que satisfazem simultaneamente as faixas locais. Os desvios movem o olho em XZ mantendo altura e alvo. Não garantem que o ponto é caminhável |
| contraste, croma, sombras, luzes | Nas fotos, amplitude P95 menos P5 da luma RGB, média da diferença entre maior e menor canal, fração com luma abaixo de 8% e acima de 92%. Valores na escala de 0 a 100. Dia e noite têm intenções distintas |

## O que aprendemos

**Primeira leitura.** O salgueiro ocupa 6,03% na entrada e 12,56% na praça. Na ilha domina 55,98% da vista. A entrada mostrou uma tensão interessante. Ao deslocar o olho dois blocos para o sul, a água passa de 3,85% para 6,47%, mas a ocupação da árvore cai para 3,97%. As faixas experimentais pedem 4% de água e 5% de marco no mínimo. Nenhuma das cinco posições reuniu todas as faixas. Esses limites são hipóteses da primeira rodada, sem calibração de preferência.

**Depois da obra.** Os números acertaram o que estava quebrado (a escada sem chegada, o salto comprido, a câmera apontada para o lugar errado) e erraram o que estava feio. Quem achou o galho que parecia outra árvore foi o crítico cego, duas vezes. Use a parte técnica como porteiro, a composição como pergunta e o par de imagens como decisão. O resultado e as lições do Vau estão em [VAU_DIRECAO.md](VAU_DIRECAO.md#o-que-foi-construído).
