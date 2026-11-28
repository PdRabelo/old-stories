package com.oldstories.data;

import java.util.LinkedHashMap;
import java.util.Map;
import java.util.function.Function;

import com.mojang.datafixers.util.Pair;
import com.mojang.serialization.Codec;
import com.mojang.serialization.DataResult;
import com.mojang.serialization.DynamicOps;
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

    private Codec<T> codec;

    /** Codec que lê o campo "type" e usa o codec registrado para ele. */
    public Codec<T> codec() {
        if (codec == null) {
            codec = Codec.STRING.partialDispatch("type",
                    value -> DataResult.success(typeOf.apply(value)),
                    this::lookup);
        }
        return codec;
    }

    /**
     * O mesmo codec, resolvido só na hora de usar: para tipos que contêm uma lista do próprio registro
     * (ex.: a condição "not" contém condições), cujo codec é montado antes de o registro existir por inteiro.
     */
    public Codec<T> lazyCodec() {
        return new Codec<>() {
            @Override
            public <O> DataResult<Pair<T, O>> decode(DynamicOps<O> ops, O input) {
                return codec().decode(ops, input);
            }

            @Override
            public <O> DataResult<O> encode(T input, DynamicOps<O> ops, O prefix) {
                return codec().encode(input, ops, prefix);
            }
        };
    }

    private DataResult<MapCodec<? extends T>> lookup(String type) {
        MapCodec<? extends T> codec = types.get(type);
        if (codec == null) {
            return DataResult.error(() -> label + " desconhecido: " + type + " (tipos: " + types.keySet() + ")");
        }
        return DataResult.success(codec);
    }
}
