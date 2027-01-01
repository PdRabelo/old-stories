package com.oldstories.client;

import java.util.Set;

import com.oldstories.OldStories;
import com.oldstories.client.camera.AimObstacleHud;
import com.oldstories.client.camera.CameraConfig;
import com.oldstories.client.camera.ConversationCamera;
import com.oldstories.client.camera.ShoulderCamera;
import com.oldstories.client.hud.AimHud;
import com.oldstories.client.hud.NoticeHud;
import com.oldstories.client.hud.QuestTrackerHud;
import com.oldstories.client.hud.SkillBarHud;
import com.oldstories.client.hud.StatsHud;
import com.oldstories.client.render.CombatModeHandRenderer;
import com.oldstories.client.render.CtmModel;
import com.oldstories.client.render.DamageNumberRenderer;
import com.oldstories.client.render.GeoRpgMobRenderer;
import com.oldstories.client.render.PosterRenderer;
import com.oldstories.client.render.TexturedHumanoidRenderer;
import com.oldstories.client.notebook.DiaryScreen;
import com.oldstories.client.screen.DialogueScreen;
import com.oldstories.client.screen.FallenScreen;
import com.oldstories.client.screen.PosterScreen;
import com.oldstories.client.screen.RefineScreen;
import com.oldstories.client.screen.ShopScreen;
import com.oldstories.network.ClientBridge;
import com.oldstories.combat.CombatMode;
import com.oldstories.fx.client.FxClient;
import com.oldstories.fx.client.FxClientCommands;
import com.oldstories.fx.client.FxConfig;
import com.oldstories.fx.client.FxDebug;
import com.oldstories.fx.client.StatusFxDefinitions;
import com.oldstories.fx.client.StatusTintLayer;
import com.oldstories.fx.client.FxDefinitions;
import com.oldstories.registry.ModEntities;
import com.oldstories.registry.ModPosters;

import net.minecraft.client.Minecraft;
import net.minecraft.client.renderer.entity.NoopRenderer;
import net.minecraft.client.renderer.RenderType;
import net.minecraft.client.renderer.item.ItemProperties;
import net.minecraft.client.renderer.texture.TextureAtlas;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.level.Level;
import net.neoforged.api.distmarker.Dist;
import net.neoforged.bus.api.EventPriority;
import net.neoforged.bus.api.IEventBus;
import net.neoforged.fml.ModContainer;
import net.neoforged.fml.common.Mod;
import net.neoforged.fml.config.ModConfig;
import net.neoforged.fml.event.config.ModConfigEvent;
import net.neoforged.fml.event.lifecycle.FMLClientSetupEvent;
import net.neoforged.neoforge.client.event.ClientPlayerNetworkEvent;
import net.neoforged.neoforge.client.event.EntityRenderersEvent;
import net.neoforged.neoforge.client.event.RegisterClientReloadListenersEvent;
import net.neoforged.neoforge.client.event.RegisterNamedRenderTypesEvent;
import net.neoforged.neoforge.client.event.RegisterGuiLayersEvent;
import net.neoforged.neoforge.client.event.RenderGuiLayerEvent;
import net.neoforged.neoforge.client.gui.ConfigurationScreen;
import net.neoforged.neoforge.client.gui.IConfigScreenFactory;
import net.neoforged.neoforge.client.gui.VanillaGuiLayers;
import net.neoforged.neoforge.common.NeoForge;

/**
 * Parte do mod que só existe no cliente (HUD, teclas, telas, renderização).
 * Nunca é carregada no servidor dedicado.
 */
@Mod(value = OldStories.MODID, dist = Dist.CLIENT)
public class OldStoriesClient {

    /** Elementos da HUD vanilla substituídos pela HUD do mod. */
    private static final Set<ResourceLocation> HIDDEN_VANILLA_LAYERS = Set.of(
            VanillaGuiLayers.PLAYER_HEALTH,
            VanillaGuiLayers.ARMOR_LEVEL,
            VanillaGuiLayers.FOOD_LEVEL,
            VanillaGuiLayers.EXPERIENCE_BAR,
            VanillaGuiLayers.EXPERIENCE_LEVEL,
            VanillaGuiLayers.AIR_LEVEL);

    /** Elementos cujo lugar a barra do mod ocupa quando está na tela ({@link SkillBarHud#isShown}). */
    private static final Set<ResourceLocation> HIDDEN_BY_THE_BAR = Set.of(
            VanillaGuiLayers.HOTBAR,
            VanillaGuiLayers.EFFECTS,
            VanillaGuiLayers.JUMP_METER,
            VanillaGuiLayers.SELECTED_ITEM_NAME,
            VanillaGuiLayers.OVERLAY_MESSAGE);

    /** O que continua na tela enquanto se fala com alguém: a HUD de luta sai da frente. */
    private static final Set<ResourceLocation> KEPT_WHILE_TALKING = Set.of(
            VanillaGuiLayers.CAMERA_OVERLAYS,
            VanillaGuiLayers.CHAT,
            VanillaGuiLayers.SUBTITLE_OVERLAY,
            StatsHud.HURT_ID,
            FxClient.SCREEN_LAYER);

    /** Acima disto a peça brilha no desenho (só visual; a regra de "quente" é do servidor, no JSON da oficina). */
    public static final float HOT_GLOW = 25F;

    /** Deslocamento mínimo por tick (em blocos) para contar como "se mexendo": abaixo do agachado (~0,065). */
    private static final double MOVING_MIN = 0.02;

    /**
     * Propriedade de item {@code oldstories:moving}: 1 enquanto a entidade viva que segura o item se mexe, 0 parada
     * ou sem entidade (moldura, item no chão). Genérica: vale para qualquer item, e só
     * tem efeito nos modelos que a citam num {@code override}. A forja de pixel usa para a textura animada que só
     * roda andando ({@code META["animate"]["when"] = "moving"}, a poção que balança). Mede pela posição do tick
     * anterior, então funciona também para outros jogadores e mobs, não só para o jogador local.
     */
    private static void registerItemProperties(FMLClientSetupEvent event) {
        // a camada de animação do corpo a corpo (Player Animation Library: registro dentro do enqueueWork)
        event.enqueueWork(com.oldstories.client.melee.MeleeAnimator::register);
        // minecraft:blocking nos escudos do mod (o jogo só a registra no dele): 1 = erguido, troca para a pose de bloqueio
        event.enqueueWork(() -> com.oldstories.registry.ModItems.all().forEach(item -> {
            if (item.get() instanceof net.minecraft.world.item.ShieldItem shield) {
                ItemProperties.register(shield, ResourceLocation.withDefaultNamespace("blocking"),
                        (stack, level, entity, seed) -> entity != null && entity.isUsingItem()
                                && entity.getUseItem() == stack ? 1.0F : 0.0F);
            }
        }));
        // oldstories:holding (docs/OFICIOS_FERRARIA.md 7): 0 tenaz vazia, 1 segurando peça fria, 2 peça quente.
        // Genérica como a de baixo; só pesa nos modelos que a citam (a arte da tenaz cheia ainda não existe).
        event.enqueueWork(() -> ItemProperties.registerGeneric(
                ResourceLocation.fromNamespaceAndPath(OldStories.MODID, "holding"),
                (stack, level, entity, seed) -> {
                    ItemStack piece = com.oldstories.smithing.Workshop.held(stack);
                    if (piece.isEmpty()) {
                        return 0.0F;
                    }
                    Level at = level != null ? level : Minecraft.getInstance().level;
                    return com.oldstories.smithing.Temperature.of(piece, at) > HOT_GLOW ? 2.0F : 1.0F;
                }));
        // oldstories:stage (O5): o modelo da peça em obra = estágio (0 barra .. 3 lâmina). Sem trincas (revisão O8).
        // O8-6: no aço soma 4 (4 barra .. 7 lâmina), as variantes steel_* da forja (fichas/item_workpiece_steel.md).
        ResourceLocation steel = ResourceLocation.fromNamespaceAndPath(OldStories.MODID, "steel");
        event.enqueueWork(() -> ItemProperties.registerGeneric(
                ResourceLocation.fromNamespaceAndPath(OldStories.MODID, "stage"),
                (stack, level, entity, seed) -> {
                    com.oldstories.smithing.Workpiece piece = com.oldstories.smithing.Workpiece.of(stack);
                    if (piece == null) {
                        return 0.0F;
                    }
                    return piece.stage() + (steel.equals(piece.material()) ? 4 : 0);
                }));
        // oldstories:broken (docs/REFINO.md): 1 = quebrou no refino, troca para o ícone partido (forge.pixel broken)
        event.enqueueWork(() -> ItemProperties.registerGeneric(
                ResourceLocation.fromNamespaceAndPath(OldStories.MODID, "broken"),
                (stack, level, entity, seed) -> com.oldstories.equipment.EquipmentState.of(stack).broken() ? 1.0F : 0.0F));
        // oldstories:crucible (O5): 0 vazio, 1 com minério, 2 derretido, 3 derretido com escória
        event.enqueueWork(() -> ItemProperties.registerGeneric(
                ResourceLocation.fromNamespaceAndPath(OldStories.MODID, "crucible"),
                (stack, level, entity, seed) -> {
                    com.oldstories.smithing.CrucibleContents c = com.oldstories.smithing.CrucibleContents.of(stack);
                    return c == null ? 0.0F : c.look();
                }));
        event.enqueueWork(() -> ItemProperties.registerGeneric(
                ResourceLocation.fromNamespaceAndPath(OldStories.MODID, "moving"),
                (stack, level, entity, seed) -> {
                    if (entity == null) {
                        return 0.0F;
                    }
                    double dx = entity.getX() - entity.xo;
                    double dy = entity.getY() - entity.yo;
                    double dz = entity.getZ() - entity.zo;
                    return dx * dx + dy * dy + dz * dz > MOVING_MIN * MOVING_MIN ? 1.0F : 0.0F;
                }));
    }

    /**
     * Tipo de render {@code oldstories:glow}, para modelos JSON ({@code "render_type": "oldstories:glow"}): luz
     * aditiva sem sombra e sem escrever profundidade ({@code RenderType.eyes} do jogo, sobre o atlas de blocos,
     * onde ficam as texturas de item). É o halo dos itens 3D na mão (forja de pixel: cartões de brilho em volta
     * do cristal do cajado), o mesmo efeito do {@code HaloLayer} dos mobs. Em bloco cai no translúcido comum.
     */
    private static void registerNamedRenderTypes(RegisterNamedRenderTypesEvent event) {
        event.register(ResourceLocation.fromNamespaceAndPath(OldStories.MODID, "glow"),
                RenderType.translucent(), RenderType.eyes(TextureAtlas.LOCATION_BLOCKS));
    }

    /** A janela de fábrica do Minecraft (854x480) é pequena para o caderno: abre maximizada. Outro tamanho é escolha de quem joga. */
    private static void openLargeWindow() {
        com.mojang.blaze3d.platform.Window window = Minecraft.getInstance().getWindow();
        boolean factory = window.getScreenWidth() == 854 && window.getScreenHeight() == 480 && !window.isFullscreen();
        if (factory && !com.oldstories.lab.Lab.enabled() && System.getProperty("oldstories.foto.dir") == null
                && System.getProperty("oldstories.lab.conformidade") == null) {
            window.setWindowed(1280, 720);                        // o tamanho de quando se restaura a janela
            org.lwjgl.glfw.GLFW.glfwMaximizeWindow(window.getWindow());
        }
    }

    public OldStoriesClient(IEventBus modEventBus, ModContainer modContainer) {
        // Configuração do cliente dos efeitos V2 (config/oldstories-fx-client.toml) e a tela Mods → Configurar
        modContainer.registerConfig(ModConfig.Type.CLIENT, FxConfig.SPEC, "oldstories-fx-client.toml");
        modContainer.registerConfig(ModConfig.Type.CLIENT, CameraConfig.SPEC, "oldstories-camera-client.toml");
        modEventBus.addListener((ModConfigEvent.Loading e) -> CameraConfig.onConfig(e));
        modEventBus.addListener((ModConfigEvent.Reloading e) -> CameraConfig.onConfig(e));
        modContainer.registerExtensionPoint(IConfigScreenFactory.class, ConfigurationScreen::new);
        modEventBus.addListener((ModConfigEvent.Loading e) -> FxConfig.onConfig(e));
        modEventBus.addListener((ModConfigEvent.Reloading e) -> FxConfig.onConfig(e));
        modEventBus.addListener(OldStoriesClient::registerGuiLayers);
        modEventBus.addListener(OldStoriesClient::registerRenderers);
        modEventBus.addListener(OldStoriesClient::registerReloadListeners);
        modEventBus.addListener(ClientKeys::register);
        modEventBus.addListener(OldStoriesClient::registerItemProperties);
        modEventBus.addListener((FMLClientSetupEvent e) -> e.enqueueWork(OldStoriesClient::openLargeWindow));
        modEventBus.addListener(OldStoriesClient::registerNamedRenderTypes);
        modEventBus.addListener(CtmModel::register);           // modelo oldstories:ctm (textura conectada da forja)
        modEventBus.addListener(com.oldstories.client.render.AnimatedPieceRenderer::registerModels);
        modEventBus.addListener(com.oldstories.client.render.SpinPieceRenderer::registerModels);
        modEventBus.addListener(com.oldstories.client.render.SwayPieceRenderer::registerModels);   // o varal
        modEventBus.addListener((EntityRenderersEvent.AddLayers e) -> StatusTintLayer.register(e));   // lama nas pernas
        modEventBus.addListener((EntityRenderersEvent.AddLayers e) -> com.oldstories.client.melee.BodyAnchorLayer.register(e));
        NeoForge.EVENT_BUS.addListener(OldStoriesClient::onRenderGuiLayer);
        NeoForge.EVENT_BUS.addListener(StatsHud::onChat);
        NeoForge.EVENT_BUS.addListener(OldStoriesClient::onLoggingOut);
        // câmera de ombro (docs/CAMERA_OMBRO.md): antes de quem lê o olhar no tick e no quadro, e antes do tremor
        NeoForge.EVENT_BUS.addListener(EventPriority.HIGH, ShoulderCamera::onClientTickPre);
        NeoForge.EVENT_BUS.addListener(ShoulderCamera::onClientTickPost);
        NeoForge.EVENT_BUS.addListener(EventPriority.HIGH, ShoulderCamera::onRenderFrame);
        NeoForge.EVENT_BUS.addListener(EventPriority.HIGH, ShoulderCamera::onCameraAngles);
        NeoForge.EVENT_BUS.addListener(com.oldstories.client.camera.WorldToScreen::onRenderLevel);
        NeoForge.EVENT_BUS.addListener(LootLight::onClientTick);
        NeoForge.EVENT_BUS.addListener(com.oldstories.client.render.WornArmorRenderer::onRenderArm);   // a manga na mão vazia
        // a conversa (docs/CONVERSA.md): a câmera vai até quem fala
        NeoForge.EVENT_BUS.addListener(ConversationCamera::onRenderFrame);
        NeoForge.EVENT_BUS.addListener(EventPriority.LOW, ConversationCamera::onFov);
        NeoForge.EVENT_BUS.addListener(ConversationCamera::onRenderHand);
        NeoForge.EVENT_BUS.addListener(ConversationCamera::onHighlight);
        NeoForge.EVENT_BUS.addListener(ConversationCamera::onNameTag);
        NeoForge.EVENT_BUS.addListener(ClientKeys::onClientTickPre);
        NeoForge.EVENT_BUS.addListener(ClientKeys::onClientTickPost);
        NeoForge.EVENT_BUS.addListener(com.oldstories.client.notebook.BagScreen::onOpening);   // o caderno no lugar do inventário
        NeoForge.EVENT_BUS.addListener(FallenScreen::onOpening);                               // e a página arrancada no lugar da morte
        NeoForge.EVENT_BUS.addListener(com.oldstories.client.notebook.BagScreen::onToast);
        NeoForge.EVENT_BUS.addListener(FightKeys::onInteractionKey);     // o botão direito pode ser uma skill
        NeoForge.EVENT_BUS.addListener(FightKeys::onScroll);
        NeoForge.EVENT_BUS.addListener(HarvestSparkle::onClientTick);
        NeoForge.EVENT_BUS.addListener(BossMusic::onClientTick);
        NeoForge.EVENT_BUS.addListener(ItemTooltips::onTooltip);         // pureza do minério
        NeoForge.EVENT_BUS.addListener(EventPriority.LOWEST, ItemCard::onTooltip);   // a ficha do item (depois das outras)
        NeoForge.EVENT_BUS.addListener(ItemCard::onColor);                // a moldura da ficha
        NeoForge.EVENT_BUS.addListener(FxClient::onClientTick);          // efeitos V2
        NeoForge.EVENT_BUS.addListener(ClientLeyLine::onClientTick);     // Linha de Ley: a câmera risca
        NeoForge.EVENT_BUS.addListener(ClientLeyLine::onRenderFrame);
        NeoForge.EVENT_BUS.addListener(FxClient::onRenderLevel);         // camadas desenhadas (decalque)
        NeoForge.EVENT_BUS.addListener(FxClient::onCameraAngles);        // tremor de câmera V2
        NeoForge.EVENT_BUS.addListener(FxClientCommands::register);     // /osfx (depuração dos efeitos V2)
        NeoForge.EVENT_BUS.addListener(ClientSmithing::onClientTick);       // mini-jogos da ferraria
        NeoForge.EVENT_BUS.addListener(ClientSmithing::onInput);
        NeoForge.EVENT_BUS.addListener(EventPriority.HIGHEST, ClientSmithing::onFrame);   // a trava vem antes da câmera
        NeoForge.EVENT_BUS.addListener(ClientSmithing::onFov);
        NeoForge.EVENT_BUS.addListener(CombatModeHandRenderer::onRenderHand);
        com.oldstories.client.lab.ConformanceRunner.init();   // só no cliente de laboratório (LAB_COMBATE 4.8)
        NeoForge.EVENT_BUS.addListener(EventPriority.LOWEST, CombatModeHandRenderer::onRenderPlayerPre);
        NeoForge.EVENT_BUS.addListener(CombatModeHandRenderer::onRenderPlayerPost);
        NeoForge.EVENT_BUS.addListener(CombatModeHandRenderer::onRenderFrame);
        NeoForge.EVENT_BUS.addListener(DamageNumberRenderer::onRenderLevel);
        NeoForge.EVENT_BUS.addListener(com.oldstories.client.render.BossSpeech::onRenderLevel);   // falas do chefe
        NeoForge.EVENT_BUS.addListener(com.oldstories.client.render.BossSpeech::onClientTick);
        NeoForge.EVENT_BUS.addListener(com.oldstories.client.render.StatusIconRenderer::onRenderLevel);   // estados em cima do mob
        NeoForge.EVENT_BUS.addListener(com.oldstories.client.render.BossDebugRenderer::onRenderLevel);
        // corpo a corpo (docs/COMBATE_CORPO_A_CORPO.md): o botão de ataque, a máquina local, a lentidão, as poses
        NeoForge.EVENT_BUS.addListener(com.oldstories.client.melee.ClientMelee::onClientTickPre);   // depois do ClientKeys
        NeoForge.EVENT_BUS.addListener(com.oldstories.client.melee.ClientMelee::onInteractionKey);
        NeoForge.EVENT_BUS.addListener(com.oldstories.client.melee.ClientMelee::onMovementInput);
        NeoForge.EVENT_BUS.addListener(com.oldstories.client.melee.MeleeAnimator::onClientTick);
        NeoForge.EVENT_BUS.addListener(com.oldstories.client.melee.MeleeReachHud::onClientTick);

        // Ganchos que o registro de pacotes (lado comum) usa para abrir e fechar telas.
        ClientBridge.playFx = FxClient::play;
        ClientBridge.leyLine = ClientLeyLine::onPayload;
        ClientBridge.meleeAnim = com.oldstories.client.melee.ClientMelee::onRemote;
        ClientBridge.dash = com.oldstories.client.melee.ClientDash::onDash;
        ClientBridge.skillAnim = com.oldstories.client.melee.ClientDash::onAnim;
        ClientBridge.dashStop = com.oldstories.client.melee.ClientDash::onStop;
        ClientBridge.heldFx = com.oldstories.client.melee.ClientHeldFx::onHeld;
        ClientBridge.leap = com.oldstories.client.melee.ClientLeap::onLeap;
        ClientBridge.grip = com.oldstories.client.melee.ClientGrip::onGrip;
        ClientBridge.windup = com.oldstories.client.melee.ClientWindup::onWindup;
        ClientBridge.meleeHit = com.oldstories.client.melee.ClientMelee::onHit;
        ClientBridge.bossDebug = com.oldstories.client.render.BossDebugRenderer::receive;
        ClientBridge.bossLine = com.oldstories.client.render.BossSpeech::receive;
        ClientBridge.cue = com.oldstories.client.hud.CueHud::show;
        ClientBridge.releaseFx = FxClient::release;
        ClientBridge.zoneTick = FxClient::zoneTick;
        ClientBridge.projectileTick = FxClient::projectileTick;
        ClientBridge.openDialogue = payload -> Minecraft.getInstance().setScreen(new DialogueScreen(payload));
        ClientBridge.openPoster = payload -> {
            if (Minecraft.getInstance().screen instanceof DiaryScreen diary) {
                diary.show(payload);                              // o diário pediu o contrato: a página dele o mostra
            } else {
                Minecraft.getInstance().setScreen(new PosterScreen(payload));
            }
        };
        ClientBridge.openShop = payload -> {
            // Depois de um negócio o servidor manda a loja de novo: atualiza a tela aberta.
            if (Minecraft.getInstance().screen instanceof ShopScreen screen) {
                screen.refresh(payload);
            } else {
                Minecraft.getInstance().setScreen(new ShopScreen(payload));
            }
        };
        ClientBridge.openRefine = payload -> Minecraft.getInstance().setScreen(new RefineScreen(payload));
        ClientBridge.refineResult = payload -> {
            if (Minecraft.getInstance().screen instanceof RefineScreen screen) {
                screen.answer(payload);
            }
        };
        ClientBridge.closeDialogue = () -> {
            if (Minecraft.getInstance().screen instanceof DialogueScreen screen) {
                screen.closeFromServer();
            }
        };
    }

    private static void registerGuiLayers(RegisterGuiLayersEvent event) {
        event.registerAbove(VanillaGuiLayers.HOTBAR, StatsHud.ID, StatsHud::render);
        event.registerAbove(VanillaGuiLayers.HOTBAR, SkillBarHud.ID, SkillBarHud::render);
        event.registerAbove(VanillaGuiLayers.BOSS_OVERLAY, com.oldstories.client.hud.BossBarHud.ID,
                com.oldstories.client.hud.BossBarHud::render);                                    // a espada do chefe
        event.registerAbove(VanillaGuiLayers.HOTBAR, QuestTrackerHud.ID, QuestTrackerHud::render);
        event.registerAbove(VanillaGuiLayers.HOTBAR, com.oldstories.client.hud.WorkshopHud.ID,
                com.oldstories.client.hud.WorkshopHud::render);                            // modo oficina
        event.registerAbove(VanillaGuiLayers.CROSSHAIR, com.oldstories.client.hud.CueHud.ID,
                com.oldstories.client.hud.CueHud::render);                                 // o próximo passo, o que faltou, o que ficou pronto
        event.registerAbove(VanillaGuiLayers.HOTBAR, com.oldstories.client.hud.RentalHud.ID,
                com.oldstories.client.hud.RentalHud::render);                              // cronômetro do aluguel
        event.registerAbove(VanillaGuiLayers.CROSSHAIR, com.oldstories.client.hud.SmithingHud.ID,
                com.oldstories.client.hud.SmithingHud::render);                           // mini-jogos da ferraria
        event.registerAbove(VanillaGuiLayers.CROSSHAIR, com.oldstories.client.melee.MeleeReachHud.ID,
                com.oldstories.client.melee.MeleeReachHud::render);                       // alcance do golpe
        event.registerAbove(VanillaGuiLayers.CHAT, AimHud.ID, AimHud::render);                // fôlego, conjuração, tecla de usar
        event.registerAbove(VanillaGuiLayers.CHAT, NoticeHud.ID, NoticeHud::render);          // o recado e o nome do item
        event.registerAbove(VanillaGuiLayers.CAMERA_OVERLAYS, StatsHud.HURT_ID, StatsHud::renderLowHealth);   // beiradas da vida baixa
        event.registerAbove(VanillaGuiLayers.CROSSHAIR, AimObstacleHud.ID, AimObstacleHud::render);   // câmera de ombro
        event.registerAbove(VanillaGuiLayers.CAMERA_OVERLAYS, FxClient.SCREEN_LAYER, FxClient::renderScreen);   // clarão V2
        event.registerAboveAll(FxDebug.LAYER, FxDebug::render);                                                   // /osfx debug
    }

    /** Projéteis mágicos não têm modelo; o visual vem das partículas. */
    private static void registerRenderers(EntityRenderersEvent.RegisterRenderers event) {
        event.registerEntityRenderer(ModEntities.SPELL_PROJECTILE.get(), NoopRenderer::new);
        event.registerEntityRenderer(ModEntities.SWARM_DART.get(), NoopRenderer::new);
        event.registerEntityRenderer(ModEntities.RPG_MOB.get(), TexturedHumanoidRenderer::new);
        event.registerEntityRenderer(ModEntities.GEO_RPG_MOB.get(), GeoRpgMobRenderer::new);
        event.registerEntityRenderer(ModEntities.NPC.get(), TexturedHumanoidRenderer::new);
        event.registerEntityRenderer(ModEntities.SEAT.get(), NoopRenderer::new);
        event.registerBlockEntityRenderer(ModPosters.BLOCK_ENTITY.get(), PosterRenderer::new);   // cartazes de quest
        event.registerEntityRenderer(ModEntities.SPELL_ZONE.get(), NoopRenderer::new);   // visual: FxClient
        event.registerBlockEntityRenderer(com.oldstories.registry.ModAnimatedPieces.BLOCK_ENTITY.get(),
                com.oldstories.client.render.AnimatedPieceRenderer::new);                 // partes móveis (fole)
        event.registerBlockEntityRenderer(com.oldstories.registry.ModAnimatedPieces.SPIN_ENTITY.get(),
                com.oldstories.client.render.SpinPieceRenderer::new);                     // giro a pedal (rebolo)
        event.registerBlockEntityRenderer(com.oldstories.registry.ModAnimatedPieces.SWAY_ENTITY.get(),
                com.oldstories.client.render.SwayPieceRenderer::new);                     // penduradas (achados, nepente)
        event.registerBlockEntityRenderer(com.oldstories.registry.ModAnvils.BLOCK_ENTITY.get(),
                com.oldstories.client.render.AnvilRenderer::new);                         // a peça na bigorna
        event.registerBlockEntityRenderer(com.oldstories.registry.ModWorkshop.HEARTH.get(),
                com.oldstories.client.render.ForgeHearthRenderer::new);                   // a peça no ninho
        event.registerBlockEntityRenderer(com.oldstories.registry.ModWorkshop.BENCH.get(),
                com.oldstories.client.render.AssemblyBenchRenderer::new);                 // as partes na bancada
    }

    /** Os arquivos de halo dos mobs (brilho) e os efeitos V2 são relidos quando os recursos recarregam (F3+T). */
    private static void registerReloadListeners(RegisterClientReloadListenersEvent event) {
        event.registerReloadListener((net.minecraft.server.packs.resources.ResourceManagerReloadListener)
                manager -> com.oldstories.client.render.HaloLayer.clearCache());
        event.registerReloadListener((net.minecraft.server.packs.resources.ResourceManagerReloadListener)
                com.oldstories.client.render.PosterLayout::reload);
        event.registerReloadListener((net.minecraft.server.packs.resources.ResourceManagerReloadListener)
                com.oldstories.client.ui.InterfaceLayout::reload);
        event.registerReloadListener((net.minecraft.server.packs.resources.ResourceManagerReloadListener)
                com.oldstories.client.render.ConversationPose::reload);
        event.registerReloadListener((net.minecraft.server.packs.resources.ResourceManagerReloadListener)
                com.oldstories.client.render.ConversationBlur::reload);
        event.registerReloadListener(FxDefinitions.INSTANCE);   // efeitos V2: assets/<ns>/fx/*.json
        event.registerReloadListener(com.oldstories.client.melee.WeaponPoints.INSTANCE);   // assets/<ns>/weapon_points/
        event.registerReloadListener(com.oldstories.client.melee.ShieldPoints.INSTANCE);   // assets/<ns>/shield_points/
        event.registerReloadListener(StatusFxDefinitions.INSTANCE);   // visual de status: assets/<ns>/status_fx/
    }

    private static void onRenderGuiLayer(RenderGuiLayerEvent.Pre event) {
        if (Minecraft.getInstance().screen instanceof DialogueScreen && !KEPT_WHILE_TALKING.contains(event.getName())
                || HIDDEN_VANILLA_LAYERS.contains(event.getName())
                || SkillBarHud.isShown(Minecraft.getInstance()) && HIDDEN_BY_THE_BAR.contains(event.getName())
                || VanillaGuiLayers.TAB_LIST.equals(event.getName()) && ClientKeys.hidesPlayerList(Minecraft.getInstance())) {
            event.setCanceled(true);
        }
    }

    /** Ao sair de um mundo ou servidor, limpa os dados guardados no cliente. */
    private static void onLoggingOut(ClientPlayerNetworkEvent.LoggingOut event) {
        ClientStatsCache.reset();
        ClientSkillState.reset();
        ClientSkillTree.reset();
        CombatMode.resetClient();
        ClientQuickUse.reset();
        ClientTarget.reset();
        ClientDamageNumbers.reset();
        com.oldstories.client.render.BossSpeech.reset();
        com.oldstories.client.hud.BossBarHud.reset();
        SkillBarHud.reset();
        StatsHud.reset();
        AimHud.reset();
        ClientQuestLog.reset();
        ClientProfessions.reset();
        ClientWorkshop.reset();
        com.oldstories.client.hud.CueHud.reset();
        ClientRental.reset();
        ClientSmithing.reset();
        ShoulderCamera.reset();
        ConversationCamera.reset();
        ClientSmithKnowledge.clear();
        FxClient.reset();
        com.oldstories.client.melee.ClientMelee.reset();
        com.oldstories.client.melee.MeleeAnimator.reset();
        com.oldstories.client.melee.MeleeHandFrames.reset();
    }
}
