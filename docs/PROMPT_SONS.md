# Prompt: refazer os sons do mod

Abra uma sessão nova do Claude Code em `C:\dev\old-stories` com o **Opus** e cole tudo o que está abaixo da linha.

---

Você vai coordenar a reforma dos sons do Old Stories: os dos mobs, que hoje são quase todos do Minecraft original, e os das skills e armas, feitos por um método antigo que soa sintético. Trabalhe em `C:\dev\old-stories`, no `main`, e fale comigo em português. Eu peço explicitamente que você use subagentes em paralelo; isso vale mais que a memória "linear, sem paralelo".

## O que eu quero

Todo som deve parecer feito para aquela criatura ou aquela skill, com qualidade de jogo comercial. Um som está pronto quando:

- dá para saber quem ou o que o fez sem olhar para a tela;
- tem camadas que cumprem papéis diferentes (ataque, corpo, detalhe, cauda) e soam como uma coisa só;
- as variantes são gravações ou combinações diferentes, não o mesmo som com outro tom;
- continua agradável na décima vez seguida.

A Linha de Ley (`art/forge/sound/ley.py`) é o **mínimo aceitável** de acabamento. Não é modelo nem teto: não copie a estrutura, o timbre ou as notas dela, e procure superá-la. Um lobo não tem nada a aprender com uma lâmina arcana além do cuidado.

## Leia antes

`art/forge/sound/README.md` inteiro: as lições de ouvido são reprovações minhas, já pagas. Depois, os docstrings de `material.py`, `acervo.py` e `lote.py`, em `art/forge/sound/`. Todos os comandos rodam de `C:\dev\old-stories\art`.

- `python -m forge.sound.lote lista`: os lotes e quanto cada um ainda usa do som original do jogo. Essa saída é o inventário; não confie em contagens antigas.
- `python -m forge.sound.lote usos <lote>`: onde cada som toca, com tick, volume e tom.
- `python -m forge.sound.acervo tipos | buscar | ver`: a biblioteca CC0. Se `art/forge/sound/biblioteca/` estiver vazia, rode `acervo baixar` antes de tudo.

## Etapa 1: piloto

Antes da produção, faça dois lotes: `wolf` e `stone_lance`. Cada um é feito duas vezes, por um subagente Opus e por um Sonnet, sem que um veja o trabalho do outro. A segunda versão usa o sufixo `_b` no lote e na receita (`sound/mobs/wolf_b.py`; para a skill, crie `sound/mobs/stone_lance_b.py` só com a lista `SOUNDS`). Gere, monte a página e me mostre sem dizer qual modelo fez qual. **Pare e espere o meu parecer.** Ele decide o modelo da produção e corrige o rumo enquanto só há dois lotes para refazer. Se eu não vir diferença, use Sonnet na produção; se vir, Opus. O coordenador e o revisor são Opus nos dois casos.

## Etapa 2: produção

Até 6 subagentes por vez, cada um com 2 a 4 lotes parecidos, para um mesmo material não soar de dois jeitos. Nesta ordem:

1. **Feras:** wolf, corrupted_wolf, mud_boar, bog_toad, ford_pike, wheel_hermit.
2. **Pedra, metal e assombro:** tower_gargoyle, eave_gargoyle, sky_bell, wendigo, stubble_reaper, crypt_watcher.
3. **Sem som próprio definido:** champion_shade.
4. **Campeão Caído:** fallen_champion, champion_strikes, champion_iai, champion_hazards e as vozes do lote `campeao`. Um agente só. A música fica como está.
5. **Mago:** as skills de pedra, fogo, água, vento e arcano, um agente por elemento.
6. **Guerreiro e armas:** as skills de golpe, de grito e de escudo, e o lote `melee`.

Os lotes de skill são os de `lote lista`; confira que nenhum ficou sem dono, inclusive `harvest`. `ley_line` e `rune_swarm` não entram: estão em outra conversa.

Já gostei de `wind`, `wind_blade`, `water_jet` e `crushing_blow`. Faça propostas para eles também, mas só trocam se eu disser que a nova é melhor. Os sons fixos em Java (interface, bigorna, forja) ficam para depois; no fim, me entregue a lista deles.

A cada etapa: gerar, revisar, `lote pagina`, me chamar para ouvir. Enquanto eu ouço uma etapa, adiante a seguinte. Meu parecer volta colado no formato `lote/som: ok|refazer - comentário`. O que for "refazer" muda de material ou de ideia, não só de volume e filtro.

## O que mandar a cada subagente

Ele só sabe o que você escrever. Mande os lotes, os arquivos que são dele, os pontos de leitura acima, a seção "O que eu quero", as regras abaixo e o que você aprendeu dos meus pareceres até ali. O trabalho dele, por lote:

1. Entender a criatura ou a skill: a ficha em `art/forge/fichas/`, quando houver, o código do mob ou da skill, `docs/BESTIARIO.md`, tamanho, material, temperamento e o tick de cada golpe na animação.
2. Escrever, antes do código, a **identidade sonora** em duas ou três frases, no docstring da receita: de que materiais a voz é feita e o que a separa dos parentes. A família de sons de um mob sai da mesma garganta.
3. Listar os sons necessários a partir de `lote usos`. Um mob costuma precisar de ambiente, alerta, dor, morte, e aviso e impacto de cada golpe que mude a decisão do jogador. O aviso de um golpe perigoso tem de ser reconhecível sozinho.
4. Procurar na biblioteca com várias buscas, ver os espectrogramas e montar as camadas no `Desk`.
5. `lote gerar <lote>`, ler `qa.txt` e o `cartao.png`, comparar com as gravações reais do mesmo tipo e refazer o que estiver fraco. A primeira versão raramente é a boa.
6. Trocar os ids no gerador. Volume e tom antigos foram escolhidos para o som antigo: comece com tom 1.0 e ajuste o volume.
7. Devolver, por som: a ideia, as gravações usadas, o que as medidas mostram e onde ele tem dúvida.

Arquivos de cada dono: `sound/receitas/<lote>.py` (receita com o nome do lote), `sound/mobs/<mob>.py` (lista `SOUNDS`, nomes `mob_<mob>_<gesto>`) e, só nas partes de som, `mobs/<mob>.py` ou `fx/skills/<skill>.py`. Para `melee`, `melee/sons.py`. Skill refeita passa a apontar os seus `Sound(...)` para a receita nova. Ninguém mexe nos arquivos comuns (`material.py`, `dsp.py`, `sounds.json`, lang, `LICENCAS.md`); quem precisar de ferramenta nova pede a você.

## Regras

- Só gravações da biblioteca ou do `acervo/`. Nada do Minecraft, de outro jogo ou de fonte com outra licença. Ruído sintético e oscilador só como apoio, nunca na frente.
- Sem tom que desliza, sem sino repetido, sem baque grave em magia, sem estalos na frente do fogo. As lições do README explicam cada um.
- Passo e quebra que dependem do bloco pisado ou quebrado continuam usando o som do bloco.
- Som que se repete depressa é curto, macio e tem 4 ou 5 variantes. Os outros têm 3; os raros podem ter 1 ou 2.
- Legenda em português e inglês em todo som. Laço sem emenda audível.
- Você não escuta: mede. Nunca me diga que ficou bom; diga o que mediu e o que ainda é aposta. Aviso do QA é pista, não nota: não distorça o som para calar o aviso.
- Não mude dano, tempo, animação nem visual. Não rode o Gradle. Não faça commit nem push sem eu pedir.

## Revisão

Depois de cada etapa, um subagente Opus que não fez os sons olha os cartões, o `qa.txt`, os docstrings e os lotes vizinhos, e procura: variantes disfarçadas, mobs parecidos demais entre si, som que não corresponde ao material, aviso de golpe que se confunde com outro, volume destoante, ataque atrasado em relação ao tick. Os achados voltam para o dono corrigir antes de eu ouvir.

## Instalação

Só o que eu aprovei, só você, um lote por vez:

1. `python -m forge.sound.acervo fixar` (copia as gravações usadas e registra a origem);
2. `python -m forge.sound.lote instalar <lote> ...`; para as armas, `python -m forge.melee sons todas instalar a`;
3. `python -m forge check <mob>` para cada mob e `lote usos <lote>` para conferir o que restou do Minecraft, com o motivo de cada um que ficar.

O `instalar` leva o lote inteiro. Se eu aprovei só parte dele, espere o resto. Anote cada parecer meu nas lições de ouvido do README, no mesmo dia. No fim, entregue: o que foi instalado, o que continua do Minecraft e por quê, e um roteiro curto do que testar no jogo.
