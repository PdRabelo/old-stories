# O que o rio devolve

Estudo do Vau · 31/12/2026. **O Pente do Rio está construído** (seção abaixo). O resto do texto é o estudo que levou até ele. Continuam valendo o [pedido da Campina](CAMPINA_PEDIDO.md) e o [método do mundo](MUNDO_METODO.md). O censo foi aprovado em 2027-01-01 e a rua está construída ("A rua", abaixo).

**O Vau de hoje fixa o piso de acabamento de um trecho comum.** Para virar um destino, ele precisa de uma imagem que o jogador consiga descrever a um amigo e de uma coisa que queira fazer dentro dessa imagem.

## Depois da primeira caminhada (31/12/2026)

O usuário andou pelo Vau e trouxe dez prints. Os defeitos, a causa de cada um e o que hoje os pega estão no [método do lugar](LUGAR_METODO.md#7-os-dez-defeitos-e-o-que-hoje-os-pega). O que mudou no lugar:

**A ilha é ilha.** O lago ficou mais fundo (8 a 10 blocos) e corre em volta dela inteira. No ponto mais curto são 21 blocos de água; da casa do barco, uns 30. Não se chega a pé nem aos saltos. A água do meio tem o que ver: o arco de pedra agora está de pé dentro do lago, no meio da travessia, e emoldura a árvore na ida e a casa do barco na volta.

**O que é leve fica pendurado, o que é pesado afundou.** Debaixo do arco há um naufrágio com a lanterna ainda acesa. Entre a ilha e o barco dos achados, o sino da torre que a cheia levou.

**O barco dos achados é o centro da passagem.** A corda com objetos que ficava alta na árvore virou o cordame de um barco parado no meio do caminho. Quem vai da curandeira à rua entra por um bordo e sai pelo outro, com os objetos à altura dos olhos. É o posto da guardiã dos achados. Os 46 pertences da copa continuam na árvore.

**O cais virou casa do barco.** Dois lances de pedra descem o barranco até um galpão sobre a água, com a canoa, os remos e dois degraus que entram no lago. É de lá que se sai para a ilha.

**A margem oeste desce.** Era um paredão reto de sete blocos ao lado da casa do barco. Agora há uma praia de areia, por onde sai da água quem volta da ilha a nado.

O caminho das folhas vai da curandeira à rua por dentro do barco. O campeão de palha foi para o capim entre a rua e a água, onde o percurso ficava 30 segundos sem nada novo.

O texto abaixo descreve a versão anterior e fica como registro.

## O que foi construído

**A imagem.** Saindo da curandeira, um arco de pedra enquadra o salgueiro dos achados, e um galho dele atravessa o remanso por cima do caminho das folhas. A árvore cresceu de 27 para 46 blocos e floresce do lado do rio, da copa à ponta do galho. Seis raízes descem até o leito dos dois lados da passagem. É o pente: entre elas ficaram um tronco, barris e uma porta inteira.

**O caminho.** São quatro, conferidos com o corpo do jogador, na ida e na volta, na montagem e nos chunks que o motor gera do pacote instalado (`mesa avaliar vau --motor`, com os mesmos números nos dois):

| Caminho | Antes | Agora |
|---|---|---|
| Curandeira → Norte → Praça → Rua, pelas folhas | vão de 4,24 blocos no meio | maior vão de 1,41 |
| Folhas → pé da árvore | dava a volta, com pulos | direto, sem pulo |
| Trilha → tablado da lanterna | a escada entrava no rio | chega a um tablado seco, com a canoa amarrada |
| Tablado → por baixo do arco → árvore | só por cima da folha que cobria o cais | novo: a escada agora leva a algum lugar |

**De perto.** Os 46 achados continuam na copa. A corda alta com objetos ficou, com lanternas entre eles. Um bote em pé, encostado numa raiz, virou um pequeno altar com luz e um objeto dentro. No pé da árvore há um toco com lanterna e um achado sozinho. À noite a copa e a florada acendem por dentro.

**Onde se mexe.** Tudo é dado do lugar, nada está no gerador: a árvore em [arvores.yaml](../worldgen/vitrines/campina/distritos/varzea/vegetacao/arvores.yaml) (`flor`, `bracos`, `tocos`), o arco em [vau.yaml](../worldgen/vitrines/campina/distritos/varzea/terreno/vau.yaml) (`soltas`, `luzes`), a cena em [lanterna_de_quem_subiu_c.py](../worldgen/cenas/lanterna_de_quem_subiu/lanterna_de_quem_subiu_c.py).

**O que ficou de fora.** A balsa e a vila, que vieram depois (abaixo). Não houve bloco novo na Forja: nada do que faltou era falta de bloco.

### A rua (2027-01-01)

Seis casas, o mercado e a balsa, no lote `ia0013`. Cada casa tem uma forma só dela, e a forma conta o que aconteceu ali:

| Obra | O que se lê de fora |
|---|---|
| [Taverna do Casco](../worldgen/vitrines/campina/distritos/varzea/construcoes/taverna_do_casco.py) | o casco virado que a cheia deixou; as costelas da proa cobrem o terraço, e a Guilda atende na boca dele |
| [Casa dos Achados](../worldgen/vitrines/campina/distritos/varzea/construcoes/casa_dos_achados.py) | três caixas tortas empilhadas, um armário que virou parede e uma porta sem casa no quintal |
| [Casa da Curandeira](../worldgen/vitrines/campina/distritos/varzea/construcoes/casa_da_curandeira.py) | redonda entre duas raízes, e o quarto novo de tábua de caixote para quem o rio traz |
| [Cordoaria](../worldgen/vitrines/campina/distritos/varzea/construcoes/cordoaria.py) | sobre pilares, com as cordas esticadas por cima da rua |
| [Casa do Balseiro](../worldgen/vitrines/campina/distritos/varzea/construcoes/casa_do_balseiro.py) | alta e estreita dentro d'água, com a balsa amarrada embaixo |
| [Defumadouro](../worldgen/vitrines/campina/distritos/varzea/construcoes/defumadouro.py) | o cone preto que solta fumaça por frestas, com o jirau de peixe na água |
| [Mercado das folhas](../worldgen/vitrines/campina/distritos/varzea/construcoes/mercado_das_folhas.py) | a praça é a folha de nenúfar; as bancas chegam de manhã pela água |
| [Fios dos achados](../worldgen/vitrines/campina/distritos/varzea/construcoes/fios_dos_achados.py) e [cabo da balsa](../worldgen/vitrines/campina/distritos/varzea/construcoes/cabo_da_balsa.py) | as linhas que amarram a vila: da casa ao barco, e de uma margem à outra |

`mesa avaliar vau` anda da rua a cada morador e a cada banca, na ida e na volta. A balsa é cenário: Orren dá rumor e missão, não viagem.

### As cenas dos caminhos (2027-01-01)

O usuário sentiu falta, no resto do Vau, da densidade do centro da ilha. Estas ficam no lote `ia0013`, uma por arquivo, e todas têm câmera em
[`olho/vau.yaml`](../worldgen/avaliacoes/campina/olho/vau.yaml). Coordenadas da vitrine; no jogo, subtraia 1536.

| Cena | Onde | O que conta |
|---|---|---|
| `horta_dos_cascos` | estrada do Porto (908, 1977) | o barco emborcado que virou portal e latada; quem a curandeira trata vem regar, e a cerca é das bengalas que ficaram |
| `pouso_do_rio` | margem da curandeira (970, 2022) | uma pedra por pessoa que o rio trouxe; a última é a do jogador |
| `salgueiral_podado` | trilha do remanso (962, 2038) | os feixes que esperam a balsa, para a cordoaria |
| `fonte_do_barranco` | trilha do remanso (978, 2060) | as faixas da curandeira secam ao lado do poço do meio: a água do rio não serve para ferida |
| `escada_do_mel` | trilha do remanso (980, 2084) | Ivarn tira um favo por vez; a mancha clara na pedra é do último |
| `tronco_da_cheia` | trilha do remanso (1014, 2100) | a cheia que largou a balsa na margem largou também o tronco, e a ponta vai virando lenha do defumadouro |
| `regua_das_cheias` | trilha do remanso (1044, 2100) | uma tábua na altura de cada cheia; numa das alturas só sobraram os pregos |
| `espera_do_bocudo` | folha (987, 2028) | a mordida redonda na folha, o corte reto na rede, e a vara de pesca do tamanho de quem acredita |
| `sapateira` | estrada da capital (1131, 1972) | quem chega pendura a bota de couro e desce descalço; quatro donos nunca voltaram |
| `passadeira` | da folha do mercado à rua (1055, 2041) | três balsas amarradas por gente diferente, e uma porta servindo de tábua |
| `primeira_casa` | trilha do remanso (1061, 2074) | a porta azul na pedra: Vaelis morou aqui antes de ter casa, e cada vela de nicho é uma coisa devolvida |
| `remendo_das_redes` | folha grande (1044, 2034) | dois montes de rede, e só um está sendo remendado |
| `rancho_das_canoas` | estrada da capital (1101, 1973) | a canoa que Orren faz escondido |
| `pombal` | estrada da capital (1119, 1990) | os bilhetes que voltaram fechados, todos para o mesmo nome |
| `pinheiro_do_ninho` | estrada da capital (1121, 1967) | a águia põe no ninho o que o rio traz, e entre os galhos há uma bota |
| `bebedouro_de_alavanca` | estrada do norte (1043, 1909) | uma pedra no contrapeso por tropeiro que passa |
| `sino_novo` | estrada do norte (1066, 1896) | o sino que ninguém foi buscar, pendurado onde a carroça quebrou, com o badalo enrolado em lona para não acordar o do fundo |

### Lições

1. **Cor numa parte só cria outro objeto.** O primeiro galho era todo rosa. Dois críticos, sem se conhecer, leram "outra árvore" e perderam o salgueiro. A flor virou um campo contínuo na árvore inteira.
2. **Um destino conserta uma escada.** Virar os degraus resolvia o defeito. O que deu sentido à descida foi ter para onde ir depois dela.
3. **Pedra sem pedra em volta parece trazida de fora.** O arco precisou das que caíram dele. A faixa clara contínua da cheia lia como listra pintada e virou um veio falhado.
4. **O enquadramento errado esconde a peça principal.** A caixa da ficha cortava o galho novo, e a métrica dizia que nada tinha mudado. Ao mudar o tamanho do marco, conferir a caixa antes de ler número.
5. **As faixas de arte continuam sendo hipóteses.** Na entrada, o salgueiro passa do teto de 26% da tela e a água não chega aos 4%. As faixas não foram ajustadas para passar. Se o Pedro gostar da entrada assim, o teto estava errado, e isso é a primeira calibração de gosto da ferramenta.

## A rodada que levou até aqui

**Direção do Pedro.** Manter os pertences na árvore e aproveitar a corda alta com objetos. No primeiro teste, preservar os 46 da copa. O fio alto da galeria recebe peças adicionais que se destaquem contra a abertura de luz. A intenção é ver o agrupamento do remanso e reconhecer os objetos ao chegar.

**Balsa.** O desenho explora a escala do vão. A [travessia do trecho fundo](../worldgen/vitrines/campina/agua/rios.yaml) fica no rio principal, ao norte da ilha. A canoa da lanterna fica no remanso da curandeira. São duas cenas distintas. Proponho manter a balsa amarrada na primeira versão da vila, após a aprovação do censo, com cabo de tração, sino e espaço de espera. O balseiro pode contar o que viu da ilha no céu. A passagem a pé continua disponível. Uma missão que peça a travessia pode justificar depois uma balsa guiada entre margens. Pilotar livremente é uma decisão de jogo separada.

**Ordem proposta.** Primeiro guardar a leitura atual. Depois corrigir a chegada à água, conferir o salto nos dois sentidos e acrescentar uma câmera apontada para a lanterna. Só então comparar essa versão corrigida com o Pente do Rio em volumes simples, com o fio e os pertences da árvore. Avaliar a passagem do ponto de vista de quem sai da curandeira, de quem está sobre a água e de quem volta da ilha. Deixar o resto do mapa e os sistemas de barcos para depois dessa prova.

### Ferramenta disponível na Mesa

Na raiz do projeto, em PowerShell, a região padrão de `avaliar` é a primeira do mundo oficial. Para outra, indique `--vitrine` antes do comando.

```powershell
.\mesa.cmd avaliar vau
.\mesa.cmd avaliar vau --comparar original
.\mesa.cmd avaliar vau --comparar original --guardar revisao_um --json --exigir
```

A [ficha](../worldgen/avaliacoes/campina/vau.yaml) separa metas por lugar. O [avaliador](../worldgen/mesa/avaliar.py) verifica se fontes, pacote instalado e mapa têm a mesma revisão e consulta os chunks completos do save, inclusive edições locais. Se ainda não foram gerados, a leitura falha. A superfície vem do mapa da Mesa. Com `--motor`, um servidor sem tela gera os mesmos chunks numa cópia e a leitura sai dela. Nenhum desses comandos instala um pacote ou altera o save.

- `--guardar original` foi executado no Vau inicial. As leituras ficam localmente em `worldgen/out/avaliacoes/campina/vau/`. Nomes não se sobrescrevem. Em outro checkout sem o arquivo, capture a base antes da primeira mudança.
- A comparação mostra a diferença atual menos anterior. Exige a mesma ficha, inclusive ordem das paradas, e a mesma versão do avaliador. Se mudar a área do cais ou as paradas, refaça a base nas coordenadas novas antes de mexer no mundo. Comentários e espaços não contam.
- `--exigir` devolve código 2 para falha de integridade. Erro de leitura devolve 1. Sem a opção, uma medição completa devolve 0 mesmo se encontrar falhas. A checagem é independente do comando de construção.
- O piso precisa atravessar a caixa em uma cota única e ter duas células livres acima. O teste cobre o tablado, sem provar o caminho completo desde a trilha. Os vãos são distâncias diretas entre as manchas que contêm os pontos da ficha. Dois blocos são o limiar inicial de revisão dos passos curtos. Para o alvo da câmera, oito blocos de desvio horizontal geram aviso. Ambos são hipóteses locais.
- A contagem da copa verifica se uma corda vertical contínua termina em um bloco de apoio esperado. É uma aproximação. Não identifica o dono de cada galho. As câmeras do avaliador projetam os centros dos itens em 16∶9 e testam obstáculos no caminho. Tratar folhas como opacas ou transparentes dá duas estimativas. O estudo exploratório abaixo usava raios sem enquadramento.

**Primeiro ensaio em memória.** Sobre a leitura original, quatro tábuas simuladas em y=63, x=974…977, z=1993 abriram uma faixa livre. Os dois avisos e os 46 pertences na copa permaneceram. Ainda falta desenhar o desembarque real, acomodar a folha e julgar a vista no jogo.

## Uma pista em Wynncraft

Observe primeiro o desenho das massas com os olhos semicerrados. Depois procure algo da escala de uma porta. Por fim siga um caminho. O mapa permite estudar os dois primeiros passos e sugerir trajetos. Só uma caminhada revela o ritmo, os atalhos de verdade e o som.

| Recorte do mapa oficial | O que se vê | Experimento em Old Stories |
|---|---|---|
| [Auburn Forest](https://map.wynncraft.com/#/-1861/64/-1146/-2/wynn-main/Wynncraft) | O laranja baixo aparece em massas. Copas altas amarelas e vermelhas pontuam encostas. A cor volta no chão. Há água e sombra debaixo de saliências junto a clareiras iluminadas. | Reconhecer a Várzea por recortes sem a árvore principal. Dar a cada planta porte, lugar, vizinhos e um efeito no chão. |
| [Royal Dam e a cidadela](https://map.wynncraft.com/#/-1861/64/-1146/-3/wynn-main/Wynncraft) e capturas de Fruma | A curva da barragem chega ao anel da cidade. As torres marcam articulações. O vazio da praça deixa perceber a dimensão da muralha. No outro extremo, a floresta verde muda até a proporção de tronco e copa. | Desenhar uma única seção que atravesse margem, espaço público e edifício. Decidir o vão que deve ficar livre antes de detalhar os volumes. |
| [Entorno de Ragni](https://map.wynncraft.com/#/-890/64/-1618/-2/wynn-main/Wynncraft) | Água saindo da sombra, bocas em cotas diferentes, neve acima e um portão que dá escala à montanha. | Uma passagem que devolva o jogador à luz olhando para algo que já conhece por outro lado. |
| [Emerald Trail](https://map.wynncraft.com/#/-620/64/-1640/-2/wynn-main/Wynncraft) | Muito gramado livre. A mesma forma escura aparece no campo e atravessa uma construção. É possível inferir uma ameaça antes de ler uma missão. | Levar um motivo por três escalas. Testar se alguém reconhece a relação entre as partes sem legenda. |

Minha hipótese é que **a mudança de escala conserva o significado**. No mapa, a barragem explica o sítio da cidade. Mais perto, a muralha organiza a praça. De perto, aparece a porta. Outra hipótese testável é a importância do intervalo. Se preencher o gramado da Emerald Trail de pequenas maravilhas, as pontas pretas perdem contraste. Nada disso revela a fórmula interna da equipe de Wynncraft.

## O que existe no Vau

Base local de 31/12, pacote `f28e0318…`, revisão do mapa igual à do pacote instalado. Conferi os chunks completos do save oficial. A Mesa valida 1 lugar, 9 marcas, 37 pinceladas e 6 itens de água. Há três cenas instaladas. As seis casas estão no [censo](../worldgen/vitrines/campina/distritos/varzea/lugares/vau/censo.yaml). A vila construída, a balsa e o mercado ainda estavam por vir (vieram em 2027-01-01). Esta leitura avalia a paisagem e a entrada disponíveis.

### A escada tem três problemas diferentes

1. **Intenção.** A [história](../worldgen/cenas/lanterna_de_quem_subiu/cena.yaml) fala de acender, toda noite, a lanterna na canoa de alguém que sumiu. A [versão C](../worldgen/cenas/lanterna_de_quem_subiu/lanterna_de_quem_subiu_c.py) pôs a lanterna no alto de seis degraus, com barril no fim. A canoa desapareceu da construção. O [ponto de foto](../worldgen/vitrines/campina/distritos/varzea/fotos.yaml) ainda olha para a canoa antiga em torno de (951, 1965). A marca está em (967, 1993), a cerca de 32 blocos do alvo.
2. **Composição.** A cena usa a própria cota da água como piso. Em coordenadas locais x=974…977, z=1992…1994 há 10 tábuas e 2 troncos em y=62. Em y=63 há 9 blocos de nenúfar, 2 postes e 1 barril. Não existe piso de madeira exposto. Uma folha pode ser pisável e ainda apagar a leitura de um cais.
3. **Revisão.** Em `out/terreno/construir.json`, a obra ia0007 tem a lista de avisos de implantação vazia e três alertas do inspetor, entre eles o barril inalcançável. A [geração de propostas](../worldgen/mesa/construir.py) usa os avisos de implantação. A [inspeção da cena](../worldgen/mesa/obra/lugar.py) ocorre sobre a obra, sem a composição completa com a flora. O alerta merece investigação. Ele sozinho não demonstra que um jogador no save não alcança o barril.

**Correção proposta.** Manter a lanterna e devolver a canoa ao ritual. Escavar um patamar lateral no barranco. Fazer o último lance acompanhar a margem e terminar num tablado seco acima da água, com amarração, trecho livre para a canoa e uma ligação deliberada à folha por outra borda. Reservar em 3D o piso, o corpo do jogador e a água de atracação antes de plantar. Se a intenção for desembarcar direto na folha, retirar o cais e desenhar uma transição de raiz para folha que assuma isso. Preservar a foto antiga para comparação e acrescentar vistas de quem desce e de quem chega pela água.

### A distância entre uma ideia e sua leitura

| Medida repetível | Leitura e limite |
|---|---|
| 300 × 300, x=[860,1160), z=[1810,2110). Pico 25 blocos acima da mediana, maior desnível de 10 em 4, 44% das janelas de 64 com amplitude menor que 10. | A [carta](../worldgen/mesa/terreno/carta.py) foi aplicada à superfície do mapa, água incluída. Ela ignora árvores, saliências 3D e o interior de cavernas. A várzea pode continuar baixa. Um único corte que enquadre a ilha pode valer mais que levantar tudo. |
| 13 manchas de folha. Curandeira → Norte → Praça → Rua tem vãos mínimos de 1,41 / 4,24 / 1,00 blocos. | Distância euclidiana entre bordas dos blocos do save. O salto central destoa da promessa de passos curtos. Experimentar uma folha jovem ou uma raiz baixa, validar ida e volta no jogo e preservar a trilha seca. A medida não simula colisão, impulso ou habilidades. |
| 46 achados na ilha. Distância mediana até eles de 64 blocos na entrada, 44,4 na praça e 22,4 junto à ilha. | A 64 blocos, um objeto frontal de 1 bloco, no centro de uma tela de 1080 px de altura com campo vertical de 70°, ocupa cerca de 12 px. Uma bota pode ocupar bem menos. Reservar a identidade do objeto para a aproximação. |
| Na entrada, 12 de 46 raios para os centros passam com a folhagem tratada como opaca e 35 com ela ignorada. | Amostragem de 5 pontos por bloco, sem enquadramento ou teste de textura, com lista reduzida de obstáculos. É uma análise de sensibilidade. Não equivale à quantidade de objetos identificáveis. Buscar uma abertura na copa e um grupo com silhueta coletiva. |

Para reproduzir, dentro de `worldgen`, com o mapa da Campina e os chunks locais já gerados, rode `python -m examples.estudo_vau`. O [estudo](../worldgen/examples/estudo_vau.py) lê o save sem escrever nele. As caixas são fixas para a comparação desta revisão. Reconfira os alvos se mover a cena. A revisão identifica o pacote, sem garantir que não houve edição posterior no jogo.

## Um conceito para testar • O Pente do Rio

**Quando o rio enche, uma árvore penteia a correnteza. A vila aprendeu a recolher o que fica preso nos dentes.** É uma interpretação local da lei já escolhida, as plantas da água crescem até o tamanho de casas. A árvore apanha coisas na cheia. Os moradores penduram os achados. Continua sendo um gesto humano de cuidado.

- **De longe.** O salgueiro da ilha tem um galho lateral imenso, puxado para jusante. Raízes compridas descem dele em arcos de vãos desiguais. Entre os dentes há uma janela clara por onde se vê água e, no momento certo, a balsa. Uma faixa de tecidos e cordas pende do galho como uma marca de cheia no ar. Preservar céu entre os três salgueiros. O da curandeira abraça, o da ilha se inclina, o da rua faz uma abóbada.
- **Na travessia.** A margem atrás da ilha sobe só de um lado. Uma antiga passagem de água vazou a pedra sob um ombro de terra. Em cima corre a trilha seca. Na sombra embaixo, as raízes seguram redes, remos, uma porta inteira. Lá dentro há uma escada de serviço que volta à praça. Da saída se vê o avesso dos achados e a casa de onde o jogador veio. O canal da balsa fica livre.
- **Na rua.** A cordoaria estica fios sobre o caminho, a galeria da guardiã recebe os fios e o mercado ocupa o alargamento na folha. A mesma estrutura é oficina, cobertura pública e acesso para quem baixa os objetos. O casco virado da taverna marca a cota de uma cheia extraordinária. Construir primeiro essa seção, depois fechar paredes onde a vida dos moradores exigir.
- **Perto.** No censo, a cordoeira ainda trança um fio vermelho na corda do ex-marido. Fazer o jogador seguir esse fio até a varanda deslocada do balseiro. Sob um vão baixo, a etiqueta mais velha está presa a um único sapato de criança. A história de Vaelis fica para quem parar.
- **Na volta.** A lanterna da canoa, apagada de manhã, está acesa. O varal esvaziou, um objeto antes molhado foi etiquetado, falta uma peça na árvore. Escolher uma mudança que o jogo possa executar e que o jogador possa testemunhar. A iluminação sozinha já dá atmosfera. A mudança de estado dá evidência de habitantes.

### Flora que continua existindo fora do cartão-postal

| Ambiente | Forma e distribuição | Relação com a vila |
|---|---|---|
| Correnteza | Touceiras de junco inclinadas na direção da água, quebradas por faixas de lama, com sementes claras em linha na cota da cheia. | A mesma fibra aparece nos cestos e redes. A interrupção do junco denuncia o embarque. |
| Remanso | Folhas jovens dobradas perto das raízes, adultas abertas na luz, folhas velhas rasgadas e presas nas margens. Reservar uma faixa de reflexo sem plantas. | As nervuras indicam o eixo de travessia. O tamanho muda o uso de degrau para banca e praça. |
| Sombra úmida | Samambaias em espiral no pé, raízes pendentes e colônias de fungos seguindo a mesma faixa de umidade na pedra e na madeira. | A curandeira reproduz em canteiros o que nasce espontaneamente no vão. |
| Alto seco | Copas baixas, inclinadas, com a face inferior prata visível na borda. Deixar clareiras onde se enxerga o rio. | A linha pálida anuncia o vale antes da água. Fazer a transição para a campina em manchas. |

Primeiro testar volumes com o que existe. A [Forja](../art/forge/fichas/conjunto_vau_vegetacao.md) entra quando faltar uma forma legível, por exemplo uma folha juvenil enrolada vista de perfil. Pedir tamanho aparente na câmera, silhueta, face de apoio, luz, variações e colisão. Provar uma unidade e um grupo na margem antes de ampliar a família.

## Como passar de uma ideia para um lugar com agentes

O [método atual](MUNDO_METODO.md) já prevê autoria, fotos, crítica e aprovação. A mudança proposta é entregar **uma passagem inteira jogável**, com um responsável pelas emendas. O primeiro desenho vai da cortina da curandeira ao primeiro objeto que se pode examinar. A implantação das seis casas dependia do censo, aprovado em 2027-01-01.

1. **Direção.** Escrever a frase do lugar, o que deve aparecer primeiro, o que esconder, o que o jogador pode fazer e o que muda na volta. Marcar em planta e corte a vista protegida e os espaços que precisam ficar vazios. Definir um teste que faria abandonar a ideia.
2. **Composição.** Um autor cuida do conjunto. Usar os pincéis [arco e beiral](../worldgen/mesa/terreno/rochas.py), [câmara e salão](../worldgen/mesa/terreno/vaos.py), o [gerador de gigantes](../worldgen/mesa/terreno/gigantes.py) e o lote para testar a seção em poucas massas. Na primeira revisão, ocultar ornamento. Se a silhueta falhar, voltar ao corte.
3. **Integração.** Para cada encontro, declarar origem, destino, tipo de deslocamento e espaços que precisam ficar livres. Exemplo da lanterna abaixo. Verificar a composição final, inclusive vegetação e edições manuais. Usar o inspetor para localizar problemas e conferir casos duvidosos nos chunks e no jogo.
4. **Crítica cega.** Mostrar primeiro uma sequência sem nome, setas, texto de intenção ou versão identificada. Registrar o primeiro foco, caminho esperado, desvio que desperta curiosidade e ação inferida. Só depois confrontar com o pedido. Usar câmeras fixas e outras deslocadas alguns blocos para ambos os lados, de dia e à noite. Repetições de um modelo não equivalem a pessoas independentes.
5. **Revisão.** Mudar uma causa por vez. Guardar o antes, a previsão, as mesmas vistas depois e a decisão humana. Se o problema é leitura de longe, mexer em massa, fundo ou abertura. Deixar textura para o problema que só aparece de perto. Se duas rodadas de detalhe não mudarem a leitura, redesenhar a forma.

Exemplo de ficha de trabalho, sem introduzir formato novo na Mesa.

> **Cena** · Deixar a luz para quem não voltou.  
> **Percurso** · Trilha → patamar → canoa → trilha, a pé, sem nado obrigatório.  
> **Reservas** · Faixa seca contínua, 2 blocos de altura livre onde se anda, água livre ao lado da canoa, luz visível na volta.  
> **Falha** · Escada termina sem destino reconhecível, piso encoberto, barco sem espaço ou interação fora de alcance.  
> **Prova** · Perfil da margem, caminho de ida e volta na composição final, foto da aproximação e da água, amanhecer e noite.

## Números para decidir a próxima ação

| Pergunta | Evidência | Decisão |
|---|---|---|
| Funciona? | Destinos obrigatórios alcançáveis e com retorno no modo combinado / total. Ocupações indevidas das reservas. | Exigir 100% dos percursos obrigatórios e zero conflito confirmado. Marcar como pendente o que não foi testado. Uma ruína pode ter escada interrompida se essa for a intenção. |
| Há uma revelação? | A cada 4 blocos na rota, medir a fração do marco visível em relação à sua projeção sem obstáculos na mesma câmera. Guardar também sua área na tela. | Procurar a sequência pretendida, por exemplo fresta → abertura → passagem por baixo → reencontro. Visibilidade máxima o tempo todo destruiria a revelação. |
| A região se reconhece sem seu ícone? | Mostrar vistas secundárias sem texto e sem o salgueiro principal entre regiões comparáveis. Registrar acertos e confusões. Repetir sem cor. | Se só a cor funcionar, mudar o porte e a distribuição da flora e os perfis do relevo. Hoje falta um segundo distrito pronto para validar essa comparação. |
| A arquitetura pertence aqui? | Remover mentalmente a árvore ou a curva da margem. Quais caminhos, espaços públicos e trabalhos deixam de funcionar? | Se a vila puder ser transportada intacta, rever a implantação. Uma relação indispensável vale mais que várias coincidências decorativas. |
| Parece habitado? | Pedir um exemplo de trabalho, de causa e de mudança entre ida e volta. Registrar o indício apontado. | Se só aparecerem adjetivos, materializar uma consequência no cenário e testar de novo. |
| Merece ser destino? | Comparar às cegas com o Vau atual, em distância e luz equivalentes. Separar vontade de explorar, orientação e lembrança posterior. Permitir empate. | A direção decide. Aprovar um avanço em curiosidade sem perder orientação nem quebrar o trajeto. Guardar a justificativa curta e a imagem que decidiu. |

### Como descobrir se os números predizem o seu gosto

Começar pelo arquivo de comparações que já existe. Usar o arco aprovado e o paredão reprovado da [carta de estilo](MESA_RELEVO_ESTILO.md), o Vau de hoje e suas próximas revisões. Comparar trechos de mesma função e escala. Alternar a posição das imagens e colher a escolha antes de revelar os números. Registrar empates e motivos. Reaproveitar versões anteriores, sem fabricar três vilas concorrentes.

Para cada hipótese, prever qual versão vai ganhar em comparações novas. Calcular acertos / decisões sem empate e publicar também o tamanho da amostra e os empates. Separar por **lugar inteiro**, para uma foto da mesma árvore não aparecer no treino e na verificação. Se houver dados suficientes, ajustar um modelo simples de preferência por pares e comparar com a regra ingênua de sempre escolher a versão mais recente. Uma medida que só funciona no Vau fica local. A que falha em prever escolhas futuras perde o peso. Integridade e jogabilidade continuam independentes da preferência.

**Primeira prova recomendada.** Manter a mesma extensão do Vau, o mesmo número de achados e os blocos atuais. Resolver a chegada à água e o salto central. Comparar com essa base corrigida uma única intervenção de silhueta e percurso, o galho com raízes que enquadra a passagem. Perguntar a quem vê pela primeira vez “para onde você iria e o que acha que encontrará lá?”. Se a resposta continuar sendo apenas “uma árvore grande”, a hipótese ainda não venceu.
