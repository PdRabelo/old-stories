package com.oldstories.skill;

import java.util.Comparator;
import java.util.EnumSet;
import java.util.LinkedHashMap;
import java.util.LinkedHashSet;
import java.util.List;
import java.util.Map;
import java.util.Optional;
import java.util.Set;

import com.google.gson.JsonElement;
import com.google.gson.JsonObject;
import com.oldstories.magic.Reaction;
import com.oldstories.registry.ModEffects;

import net.minecraft.core.Holder;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.world.effect.MobEffect;

/**
 * O que a skill deixa no alvo e o que ela aproveita de um alvo, para a barra acender e a tela sugerir pares
 * (docs/INTERFACE_COMBATE.md 3.2). Lido do próprio JSON da skill, já no rank dela: skill nova acende sem ninguém escrever lista
 * de pares.
 *
 * <ul>
 * <li>Deixa: {@code "status": {"id": ...}}, {@code "wet_ticks"}, {@code "capture"} (No ar) e {@code "combo": {"opens": ...}}
 * (Desequilibrado). O que depende de outra coisa ({@code "if"}, o que vem dentro de {@code transform_zone}) não conta.
 * <li>Aproveita: o elemento de um golpe que reage ({@link Reaction}), a zona que se transforma com um estado
 * ({@code transform_zone}, o Redemoinho no fogo) e o arremate ({@code "combo": {"finisher": ...}}).
 * </ul>
 *
 * @param elements os elementos dos golpes que reagem
 * @param turns    os estados que transformam a zona dela
 * @param style    o gesto do corpo ao conjurar ({@code "cast_style"}, ver {@link CastStyle})
 * @param finisher dói mais em quem está desequilibrado, atordoado ou no ar ({@code combat.melee.Openings})
 */
public record SkillTraits(Set<Element> elements, Set<ResourceLocation> turns, Set<ResourceLocation> leaves, boolean finisher,
                          Optional<ResourceLocation> style) {

    public static final SkillTraits NONE = new SkillTraits(Set.of(), Set.of(), Set.of(), false, Optional.empty());

    static SkillTraits read(JsonObject skill) {
        JsonElement events = skill.get("events");
        if (events == null) {
            return NONE;
        }
        Optional<ResourceLocation> style = Optional.ofNullable(skill.get("cast_style")).map(JsonElement::getAsString)
                .map(ResourceLocation::tryParse);
        Reader reader = new Reader();
        reader.walk(events);
        return new SkillTraits(Set.copyOf(reader.elements), Set.copyOf(reader.turns), Set.copyOf(reader.leaves), reader.finisher,
                style);
    }

    /**
     * Os estados do alvo que esta skill aproveita, na ordem em que aparecem na barra, cada um com o nome do que acontece
     * (Incêndio); vazio = é um arremate, só dói mais.
     */
    public Map<ResourceLocation, String> exploits() {
        Map<ResourceLocation, String> out = new LinkedHashMap<>();
        List<Reaction> reactions = Reaction.REACTIONS.all().stream()
                .sorted(Comparator.comparingInt(Reaction::priority).reversed().thenComparing(r -> r.cast().toString())).toList();
        for (Reaction reaction : reactions) {
            ResourceLocation status = id(reaction.when().status());
            if (elements.contains(reaction.when().element()) || turns.contains(status)) {
                SkillDefinition cast = Skills.SKILLS.get(reaction.cast());
                out.putIfAbsent(status, cast == null ? "" : cast.name());
            }
        }
        turns.forEach(status -> out.putIfAbsent(status, ""));
        if (finisher) {
            out.putIfAbsent(id(ModEffects.UNBALANCED), "");
            out.putIfAbsent(id(ModEffects.STUNNED), "");
            out.putIfAbsent(id(ModEffects.AIRBORNE), "");
        }
        return out;
    }

    private static ResourceLocation id(Holder<MobEffect> effect) {
        return effect.unwrapKey().orElseThrow().location();
    }

    private static final class Reader {
        final Set<Element> elements = EnumSet.noneOf(Element.class);
        final Set<ResourceLocation> turns = new LinkedHashSet<>();
        final Set<ResourceLocation> leaves = new LinkedHashSet<>();
        boolean finisher;

        void walk(JsonElement json) {
            if (json.isJsonArray()) {
                json.getAsJsonArray().forEach(this::walk);
            } else if (json.isJsonObject()) {
                read(json.getAsJsonObject());
            }
        }

        private void read(JsonObject o) {
            if (o.has("if")) {
                return;
            }
            if ("transform_zone".equals(text(o, "type"))) {
                add(turns, text(o, "status"));
                return;
            }
            JsonElement react = o.get("react");
            if (react == null || react.getAsBoolean()) {
                String element = text(o, "element");
                for (Element e : Element.values()) {
                    if (e.getSerializedName().equals(element)) {
                        elements.add(e);
                    }
                }
            }
            if (o.get("status") instanceof JsonObject status) {
                add(leaves, text(status, "id"));
            }
            if (number(o, "wet_ticks") > 0) {
                leaves.add(id(ModEffects.WET));
            }
            if (o.has("capture")) {
                leaves.add(id(ModEffects.AIRBORNE));
            }
            if (o.get("combo") instanceof JsonObject combo) {
                if (number(combo, "opens") > 0) {
                    leaves.add(id(ModEffects.UNBALANCED));
                }
                finisher |= number(combo, "finisher") > 1;
            }
            o.entrySet().forEach(entry -> walk(entry.getValue()));
        }

        private static void add(Set<ResourceLocation> to, String id) {
            ResourceLocation parsed = id.isEmpty() ? null : ResourceLocation.tryParse(id);
            if (parsed != null) {
                to.add(parsed);
            }
        }

        private static String text(JsonObject o, String key) {
            return o.get(key) != null && o.get(key).isJsonPrimitive() ? o.get(key).getAsString() : "";
        }

        private static double number(JsonObject o, String key) {
            return o.get(key) != null && o.get(key).isJsonPrimitive() && o.get(key).getAsJsonPrimitive().isNumber()
                    ? o.get(key).getAsDouble() : 0;
        }
    }
}
