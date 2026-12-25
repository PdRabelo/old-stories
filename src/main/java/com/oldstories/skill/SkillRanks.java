package com.oldstories.skill;

import java.util.ArrayList;
import java.util.List;
import java.util.Map;
import java.util.TreeMap;

import com.google.gson.JsonArray;
import com.google.gson.JsonElement;
import com.google.gson.JsonObject;
import com.google.gson.JsonPrimitive;
import com.mojang.serialization.Codec;
import com.mojang.serialization.DataResult;
import com.mojang.serialization.codecs.RecordCodecBuilder;

import net.minecraft.util.ExtraCodecs;

/**
 * Os ranks de uma skill (docs/CLASSES_MAGO.md seção 5), o bloco {@code "ranks"} do JSON da skill:
 * <pre>
 * "ranks": {
 *   "max": 5,
 *   "values": {
 *     "cost.mana": [6, 6, 7, 7, 8],
 *     "events.bolt.damage.power": [50, 55, 60, 65, 70]
 *   },
 *   "milestones": {
 *     "3": { "events.bolt.charges": 2 },
 *     "5": { "events.bolt.pierce": 1 }
 *   },
 *   "notes": {
 *     "3": "Duas cargas: guarda um segundo disparo.",
 *     "5": "Atravessa o primeiro alvo."
 *   }
 * }
 * </pre>
 * Cada rank vira um JSON de skill completo (o resto do arquivo com os valores daquele rank e os marcos até ele) e
 * passa pelo mesmo leitor de sempre: o resto do código não sabe que existe rank.
 *
 * <p>Caminhos: chaves separadas por ponto. Dentro de uma lista, o segmento é o índice ({@code events.0}) ou o
 * {@code "id"} do elemento ({@code events.bolt}, com {@code "id": "bolt"} no evento). Nos marcos, {@code +} acrescenta
 * um elemento no fim da lista ({@code "events.+": {...}}).
 * <ul>
 * <li>{@code values}: um número por rank; o campo tem de existir no JSON da skill (pega erro de digitação).
 * <li>{@code milestones}: valem do rank da chave em diante, em ordem; podem criar campos e eventos novos.
 * <li>{@code notes}: o texto de cada marco para a dica da árvore (o jogador não lê o remendo de JSON).
 * </ul>
 */
public record SkillRanks(int max, Map<String, List<Float>> values, Map<String, Map<String, JsonElement>> milestones,
                         Map<String, String> notes) {

    public static final int MAX_RANK = 20;

    private static final Codec<SkillRanks> RAW = RecordCodecBuilder.create(instance -> instance.group(
            Codec.intRange(1, MAX_RANK).fieldOf("max").forGetter(SkillRanks::max),
            Codec.unboundedMap(Codec.STRING, Codec.FLOAT.listOf()).optionalFieldOf("values", Map.of())
                    .forGetter(SkillRanks::values),
            Codec.unboundedMap(Codec.STRING, Codec.unboundedMap(Codec.STRING, ExtraCodecs.JSON))
                    .optionalFieldOf("milestones", Map.of()).forGetter(SkillRanks::milestones),
            Codec.unboundedMap(Codec.STRING, Codec.STRING).optionalFieldOf("notes", Map.of()).forGetter(SkillRanks::notes)
    ).apply(instance, SkillRanks::new));

    public static final Codec<SkillRanks> CODEC = RAW.validate(SkillRanks::check);

    private static DataResult<SkillRanks> check(SkillRanks ranks) {
        for (Map.Entry<String, List<Float>> entry : ranks.values.entrySet()) {
            if (entry.getValue().size() != ranks.max) {
                return DataResult.error(() -> "ranks.values \"" + entry.getKey() + "\" tem " + entry.getValue().size()
                        + " números; precisa de " + ranks.max + " (um por rank)");
            }
        }
        for (String key : ranks.milestones.keySet()) {
            String problem = rankKeyProblem("milestones", key, ranks.max);
            if (problem != null) {
                return DataResult.error(() -> problem);
            }
        }
        for (String key : ranks.notes.keySet()) {
            String problem = rankKeyProblem("notes", key, ranks.max);
            if (problem != null) {
                return DataResult.error(() -> problem);
            }
        }
        return DataResult.success(ranks);
    }

    /** O problema da chave de rank, ou null se ela é um rank de 1 ao máximo. */
    private static String rankKeyProblem(String block, String key, int max) {
        int rank;
        try {
            rank = Integer.parseInt(key);
        } catch (NumberFormatException e) {
            return "ranks." + block + ": a chave \"" + key + "\" não é um rank";
        }
        if (rank < 1 || rank > max) {
            return "ranks." + block + ": o rank " + key + " passa do máximo " + max;
        }
        return null;
    }

    /**
     * O JSON da skill naquele rank: os valores do rank e os marcos até ele aplicados numa cópia.
     *
     * @throws IllegalArgumentException com a mensagem para o log, se um caminho não existir
     */
    public JsonObject apply(JsonObject base, int rank) {
        JsonObject out = base.deepCopy();
        for (Map.Entry<String, List<Float>> entry : values.entrySet()) {
            set(out, entry.getKey(), number(entry.getValue().get(rank - 1)), true);
        }
        Map<Integer, Map<String, JsonElement>> ordered = new TreeMap<>();
        milestones.forEach((key, patch) -> ordered.put(Integer.parseInt(key), patch));
        ordered.forEach((milestone, patch) -> {
            if (milestone <= rank) {
                patch.forEach((path, value) -> set(out, path, value.deepCopy(), false));
            }
        });
        return out;
    }

    /**
     * Os ranks em que entra um marco, em ordem (para a dica da árvore). O que só troca o visual ({@code events.<id>.fx} e o que há dentro dele)
     * não conta: não há o que contar ao jogador.
     */
    public List<Integer> milestoneRanks() {
        List<Integer> out = new ArrayList<>();
        milestones.forEach((key, patch) -> {
            if (!patch.keySet().stream().allMatch(path -> path.contains(".fx.") || path.endsWith(".fx"))) {
                out.add(Integer.parseInt(key));
            }
        });
        out.sort(Integer::compare);
        return out;
    }

    /** O texto do marco daquele rank para a dica, ou vazio (marco sem nota, ou rank sem marco). */
    public String note(int rank) {
        return notes.getOrDefault(String.valueOf(rank), "");
    }

    private static JsonPrimitive number(float value) {
        return value == Math.rint(value) && Math.abs(value) < 1e9 ? new JsonPrimitive((long) value) : new JsonPrimitive(value);
    }

    /** Escreve {@code value} no caminho. {@code mustExist}: o campo final já tem de estar lá. */
    static void set(JsonObject root, String path, JsonElement value, boolean mustExist) {
        String[] parts = path.split("\\.");
        JsonElement node = root;
        for (int i = 0; i < parts.length - 1; i++) {
            node = child(node, parts[i], path, mustExist);
        }
        String last = parts[parts.length - 1];
        if (node instanceof JsonObject object) {
            if (mustExist && !object.has(last)) {
                throw new IllegalArgumentException("o campo \"" + path + "\" não existe na skill");
            }
            object.add(last, value);
        } else if (node instanceof JsonArray array) {
            if (last.equals("+")) {
                if (mustExist) {
                    throw new IllegalArgumentException("\"+\" só vale nos marcos (" + path + ")");
                }
                array.add(value);
            } else {
                array.set(index(array, last, path), value);
            }
        } else {
            throw new IllegalArgumentException("\"" + path + "\" passa por um valor que não é objeto nem lista");
        }
    }

    private static JsonElement child(JsonElement node, String part, String path, boolean mustExist) {
        if (node instanceof JsonObject object) {
            JsonElement next = object.get(part);
            if (next == null) {
                if (mustExist) {
                    throw new IllegalArgumentException("o campo \"" + path + "\" não existe na skill (falta \"" + part + "\")");
                }
                next = new JsonObject();
                object.add(part, next);
            }
            return next;
        }
        if (node instanceof JsonArray array) {
            return array.get(index(array, part, path));
        }
        throw new IllegalArgumentException("\"" + path + "\" passa por um valor que não é objeto nem lista");
    }

    /** Índice numérico ou o elemento com esse {@code "id"}. */
    private static int index(JsonArray array, String part, String path) {
        try {
            int i = Integer.parseInt(part);
            if (i < 0 || i >= array.size()) {
                throw new IllegalArgumentException("\"" + path + "\": a lista não tem o índice " + i);
            }
            return i;
        } catch (NumberFormatException e) {
            for (int i = 0; i < array.size(); i++) {
                if (array.get(i) instanceof JsonObject element && element.has("id")
                        && part.equals(element.get("id").getAsString())) {
                    return i;
                }
            }
            throw new IllegalArgumentException("\"" + path + "\": nenhum elemento da lista tem \"id\": \"" + part + "\"");
        }
    }
}
