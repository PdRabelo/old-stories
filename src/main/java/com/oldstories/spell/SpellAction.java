package com.oldstories.spell;

import java.util.Optional;

import net.minecraft.network.chat.Component;
import net.minecraft.server.level.ServerPlayer;

/** O que um evento da linha do tempo faz. Os tipos ficam em {@link SpellActions}. */
public interface SpellAction {
    /** Id do tipo no JSON (ex.: "damage"). */
    String type();

    /**
     * Roda no servidor no tick do evento.
     *
     * @param index posição do evento na lista (chave da cadência por alvo, {@code hit_interval})
     */
    void run(SkillRun run, int index);

    /**
     * A skill começou: {@code castTicks} de conjuração pela frente (0 = sai já). Só para a ação que tem o que fazer antes
     * do seu tick (o golpe carregado ergue a arma).
     */
    default void prepare(SkillRun run, int castTicks) {
    }

    /** A conjuração foi cortada antes de a skill sair. */
    default void canceled(SkillRun run) {
    }

    /** Só vale com arma de corpo a corpo na mão (a skill não sai sem ela). */
    default boolean needsWeapon() {
        return false;
    }

    /** Só vale com o escudo na outra mão (a skill não sai sem ele). */
    default boolean needsShield() {
        return false;
    }

    /**
     * Não usa o corpo: sem conjuração, a skill feita só disto sai na hora, mesmo no meio de outro golpe e atordoado, e não
     * prende nada ({@code SkillDefinition.loose}).
     */
    default boolean loose() {
        return false;
    }

    /** Mostra a própria conjuração: as partículas genéricas não aparecem. */
    default boolean showsCast() {
        return false;
    }

    /** Por que a skill não pode sair agora (nada é cobrado), ou vazio. Ex.: ninguém ao alcance para agarrar. */
    default Optional<Component> blocker(ServerPlayer player) {
        return Optional.empty();
    }
}
