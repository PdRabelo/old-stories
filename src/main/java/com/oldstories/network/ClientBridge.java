package com.oldstories.network;

import java.util.function.Consumer;

/**
 * Ponte para ações que precisam de classes exclusivas do cliente (abrir telas, por exemplo).
 * O registro de pacotes roda nos dois lados e não pode citar essas classes diretamente;
 * então ele chama estes "ganchos", que o lado do cliente preenche ao iniciar.
 * No servidor dedicado eles ficam vazios e nunca são chamados.
 */
public final class ClientBridge {
    private ClientBridge() {}

    public static volatile Consumer<OpenDialoguePayload> openDialogue = payload -> {};
    public static volatile Runnable closeDialogue = () -> {};
    public static volatile Consumer<OpenShopPayload> openShop = payload -> {};
}
