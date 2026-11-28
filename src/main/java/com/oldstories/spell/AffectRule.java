package com.oldstories.spell;

import java.util.List;

import com.mojang.serialization.Codec;
import com.mojang.serialization.codecs.RecordCodecBuilder;
import com.oldstories.OldStories;
import com.oldstories.data.DataDefinitions;
import com.oldstories.zone.RegionEvents;
import com.oldstories.zone.RegionManager;

import net.minecraft.resources.ResourceLocation;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.player.Player;

/**
 * "Posso afetar este alvo?" (docs/FORJA_EFEITOS_V2.md, 5.2). Ponto único consultado por <b>toda</b> skill V2 e pelo
 * {@code SpellProjectile}. Quando PvP, duelo e cidade forem decididos, só esta classe e o JSON mudam.
 *
 * <p>Regras em {@code data/oldstories/oldstories/affect_rule/default.json}:
 * <pre>
 * {
 *   "self":    { "harm": false, "help": true },            o conjurador nele mesmo
 *   "default": { "harm": true,  "help": false },           par de lados sem regra própria
 *   "pairs": [
 *     { "source": "player", "target": "player", "harm": false, "help": true },
 *     { "source": "player", "target": "npc",    "harm": false, "help": false }
 *   ]
 * }
 * </pre>
 * Lados: {@link Allegiance}. "harm" = dano, puxão/empurrão e status nocivo; "help" = cura e buff.
 *
 * <p>Fixo no código (não é regra de jogo, é proteção do mapa): decorações (suporte de armadura) só são afetadas
 * onde o conjurador poderia quebrá-las, como os projéteis e explosões já fazem ({@link RegionEvents}). Sem o
 * arquivo, vale o padrão de hoje: jogador não fere jogador nem NPC, monstro não fere monstro.
 */
public final class AffectRule {
    private AffectRule() {}

    public record Permission(boolean harm, boolean help) {
        static final Codec<Permission> CODEC = RecordCodecBuilder.create(instance -> instance.group(
                Codec.BOOL.optionalFieldOf("harm", false).forGetter(Permission::harm),
                Codec.BOOL.optionalFieldOf("help", false).forGetter(Permission::help)
        ).apply(instance, Permission::new));

        boolean allows(AffectKind kind) {
            return kind.harmful() ? harm : help;
        }
    }

    public record Pair(Allegiance source, Allegiance target, boolean harm, boolean help) {
        static final Codec<Pair> CODEC = RecordCodecBuilder.create(instance -> instance.group(
                Allegiance.CODEC.fieldOf("source").forGetter(Pair::source),
                Allegiance.CODEC.fieldOf("target").forGetter(Pair::target),
                Codec.BOOL.optionalFieldOf("harm", false).forGetter(Pair::harm),
                Codec.BOOL.optionalFieldOf("help", false).forGetter(Pair::help)
        ).apply(instance, Pair::new));
    }

    public record Rules(Permission self, Permission fallback, List<Pair> pairs) {
        public static final Codec<Rules> CODEC = RecordCodecBuilder.create(instance -> instance.group(
                Permission.CODEC.optionalFieldOf("self", new Permission(false, true)).forGetter(Rules::self),
                Permission.CODEC.optionalFieldOf("default", new Permission(true, false)).forGetter(Rules::fallback),
                Pair.CODEC.listOf().optionalFieldOf("pairs", List.of()).forGetter(Rules::pairs)
        ).apply(instance, Rules::new));

        Permission between(Allegiance source, Allegiance target) {
            for (Pair pair : pairs) {
                if (pair.source == source && pair.target == target) {
                    return new Permission(pair.harm, pair.help);
                }
            }
            return fallback;
        }
    }

    public static final DataDefinitions<Rules> RULES =
            new DataDefinitions<>("oldstories/affect_rule", Rules.CODEC, "regra de afetar");

    private static final ResourceLocation ID = ResourceLocation.fromNamespaceAndPath(OldStories.MODID, "default");

    /** Sem arquivo: o comportamento de antes desta V2. */
    private static final Rules FALLBACK = new Rules(new Permission(false, true), new Permission(true, false), List.of(
            new Pair(Allegiance.PLAYER, Allegiance.PLAYER, false, true),
            new Pair(Allegiance.PLAYER, Allegiance.NPC, false, false),
            new Pair(Allegiance.MONSTER, Allegiance.MONSTER, false, true),
            new Pair(Allegiance.MONSTER, Allegiance.NPC, false, false)));

    private static Rules rules() {
        Rules rules = RULES.get(ID);
        return rules != null ? rules : FALLBACK;
    }

    public static boolean canAffect(Caster caster, LivingEntity target, AffectKind kind) {
        return canAffect(caster.entity(), caster.allegiance(), target, kind);
    }

    /** Para quem não é {@link Caster} (dono de projétil, por exemplo): o lado sai do tipo da entidade. */
    public static boolean canAffect(LivingEntity source, LivingEntity target, AffectKind kind) {
        return canAffect(source, source == null ? Allegiance.NEUTRAL : Allegiance.of(source), target, kind);
    }

    private static boolean canAffect(LivingEntity source, Allegiance side, LivingEntity target, AffectKind kind) {
        if (target == null || !target.isAlive() || target.isSpectator()) {
            return false;
        }
        if (RegionEvents.isDecoration(target)) {
            boolean allowed = source instanceof Player player
                    ? RegionManager.canBuild(player, target.blockPosition())
                    : RegionManager.allowsBuild(target.level(), target.blockPosition());
            if (!allowed) {
                return false;
            }
        }
        if (target instanceof Player player && (player.isCreative() && kind.harmful())) {
            return false;
        }
        Rules rules = rules();
        if (target == source) {
            return rules.self.allows(kind);
        }
        return rules.between(side, Allegiance.of(target)).allows(kind);
    }
}
