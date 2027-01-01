package com.oldstories.smithing;

import java.util.HashMap;
import java.util.Map;
import java.util.Optional;
import java.util.UUID;

import javax.annotation.Nullable;

import com.oldstories.OldStories;
import com.oldstories.block.AnvilBlock;
import com.oldstories.block.AnvilBlockEntity;
import com.oldstories.block.ForgeHearthBlockEntity;
import com.oldstories.equipment.EquipmentState;
import com.oldstories.equipment.RefineRules;
import com.oldstories.equipment.Refining;
import com.oldstories.network.AnvilBenchPayload;
import com.oldstories.network.OpenRefinePayload;
import com.oldstories.network.RefineActionPayload;
import com.oldstories.network.RefineResultPayload;
import com.oldstories.player.MainInventory;
import com.oldstories.player.Places;
import com.oldstories.player.PlayerStatsManager;
import com.oldstories.registry.ModDataComponents;

import net.minecraft.core.BlockPos;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.sounds.SoundEvent;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.sounds.SoundSource;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.ItemInteractionResult;
import net.minecraft.world.entity.player.Inventory;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.level.Level;
import net.minecraft.world.phys.Vec3;
import net.neoforged.neoforge.network.PacketDistributor;

/**
 * A Têmpera de Corisco (docs/REFINO.md 4): o jogador ferreiro refina na bigorna da oficina, sem moedas, e as três batidas dele somam chance.
 *
 * <ul>
 * <li>a arma pronta que se põe na bigorna tem dono, que pode ser outro jogador, e <b>sempre volta para ele</b>: no clique dele, quando o
 * ferreiro a tira, ou quando o ferreiro fecha a bancada e a arma é dele mesmo. Com o dono fora do jogo ela espera em {@link AnvilKeep};
 * <li>o martelo nela (ou na bigorna vazia, com uma arma na mochila) abre a bancada do refino;
 * <li>o custo sai na primeira batida. Cada nota vem do cliente, como na passada ({@link Forging}); a que não vier conta como errada. Na
 * terceira, o servidor sorteia com as mesmas regras do NPC ({@link Refining}).
 * </ul>
 */
public final class Tempering {
    private Tempering() {}

    private static final double MAX_DISTANCE = 8.0;
    /** A espera por uma nota atrasada pela rede, em ticks. */
    private static final int NET_SLACK = 40;

    /** Quem está com a bancada da bigorna aberta, e qual bigorna. */
    private static final Map<UUID, BlockPos> OPEN = new HashMap<>();

    // --- A bigorna ---

    /**
     * Um clique na bigorna que é assunto de arma pronta: pôr, tirar ou bater. Null se não é (a peça da oficina segue o caminho dela).
     * O cliente só adivinha que houve um clique.
     */
    @Nullable
    static ItemInteractionResult click(ItemStack stack, boolean hammer, Level level, BlockPos pos, AnvilBlockEntity anvil, Player player) {
        boolean guest = Refining.fits(anvil.piece());
        boolean lays = anvil.piece().isEmpty() && Refining.fits(stack);
        boolean empty = anvil.piece().isEmpty() && hammer && Workshop.held(Workshop.anyTongs(player)).isEmpty() && firstPiece(player) >= 0;
        if (!guest && !lays && !empty || Workshop.coreFor(level, pos) == null) {
            return null;
        }
        if (level.isClientSide()) {
            return ItemInteractionResult.SUCCESS;
        }
        ServerPlayer sp = (ServerPlayer) player;
        if (SmithingSessions.busy(sp) || SmithingSessions.working(level, pos)) {
            return ItemInteractionResult.CONSUME;
        }
        if (hammer) {
            open(sp, pos, anvil);
        } else if (lays) {
            layFromHand(sp, stack, pos, anvil);
        } else if (sp.getUUID().equals(anvil.owner()) || Workshop.claimAt(sp, pos) != null) {
            giveBack((ServerLevel) level, pos, anvil);
        }
        return ItemInteractionResult.CONSUME;
    }

    /** O ferreiro põe a arma dele; quem não é ferreiro também põe, se há um trabalhando ali. */
    private static void layFromHand(ServerPlayer player, ItemStack stack, BlockPos pos, AnvilBlockEntity anvil) {
        ForgeHearthBlockEntity core = Workshop.coreFor(player.level(), pos);
        Workshop.Denial denied = Workshop.denial(player, core);
        if (denied == null) {
            Workshop.claim(player, core);                         // entra no modo oficina antes: ele troca os lugares da hotbar
        } else if (core.user() == null || core.user().equals(player.getUUID())) {
            denied.tell(player, pos);
            return;
        }
        Inventory inventory = player.getInventory();
        for (int i = 0; i <= Places.OFF_HAND; i++) {
            if (inventory.getItem(i) == stack) {
                lay(player, pos, anvil, i);
                return;
            }
        }
    }

    private static void lay(ServerPlayer player, BlockPos pos, AnvilBlockEntity anvil, int slot) {
        ItemStack stack = player.getInventory().getItem(slot);
        player.getInventory().setItem(slot, ItemStack.EMPTY);
        player.getInventory().setChanged();
        anvil.lay(stack, player.getUUID(), slot);
        PlayerStatsManager.refresh(player);
        player.level().playSound(null, pos, SoundEvents.ANVIL_HIT, SoundSource.BLOCKS, 0.25F, 1.2F);
    }

    /** A arma volta para o dono, esteja ele onde estiver; a bigorna fica livre. */
    public static void giveBack(ServerLevel level, BlockPos pos, AnvilBlockEntity anvil) {
        UUID owner = anvil.owner();
        ItemStack piece = anvil.piece();
        int from = anvil.from();
        if (owner == null || piece.isEmpty()) {
            return;
        }
        anvil.setPiece(ItemStack.EMPTY);
        ServerPlayer player = level.getServer().getPlayerList().getPlayer(owner);
        if (player != null && player.isAlive()) {
            Places.giveBack(player, piece, from);
            PlayerStatsManager.refresh(player);
        } else {
            AnvilKeep.get(level.getServer()).add(owner, piece);
        }
        level.playSound(null, pos, SoundEvents.ITEM_PICKUP, SoundSource.BLOCKS, 0.3F, 0.9F);
    }

    /** O que esperava por ele enquanto esteve fora. */
    public static void deliver(ServerPlayer player) {
        for (ItemStack stack : AnvilKeep.get(player.server).take(player.getUUID())) {
            Places.giveBack(player, stack, -1);
        }
    }

    // --- A bancada ---

    private static void open(ServerPlayer player, BlockPos pos, AnvilBlockEntity anvil) {
        if (Workshop.claimAt(player, pos) == null) {
            return;
        }
        if (anvil.piece().isEmpty() && firstPiece(player) >= 0) {
            lay(player, pos, anvil, firstPiece(player));          // bigorna vazia: a primeira arma que ele tem já vai para lá
        }
        OPEN.put(player.getUUID(), pos.immutable());
        PacketDistributor.sendToPlayer(player, new OpenRefinePayload(Refining.NO_NPC, Optional.of(pos.immutable()), widen(player, anvil.piece())));
    }

    private static float widen(ServerPlayer player, ItemStack piece) {
        RefineRules rules = RefineRules.of(piece);
        return rules == null || rules.smith().isEmpty() ? 1F : 1F + rules.smith().get().dexWindow() * Math.max(0, Smithing.dexterity(player) - 1);
    }

    /** Da tela: pôr na bigorna a peça de um lugar da mochila (a que estava lá volta ao dono), ou fechar. */
    public static void bench(ServerPlayer player, int slot) {
        AnvilBlockEntity anvil = anvil(player);
        if (slot == AnvilBenchPayload.CLOSED) {
            BlockPos pos = OPEN.remove(player.getUUID());
            if (anvil != null && player.getUUID().equals(anvil.owner()) && player.isAlive() && !SmithingSessions.working(player.level(), pos)) {
                giveBack(player.serverLevel(), pos, anvil);
            }
            return;
        }
        if (anvil == null || slot < 0 || slot > Places.OFF_HAND || SmithingSessions.busy(player) || player.isUsingItem()
                || !Refining.fits(player.getInventory().getItem(slot)) || !anvil.piece().isEmpty() && anvil.owner() == null) {
            return;
        }
        ItemStack chosen = player.getInventory().getItem(slot);
        giveBack(player.serverLevel(), anvil.getBlockPos(), anvil);
        if (player.getInventory().getItem(slot) == chosen) {
            lay(player, anvil.getBlockPos(), anvil, slot);
        }
    }

    /** A bigorna da bancada aberta deste jogador, se ele continua perto dela. */
    @Nullable
    private static AnvilBlockEntity anvil(ServerPlayer player) {
        BlockPos pos = OPEN.get(player.getUUID());
        return pos != null && player.isAlive() && player.distanceToSqr(Vec3.atCenterOf(pos)) <= MAX_DISTANCE * MAX_DISTANCE
                && player.level().getBlockEntity(pos) instanceof AnvilBlockEntity anvil ? anvil : null;
    }

    // --- Bater ---

    /** As três batidas em andamento, com o que já foi pago. */
    private static final class Pass extends SmithingSessions.Session {
        final ItemStack piece;
        final RefineRules rules;
        final RefineRules.Smith smith;
        final RefineRules.Rank rank;
        final boolean guarded;
        final Float[] scores = new Float[RefineRules.Smith.STRIKES];
        boolean told;

        Pass(ServerPlayer player, BlockPos pos, ItemStack piece, RefineRules rules, RefineRules.Rank rank, boolean guarded) {
            super(player, pos);
            this.piece = piece;
            this.rules = rules;
            this.smith = rules.smith().orElseThrow();
            this.rank = rank;
            this.guarded = guarded;
        }

        boolean done() {
            for (Float score : scores) {
                if (score == null) {
                    return false;
                }
            }
            return true;
        }

        @Override
        protected boolean tick(ServerPlayer player) {
            if ((elapsed(player) - NET_SLACK) * 50L <= smith.beat(scores.length - 1) + smith.badMs()) {
                return true;
            }
            resolve(player, this);
            return false;
        }

        @Override
        protected void abandon(ServerPlayer player) {
            resolve(player, this);
        }
    }

    /** O botão da bancada, com a peça na bigorna: paga e abre as batidas, ou conserta a quebrada. */
    public static void act(ServerPlayer player, RefineActionPayload action) {
        AnvilBlockEntity anvil = anvil(player);
        if (anvil == null || SmithingSessions.busy(player) || SmithingSessions.working(player.level(), anvil.getBlockPos())) {
            return;
        }
        ItemStack piece = anvil.piece();
        EquipmentState state = EquipmentState.of(piece);
        RefineRules rules = RefineRules.of(piece);
        if (rules == null || rules.smith().isEmpty() || state.refine() != action.level() || state.broken() != action.mend()) {
            return;
        }
        if (action.mend()) {
            int spare = Refining.spare(player, piece, Refining.ANVIL);
            if (spare >= 0) {
                player.getInventory().setItem(spare, ItemStack.EMPTY);
                finish(player, anvil, state, Refining.Outcome.MENDED, 50F, 100F);
            }
            return;
        }
        RefineRules.Rank rank = rules.smith().get().rank(Smithing.level(player));
        RefineRules.Step step = rules.next(state.refine());
        if (rank == null || step == null || rank.to() <= state.refine()
                || !Refining.pay(player, rules, step, state.refine() + 1, action.protect(), 0)) {
            return;
        }
        PlayerStatsManager.sync(player);
        SmithingSessions.open(player, new Pass(player, anvil.getBlockPos(), piece, rules, rank, action.protect()));
    }

    /** Uma nota do cliente. Devolve false se não é desta passada. */
    public static boolean strike(ServerPlayer player, int index, Forging.Judgment judgment) {
        if (!(SmithingSessions.get(player) instanceof Pass pass)) {
            return false;
        }
        if (index < 0 || index >= pass.scores.length || pass.scores[index] != null) {
            return true;
        }
        pass.scores[index] = judgment.score;
        if (judgment.score > 0F) {
            player.swing(InteractionHand.MAIN_HAND, true);
            heard(player, pass.pos, "strike");
            sparks(player, pass.pos, 4 + Math.round(10 * judgment.score));
        }
        if (pass.done()) {
            resolve(player, pass);
            SmithingSessions.close(player);
        }
        return true;
    }

    private static void resolve(ServerPlayer player, Pass pass) {
        if (pass.told || !(player.server.getLevel(pass.dimension) instanceof ServerLevel level)
                || !(level.getBlockEntity(pass.pos) instanceof AnvilBlockEntity anvil) || anvil.piece() != pass.piece) {
            return;
        }
        pass.told = true;
        float sum = 0F;
        for (Float score : pass.scores) {
            sum += score == null ? 0F : score;
        }
        EquipmentState state = EquipmentState.of(pass.piece);
        RefineRules.Step step = pass.rules.next(state.refine());
        float chance = Math.min(100F, step.chance() + pass.rank.bonus() * sum / pass.scores.length);
        float roll = Refining.roll(player);
        Smithing.xp(player, pass.smith.xp() * (state.refine() + 1));
        finish(player, anvil, state, Refining.outcome(roll, chance, step, pass.guarded), roll, chance);
    }

    private static void finish(ServerPlayer player, AnvilBlockEntity anvil, EquipmentState before, Refining.Outcome outcome, float roll, float chance) {
        EquipmentState after = Refining.after(before, outcome);
        ItemStack piece = anvil.piece().copy();
        piece.set(ModDataComponents.EQUIPMENT_STATE.get(), after);
        anvil.rework(piece);
        heard(player, anvil.getBlockPos(), switch (outcome) {
            case UP -> "up";
            case KEPT -> "fail";
            case DROPPED -> "drop";
            case BROKE -> "break";
            case SAVED -> "saved";
            case MENDED -> "mend";
        });
        sparks(player, anvil.getBlockPos(), outcome == Refining.Outcome.UP || outcome == Refining.Outcome.MENDED ? 30 : 6);
        PlayerStatsManager.sync(player);
        PacketDistributor.sendToPlayer(player, new RefineResultPayload(Refining.ANVIL, outcome, roll, chance, before.refine(), after.refine()));
        if (!OPEN.containsKey(player.getUUID()) && player.getUUID().equals(anvil.owner()) && player.isAlive()) {
            giveBack(player.serverLevel(), anvil.getBlockPos(), anvil);      // fechou a tela no meio: a arma dele não fica esquecida ali
        }
    }

    /** Quem está em volta ouve; o ferreiro já ouve pela tela. */
    private static void heard(ServerPlayer smith, BlockPos pos, String kind) {
        SoundEvent sound = SoundEvent.createVariableRangeEvent(ResourceLocation.fromNamespaceAndPath(OldStories.MODID, "fx.refine_" + kind));
        smith.level().playSound(smith, pos, sound, SoundSource.BLOCKS, 0.9F, 0.95F + smith.getRandom().nextFloat() * 0.1F);
    }

    private static void sparks(ServerPlayer smith, BlockPos pos, int count) {
        if (smith.level() instanceof ServerLevel level && level.getBlockState(pos).getBlock() instanceof AnvilBlock block) {
            Vec3 at = block.slotPosition(pos, level.getBlockState(pos));
            level.sendParticles(ParticleTypes.ELECTRIC_SPARK, at.x, at.y + 0.1, at.z, count, 0.12, 0.04, 0.12, 0.25);
        }
    }

    // --- O próximo passo da oficina ---

    /** O jogador alcança o próximo nível desta peça e tem o minério dele. */
    static boolean canTry(ServerPlayer player, ItemStack stack) {
        RefineRules rules = RefineRules.of(stack);
        EquipmentState state = EquipmentState.of(stack);
        if (rules == null || rules.smith().isEmpty() || state.broken() || rules.next(state.refine()) == null) {
            return false;
        }
        RefineRules.Rank rank = rules.smith().get().rank(Smithing.level(player));
        return rank != null && rank.to() > state.refine()
                && MainInventory.count(player.getInventory(), rules.oreItem()) >= rules.next(state.refine()).ore();
    }

    /** Tem arma para refinar e nada para fundir. */
    static boolean hasWork(ServerPlayer player) {
        boolean piece = false;
        for (ItemStack stack : player.getInventory().items) {
            if (SmithMaterial.ofOre(stack) != null || SmithMaterial.ofIngot(stack) != null) {
                return false;
            }
            piece |= canTry(player, stack);
        }
        return piece;
    }

    private static int firstPiece(Player player) {
        for (int i = 0; i <= Places.OFF_HAND; i++) {
            if (Refining.fits(player.getInventory().getItem(i))) {
                return i;
            }
        }
        return -1;
    }

    // --- Limpeza ---

    /** Saiu do jogo: as batidas acabam como estão e a arma dele volta antes de o inventário ser gravado. */
    public static void forget(ServerPlayer player) {
        SmithingSessions.abandon(player);
        bench(player, AnvilBenchPayload.CLOSED);
    }

    public static void clear() {
        OPEN.clear();
    }
}
