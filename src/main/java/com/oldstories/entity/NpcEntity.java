package com.oldstories.entity;

import com.oldstories.dialogue.DialogueManager;
import com.oldstories.npc.NpcDefinition;
import com.oldstories.npc.NpcManager;

import net.minecraft.ChatFormatting;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.network.chat.Component;
import net.minecraft.network.chat.MutableComponent;
import net.minecraft.network.syncher.EntityDataAccessor;
import net.minecraft.network.syncher.EntityDataSerializers;
import net.minecraft.network.syncher.SynchedEntityData;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.tags.DamageTypeTags;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.InteractionResult;
import net.minecraft.world.damagesource.DamageSource;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.Mob;
import net.minecraft.world.entity.PathfinderMob;
import net.minecraft.world.entity.ai.attributes.AttributeSupplier;
import net.minecraft.world.entity.ai.attributes.Attributes;
import net.minecraft.world.entity.ai.goal.LookAtPlayerGoal;
import net.minecraft.world.entity.ai.goal.RandomLookAroundGoal;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.level.Level;

/**
 * NPC fixo: não anda, não leva dano, não é empurrado. Clique direito abre o diálogo.
 * Diferente dos mobs, fica salvo no mundo (guarda só o id da definição).
 */
public class NpcEntity extends PathfinderMob implements TexturedHumanoid {
    private static final EntityDataAccessor<String> DATA_TEXTURE =
            SynchedEntityData.defineId(NpcEntity.class, EntityDataSerializers.STRING);
    /** A cada quantos ticks nome e aparência são relidos da definição (pega mudanças do /reload). */
    private static final int REFRESH_INTERVAL_TICKS = 100;

    private ResourceLocation npcId;
    /** Colocado pelo NpcManager (definição com "position"), não por um GM. */
    private boolean managed;

    public NpcEntity(EntityType<? extends NpcEntity> type, Level level) {
        super(type, level);
    }

    public static AttributeSupplier.Builder createAttributes() {
        return Mob.createMobAttributes()
                .add(Attributes.MAX_HEALTH, 20)
                .add(Attributes.MOVEMENT_SPEED, 0);
    }

    @Override
    protected void defineSynchedData(SynchedEntityData.Builder builder) {
        super.defineSynchedData(builder);
        builder.define(DATA_TEXTURE, DEFAULT_TEXTURE);
    }

    @Override
    protected void registerGoals() {
        goalSelector.addGoal(1, new LookAtPlayerGoal(this, Player.class, 8F));
        goalSelector.addGoal(2, new RandomLookAroundGoal(this));
    }

    /** Conversando, ele olha para quem fala com ele: passa por cima dos objetivos, que sorteiam para onde olhar. */
    @Override
    protected void customServerAiStep() {
        super.customServerAiStep();
        Player talker = DialogueManager.talker(this);
        if (talker != null) {
            getLookControl().setLookAt(talker, 30F, 30F);
        }
    }

    public void setNpcId(ResourceLocation npcId) {
        this.npcId = npcId;
        refreshFromDefinition();
    }

    public ResourceLocation getNpcId() {
        return npcId;
    }

    public boolean isManaged() {
        return managed;
    }

    public void setManaged(boolean managed) {
        this.managed = managed;
    }

    public NpcDefinition getDefinition() {
        return NpcDefinition.get(npcId);
    }

    /** Nome com título (ex.: "Aldric · Capitão da Guarda") e textura, a partir da definição. */
    private void refreshFromDefinition() {
        if (npcId == null) {
            return;
        }
        NpcDefinition definition = getDefinition();
        if (definition == null) {
            return;
        }
        MutableComponent name = Component.literal(definition.name()).withStyle(ChatFormatting.GOLD);
        definition.title().ifPresent(title ->
                name.append(Component.literal(" · " + title).withStyle(ChatFormatting.GRAY)));
        setCustomName(name);
        setCustomNameVisible(true);
        entityData.set(DATA_TEXTURE, definition.texture().toString());
    }

    @Override
    public void aiStep() {
        super.aiStep();
        if (!level().isClientSide() && tickCount % REFRESH_INTERVAL_TICKS == 0) {
            if (managed && !stillWanted()) {
                discard();
                return;
            }
            refreshFromDefinition();
        }
    }

    /** NPC gerenciado: a definição ainda existe, tem posição, não foi aposentada e ele está no lugar dela. */
    private boolean stillWanted() {
        NpcDefinition definition = getDefinition();
        if (definition == null || definition.retired() || definition.position().isEmpty()) {
            return false;
        }
        NpcDefinition.Position position = definition.position().get();
        if (!level().dimension().location().equals(position.dimension())) {
            return false;
        }
        return distanceToSqr(position.x(), position.y(), position.z()) <= NpcManager.MAX_DRIFT * NpcManager.MAX_DRIFT;
    }

    /** Nome sem formatação, para usar nos textos do diálogo (%npc%). */
    public String getPlainName() {
        NpcDefinition definition = getDefinition();
        return definition != null ? definition.name() : "?";
    }

    // --- Interação ---

    @Override
    protected InteractionResult mobInteract(Player player, InteractionHand hand) {
        if (hand != InteractionHand.MAIN_HAND) {
            return InteractionResult.PASS;
        }
        if (player instanceof ServerPlayer serverPlayer) {
            DialogueManager.open(serverPlayer, this);
        }
        return InteractionResult.sidedSuccess(level().isClientSide());
    }

    // --- NPC fixo: sem dano, sem empurrão, sem sumir ---

    /** Só o que ignora invulnerabilidade (ex.: /kill) afeta o NPC. */
    @Override
    public boolean isInvulnerableTo(DamageSource source) {
        return !source.is(DamageTypeTags.BYPASSES_INVULNERABILITY);
    }

    @Override
    public boolean isPushable() {
        return false;
    }

    @Override
    protected void doPush(Entity entity) {
    }

    @Override
    public boolean canBeLeashed() {
        return false;
    }

    @Override
    public boolean removeWhenFarAway(double distanceToClosestPlayer) {
        return false;
    }

    @Override
    public String getTexture() {
        return entityData.get(DATA_TEXTURE);
    }

    // --- Salvamento ---

    @Override
    public void addAdditionalSaveData(CompoundTag tag) {
        super.addAdditionalSaveData(tag);
        if (npcId != null) {
            tag.putString("npc_id", npcId.toString());
        }
        if (managed) {
            tag.putBoolean("managed", true);
        }
    }

    @Override
    public void readAdditionalSaveData(CompoundTag tag) {
        super.readAdditionalSaveData(tag);
        managed = tag.getBoolean("managed");
        if (tag.contains("npc_id")) {
            npcId = ResourceLocation.tryParse(tag.getString("npc_id"));
            // A textura não é salva; aplica já ao carregar, senão o NPC aparece com a textura
            // padrão (zumbi) até o próximo refresh periódico.
            refreshFromDefinition();
        }
    }
}
