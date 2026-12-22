package com.oldstories.effect;

import java.util.Map;
import java.util.UUID;
import java.util.WeakHashMap;

import javax.annotation.Nullable;

import com.oldstories.OldStories;
import com.oldstories.player.PlayerStatsManager;
import com.oldstories.registry.ModEffects;

import net.minecraft.core.registries.Registries;
import net.minecraft.resources.ResourceKey;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.damagesource.DamageSource;
import net.minecraft.world.damagesource.DamageType;
import net.minecraft.world.effect.MobEffect;
import net.minecraft.world.effect.MobEffectCategory;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.LivingEntity;

/**
 * Queimando (docs/CLASSES_MAGO.md 6.2): dano mágico por segundo, sem o fogo de bloco do jogo. O nível diz quanto: nível n =
 * n% do Poder Mágico do jogador que pôs o fogo (o "amplifier" do JSON da skill é n - 1). Sem jogador (comando, mob), n
 * décimos de ponto por segundo. Água apaga: Molhado ou mergulho (chuva não). O ar num alvo Queimando faz o Incêndio
 * ({@code reaction/wildfire.json}). As chamas no corpo são do cliente ({@code status_fx/burning.json}).
 */
public class BurningEffect extends MobEffect {
    public static final ResourceKey<DamageType> BURN = ResourceKey.create(Registries.DAMAGE_TYPE,
            ResourceLocation.fromNamespaceAndPath(OldStories.MODID, "burn"));
    private static final int INTERVAL_TICKS = 20;
    private static final float ORPHAN_DAMAGE_PER_LEVEL = 0.1F;

    /** Quem pôs o fogo em cada um (só no servidor; o efeito do jogo não guarda). */
    private static final Map<LivingEntity, UUID> OWNERS = new WeakHashMap<>();

    public BurningEffect() {
        super(MobEffectCategory.HARMFUL, 0xE8641E);
    }

    /** Chamado quando o efeito é posto ou renovado: o fogo passa a ser do último. */
    public static void setOwner(LivingEntity target, @Nullable Entity source) {
        if (source != null) {
            OWNERS.put(target, source.getUUID());
        } else {
            OWNERS.remove(target);
        }
    }

    @Override
    public boolean shouldApplyEffectTickThisTick(int duration, int amplifier) {
        return true;
    }

    @Override
    public boolean applyEffectTick(LivingEntity entity, int amplifier) {
        if (!(entity.level() instanceof ServerLevel level)) {
            return true;
        }
        if (entity.isInWaterOrBubble() || entity.hasEffect(ModEffects.WET)) {
            return false;       // apagou
        }
        var self = entity.getEffect(ModEffects.BURNING);
        if (self == null || self.getDuration() % INTERVAL_TICKS != 0) {
            return true;
        }
        UUID id = OWNERS.get(entity);
        Entity owner = id == null ? null : level.getEntity(id);
        float damage = owner instanceof ServerPlayer player
                ? (amplifier + 1) / 100F * PlayerStatsManager.get(player).stats().get("magic_power")
                : (amplifier + 1) * ORPHAN_DAMAGE_PER_LEVEL;
        if (damage > 0F) {
            entity.hurt(new DamageSource(level.registryAccess().registryOrThrow(Registries.DAMAGE_TYPE)
                    .getHolderOrThrow(BURN), null, owner), damage);
        }
        return true;
    }
}
