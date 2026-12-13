"""Shared menus for the level editor and the Content Browser."""

import unreal as ue

from .localization import ui_text
from .profiles import PROFILES


OWNER = "MeshToRig"
ENTRY_OWNER = ue.ToolMenuOwner(OWNER)
LABEL = "Mesh to Rig"
HINT = ui_text("Choose a profile to rig a Static Mesh and generate a native Control Rig.",
               "选择体型并从静态网格体生成骨架、蒙皮和原生 Control Rig")
TOOLBAR = "LevelEditor.LevelEditorToolBar.User"


def populate(menu):
    menu.add_section("Fit", "Static Mesh")
    menu.add_section("Guides", "Guide Preview")
    menu.add_section("Samples", "Examples")

    def entry(section, name, label, hint, action, profile=None):
        item = ue.ToolMenuEntry(name=name, owner=ENTRY_OWNER, type=ue.MultiBlockType.MENU_ENTRY)
        item.set_label(label)
        item.set_tool_tip(hint)
        item.set_string_command(ue.ToolMenuStringCommandType.PYTHON, "",
                                f"import mesh_to_rig.editor as mtr; mtr.run({action!r}, {profile!r})")
        menu.add_menu_entry(section, item)

    for i, name in enumerate(PROFILES):
        entry("Fit", f"Fit{i}", name + "…",
              ui_text("Choose a mesh, axis and skinning mode.", "选择模型、朝向和蒙皮方式"), "fit", name)
    entry("Guides", "Build", "Build from Guides",
          ui_text("Build the skeleton, skin weights and controls from the adjusted guides.",
                  "用调整后的关节生成骨架、蒙皮和控制器"), "build")
    entry("Guides", "Clear", "Clear Guides",
          ui_text("Remove the guides and restore the viewport camera.", "关闭临时预览并恢复视角"), "clear")
    entry("Samples", "CreateSamples", ui_text("Create Sample Meshes", "生成示例静态模型"),
          ui_text("Create Hound, Beetle, Spider and Rover in /Game/MeshToRigSamples.",
                  "在 /Game/MeshToRigSamples 下创建四足兽、甲虫、蜘蛛和四轮车。"), "samples")


def install_menu():
    menus = ue.ToolMenus.get()
    menus.unregister_owner_by_name(OWNER)

    for path, section in (("LevelEditor.MainMenu.Tools", OWNER),
                          ("ContentBrowser.AssetContextMenu.StaticMesh", "GetAssetActions")):
        parent = menus.extend_menu(path)
        populate(parent.add_sub_menu(OWNER, section, OWNER, LABEL, HINT))

    # The slim level toolbar normally hides labels. Keep the name beside the rig icon.
    button = ue.ToolMenuEntry(name=OWNER, owner=ENTRY_OWNER, type=ue.MultiBlockType.TOOL_BAR_COMBO_BUTTON,
                              style_name_override="CalloutToolbar")
    button.set_label(LABEL)
    button.set_tool_tip(HINT)
    button.set_icon("ControlRigEditorStyle", "ClassIcon.ControlRigBlueprint")
    menus.extend_menu(TOOLBAR).add_menu_entry(OWNER, button)
    populate(menus.extend_menu(f"{TOOLBAR}.{OWNER}"))
    menus.refresh_all_widgets()
