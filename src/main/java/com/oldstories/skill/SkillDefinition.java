package com.oldstories.skill;

import java.util.ArrayList;
import java.util.HashMap;
import java.util.List;
import java.util.Map;
import java.util.Optional;

import com.google.gson.JsonElement;
import com.google.gson.JsonNull;
import com.google.gson.JsonObject;
import com.mojang.serialization.Codec;
import com.mojang.serialization.DataResult;
import com.mojang.serialization.Dynamic;
import com.mojang.serialization.JsonOps;
import com.mojang.serialization.codecs.RecordCodecBuilder;
import com.oldstories.combat.melee.ShieldBlock;
import com.oldstories.combat.melee.WeaponFamilies;
import com.oldstories.spell.SkillCost;
import com.oldstories.spell.SkillTimeline;
import com.oldstories.spell.TimelineEvent;

import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.Item;

/**
 * Uma skill, lida de data/&lt;namespace&gt;/oldstories/skill/&lt;id&gt;.json, no formato de linha do tempo (escrito pela
 * forja, art/forge/fx/skills/&lt;id&gt;.py):
 *   {
 *     "name": "Ira de Thor", "description": "...", "icon": "...", "cost": { "mana": 90 }, "cooldown_ticks": 200,
 *     "target": {...}, "telegraph": {...}, "phases": {...}, "events": [...],     (ver spell.SkillTimeline)
 *     "ranks": {...}                                                               (opcional, ver SkillRanks)
 *   }
 * O tempo de conjuração é o "phases.cast.ticks" (AGI encurta). O formato antigo de um efeito só ("effect") foi
 * apagado depois que a última skill migrou para a V2.
 *
 * <p>Skill passiva (docs/CLASSES_MAGO.md 6.1: Fluxo de Mana, Concentração): sem "phases", com
 * {@code "passive": { "stats": { "mana_regen": 1.5 } }}. Os números somam nos do personagem enquanto a skill estiver
 * aprendida; não vai para a barra.
 *
 * <p>Com "ranks", cada rank é uma definição completa ({@link #atRank}); a definição guardada é a do rank 1.
 *
 * <p>Formas por arma (docs/CLASSE_GUERREIRO.md G7): {@code "forms": { "greatsword": { "events.dash.stop": "none" } }}
 * remenda a skill conforme a arma na mão, com os caminhos dos marcos ({@link SkillRanks}), depois do rank. A chave é a
 * família da arma, ou {@code shield} (escudo na outra mão, que vale antes da família). Ver {@link #forWeapon}.
 *
 * <p>Cargas (docs/CLASSES_MAGO.md 6.1: Projétil rank 3, Piscar rank 5): {@code "charges": 2} guarda até 2 usos; a
 * recarga ({@code cooldown_ticks}) enche uma carga por vez. {@code "charge_fx"}: efeito preso ao conjurador enquanto
 * as cargas estão cheias, no modo de combate (a runa do Projétil); solto quando uma é gasta.
 */
public record SkillDefinition(String name, String description, Item icon, SkillCost cost, int cooldownTicks,
                              int castTicks, int charges, Optional<ResourceLocation> chargeFx,
                              Optional<SkillTimeline.Spec> timeline, Optional<Passive> passive,
                              Optional<SkillRanks> ranks, List<SkillDefinition> ranked,
                              Map<String, SkillDefinition> forms, SkillTraits traits) {

    /** O que uma passiva soma nos números do personagem (as chaves de {@code CharacterStats}). */
    public record Passive(Map<String, Float> stats, Optional<com.oldstories.combat.melee.Riposte.Spec> riposte) {
        public static final Codec<Passive> CODEC = RecordCodecBuilder.create(instance -> instance.group(
                Codec.unboundedMap(Codec.STRING, Codec.FLOAT).optionalFieldOf("stats", Map.of()).forGetter(Passive::stats),
                com.oldstories.combat.melee.Riposte.Spec.CODEC.optionalFieldOf("riposte").forGetter(Passive::riposte)
        ).apply(instance, Passive::new));
    }

    private static final Codec<SkillDefinition> RAW = RecordCodecBuilder.create(instance -> instance.group(
            Codec.STRING.fieldOf("name").forGetter(SkillDefinition::name),
            Codec.STRING.optionalFieldOf("description", "").forGetter(SkillDefinition::description),
            BuiltInRegistries.ITEM.byNameCodec().fieldOf("icon").forGetter(SkillDefinition::icon),
            Codec.floatRange(0, 100_000).optionalFieldOf("mana", 0F).forGetter(d -> d.cost.mana()),
            SkillCost.CODEC.optionalFieldOf("cost").forGetter(d -> Optional.of(d.cost)),
            Codec.intRange(0, 72_000).optionalFieldOf("cooldown_ticks", 0).forGetter(SkillDefinition::cooldownTicks),
            Codec.intRange(0, 1200).optionalFieldOf("cast_ticks", 0).forGetter(SkillDefinition::castTicks),
            SkillTimeline.Target.CODEC.optionalFieldOf("target").forGetter(d -> d.timeline.map(SkillTimeline.Spec::target)),
            SkillTimeline.Telegraph.CODEC.optionalFieldOf("telegraph")
                    .forGetter(d -> d.timeline.flatMap(SkillTimeline.Spec::telegraph)),
            SkillTimeline.Phases.CODEC.optionalFieldOf("phases").forGetter(d -> d.timeline.map(SkillTimeline.Spec::phases)),
            TimelineEvent.CODEC.listOf().optionalFieldOf("events", List.of())
                    .forGetter(d -> d.timeline.map(SkillTimeline.Spec::events).orElse(List.of())),
            Passive.CODEC.optionalFieldOf("passive").forGetter(SkillDefinition::passive),
            Codec.intRange(1, 9).optionalFieldOf("charges", 1).forGetter(SkillDefinition::charges),
            ResourceLocation.CODEC.optionalFieldOf("charge_fx").forGetter(SkillDefinition::chargeFx)
    ).apply(instance, SkillDefinition::create));

    private static final Codec<SkillDefinition> VALIDATED = RAW.validate(def -> {
        if (def.timeline.isEmpty() && def.passive.isEmpty()) {
            return DataResult.error(() -> "skill precisa de \"phases\" (linha do tempo V2) ou de \"passive\"");
        }
        if (def.timeline.isPresent() && def.passive.isPresent()) {
            return DataResult.error(() -> "skill não pode ter \"phases\" e \"passive\" ao mesmo tempo");
        }
        return DataResult.success(def);
    });

    /** Lê o JSON inteiro: sem "ranks", como sempre; com "ranks", uma definição por rank (ver {@link SkillRanks}). */
    public static final Codec<SkillDefinition> CODEC = Codec.PASSTHROUGH.comapFlatMap(SkillDefinition::decode,
            def -> new Dynamic<>(JsonOps.INSTANCE, JsonNull.INSTANCE));

    private static SkillDefinition create(String name, String description, Item icon, float mana,
                                          Optional<SkillCost> cost, int cooldown, int castTicks,
                                          Optional<SkillTimeline.Target> target,
                                          Optional<SkillTimeline.Telegraph> telegraph,
                                          Optional<SkillTimeline.Phases> phases, List<TimelineEvent> events,
                                          Optional<Passive> passive, int charges,
                                          Optional<ResourceLocation> chargeFx) {
        SkillCost finalCost = cost.orElse(new SkillCost(mana, 0F));
        Optional<SkillTimeline.Spec> spec = phases.map(p -> new SkillTimeline.Spec(
                target.orElse(SkillTimeline.Target.SELF), telegraph, p, List.copyOf(events)));
        int cast = spec.map(s -> s.phases().cast().ticks()).orElse(castTicks);
        return new SkillDefinition(name, description, icon, finalCost, cooldown, cast, charges, chargeFx, spec,
                passive, Optional.empty(), List.of(), Map.of(), SkillTraits.NONE);
    }

    private static DataResult<SkillDefinition> decode(Dynamic<?> input) {
        JsonElement json = input.convert(JsonOps.INSTANCE).getValue();
        if (!(json instanceof JsonObject object)) {
            return DataResult.error(() -> "skill tem de ser um objeto JSON");
        }
        JsonObject base = object.deepCopy();
        JsonElement ranksJson = base.remove("ranks");
        JsonElement formsJson = base.remove("forms");
        if (formsJson != null && !(formsJson instanceof JsonObject)) {
            return DataResult.error(() -> "forms: tem de ser um objeto {arma: {caminho: valor}}");
        }
        JsonObject forms = formsJson == null ? new JsonObject() : (JsonObject) formsJson;
        if (ranksJson == null) {
            return withForms(base, forms);
        }
        DataResult<SkillRanks> parsedRanks = SkillRanks.CODEC.parse(JsonOps.INSTANCE, ranksJson);
        if (parsedRanks.error().isPresent() || parsedRanks.result().isEmpty()) {
            String message = parsedRanks.error().map(e -> e.message()).orElse("?");
            return DataResult.error(() -> "ranks: " + message);
        }
        SkillRanks ranks = parsedRanks.result().get();
        List<SkillDefinition> byRank = new ArrayList<>(ranks.max());
        for (int r = 1; r <= ranks.max(); r++) {
            final int rank = r;
            JsonObject variant;
            try {
                variant = ranks.apply(base, rank);
            } catch (IllegalArgumentException | IllegalStateException e) {
                return DataResult.error(() -> "rank " + rank + ": " + e.getMessage());
            }
            DataResult<SkillDefinition> parsed = withForms(variant, forms);
            if (parsed.error().isPresent() || parsed.result().isEmpty()) {
                String message = parsed.error().map(e -> e.message()).orElse("?");
                return DataResult.error(() -> "rank " + rank + ": " + message);
            }
            byRank.add(parsed.result().get().withRanks(Optional.of(ranks), List.of()));
        }
        return DataResult.success(byRank.get(0).withRanks(Optional.of(ranks), List.copyOf(byRank)));
    }

    /** Lê a skill (já num rank) e cada forma dela por arma. */
    private static DataResult<SkillDefinition> withForms(JsonObject json, JsonObject forms) {
        SkillTraits traits = SkillTraits.read(json);
        DataResult<SkillDefinition> base = VALIDATED.parse(JsonOps.INSTANCE, json).map(d -> d.withForms(Map.of(), traits));
        if (forms.isEmpty() || base.result().isEmpty()) {
            return base;
        }
        Map<String, SkillDefinition> byWeapon = new HashMap<>();
        for (Map.Entry<String, JsonElement> form : forms.entrySet()) {
            JsonObject variant = json.deepCopy();
            try {
                for (Map.Entry<String, JsonElement> patch : form.getValue().getAsJsonObject().entrySet()) {
                    SkillRanks.set(variant, patch.getKey(), patch.getValue().deepCopy(), false);
                }
            } catch (IllegalArgumentException | IllegalStateException e) {
                return DataResult.error(() -> "forms." + form.getKey() + ": " + e.getMessage());
            }
            DataResult<SkillDefinition> parsed = VALIDATED.parse(JsonOps.INSTANCE, variant);
            if (parsed.result().isEmpty()) {
                String message = parsed.error().map(e -> e.message()).orElse("?");
                return DataResult.error(() -> "forms." + form.getKey() + ": " + message);
            }
            byWeapon.put(form.getKey(), parsed.result().get());
        }
        return DataResult.success(base.result().get().withForms(Map.copyOf(byWeapon), traits));
    }

    private SkillDefinition withForms(Map<String, SkillDefinition> byWeapon, SkillTraits read) {
        return new SkillDefinition(name, description, icon, cost, cooldownTicks, castTicks, charges, chargeFx, timeline,
                passive, ranks, ranked, byWeapon, read);
    }

    private SkillDefinition withRanks(Optional<SkillRanks> ranks, List<SkillDefinition> ranked) {
        return new SkillDefinition(name, description, icon, cost, cooldownTicks, castTicks, charges, chargeFx, timeline,
                passive, ranks, ranked, forms, traits);
    }

    /** Rank máximo (1 se a skill não tem "ranks"). */
    public int maxRank() {
        return ranks.map(SkillRanks::max).orElse(1);
    }

    /** A definição naquele rank (o rank fica entre 1 e o máximo). Skill sem "ranks" é igual em todo rank. */
    public SkillDefinition atRank(int rank) {
        if (ranked.isEmpty()) {
            return this;
        }
        return ranked.get(Math.max(1, Math.min(rank, ranked.size())) - 1);
    }

    /** A definição com a arma que o jogador tem na mão (escudo na outra mão antes da família da arma). */
    public SkillDefinition forWeapon(Player player) {
        if (forms.isEmpty()) {
            return this;
        }
        if (forms.containsKey("shield") && ShieldBlock.canRaise(player)) {
            return forms.get("shield");
        }
        ResourceLocation family = WeaponFamilies.current(player);
        return family == null ? this : forms.getOrDefault(family.getPath(), this);
    }

    /** Só sai com arma de corpo a corpo na mão. */
    public boolean needsWeapon() {
        return timeline.map(t -> t.events().stream().anyMatch(e -> e.action().needsWeapon())).orElse(false);
    }

    /** Só sai com o escudo na outra mão. */
    public boolean needsShield() {
        return timeline.map(t -> t.events().stream().anyMatch(e -> e.action().needsShield())).orElse(false);
    }

    /** Sai na hora e não usa o corpo (estado de desespero): não espera golpe, conjuração nem atordoamento. */
    public boolean loose() {
        return castTicks <= 0 && timeline.map(t -> t.events().stream().anyMatch(e -> e.action().loose())
                && t.events().stream().allMatch(e -> e.action().loose() || e.action().type().equals("fx"))).orElse(false);
    }

    /** Por que não pode sair agora, além de custo e recarga. */
    public Optional<net.minecraft.network.chat.Component> blocker(net.minecraft.server.level.ServerPlayer player) {
        return timeline.flatMap(t -> t.events().stream().map(e -> e.action().blocker(player))
                .flatMap(Optional::stream).findFirst());
    }

    public boolean isPassive() {
        return passive.isPresent();
    }

    /** Mana do custo (a barra de skills mostra só isto). */
    public float mana() {
        return cost.mana();
    }
}
