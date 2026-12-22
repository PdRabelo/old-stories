package com.oldstories.spell;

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
}
