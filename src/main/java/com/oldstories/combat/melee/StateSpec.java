package com.oldstories.combat.melee;

import java.util.List;
import java.util.Optional;

import com.mojang.serialization.Codec;
import com.mojang.serialization.DataResult;
import com.mojang.serialization.MapCodec;
import com.mojang.serialization.codecs.RecordCodecBuilder;

import net.minecraft.resources.ResourceLocation;

/**
 * Um estado do Guerreiro por uns segundos: o evento {@code state} (Lâmina Faminta, Último Suspiro, Inabalável). Quem conta é
 * o {@link WarriorStates}. O visual do corpo é o do efeito de mesmo nome ({@code status_fx/<state>.json}).
 *
 * <pre>
 * {"type": "state", "state": "hungry_blade", "ticks": 120, "heal": 6, "bleed": false, "on_kill": "none",
 *  "attach": [{"fx": "oldstories:x_edge", "bone": "player:blade"}], "proc_fx": "oldstories:x_thread", "beat_fx": "oldstories:x_beat"}
 * </pre>
 *
 * @param icon        mostra o ícone do efeito
 * @param fx          nos pés, ao entrar
 * @param attach      presos ao corpo enquanto dura, em laço ({@link BoneFx}); trocar de arma os refaz
 * @param procFx      {@code hungry_blade}: do peito do mob à lâmina que acertou (o raio é a distância), a cada cura;
 *                    {@code last_breath}: no jogador, no golpe que mataria; {@code unshakable}: nos pés, a cada recusa
 * @param landing     {@code hungry_blade}: o que toca {@code beat_delay} ticks depois da cura, quando o farrapo chega
 * @param endFx       no jogador, no fim ({@code last_breath}: quando a conta chega, se há conta)
 * @param heal        {@code hungry_blade}: % do dano que saiu da vida; {@code bleed}: o sangramento também cura
 * @param onKill      ao matar: {@code renew} recomeça a duração, {@code forgive} perdoa a conta, {@code none} nada
 * @param debt        {@code last_breath}: % do que curou que vai embora no fim (nunca mata)
 * @param damage      % de dano a mais enquanto dura
 * @param attackSpeed % de velocidade de ataque enquanto dura
 * @param push        empurrão em volta, ao entrar
 */
public record StateSpec(String state, int ticks, boolean icon, Optional<ResourceLocation> fx,
                        List<BoneFx> attach, Optional<ResourceLocation> procFx, Landing landing,
                        Optional<ResourceLocation> endFx, float heal, boolean bleed,
                        String onKill, float debt, float damage, float attackSpeed, Optional<Push> push) {
    public static final String HUNGRY_BLADE = "hungry_blade";
    public static final String LAST_BREATH = "last_breath";
    public static final String UNSHAKABLE = "unshakable";
    public static final List<String> STATES = List.of(HUNGRY_BLADE, LAST_BREATH, UNSHAKABLE);
    public static final List<String> ON_KILL = List.of("none", "renew", "forgive");

    /**
     * A chegada do que saiu do alvo.
     *
     * @param landFx na lâmina que acertou, a cada chegada
     * @param beatFx no braço dessa mão, do ombro ao punho; no máximo um por segundo
     */
    public record Landing(int delay, Optional<ResourceLocation> landFx, Optional<ResourceLocation> beatFx) {
        static final MapCodec<Landing> MAP_CODEC = RecordCodecBuilder.mapCodec(i -> i.group(
                Codec.intRange(0, 40).optionalFieldOf("beat_delay", 0).forGetter(Landing::delay),
                ResourceLocation.CODEC.optionalFieldOf("land_fx").forGetter(Landing::landFx),
                ResourceLocation.CODEC.optionalFieldOf("beat_fx").forGetter(Landing::beatFx)
        ).apply(i, Landing::new));
    }

    /** Empurra {@code distance} blocos quem estiver a até {@code radius} (da borda do corpo) e for até {@code maxSize}. */
    public record Push(float radius, float distance, String maxSize) {
        static final Codec<Push> CODEC = RecordCodecBuilder.create(i -> i.group(
                Codec.floatRange(0F, 16F).fieldOf("radius").forGetter(Push::radius),
                Codec.floatRange(0F, 8F).fieldOf("distance").forGetter(Push::distance),
                Codec.STRING.optionalFieldOf("max_size", "large").forGetter(Push::maxSize)
        ).apply(i, Push::new));
    }

    public static final MapCodec<StateSpec> MAP_CODEC = RecordCodecBuilder.<StateSpec>mapCodec(i -> i.group(
            Codec.STRING.fieldOf("state").forGetter(StateSpec::state),
            Codec.intRange(1, 12_000).fieldOf("ticks").forGetter(StateSpec::ticks),
            Codec.BOOL.optionalFieldOf("icon", true).forGetter(StateSpec::icon),
            ResourceLocation.CODEC.optionalFieldOf("fx").forGetter(StateSpec::fx),
            BoneFx.CODEC.listOf().optionalFieldOf("attach", List.of()).forGetter(StateSpec::attach),
            ResourceLocation.CODEC.optionalFieldOf("proc_fx").forGetter(StateSpec::procFx),
            Landing.MAP_CODEC.forGetter(StateSpec::landing),
            ResourceLocation.CODEC.optionalFieldOf("end_fx").forGetter(StateSpec::endFx),
            Codec.floatRange(0F, 100F).optionalFieldOf("heal", 0F).forGetter(StateSpec::heal),
            Codec.BOOL.optionalFieldOf("bleed", false).forGetter(StateSpec::bleed),
            Codec.STRING.optionalFieldOf("on_kill", "none").forGetter(StateSpec::onKill),
            Codec.floatRange(0F, 100F).optionalFieldOf("debt", 0F).forGetter(StateSpec::debt),
            Codec.floatRange(0F, 500F).optionalFieldOf("damage", 0F).forGetter(StateSpec::damage),
            Codec.floatRange(0F, 200F).optionalFieldOf("attack_speed", 0F).forGetter(StateSpec::attackSpeed),
            Push.CODEC.optionalFieldOf("push").forGetter(StateSpec::push)
    ).apply(i, StateSpec::new)).validate(s -> !STATES.contains(s.state)
            ? DataResult.error(() -> "state \"" + s.state + "\" (use " + STATES + ")")
            : !ON_KILL.contains(s.onKill) ? DataResult.error(() -> "on_kill \"" + s.onKill + "\" (use " + ON_KILL + ")")
            : DataResult.success(s));
}
