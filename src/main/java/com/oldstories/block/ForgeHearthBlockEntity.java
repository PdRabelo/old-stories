package com.oldstories.block;

import java.util.ArrayList;
import java.util.List;
import java.util.UUID;

import org.jetbrains.annotations.Nullable;

import com.oldstories.registry.ModWorkshop;
import com.oldstories.smithing.CrucibleContents;
import com.oldstories.smithing.SmithMaterial;
import com.oldstories.smithing.Smithing;
import com.oldstories.smithing.Temperature;
import com.oldstories.smithing.Workpiece;
import com.oldstories.smithing.WorkshopConfig;
import com.oldstories.smithing.WorkshopSessions;

import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.core.HolderLookup;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.network.protocol.Packet;
import net.minecraft.network.protocol.game.ClientGamePacketListener;
import net.minecraft.network.protocol.game.ClientboundBlockEntityDataPacket;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.sounds.SoundSource;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.entity.BlockEntity;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.phys.Vec3;

/**
 * O núcleo da oficina (docs/OFICIOS_FERRARIA.md 6.1 e 6.3). Todo bloco de braseiro tem um, mas só o da <b>cabeça</b>
 * da fileira manda: o bloco sem vizinho do lado anti-horário da frente, que é a ponta {@code single}/{@code left},
 * Uma fileira emendada é um fogo só: um calor, um carvão, um dono. Cada bloco tem o <b>seu ninho</b> (revisão O5b:
 * fileira de 3 = 3 cadinhos), e a cabeça esquenta o ninho de todos com o calor da fileira.
 *
 * <ul>
 * <li><b>Decorativo até alguém mexer.</b> Posto à mão ou pela mesa, o braseiro mostra o estado do blockstate (a
 * ferraria da vila fica acesa) e não roda nada. No primeiro uso o calor e o carvão nascem do estado que ele mostra,
 * e daí em diante é simulado: o calor cai sozinho, o carvão queima e a fileira inteira troca de estado junto.
 * <li><b>Cabeça que deixou de ser cabeça</b> (alguém emendou um braseiro na ponta): o fogo e o dono passam para a
 * nova cabeça; o ninho fica no bloco. Bloco quebrado: o ninho dele cai no chão.
 * <li>O <b>usuário</b> (quem está no modo oficina aqui) não é salvo: a sessão é que o põe e tira.
 * </ul>
 */
public class ForgeHearthBlockEntity extends BlockEntity {
    private static final int MAX_ROW = 16;
    private static final String SIMULATED = "simulated", HEAT = "heat", COAL = "coal", NEST = "nest",
            OWNER = "owner", OWNER_NAME = "owner_name";

    public enum PumpResult { OK, OUT, NO_COAL }

    private boolean simulated;
    private float heat;
    private float coal;
    private ItemStack nest = ItemStack.EMPTY;
    @Nullable private UUID owner;
    private String ownerName = "";

    @Nullable private UUID user;
    private String userName = "";

    public ForgeHearthBlockEntity(BlockPos pos, BlockState state) {
        super(ModWorkshop.HEARTH.get(), pos, state);
    }

    // --- a fileira

    /** A posição da cabeça da fileira de {@code pos}. */
    public static BlockPos headPos(Level level, BlockPos pos) {
        BlockState state = level.getBlockState(pos);
        if (!(state.getBlock() instanceof ForgeHearthBlock)) {
            return pos;
        }
        Direction facing = state.getValue(ConnectedBlock.FACING);
        Direction back = facing.getCounterClockWise();
        BlockPos at = pos;
        for (int i = 0; i < MAX_ROW; i++) {
            BlockPos next = at.relative(back);
            BlockState s = level.getBlockState(next);
            if (!(s.getBlock() instanceof ForgeHearthBlock) || s.getValue(ConnectedBlock.FACING) != facing) {
                break;
            }
            at = next;
        }
        return at;
    }

    /** O núcleo de que o braseiro em {@code pos} faz parte, ou null. */
    @Nullable
    public static ForgeHearthBlockEntity core(Level level, BlockPos pos) {
        return level.getBlockEntity(headPos(level, pos)) instanceof ForgeHearthBlockEntity core ? core : null;
    }

    /** Os blocos da fileira, da cabeça para a outra ponta. */
    public List<BlockPos> row() {
        List<BlockPos> row = new ArrayList<>();
        if (level == null) {
            return row;
        }
        BlockState state = level.getBlockState(worldPosition);
        row.add(worldPosition);
        if (!(state.getBlock() instanceof ForgeHearthBlock)) {
            return row;
        }
        Direction facing = state.getValue(ConnectedBlock.FACING);
        BlockPos at = worldPosition;
        for (int i = 1; i < MAX_ROW; i++) {
            at = at.relative(facing.getClockWise());
            BlockState s = level.getBlockState(at);
            if (!(s.getBlock() instanceof ForgeHearthBlock) || s.getValue(ConnectedBlock.FACING) != facing) {
                break;
            }
            row.add(at);
        }
        return row;
    }

    public boolean isHead() {
        return level != null && headPos(level, worldPosition).equals(worldPosition);
    }

    // --- estado

    public float heat() {
        return simulated ? heat : stateHeat();
    }

    public float coal() {
        return simulated ? coal : stateCoal();
    }

    public ItemStack nest() {
        return nest;
    }

    @Nullable
    public UUID owner() {
        return owner;
    }

    public String ownerName() {
        return ownerName;
    }

    public void setOwner(@Nullable UUID owner, String name) {
        this.owner = owner;
        this.ownerName = owner == null ? "" : name;
        setChanged();
    }

    @Nullable
    public UUID user() {
        return user;
    }

    public String userName() {
        return userName;
    }

    public void setUser(@Nullable UUID user, String name) {
        this.user = user;
        this.userName = user == null ? "" : name;
    }

    /** Põe o que está no ninho deste bloco (a fileira acorda: o fogo passa a ser simulado). */
    public void setNest(ItemStack stack) {
        ForgeHearthBlockEntity head = level == null ? null : core(level, worldPosition);
        (head == null ? this : head).activate();
        nest = stack;
        changed();
    }

    /** O ponto do ninho no mundo: centro do bloco, em cima do carvão. */
    public Vec3 nestPoint() {
        BlockState state = getBlockState();
        boolean empty = state.hasProperty(ForgeHearthBlock.COAL)
                && state.getValue(ForgeHearthBlock.COAL) == ForgeHearthBlock.Coal.EMPTY;
        return Vec3.atLowerCornerOf(worldPosition).add(0.5, (empty ? 7.0 : 8.0) / 16.0, 0.5);
    }

    /** Passa de decorativo a simulado, com o calor e o carvão que o blockstate mostra. */
    private void activate() {
        if (simulated) {
            return;
        }
        heat = stateHeat();
        coal = stateCoal();
        simulated = true;
    }

    private float stateHeat() {
        WorkshopConfig.Heat h = WorkshopConfig.get().heat();
        BlockState state = getBlockState();
        if (!state.hasProperty(ForgeHearthBlock.HEAT)) {
            return 0F;
        }
        return switch (state.getValue(ForgeHearthBlock.HEAT)) {
            case OFF -> 0F;
            case EMBER -> (h.emberFrom() + h.hotFrom()) / 2F;
            case HOT -> (h.hotFrom() + h.whiteFrom()) / 2F;
            case WHITE -> (h.whiteFrom() + 100F) / 2F;
        };
    }

    private float stateCoal() {
        WorkshopConfig.Coal c = WorkshopConfig.get().coal();
        BlockState state = getBlockState();
        if (!state.hasProperty(ForgeHearthBlock.COAL)) {
            return 0F;
        }
        return switch (state.getValue(ForgeHearthBlock.COAL)) {
            case EMPTY -> 0F;
            case LOW -> c.lowBelow() / 2F;
            case FULL -> c.max();
        };
    }

    // --- o que o jogador faz

    /** Põe um carvão; false se já está cheio. */
    public boolean addCoal() {
        activate();
        WorkshopConfig.Coal c = WorkshopConfig.get().coal();
        if (coal >= c.max() - 0.01F) {
            return false;
        }
        coal = Math.min(c.max(), coal + c.perItem());
        refreshRow();
        changed();
        return true;
    }

    public enum IgniteResult { LIT, NO_COAL, ALREADY }

    public IgniteResult ignite() {
        activate();
        WorkshopConfig.Heat h = WorkshopConfig.get().heat();
        if (coal <= 0F) {
            return IgniteResult.NO_COAL;
        }
        if (heat >= h.ignite()) {
            return IgniteResult.ALREADY;
        }
        heat = h.ignite();
        refreshRow();
        changed();
        return IgniteResult.LIT;
    }

    /**
     * Uma bombeada do fole, com a força do sopro (0..1: o quanto ele estava aberto). Fogo apagado não pega com o
     * fole; sem carvão o fole só levanta cinza.
     */
    public PumpResult pump(float strength) {
        activate();
        WorkshopConfig config = WorkshopConfig.get();
        Vec3 at = nestPoint();
        ServerLevel server = (ServerLevel) level;
        if (heat <= 0F) {
            server.sendParticles(ParticleTypes.ASH, at.x, at.y + 0.1, at.z, 12, 0.25, 0.05, 0.25, 0.02);
            return PumpResult.OUT;
        }
        if (coal <= 0F) {
            server.sendParticles(ParticleTypes.ASH, at.x, at.y + 0.1, at.z, 20, 0.25, 0.1, 0.25, 0.04);
            server.sendParticles(ParticleTypes.SMOKE, at.x, at.y + 0.1, at.z, 4, 0.2, 0.05, 0.2, 0.01);
            return PumpResult.NO_COAL;
        }
        float push = config.heat().push(strength);            // afobado rende pouco: pelo quadrado da abertura
        heat = Math.min(100F, heat + config.heat().pump() * push);
        coal = Math.max(0F, coal - config.coal().perPump() * push);
        int sparks = 1 + Math.round(push * heat / 10F);
        server.sendParticles(ParticleTypes.FLAME, at.x, at.y + 0.05, at.z, sparks, 0.18, 0.04, 0.18, 0.03);
        server.sendParticles(ParticleTypes.LAVA, at.x, at.y + 0.05, at.z, Math.max(1, sparks / 3), 0.15, 0.02,
                0.15, 0.0);
        level.playSound(null, worldPosition, SoundEvents.FIRECHARGE_USE, SoundSource.BLOCKS, 0.15F + 0.2F * push,
                1.6F + 0.3F * push);
        refreshRow();
        changed();
        return PumpResult.OK;
    }

    /** GM: põe calor e carvão (cada um null = não mexe). */
    public void gmSet(@Nullable Float newHeat, @Nullable Float newCoal) {
        activate();
        if (newHeat != null) {
            heat = Math.max(0F, Math.min(100F, newHeat));
        }
        if (newCoal != null) {
            coal = Math.max(0F, Math.min(WorkshopConfig.get().coal().max(), newCoal));
        }
        refreshRow();
        changed();
    }

    public boolean isSimulated() {
        return simulated;
    }

    // --- o tick

    public static void serverTick(Level level, BlockPos pos, BlockState state, ForgeHearthBlockEntity hearth) {
        hearth.tick((ServerLevel) level);
    }

    private void tick(ServerLevel server) {
        if (!isHead()) {
            handOver();
            return;
        }
        long time = server.getGameTime();
        if (user != null && time % 20 == 0 && !WorkshopSessions.isUsing(user, server, worldPosition)) {
            setUser(null, "");
        }
        if (!simulated) {
            return;
        }
        WorkshopConfig config = WorkshopConfig.get();
        if (heat > 0F) {
            float decay = config.heat().decayBase() + config.heat().decayPerHeat() * heat;
            if (coal <= 0F) {
                decay *= config.heat().decayWithoutCoal();
            }
            heat = Math.max(0F, heat - decay / 20F);
            coal = Math.max(0F, coal - config.coal().perMinuteLit() / 1200F);
            if (heat < config.heat().emberFrom()) {
                heat = 0F;
            }
        }
        if (time % 10 == 0) {
            for (BlockPos p : row()) {
                if (server.getBlockEntity(p) instanceof ForgeHearthBlockEntity block) {
                    block.heatNest(server, heat);
                }
            }
            refreshRow();
        }
        if (time % 40 == 0) {
            setChanged();
        }
    }

    /**
     * A peça no ninho se aproxima do calor do braseiro, na velocidade do metal dela. O cadinho cheio derrete no calor
     * de fusão e solta a escória (8.1); a peça em obra dentro da janela de trabalho recoze (a tensão cai, 7).
     */
    private void heatNest(ServerLevel server, float heat) {
        SmithMaterial material = SmithMaterial.of(nest);
        if (material == null) {
            return;
        }
        float now = Temperature.of(nest, server);
        float step = 1F - (float) Math.exp(-material.heatPerSecond() * 0.5F);
        float next = now + (heat - now) * step;
        if (Math.abs(next - now) < 0.05F && next < Temperature.COLD) {
            return;
        }
        CrucibleContents crucible = CrucibleContents.of(nest);
        float cool = material.coolPerSecond()
                * (crucible != null ? WorkshopConfig.get().smithing().crucibleCoolFactor() : 1F);
        Temperature.set(nest, server, next, cool);
        if (crucible != null && !crucible.molten() && crucible.ores() >= material.smelt().oresPerIngot()
                && next >= material.smelt().meltHeat()) {
            int slag = (int) Math.ceil(Math.max(0, 100 - crucible.averagePurity())
                    / (float) material.smelt().slagStep());
            CrucibleContents.put(nest, crucible.melt(slag));
            Vec3 at = nestPoint();
            server.sendParticles(ParticleTypes.LAVA, at.x, at.y + 0.1, at.z, 6, 0.1, 0.02, 0.1, 0.0);
            Smithing.sound(server, worldPosition, Smithing.sounds().pour(), 0.5F, 0.8F);
        }
        Workpiece piece = Workpiece.of(nest);
        if (piece != null && piece.tension() > 0F && next >= material.work().workMin()
                && next <= material.work().workMax()) {
            float tension = Math.max(0F, piece.tension() - material.work().annealPerSecond() * 0.5F);
            piece.withTension(tension, Smithing.cracks(material, tension)).put(nest);
        }
        changed();
    }

    /** Põe o estado do fogo e do carvão na fileira toda (só os blocos que mudam). */
    public void refreshRow() {
        if (level == null || !simulated) {
            return;
        }
        WorkshopConfig config = WorkshopConfig.get();
        ForgeHearthBlock.Coal coalState = coal <= 0.001F ? ForgeHearthBlock.Coal.EMPTY
                : coal < config.coal().lowBelow() ? ForgeHearthBlock.Coal.LOW : ForgeHearthBlock.Coal.FULL;
        WorkshopConfig.Heat h = config.heat();
        ForgeHearthBlock.Heat heatState = heat < h.emberFrom() ? ForgeHearthBlock.Heat.OFF
                : heat < h.hotFrom() ? ForgeHearthBlock.Heat.EMBER
                : heat < h.whiteFrom() ? ForgeHearthBlock.Heat.HOT : ForgeHearthBlock.Heat.WHITE;
        if (coalState == ForgeHearthBlock.Coal.EMPTY && heatState.ordinal() > ForgeHearthBlock.Heat.EMBER.ordinal()) {
            heatState = ForgeHearthBlock.Heat.EMBER;          // sem carvão a forja só tem o fundo de brasa
        }
        for (BlockPos p : row()) {
            BlockState s = level.getBlockState(p);
            if (s.getValue(ForgeHearthBlock.HEAT) != heatState || s.getValue(ForgeHearthBlock.COAL) != coalState) {
                level.setBlock(p, s.setValue(ForgeHearthBlock.HEAT, heatState).setValue(ForgeHearthBlock.COAL, coalState),
                        Block.UPDATE_CLIENTS);
            }
        }
    }

    /** Deixou de ser cabeça: o fogo e o dono vão para a cabeça de agora (o ninho fica neste bloco). */
    private void handOver() {
        if (!simulated && owner == null) {
            return;
        }
        ForgeHearthBlockEntity head = core(level, worldPosition);
        if (head == null || head == this) {
            return;
        }
        if (!head.simulated && simulated) {
            head.simulated = true;
            head.heat = heat;
            head.coal = coal;
        }
        if (head.owner == null && owner != null) {
            head.setOwner(owner, ownerName);
        }
        simulated = false;
        owner = null;
        ownerName = "";
        head.changed();
        changed();
    }

    private void changed() {
        setChanged();
        if (level != null) {
            level.sendBlockUpdated(worldPosition, getBlockState(), getBlockState(), Block.UPDATE_CLIENTS);
        }
    }

    // --- salvar e mandar ao cliente

    @Override
    protected void saveAdditional(CompoundTag tag, HolderLookup.Provider registries) {
        super.saveAdditional(tag, registries);
        tag.putBoolean(SIMULATED, simulated);
        tag.putFloat(HEAT, heat);
        tag.putFloat(COAL, coal);
        tag.put(NEST, nest.saveOptional(registries));      // gravado mesmo vazio: o cliente precisa saber que saiu
        if (owner != null) {
            tag.putUUID(OWNER, owner);
            tag.putString(OWNER_NAME, ownerName);
        }
    }

    @Override
    protected void loadAdditional(CompoundTag tag, HolderLookup.Provider registries) {
        super.loadAdditional(tag, registries);
        simulated = tag.getBoolean(SIMULATED);
        heat = tag.getFloat(HEAT);
        coal = tag.getFloat(COAL);
        nest = ItemStack.parseOptional(registries, tag.getCompound(NEST));
        owner = tag.hasUUID(OWNER) ? tag.getUUID(OWNER) : null;
        ownerName = tag.getString(OWNER_NAME);
    }

    @Override
    public CompoundTag getUpdateTag(HolderLookup.Provider registries) {
        return saveWithoutMetadata(registries);
    }

    @Override
    public Packet<ClientGamePacketListener> getUpdatePacket() {
        return ClientboundBlockEntityDataPacket.create(this);
    }
}
