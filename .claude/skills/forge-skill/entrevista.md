# Entrevista do /forge-skill

Objetivo: sair com a skill decidida em poucos minutos, sem interrogatório. Use a ferramenta de perguntas de
múltipla escolha (até 4 perguntas por vez, 2–4 opções cada; o usuário sempre pode responder livre). Pule o que a
descrição ou a referência do usuário já respondeu. Quando você tiver uma recomendação, ela é a primeira opção.

## Rodada 1 — Fantasia e dono

1. **Quem conjura:** uma classe (liste as de `class/*.json`) · ainda sem dono (fica só no comando de teste) ·
   mob ou NPC no futuro (avise: o conjurador genérico só existe para o jogador por enquanto, decisão 6; a skill
   fica pronta para quando as entidades forem unificadas).
2. **Elemento e fantasia:** as opções saem do `Element` e do GDD (terra, água, vento, fogo, arcano...), mais uma
   frase de fantasia sua para cada ("a terra engole", "o céu desaba").
3. **Papel em combate:** dano em área · controle (prende, puxa, empurra, lentidão) · dano num alvo · defesa/apoio ·
   mobilidade.
4. **Referência:** vai mandar imagem ou GIF (peça o caminho e olhe; GIF: leia em fases) · só texto · nenhuma (você
   propõe).

## Rodada 2 — Forma no jogo

1. **Alvo:** ponto no chão mirado · em volta de si · linha/cone à frente · projétil · num inimigo.
2. **Tamanho e tempo:** raio da área (em blocos, compare com o Lamaçal 3, o Furacão 3, a Ira de Thor 6,5) e quanto
   dura (instantâneo, 2–4 s, 5–8 s).
3. **Conjuração:** instantânea · curta (0,5–1 s) · longa e interrompível (2–3 s, para skills fortes, como a Ira de
   Thor) · canalizada (segura enquanto conjura; avise se o motor não tiver).
4. **A zona se mexe?** parada · errante · avança em linha (Furacão em Marcha) · segue o alvo.

## Rodada 3 — Leitura e sensação

1. **Telegrafia** (quem vê onde vai doer): círculo no chão com a área exata (padrão da 5.5) · marca que cresce ·
   sem aviso (só para skill fraca e rápida). Skill forte sempre telegrafa.
2. **Momento-assinatura:** proponha 2–3 a partir do conceito (o raio grosso que cai com clarão; a lama que brota e
   se espalha; o funil que levanta os mobs). É o quadro que o jogador vai lembrar.
3. **Impacto físico:** tremor de câmera (forte, leve, nenhum) e clarão na tela (lembre a opção "reduzir clarões":
   clarão forte precisa continuar legível sem ele).
4. **Som:** proponha a sensação em palavras (grave e pesado, estalado, vento uivando...) e as receitas que servem
   (`python -m forge.sound list`). Lembre as lições de ouvido do README da forja de som.

Para skill de Elementalista, pergunte também: **fortalecimento por terreno** (decisão 8: muda forma e custo, nunca
dano; "exigir a fonte" é opção do JSON, e a mecânica de classe segue em aberto).

## Proposta

Depois das rodadas, apresente **2 ou 3 variações**, cada uma com:
- nome (pt-br) e id;
- uma frase de conceito;
- fases em uma linha: conjuração → chegada → sustentação → cauda, com segundos;
- momento-assinatura;
- papel em combate e a regra de jogo principal (dano por tick, puxão, status);
- telegrafia;
- ideia de som.

As variações têm que ser **diferentes de verdade** (forma de jogo ou leitura), não a mesma ideia com outra cor. O
usuário escolhe uma, mistura ou pede outra rodada. Então siga para a ficha.
