package com.oldstories.client.melee;

import java.util.ArrayList;
import java.util.HashMap;
import java.util.List;
import java.util.Map;

import com.oldstories.combat.melee.BoneFx;
import com.oldstories.fx.client.FxClient;
import com.oldstories.network.HeldFxPayload;

import net.minecraft.client.Minecraft;
import net.minecraft.client.multiplayer.ClientLevel;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.phys.Vec3;

/** Os efeitos em laço presos ao corpo de um jogador ({@link HeldFxPayload}): cada um dura até o servidor soltar ou o prazo. */
public final class ClientHeldFx {
    private ClientHeldFx() {}

    private record Key(int entity, String key) {}

    private record Playing(BoneFx fx, FxClient.Held held) {}

    private static final class Group {
        final List<Playing> playing = new ArrayList<>();
        long until;
    }

    private static final Map<Key, Group> GROUPS = new HashMap<>();

    public static void onHeld(HeldFxPayload p) {
        Minecraft mc = Minecraft.getInstance();
        Entity entity = mc.level == null ? null : mc.level.getEntity(p.entity());
        if (entity == null) {
            return;
        }
        Group g = GROUPS.computeIfAbsent(new Key(p.entity(), p.key()), k -> new Group());
        g.until = mc.level.getGameTime() + p.ticks();
        List<BoneFx> fresh = new ArrayList<>(p.fx());
        g.playing.removeIf(old -> {
            if (fresh.remove(old.fx)) {
                return false;                           // o mesmo, no mesmo ponto: segue sem recomeçar
            }
            old.held.release();
            return true;
        });
        for (BoneFx f : fresh) {
            FxClient.Held held = FxClient.playHeldOnBone(f.fx(), entity, f.bone(), f.at().orElse(Vec3.ZERO));
            if (held != null) {
                g.playing.add(new Playing(f, held));
            }
        }
    }

    static void tick(long now, ClientLevel level) {
        GROUPS.entrySet().removeIf(e -> {
            Group g = e.getValue();
            if (now >= g.until || level.getEntity(e.getKey().entity()) == null) {
                g.playing.forEach(p -> p.held.release());
                return true;
            }
            g.playing.removeIf(p -> {
                if (p.fx.early() <= 0 || now < g.until - p.fx.early()) {
                    return false;
                }
                p.held.release();
                return true;
            });
            return g.playing.isEmpty();
        });
    }

    static void reset() {
        GROUPS.clear();
    }
}
