# Ficha: Gárgula de Beiral (`eave_gargoyle`)

> Status: ficha aprovada em conversa 2026-11-27 (o usuário aprovou o desenho inteiro e mandou seguir). Forma: a fazer. Depende de Java novo (família, `rally_cry`, alerta, fichas de ataque, variantes de textura) e do efeito V2 do grito.

## Conceito
- **Uma frase:** a gárgula de bica que fica na quina do telhado da torre, filha menor da Gárgula de Torre, nervosa e rápida, que acorda quando a grande grita.
- **Papel:** comum (minion do mini-boss) — **nível:** 4.
- **Impressão no jogador:** enxame que cerca e pica; sozinha é um incômodo, em grupo com a grande vira pressão. Não tem habilidade especial: o perigo é o número e o dash.
- **Onde vive:** beirais, cumeeiras e muralhas junto das torres da Campina, sempre perto de uma Gárgula de Torre (até 4 por torre).
- **Natureza (GDD §9.1):** Construto, igual à grande. Rampa Ferro. Nada de Imutável/Auréola nem Mácula/Ferida.
- **Lore:** as casas nobres encomendaram um guardião grande para o portão e uma dúzia de pequenas para os beirais, para vigiar os telhados. A brasa que a Igreja pôs na grande acendeu as pequenas por contágio: dependem dela. Quando a grande apaga, elas apagam.
- **Referências:** a Gárgula de Torre (`tower_gargoyle`): mesma pedra, mesmas proporções de morcego de pedra, em tamanho menor.

## Forma
- **Kit de família:** o script `art/forge/mobs/eave_gargoyle.py` importa a geometria, a pintura e as animações da Gárgula de Torre e muda só o que a ficha pede (exceção justificada à regra de "um arquivo por mob": são a mesma família e devem mudar juntas).
- **Tamanho:** ~1,1 bloco de altura, `render_scale` 0,29 (0,58 da grande), hitbox 0,7 × 1,1. Envergadura ~1,8 blocos (asas 1,25x maiores em proporção).
- **O que muda em relação à grande:**
  - **sem brasão aceso**: sem placa nem fenda de brasa no peito; só olhos de brasa (ponto focal, em órbita funda);
  - asas 25% maiores em proporção (silhueta de morcego, mais leve);
  - sem argola e corrente no pulso, sem costelas e vértebras individuais (não aparecem nesse tamanho);
  - marcas por indivíduo: chifre esquerdo quebrado, orelha rasgada.
- **Variantes de textura (3):** `eave_gargoyle` (limpa), `_b` (musgosa: muito líquen nos ombros e asas) e `_c` (lascada e suja: mais fuligem, rachaduras e placas quentes). Cada uma com glowmask, pele de pedra e halos próprios. O Java sorteia uma no nascimento (`texture_variants`).
- **Cor:** igual à grande, derivada de Ferro (ardósia, areia, calcário, marfim) e Campo só no líquen. Brasa só nos olhos, abaixo de 3% da textura.
- **Brilho:** halos só nos dois olhos (`m.halo`). O corpo é pedra sem brilho.

## Animações
Reaproveita as da grande, na mesma duração: `perch` (loop, estátua), `wake` 2,0 s, `recover` 2,0 s, `idle` (pairo), `walk` (voo para a frente), `claw`, `hurt`. Novas ou refeitas para a pequena:

| Nome | Duração | O que acontece |
|---|---|---|
| swoop (dash) | 1,0 s | arma 0–0,50 s (sobe e recua, asas ao alto, olhos acendem: aviso), investe em 0,50 s (asas fecham, mergulha de cabeça, garras à frente), garra em 0,65 s, recupera até 1,0 s com as asas reabrindo para frear |
| horn_butt | 0,9 s | recua a cabeça e arma o pescoço (0–0,35 s), cabeçada em 0,45 s (chifres à frente, corpo avança), recupera até 0,9 s |

## Ataques (só `model.attacks`)
Constantes de impacto únicas no script (animação e `tick` do JSON).

| Ataque | Preparação | Impacto | Recuperação | Alcance | Dano | Telegrafia |
|---|---|---|---|---|---|---|
| `claw` | 0,0–0,22 s | 0,25 e 0,44 s | até 0,63 s | `max_range` 1,2 | ×0,5 cada | ombro recua, olhos acendem |
| `swoop` (dash) | 0,0–0,50 s | 0,65 s | 0,65–1,00 s | 2,5 a 7,0; investida de 2,0 blocos | ×1,0 | sobe e recua, asas ao alto, olhos acendem; sibilo de pedra (som sem olhar) |
| `horn_butt` | 0,0–0,35 s | 0,45 s | até 0,90 s | 0,5 a 1,6 | ×0,6, `knockback` alto | cabeça recua, chifres baixam |

- **Fichas de ataque:** no máximo 2 gárgulas da família mergulhando (`swoop`) ao mesmo tempo contra o mesmo alvo; as outras orbitam e esperam a vez (`FlyerCombatGoal`).
- **Proatividade:** voa até o jogador, circula (órbita rápida e curta) e investe com o dash; recua depois do golpe.

## Comportamento no grupo
- Só dormentes (`model.dormant`), como a grande. Acordam por proximidade (`wake_range` 14), por dano, ou pelo `rally_cry` da grande.
- Atendendo o grito: alerta de `alert_seconds` com `leash_range_alert` 48; voltam ao poleiro com `regen_per_second` quando o alerta acaba ou a grande desiste.
- Atingida, acorda a grande se ela estiver dormente a menos de 24 blocos.
- Quando a grande morre, a brasa apaga: viram pedra e morrem em poucos segundos (XP e drops normais).
- `"family": "gargoyle"`.

## Atributos e drops
- Vida 55, dano 7, defesa 5, velocidade 0,27, `follow_range` 24, hitbox 0,7 × 1,1, XP 25, moedas 1 a 4. Drops: nenhum por enquanto (mesmo motivo da grande: falta item adequado; sugestão: cacos de pedra com brasa).
- Voo: pairo 2,0, teto 6, `combat_height` 0,8, `cruise_speed` 7,5, órbita raio 3,5 e `orbit_speed` 0,9.

## Spawn
Sugestão (não gravar em save sem autorização): junto de cada zona da Gárgula de Torre, uma entrada da pequena com máximo 4, recarga longa, nascendo nos beirais próximos. Fica a critério do usuário.

## Bestiário
Gárgula de bica, filha menor do guardião da torre. Fica imóvel nos beirais, tão parada que se confunde com a cantaria, até a grande gritar ou alguém chegar perto. Voa em círculos curtos e mergulha de garras à frente. Sozinha é fraca; o perigo é o bando. Se o guardião da torre cai, a brasa dela apaga e as pequenas viram pedra.
