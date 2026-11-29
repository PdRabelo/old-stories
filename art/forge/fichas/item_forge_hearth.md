# Ficha: Braseiro de forja (`forge_hearth`)

> Status: ajuste para a oficina (spec `docs/OFICIOS_FERRARIA.md`, seção 3.1): ficha e forma
> ("Cratera") aprovadas em 2026-11-28; animado e instalado no mesmo dia; Java sem compilar, falta testar no jogo. A versão anterior ("Leito de forja", com a barra) foi aprovada e instalada em 2026-11-28, sem teste no
> jogo; saiu do mod (cópia em `art/forge/out/block/_installed_before_v3/forge_hearth_barra/`, e no git).

## Conceito
- **Uma frase:** o leito de carvão da forja, um cocho baixo de tijolo refratário e aro de ferro, com uma cratera no
  fogo onde a peça ou o cadinho pousa.
- **O que é e para que serve:** o núcleo da oficina. O jogador lê nele o calor e o carvão sem abrir menu.
- **De quem é e de onde vem:** o ferreiro da vila, Reino central; usado todo dia.
- **Investimento (em palavras):** cuidado: tijolo queimado, ferro cravado, fuligem; nada de ornamento.
- **Referências:** a versão instalada (cocho, aro e brasa continuam); `construcoes/ferraria.py` (o lugar).

## Como é visto no jogo
- **Trabalhando:** a 1–3 blocos, de cima. O jogador precisa saber o estado do fogo e ver a peça no ninho.
- **Da porta e do terreiro:** a 4–12 blocos, de dia à sombra da coifa e de noite. Apagado, aceso e muito quente têm
  que ser diferentes sem chegar perto.

## Forma
- **Tipo da forja:** `connected` (single, left, middle, right), sem sentar, agora com estados.
- **Silhueta escolhida:** "Cratera": o carvão sobe numa coroa irregular em volta de um ninho no miolo.
- **Ponto focal:** o fundo do ninho, o ponto mais claro. Quando houver peça, ela ocupa esse lugar.
- **Onde vai o detalhe:** a coroa de carvão (três níveis); as labaredas; o aro com rebites.
- **Sai:** a barra de ferro pintada.

### Um fogo só (fileira)
- A fileira emendada é **um braseiro**: um calor, um carvão, um dono. Todos os blocos mudam de estado juntos.
- **O ninho fica num bloco só:** `single` ou `left` (o núcleo). `left` é a ponta -X da autoria: para quem olha a
  frente do braseiro, é o bloco da **direita**. `middle` e `right` são leito com carvão, sem
  cratera.

### Estados
Calor (`heat`):

| Estado | Brasa | Labaredas | Luz | Partículas |
|---|---|---|---|---|
| apagado | carvão preto, cinza, nenhum brilho | não | 0 | nenhuma |
| brasa | vermelho escuro só nas frestas, pulso lento | não | 7 | fumaça rara |
| vivo | laranja e amarelo, o ninho aceso | línguas baixas na coroa | 12 | fumaça e faísca |
| branco | amarelo-claro com o ninho quase branco | línguas mais altas e claras | 15 | faíscas frequentes |

Carvão (`coal`):

| Nível | O que se vê |
|---|---|
| vazio | fundo raso de cinza e restos, sem coroa; só `apagado` ou `brasa` (o calor que sobrou) |
| pouco | coroa baixa e falhada, aparecendo o leito |
| cheio | coroa alta e fechada, passando do aro |

São 10 combinações que valem (vazio × 2, pouco × 4, cheio × 4).

- **Labaredas:** curtas, em planos recortados, nascendo na coroa e no fundo; **não cruzam o ninho** nem tampam a
  peça vista da frente e de cima. Só a pintura anima (o motor não anima geometria).
- **Lugar da peça (O4):** ninho em x -3,5..3,5 e z -2,5..2,5 (px da autoria, frente = -Z), com calços de carvão nas
  quatro quinas; topo em y = 8 com carvão e y = 7 sem (o aro vai até y = 8,5).
- **Arranjos:** 2 por parte, sorteados por posição (hoje são 3; baixa de 120 para 80 modelos).
- **Tamanho e orçamento:** k=2; até 60 elementos por modelo, se couber.

## Cor e material
- **Materiais:** os de hoje: tijolo refratário escurecido, ferro batido (`IRON`), carvão.
- **Rampa da brasa:** preto-quente → vermelho escuro → laranja → amarelo → quase branco (só no estado `branco`).
  O `vivo` fica um degrau abaixo, para o `branco` ter para onde subir.
- **Animação:** `brasa` pulsa devagar (4 quadros, 4 s, interpolado). `vivo` e `branco` têm 8 quadros sem
  interpolar (1,2 s e 0,8 s), com a brasa respirando menos. `apagado` não anima. Tijolo e ferro iguais em todos os quadros e estados.
- **Evitar:** cara de fogueira ou de fornalha vanilla, lenha, chama alta, brasa chapada.

## Motor (lacunas que esta peça abre)
- Peça `connected` com **propriedades de estado** (`heat`, `coal`): forja, QA, cartão e install. Genérico.
- **Luz e partículas por estado**, no `oldstories_blocks.json`.
- Java: bloco do braseiro com as duas propriedades. **Fica sem compilar** até o teste.
- Mesa: o olho precisa desenhar o estado padrão.
- **O4 (2026-11-29):** block entity na cabeça da fileira, calor e carvão de verdade, a fileira mudando junto, a
  peça e o cadinho desenhados no ninho (luz cheia quando quente). Da O5: o brilho por cor da temperatura e o som.

## Regras de jogo
- Nesta etapa é decorativo, e o estado só muda por `/setblock`.
- **Estado padrão** (colocado à mão ou pela mesa): `heat=vivo`, `coal=cheio`, para a ferraria continuar acesa.
  Desde a O4 o núcleo manda no estado, mas só depois do primeiro uso: até lá o braseiro fica como foi posto.

## Lang
- pt-br: Braseiro de forja · en: Forge hearth

## Teste no jogo
`/give @s oldstories:forge_hearth`; as 10 combinações por `/setblock` com `heat` e `coal` (os nomes exatos dos
valores saem no relatório); fileira de 1, 2, 3 e 4 nos 4 sentidos; ninho só na ponta esquerda; luz por estado;
pulso e labaredas sem salto; partículas por estado; contorno e colisão; a 1–3, 6 e 12 blocos, de dia e de noite.
