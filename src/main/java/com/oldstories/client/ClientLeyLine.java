package com.oldstories.client;

import java.util.ArrayList;
import java.util.List;

import javax.annotation.Nullable;

import com.oldstories.fx.client.FxClient;
import com.oldstories.network.LeyDrawnPayload;
import com.oldstories.network.LeyLinePayload;
import com.oldstories.spell.LeyTrace;

import net.minecraft.client.Minecraft;
import net.minecraft.client.player.LocalPlayer;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.phys.Vec3;
import net.neoforged.neoforge.client.event.ClientTickEvent;
import net.neoforged.neoforge.client.event.RenderFrameEvent;
import net.neoforged.neoforge.network.PacketDistributor;

/**
 * O risco da Linha de Ley no cliente de quem conjura: depois da runa, a câmera é a pena. A cada quadro o olhar vira amostras
 * ({@link LeyTrace#RATE} por tick, repartidas entre o quadro anterior e este: uma virada rápida não pula mob), a linha é
 * refeita com os mobs onde estão e os efeitos locais a seguem. No fim, a linha vai para o servidor e fica parada na tela até a
 * dele chegar.
 */
public final class ClientLeyLine {
    private ClientLeyLine() {}

    /** Resposta que nunca veio: o desenho some depois disto. */
    private static final int GIVE_UP_TICKS = 40;

    private static long ticks;
    @Nullable private static Drawing drawing;

    private static final class Drawing {
        final LeyLinePayload start;
        final LeyTrace.Spec spec;
        final long born = ticks;
        final List<LeyTrace.Sample> samples = new ArrayList<>();
        double lastTime = -1;
        Vec3 lastEye = Vec3.ZERO;
        Vec3 lastLook = Vec3.ZERO;
        boolean sent;
        @Nullable FxClient.Held pen;
        @Nullable FxClient.Held line;

        Drawing(LeyLinePayload start, LeyTrace.Spec spec) {
            this.start = start;
            this.spec = spec;
        }

        int drawTicks() {
            return Math.max(1, start.ticks() - spec.mark());
        }
    }

    public static void onPayload(LeyLinePayload payload) {
        if (payload.spec().isPresent()) {
            drop();
            drawing = new Drawing(payload, payload.spec().get());
        } else if (drawing != null && drawing.start.id() == payload.id()) {
            drop();
        }
    }

    private static void drop() {
        if (drawing == null) {
            return;
        }
        if (drawing.pen != null) {
            drawing.pen.stop();
        }
        if (drawing.line != null) {
            drawing.line.stop();
        }
        drawing = null;
    }

    public static void onClientTick(ClientTickEvent.Post event) {
        Minecraft mc = Minecraft.getInstance();
        if (mc.isPaused()) {
            return;
        }
        ticks++;
        if (drawing != null && (mc.player == null || !mc.player.isAlive()
                || ticks - drawing.born > drawing.start.ticks() + GIVE_UP_TICKS)) {
            drop();
        }
    }

    public static void onRenderFrame(RenderFrameEvent.Pre event) {
        Minecraft mc = Minecraft.getInstance();
        Drawing d = drawing;
        LocalPlayer player = mc.player;
        if (d == null || d.sent || player == null || mc.isPaused()) {
            return;
        }
        float partial = event.getPartialTick().getGameTimeDeltaPartialTick(true);
        double time = ticks - d.born + partial - d.spec.mark();
        if (time < 0) {
            return;
        }
        Vec3 eye = player.getEyePosition(partial);
        Vec3 look = player.getViewVector(partial);
        List<LivingEntity> mobs = LeyTrace.targets(player, d.spec.range());
        if (d.lastTime < 0) {
            d.samples.add(LeyTrace.look(player, eye, look, mobs, d.spec, partial));
        } else {
            double end = Math.min(time, d.drawTicks());
            double step = Math.max(1.0E-6, time - d.lastTime);
            while (d.samples.size() / (double) LeyTrace.RATE <= end) {
                double f = Math.max(0, Math.min(1, (d.samples.size() / (double) LeyTrace.RATE - d.lastTime) / step));
                Vec3 dir = d.lastLook.lerp(look, f);
                d.samples.add(LeyTrace.look(player, d.lastEye.lerp(eye, f), dir.lengthSqr() < 1.0E-6 ? look : dir.normalize(),
                        mobs, d.spec, partial));
            }
        }
        d.lastTime = time;
        d.lastEye = eye;
        d.lastLook = look;
        if (time >= d.drawTicks()) {
            send(player, d, partial);
        } else {
            show(d, LeyTrace.line(player, d.samples, d.spec, partial).points(), look);
        }
    }

    private static void show(Drawing d, List<Vec3> points, Vec3 look) {
        if (points.isEmpty()) {
            return;
        }
        Vec3 tip = points.get(points.size() - 1);
        if (d.pen == null && d.start.pen().isPresent()) {
            d.pen = FxClient.playHeld(d.start.pen().get(), tip, look);
        }
        if (d.line == null && d.start.draw().isPresent()) {
            d.line = FxClient.playHeld(d.start.draw().get(), tip, look);
        }
        if (d.pen != null) {
            d.pen.move(tip, look);
        }
        if (d.line != null) {
            d.line.move(tip, look);
            d.line.path(points);
        }
    }

    private static void send(LocalPlayer player, Drawing d, float partial) {
        d.sent = true;
        LeyTrace.Line line = LeyTrace.finish(player, d.samples, d.spec, partial);
        List<Vec3> points = line.resampled(LeyDrawnPayload.MAX_POINTS);
        show(d, points, player.getViewVector(partial));
        if (d.pen != null) {
            d.pen.stop();                                       // a pena levanta; a linha fica até a do servidor
        }
        PacketDistributor.sendToServer(new LeyDrawnPayload(d.start.id(), points,
                line.crossed().subList(0, Math.min(LeyDrawnPayload.MAX_CROSSED, line.crossed().size()))));
    }
}
