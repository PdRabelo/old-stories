# Projeto Mesa E4: a página (a mesa propriamente dita)

> Etapa E4 de [`MESA_PILOTO.md`](MESA_PILOTO.md). Formato das marcas em [`MESA_FORMATO.md`](MESA_FORMATO.md)
> ("Marcas"). Código: `worldgen/mesa/pagina/`. Começou em 2026-11-27, com o E3 esperando o olhar no jogo.

## 1. Abrir

O dia a dia é um comando só, de qualquer pasta:

```
mesa run            # página + olho de região + servidor do Minecraft, e abre o navegador
mesa run client     # derruba tudo o que estiver ligado e sobe de novo, com o cliente do Minecraft
```

`mesa run` e `mesa serve` abrem a primeira região do mundo oficial (Campina).
Para abrir o laboratório, use `mesa --vitrine ensaio run`.
`mesa run client` conecta o cliente ao servidor que acabou de abrir. A Campina tem o ponto de entrada do Vau.

**`mesa run client` recomeça do zero:** derruba outros `mesa run`, o servidor, o cliente, os Gradle do
`runServer`/`runClient` deste repositório (também os abertos na mão) e a página; `--manter` não derruba nada. É tudo
encerrado na hora, sem esperar: o que mudou no mundo depois do último salvamento do servidor se perde (para guardar,
`/save-all` no jogo antes).

Cada coisa abre na sua janela; sem o cliente, o que já está ligado não sobe de novo, **menos o servidor velho**: o Minecraft só
lê itens, blocos e Java ao subir. Se o mod mudou depois que ele subiu, o comando avisa, espera você pará-lo
(`/stop` no jogo) e sobe um novo (`--manter` segue com o velho). O cliente abre depois que o servidor está no ar. Antes de subir o servidor, instala o pacote
pendente do último `construir`. Se o pacote oficial ou o mapa da Mesa forem de outra revisão das fontes, constrói os
dois juntos. Outras opções: `--sem-servidor`,
`--sem-navegador`, `--olho` (abre também o olho puro, que é só de olhar: as ferramentas ficam na aba da mesa),
`--seco` (só mostra o que faria). O `mesa` é o `mesa.cmd` da raiz do repositório e aceita
todos os comandos (`mesa construir`, `mesa marcas`...); numa máquina nova, ponha no PATH um `mesa.cmd` que o
chame (`@call C:\dev\old-stories\mesa.cmd %*`).
No Mac, o equivalente é o `mesa.sh` da raiz; cada coisa abre numa janela do Terminal (a primeira vez o macOS pede
permissão para o terminal controlar o Terminal) e `mesa run client` fecha essas janelas ao derrubar. No `~/.zshrc`:
`alias mesa="$HOME/dev/old-stories/mesa.sh"` e `alias mesa-tudo="$HOME/dev/old-stories/mesa.sh run client --olho"`
(o conjunto inteiro: olho, página, servidor e cliente).

Um por um:

```
cd worldgen
python -m mesa --vitrine campina terreno  # refaz os ladrilhos, a altura e a vista de cima
python -m mesa serve          # http://127.0.0.1:8766
python -m mesa --vitrine campina construir  # constrói a partir das marcas (seção 6)
python -m mesa --vitrine campina instalar --esperar  # instala o pacote pendente quando o servidor parar
```

Também pelo painel de navegador do app (configuração `mesa` em `.claude/launch.json`).

## 2. Como funciona

- **O fundo é o olho de região do E3** (`out/terreno/regiao/`). O `terreno` agora grava junto:
  - `info.json`: tamanho, níveis e a **projeção** dos ladrilhos (`A`, `B`, `C` e o deslocamento);
  - `altura.bin`: o y da superfície de cada coluna (água onde há água, sem árvores), `u16` com `y + 64`;
  - `cima.jpg`: a **vista de cima de apoio**, 1 px por bloco, com as cores do isométrico (árvores incluídas).
- **O clique vira bloco certo.** No isométrico, o raio sai do pixel e desce até achar uma coluna cujo chão está
  na altura dele. Conferido em 3 000 colunas ao acaso: 90% voltam na mesma coluna, 5% na vizinha, e o resto cai
  numa coluna da frente que esconde a sorteada (nenhum erro de verdade). Na vista de cima, é direto.
- **As marcas deitam no relevo:** no isométrico, cada aresta de área e de linha é amostrada a cada 4 blocos na
  altura do chão.
- **O `marcas.json` é o canal com a IA.** A página grava a cada mudança (`PUT /api/marcas`, com a versão de
  base). A IA escreve no mesmo arquivo. A página pergunta a versão a cada 2,5 s e recarrega quando muda. Se as
  duas mudarem ao mesmo tempo, o servidor recusa (409) e a página junta as mudanças dela sobre a versão nova.
- **O servidor checa antes de gravar** (`dados.erros_marcas`): id, tipo, autor, estado, número de pontos, pontos
  dentro da vitrine, classe, alvo e rotação. Uma lista inválida não chega ao arquivo.

## 3. Ferramentas

| Tecla | Ferramenta | |
|---|---|---|
| `V` | selecionar | clique numa marca: o painel da direita mostra e edita (classe, nota, aceitar/descartar, apagar) |
| `A` | área | clique os cantos; `Enter`, duplo clique ou clique no primeiro ponto fecha; `Backspace` tira o último |
| `L` | linha | igual, sem fechar |
| `P` | alfinete | clique e escreva o que vai ali |
| `C` | construção | escolha uma construção com `<id>.py`; a planta dela (as colunas que ocupa) segue o cursor; `R` gira; clique põe |
| `G` | gancho (Q3) | clique e escreva "uma quest aqui, sobre isto"; entrada para o `/quest` e lugar de objetivo (`marca:<id>`) |
| `O` | lote (E4b) | rabisque a área e escreva o programa; o que cair dentro vira parte; painel com etapa, partes, ficha do lugar e folha ([`MESA_LOTE.md`](MESA_LOTE.md), seção 7) |
| `E` | prévia do relevo | segundos; da marca selecionada ou do centro da tela ([`MESA_RELEVO.md`](MESA_RELEVO.md), R0); a marca de terreno tem "prévia desta marca" no painel (o antes sem ela, o depois com ela, quanto sobe e desce) |
| `M` | modo relevo (R3) | só o terreno: marcas de terreno, pedidos de relevo, ganchos de relevo, os contornos dos pincéis de cada `relevo_<id>.yaml` (proposta tracejada laranja) e, na vista de cima, curvas de nível a cada 5 blocos (25 mais fortes) |

- O rodapé mostra onde o mouse está (local e mundo, com o y de pé). `T` ou o botão "copiar /tp" copia o
  `/tp` dali; clicar num alfinete copia o `/tp` dele; o painel de qualquer marca tem "copiar /tp".
- Arrastar move a vista; a roda dá zoom; `0` mostra tudo; `Tab` troca entre o isométrico e a vista de cima.
- Alfinete e construção arrastam direto. Área e linha: selecione e arraste um ponto ou a marca inteira.
- `Del` apaga; `Ctrl+Z` desfaz e `Ctrl+Y` refaz (o desfazer zera quando chega uma mudança de fora).
- Camadas: minhas marcas, propostas da IA (tracejadas, alfinete azul), descartadas, nomes do terreno.
- **Propostas de terreno** (R3): no topo da lista, cada relevo com proposta ou rascunho (no modo relevo, também os
  que já valem), com aceitar, descartar, prévia e croquis; os botões fazem o mesmo que `mesa relevo aceitar|descartar`
  (`POST /api/relevo/<id>/aceitar|descartar`). O painel do pedido de relevo (área `classe: relevo`) mostra o mesmo.
- Camada **história** (Q3, [`HISTORIA_MODELO.md`](HISTORIA_MODELO.md) seções 9 e 12): os NPCs no posto da
  construção do ocupante, os arcos como linhas, a quest escolhida acende os lugares dos objetivos, e os problemas
  do verificador como selos no mapa. Só leitura: a história se escreve em `historia/`.
- A construção posta mostra a ficha: função, estado, nota, assinatura, singular e quem mora ou trabalha nela.
- A seta que sai da construção aponta para a porta (o sul na rotação 0).

**Para a IA:** `python -m mesa marcas [--estado aceita]` lista as marcas com a coordenada local, a de mundo e o
y do chão. Propostas entram no `marcas.json` com `autor: ia`, `estado: proposta` e id `ia0001`...

## 4. Sessões

| Sessão | Entrega |
|---|---|
| 1 (2026-11-27) | servidor, página com isométrico e vista de cima, clique em coordenada certa, área, linha, alfinete, construção com planta e rotação, painel de edição e ficha, desfazer, camada da IA com recarga ao vivo, checagem das marcas, `mesa marcas`; testes em `worldgen/tests/test_mesa_e4.py` |
| 2 (2026-11-27) | terreno pela mesa, obra no terreno real, construir a partir das marcas (seções 4.1 e 6); testes em `worldgen/tests/test_mesa_e4_construir.py` |

### 4.1 Sessão 2 (combinada e feita em 2026-11-27; como ficou: seção 6)

O usuário levantou dois pontos: a obra não pode ser um template colado de qualquer jeito, tem de se adaptar ao
terreno; e a mesa precisa de uma ferramenta para mexer no relevo. A ordem:

1. **Ferramenta de terreno na mesa.** Marcas de área com uma operação, que viram pinceladas aplicadas no fim do
   relevo (antes da água e da vegetação; o rio, o chão e as árvores se refazem por cima):
   - `nivelar`: a área vai a uma altura (escolhida, ou a média do que está dentro); a borda vira `talude` suave ou
     `arrimo` (muro de pedra);
   - `elevar` / `baixar`: um morrote, uma baixada, com quanto e com borda suave;
   - `suavizar`: tira a rugosidade.

   A página não mostra o efeito na hora (remontar o terreno leva ~3 min): mostra a área e o resultado sai no
   "construir". Uma prévia rápida só da área fica para depois, se fizer falta.
2. **A obra no terreno real.** As construções são programas (`construcoes/<id>.py` sobre o kit), não templates:
   na `posicao`, o mesmo arquivo roda de novo com `o.chao` lido do relevo da vitrine no lugar do terreno de
   teste, e o encaixe (`encaixe.py`: fundação que desce, corte do morro, patamar com arrimo, escada de barranco,
   porão, estacas) se ajusta ao lugar. Mais:
   - **aviso de declive**: se o chão sob a planta foge do que a obra aguenta (ou a palafita cai em terra seca),
     avisar antes de construir e propor mover, girar ou nivelar (como proposta da IA na página);
   - **entorno**: o chão em volta é acertado (rampa, aterro, corte) para a casa não ficar num degrau seco; o chão
     por área abre espaço e as árvores desviam.
3. **Construir a partir das marcas**, nesta ordem: terreno, obras, áreas (praça, pasto com cerca, plantação), o
   pincel de estrada (perfil, declive, pontes, degraus) para as linhas `estrada`/`trilha`; o `assentamento` não
   vira construção sozinho, vira propostas tracejadas. Depois o export (o usuário só reinicia), os ladrilhos
   refeitos só da região mudada e o antes e o depois na página. As marcas construídas passam a `feita`.
4. **O portão**: as marcas de exemplo do usuário (palafita, taverna, pasto, assentamento, praça) são o primeiro
   caso de teste, mais uma estrada e alfinetes com texto.

## 6. Construir a partir das marcas (sessão 2)

`python -m mesa construir` = o `terreno --exportar` com as marcas. Código: `mesa/terreno/marcas.py` (o plano),
`mesa/obra/lugar.py` (a obra no lugar), `mesa/construir.py` (o que volta para a mesa). O `mesa terreno` também lê
as marcas (`--sem-marcas` ignora). Valem as marcas `aceita` e `feita`; proposta da IA só depois de aceita.

| marca | vira |
|---|---|
| área `nivelar` | pincel `nivelar`: a área num nível (`altura` = y do chão; sem ela, a média de dentro); `borda` `talude` (rampa de `largura`, padrão 6) ou `arrimo` (degrau seco + muro de pedra como peça) |
| área `elevar` / `baixar` | pincel `deslocar`: `quanto` blocos (padrão 4), rampa de `largura` (padrão 8) |
| área `suavizar` | pincel `suavizar` com borda `largura` |
| linha `estrada` / `trilha` | pincel `estrada` (perfil alisado em 13 blocos, rampa até 1/3, ombro de 4), chão `estrada`/`trilha` (largura 5/3), ponte onde cruza água (tabuleiro, guarda-corpo, esteios, encontro) |
| linha `rio` | um rio de largura 6 e profundidade 2, depois dos rios do `rios.yaml` |
| posição de construção | a obra no lugar (abaixo) |
| área `praca` | chão `praca` (pedra) + relevo alisado, sem árvore |
| área `pasto` | chão `pasto` + cerca em volta, com porteira do lado da estrada mais perto |
| área `plantacao` | lavoura em leiras (3 de cultura, 1 rego), canteiros de 10 blocos, sem árvore nem planta |
| área `bosque` / `campo_florido` | bosque de carvalho e bétula / chão florido |
| linha `cerca` / `muro` | cerca de abeto / muro de pedra (2 de altura) |
| área `assentamento` | alfinete da IA pedindo a ficha (E5) |

Os números das marcas de terreno ficam no painel da marca na página.

**A obra no lugar.** O arquivo da construção roda duas vezes. (1) A prova, com o terreno de teste: a pegada e o
chão do desenho (`o.chao_teste`). (2) Depois da água, o **assento**: o y do piso é a mediana de (chão do lugar −
chão do desenho) na pegada (na palafita, o nível do rio menos `o.nivel_agua`); o relevo vira o do desenho na
pegada e até 2 blocos dela, e emenda no do lugar em mais 8 (rampa, aterro, corte); coluna com água não é mexida;
o `dique` roda de novo. (3) A obra roda com `encaixe.LUGAR` ligado: o `terreno_de_teste` lê o chão do jogo, e
fundação, patamar, escada e estacas se ajustam. Sai uma peça com o ar (corta e limpa); o chão que a obra veste
(areia, cascalho) vai junto. Árvores não nascem a 3 da pegada nem a 1 da estrada; plantas, a 1 da pegada.

**Avisos e propostas.** Corte ou aterro de 3+ blocos em 10% da pegada, água do desenho que cai em terra seca,
pegada na água: viram aviso, e a IA procura um lugar melhor até 24 blocos em volta e nas 4 rotações. Achando, põe
uma **posição tracejada** (`sobre` = a marca do usuário); aceitar troca a antiga (fica descartada). Sem lugar
melhor, um alfinete com o aviso. O inspetor roda na obra no lugar e entra no relatório.

**Depois.** As marcas usadas passam a `feita`; as propostas entram no `marcas.json` (uma nova troca a antiga da
mesma marca). O olho anterior fica em `out/terreno/regiao_antes` e a página alterna com `B`. O relatório
(`out/terreno/construir.json`) aparece em "última construção". Com o servidor desligado, o pacote vai para o save e
o regen roda; ligado, fica em `out/terreno/pendente` e `python -m mesa instalar --esperar` instala em segundos
quando ele parar.

**Primeiro caso (as marcas do usuário, 2026-11-27):** taverna (piso y 75), palafita (y 71), 3 estradas, pasto
com cerca, praça, o rio u0010. A IA propôs a palafita 20 blocos a leste (água de 56% para 100%) e a taverna girada
270 (corte/aterro p90 de 4 para 1). Limites: a palafita no lugar marcado deixa um degrau de pedra onde o desenho
tinha margem de rio e o lugar não tem; a cana da palafita pode soltar onde a água do lugar fica em outro nível; o
olho de região refaz tudo (~3 min), não só a região mudada.

## 5. Estado

Sessão 1 feita e testada no navegador (o clique, as quatro ferramentas, salvar, a recarga quando a IA escreve,
aceitar uma proposta, arrastar ponto e alfinete, desfazer, a vista de cima). Falta o portão do E4: o usuário marca
uma estrada e três alfinetes, a IA constrói a partir disso, e a página mostra o resultado no lugar certo.

Limites conhecidos:
- A planta da construção é desenhada no nível do chão da origem: em encosta ela "flutua" ou "afunda" um pouco no
  isométrico. O encaixe no relevo de verdade é da sessão 2.
- O clique ignora as árvores: clicar numa copa marca o chão debaixo dela.
- Os ladrilhos mostram as construções só depois do `mesa construir`.
