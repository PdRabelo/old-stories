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
        SkillTimeline.Spec spec = skill.definition().timeline().orElse(null);
        if (spec == null) {
            return null;
        }
        SkillRun run = new SkillRun(caster, skill.id(), spec, 0, true, target);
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
