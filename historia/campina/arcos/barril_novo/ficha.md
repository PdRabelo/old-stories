# O barril novo — `campina/barril_novo`

Origem: gancho `marca:u0013` ("mestre cervejeiro precisa de madeira pro barril"), perto da taverna (15 m)
Estado: ficha

## Premissa
O barril da cervejaria da taverna rachou na última fermentação. O mestre cervejeiro precisa de material para
refazê-lo antes da próxima safra. O jogador traz o material, o barril volta a funcionar, e a primeira caneca da
safra nova vai para o balcão, onde o taverneiro a serve.

## Tom
- **cervejeiro** (novo): direto, orgulhoso do ofício, pouca paciência com quem não sabe o que é um barril. Falas curtas.
- **taverneiro** (existente, rascunho do Q3): acolhedor e sem pressa. Só ganha uma fala nova (a caneca).

## NPCs
| id | quem | novo? | ocupante | onde está no jogo |
|---|---|---|---|---|
| cervejeiro | Mestre cervejeiro da taverna. Nome a definir. A ficha da taverna diz que quem faz a cerveja é o filho da taverneira | novo | `campina/cervejeiro` (ocupante a criar) | ainda não: a cervejaria não tem posto (ver "Fora do arco") |
| taverneiro | Taverneiro, rascunho que já existe | não: ganha falas | `campina/taverneiro` | taverna/balcao (-357.5, 76, 136.5) |

## Quests em ordem
### 1. Material para o barril — `material_para_o_barril` (lateral)
- oferece / entrega: cervejeiro / cervejeiro
- requer: nada (nível 1)
- objetivos: coletar **[material a decidir, ver "Em aberto"]** x N; entregar o mesmo material para cervejeiro
- recompensas: xp 40, moedas 10
- produz: marco `barril_refeito`
- escolha: nenhuma nesta versão
- fala-chave da oferta: "O barril rachou na última fermentação. Sem material para refazê-lo, não sai cerveja nova."

### 2. A primeira caneca — `primeira_caneca` (lateral)
- oferece / entrega: cervejeiro / sozinha (a entrega é a fala com o taverneiro)
- requer: quest `material_para_o_barril` concluída
- objetivos: falar taverneiro (conversa: a caneca nova)
- recompensas: xp 30, moedas 5
- produz: marco `primeira_caneca`
- fala-chave da oferta: "Pronto, o barril está de pé. Leve a primeira caneca ao taverneiro. Ele vai dizer se ficou boa."

## Interface (vira o `arco.yaml`)
- consome: nada de fora.
- produz: marco `barril_refeito`, marco `primeira_caneca` (ninguém de fora lê ainda; ficam como ganchos para
  um arco futuro da taverna, sem `terminais` por enquanto: confirmar na parada).
- cânone tocado: nenhum. Só lê o taverneiro, que não é canônico.

## Roteiros
- `barril_novo_caminho`: concluídas `material_para_o_barril` e `primeira_caneca`; marcos `barril_refeito` e
  `primeira_caneca`; `npc taverneiro diz "..."` (a fala da caneca).

## Fora do arco (pedidos para outras skills)
1. **Material de madeira**: não é coletável hoje (ver "Em aberto"). Se a escolha for madeira, o ponto de coleta
   e o item saem do `/forja-item`.
2. **Mestre cervejeiro** (mesa, não história):
   - ocupante novo `campina/cervejeiro` em `worldgen/vitrines/campina/ocupantes/cervejeiro.yaml` com
     `trabalha_em: construcao:taverna` e `posto: cervejaria`;
   - posto `cervejaria` em `worldgen/vitrines/campina/construcoes/taverna.py` (hoje só existe o posto `balcao`,
     do taverneiro). A ala da cervejaria é `x 1..9, z 8..14`, com barris e a caldeira;
   - `python -m mesa construir` (refaz a taverna, que foi aprovada no jogo, nota 8), `python -m mesa postos`, depois
     `historia compilar --instalar`.

## Em aberto (perguntas para o usuário)
1. **O material.** Madeira não é coletável no mundo: o jogador não quebra blocos, e as três coletas que existem
   (erva, afloramento de ferro, druse de véu) não dão madeira. Atenção: `minecraft:oak_log` passaria no
   verificador (o H10 aceita `minecraft:` sempre), mas o jogador não conseguiria pegar. Três caminhos:
   - **A) Aros de ferro** (proposta para testar já): o barril precisa de aros; o material é
     `minecraft:raw_iron` do afloramento de ferro, que já existe. Não precisa de nada novo.
   - **B) Lenha de verdade**: um ponto de coleta novo ("pilha de lenha") e o item madeira, via `/forja-item`.
     Mais fiel ao pedido, mas um passo a mais antes de testar.
   - **C) Os dois**: arco com aros agora, e a madeira vira o arco 2 quando existir a pilha.
2. **O nome e o parentesco** do cervejeiro: é o filho da taverneira (como a ficha da taverna diz), ou outro mestre?
3. **Tamanho**: 2 quests (proposta), ou uma só?
4. **Escolha**: proposta é nenhuma agora. Se quiser uma, a caneca pode ir para o balcão ou para a Lysa, na
   mercadoria, com efeito pequeno e pessoal (faz sentido só se a Lysa for ao arco).
