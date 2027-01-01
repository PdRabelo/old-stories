# Projeto Mesa: o retorno do jogo e o plano do inspetor (E2)

> Rascunho de 2026-11-26; 3.1 (kit) e 3.4 (refazer as duas casas) feitos em 2026-11-27 (seção 5). Continua o E2 de [`MESA_PILOTO.md`](MESA_PILOTO.md). Kit: [`MESA_OBRA.md`](MESA_OBRA.md);
> caderno: [`MESA_CADERNO.md`](MESA_CADERNO.md).

## 1. O retorno (usuário, no jogo, 2026-11-26)

- **Ferraria v2 e taverna v1: nota 8 de longe.** De perto, nenhuma das duas faz sentido. O usuário chamou isso de
  "espaço liminar": bonita à primeira vista, e cada vez mais estranha quanto mais se olha. A ferraria está mais perto
  do alvo. A taverna está "muito bugada".
- As duas foram vistas pela maquete (`python -m mesa obra <id> --jogo` + `/place template`), no save `campina`
  plano.
- O que os prints mostram:
  - viga escura da forja flutuando sob a pedra do sobrado (ferraria);
  - pilar do telheiro que não chega ao telhado, com o forro de lajes solto no ar (ferraria);
  - pontas de pedra do telhado soltas no ar e contorno grosso como parede (ferraria);
  - forro e enchimento do telhado enchendo o sótão e os quartos de tábua maciça (taverna);
  - laje e escada de pedra e de madeira dentro do miolo da torre: o telhado foi assentado depois de a torre ser
    esvaziada (taverna, confirmado no código: 7 blocos);
  - telhado do alpendre batendo na torre, deixando um corredor estranho entre telhado e parede (taverna);
  - topo do cone: coluna de ardósia, cerca e para-raios meio soltos, e a fumaça da chaminé passando pelo cone;
  - a cobertura do caramanchão sai como um tapete chato de folhas sobre a viga grossa;
  - as persianas das janelas da cervejaria se amontoam em cima da porta dupla de carga;
  - parapeito entrando na aba do pilar da forja no alpendre;
  - segundo andar da taverna: tabiques que param no meio, portas que não levam a nada, escuro, quase sem janela;
  - porta do salão abrindo direto sobre a escada que desce para a adega.

## 2. As quatro causas (do kit, não de uma casa)

1. **Uma etapa atropela a outra.** Cada passo escreve por cima do anterior sem saber o que é aquilo. Telhado,
   enchimento, forro e chaminé entram em cômodo.
2. **O pilar e a viga da forja não servem de estrutura.** Eles têm seção menor que um bloco e aba, então não
   encostam em bloco cheio: flutuam, deixam fresta e brigam com o parapeito.
3. **Peças sem apoio.** Pontas do telhado, remate do cone e braço da tabuleta.
4. **O interior não tem lógica de uso.** Não existe planta de cômodos com porta e caminho. Móveis, tabiques e
   janelas são postos um a um.

## 3. O plano (próxima sessão, nesta ordem)

### 3.1 Kit

- **Cômodos reservados:** `o.comodo(nome, x0, y0, z0, x1, y1, z1)` declara o volume de ar de um cômodo. `por()` de
  telhado, enchimento, forro, chaminé e desgaste não entra num cômodo. Uma tentativa vira aviso, e o aviso fica
  registrado (`o.notas`). Só o mobiliário daquele cômodo (`o.por(..., comodo=nome)`) entra.
- **Estrutura de tora vanilla:** pilar e viga estruturais passam a usar `stripped_dark_oak_log` ou `spruce_log`, com
  o eixo certo. `papel("pilar")` e `papel("viga")` ficam só para viga à vista que emenda com ela mesma, sob forro ou
  sobre enxaimel, nunca encostando em telhado, pedra ou parapeito.
- **Apoio obrigatório:** as pontas (`_pontas`), os remates e os braços só ficam se houver bloco embaixo ou do lado
  na mesma fiada. Senão, saem.
- **Janela ciente da porta:** a persiana não entra em célula ao lado de porta ou de outra persiana. O vaso fica só
  no peitoril de fora.

### 3.2 Inspetor (`python -m mesa inspecionar <id>`, saída em texto)

- **Caminho:** parte da célula da frente da porta principal e anda com 2 blocos livres de altura, subindo degrau,
  escada e escada de mão. Lista o cômodo, a cama, o balcão ou o andar que não se alcança.
- **Blocos soltos:** bloco sem apoio, olhando também o apoio que só existe no modelo (lanterna pendurada precisa de
  bloco em cima; tocha de parede precisa de parede).
- **Invasão:** bloco de telhado, forro ou alvenaria dentro de um cômodo declarado.
- **Escuro:** célula de piso andável com luz estimada abaixo de 7 (lanterna, braseiro e janela por perto).
- **Portas:** porta sem chão andável dos dois lados, porta que abre sobre vão ou escada, persiana sobre porta.
- **Cabeça:** piso andável com menos de 2 de altura livre dentro de cômodo.
- O inspetor roda junto com `obra`. A obra só vai para o usuário com o inspetor limpo, ou com cada aviso
  justificado no caderno.
- **Feito em 2026-11-26** (antes do kit da 3.1): ver a seção 4.

### 3.3 Passeio (olho)

- `python -m mesa obra <id> --passeio`: vistas em primeira pessoa a 1,62 de altura, com a câmera em perspectiva que
  as fachadas já usam:
  - da porta para dentro;
  - de cada cômodo, olhando para o centro;
  - do pé de cada escada para cima;
  - do topo de cada escada.
- Cerca de 8 imagens por casa, numa folha só, de dia e com as luzes.
- Na mesma passada, conserta as fachadas a 6 e a 16 blocos da folha, que na taverna caíram dentro da torre e do
  alpendre (a câmera tem de ficar fora de qualquer bloco e olhar para a porta).

### 3.4 Refazer as duas casas com isso

- **Ferraria:** trocar a estrutura de forja por tora vanilla, o telheiro com pilar até o telhado, as pontas com
  apoio. A forma fica.
- **Taverna:**
  - declarar os cômodos (salão, cervejaria, adega, torre em 3 níveis, quartos);
  - refazer o andar de cima como corredor com 3 quartos fechados, cada um com janela, luz, cama, baú e mesa;
  - ligar a torre aos quartos com porta e patamar;
  - tirar o telhado de dentro da torre;
  - afastar a escada da adega da porta;
  - cone com remate apoiado;
  - caramanchão com treliça de tora fina e folha esparsa, não um tapete;
  - porta de carga sem persianas em volta.
- Gerar a maquete de novo (`--jogo`) para o usuário andar dentro.

### 3.5 Depois

- Sítio do fazendeiro e casa sobre a água, já com cômodos, inspetor e passeio desde o início.
- **Lição para o caderno:** a nota de longe não basta. O portão do E2 passa a ter duas notas, de longe e de perto
  (andando dentro).

## 4. O inspetor (feito, 2026-11-26)

> Desde 2027-01-01 toda obra nova responde também às regras de quem anda por dentro: [`MESA_PERTO.md`](MESA_PERTO.md).

Código: `worldgen/mesa/obra/inspetor.py`. Testes: `worldgen/tests/test_mesa_inspetor.py`. Roda sozinho
(`python -m mesa inspecionar <id>`, sai com código 2 se houver aviso) e no fim de `python -m mesa obra <id>`
(`--sem-inspetor` desliga).

**Como ele lê a obra:** com as formas dos modelos do jogo (o jar que o olho já usa; sem ele, pelo nome).

- Colisão em meias fatias de altura: uma caixa conta quando atravessa o quadrado central de 0,6 bloco (o corpo).
  Assim, persiana e escada de mão encostadas na borda deixam passar, e vidraça, corrente e cerca, não.
- Contato pelas faces que cada modelo toca de verdade, com 1 px de folga (o caminho de terra tem 15 px).
- Luz como o motor: bloco cheio opaco barra; porta e vidraça deixam passar.

**O que ele separa:**

- "De dentro" é a posição coberta que pisa em piso feito (tábua, pedra). O chão de terra sob o beiral e o
  terreiro sob o caramanchão contam como de fora.
- Grupos de menos de 3 posições e ocos de telhado (piso só de laje e escada) viram uma linha de informação,
  não aviso.
- A escada de cabeça para baixo (balcão no lugar, cornija, mísula) e os móveis não servem de piso.

**Aceitar um aviso:** `o.aceitar(chave, motivo)` no arquivo da construção, com a chave que o inspetor imprime.
O motivo também vai para o caderno.

**Kit (só o mínimo para o inspetor):** `o.comodo(nome, x0, y0, z0, x1, y1, z1)` e
`o.por(..., comodo=nome)`, que grava `o.dono`. Ainda não bloqueia nada, isso é da 3.1. Sem cômodos
declarados, invasão e teto baixo não são verificados, e o relatório avisa.

### 4.1 Primeira passada nas duas casas

O inspetor confirma o que os prints mostraram e acha mais coisa. As chaves estão no relatório.

**Do kit (as duas casas):**

- `escada_de_terreno` assenta o primeiro degrau em `y_de - 1`. Fica 1 bloco cheio na soleira das portas de
  fora, que só se sobe pulando: a porta da ferraria (2,1,9) e a porta de carga da cervejaria.
- `escada_reta` com 4 degraus para um andar 5 acima termina 1 bloco abaixo do piso de cima. Os quartos da
  taverna e o sobrado da ferraria só se alcançam pulando.
- A viga e o pilar da forja (`dark_log_beam`, `dark_log_pillar`) têm 2 px de fresta para todo lado. Não
  encostam em nada, e os anéis de viga ficam "sem contato com o chão". Isso confirma a causa 2.

**Taverna:**

- As portas dos tabiques (5,6,3 e 10,6,3) abrem para dentro da parede de tábua.
- A porta quartos-torre (8,6,8) dá na escada de pedra do contorno do telhado, que ficou dentro da torre.
- A porta torre-cervejaria (6,1,10) é tapada pelo feno, e a porta torre-alpendre (10,1,10) não tem chão
  embaixo.
- A escada de mão da torre (8,7,11) encosta numa vidraça.
- A persiana fica na frente da porta de carga (4,1,15).
- A lanterna de parede e a tabuleta do alpendre ficam sem apoio, por causa da fresta da viga e do pilar.
- Cipós do caramanchão estão sem parede, e a cerca com o para-raios do cone está solta.
- Com isso, as camas, o baú dos quartos e a cervejaria inteira ficam fora de alcance.

**Ferraria:**

- O forro de lajes do telheiro está solto no ar (x -4..-3, y 4).
- Há uma lanterna pendurada no nada (4,8,5).
- A placa do ferreiro está pendurada na viga com fresta.
- As pontas de pedra do telhado estão soltas (4,17,-1; 4,17,11; 16,12,5).
- A porta da loja para a oficina (8,1,5) abre direto sobre o degrau. Se for de propósito, aceitar com motivo.

**Escuro:**

- De dia, nenhuma das duas acusa piso abaixo de 7: a luz entra pela janela e pela porta.
- O escuro que o usuário viu no andar de cima da taverna é de noite, ou é penumbra. O relatório dá a parte do
  piso abaixo de 7 só com lanterna e fogo (taverna 8%, ferraria 2%).
- Se o portão de perto pedir mais, o critério pode ir para luz de bloco.

## 5. Kit (3.1) e as duas casas refeitas (3.4), 2026-11-27

O kit passou a barrar invasão de cômodo, usar tora vanilla na estrutura, apoiar as pontas, ter janela ciente da
porta, escada que alcança o andar e soleira de laje (detalhes em [`MESA_OBRA.md`](MESA_OBRA.md)). Com isso e o
inspetor, as duas casas foram refeitas até saírem limpas.

**Ferraria v3** (limpa, 3 avisos aceitos com motivo):
- estrutura de tora, tirantes de forro a forro, lanternas sob eles, telheiro com forro e encosto na parede;
- escada da loja com 5 degraus (alcança o sobrado), soleira de laje na porta da frente e na da oficina;
- coifa com ombreiras e carvão na borda (sem teto baixo); pontas do telhado em bloco cheio;
- aceitos: o sótão acima dos tirantes (2) e o topo da pilha de lenha sob o beiral leste.

**Taverna v2** (limpa, nenhum aviso aceito):
- cômodos: adega, salão, cervejaria, três andares da torre, três quartos e corredor;
- o andar de cima é corredor ao sul e três quartos ao norte, paredes até o forro do telhado, porta, janela, cama,
  baú, mesa e luz em cada quarto; a escada de cima sobe pelo canto sudoeste e a da adega pelo leste, com guarda;
- a torre atravessa os telhados (`tel.excluir`), tem escada de mão de parede cheia atrás, porta de fora com chão e
  os três andares ligados (corredor e salão);
- cone com remate em bloco cheio; caramanchão de tora com ripa e folha esparsa, cipó só sob a folha;
- feno longe da porta da torre, porta de carga sem persianas, soleira de laje.

Falta: 3.3 (passeio em primeira pessoa, que também conserta as fachadas a 6 e a 16 blocos, hoje dentro de bloco
na taverna) e o olhar do usuário no jogo (maquetes novas em `bancada/ferraria` e `bancada/taverna`).
