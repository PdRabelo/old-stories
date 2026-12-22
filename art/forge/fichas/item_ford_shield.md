# Ficha: Costado de bote (`ford_shield`)

> Status: ficha e forma aprovadas em 2026-12-22; **instalado em 2026-12-22** com o Java (`javac` do projeto passa), aguarda
> teste no jogo. Conceito, Java e números escolhidos pelo usuário na entrevista.

## Conceito
- **Uma frase:** um pedaço da proa de um bote quebrado, com corda passada por trás, que alguém do vau passou a usar como
  escudo.
- **O que é e para que serve:** o primeiro escudo do jogador e a oitava peça das Armas do vau
  (`item_armas_vau.md`). Vai na mão secundária; botão direito segura o golpe que vem de frente.
- **De quem é e de onde vem:** a vila do vau, na Campina.
- **Investimento (em palavras):** simples. Tábua, corda de rede e breu. Nenhum metal: os pregos do bote são cavilhas de
  madeira.

## Como é visto no jogo
- **De frente, pelos outros e em 3ª pessoa:** a silhueta e o remendo.
- **Por trás, por quem segura (1ª pessoa):** a caverna do bote e as voltas de corda. O verso é o que o jogador mais vê,
  então recebe tanto cuidado quanto a frente.
- **No slot:** ao lado das sete armas, tem que ler como escudo antes de ler como madeira.
- **Erguido:** cobre o lado esquerdo da tela sem tapar a mira.

## Forma
- **Tipo da forja:** `held3d`, k=2, ícone 32×32, cor livre, mesmas rampas no ícone e no 3D.
- **Silhueta:** um lado quase reto (a quilha), o outro curvo (o bojo), ponta embaixo deslocada para o lado da quilha. O
  topo é a quebra: as tábuas acabam em alturas diferentes.
- **Tábuas trincadas:** cinco ou seis, atravessadas, cada uma montando meio pixel sobre a de baixo. O degrau aparece de
  lado e faz a sombra entre elas; não são riscos pintados.
- **Quilha:** peça grossa e mais escura ao longo do lado reto, passando um pouco da ponta.
- **Ponto focal:** o rombo remendado, fora do centro: tabuinha mais clara, pregada torta, com breu quase preto escorrido
  em volta.
- **Verso:** uma caverna (costela curva do bote) atravessada, uma alça de corda para o braço e outra para a mão.
- **Marca de uso:** um canto do topo lascado e uma ponta de corda solta.
- **Tamanho:** cerca de 13 × 22 px, 2 a 3 px de espessura (o escudo do Minecraft tem 12 × 22).

## Cor e material
- **Tábuas:** o freixo lavado do conjunto, com um ou dois tons de diferença entre elas.
- **Quilha e caverna:** o cerne castanho-avermelhado do conjunto.
- **Breu:** marrom quase preto, o mesmo peso do gume tostado das armas. É ele que liga o escudo às outras sete.
- **Corda:** palha crua.
- **Brilho e animação:** nenhum.
- **Evitar:** escudo redondo viking, tábuas na vertical como porta, borda ou umbo de metal, listras iguais, tinta ou
  brasão, limo e conchas.

## Regras de jogo
- `equipment/ford_shield.json`: `type` e `family` `shield`, `slot` `offhand`, `tier` 0, `block` 60, `block_cost` 100,
  `block_arc` 120, `durability` 160, sem requisito.
- O escudo do Minecraft continua valendo como está; tirar é decisão à parte.
- Quem entrega o item fica para a quest de abertura, como nas outras sete.

## Java (pequeno, serve a todo escudo futuro)
1. **`ModItems`:** classe `"shield"` no `oldstories_items.json`, que registra o item como `ShieldItem` do jogo. Com isso
   ele levanta com o botão direito; a conta do bloqueio já é a do `ShieldBlock`.
2. **Cliente:** a propriedade `blocking` para esses itens, que troca para o modelo de escudo erguido.
3. **Forja:** o `held3d` passa a aceitar uma segunda pose (erguido) e a escrever o modelo dela.

O som de bloqueio continua o do jogo; um som próprio de madeira fica para a forja de som, se você quiser.

## Lang
- pt-br: Costado de Bote · en: Hull Board

## Teste no jogo
`/give @s oldstories:ford_shield`: slot, moldura, chão, 1ª e 3ª pessoa, parado e erguido, nas duas mãos. Com espada:
bloquear um mob de frente (60% a menos) e de lado (nada), até quebrar a guarda. Com espadão, não levanta. A Investida sai
na forma de escudo.

## Como ficou (diferente do escrito acima)
- A quilha curva-se até a ponta em doze trechos: reta, lia como mastro com bandeira.
- Cerca de 14 × 25 px, com a lasca do topo. Parado, a pose é a do escudo do Minecraft (deitado ao longo do corpo); erguido
  em 1ª pessoa, 2 px mais baixo e 4 px mais para fora que o dele, porque a quilha encostava na mira.
- No ícone, o remendo é desenhado à mão, com um escorrido e uma cavilha só.
