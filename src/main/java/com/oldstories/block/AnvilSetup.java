package com.oldstories.block;

import java.util.ArrayList;
import java.util.List;

import com.google.gson.JsonArray;
import com.google.gson.JsonElement;
import com.google.gson.JsonObject;
import com.oldstories.OldStories;

import net.minecraft.core.particles.ParticleType;
import net.minecraft.core.particles.SimpleParticleType;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.core.registries.Registries;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.sounds.SoundEvent;
import net.minecraft.tags.TagKey;
import net.minecraft.world.item.Item;

/**
 * Os números de uma {@link AnvilBlock}, lidos do campo {@code anvil} de {@code oldstories_blocks.json} (escrito pela
 * forja a partir do {@code META["anvil"]} do bloco): onde a peça pousa, o que a bigorna aceita, o que bate nela e o
 * som e as faíscas da pancada.
 */
public record AnvilSetup(Slot slot, TagKey<Item> workable, TagKey<Item> hammers, Strike strike) {

    /** O pouso da peça: posição em px do bloco com a frente para o norte, giros em graus e escala do item. */
    public record Slot(float x, float y, float z, float pitch, float yaw, float scale) {}

    /** A pancada: som, faíscas e o intervalo mínimo entre uma e outra, em ticks. */
    public record Strike(ResourceLocation sound, float volume, float pitchMin, float pitchMax, int cooldown,
            List<Sparks> sparks) {
        public SoundEvent soundEvent() {
            return SoundEvent.createVariableRangeEvent(sound);
        }
    }

    /** Um punhado de partículas simples no ponto de pouso; {@code spread} em px do bloco. */
    public record Sparks(ResourceLocation particle, int count, float spread, double speed) {
        /** A partícula, ou null se o id não existir ou pedir parâmetros (o JSON só aceita as simples). */
        public SimpleParticleType type() {
            ParticleType<?> type = BuiltInRegistries.PARTICLE_TYPE.get(particle);
            if (type instanceof SimpleParticleType simple) {
                return simple;
            }
            OldStories.LOGGER.warn("Bigorna: partícula {} não existe ou não é simples", particle);
            return null;
        }
    }

    public static AnvilSetup read(JsonObject json) {
        JsonObject slot = json.getAsJsonObject("slot");
        JsonObject strike = json.getAsJsonObject("strike");
        JsonArray pitch = strike.getAsJsonArray("pitch");
        List<Sparks> sparks = new ArrayList<>();
        for (JsonElement element : strike.getAsJsonArray("sparks")) {
            JsonObject s = element.getAsJsonObject();
            sparks.add(new Sparks(ResourceLocation.parse(s.get("particle").getAsString()), s.get("count").getAsInt(),
                    s.get("spread").getAsFloat(), s.get("speed").getAsDouble()));
        }
        return new AnvilSetup(
                new Slot(slot.get("x").getAsFloat(), slot.get("y").getAsFloat(), slot.get("z").getAsFloat(),
                        slot.get("pitch").getAsFloat(), slot.get("yaw").getAsFloat(), slot.get("scale").getAsFloat()),
                itemTag(json.get("workable").getAsString()),
                itemTag(json.get("hammers").getAsString()),
                new Strike(ResourceLocation.parse(strike.get("sound").getAsString()),
                        strike.get("volume").getAsFloat(), pitch.get(0).getAsFloat(), pitch.get(1).getAsFloat(),
                        strike.get("cooldown").getAsInt(), List.copyOf(sparks)));
    }

    private static TagKey<Item> itemTag(String id) {
        return TagKey.create(Registries.ITEM, ResourceLocation.parse(id));
    }
}
