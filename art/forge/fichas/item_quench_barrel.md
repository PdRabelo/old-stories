# Ficha: Barril de têmpera (`quench_barrel`)

> Status: ficha e forma aprovadas em 2026-11-28; instalado no mesmo dia, Java sem compilar, aguarda o teste no jogo.
> Etapa O3 de `docs/OFICIOS_FERRARIA.md`. Aviso do QA aceito: a salmoura tem 61 elementos (os torrões de sal).
> **Peça incompleta de propósito:** vapor, efeitos, som e uso ficam para a O4 e a O5. Quem fizer essas etapas
> **tem que voltar nesta peça**: ver "Voltar nesta peça".

## Conceito
- **Uma frase:** uma barrica alta e estreita, funda o bastante para uma lâmina entrar em pé, com colar de ferro na
  boca e um gancho onde a tenaz descansa.
- **O que é e para que serve:** onde o ferreiro tempera a peça. Um bloco com quatro meios: vazio, água, óleo e
  salmoura. O jogador lê o meio sem abrir menu.
- **De quem é e de onde vem:** o ferreiro da vila, Reino central. Usada todo dia, ao lado do braseiro e da bigorna.
- **Investimento (em palavras):** de ofício: carvalho encharcado e escurecido, ferro batido, desgaste de uso. Sem
  latão e sem enfeite.
- **Referências:** `barrel` (aduelas, aros finos; aqui a silhueta precisa ser outra), `forge_hearth` (mesmo ferro e
  mesma fuligem), `wooden_railing` e `wall_lantern` (piso de qualidade). O papel `tempera` do kit de obra já aponta
  para este id (hoje cai no caldeirão com água).

## Como é visto no jogo
- **Trabalhando:** a 1 a 3 blocos, de cima. A boca e o líquido são o que o jogador olha enquanto mergulha a peça.
- **Da porta e do terreiro:** a 4 a 12 blocos, de dia e de noite. De longe vale a silhueta; o meio se adivinha
  pela marca que ele deixa na borda de fora.

## Forma
- **Tipo da forja:** `shape`, face `floor`, agora com estados.
- **Silhueta escolhida:** "Barrica de lâmina": alta, estreita, quase reta, mais alta que larga, sem a barriga do
  `barrel`; colar de ferro saliente na boca e o gancho de um lado só, que quebra a simetria.
- **Ponto focal:** a boca: a superfície do líquido dentro do colar escuro.
- **Onde vai o detalhe:** (1) a boca (colar com rebites, líquido recuado); (2) o gancho; (3) o corpo (aduelas em
  dois tons, escurecidas de molhado na base, respingos e carepa perto da boca).
- **Boca:** livre, nada dentro. Na O5 a peça do jogador entra por ali. Superfície do líquido cerca de 2 px abaixo
  da borda.
- **Tamanho e orçamento:** k=2; cerca de 15 px de altura (contando o colar) por 10 a 11 px de largura; o gancho
  fica dentro do bloco. Até 60 elementos por estado, se couber.
- **Colisão e contorno:** uma caixa só (`outline="bounds"`). Sem sentar, sem luz.
- **Só no chão.** Gira com `facing` (o gancho muda de lado com o giro).

## Estados (`medium`)
| Estado | Na boca (de perto) | Marca por fora (a distância) |
|---|---|---|
| `empty` | fundo visível, madeira úmida e escura, anel de resíduo | nenhuma |
| `water` | azul-acinzentado fundo, com reflexo claro | madeira escurecida e molhada abaixo do colar |
| `oil` | âmbar quase preto, espesso, com um brilho quente | escorridos escuros e lustrosos descendo da borda |
| `brine` | verde-cinza leitoso e turvo | crosta de sal branca no colar e escorrida pela frente |

- Os quatro têm a mesma geometria, a não ser a superfície do líquido (e o sal em relevo, se pedir caixa).
- **Estado padrão** (na mão, no cartão, na mesa e na obra): `water`.

## Cor e material
- **Materiais:** madeira (aduelas), ferro batido (`IRON`: colar, aros, gancho), líquidos pintados.
- **Rampas:** carvalho mais escuro e frio que o do `barrel`; ferro do braseiro; uma rampa própria por meio.
- **Brilho:** nenhum. O reflexo é pintura, não luz.
- **Animação:** a superfície se move devagar nos três líquidos (4 quadros, ciclo de uns 4 s, interpolado; o óleo
  mais lento). `empty` não anima. Madeira e ferro iguais em todos os quadros.
- **Evitar:** parecer o `barrel` esticado ou um caldeirão; aros grossos (já recusados no jogo); água azul de piscina
  ou água vanilla; óleo lendo como cerveja ou mel; lâmina ou objeto dentro da boca.

## Motor (lacunas que esta peça abre)
- `states` em peça `shape` (hoje só em `connected`): forja, QA, cartão, install e o olho da mesa. Genérico, sem
  mudar a saída de quem já existe.
- Java: `QuenchBarrelBlock` (um `ShapeBlock` com a propriedade `medium`) e o registro em `ModBlocks`.
  **Fica sem compilar** até o teste.
- **Fora desta etapa:** tudo o que está em "Voltar nesta peça".

## Voltar nesta peça (O4 e O5)
Na O3 o barril é só arte e quatro estados. O agente que fizer a O4 e a O5 **precisa voltar aqui** e mexer no bloco
(`QuenchBarrelBlock`), na arte (`art/forge/block/blocks/quench_barrel.py`) e nesta ficha.

**O4 (a oficina):**
- [x] O barril se liga ao núcleo (braseiro) a até 4 blocos (spec 6.1) e conta como estação da oficina (2026-11-29). O direito de uso entra com o primeiro clique dele, na O5.
- [ ] Peça quente só entra pela tenaz (na O5, com o mergulho); nível de equipamento na nota (O6).

**O5 (o ciclo):**
- [ ] Encher: balde de água; frasco de óleo (`quench_oil`); sal na água vira salmoura. Esvaziar e trocar de meio.
- [ ] Usos por enchimento (`quench_medium/*.json`); acabou, volta a `empty`. Avaliar se o nível do líquido
  precisa aparecer (hoje não há estado de nível).
- [ ] A peça entrando na boca, na tenaz (a boca foi deixada livre para isso).
- [ ] **Vapor** e **chiado** no mergulho, que mudam com o tempo e com o meio (spec 8.4).
- [ ] **Óleo pegando fogo** com a peça quente demais: chamas na boca por alguns segundos, dano perto e têmpera
  pior. O fogo apaga se o contrato de aluguel acabar (spec 14).
- [ ] Superfície reagindo ao mergulho (respingo, ondas, bolhas).
- [ ] Animação e gesto de mergulhar do jogador (1ª e 3ª pessoa) e a tenaz descansando no gancho, se usada.
- [ ] Rever no jogo se os quatro meios se distinguem bem com a oficina funcionando.

## Regras de jogo
- Nesta etapa é decorativo, e o meio só muda por `/setblock`.

## Lang
- pt-br: Barril de têmpera · en: Quench barrel

## Teste no jogo
`/give @s oldstories:quench_barrel`; os quatro estados por `/setblock` com `medium` e os quatro `facing`; superfície
sem salto na animação; contorno e colisão; a 1 a 3 blocos de cima e a 6 e 12 blocos, de dia e de noite; ao lado do
braseiro, da bigorna e do `barrel`.
