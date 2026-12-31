# A conversa com NPC

Falar com alguém leva a câmera até a pessoa. O mundo continua vivo atrás, fora de foco; o texto e as respostas ficam à direita, sem
caixa. Vale para toda fala do mod: quest, loja, ofício. Aprovado e feito em 2026-12-31, no lugar da tira de papel no pé da tela.

![](referencias/interface/jogo/conversa.png)

## 1. O que o jogador vê
| Momento | O que acontece |
|---|---|
| Entrar | a câmera desliza dos olhos até o NPC em 0,6 s (0,32 s ao falar de novo com o mesmo) e o fundo sai de foco |
| Fala | aparece letra a letra; clique, espaço ou Enter mostra tudo. Fala já lida aparece inteira |
| Respostas | aparecem depois da fala. Mouse, 1 a 9, ou setas e Enter. Lista longa rola |
| NPC | olha para quem fala com ele e faz gestos |
| Mundo | não para: gente e mobs passam atrás |
| Apanhar | encerra a conversa e devolve a câmera em 0,12 s |
| Sair | Esc, afastar-se ou o NPC sumir |

**Opções** (`config/oldstories-camera-client.toml` ou o menu do mod):
- `camera_na_conversa`: desligada, a vista fica onde está.
- `desfoque_na_conversa`: de 0 (sem desfoque) a 2; o normal é 1.

## 2. Escrever a atuação (YAML da história)
Toda fala aceita `gesto` e `plano`, nos `nos` do NPC e nas `falas` da quest. Os dois são opcionais.

```yaml
nos:
  saudacao:
    gesto: cruzar_bracos
    plano: perto
    fala: "Alto lá, %player%."
```

| `gesto` | Quando usar |
|---|---|
| `acenar` | receber bem, despedir-se |
| `assentir` | concordar, confirmar |
| `negar` | recusar |
| `cruzar_bracos` | desconfiar, impor respeito; fica até a próxima fala |
| `apontar` | indicar um lugar |
| `oferecer` | propor, entregar, vender |
| `pensar` | dúvida, conselho; fica até a próxima fala |
| `dar_de_ombros` | não saber, não ligar |
| `reverencia` | agradecer, honrar |
| `nenhum` | corpo parado de propósito (sem gesto, o NPC ainda mexe as mãos enquanto fala) |

| `plano` | Quando usar |
|---|---|
| `perto` | segredo, ameaça, escolha que pesa |
| `medio` | o padrão |
| `longe` | proposta, chegada, gesto largo |

**Padrão das quests**, quando a fala não diz nada: oferta = `oferecer` + `longe`; aceito = `assentir`; não pronto = `negar`;
entregue = `reverencia` + `perto`.

Não marque toda fala: o gesto vale quando muda o que a frase diz, e `perto` perde a força se for sempre.

**Fundo escolhido.** A câmera acha sozinha o lado com o fundo mais aberto. O NPC que pede um fundo certo diz no YAML dele:

```yaml
camera: {olhar: 90, distancia: 1.1, altura: 0.1}   # tudo opcional
```
`olhar` é o yaw do F3 de quem está no lugar da câmera; `distancia` multiplica; `altura` soma em blocos.

Depois: `cd worldgen; python -m historia verificar` e `python -m historia compilar --instalar`.

## 3. Como funciona
| Peça | O que faz |
|---|---|
| `client/camera/ConversationCamera` | escolhe o lugar, desliza, muda de plano. Sem espaço para se afastar (corredor, colado no NPC), fica nos olhos do jogador |
| `client/render/ConversationBlur` | o desfoque por distância: quem fala fica nítido. Quatro passadas a meia resolução (`shaders/program/conversation_*`) |
| `client/render/ConversationPose` | os gestos de `interface/gestures.json`, somados à pose. Só quem conversa os vê |
| `client/screen/DialogueScreen` | a coluna da direita; as medidas estão em `dialogo`, no `layout.py` |

- A câmera é só do cliente: o servidor não sabe dela e o jogador não sai do lugar.
- O desfoque precisa da profundidade do mundo. O jogo a apaga ao desenhar a mão; por isso a mão não é desenhada na conversa. É isso
  também que faz o desfoque funcionar com Sodium, Iris e Complementary.
- Os nomes flutuantes e as entidades entre a câmera e o NPC somem na conversa. O rosto ganha um pouco de luz, para se ler à noite.
- Protocolo 31: cliente e servidor atualizam juntos.
- Gesto novo: uma entrada em `gestures.json` e o nome em `GESTOS` (`worldgen/historia/carregar.py`). F3+T recarrega no jogo.

## 4. Provar
```
cd art
python -m forge lab foto conversa             # câmera, gestos, dano, corredor, terceira pessoa, janelas
python -m forge lab foto conversa --shaders   # o mesmo, com Iris e o pacote de shaders de run/
```
Trabalha numa **cópia** do save `ensaio`. As fotos saem em `art/forge/out/lab/foto`.
