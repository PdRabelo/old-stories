package com.oldstories.combat.melee;

import java.util.List;
import java.util.Map;
import java.util.Optional;
import java.util.UUID;
import java.util.concurrent.ConcurrentHashMap;

import javax.annotation.Nullable;

import com.mojang.serialization.Codec;
import com.mojang.serialization.codecs.RecordCodecBuilder;
import com.oldstories.player.PlayerStats;
import com.oldstories.player.PlayerStatsManager;
import com.oldstories.skill.SkillDefinition;
import com.oldstories.skill.Skills;

import net.minecraft.resources.ResourceLocation;
import net.minecraft.server.level.ServerPlayer;
import net.neoforged.bus.api.SubscribeEvent;
import net.neoforged.neoforge.event.entity.player.PlayerEvent;
import net.neoforged.neoforge.event.tick.PlayerTickEvent;

/**
 * O Revide (docs/CLASSE_GUERREIRO.md): a passiva com {@code passive.riposte}. Cada golpe bloqueado, com o escudo erguido ou
 * no Avanço de Muralha, acende uma carga; o golpe de escudo marcado {@code "riposte": true} gasta todas e, com o máximo, solta
 * o clarão. O servidor conta; quem vê o jogador recebe as brasas acesas ({@link BoneFx#hold}).
 */
public final class Riposte {
    private Riposte() {}

    /**
     * O clarão, dos pés do jogador para a frente. O golpe é do corpo (sem o efeito da arma).
     *
     * @param fx nos pés, virado para a mira
     */
    public record Flash(SkillStrike strike, Optional<ResourceLocation> fx) {
        static final Codec<Flash> CODEC = RecordCodecBuilder.create(i -> i.group(
                SkillStrike.CODEC.fieldOf("strike").forGetter(Flash::strike),
                ResourceLocation.CODEC.optionalFieldOf("fx").forGetter(Flash::fx)
        ).apply(i, Flash::new));
    }

    /**
     * @param chargePower pontos de potência (% de um golpe comum) somados ao golpe de escudo, por carga
     * @param ticks       a validade; cada carga nova a renova
     * @param marks       o que a 1ª, a 2ª, a 3ª carga acende no escudo ({@code player:shield}), em laço enquanto ela existe
     * @param spendFx     no peito, no golpe que gasta menos que o máximo: um por número de cargas (1, 2...); acima da lista, o último
     */
    public record Spec(float chargePower, int max, int ticks, Optional<Flash> flash, List<List<BoneFx>> marks,
                       List<ResourceLocation> spendFx) {
        public static final Codec<Spec> CODEC = RecordCodecBuilder.create(i -> i.group(
                Codec.floatRange(0F, 1000F).optionalFieldOf("charge_power", 0F).forGetter(Spec::chargePower),
                Codec.intRange(1, 9).optionalFieldOf("max", 3).forGetter(Spec::max),
                Codec.intRange(1, 72_000).optionalFieldOf("ticks", 200).forGetter(Spec::ticks),
                Flash.CODEC.optionalFieldOf("flash").forGetter(Spec::flash),
                BoneFx.CODEC.listOf().listOf().optionalFieldOf("marks", List.of()).forGetter(Spec::marks),
                Codec.withAlternative(ResourceLocation.CODEC.listOf(), ResourceLocation.CODEC, List::of)
                        .optionalFieldOf("spend_fx", List.of()).forGetter(Spec::spendFx)
        ).apply(i, Spec::new));

        /** O efeito do golpe que gasta {@code count} cargas. */
        Optional<ResourceLocation> spendFx(int count) {
            return spendFx.isEmpty() ? Optional.empty()
                    : Optional.of(spendFx.get(Math.min(Math.max(1, count), spendFx.size()) - 1));
        }

        /** As marcas acesas com {@code count} cargas. */
        List<BoneFx> lit(int count) {
            return marks.stream().limit(count).flatMap(List::stream).toList();
        }
    }

    /** As cargas de um jogador, sem mundo: a conta que o teste confere. */
    static final class Charges {
        int count;
        long until;

        /** Mais uma, renovando o prazo de todas. */
        void add(int max, int ticks, long now) {
            count = Math.min(max, (now < until ? count : 0) + 1);
            until = now + ticks;
        }

        int at(long now) {
            return now < until ? count : 0;
        }
    }

    private static final class Entry {
        final Charges charges = new Charges();
        List<BoneFx> lit = List.of();
    }

    /** O que o golpe de escudo gastou. */
    record Spent(int count, Spec spec) {
        float power() {
            return count * spec.chargePower();
        }

        boolean full() {
            return count >= spec.max();
        }
    }

    /** A chave das marcas acesas ({@link BoneFx#hold}). */
    private static final String HELD = "riposte";
    private static final Map<UUID, Entry> ENTRIES = new ConcurrentHashMap<>();

    /** A passiva aprendida pelo jogador, no rank dele, ou null. */
    @Nullable
    private static Spec spec(ServerPlayer player) {
        PlayerStats stats = PlayerStatsManager.get(player);
        for (Map.Entry<ResourceLocation, Integer> e : stats.skills().ranks().entrySet()) {
            SkillDefinition skill = Skills.SKILLS.get(e.getKey());
            if (skill != null && skill.isPassive() && e.getValue() > 0) {
                Spec spec = skill.atRank(e.getValue()).passive().flatMap(SkillDefinition.Passive::riposte).orElse(null);
                if (spec != null) {
                    return spec;
                }
            }
        }
        return null;
    }

    /** Bloqueou um golpe. */
    static void blocked(ServerPlayer player) {
        Spec spec = spec(player);
        if (spec == null) {
            return;
        }
        Entry e = ENTRIES.computeIfAbsent(player.getUUID(), k -> new Entry());
        long now = player.level().getGameTime();
        e.charges.add(spec.max(), spec.ticks(), now);
        e.lit = spec.lit(e.charges.count);
        BoneFx.hold(player, HELD, spec.ticks(), e.lit);
    }

    /** O golpe de escudo saiu: gasta todas. Null = não havia nenhuma. */
    @Nullable
    static Spent take(ServerPlayer player) {
        Entry e = ENTRIES.get(player.getUUID());
        int count = e == null ? 0 : e.charges.at(player.level().getGameTime());
        Spec spec = count <= 0 ? null : spec(player);
        if (e != null) {
            clear(player, e);
        }
        return spec == null ? null : new Spent(count, spec);
    }

    private static void clear(ServerPlayer player, Entry e) {
        ENTRIES.remove(player.getUUID(), e);
        BoneFx.hold(player, HELD, 0, List.of());
    }

    @SubscribeEvent
    public static void onPlayerTick(PlayerTickEvent.Post event) {
        if (event.getEntity() instanceof ServerPlayer player) {
            Entry e = ENTRIES.get(player.getUUID());
            if (e != null && (e.charges.at(player.level().getGameTime()) <= 0 || !player.isAlive())) {
                clear(player, e);
            }
        }
    }

    /** Quem chega perto depois vê as brasas que já estão acesas. */
    @SubscribeEvent
    public static void onStartTracking(PlayerEvent.StartTracking event) {
        if (event.getTarget() instanceof ServerPlayer who && event.getEntity() instanceof ServerPlayer viewer) {
            Entry e = ENTRIES.get(who.getUUID());
            long now = who.level().getGameTime();
            if (e != null && e.charges.at(now) > 0) {
                BoneFx.sendTo(viewer, who, HELD, (int) (e.charges.until - now), e.lit);
            }
        }
    }

    @SubscribeEvent
    public static void onLogout(PlayerEvent.PlayerLoggedOutEvent event) {
        ENTRIES.remove(event.getEntity().getUUID());
    }

    /** Morreu ou trocou de dimensão: as cargas apagam (o efeito preso ao escudo já se perdeu com a entidade). */
    @SubscribeEvent
    public static void onRespawn(PlayerEvent.PlayerRespawnEvent event) {
        if (event.getEntity() instanceof ServerPlayer player && ENTRIES.remove(player.getUUID()) != null) {
            BoneFx.hold(player, HELD, 0, List.of());
        }
    }

    @SubscribeEvent
    public static void onChangeDimension(PlayerEvent.PlayerChangedDimensionEvent event) {
        if (event.getEntity() instanceof ServerPlayer player && ENTRIES.remove(player.getUUID()) != null) {
            BoneFx.hold(player, HELD, 0, List.of());
        }
    }
}
