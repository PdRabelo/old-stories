# Ficha: visual do grito de chamada (`gargoyle_rally`)

> Status: instalado em 2026-11-27, aguardando compilar e testar. Não é skill de classe: é o visual do `rally_cry` da Gárgula de Torre. Conceito aprovado em conversa com o usuário; a ficha longa foi dispensada.

**Fantasia e papel.** A grande ruge e a brasa do peito chama o bando: tem que ler, no meio da luta, "ela chamou todos, e eles estão bufados". Dano, alerta e coleira são do Java (`RallyCryAbility`); aqui só se vê.

| Quando | O que se vê |
|---|---|
| Impacto do grito (ROAR_H, 0,8 s da anim `roar`; `fx` do `rally_cry`) | dois anéis de brasa correndo pelo chão do peito da grande até 28 blocos em 0,7 s; explosão de brasas, clarão no peito, clarão curto na tela de quem está perto, tremor (`gargoyle_rally`, essencial: o anel) |
| Cada atendida, no mesmo tick | fio de brasa (poeira laranja e faíscas) do peito da grande ao peito dela, pelo servidor (`link` do `rally_cry`); o motor não tem camada que ligue duas entidades |
| Bufe Brasa chamada (8 s, efeito `oldstories:ember_call`, +35% de dano por nível) | brasas subindo do corpo todo e luz laranja em volta (`ember_call_body`, status_fx, essencial); quando acaba, as últimas brasas sobem |

Sons: o rugido é do JSON do `rally_cry` (`ravager.roar`); sem som novo. QA do build: sem avisos; sem transição de luz acima do limite.

O que a prévia não mostra: brilho aditivo real, a cor e o relevo do chão sob o anel, tremor, e o fio de brasa (é do servidor). Julgar no jogo.
