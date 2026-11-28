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
