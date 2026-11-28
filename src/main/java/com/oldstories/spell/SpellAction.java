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
}
