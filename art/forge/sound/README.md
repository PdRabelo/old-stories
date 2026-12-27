# Forja de som: síntese em código

Seção 8 da [`docs/FORJA_EFEITOS_V2.md`](../../../docs/FORJA_EFEITOS_V2.md). Só numpy (e `soundfile` + `ffmpeg`
com libvorbis para os arquivos). O agente não escuta: mede. **Quem julga se soa bem é o usuário**, ouvindo.

```
python -m forge.sound list                     # receitas, gestos, parâmetros
python -m forge.sound audition mud wind        # art/forge/out/sound/<receita>/: OGGs, <receita>_ouvir.mp4, cartão, qa.txt
python -m forge.sound audition mud --seed 3    # outras sementes
```

Os sons de uma skill saem pela forja de efeitos: `sounds()` no módulo `art/forge/fx/skills/<id>.py` devolve
`[Sound(...)]`, e `python -m forge.fx.v2 build|install <id>` gera, confere e instala (OGG em
`assets/oldstories/sounds/fx/`, `sounds.json`, legendas em `lang/`). A camada `sound` toca pelo id
`oldstories:fx.<nome>`; o Java não registra nada.

```python
from forge.sound import Sound
def sounds():
    return [Sound("mud_emerge", "mud", kind="emerge", variants=4, subtitle=("Lama brota", "Mud bubbles up")),
            Sound("mud_loop", "mud", kind="loop", variants=2, subtitle=("Lama borbulha", "Mud bubbles"))]
```

## Peças

- `dsp.py`: contexto (`Ctx`: tempo, sorteio, laço), ruídos (branco, rosa, marrom, azul), moduladores
  (`wander`, `lfo`), eventos (`events`, `scatter`, `per_event`), osciladores (seno, serra e quadrada sem
  serrilhado, FM), envelopes, filtros RBJ (estáticos numa FFT só; variando no tempo por STFT de 512 amostras),
  saturação, compressor, limitador, reverb por convolução (sala, caverna, ar livre), granular, LUFS.
- `recipes.py`: receitas por material (`mud`, `wind`, `electric_arc`, `electric_hum`, `thunder_crack`,
  `thunder_roll`, `fire_roar`, `fire_crackle`, `debris`, `impact_heavy`, `whoosh`, `magic_shimmer`,
  `water_splash`, `water`), cada uma com gestos (`kind`: um estouro, um laço, um passo) e parâmetros.
- `fireball.py`: receita `fireball` (`charge`, `shot`, `blast`): fogo de magia, sem tom que desliza e sem estalos.
- `bank.py`: `Sound`, acabamento (volume da categoria, limitador a −1 dBFS, corte de silêncio), QA, OGG,
  `sounds.json`, cartão (forma de onda + espectrograma por variante).
- `mix.py`: trilha da prévia de um efeito (nossos sons e os do vanilla, lidos do cache do Gradle só para
  ouvir) e o vídeo com som.

## Laços

`Ctx(loop=True)` faz tudo periódico com o período do som: ruído gerado no espectro, LFO com ciclos inteiros,
fase de oscilador fechando o ciclo, eventos repetidos a ±L **com o mesmo sorteio** (`scatter`/`per_event`: a
bolha da folga é a mesma bolha do período). O som é processado com 3 s de folga de cada lado e o meio é
recortado, então a emenda sai perfeita sem cruzamento. Em receita nova, **sorteio por evento sempre por
`scatter` ou `per_event`**, nunca `ctx.rng` dentro do laço de eventos (o QA acusa a emenda). Laços vão com
`stream: false` (o jogo repete o buffer sem intervalo).

## QA (8.3)

Erro: pico acima de −1 dBFS; emenda do laço maior que qualquer passo do próprio som. Avisos: volume fora da
faixa da categoria, nível contínuo, mais de 8% da energia acima de 12 kHz (chiado), mais de 30 ms de silêncio
no começo (som atrasado em relação ao visual), fim sem chegar ao silêncio, salto de volume na volta do laço,
falta de legenda.

| Categoria | Mede | Alvo | Faixa |
|---|---|---|---|
| `impact` | máximo momentâneo (400 ms) | −11 LUFS | −15 a −7 |
| `sustain` | integrado | −20 LUFS | −25 a −16 |
| `ambient` | integrado | −26 LUFS | −32 a −21 |

Impacto usa o momentâneo porque num golpe de meio segundo o integrado mede quase só a cauda.

## Estilos

Uma receita pode ter `styles` (estilo -> parâmetros). A prova de ouvido gera um vídeo por estilo
(`<receita>_<estilo>_ouvir.mp4`), para o usuário escolher ouvindo em vez de descrever. O estilo escolhido vira o
padrão da receita; `anterior` guarda a versão reprovada para comparar.

## Lições de ouvido

- **Água sob pressão** (`water`, 2026-11-27, Jato d'Água): disparo, laço e respingo aprovados junto com a prévia da
  skill, ainda sem veredito de ouvido no jogo. Gota = bolha que ressoa com o tom subindo rápido (o "plim" aqui é
  certo); corpo de ruído, não seno.

- **Vento** (2026-11-26: "perfeito, excelente"): o uivo vem de ressonâncias estreitas que derivam devagar, não
  de um filtro só varrendo. Referência de acerto para as outras receitas.
- **Lama** (prova de conceito: "aguado e bolhudo"; 1ª versão: "melhorou, dá para trabalhar mais"): viscosa.
  Bolhas raras, lentas, graves (55 a 130 Hz) que incham antes de estourar; o corpo é sucção e o estalo do vácuo
  soltando. Nada de tom subindo rápido e agudo (isso é água). A 1ª versão usava seno nas bolhas e formantes
  estreitas na sucção (soa sintético e meio "voz"); os estilos `grosso` e `pesado` trocam por ruído passando
  em ressonância grave e somam estalinhos viscosos.
- **Arco elétrico** (1ª versão: "estralado, irritante, parece mosca, muito artificial"): o zumbido tonal
  (serra em 110 Hz realçada em 1,7 kHz) é a mosca, e estalos realçados em 3,5 kHz cansam. Elétrico incomoda por
  natureza; para não irritar: sem tom periódico no médio, agudos contidos (até ~8 kHz, realce leve), silêncio
  entre as rajadas, descarga com corpo no médio e no grave em vez de só clique. Estilos `estalo` e `chiado`.
- **Armas** (`weapon`, 2026-12-22: "muito ruim, tudo blunt e genérico"): mudar tom e peso do mesmo ruído não faz arma
  diferente. Antes de escrever, medir gravações do material: num golpe real o ataque fica 20 a 25 dB acima do corpo, o
  subgrave é pouco e 20 a 50% da energia passa de 2 kHz. O alvo de −11 LUFS esmaga o ataque no limitador: som
  percussivo usa `gain_db` negativo e compensa no volume da camada. A segunda receita (`arms`): "melhorou muito".
- **Espada de desenho animado** (`arms`, 2026-12-22: "meio looney tunes"): tom que desliza (o sopro subindo e descendo, o
  rasgo caindo, o baque com queda de tom), aço em senos puros e gravação acelerada. Correção em prova: o movimento vem do
  volume e do grão, com o tom parado; metal é ruído em ressonância; gravação do jogo nunca acima do tom original.
- **Passos** (2026-12-22: "não parecem com passos"): baque grave com fivela não lê como passo. Não sintetizar: usar o passo
  do bloco pisado, como o jogo (`surface="step"`), mais alto e um pouco mais grave, no tick em que o pé da animação toca.
- **Fogo** (`fire_crackle`, 2026-12-22: "ovo no óleo", "som de estalado"): estalos curtos e agudos por cima do fogo leem como
  fritura. Fogo de magia e corpo em chamas usam o rugido grave (`fire_roar`). O `fire_crackle` ficou sem uso.
- **Lâmina de ar** (`wind`, gestos `slice`/`cut`, 2026-12-22: "péssimo"; apagados): ruído inchando não é golpe. O pico vinha
  em 150 ms e levava 290 ms para apagar, com 12 dB de crista. Gravações de golpe de ar: pico em 40 a 80 ms, queda em 50 a
  70 ms, ~20 dB. Medir **ataque, queda e crista** antes de mostrar; o centro do espectro sozinho não acusa nada. A
  segunda (estalo, baque, queda em 130 ms) soou "chicote ou tapa", e o tridente do jogo por baixo, "metálico" (52% acima de
  2 kHz). Vento **enche e fica passando** (queda de 250 a 500 ms) e não tem transiente. A terceira (`airblade`) foi aprovada.
- **Golpe Esmagador** (`crushing`, 2026-12-24; a primeira, `cleave`, foi achada "meio paia" no jogo; a segunda aprovada e instalada em 2026-12-24; falta o
  teste no jogo): o golpe pesado já bate no teto do pico, então "maior" vem de **duração** (150 a 400 ms de material quebrando) e de médio,
  não de volume nem de grave. Comparar somando as camadas **sem normalizar**: o `mix.track` abaixa a trilha que estoura e esconde a
  diferença. Dois terços da energia abaixo de 150 Hz = abafado.
- **Corte de magia** (`ley`, `swarm`): 1ª, pano com baque, "som de porrada". 2ª, ruído filtrado agudo: a linha "melhorou muito, mas estourado, baixa
  qualidade"; o enxame "nota zero". 3ª (2026-12-25), **gravações em camadas**: Linha de Ley "ótimo"
  (o mínimo que um som novo tem de alcançar, não um modelo nem um teto), leque e setas do enxame "bom". O acerto da seta "ruim": sino de mão com um clique na frente, repetido oito vezes,
  vira campainha. Segunda leva sem sino: `corte` foi a melhor das três, ainda abaixo da linha. O que faltava era **camada**: um fio
  só, uma nota só e cauda cortada em 0,7 s. Terceira leva (`talho`, `runa`): dois fios, ar em duas alturas, duas notas; aguarda o ouvido.
- **Lobo e Lança de Pedra** (piloto da reforma, 2026-12-25): duas versões de cada, feitas por agentes diferentes; **todas aprovadas**, sem preferência.
  Instaladas: o lobo em que cada aviso tem um desenho próprio (rosnado que incha, uivo com resposta, arranque curto, latido e fio) e a lança que separa
  acertar alguém (`body`) de acertar o bloco (`hit`). O que as quatro tinham em comum: gravação do próprio bicho ou material, papéis separados, ataque
  no tick, e hierarquia de volume dentro do conjunto. Falta o teste no jogo.

- **A sombra do Campeão** (parecer do jogo, 2026-12-25; a 2ª versão aguarda o ouvido): o grito soava "um tijolo quebrando" e a mordida "não é de
  mordida". As medidas estavam boas; o **material** é que era outro (vento e vidro no grito, estalo de pedra na mordida). Som de coisa viva parte de
  coisa viva: grito de gente, mordida inteira gravada. Camada de estalo ou de pedra por cima, mesmo baixa, toma o som para ela. E os seis golpes
  avisavam com o mesmo sussurro: aviso igual em golpe diferente não avisa nada.

## O ouvido emprestado: `juiz.py` (2026-12-25)

```
python -m forge.sound.juiz baixar                                   # uma vez por máquina: o modelo (90 MB, em biblioteca/, fora do git)
python -m forge.sound.juiz fx/shade_burst_1 grito_0125 meu.ogg      # som instalado, gravação da biblioteca ou arquivo
```

Um classificador treinado com sons rotulados por gente diz com o que o som se parece. Teria acusado o grito: a versão reprovada saía como estouro e tiro; a
nova, como grito em primeiro lugar. Use em **todo som que tem de ser reconhecido** (voz, bicho, mordida, passo, porta) antes de mostrar, e para achar
gravações: os rótulos da biblioteca erram. É pista, não nota: vale a ordem dos nomes, não o número, e ele não sabe o que é bonito.

## Produção: gravação primeiro (2026-12-25)

O usuário: "nenhum som sai bom de primeira". A causa era o método, ruído filtrado como matéria-prima. Som novo parte de `material.py`:

1. **Escolha gravações da biblioteca** (seção abaixo). Só CC0; nunca som do Minecraft nem de outro jogo.
2. **Dê um papel a cada camada**, 3 a 8 delas: ataque, corpo, ar, canto, cauda. Cada uma com a sua faixa no `Desk.put(..., band=)`.
3. **Meça a gravação de referência antes.** Golpe de ar: corpo em 200 a 600 Hz. Lâmina: 6 a 12 kHz. O miolo de 2 a 6 kHz cheio soa áspero e "estourado"
   mesmo sem estourar; fique perto de 35% ou menos.
4. **Som que se repete depressa** (8 setas em 1 s): curto, macio, e com variantes de verdade (outra nota, outra gravação), não outra semente do mesmo ruído.
5. **Tom:** afaste a gravação no máximo um tom e meio, ou soa a brinquedo. `imprint` (convolução) funde dois materiais num só.

O limitador antigo terminava cortando a onda (`np.clip`): distorção. O novo usa pico entre amostras e ganho suave (0,005% num seno 6 dB acima). `soft` agora
satura com 4x de amostras. Vale para todos os sons **gerados daqui em diante**; os já instalados não mudaram.

## Biblioteca de gravações

Milhares de gravações CC0 medidas e com busca, em mais de cem categorias. O índice (`biblioteca.json`) vai para o git; os áudios (`biblioteca/`), não:
em máquina nova, `python -m forge.sound.acervo baixar`. O que as receitas usam é copiado para `acervo/`, com a origem, por `fixar`.

```
python -m forge.sound.acervo tipos                             # categorias e quantidades
python -m forge.sound.acervo buscar rosnado --grave --de 0.6   # também: --medio --agudo --seco --macio --limpo --ate S --golpes N --ordem centro|dur|ataque|fundo --n 40
python -m forge.sound.acervo ver rosnado_0004 fera_0031        # onda e espectrograma lado a lado (PNG para ler)
python -m forge.sound.acervo ouvir rosnado_0004                # página para o usuário
python -m forge.sound.acervo fixar                             # copia para o git o que as receitas citam (um processo só)
```

Os rótulos vêm de quem gravou e erram: confira no `ver` se o arquivo é o que diz ser, tem ataque limpo e pouco fundo.

## Mesa: camadas por tipo de som

Ponto de partida, não receita. O que dá vida é a escolha da gravação e a relação entre as camadas.

| Som | Camadas | Ferramentas |
|---|---|---|
| Voz de bicho | garganta (2 bichos de tamanhos diferentes), peito (o mesmo, mais grave), ar da respiração, boca (saliva, dente) | `shift`, `split`, `mimic`, `crunch`, `tremble` |
| Criatura de pedra ou metal | arrasto do material com o movimento de um rosnado, estalos, grão que cai | `mimic`, `hits`, `imprint` |
| Mordida, garra | ar curto, fecho seco, carne ou pano, respingo | `hits`, `punch` |
| Impacto pesado | ataque do material, corpo no médio, peso curto, 150 a 400 ms de destroço | `hits`, `punch`, `split` |
| Lâmina, projétil | ar com ataque de 10 a 40 ms, fio acima de 5 kHz, cauda | `by`, `decay` |
| Fogo | rugido, sopro no nascimento, brasa longe; sem estalos na frente | `mimic`, `bed`, `shape` |
| Água, lama | massa, gotas ou bolhas soltas, sala | `hits`, `bed` |
| Vento, ambiente | duas camadas largas que mudam devagar, detalhe raro | `bed`, `loop_of` |
| Magia | dois materiais fundidos, nota aberta, ar, cauda | `imprint`, `note`, `reverse`, `hall` |

`pick(ctx, nomes)` troca a gravação a cada variante. `hits(nome)` separa os golpes de um arquivo. As receitas novas ficam em `receitas/<lote>.py` e carregam
sozinhas; os sons de um mob, em `mobs/<mob>.py`.

## Trilha com instrumentos gravados (`trilha/`)

A música do Campeão Caído. Uma nota da partitura vira uma gravação afinada (poucos semitons), num lugar do palco, no mesmo salão de pedra.

| Arquivo | O que tem |
|---|---|
| `partitura.py` | a música: uma função por peça (acordes, linhas, seções, volume de cada seção) |
| `escrita.py` | a notação (`"A5:1 G5:1 | F5:2"`), acordes e condução das vozes |
| `instrumentos.py`, `afinar.py`, `orquestra.py` | que gravação toca cada nota, a afinação medida e o que baixar |
| `mistura.py` | palco, salão, mesa (`MESA`, `MESA_TENSAO`) e volume final |
| `medir.py`, `combate.py` | as medidas; a trilha contra os sons dos golpes; a luta simulada |
| `obra.py`, `pagina.py` | arquivos do jogo, bloco `music` do JSON (`ficha()`) e a página de ouvir |

```
python -m forge.sound.trilha fazer fase2     # toca e mistura (só refaz o instrumento que mudou)
python -m forge.sound.trilha medir           # com afinação, choques de harmonia e clareza de cada linha
python -m forge.sound.trilha avisos          # quanto cada som de golpe passa da música
python -m forge.sound.trilha pagina          # out/sound/trilha_campeao/index.html
python -m forge.sound.trilha instalar        # OGG, sounds.json e legendas; depois `acervo fixar` e a build do mob
```

- **Laço:** tudo é tocado em círculo (a cauda do fim cai no começo), então o arquivo não tem emenda para esconder.
- **Duração em tiques inteiros:** cada peça fecha num número exato de tiques; as vinhetas têm o tamanho da troca de fase no JSON.
- **As faixas prontas** ficam em `out/trilha/faixas/` (perto de 3 GB): pode apagar, `fazer` toca tudo de novo.
- **Outro chefe:** uma partitura nova em `PECAS` e em `ARQUIVOS`; no JSON só `tracks` é obrigatório.

## Golpe com impacto (lições do Iai, 2026-12-27)

- **Impacto é diferença, não volume.** Com o limitador do jogo, nada fica mais alto que o teto. Baixe o que vem antes e deixe ~80 ms de silêncio de verdade.
- **Grave junto do golpe:** um 808 cuja nota demora a cair só pesa 0,2 s depois. Queda de ~20 ms, e o resto da mesa sai de baixo de 130 Hz para dar lugar.
- **Caixa pequena não toca 55 Hz:** quem dá o peso nela são os harmônicos (110 a 220 Hz).
- **Trovão é uma gravação inteira de trovão.** Empilhar explosões e estalos faz o juiz (e o usuário) ouvir "só um estrondo".
- **Pedra batendo e caco de vidro soam a bloco quebrando** (`pedra_*`, `racha_*`, `estilhaco_*` na frente). Chão que se abre é atrito devagar, ronco e arrasto.
- **Aço fino também:** lâmina de 5 a 12 kHz lê como Breaking. Tocada a 0,7 da velocidade, a espada fica grande.
- **Vento que passa não tem ataque.** Enche em 0,1 a 0,2 s; com ataque vira porta batendo.
- **Confira o substituto pronto antes de instalar:** `forge.sound.juiz` achou gemido que lia como pigarro, meia-lua como espirro e rangido como pum.
- **Quem instala por cima apaga o aprovado:** a trilha trocou as notas do Iai sem ninguém notar. Um som tem um dono só no código.

## Refazer em massa

`python -m forge.sound.lote lista | usos <lote> | gerar <lote> | pagina | instalar <lote>`. `gerar` pode rodar em paralelo; `instalar` e `acervo fixar`, um
processo por vez. A instrução completa para um agente coordenar o trabalho está em [`docs/PROMPT_SONS.md`](../../../docs/PROMPT_SONS.md).

`lote conjunto <lote>` (depois de `gerar`) monta a luta em sequência, com os sons de hoje e os novos no mesmo volume, a partir da `SEQUENCIA` da receita; a
página mostra os dois. Mob: o `instalar` troca só som no JSON, inclusive nos golpes dentro de `model`.
