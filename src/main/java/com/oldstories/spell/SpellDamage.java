package com.oldstories.spell;

import java.util.HashSet;
import java.util.Optional;
import java.util.Set;

import com.oldstories.OldStories;

import net.minecraft.core.Holder;
import net.minecraft.core.registries.Registries;
import net.minecraft.resources.ResourceKey;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.world.damagesource.DamageSource;
import net.minecraft.world.damagesource.DamageType;
import net.minecraft.world.entity.LivingEntity;

/**
 * Tipos de dano das skills ({@code data/oldstories/damage_type/*.json}). Todos ficam na tag
 * {@code minecraft:bypasses_cooldown}: cada evento já acerta cada alvo uma vez só (ou no seu "hit_interval"), e sem a
 * tag a segunda magia de um combo rápido, ou a de outro jogador, sumia ({@code LivingEntity.hurt} ignora o golpe dentro
 * de 10 ticks do anterior). Os de muitos acertos por segundo (tempestade, vórtice) ficam também na
 * {@code minecraft:no_knockback} (o puxão da skill é quem move o alvo). A cadência fica com o "hit_interval" do evento;
 * {@code invulnerableTime} nunca é zerado à mão.
 */
public final class SpellDamage {
    private SpellDamage() {}

    /** Dano de magia comum (um acerto, empurrão normal). */
    public static final ResourceLocation SPELL = ResourceLocation.fromNamespaceAndPath(OldStories.MODID, "spell");

    private static final Set<ResourceLocation> WARNED = new HashSet<>();

    /**
     * Fonte de dano de um evento. Na zona, a entidade direta é a zona (o empurrão do golpe sai do centro dela); na
     * área, o centro é o ponto-alvo; o causador é sempre o conjurador (números de dano, agro).
     */
    static DamageSource source(SkillRun run, ResourceLocation type, SpellActions.Shape shape) {
        LivingEntity caster = run.caster().entity();
        Optional<Holder.Reference<DamageType>> holder = run.level().registryAccess()
                .registryOrThrow(Registries.DAMAGE_TYPE).getHolder(ResourceKey.create(Registries.DAMAGE_TYPE, type));
        if (holder.isEmpty()) {
            if (WARNED.add(type)) {
                OldStories.LOGGER.error("tipo de dano {} não existe (data/{}/damage_type/{}.json); usando magia comum",
                        type, type.getNamespace(), type.getPath());
            }
            return run.level().damageSources().indirectMagic(caster, caster);
        }
        return switch (shape) {
            case ZONE -> run.zone() != null
                    ? new DamageSource(holder.get(), run.zone(), caster)
                    : new DamageSource(holder.get(), caster, caster, run.target());
            case AREA -> new DamageSource(holder.get(), caster, caster, run.target());
            case SELF, SUBJECT -> new DamageSource(holder.get(), caster, caster);
        };
    }

    /** Dano do tipo {@code type} levado por {@code direct} (uma seta do {@link Swarm}). */
    public static DamageSource by(net.minecraft.server.level.ServerLevel level, ResourceLocation type,
                                  net.minecraft.world.entity.Entity direct, LivingEntity caster) {
        return level.registryAccess().registryOrThrow(Registries.DAMAGE_TYPE)
                .getHolder(ResourceKey.create(Registries.DAMAGE_TYPE, type))
                .map(holder -> new DamageSource(holder, direct, caster))
                .orElseGet(() -> level.damageSources().indirectMagic(direct, caster));
    }

    /** Dano do tipo {@code type} que sai de um ponto (o estouro de quem estava preso, {@link Captures}). */
    static DamageSource at(net.minecraft.server.level.ServerLevel level, ResourceLocation type, LivingEntity caster,
                           net.minecraft.world.phys.Vec3 from) {
        return level.registryAccess().registryOrThrow(Registries.DAMAGE_TYPE)
                .getHolder(ResourceKey.create(Registries.DAMAGE_TYPE, type))
                .map(holder -> new DamageSource(holder, caster, caster, from))
                .orElseGet(() -> level.damageSources().indirectMagic(caster, caster));
    }
}
