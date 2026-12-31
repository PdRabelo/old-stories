package com.oldstories.skill;

import java.util.List;
import java.util.Optional;

import com.mojang.serialization.Codec;
import com.mojang.serialization.codecs.RecordCodecBuilder;
import com.oldstories.combat.melee.SkillAnim;
import com.oldstories.combat.melee.WeaponFamilies;
import com.oldstories.data.DataDefinitions;
import com.oldstories.equipment.EquipmentDefinition;
import com.oldstories.network.SkillAnimPayload;

import net.minecraft.resources.ResourceLocation;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.item.ItemStack;
import net.neoforged.neoforge.network.PacketDistributor;

/**
 * O gesto do corpo ao conjurar (docs/CLASSES_MAGO.md, "Gestos"), lido de {@code data/<ns>/oldstories/cast_style/<id>.json}. A
 * skill escolhe o dela com {@code "cast_style"}; as animações saem da forja ({@code art/forge/melee/golpes/staff.py}).
 *
 * <p>É só visual: não prende o corpo, não muda tempo nem dano. A magia sai quando sempre saiu.
 *
 * @param family  a família do item que a animação empunha ({@code equipment.family}). Com outra arma na mão o gesto não toca: o
 *                pulso é o do cajado, e ela sairia torta. De mão vazia, toca
 * @param cast    enquanto conjura (em laço)
 * @param release quando a magia sai; mais de uma = alternam
 */
public record CastStyle(String family, Optional<SkillAnim> cast, List<SkillAnim> release) {

    public static final Codec<CastStyle> CODEC = RecordCodecBuilder.create(i -> i.group(
            Codec.STRING.fieldOf("family").forGetter(CastStyle::family),
            SkillAnim.CODEC.optionalFieldOf("cast").forGetter(CastStyle::cast),
            SkillAnim.CODEC.listOf(1, 8).fieldOf("release").forGetter(CastStyle::release)
    ).apply(i, CastStyle::new));

    public static final DataDefinitions<CastStyle> STYLES =
            new DataDefinitions<>("oldstories/cast_style", CODEC, "gesto de conjurar", true);

    /** A conjuração começou. */
    static void casting(ServerPlayer player, Skill skill) {
        CastStyle style = of(player, skill);
        if (style != null) {
            style.cast.ifPresent(anim -> play(player, anim));
        }
    }

    /** A magia saiu. */
    static void released(ServerPlayer player, SkillState state, Skill skill) {
        CastStyle style = of(player, skill);
        if (style != null) {
            play(player, style.release.get(Math.floorMod(state.gestures++, style.release.size())));
        }
    }

    /** A conjuração acabou sem a magia sair (golpe, morte, mana que faltou): o corpo volta. */
    static void stopped(ServerPlayer player, Skill skill) {
        if (skill != null && skill.definition().traits().style().isPresent()) {
            PacketDistributor.sendToPlayersTrackingEntityAndSelf(player, SkillAnimPayload.stop(player.getId()));
        }
    }

    private static CastStyle of(ServerPlayer player, Skill skill) {
        CastStyle style = skill.definition().traits().style().map(STYLES::get).orElse(null);
        return style != null && !player.isPassenger() && style.fits(player) ? style : null;
    }

    private boolean fits(ServerPlayer player) {
        ItemStack held = player.getMainHandItem();
        EquipmentDefinition def = EquipmentDefinition.of(held);
        return held.isEmpty() || def != null && family.equals(def.family());
    }

    private static void play(ServerPlayer player, SkillAnim anim) {
        PacketDistributor.sendToPlayersTrackingEntityAndSelf(player,
                new SkillAnimPayload(player.getId(), Optional.of(anim), 0, 0F, 0F));
    }
}
