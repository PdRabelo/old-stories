# Old Stories

Mod de Minecraft (NeoForge 1.21.1) que transforma o jogo num RPG multiplayer de mundo aberto, com tom high fantasy e dark fantasy.

## Documentação

- [Documento de Design (GDD)](docs/GDD.md): todas as decisões de design. É o guia vivo do projeto.
- [Protótipo 1](docs/PROTOTIPO.md): escopo e marcos do primeiro protótipo jogável.

## Desenvolvimento

### Requisitos
- **JDK 21**
- **IntelliJ IDEA** (recomendado)

### Abrir no IntelliJ
1. `File > Open` e escolha a pasta do projeto (a que tem o `build.gradle`).
2. Aceite abrir como projeto Gradle e espere a sincronização. Na primeira vez ela baixa o Minecraft e o NeoForge e demora alguns minutos.
3. As tarefas de execução aparecem na aba **Gradle**, em `Tasks > mod development`.

### Comandos
| Comando | O que faz |
|---|---|
| `./gradlew build` | Compila o mod e gera o `.jar` em `build/libs/` |
| `./gradlew runClient` | Abre o Minecraft com o mod (pasta `run/`) |
| `./gradlew runServer` | Sobe o servidor dedicado local com o save `run-server/oficial` |
| `./gradlew runData` | Gera arquivos automáticos (modelos, traduções) |

### Testar multiplayer
1. Rode `./gradlew runServer`.
2. Rode `./gradlew runClient` e entre em **Multiplayer > Conexão direta > `localhost`**.
3. Para um segundo jogador, rode outro cliente com outro nome: `./gradlew runClient --args="--username Jogador2"`.

O servidor de desenvolvimento roda em modo offline, então os clientes de desenvolvimento entram sem login.
Para abrir outro save da pasta `run-server/`, passe `-PoldstoriesWorld=<nome>` ao Gradle.

### Estrutura
```
src/main/java/com/oldstories/
  OldStories.java          ponto de entrada (cliente e servidor)
  client/                  só cliente: HUD, teclas, renderização
  gameplay/                regras de jogo do lado do servidor
src/main/resources/        texturas, sons, traduções e conteúdo em JSON
src/main/templates/        metadados do mod (neoforge.mods.toml)
docs/                      documentação de design
```
