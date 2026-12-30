# Câmera de ombro (terceira pessoa para combate)

A terceira pessoa do jogo põe o personagem bem na frente do alvo. Aqui ela fica por cima de um ombro, com a mira no meio
da tela e o alvo livre. Pedido do usuário em 2026-12-30.

## Para quem joga

- **F5** (uma vez) entra na câmera de ombro, no ombro direito. O resto do ciclo é o do jogo: de frente, primeira pessoa.
- Não há tecla para trocar de ombro (decisão do usuário, 2026-12-30: o V vai para outra coisa); o lado se escolhe na
  configuração.
- **X vermelho:** algo está entre os olhos do personagem e o que a mira mostra (a câmera vê por cima da quina, ele não).
  O golpe ou o tiro bate no X.
- Montado, planando ou dormindo, a câmera volta para trás do personagem, sem mira.
- **Mods → Old Stories → Configurar → Câmera:** ligar e desligar, ombro, distância, deslocamento e altura
  (`config/oldstories-camera-client.toml`).

## Como a mira funciona

O golpe, o projétil e a skill saem dos olhos do personagem, para onde ele olha; o servidor só conhece esse olhar. Com a
câmera ao lado, olhar na mesma direção dela erraria perto (0,85 bloco para o lado). Então:

1. **O mouse gira só a câmera.** O personagem é virado, a cada tick e a cada quadro, para o ponto debaixo da mira. O
   servidor recebe o olhar de sempre: nenhuma regra, pacote ou skill mudou.
2. **Andar, pular correndo e esquivar** seguem a câmera, não o olhar torto. O Blink segue o olhar (a conta é do servidor):
   a diferença só aparece muito perto.
3. **Mira ao lado de um mob** (adiantar o tiro), com arma ou cajado na mão: o olhar converge na distância do mob, não na da parede do fundo.
   Vale inteiro até 4° dele e some até 14°, para o corpo não dar tranco.
4. **Bloco a menos de 2,5 blocos,** com arma ou cajado na mão: o corpo não vira tudo até ele. Assim, a parede do corredor não torce o
   golpe. Baú e porta continuam sendo os que estão debaixo da mira.
5. **Parede:** a câmera sai dos olhos para o lado e só depois para trás. Com as costas na parede ela chega perto, mas continua ao
   lado. Num canto em que ela entraria no corpo, o corpo não é desenhado.

A câmera não olha o modo de combate, que vai sair do jogo: o que muda a mira é o que está na mão.

## Onde está

| Arquivo | O quê |
|---|---|
| `client/camera/ShoulderCamera.java` | estado, lugar da câmera, mira |
| `client/camera/CameraConfig.java` | configuração do cliente |
| `client/camera/AimObstacleHud.java` | o X |
| `mixin/client/CameraMixin` | põe a câmera no lugar (o giro entra por `ViewportEvent.ComputeCameraAngles`, antes do tremor) |
| `mixin/client/EntityMixin`, `LivingEntityMixin` | o mouse, o andar e o pulo |
| `mixin/client/GameRendererMixin`, `GuiMixin`, `EntityRenderDispatcherMixin` | bloco debaixo da mira, mira desenhada, corpo escondido |

Quem travar o olhar do jogador no cliente (como os mini-jogos da ferraria) precisa avisar em `ShoulderCamera.refresh`,
senão o mouse continua com a câmera. Um giro vindo de fora (teleporte, comando) já é acompanhado.

## Conferir

`python -m forge lab foto camera_ombro` (na pasta `art/`) abre o jogo no laboratório por uns dois minutos, sem som. Confere: a mira
contra o olhar que o servidor tem (de 1,2 a 20 blocos), tiro adiantado, golpe de verdade, baú colado, montaria, andar,
paredes e o outro ombro. As fotos ficam em `art/forge/out/lab/foto/`.
