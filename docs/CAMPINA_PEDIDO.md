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

- **A primeira imagem [decidido]:** a casa da curandeira fica embaixo de um salgueiro gigante. O jogador atravessa a cortina
  de folhas e a vista abre: rio largo, nenúfares do tamanho de uma praça, a balsa; mais longe, a luz da capital; no fundo, a
  silhueta torta do Fragmento.
- **Silhuetas vistas de longe [decidido]:** o Fragmento a leste, a Chama no centro e a Onda parada a oeste, com uns 100 blocos
  em vez de 40 a 60. A árvore colossal a noroeste **saiu** (ver 3.2, Bosque).
- **Distâncias [decidido, "o resto, tudo ok"]:** Porto, Vau e capital a 500-600 blocos um do outro, com o rio em diagonal.
- **Uns 5 momentos fantásticos na viagem [decidido].** Três escolhidos: sob a Onda, no Porto; o alto do primeiro paredão, de
  onde se vê para trás e para a frente; sob o Fragmento. Os outros dois estão em conversa.
- **Teto do mundo [proposta]:** subir de y 319 para ~575 antes do primeiro `construir`. O corte está em
  [`mapas/campina_corte.html`](mapas/campina_corte.html).

### 3.2 Distritos

- **Vau:** a árvore dos achados **[decidido, "o resto, tudo ok"]**. O povo pendura num salgueiro os objetos que o rio traz, à
  espera de quem lembre; eles batem com o vento.
- **Bosque do Círculo [decidido]:** no lugar da árvore de 150 blocos, um lago mágico com criaturas feéricas brilhantes e
  vegetação quase alienígena (clima de Avatar). É a amostra da natureza das Florestas. A árvore enorme, de 300+ blocos, com
  cidades nos galhos, fica para o centro da região das Florestas, que não é feita agora.
- **Cratera [decidido]:** além do Fragmento, a **ruína enorme de um castelo**, com todas as partes dele, abandonada e
  decadente. Como os dois se misturam está em conversa.
- **Capital:** a ilha no rio interessa, desde que as pontes sejam bem feitas e bem fantasy. Em conversa.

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
| 2026-12-28 | Quais silhuetas aparecem de longe | Fragmento, Chama e Onda; a árvore colossal sai | respondida |
| 2026-12-28 | Momentos de boca aberta na viagem | Onda, alto do paredão, sob o Fragmento, e mais uns 2 | respondida |
| 2026-12-28 | A árvore dos achados e as distâncias maiores | "O resto, tudo ok" | respondida |
| 2026-12-28 | Como misturar o Fragmento e o castelo | | esperando |
| 2026-12-28 | A forma da capital, as pontes e a lore da Chama | | esperando |
| 2026-12-28 | O lago do Círculo: a lei e a lore dele | | esperando |
| 2026-12-28 | Os dois momentos que faltam | | esperando |
| 2026-12-28 | Subir o teto do mundo antes de construir | | esperando |
