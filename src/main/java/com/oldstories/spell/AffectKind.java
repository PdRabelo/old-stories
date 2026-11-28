package com.oldstories.spell;

/** O que uma skill quer fazer com um alvo. Os três primeiros são nocivos ("harm"); os outros, ajuda ("help"). */
public enum AffectKind {
    DAMAGE(true),
    /** Puxão e empurrão. */
    MOVE(true),
    HARMFUL_STATUS(true),
    HEAL(false),
    BUFF(false);

    private final boolean harmful;

    AffectKind(boolean harmful) {
        this.harmful = harmful;
    }

    public boolean harmful() {
        return harmful;
    }
}
