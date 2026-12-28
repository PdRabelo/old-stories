# O pedido da Campina

> estado: **em conversa** (muda para `aprovado` só quando o usuário disser)
>
> É o que o usuário quer ver na campina. O agente implementa isto, uma vez, na ordem de
> [`MUNDO_METODO.md`](MUNDO_METODO.md), seção 8. O que faltar e for de gosto, o agente pergunta com
> sugestões (seção 8.1 de lá); o que for técnico, decide e anota no fim.

## 1. Já decidido

- 3072 × 3072, de -1536 a 1535 em x e z. Pode aumentar. O mar fica no oeste; o chão sobe para o leste até a cratera.
- High fantasy em tudo, com contraste de escala. Os 8 distritos e as leis deles são ponto de partida
  (`MUNDO_METODO.md`, seção 2.1).
- Degraus sim, mas nunca em anel nem em escada (`MUNDO_METODO.md`, seção 2.2).
- Praia com a cidade da praia, a cidade do vau, a Cidade da Chama cheia de vida, socalcos bonitos.
- O vau fica entre o Porto e a capital, e é onde o jogador acorda (`ATO_1.md`).
- Toda casa tem propósito e abre.
- Lugares da história: `ATO_1.md`, seção 2, e `CAMPINA_MAPA.md`, seção 5. Os 87 pontos do mapa antigo são **estoque de
  ideias**, não lista de tarefas.

## 2. A conversa

Os assuntos da primeira entrevista, sempre com sugestões. Cada resposta vira texto na seção 3.

1. **A primeira imagem.** O jogador acorda no Vau e sai pela porta. O que ele vê?
2. **O que se vê de longe.** Quais 2 ou 3 silhuetas aparecem de quase todo lugar?
3. **A viagem.** Do Porto à cratera a pé: o que muda no caminho e onde ele para de boca aberta?
4. **O que entra agora.** Quais lugares a campina precisa ter para ser jogada, e quais esperam?
5. **As cidades.** O jeito de cada uma: tamanho, cor, forma, que gente.
6. **O que não pode ter.** O que ficou horrível da outra vez, e por quê.
7. **O que se aproveita do `ensaio`.** Quais pontos de interesse de lá merecem vir.
8. **Imagens.** Jogos, filmes ou mapas que têm o clima certo.

## 3. O pedido

> Rascunho em construção com o usuário. **[decidido]** foi dito por ele; **[proposta]** espera a resposta dele.

**Regra geral [decidido, 2026-12-28]:** as descrições antigas dos lugares não amarram. Vale fazer do jeito que for melhor, e
cada ideia de lugar vem com recomendação, implicações e lore para discutir.

### 3.1 Composição

- **Nada pode depender de ver longe [decidido, 2026-12-28].** Medido no jogo: com a vista de hoje (10 chunks, 160 blocos), uma
  torre de 300 blocos de altura some a 300 blocos de distância; com 16 chunks, também. O mapa é uma corrente de marcos
  próximos: de cada um se vê o próximo, a no máximo uns 150 blocos, e a estrada faz curvas para revelar.
- **O relevo não é um escadão [decidido].** O mapa não sobe sempre para leste: haverá mundo depois da campina. Variação é o
  que importa.
- **Como o relevo varia [proposta]:** sobe e desce em todo o caminho, com **um degrau só no rio**, o da queda da capital. O que
  muda para leste é o tipo de paisagem. Depois do castelo a terra desce para o Pântano. O corte está em
  [`mapas/campina_corte.html`](mapas/campina_corte.html).
- **A primeira imagem [decidido]:** a casa da curandeira fica embaixo de um salgueiro gigante. O jogador atravessa a cortina
  de folhas e a vista abre: rio largo, nenúfares do tamanho de uma praça, a balsa. A capital e o Fragmento saíram do fundo
  dessa imagem, porque não apareceriam.
- **Distâncias [decidido]:** Porto, Vau e capital a 500-600 blocos um do outro, com o rio em diagonal.
- **Uns 5 momentos fantásticos [decidido o número]. Lista [proposta]:** a Onda no Porto; o Vau à noite, com os achados; a ilha
  na beira da queda; a água que sobe a Mesa (desvio); a ponte quebrada até o castelo **[decidido]**.
- **Teto do mundo:** testado em 2026-12-28, dá para subir para y 575, agora ou depois (`MUNDO_METODO.md`, seção 3).

### 3.2 Distritos

- **Vau [decidido]:** a árvore dos achados. O povo pendura num salgueiro os objetos que o rio traz, à espera de quem lembre;
  eles batem com o vento. **[proposta]** De noite, nenúfares e folhas acendem: é o mesmo lugar, e um dos 5 momentos.
- **Bosque do Círculo [decidido]:** no lugar da árvore de 150 blocos, um lago mágico com criaturas feéricas brilhantes e
  vegetação quase alienígena (clima de Avatar), amostra das Florestas. A luz ali é viva; as árvores crescem aos poucos para
  noroeste, até uns 50 blocos; um canto do lago apagou, e isso vira o rito do Druida. A árvore de 300+ blocos com cidades nos
  galhos fica para o centro das Florestas, que não são feitas agora.
- **Capital [decidido o visual]:** a ilha da catedral na beira da queda, com cidade alta e baixa e pontes bem fantasy.
  **Lore [proposta]:** a cidade nasceu ali porque a queda obriga todo barco a descarregar. O rio só adoeceu depois da noite do
  castelo. A Chama não purifica nada; a Igreja diz que sim, e o Vau sabe que não. A Inquisição pesca tocados nas pontes à
  noite, e a curandeira acha os que passam. A Chama não treme, nem com vento.
- **Castelo [decidido]:** a **ruína enorme de um castelo**, com todas as partes dele, abandonada e decadente. Chega-se por uma
  ponte arruinada, com blocos parados no ar. **[proposta]** O Fragmento sai da história: ver a seção 6.
- **Terras do castelo:** o nome antigo era "a Marca" (a fronteira da casa extinta); o usuário não conhecia o termo.

### 3.3 Lugares, em ordem de importância

### 3.4 Não fazer

## 4. Andamento

O agente que implementa mantém esta tabela em dia; é por ela que o próximo continua.

| Etapa | Situação | Commit |
|---|---|---|
| Pedido | em conversa | |
| Um pedaço do Vau, pronto | | |
| Chão da campina inteira | | |
| O resto, por lugar | | |

## 5. O que o agente decidiu sozinho

(vazio)

## 6. Perguntas e respostas

O agente anota aqui toda pergunta feita, para não repetir. Situação: `respondida`, `esperando` ou `provisório` (seguiu pela
sugestão recomendada).

| Data | Pergunta | Resposta | Situação |
|---|---|---|---|
| 2026-12-28 | A primeira imagem ao sair da casa da curandeira | O salgueiro que se abre para o rio | respondida |
| 2026-12-28 | Quais silhuetas aparecem de longe | Nenhuma: a vista necessária é impraticável. A árvore colossal sai | respondida |
| 2026-12-28 | Momentos de boca aberta na viagem | Uns 5; entre eles a ponte quebrada até o castelo | respondida |
| 2026-12-28 | A árvore dos achados e as distâncias maiores | "O resto, tudo ok" | respondida |
| 2026-12-28 | A forma da capital | Ilha na beira da queda | respondida |
| 2026-12-28 | O lago do Círculo: a lei e a lore dele | "Certo" | respondida |
| 2026-12-28 | Dá para subir o teto do mundo? | Pediu para validar; testado, dá | respondida |
| 2026-12-28 | Tirar o Fragmento e deixar só o castelo, arruinado na noite do campeão | | esperando |
| 2026-12-28 | A lore da capital: o rio adoeceu depois, a Chama não purifica | | esperando |
| 2026-12-28 | O relevo em sobe e desce, com um degrau só | | esperando |
| 2026-12-28 | A água que sobe a Mesa e carrega o jogador | | esperando |
