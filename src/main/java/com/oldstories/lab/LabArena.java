package com.oldstories.lab;

import java.util.Comparator;

import net.minecraft.core.BlockPos;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.TicketType;
import net.minecraft.world.level.ChunkPos;

/**
 * Os chunks de uma arena do laboratório (achado da F3, docs/LAB_COMBATE.md 12).
 *
 * <p>Com o relógio acelerado, o servidor roda centenas de ticks por segundo, mas o carregamento de chunks roda em outras
 * threads, no tempo do relógio de parede. Um chunk que ainda não "tica entidades" congela quem está nele: o mob que
 * persegue o bot até a beira da arena para ali até o chunk ficar pronto. Cada jogador que entra ou se move pede os
 * chunks em volta dele (13 × 13 com distância de visão 6), e esses pedidos fazem fila. Por isso, com 24 bots a mais,
 * os lobos das lutas ficavam de 500 a 1000 de 2400 ticks congelados, e a contagem variava de uma rodada para outra.
 *
 * <p>O conserto: cada arena segura os seus chunks com um ticket próprio, de nível que "tica entidades" em toda a caixa,
 * e a luta só começa quando todos estão prontos. A luta também confere, a cada tick, se todos os participantes ticaram
 * (ver {@code FightRun}).
 */
public final class LabArena {
    private LabArena() {}

    private static final TicketType<ChunkPos> TICKET = TicketType.create("oldstories_lab_arena",
            Comparator.comparingLong(ChunkPos::toLong));

    /** Raio, em chunks, que cobre a caixa da arena ({@code CorpoRun.CLEAR_RADIUS} = 40 blocos → 3 chunks). */
    public static int chunkRadius(int blockRadius) {
        return (blockRadius + 15) / 16 + 1;
    }

    /** Segura os chunks da arena. O nível do ticket cai 1 por chunk de distância; "tica entidades" é ≤ 31. */
    public static void hold(ServerLevel level, BlockPos origin, int blockRadius) {
        ChunkPos center = new ChunkPos(origin);
        level.getChunkSource().addRegionTicket(TICKET, center, chunkRadius(blockRadius) + 2, center);
    }

    public static void release(ServerLevel level, BlockPos origin, int blockRadius) {
        ChunkPos center = new ChunkPos(origin);
        level.getChunkSource().removeRegionTicket(TICKET, center, chunkRadius(blockRadius) + 2, center);
    }

    /** Todos os chunks da arena carregados e ticando entidades. */
    public static boolean ready(ServerLevel level, BlockPos origin, int blockRadius) {
        ChunkPos center = new ChunkPos(origin);
        int r = chunkRadius(blockRadius);
        for (int dx = -r; dx <= r; dx++) {
            for (int dz = -r; dz <= r; dz++) {
                ChunkPos c = new ChunkPos(center.x + dx, center.z + dz);
                if (!level.isPositionEntityTicking(c.getMiddleBlockPosition(origin.getY()))) {
                    return false;
                }
            }
        }
        return true;
    }

    // --- As vagas das lutas (F3) ------------------------------------------------------------------------------

    /**
     * Uma vaga de luta: uma origem fixa, com os chunks seguros desde que a vaga foi criada (o custo do carregamento se
     * paga uma vez por servidor, não por luta). A arena de cada luta é montada na vaga livre.
     */
    public static final class Slot {
        public final int index;
        public final BlockPos origin;
        boolean busy;

        Slot(int index, BlockPos origin) {
            this.index = index;
            this.origin = origin;
        }

        public boolean busy() {
            return busy;
        }
    }

    private static final java.util.List<Slot> SLOTS = new java.util.ArrayList<>();

    /**
     * As vagas ficam longe das passadas do corpo e da medição de velocidade, a 256 blocos umas das outras, e todas
     * com x e z na mesma faixa de expoente do ponto flutuante (|x|, |z| entre 16384 e 32768): somar uma velocidade
     * à posição arredonda igual em toda vaga, e a mesma luta dá o mesmo resultado em qualquer uma (achado da F3: em
     * vagas de expoentes diferentes, cópias da mesma luta divergiam depois de 40 a 150 ticks).
     */
    private static BlockPos slotOrigin(int i) {
        return new BlockPos(16384 + 128 + 256 * (i % 32), 64, -(16384 + 128 + 256 * (i / 32)));
    }

    /** Garante pelo menos {@code n} vagas (as novas começam a carregar agora). */
    public static void ensureSlots(ServerLevel level, int n) {
        while (SLOTS.size() < n) {
            Slot slot = new Slot(SLOTS.size(), slotOrigin(SLOTS.size()));
            hold(level, slot.origin, com.oldstories.lab.corpo.CorpoRun.CLEAR_RADIUS);
            SLOTS.add(slot);
        }
    }

    public static int slotCount() {
        return SLOTS.size();
    }

    public static int readySlots(ServerLevel level) {
        int n = 0;
        for (Slot s : SLOTS) {
            if (ready(level, s.origin, com.oldstories.lab.corpo.CorpoRun.CLEAR_RADIUS)) n++;
        }
        return n;
    }

    /** Uma vaga livre e pronta ({@code wanted} >= 0 pede aquela), ou nulo. */
    @javax.annotation.Nullable
    public static Slot acquire(ServerLevel level, int wanted) {
        if (wanted >= 0) {
            ensureSlots(level, wanted + 1);
        }
        for (Slot s : SLOTS) {
            if (s.busy || wanted >= 0 && s.index != wanted) continue;
            if (ready(level, s.origin, com.oldstories.lab.corpo.CorpoRun.CLEAR_RADIUS)) {
                s.busy = true;
                return s;
            }
        }
        return null;
    }

    public static void free(Slot slot) {
        slot.busy = false;
    }

    /** A vaga cuja caixa contém a posição (as vagas ficam a 256 blocos; a caixa tem raio 40). */
    @javax.annotation.Nullable
    public static Slot slotAt(double x, double z) {
        for (Slot s : SLOTS) {
            if (Math.abs(x - s.origin.getX()) <= 48 && Math.abs(z - s.origin.getZ()) <= 48) return s;
        }
        return null;
    }

    public static void forgetSlots() {
        SLOTS.clear();
    }
}
