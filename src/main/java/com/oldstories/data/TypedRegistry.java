package com.oldstories.data;

import java.util.LinkedHashMap;
import java.util.Map;
import java.util.function.Function;

import com.mojang.serialization.Codec;
import com.mojang.serialization.DataResult;
import com.mojang.serialization.MapCodec;

/**
 * Registro de "tipos" para o padrão tipo-no-código + números-no-JSON.
 * Cada tipo (ex.: "ground_slam", "has_flag", "give_item") é programado uma vez e registrado aqui;
 * no JSON, o campo "type" escolhe qual usar e os outros campos são os parâmetros dele.
 *
 * Usado por habilidades de mob, condições e ações de diálogo (e, no futuro, skills e quests).
 */
public final class TypedRegistry<T> {
    private final String label;
    private final Function<T, String> typeOf;
    private final Map<String, MapCodec<? extends T>> types = new LinkedHashMap<>();

    public TypedRegistry(String label, Function<T, String> typeOf) {
        this.label = label;
        this.typeOf = typeOf;
    }

    public <C extends T> MapCodec<C> register(String type, MapCodec<C> codec) {
        types.put(type, codec);
        return codec;
    }

    /** Codec que lê o campo "type" e usa o codec registrado para ele. */
    public Codec<T> codec() {
        return Codec.STRING.partialDispatch("type",
                value -> DataResult.success(typeOf.apply(value)),
                this::lookup);
    }

    private DataResult<MapCodec<? extends T>> lookup(String type) {
        MapCodec<? extends T> codec = types.get(type);
        if (codec == null) {
            return DataResult.error(() -> label + " desconhecido: " + type + " (tipos: " + types.keySet() + ")");
        }
        return DataResult.success(codec);
    }
}
