package com.oldstories.registry;

import java.io.InputStream;
import java.io.InputStreamReader;
import java.nio.charset.StandardCharsets;
import java.util.ArrayList;
import java.util.List;

import com.google.gson.Gson;
import com.google.gson.JsonElement;
import com.google.gson.JsonObject;
import com.oldstories.OldStories;
import com.oldstories.harvest.HarvestToolItem;
import com.oldstories.smithing.SmithSketchItem;

import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.core.registries.Registries;
import net.minecraft.network.chat.Component;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.world.item.CreativeModeTab;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;
import net.neoforged.neoforge.registries.DeferredHolder;
import net.neoforged.neoforge.registries.DeferredItem;
import net.neoforged.neoforge.registries.DeferredRegister;

/**
 * Itens do mod. Nenhum item é fixo no código: a lista vem de {@code /oldstories_items.json}, escrito pela
 * forja de pixel ({@code art/forge/pixel}, comando {@code python -m forge.pixel install}). Cada linha tem id,
 * tamanho da pilha, tipo da forja ({@code item}, {@code handheld}, {@code held3d}, {@code skill}) e, para
 * itens com comportamento próprio, {@code class}. Textura e modelo já foram escritos pela forja em assets/
 * (o held3d usa {@code neoforge:separate_transforms}: ícone 2D no inventário, modelo 3D na mão).
 *
 * Os itens dos blocos ({@link ModBlocks}) entram neste mesmo registro, depois destes.
 */
public final class ModItems {
    private ModItems() {}

    /** Arquivo de definições, na raiz dos recursos do mod. */
    private static final String DEFINITIONS = "/oldstories_items.json";

    /**
     * As armas de treino do corpo a corpo (docs/COMBATE_CORPO_A_CORPO.md 5.3): uma por família que ainda não tem item
     * da forja, com a textura do jogo e escala própria. Arquivo à parte porque a forja de pixel reescreve o
     * {@link #DEFINITIONS} inteiro; cada uma sai daqui quando a {@code /forja-item} fizer a arma de verdade.
     */
    private static final String TRAINING = "/oldstories_items_training.json";

    public static final DeferredRegister.Items ITEMS = DeferredRegister.createItems(OldStories.MODID);
    public static final DeferredRegister<CreativeModeTab> TABS = DeferredRegister.create(Registries.CREATIVE_MODE_TAB, OldStories.MODID);

    private static final List<DeferredItem<? extends Item>> ALL = new ArrayList<>();
    /** Id (sem namespace) do item que dá o ícone da aba criativa; vem do arquivo. */
    private static String tabIcon = "";

    static {
        load();
        loadTraining();
    }

    /** Itens lidos do arquivo, na ordem dele (sem os itens de bloco). */
    public static List<DeferredItem<? extends Item>> all() {
        return ALL;
    }

    public static final DeferredHolder<CreativeModeTab, CreativeModeTab> MAIN_TAB = TABS.register("main", () -> CreativeModeTab.builder()
            .title(Component.translatable("itemGroup.oldstories"))
            .icon(ModItems::tabIconStack)
            .displayItems((params, output) -> ITEMS.getEntries().forEach(entry -> output.accept(entry.get())))
            .build());

    private static ItemStack tabIconStack() {
        Item item = BuiltInRegistries.ITEM.get(ResourceLocation.fromNamespaceAndPath(OldStories.MODID, tabIcon));
        return item == Items.AIR ? new ItemStack(Items.BOOK) : item.getDefaultInstance();
    }

    private static void load() {
        try (InputStream in = ModItems.class.getResourceAsStream(DEFINITIONS)) {
            if (in == null) {
                OldStories.LOGGER.warn("{} não encontrado: nenhum item registrado", DEFINITIONS);
                return;
            }
            JsonObject root = new Gson().fromJson(new InputStreamReader(in, StandardCharsets.UTF_8), JsonObject.class);
            if (root.has("tab_icon")) {
                tabIcon = root.get("tab_icon").getAsString();
            }
            for (JsonElement element : root.getAsJsonArray("items")) {
                register(element.getAsJsonObject());
            }
            OldStories.LOGGER.info("{} itens lidos de {}", ALL.size(), DEFINITIONS);
        } catch (Exception e) {
            OldStories.LOGGER.error("Falha lendo {}: {}", DEFINITIONS, e.toString());
        }
    }

    private static void loadTraining() {
        try (InputStream in = ModItems.class.getResourceAsStream(TRAINING)) {
            if (in == null) {
                return;
            }
            JsonObject root = new Gson().fromJson(new InputStreamReader(in, StandardCharsets.UTF_8), JsonObject.class);
            for (JsonElement element : root.getAsJsonArray("items")) {
                register(element.getAsJsonObject());
            }
        } catch (Exception e) {
            OldStories.LOGGER.error("Falha lendo {}: {}", TRAINING, e.toString());
        }
    }

    private static void register(JsonObject definition) {
        String id = definition.get("id").getAsString();
        int stack = definition.has("stack") ? definition.get("stack").getAsInt() : 64;
        String itemClass = definition.has("class") ? definition.get("class").getAsString() : "";
        Item.Properties properties = new Item.Properties().stacksTo(Math.max(1, Math.min(99, stack)));
        ALL.add(ITEMS.register(id, () -> create(id, itemClass, properties)));
    }

    /**
     * Itens com comportamento próprio declaram {@code "class"} no arquivo:
     * {@code harvest_tool} = ferramenta de coleta ({@link HarvestToolItem});
     * {@code smith_sketch} = esboço de ferreiro, lido com clique direito ({@link SmithSketchItem}).
     */
    private static Item create(String id, String itemClass, Item.Properties properties) {
        return switch (itemClass) {
            case "" -> new Item(properties);
            case "harvest_tool" -> new HarvestToolItem(properties);
            case "smith_sketch" -> new SmithSketchItem(properties);
            default -> {
                OldStories.LOGGER.warn("Item {}: classe '{}' desconhecida, registrado como item comum", id, itemClass);
                yield new Item(properties);
            }
        };
    }
}
