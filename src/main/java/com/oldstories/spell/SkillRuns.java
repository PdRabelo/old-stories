package com.oldstories.spell;

import java.util.ArrayList;
import java.util.List;

import com.oldstories.skill.Skill;

import net.minecraft.resources.ResourceLocation;
import net.minecraft.world.phys.Vec3;

/**
 * As skills V2 acontecendo agora no servidor. Sem limite de quantidade (decisão 7: o servidor nunca recusa uma
 * skill por causa de visual; quem reduz é o cliente). Avançadas no fim de cada tick do servidor
 * ({@code MagicEvents}).
 */
public final class SkillRuns {
    private SkillRuns() {}

    private static final List<SkillRun> RUNS = new ArrayList<>();

    /**
     * Começa uma skill V2: fixa o alvo, mostra a telegrafia e entra na conjuração.
     *
     * @param castTicks   duração da conjuração (já com AGI e afins); 0 = sai no mesmo tick
     * @param autoRelease a linha do tempo solta sozinha no fim da conjuração (sem controlador)
     * @return a skill em andamento, ou null se a skill não for V2
     */
    public static SkillRun start(Caster caster, Skill skill, int castTicks, boolean autoRelease) {
        SkillTimeline.Spec spec = skill.definition().timeline().orElse(null);
        if (spec == null) {
            return null;
        }
        SkillRun run = new SkillRun(caster, skill.id(), spec, castTicks, autoRelease, null);
        RUNS.add(run);
        run.begin();
        return run;
    }

    /**
     * Conjura uma skill V2 num ponto dado, sem conjuração nem custo (reação de elemento: o Lamaçal nasce aos pés
     * do alvo molhado). Devolve null se a skill não for V2.
     */
    public static SkillRun startAt(Caster caster, Skill skill, Vec3 target) {
        return startAt(caster, skill, target, null);
    }

    /** @param subject o alvo que levou a reação (forma {@code subject} dos eventos), ou null */
    public static SkillRun startAt(Caster caster, Skill skill, Vec3 target,
                                   @javax.annotation.Nullable net.minecraft.world.entity.LivingEntity subject) {
        SkillTimeline.Spec spec = skill.definition().timeline().orElse(null);
        if (spec == null) {
            return null;
        }
        SkillRun run = new SkillRun(caster, skill.id(), spec, 0, true, target);
        run.setSubject(subject);
        RUNS.add(run);
        run.begin();
        return run;
    }

    /** Já há a skill {@code id} acontecendo com o alvo a menos de {@code distance} de {@code pos}? */
    public static boolean near(ResourceLocation id, Vec3 pos, double distance) {
        for (SkillRun run : RUNS) {
            if (!run.finished() && run.skillId().equals(id) && run.target().distanceToSqr(pos) < distance * distance) {
                return true;
            }
        }
        return false;
    }

    /** Uma zona viva de uma das skills {@code ids} encosta neste círculo? (O Redemoinho no chão da Bola de Fogo.) */
    public static boolean zoneTouches(java.util.List<ResourceLocation> ids, net.minecraft.server.level.ServerLevel level, Vec3 at,
                                      float radius) {
        for (SkillRun run : RUNS) {
            if (run.zone() == null || run.level() != level || !ids.contains(run.skillId())) {
                continue;
            }
            Vec3 d = run.zone().position().subtract(at);
            double reach = radius + run.zone().getRadius();
            if (Math.abs(d.y) <= 3 && d.x * d.x + d.z * d.z <= reach * reach) {
                return true;
            }
        }
        return false;
    }

    public static void tick() {
        // Cópia: um evento pode começar outra skill (reação) no meio do laço.
        for (SkillRun run : new ArrayList<>(RUNS)) {
            run.tick();
        }
        RUNS.removeIf(SkillRun::finished);
    }

    public static int active() {
        return RUNS.size();
    }

    public static void clear() {
        for (SkillRun run : RUNS) {
            run.cancel();
        }
        RUNS.clear();
    }
}
