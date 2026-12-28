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
- **Como o relevo varia [decidido o sobe e desce]:** sobe e desce em todo o mapa, com um degrau só no rio, o da queda da
  capital. Depois do castelo a terra desce para o Pântano.
- **É um mapa, não uma linha [decidido]:** muita coisa fica fora da rota principal, e a rota principal não é reta. Croqui
  visto de cima **[proposta]**: [`mapas/campina_planta.html`](mapas/campina_planta.html) (é um desenho,
  não o relevo do jogo). A rota faz um S: Vau, capital, Abadia no norte, e desce para o castelo no leste. Porto,
  lago do Círculo e o sul inteiro são desvios, ligados por estradas em laço.
- **A primeira imagem [decidido]:** a casa da curandeira fica embaixo de um salgueiro gigante. O jogador atravessa a cortina
  de folhas e a vista abre: rio largo, nenúfares do tamanho de uma praça, a balsa. A capital e o Fragmento saíram do fundo
  dessa imagem, porque não apareceriam.
- **Distâncias [decidido]:** Porto, Vau e capital a 500-600 blocos um do outro, com o rio em diagonal.
- **Uns 5 momentos fantásticos [decidido o número]. Lista [proposta]:** a Onda no Porto; o Vau à noite, com os achados; a ilha
  na beira da queda; a água que sobe em espiral até a Abadia **[decidido]**; a ponte quebrada até o castelo **[decidido]**.
- **Teto do mundo:** testado em 2026-12-28, dá para subir para y 575, agora ou depois (`MUNDO_METODO.md`, seção 3).

### 3.2 Distritos

- **Vau [decidido]:** a árvore dos achados. O povo pendura num salgueiro os objetos que o rio traz, à espera de quem lembre;
  eles batem com o vento. **[proposta]** De noite, nenúfares e folhas acendem: é o mesmo lugar, e um dos 5 momentos.
- **Bosque do Círculo [decidido]:** no lugar da árvore de 150 blocos, um lago mágico com criaturas feéricas brilhantes e
  vegetação quase alienígena (clima de Avatar), amostra das Florestas. A luz ali é viva; as árvores crescem aos poucos para
  noroeste, até uns 50 blocos; um canto do lago apagou, e isso vira o rito do Druida. A árvore de 300+ blocos com cidades nos
  galhos fica para o centro das Florestas, que não são feitas agora.
- **Porto [decidido]:** falésia e praia. O usuário sentiu falta de praia; a falésia pode ficar.
- **Mesa [decidido]:** a água sobe pelo ar em espirais bonitas até a Abadia, no topo. **[proposta]** O jogador entra nela e é
  carregado; do outro lado ela desce normal pelos socalcos. Pede um bloco novo, com a textura correndo para cima.
- **Capital [decidido]:** a ilha da catedral na beira da queda, com cidade alta e baixa e pontes bem fantasy. **A Chama
  trabalha contra a Mácula do rio.** Como se vê **[proposta]:** rio escuro antes da ilha e claro depois da queda (a cor da água
  é por bioma, e cada distrito tem o seu); flocos escuros sobem da água e queimam em volta da Chama. Ela limpa a água, mas não
  segura quem vem nela: por isso o Vau recebe gente e coisas. Na Noite do Rio, a Chama treme pela primeira vez e o rio chega
  escuro ao Vau. A cidade nasceu ali para guardar a Chama, e a queda, que obriga todo barco a descarregar, a fez rica.
- **Castelo [decidido]:** a **ruína enorme de um castelo**, com todas as partes dele, abandonada e decadente. Chega-se por uma
  ponte arruinada, com blocos parados no ar. **A história:** um pedaço do Império caiu ali há séculos e abriu a cratera; entre
  os escombros está um templo, lacrado. O castelo foi feito depois, por cima, e não tem a ver com o impacto. O campeão mexeu com
  a entidade na cripta e foi possuído. O Fragmento gigante e visível sai; ficam escombros espalhados. **[proposta]** A cratera é
  velha e gasta, quebrada em vários trechos, com um lago escuro que escorre para o rio. O que caía naquela noite parou no ar.
  O lugar do Vigia nessa história fica para depois, a pedido do usuário.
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
| 2026-12-28 | Tirar o Fragmento e deixar só o castelo | Sim, com a cratera velha do impacto, o templo lacrado nos escombros e o castelo feito por cima | respondida |
| 2026-12-28 | A lore da capital e do rio | A Chama trabalha contra a Mácula; dúvida de como mostrar | respondida |
| 2026-12-28 | O relevo em sobe e desce | Sim; e a rota não pode ser reta, com coisas fora dela | respondida |
| 2026-12-28 | A água que sobe até a Abadia | Sim, em espirais bonitas | respondida |
| 2026-12-28 | O croqui visto de cima | | esperando |
| 2026-12-28 | Quais lugares entram agora | | esperando |
| 2026-12-28 | O jeito do Vau e o do Porto | | esperando |
| 2026-12-28 | O que não pode ter, o que vem do `ensaio` e as imagens de referência | | esperando |
