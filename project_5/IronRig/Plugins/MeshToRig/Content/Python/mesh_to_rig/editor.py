"""UE menu commands and temporary, draggable fitting guides."""

import traceback
import unreal as ue

from . import PROFILES, fit, generate


@ue.uenum()
class MeshRigAxis(ue.EnumBase):
    POS_X = ue.uvalue(0, meta={"DisplayName": "+X"})
    NEG_X = ue.uvalue(1, meta={"DisplayName": "-X"})
    POS_Y = ue.uvalue(2, meta={"DisplayName": "+Y"})
    NEG_Y = ue.uvalue(3, meta={"DisplayName": "-Y"})
    POS_Z = ue.uvalue(4, meta={"DisplayName": "+Z (chain)"})
    NEG_Z = ue.uvalue(5, meta={"DisplayName": "-Z (chain)"})


@ue.uenum()
class MeshRigSkin(ue.EnumBase):
    AUTO = ue.uvalue(0, meta={"DisplayName": "Auto · 刚性零件与柔性表面"})
    SMOOTH = ue.uvalue(1, meta={"DisplayName": "Smooth · 平滑蒙皮"})
    RIGID = ue.uvalue(2, meta={"DisplayName": "Rigid · 每个网格壳绑定一根骨骼"})


@ue.uclass()
class MeshRigOptions(ue.Object):
    source = ue.uproperty(ue.StaticMesh, meta={"DisplayName": "Static Mesh"})
    facing = ue.uproperty(MeshRigAxis, meta={"DisplayName": "朝向 / 骨链延伸方向"})
    skin = ue.uproperty(MeshRigSkin, meta={"DisplayName": "蒙皮方式"})
    review = ue.uproperty(bool, meta={"DisplayName": "先在视口调整关节"})
    output = ue.uproperty(str, meta={"DisplayName": "输出目录"})


@ue.uclass()
class MeshRigChainOptions(MeshRigOptions):
    joints = ue.uproperty(int, meta={"DisplayName": "关节数量", "ClampMin": "2", "ClampMax": "64"})


class Preview:
    def __init__(self, source, guides, skin, output, facing):
        self.source = source
        self.guides = guides
        self.skin = skin
        self.output = output
        self.facing = facing
        self.markers = {}
        self.model = None
        self.tick = None
        self.actors = ue.get_editor_subsystem(ue.EditorActorSubsystem)
        self.editor = ue.get_editor_subsystem(ue.UnrealEditorSubsystem)
        self.camera = self.editor.get_level_viewport_camera_info()

    def spawn(self, mesh, point, name, material):
        actor = self.actors.spawn_actor_from_object(mesh, point, transient=True)
        if not actor:
            raise RuntimeError("Could not create the preview. Open a level and exit Play mode.")
        actor.set_actor_label("Guide " + name, False)
        actor.set_actor_hidden_in_game(True)
        actor.set_actor_enable_collision(False)
        component = actor.static_mesh_component
        component.set_mobility(ue.ComponentMobility.MOVABLE)
        for index in range(component.get_num_materials()):
            component.set_material(index, material)
        return actor

    def show(self):
        bounds = self.source.get_bounds()
        self.span = 2 * max(bounds.box_extent.to_tuple())
        center = ue.Vector(0, 0, max(3000, self.span * 3))
        self.origin = center - bounds.origin
        wire = ue.load_asset("/Engine/EngineDebugMaterials/WireframeMaterial")
        self.model = self.spawn(self.source, self.origin, "Preview", wire)
        sphere = ue.load_asset("/Engine/BasicShapes/Sphere")
        colors = {axis: ue.load_asset("/Engine/EditorMaterials/WidgetMaterial_" + axis)
                  for axis in "XYZ"}
        scale = self.span * 0.025 / 100
        for name, position in self.guides.positions.items():
            color = "Z" if name.endswith("_l") else "X" if name.endswith("_r") else "Y"
            actor = self.spawn(sphere, self.origin + ue.Vector(*position), name, colors[color])
            self.markers[name] = actor
            actor.set_actor_scale3d(ue.Vector(scale, scale, scale))
        self.actors.set_selected_level_actors([])
        direction = {"+X": (1, 0, 0), "-X": (-1, 0, 0), "+Y": (0, 1, 0),
                     "-Y": (0, -1, 0), "+Z": (1, 0, 0), "-Z": (1, 0, 0)}[self.facing]
        if not self.guides.limbs and self.facing.endswith(("X", "Y")):
            direction = (-direction[1], direction[0], 0)
        view = center + ue.Vector(*direction) * (self.span * 1.3)
        self.editor.set_level_viewport_camera_info(view, ue.MathLibrary.find_look_at_rotation(view, center))
        self.tick = ue.register_slate_post_tick_callback(self.draw)

    def draw(self, delta):
        if not ue.SystemLibrary.is_valid(self.model):
            self.stop_drawing()
            return
        for name, parent in self.guides.parents.items():
            if parent == "root":
                continue
            a, b = self.markers[name], self.markers[parent]
            if ue.SystemLibrary.is_valid(a) and ue.SystemLibrary.is_valid(b):
                ue.SystemLibrary.draw_debug_line(self.model, a.get_actor_location(), b.get_actor_location(),
                                                 ue.LinearColor(1, 0.63, 0.04), 0.0, self.span * 0.002)

    def read(self):
        if not ue.SystemLibrary.is_valid(self.model):
            raise ValueError("The guide preview was closed. Fit the mesh again.")
        for name, marker in self.markers.items():
            if not ue.SystemLibrary.is_valid(marker):
                raise ValueError(f"Missing guide {name}. Clear the preview and fit again.")
            position = marker.get_actor_location() - self.origin
            self.guides.positions[name] = (position.x, position.y, position.z)
        self.guides.validate()
        return self.guides

    def stop_drawing(self):
        if self.tick is not None:
            ue.unregister_slate_post_tick_callback(self.tick)
            self.tick = None

    def clear(self):
        self.stop_drawing()
        if self.camera and ue.SystemLibrary.is_valid(self.model):
            self.editor.set_level_viewport_camera_info(*self.camera)
        for actor in [*self.markers.values(), self.model]:
            if actor and ue.SystemLibrary.is_valid(actor):
                self.actors.destroy_actor(actor)


preview = None


def clear_preview():
    global preview
    if preview:
        preview.clear()
        preview = None


def create(source, guides, skin, output, profile="Biped", facing="+X", segments=8):
    with ue.ScopedSlowTask(1, "正在生成骨架、蒙皮和 Control Rig…") as progress:
        progress.make_dialog(False)
        mesh, rig = generate(source, profile, facing, segments, skin, guides, output)
    clear_preview()
    ue.EditorAssetLibrary.sync_browser_to_objects([rig.get_path_name(), mesh.get_path_name()])
    ue.get_editor_subsystem(ue.AssetEditorSubsystem).open_editor_for_assets([rig])


def choose(profile):
    global preview
    if preview and ue.SystemLibrary.is_valid(preview.model):
        raise ValueError("已有一组可编辑关节。请先选 Build from Guides 或 Clear Guides。")
    clear_preview()
    chain = profile == "Chain"
    options = MeshRigChainOptions() if chain else MeshRigOptions()
    selected = [a for a in ue.EditorUtilityLibrary.get_selected_assets() if isinstance(a, ue.StaticMesh)]
    if len(selected) == 1:
        options.source = selected[0]
    options.output = "/Game/AutoRigs"
    options.review = False
    if chain:
        options.joints = 8
        options.skin = MeshRigSkin.SMOOTH
    dialog = ue.EditorDialogLibraryObjectDetailsViewOptions()
    dialog.show_object_name = False
    dialog.allow_search = False
    dialog.min_width = 560
    if not ue.EditorDialog.show_object_details_view("Mesh to Rig · " + profile, options, dialog):
        return
    facing = ("+X", "-X", "+Y", "-Y", "+Z", "-Z")[options.facing.value]
    skin = ("Auto", "Smooth", "Rigid")[options.skin.value]
    segments = options.joints if chain else 8
    if options.review:
        guides = fit(options.source, profile, facing, segments)
        preview = Preview(options.source, guides, skin, options.output, facing)
        try:
            preview.show()
        except Exception:
            clear_preview()
            raise
        ue.EditorDialog.show_message("Mesh to Rig", "在视口移动关节球。调整后选 Tools → Mesh to Rig → Build from Guides。"
                                     "放弃本次调整可选 Clear Guides。", ue.AppMsgType.OK)
    else:
        create(options.source, None, skin, options.output, profile, facing, segments)


def run(action, profile=None):
    try:
        if action == "clear":
            clear_preview()
        elif action == "build":
            if not preview:
                raise ValueError("请先选择体型并启用关节预览。")
            create(preview.source, preview.read(), preview.skin, preview.output)
        else:
            choose(profile)
    except Exception as error:
        ue.log_error(traceback.format_exc())
        ue.EditorDialog.show_message("Mesh to Rig", str(error), ue.AppMsgType.OK)


def install_menu():
    menus = ue.ToolMenus.get()
    menus.unregister_owner_by_name("MeshToRig")
    tools = menus.extend_menu("LevelEditor.MainMenu.Tools")
    menu = tools.add_sub_menu("MeshToRig", "MeshToRig", "MeshToRig", "Mesh to Rig",
                              "从静态网格体生成原生 Control Rig")
    menu.add_section("Fit", "Static Mesh")
    menu.add_section("Guides", "Guide Preview")

    def entry(section, name, label, hint, action, profile=None):
        item = ue.ToolMenuEntry(name=name, type=ue.MultiBlockType.MENU_ENTRY)
        item.set_label(label)
        item.set_tool_tip(hint)
        item.set_string_command(ue.ToolMenuStringCommandType.PYTHON, "",
                                f"import mesh_to_rig.editor as mtr; mtr.run({action!r}, {profile!r})")
        menu.add_menu_entry(section, item)

    for i, name in enumerate(PROFILES):
        entry("Fit", f"Fit{i}", name + "…", "选择模型、朝向和蒙皮方式", "fit", name)
    entry("Guides", "Build", "Build from Guides", "用调整后的关节生成骨架、蒙皮和控制器", "build")
    entry("Guides", "Clear", "Clear Guides", "关闭临时预览并恢复视角", "clear")
    menus.refresh_all_widgets()
