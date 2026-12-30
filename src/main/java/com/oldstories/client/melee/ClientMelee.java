package com.oldstories.client.melee;

import java.util.HashMap;
import java.util.Map;

import javax.annotation.Nullable;

import com.oldstories.client.ClientStatsCache;
import com.oldstories.combat.melee.MeleeLunge;
import com.oldstories.combat.melee.MeleeMachine;
import com.oldstories.combat.melee.MeleeRules;
import com.oldstories.combat.melee.MeleeServer;
import com.oldstories.combat.melee.MeleeTrails;
import com.oldstories.combat.melee.ShieldBlock;
import com.oldstories.combat.melee.WeaponFamilies;
import com.oldstories.fx.client.FxClient;
import com.oldstories.network.MeleeAnimPayload;
import com.oldstories.network.MeleeHitPayload;
import com.oldstories.network.MeleeInputPayload;

import net.minecraft.client.Minecraft;
import net.minecraft.client.player.LocalPlayer;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.world.entity.player.Player;
import net.neoforged.neoforge.client.event.ClientTickEvent;
import net.neoforged.neoforge.client.event.InputEvent;
import net.neoforged.neoforge.client.event.MovementInputUpdateEvent;
import net.neoforged.neoforge.network.PacketDistributor;

/**
 * O corpo a corpo no cliente (docs/COMBATE_CORPO_A_CORPO.md): com arma de corpo a corpo na mão, o botão de ataque
 * deixa de ser o clique do jogo e alimenta a {@link MeleeMachine} local (a animação sai na hora) e a do servidor (o
 * acerto), pelos mesmos "apertou" e "soltou". Aqui também: o passo do golpe e a lentidão (o movimento é do cliente),
 * o estado dos golpes dos outros jogadores (para animar) e a pausa no impacto.
 */
public final class ClientMelee {
    private ClientMelee() {}

    static final MeleeMachine MACHINE = new MeleeMachine();

    /** O botão estava apertado no último tick (com arma na mão). */
    private static boolean wasDown;

    /** O golpe ou a carga de outro jogador, como o servidor contou. */
    record Remote(int state, ResourceLocation family, int index, int windup, int active, int recover, long start) {}

    static final Map<Integer, Remote> REMOTE = new HashMap<>();

    /** Pausa no impacto: ticks que faltam e o ponto do golpe em que a animação parou. */
    private static int hitstopLeft;
    private static float frozenElapsed;

    private static final MeleeMachine.Listener LISTENER = new MeleeMachine.Listener() {
        @Override
        public void activeTick(MeleeMachine.Swing swing, int group, int tick) {
            LocalPlayer player = Minecraft.getInstance().player;
            if (player == null || tick != 0) {
                return;
            }
            if (group == 0) {
                MeleeMachine.applyStep(player, swing.move().step());
            }
            // o rastro do próprio golpe sai aqui, no ativo da máquina local (o do servidor vai só para os outros)
            if (group == 0 || group == MeleeMachine.OFFHAND) {
                swing.family().trail().ifPresent(trail -> FxClient.playOnBoneLocal(trail.fx(), player,
                        group == 0 ? MeleeTrails.MAIN_HAND : MeleeTrails.OFF_HAND,
                        MeleeTrails.tip(swing.family(), swing.move()), player.getLookAngle()));
            }
        }

        @Override
        public void started(MeleeMachine.Swing swing) {
            hitstopLeft = 0;
            LocalPlayer player = Minecraft.getInstance().player;
            if (player != null) {
                MeleeLunge.apply(player, swing.move());                 // o puxão até o mob à frente
            }
        }
    };

    // --- Entrada e tick ---

    /** Antes do jogo ler as teclas: os cliques de ataque com arma na mão são nossos. */
    public static void onClientTickPre(ClientTickEvent.Pre event) {
        Minecraft mc = Minecraft.getInstance();
        LocalPlayer player = mc.player;
        if (player == null) {
            wasDown = false;
            return;
        }
        ClientDash.tick(player);
        ClientWindup.tick(player);
        ClientLeap.tick(player);
        ClientGrip.tick(player);
        ClientHeldFx.tick(player.level().getGameTime(), player.clientLevel);
        int clicks = 0;
        if (mc.screen == null && com.oldstories.client.ClientQuickUse.holdsTool(player)) {   // colhendo: o golpe traz a arma
            while (mc.options.keyAttack.consumeClick()) {
                clicks++;
            }
            if (clicks > 0) {
                com.oldstories.client.ClientQuickUse.takeWeapon(player);
            }
        }
        boolean holds = WeaponFamilies.holdsMelee(player);
        if (mc.screen == null && holds) {
            while (mc.options.keyAttack.consumeClick()) {
                clicks++;
            }
            boolean down = mc.options.keyAttack.isDown();
            if (!wasDown && (down || clicks > 0)) {
                send(true);
                if (!down) {
                    send(false);                       // apertou e soltou dentro do mesmo tick
                }
            } else if (wasDown && !down) {
                send(false);
            }
            wasDown = down;
        } else if (wasDown) {
            send(false);
            wasDown = false;
        }
        MACHINE.tick(new MeleeMachine.Context() {
            @Override
            public ResourceLocation familyId() {
                return WeaponFamilies.current(player);
            }

            @Override
            public float attackSpeed() {
                ResourceLocation family = familyId();
                return ClientStatsCache.stat("attack_speed")
                        + (family == null ? 0F : ClientStatsCache.stat("attack_speed_" + family.getPath()));
            }

            @Override
            public boolean canAct() {
                return MeleeServer.canAct(player) && !ClientDash.locked() && !ClientWindup.locked()
                        && !ClientLeap.locked();
            }
        }, LISTENER);
        if (hitstopLeft > 0) {
            hitstopLeft--;
        }
        if (mc.level != null && !REMOTE.isEmpty()) {
            long now = mc.level.getGameTime();
            REMOTE.values().removeIf(r -> r.state == MeleeAnimPayload.SWING
                    && now - r.start > r.windup + r.active + r.recover + 2);
        }
    }

    private static void send(boolean down) {
        if (down) {
            MACHINE.press();
        } else {
            MACHINE.release();
        }
        PacketDistributor.sendToServer(down ? MeleeInputPayload.PRESS : MeleeInputPayload.RELEASE);
    }

    /** O clique do jogo (golpe vanilla, quebrar bloco) não sai com arma de corpo a corpo na mão. */
    public static void onInteractionKey(InputEvent.InteractionKeyMappingTriggered event) {
        Player player = Minecraft.getInstance().player;
        if (event.isAttack() && player != null && WeaponFamilies.holdsMelee(player)) {
            event.setSwingHand(false);
            event.setCanceled(true);
        }
    }

    /**
     * A lentidão do golpe, da carga e do escudo (4.3 e 7.2): multiplica a entrada de movimento. O jogo ainda tira 80%
     * de quem usa item (o escudo levantado) depois deste evento, então o bloqueio compensa.
     */
    public static void onMovementInput(MovementInputUpdateEvent event) {
        Player player = event.getEntity();
        if (player != Minecraft.getInstance().player) {
            return;
        }
        ClientDash.onInput(event.getInput());
        ClientWindup.onInput(event.getInput());
        ClientLeap.onInput(event.getInput());
        float factor = MACHINE.moveFactor();
        if (player.isUsingItem() && !player.isPassenger() && ShieldBlock.isBlocking(player)) {
            factor *= MeleeRules.get().blockMove() / 0.2F;
        }
        if (factor != 1F) {
            event.getInput().forwardImpulse *= factor;
            event.getInput().leftImpulse *= factor;
        }
    }

    // --- Esquiva (seção 8) ---

    /** A esquiva pode sair (no preparo e na recuperação, como dizem as regras {@code cancel}; parado ou carregando). */
    public static boolean canDodge() {
        return MACHINE.canDodge(0) && ClientDash.canDodge() && ClientWindup.canDodge()
                && ClientLeap.canDodge();
    }

    /** Dá para beber agora: nenhum golpe, arrancada, preparo ou salto em curso (a arma sai da mão). */
    public static boolean canQuickUse() {
        return !MACHINE.busy() && !ClientDash.locked() && !ClientWindup.locked() && !ClientLeap.locked();
    }

    /** A esquiva saiu: cancela a recuperação, ou perde a carga. */
    public static void dodged() {
        MACHINE.dodged(LISTENER);
        LocalPlayer player = Minecraft.getInstance().player;
        if (player != null) {
            ClientDash.dodged(player);
            ClientWindup.dodged(player);
            ClientLeap.dodged(player);
        }
    }

    // --- Do servidor ---

    public static void onRemote(MeleeAnimPayload payload) {
        Minecraft mc = Minecraft.getInstance();
        if (mc.level == null) {
            return;
        }
        if (payload.state() == MeleeAnimPayload.STOP) {
            REMOTE.remove(payload.entity());
        } else {
            REMOTE.put(payload.entity(), new Remote(payload.state(), payload.family(), payload.index(),
                    payload.windup(), payload.active(), payload.recover(), mc.level.getGameTime()));
        }
    }

    public static void onHit(MeleeHitPayload payload) {
        MeleeRules rules = MeleeRules.get();
        int ticks = payload.heavy() ? rules.hitstopHeavy() : rules.hitstopLight();
        if (ticks > 0 && MACHINE.swing() != null) {
            hitstopLeft = ticks;
            frozenElapsed = MACHINE.swingElapsed();
        } else {
            ClientDash.hitstop(ticks);
        }
    }

    public static void reset() {
        MACHINE.cancel(MeleeMachine.NONE);
        REMOTE.clear();
        ClientDash.reset();
        ClientWindup.reset();
        ClientHeldFx.reset();
        ClientGrip.reset();
        ClientLeap.reset();
        wasDown = false;
        hitstopLeft = 0;
    }

    // --- Para a animação ---

    /** O ponto do golpe local para desenhar (congelado na pausa do impacto), ou -1 sem golpe. */
    static float localElapsed(float partial) {
        if (MACHINE.swing() == null) {
            return -1F;
        }
        if (hitstopLeft > 0) {
            return frozenElapsed;
        }
        return MACHINE.swingElapsed() + partial;
    }

    @Nullable
    static Remote remote(int entityId) {
        return REMOTE.get(entityId);
    }
}
