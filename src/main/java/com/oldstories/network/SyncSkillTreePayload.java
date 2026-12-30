package com.oldstories.network;

import java.util.ArrayList;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.Optional;

import com.oldstories.OldStories;

import net.minecraft.network.FriendlyByteBuf;
import net.minecraft.network.RegistryFriendlyByteBuf;
import net.minecraft.network.chat.Component;
import net.minecraft.network.chat.ComponentSerialization;
import net.minecraft.network.codec.StreamCodec;
import net.minecraft.network.protocol.common.custom.CustomPacketPayload;
import net.minecraft.resources.ResourceLocation;

/**
 * Servidor → cliente: a árvore de skills do jogador, pronta para a tela (docs/CLASSES_MAGO.md seção 8). O cliente não
 * lê os JSON de skill nem de árvore: cada nó já vem com nome, ícone, rank, os números de cada rank (para a dica
 * "atual → próximo"), as notas dos marcos e o motivo de não poder subir (o mesmo texto que o servidor daria).
 * Montado em {@code SkillTrees.treeView}; enviado ao entrar, a cada /reload, ao recalcular o personagem (nível, classe,
 * rank, reset), ao mexer na barra e quando a tela abre.
 *
 * @param noTree    por que não há árvore (Aprendiz, classe sem árvore); vazio quando há
 * @param freePoints pontos de skill livres
 * @param bar       a barra do jogador, um item por lugar ({@code ClassDefinition.SKILL_PLACES}); null = vazio
 */
public record SyncSkillTreePayload(Optional<Component> noTree, int freePoints, List<Tab> tabs,
                                   List<ResourceLocation> bar) implements CustomPacketPayload {

    public static final SyncSkillTreePayload EMPTY = new SyncSkillTreePayload(Optional.empty(), 0, List.of(), List.of());

    /** Uma árvore da classe (o Mago tem uma; a 2ª classe junta a dela, na mesma tela). */
    public record Tab(ResourceLocation id, String name, List<NodeView> nodes) {}

    /**
     * Um nó como a tela mostra.
     *
     * @param exists    falso = "em construção" (a skill ainda não existe)
     * @param flagLocked trancado por quest ou santuário
     * @param blocker   por que não pode subir agora (vazio = pode)
     * @param mana      mana por rank (índice 0 = rank 1)
     * @param cooldown  recarga em ticks por rank
     * @param values    os números do bloco {@code ranks.values}, por rank (fora mana e recarga, que vão acima)
     * @param notes     os marcos, com o texto de cada um
     * @param leaves    os estados que ela deixa no alvo
     * @param exploits  os estados que ela aproveita e o nome do que acontece ({@code SkillTraits.exploits})
     */
    public record NodeView(ResourceLocation skill, int column, int row, String name, String description,
                           ResourceLocation icon, boolean exists, boolean passive, int rank, int maxRank,
                           boolean flagLocked, Optional<Component> blocker, List<Requirement> requires,
                           List<String> combos, float[] mana, int[] cooldown, List<ValueRow> values,
                           List<Milestone> notes, List<ResourceLocation> leaves,
                           Map<ResourceLocation, String> exploits) {

        /** O mesmo nó noutra linha (a tela empilha as árvores da classe numa só). */
        public NodeView atRow(int newRow) {
            return new NodeView(skill, column, newRow, name, description, icon, exists, passive, rank, maxRank,
                    flagLocked, blocker, requires, combos, mana, cooldown, values, notes, leaves, exploits);
        }

        public boolean learned() {
            return rank > 0;
        }

        public boolean maxed() {
            return exists && rank >= maxRank;
        }

        /** O "um destes" está cumprido (ou o nó não tem um). */
        public boolean anyMet() {
            return requires.stream().noneMatch(Requirement::any)
                    || requires.stream().anyMatch(r -> r.any() && r.met());
        }

        /** Todos os pré-requisitos cumpridos. */
        public boolean open() {
            return anyMet() && requires.stream().allMatch(r -> r.any() || r.met());
        }

        /** Pode gastar um ponto agora. */
        public boolean learnable() {
            return exists && blocker.isEmpty();
        }

        /** Vai para a barra: skill ativa já aprendida. */
        public boolean draggable() {
            return exists && !passive && rank > 0;
        }

        /** O marco de rank maior que o atual mais perto, ou null. */
        public Milestone nextMilestone() {
            for (Milestone milestone : notes) {
                if (milestone.rank() > rank) {
                    return milestone;
                }
            }
            return null;
        }
    }

    /** @param any faz parte do "um destes" do nó: basta um dos marcados assim */
    public record Requirement(ResourceLocation skill, String name, int rank, boolean met, boolean any) {}

    /** Um número que muda por rank. {@code path} é o caminho no JSON ({@code events.bolt.range}). */
    public record ValueRow(String path, float[] perRank) {}

    public record Milestone(int rank, String text) {}

    public static final Type<SyncSkillTreePayload> TYPE =
            new Type<>(ResourceLocation.fromNamespaceAndPath(OldStories.MODID, "sync_skill_tree"));
    public static final StreamCodec<RegistryFriendlyByteBuf, SyncSkillTreePayload> STREAM_CODEC =
            StreamCodec.ofMember(SyncSkillTreePayload::write, SyncSkillTreePayload::read);

    private void write(RegistryFriendlyByteBuf buf) {
        ComponentSerialization.TRUSTED_OPTIONAL_STREAM_CODEC.encode(buf, noTree);
        buf.writeVarInt(freePoints);
        buf.writeVarInt(tabs.size());
        for (Tab tab : tabs) {
            buf.writeResourceLocation(tab.id());
            buf.writeUtf(tab.name());
            buf.writeVarInt(tab.nodes().size());
            for (NodeView node : tab.nodes()) {
                writeNode(buf, node);
            }
        }
        buf.writeVarInt(bar.size());
        for (ResourceLocation id : bar) {
            buf.writeUtf(id == null ? "" : id.toString());
        }
    }

    private static void writeNode(RegistryFriendlyByteBuf buf, NodeView node) {
        buf.writeResourceLocation(node.skill());
        buf.writeVarInt(node.column());
        buf.writeVarInt(node.row());
        buf.writeUtf(node.name());
        buf.writeUtf(node.description());
        buf.writeResourceLocation(node.icon());
        buf.writeBoolean(node.exists());
        buf.writeBoolean(node.passive());
        buf.writeVarInt(node.rank());
        buf.writeVarInt(node.maxRank());
        buf.writeBoolean(node.flagLocked());
        ComponentSerialization.TRUSTED_OPTIONAL_STREAM_CODEC.encode(buf, node.blocker());
        buf.writeVarInt(node.requires().size());
        for (Requirement requirement : node.requires()) {
            buf.writeResourceLocation(requirement.skill());
            buf.writeUtf(requirement.name());
            buf.writeVarInt(requirement.rank());
            buf.writeBoolean(requirement.met());
            buf.writeBoolean(requirement.any());
        }
        buf.writeVarInt(node.combos().size());
        node.combos().forEach(buf::writeUtf);
        writeFloats(buf, node.mana());
        buf.writeVarIntArray(node.cooldown());
        buf.writeVarInt(node.values().size());
        for (ValueRow row : node.values()) {
            buf.writeUtf(row.path());
            writeFloats(buf, row.perRank());
        }
        buf.writeVarInt(node.notes().size());
        for (Milestone milestone : node.notes()) {
            buf.writeVarInt(milestone.rank());
            buf.writeUtf(milestone.text());
        }
        buf.writeCollection(node.leaves(), FriendlyByteBuf::writeResourceLocation);
        buf.writeVarInt(node.exploits().size());
        node.exploits().forEach((status, what) -> {
            buf.writeResourceLocation(status);
            buf.writeUtf(what);
        });
    }

    private static SyncSkillTreePayload read(RegistryFriendlyByteBuf buf) {
        Optional<Component> noTree = ComponentSerialization.TRUSTED_OPTIONAL_STREAM_CODEC.decode(buf);
        int free = buf.readVarInt();
        int tabCount = buf.readVarInt();
        List<Tab> tabs = new ArrayList<>(tabCount);
        for (int t = 0; t < tabCount; t++) {
            ResourceLocation id = buf.readResourceLocation();
            String name = buf.readUtf();
            int nodeCount = buf.readVarInt();
            List<NodeView> nodes = new ArrayList<>(nodeCount);
            for (int n = 0; n < nodeCount; n++) {
                nodes.add(readNode(buf));
            }
            tabs.add(new Tab(id, name, nodes));
        }
        int barSize = buf.readVarInt();
        List<ResourceLocation> bar = new ArrayList<>(barSize);
        for (int i = 0; i < barSize; i++) {
            String id = buf.readUtf();
            bar.add(id.isEmpty() ? null : ResourceLocation.tryParse(id));
        }
        return new SyncSkillTreePayload(noTree, free, tabs, bar);
    }

    private static NodeView readNode(RegistryFriendlyByteBuf buf) {
        ResourceLocation skill = buf.readResourceLocation();
        int column = buf.readVarInt();
        int row = buf.readVarInt();
        String name = buf.readUtf();
        String description = buf.readUtf();
        ResourceLocation icon = buf.readResourceLocation();
        boolean exists = buf.readBoolean();
        boolean passive = buf.readBoolean();
        int rank = buf.readVarInt();
        int maxRank = buf.readVarInt();
        boolean flagLocked = buf.readBoolean();
        Optional<Component> blocker = ComponentSerialization.TRUSTED_OPTIONAL_STREAM_CODEC.decode(buf);
        int reqCount = buf.readVarInt();
        List<Requirement> requires = new ArrayList<>(reqCount);
        for (int i = 0; i < reqCount; i++) {
            requires.add(new Requirement(buf.readResourceLocation(), buf.readUtf(), buf.readVarInt(), buf.readBoolean(),
                    buf.readBoolean()));
        }
        int comboCount = buf.readVarInt();
        List<String> combos = new ArrayList<>(comboCount);
        for (int i = 0; i < comboCount; i++) {
            combos.add(buf.readUtf());
        }
        float[] mana = readFloats(buf);
        int[] cooldown = buf.readVarIntArray();
        int valueCount = buf.readVarInt();
        List<ValueRow> values = new ArrayList<>(valueCount);
        for (int i = 0; i < valueCount; i++) {
            values.add(new ValueRow(buf.readUtf(), readFloats(buf)));
        }
        int noteCount = buf.readVarInt();
        List<Milestone> notes = new ArrayList<>(noteCount);
        for (int i = 0; i < noteCount; i++) {
            notes.add(new Milestone(buf.readVarInt(), buf.readUtf()));
        }
        List<ResourceLocation> leaves = buf.readList(FriendlyByteBuf::readResourceLocation);
        int exploitCount = buf.readVarInt();
        Map<ResourceLocation, String> exploits = new LinkedHashMap<>();
        for (int i = 0; i < exploitCount; i++) {
            exploits.put(buf.readResourceLocation(), buf.readUtf());
        }
        return new NodeView(skill, column, row, name, description, icon, exists, passive, rank, maxRank, flagLocked,
                blocker, requires, combos, mana, cooldown, values, notes, leaves, exploits);
    }

    private static void writeFloats(RegistryFriendlyByteBuf buf, float[] values) {
        buf.writeVarInt(values.length);
        for (float value : values) {
            buf.writeFloat(value);
        }
    }

    private static float[] readFloats(RegistryFriendlyByteBuf buf) {
        int n = buf.readVarInt();
        if (n < 0 || n > 64) {
            throw new io.netty.handler.codec.DecoderException("tabela de rank com " + n + " números");
        }
        float[] out = new float[n];
        for (int i = 0; i < n; i++) {
            out[i] = buf.readFloat();
        }
        return out;
    }

    @Override
    public Type<? extends CustomPacketPayload> type() {
        return TYPE;
    }
}
