package com.oldstories.client.melee;

import java.util.HashMap;
import java.util.HashSet;
import java.util.Map;
import java.util.Set;

import javax.annotation.Nullable;

import org.joml.Quaternionf;
import org.joml.Vector3f;

import com.oldstories.OldStories;
import com.oldstories.combat.melee.MeleeMachine;
import com.oldstories.combat.melee.MeleeRules;
import com.oldstories.combat.melee.MeleeTrails;
import com.oldstories.combat.melee.WeaponFamilies;
import com.oldstories.combat.melee.WeaponFamily;
import com.oldstories.network.MeleeAnimPayload;
import com.zigythebird.playeranim.animation.PlayerAnimResources;
import com.zigythebird.playeranim.animation.PlayerAnimationController;
import com.zigythebird.playeranim.api.PlayerAnimationAccess;
import com.zigythebird.playeranim.api.PlayerAnimationFactory;
import com.zigythebird.playeranimcore.animation.AnimationData;
import com.zigythebird.playeranimcore.animation.layered.modifier.MirrorModifier;
import com.zigythebird.playeranimcore.api.firstPerson.FirstPersonConfiguration;
import com.zigythebird.playeranimcore.api.firstPerson.FirstPersonMode;
import com.zigythebird.playeranimcore.bones.PlayerAnimBone;
import com.zigythebird.playeranimcore.enums.PlayState;

import net.minecraft.client.Minecraft;
import net.minecraft.client.player.AbstractClientPlayer;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.util.Mth;
import net.minecraft.world.entity.HumanoidArm;
import net.minecraft.world.entity.player.Player;
import net.neoforged.neoforge.client.event.ClientTickEvent;

/**
 * A animação do golpe no jogador (docs/COMBATE_CORPO_A_CORPO.md 15.2), pela Player Animation Library: uma camada por
 * jogador ({@link #LAYER}) toca as animações da forja ({@code assets/oldstories/player_animations/}), uma por golpe:
 * {@code <família>_1..n}, {@code <família>_heavy} e {@code <família>_charge}.
 *
 * <p><b>O relógio é a máquina, não a biblioteca.</b> A animação é escrita com o preparo, o ativo e a recuperação base do
 * golpe ({@code weapon_family}); a cada quadro o tempo dela é o ponto do golpe na máquina, fase a fase (a velocidade de
 * ataque encurta o preparo e a recuperação, a pausa no impacto congela). O jogador local anda pela máquina dele; os
 * outros, pelo que o servidor contou.
 *
 * <p>Entrada: do descanso, o peso sobe em {@link #FADE_IN} ticks; de um golpe para o outro (sequência, carga → pesado),
 * a emenda parte da pose em que o anterior estava. Saída: o último quadro perde o peso em {@link #FADE_OUT}
 * ticks e a pose do jogo (andar, olhar) volta. Canhoto: espelhado.
 */
public final class MeleeAnimator {
    private MeleeAnimator() {}

    public static final ResourceLocation LAYER = ResourceLocation.fromNamespaceAndPath(OldStories.MODID, "melee");

    /** Prioridade da camada: acima das emotes (1000), como jogada importante. */
    private static final int PRIORITY = 1600;
    private static final float FADE_IN = 2F;
    private static final float FADE_OUT = 3F;
    private static final float CHAIN_FADE = 2F;

    /** O que um jogador está tocando. */
    private static final class Track {
        final String key;
        final ResourceLocation anim;
        /** Base (da animação) e real (da máquina) de cada fase; carga: só o tempo corrido. */
        final int w0, a0, r0, w, a, r;
        final boolean charge;
        final long start;
        final boolean fromRest;
        /** O golpe (null na carga) e a família dele: o rastro lê a forma e o tempo do ativo. */
        @Nullable WeaponFamily.Move move;
        @Nullable WeaponFamily family;
        /** Animação de skill (corrida, chegada): o relógio é o dela. */
        @Nullable ClientDash.Playing skill;

        Track(String key, ResourceLocation anim, int w0, int a0, int r0, int w, int a, int r, boolean charge,
              long start, boolean fromRest) {
            this.key = key;
            this.anim = anim;
            this.w0 = w0;
            this.a0 = a0;
            this.r0 = r0;
            this.w = Math.max(1, w);
            this.a = Math.max(1, a);
            this.r = Math.max(1, r);
            this.charge = charge;
            this.start = start;
            this.fromRest = fromRest;
        }

        /** O tempo da animação (ticks) no ponto {@code e} do golpe. */
        float animTicks(float e) {
            if (charge) {
                return Math.max(0F, e);
            }
            if (e < w) {
                return w0 * Math.max(0F, e) / w;
            }
            if (e < w + a) {
                return w0 + a0 * (e - w) / a;
            }
            return w0 + a0 + r0 * Math.min(1F, (e - w - a) / r);
        }
    }

    /** O estado de cada jogador animado. */
    private static final class State {
        @Nullable Track track;
        /** Saindo: o tempo da animação que fica parado e quando a saída começou. */
        float heldTicks = Float.NaN;
        long fadeOutStart = -1;
        /** O tick em que a animação atual começou, e se ela emendou num golpe anterior. */
        long since;
        boolean chained;
    }

    private static final Map<Integer, State> STATES = new HashMap<>();
    private static final Set<ResourceLocation> MISSING = new HashSet<>();

    // --- Registro ---

    /** No {@code FMLClientSetupEvent}, dentro do {@code enqueueWork} (a biblioteca pede assim na NeoForge). */
    public static void register() {
        PlayerAnimationFactory.ANIMATION_DATA_FACTORY.registerFactory(LAYER, PRIORITY, player -> {
            Controller c = new Controller(player);
            c.setFirstPersonMode(FirstPersonMode.THIRD_PERSON_MODEL);
            c.setFirstPersonConfiguration(new FirstPersonConfiguration()
                    .setShowRightArm(true).setShowLeftArm(true)
                    .setShowRightItem(true).setShowLeftItem(true)
                    .setShowArmor(true));                            // a manga da armadura acompanha o golpe
            c.addModifierLast(new Mirror(player));
            return c;
        });
    }

    /**
     * O controlador da camada: o tempo e o peso vêm do golpe (ver a classe). As misturas são nossas, pelo caminho mais
     * curto de cada ângulo: a forja cozinha ângulos contínuos, que podem passar de uma volta, e a mistura linear da
     * biblioteca daria a volta inteira.
     */
    static final class Controller extends PlayerAnimationController {
        /** Peso da animação contra a pose do jogo (entrada do descanso e saída). */
        private float weight = 1F;
        /** Progresso da emenda (de um golpe para o outro), 1 = sem emenda. */
        private float chain = 1F;
        /** O que cada osso mostrou no último quadro, e a foto disso na hora da emenda. */
        private final Map<String, float[]> last = new HashMap<>();
        private Map<String, float[]> from = Map.of();

        Controller(AbstractClientPlayer player) {
            super(player, (controller, data, setter) -> PlayState.STOP);
        }

        /** Troca de golpe sem voltar ao descanso: parte do que está na tela. */
        void beginChain() {
            from = new HashMap<>(last);
        }

        @Override
        public void process(AnimationData data) {
            float partial = data.getPartialTick();
            float[] tw = timing(player, partial);
            if (tw != null) {
                this.startAnimFrom = tw[0] - this.tick - partial;
                this.weight = tw[1];
                this.chain = tw[2];
            }
            super.process(data);
        }

        @Override
        public PlayerAnimBone get3DTransformRaw(PlayerAnimBone bone) {
            float rx0 = bone.rotX, ry0 = bone.rotY, rz0 = bone.rotZ;
            float px0 = bone.positionX, py0 = bone.positionY, pz0 = bone.positionZ;
            super.get3DTransformRaw(bone);
            if (weight < 0.999F) {
                blend(bone, rx0, ry0, rz0, weight);
                bone.positionX = Mth.lerp(weight, px0, bone.positionX);
                bone.positionY = Mth.lerp(weight, py0, bone.positionY);
                bone.positionZ = Mth.lerp(weight, pz0, bone.positionZ);
            }
            float[] f = chain < 0.999F ? from.get(bone.getName()) : null;
            if (f != null) {
                blend(bone, f[0], f[1], f[2], chain);
                bone.positionX = Mth.lerp(chain, f[3], bone.positionX);
                bone.positionY = Mth.lerp(chain, f[4], bone.positionY);
                bone.positionZ = Mth.lerp(chain, f[5], bone.positionZ);
            }
            last.put(bone.getName(), new float[] {bone.rotX, bone.rotY, bone.rotZ,
                    bone.positionX, bone.positionY, bone.positionZ});
            return bone;
        }

        /** Mistura o giro do osso, de (x, y, z) para o que ele tem agora. */
        private static void blend(PlayerAnimBone bone, float x, float y, float z, float w) {
            if (!bone.getName().endsWith("_item")) {
                bone.rotX = turn(x, bone.rotX, w);
                bone.rotY = turn(y, bone.rotY, w);
                bone.rotZ = turn(z, bone.rotZ, w);
                return;
            }
            // o item pode ter meia volta a desfazer (o machado vira o gume no golpe): ângulo por ângulo a ponta
            // sairia do lugar, então vai pelo giro inteiro. A biblioteca gira o item em Rz(-y) Ry(-z) Rx(-x)
            Quaternionf q = new Quaternionf().rotationZYX(-y, -z, -x)
                    .slerp(new Quaternionf().rotationZYX(-bone.rotY, -bone.rotZ, -bone.rotX), w);
            Vector3f e = q.getEulerAnglesZYX(new Vector3f());
            bone.rotX = -e.x;
            bone.rotY = -e.z;
            bone.rotZ = -e.y;
        }

        private static float turn(float from, float to, float w) {
            return from + Mth.wrapDegrees((to - from) * Mth.RAD_TO_DEG) * Mth.DEG_TO_RAD * w;
        }
    }

    /** Canhoto: a animação é escrita para destro. */
    private static final class Mirror extends MirrorModifier {
        private final Player player;

        Mirror(Player player) {
            this.player = player;
        }

        @Override
        public PlayerAnimBone get3DTransform(PlayerAnimBone bone) {
            this.enabled = player.getMainArm() == HumanoidArm.LEFT;
            return super.get3DTransform(bone);
        }
    }

    @Nullable
    private static Controller controller(AbstractClientPlayer player) {
        try {
            return PlayerAnimationAccess.getPlayerAnimationLayer(player, LAYER) instanceof Controller c ? c : null;
        } catch (IllegalArgumentException e) {
            return null;
        }
    }

    // --- Uma vez por tick: que animação cada um toca ---

    public static void onClientTick(ClientTickEvent.Post event) {
        Minecraft mc = Minecraft.getInstance();
        if (mc.level == null) {
            STATES.clear();
            return;
        }
        long now = mc.level.getGameTime();
        for (AbstractClientPlayer player : mc.level.players()) {
            Track want = wanted(player, now);
            State st = STATES.get(player.getId());
            if (want == null && st == null) {
                continue;
            }
            if (st == null) {
                st = new State();
                STATES.put(player.getId(), st);
            }
            Controller c = controller(player);
            if (c == null) {
                continue;
            }
            update(c, st, want, now);
        }
        STATES.keySet().removeIf(id -> mc.level.getEntity(id) == null);
    }

    private static void update(Controller c, State st, @Nullable Track want, long now) {
        Track cur = st.track;
        if (want != null && !PlayerAnimResources.hasAnimation(want.anim)) {
            if (MISSING.add(want.anim)) {
                OldStories.LOGGER.warn("Corpo a corpo: animação {} não existe (assets/{}/player_animations)",
                        want.anim, want.anim.getNamespace());
            }
            want = null;
        }
        if (want != null && (cur == null || !cur.key.equals(want.key))) {
            boolean playing = (cur != null || st.fadeOutStart >= 0) && c.isActive();
            if (playing) {
                c.beginChain();
            }
            c.triggerAnimation(want.anim);
            st.track = new Track(want.key, want.anim, want.w0, want.a0, want.r0, want.w, want.a, want.r, want.charge,
                    want.start, !playing);
            st.track.move = want.move;
            st.track.family = want.family;
            st.track.skill = want.skill;
            st.chained = playing;
            st.fadeOutStart = -1;
            st.heldTicks = Float.NaN;
            st.since = now;
            return;
        }
        if (want != null) {
            return;
        }
        if (cur != null) {
            // acabou (ou foi cancelado): segura o último quadro e sai
            st.heldTicks = lastTicks(c);
            st.fadeOutStart = now;
            st.track = null;
            return;
        }
        if (st.fadeOutStart >= 0 && now - st.fadeOutStart >= FADE_OUT) {
            c.stop();
            st.fadeOutStart = -1;
            st.heldTicks = Float.NaN;
        }
    }

    private static float lastTicks(Controller c) {
        return c.getAnimationTicks();
    }

    /** O golpe ou a carga que o jogador está fazendo agora, ou null. */
    @Nullable
    private static Track wanted(Player player, long now) {
        Minecraft mc = Minecraft.getInstance();
        ClientDash.Playing skill = ClientDash.playing(player.getId());
        if (skill != null && !strikesAfter(player, skill)) {
            return skillTrack(player, skill);
        }
        if (player == mc.player) {
            MeleeMachine m = ClientMelee.MACHINE;
            MeleeMachine.Swing s = m.swing();
            if (s != null) {
                return swingTrack("s" + s.serial(), s.familyId(), s.index(), s.windup(), s.active(), s.recover(), now);
            }
            if (m.chargeShown()) {
                ResourceLocation family = WeaponFamilies.current(player);
                return family == null ? null : chargeTrack(family, now);
            }
            return null;
        }
        ClientMelee.Remote r = ClientMelee.remote(player.getId());
        if (r == null) {
            return null;
        }
        if (r.state() == MeleeAnimPayload.CHARGE) {
            return chargeTrack(r.family(), r.start());
        }
        return swingTrack("r" + r.start() + ":" + r.index(), r.family(), r.index(), r.windup(), r.active(),
                r.recover(), r.start());
    }

    /** Um golpe comum começou depois da skill: ele manda (a recuperação dela já acabou). */
    private static boolean strikesAfter(Player player, ClientDash.Playing skill) {
        if (player == Minecraft.getInstance().player) {
            return ClientMelee.MACHINE.swing() != null;
        }
        ClientMelee.Remote r = ClientMelee.remote(player.getId());
        return r != null && r.start() > skill.start;
    }

    private static Track skillTrack(Player player, ClientDash.Playing skill) {
        // "charge" = o tempo é o da animação, sem fases para esticar
        Track t = new Track("k" + System.identityHashCode(skill), skill.anim.id(), 0, 0, 0, skill.strikeAt, 2, 1, true,
                skill.start, false);
        t.skill = skill;
        WeaponFamily family = skill.range > 0F ? WeaponFamilies.get(WeaponFamilies.current(player)) : null;
        if (family != null) {
            t.family = family;
            t.move = skill.move != null ? skill.move : MeleeTrails.skillMove(family, skill.strikeAt, skill.range, skill.angle);
        }
        return t;
    }

    @Nullable
    private static Track swingTrack(String key, ResourceLocation family, int index, int w, int a, int r, long start) {
        WeaponFamily f = WeaponFamilies.get(family);
        WeaponFamily.Move move = f == null ? null : f.move(index);
        if (move == null) {
            return null;
        }
        String name = family.getPath() + (index < 0 ? "_heavy" : "_" + (index + 1));
        ResourceLocation anim = ResourceLocation.fromNamespaceAndPath(family.getNamespace(), name);
        Track t = new Track(key + ":" + name, anim, move.windup(), move.active(), move.recover(), w, a, r, false, start,
                false);
        t.move = move;
        t.family = f;
        return t;
    }

    private static Track chargeTrack(ResourceLocation family, long start) {
        String name = family.getPath() + "_charge";
        ResourceLocation anim = ResourceLocation.fromNamespaceAndPath(family.getNamespace(), name);
        return new Track("c:" + name, anim, 0, 0, 0, 1, 1, 1, true, start, false);
    }

    // --- Uma vez por quadro: o tempo e o peso ---

    /** {tempo da animação em ticks, peso, emenda}, ou null para deixar a biblioteca contar. */
    @Nullable
    static float[] timing(Player player, float partial) {
        State st = STATES.get(player.getId());
        Minecraft mc = Minecraft.getInstance();
        if (st == null || mc.level == null) {
            return null;
        }
        long now = mc.level.getGameTime();
        Track t = st.track;
        if (t != null) {
            float e = elapsed(player, t, now, partial);
            float since = now - st.since + partial + 1F;
            float weight = t.fromRest ? Math.min(1F, since / FADE_IN) : 1F;
            float chain = st.chained ? Math.min(1F, since / CHAIN_FADE) : 1F;
            return new float[] {t.animTicks(e), weight, chain};
        }
        if (st.fadeOutStart >= 0 && !Float.isNaN(st.heldTicks)) {
            float k = (now - st.fadeOutStart + partial) / FADE_OUT;
            return new float[] {st.heldTicks, Math.max(0F, 1F - k), 1F};
        }
        return null;
    }

    private static float elapsed(Player player, Track t, long now, float partial) {
        if (t.skill != null) {
            return t.skill.elapsed(now, partial);
        }
        Minecraft mc = Minecraft.getInstance();
        if (player == mc.player) {
            if (t.charge) {
                MeleeMachine m = ClientMelee.MACHINE;
                return m.heldTicks() - MeleeRules.get().chargeGraceTicks() + partial;
            }
            float e = ClientMelee.localElapsed(partial);
            return e < 0F ? 0F : e;
        }
        return now - t.start + partial;
    }

    /**
     * O golpe que o jogador está fazendo agora, no relógio da animação (o mesmo da pose na tela): o rastro grava só no
     * ativo e lê a forma dele. {@code elapsed} em ticks desde o começo do preparo; {@code w}, {@code a}, {@code r} as
     * fases reais (com a velocidade de ataque).
     */
    public record SwingNow(WeaponFamily family, WeaponFamily.Move move, float elapsed, int w, int a, int r,
                           @Nullable com.oldstories.combat.melee.SkillAnim.Sweep sweep) {}

    @Nullable
    public static SwingNow swingNow(Player player, float partial) {
        State st = STATES.get(player.getId());
        Minecraft mc = Minecraft.getInstance();
        if (st == null || mc.level == null || st.track == null || st.track.charge && st.track.skill == null
                || st.track.move == null || st.track.family == null) {
            return null;
        }
        Track t = st.track;
        int w = t.skill != null ? t.skill.strikeAt : t.w;
        int a = t.skill != null ? t.move.active() : t.a;
        return new SwingNow(t.family, t.move, elapsed(player, t, mc.level.getGameTime(), partial), w, a, t.r,
                t.skill == null ? null : t.skill.anim.sweep().orElse(null));
    }

    public static void reset() {
        STATES.clear();
    }
}
