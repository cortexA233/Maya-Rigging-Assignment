"""Run in the unpacked 2.0 demo. Inspect the level, tracks, rigs and both baked clips."""
import json
from math import dist
from pathlib import Path

import unreal as ue
from mesh_to_rig.controls import bone
from mesh_to_rig.deformation import estimate
from mesh_to_rig.panel import open_panel
from mesh_to_rig.stress import read_setup, StressSession


def inspect_clip(mesh, clip):
    guides = read_setup(mesh)[1]
    bp = mesh.get_editor_property("default_animating_rig")
    check = StressSession(mesh, bp, guides)
    instance = bp.create_control_rig()
    assert instance.execute("Forwards Solve")
    hierarchy = instance.get_hierarchy()
    rest = {n: hierarchy.get_global_transform(bone(n), True) for n in ("root", *guides.positions)}
    count = clip.data_model_interface.get_number_of_keys()
    assert count == 97 and clip.get_editor_property("skeleton") == mesh.skeleton
    first = None
    maximum = drift = 0.
    for frame in range(count):
        for name in rest:
            pose = ue.AnimationLibrary.get_bone_pose_for_frame(clip, name, frame, False)
            hierarchy.set_local_transform(bone(name), pose)
        points = estimate(check.points, check.weights, rest, hierarchy)
        stats, marks = check.check.measure(points)
        assert not marks and not stats["intersection_check_limited"], (frame, list(marks), stats)
        if first is None:
            first = points
        for name in ("foot_l", "foot_r"):
            p = hierarchy.get_global_transform(bone(name)).translation
            drift = max(drift, (p - rest[name].translation).length())
        maximum = max(maximum, max(map(dist, first, points)))
    loop = max(map(dist, first, points))
    assert drift < .05 and maximum > 20 and loop < .01, (drift, maximum, loop)
    return dict(samples=count, ankle_drift_cm=drift, max_displacement_cm=maximum, loop_error_cm=loop)


def run():
    folder = Path(ue.Paths.convert_relative_path_to_full(ue.Paths.project_dir()))
    info = json.loads((folder / "demo.json").read_text(encoding="utf8"))
    inputs = json.loads((folder / "results.json").read_text(encoding="utf8"))
    actors = ue.get_editor_subsystem(ue.EditorActorSubsystem).get_all_level_actors()
    world = ue.get_editor_subsystem(ue.UnrealEditorSubsystem).get_editor_world()
    assert world.get_path_name() == "/Game/Demo/Stage.Stage", world
    assert len(inputs) == 14
    for name, row in inputs.items():
        asset = ue.load_asset(row["mesh"])
        assert read_setup(asset)[0].get_path_name() == row["source"], name
        assert asset.get_editor_property("default_animating_rig").create_control_rig().execute("Forwards Solve")
    retarget = ue.IKRetargeterController.get_controller(ue.load_asset(info["retargeter"]))
    assert all(str(retarget.get_source_chain(n)) == n for n in info["chains"])
    sequence = ue.load_asset("/Game/Demo/LS_Balance")
    editor = ue.LevelSequenceEditorBlueprintLibrary
    previous = editor.get_current_level_sequence()
    try:
        assert editor.open_level_sequence(sequence)
        editor.set_global_position(ue.MovieSceneSequencePlaybackParams(
            frame=ue.FrameTime(ue.FrameNumber(48)), position_type=ue.MovieScenePositionType.FRAME,
            update_method=ue.UpdatePositionMethod.JUMP))
        editor.force_update()
        assert len(sequence.get_bindings()) == 2
        assert all(editor.get_bound_objects(sequence.get_binding_id(b)) for b in sequence.get_bindings())
    finally:
        editor.close_level_sequence()
        if previous:
            editor.open_level_sequence(previous)
    assert open_panel().find_child_widget_by_name("CanvasPanel_0").get_children_count() == 1
    report = {}
    for label, (path, animation) in info["assets"].items():
        mesh, clip = ue.load_asset(path), ue.load_asset(animation)
        actor = next(a for a in actors if isinstance(a, ue.SkeletalMeshActor)
                     and a.skeletal_mesh_component.get_skeletal_mesh_asset() == mesh)
        assert actor.skeletal_mesh_component.get_editor_property("AnimationData").anim_to_play == clip
        report[label] = inspect_clip(mesh, clip)
    assert set(report) == {"Source", "Target"}
    (folder / "Saved/demo_validation.json").write_text(json.dumps(report, indent=2)+"\n", encoding="utf8")
    ue.log("MTRTEST DEMO PASS 14 rigs + 194 samples")


if __name__ == "__main__":
    run()
