package com.oldstories.spell;

import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.entity.HumanoidArm;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.phys.Vec3;

/**
 * Quem conjura uma skill (docs/FORJA_EFEITOS_V2.md, 5.1). Toda a execução de skill V2 recebe um {@code Caster},
 * nunca um {@code ServerPlayer}: hoje só existe {@link PlayerCaster}; mobs e NPCs ganham a sua implementação
 * quando as entidades forem unificadas, sem mudar nenhuma skill.
 */
public interface Caster {
    LivingEntity entity();

    default ServerLevel level() {
        return (ServerLevel) entity().level();
    }

    /** Origem dos raios de mira. */
    default Vec3 eyePosition() {
        return entity().getEyePosition();
    }

    default Vec3 lookDirection() {
        return entity().getLookAngle();
    }

    /** De onde sai o efeito de mão (aproximado no servidor, como as partículas de mão do modo de combate). */
    default Vec3 handPosition(HumanoidArm arm) {
        LivingEntity e = entity();
        double yaw = Math.toRadians(e.yBodyRot);
        Vec3 forward = new Vec3(-Math.sin(yaw), 0, Math.cos(yaw));
        Vec3 right = new Vec3(-Math.cos(yaw), 0, -Math.sin(yaw));
        int side = arm == HumanoidArm.RIGHT ? 1 : -1;
        return e.position().add(0, e.getBbHeight() * 0.45, 0).add(forward.scale(0.25)).add(right.scale(0.38 * side));
    }

    /**
     * Um número do conjurador pelo nome usado no JSON ("int", "str", "agi", "vit", "dex", "luk", "level", e no
     * jogador qualquer número do personagem, como "magic_power").
     * Nome desconhecido vale 0 (quem confere o JSON de skill é a forja).
     */
    float stat(String name);

    /** Pode pagar? Não gasta nada. */
    boolean canPay(SkillCost cost);

    /** Paga o custo. Falso (e nada gasto) se não der. */
    boolean spend(SkillCost cost);

    Allegiance allegiance();

    /** O conjurador tem afinidade de terreno (5.4: só o Elementalista)? */
    default boolean terrainAffinity() {
        return false;
    }
}
