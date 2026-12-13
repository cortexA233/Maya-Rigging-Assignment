"""UE details dialogs operating on the active level preview."""
from pathlib import Path

import unreal as ue

from . import editing
from .localization import ui_text
from .menus import install_menu


@ue.uclass()
class MeshRigGuideSettings(ue.Object):
    joint = ue.uproperty(str, meta={"DisplayName": ui_text("Guide Name", "关节名")})
    parent_joint = ue.uproperty(str, meta={"DisplayName": ui_text("Parent Name", "父关节名")})
    position = ue.uproperty(ue.Vector, meta={"DisplayName": ui_text("Mesh Position (cm)", "模型坐标 (cm)")})


@ue.uclass()
class MeshRigSaveSettings(ue.Object):
    profile = ue.uproperty(str, meta={"DisplayName": ui_text("New Profile Name", "新模板名")})


def dialog(title, settings):
    options = ue.EditorDialogLibraryObjectDetailsViewOptions()
    options.show_object_name = False
    options.allow_search = False
    options.min_width = 580
    return ue.EditorDialog.show_object_details_view("Mesh to Rig · " + title, settings, options)


def selected_guide(preview, required=True):
    selected = preview.actors.get_selected_level_actors()
    if not selected and not required:
        return "root"
    if len(selected) == 1:
        for name, actor in preview.markers.items():
            if actor == selected[0]:
                return name
    raise ValueError(ui_text("Select one guide sphere in the viewport or Outliner.",
                             "请在视口或大纲中选择一个引导关节。"))


def run(preview, action):
    if not preview or not ue.SystemLibrary.is_valid(preview.model):
        raise ValueError(ui_text("Start a profile with Review Joint Guides enabled.",
                                 "请先选择模板并启用关节预览。"))
    if action == "undo":
        preview.undo()
        return
    tree = preview.read()
    if action == "save":
        options = MeshRigSaveSettings()
        options.profile = "MyProfile"
        if dialog(ui_text("Save as Profile", "另存为模板"), options):
            data = editing.profile_data(tree, preview.facing, preview.low, preview.high)
            config = Path(ue.Paths.convert_relative_path_to_full(ue.Paths.project_config_dir()))
            path = editing.save_profile(config / "MeshToRig", options.profile.strip(), data)
            install_menu()
            ue.log(f"Mesh to Rig: saved {path}")
        return
    selected = selected_guide(preview, required=action != "add")
    if action in ("add", "modify"):
        add = action == "add"
        options = MeshRigGuideSettings()
        options.joint = "new_joint" if add else selected
        options.parent_joint = selected if add else tree.parents[selected]
        point = ue.Vector(*tree.positions.get(selected, (0, 0, 0)))
        options.position = point + ue.Vector(0, 0, preview.span * 0.1) if add else point
        title = ui_text("Add Child", "添加子关节") if add else ui_text("Edit Guide", "编辑关节")
        if dialog(title, options):
            name = options.joint.strip()
            updated = editing.set_joint(tree, None if add else selected, name, options.parent_joint.strip(),
                                        options.position.to_tuple())
            preview.apply(updated, name)
    elif action == "delete":
        count = len(editing.branch(tree, selected))
        message = ui_text(f"Delete {selected} and its descendants ({count} joints)?",
                          f"删除 {selected} 及其子关节（共 {count} 个）？")
        if ue.EditorDialog.show_message("Mesh to Rig", message, ue.AppMsgType.YES_NO) == ue.AppReturnType.YES:
            preview.apply(editing.remove_branch(tree, selected), tree.parents[selected])
    elif action in ("mirror", "duplicate"):
        updated, name = editing.copy_branch(tree, selected, preview.facing, preview.low, preview.high,
                                            mirror=action == "mirror")
        preview.apply(updated, name)
    else:
        raise ValueError(f"Unknown guide operation {action}.")
