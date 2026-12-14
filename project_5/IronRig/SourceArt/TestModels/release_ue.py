"""Build, feature tests and cold persistence checks in separate UE processes."""
import json
from pathlib import Path
import runpy

import unreal as ue
from mesh_to_rig.stress import read_setup


def execute():
    project = Path(ue.Paths.convert_relative_path_to_full(ue.Paths.project_dir()))
    tests = project / "Plugins/MeshToRig/Tests"
    state = project / "results.json"
    if not __debug__:
        raise RuntimeError("Release assertions disabled")
    if not state.exists():
        results = runpy.run_path(str(Path(__file__).with_name("verify_models.py")))["run"]()
        state.write_text(json.dumps(results))
        runpy.run_path(str(tests / "acceptance.py"))
        paths = {key: results[name]["source"] for key, name in
                 (("Fox", "Fox_Static"), ("Spider", "Spider_Static"), ("Sedan", "sedan"))}
        runpy.run_path(str(tests / "isolation.py"))["run"](paths)
        ue.log("MTRTEST RELEASE BUILT")
        return

    results = json.loads(state.read_text())
    for name, data in results.items():
        mesh = ue.load_asset(data["mesh"])
        bp = mesh.get_editor_property("default_animating_rig")
        assert mesh.skeleton and bp.get_preview_mesh() == mesh
        assert read_setup(mesh)[0].get_path_name() == data["source"]
        assert bp.create_control_rig().execute("Forwards Solve"), name
    feature_path = project / "features.json"
    if feature_path.exists():
        features = json.loads(feature_path.read_text())
        from mesh_to_rig import SkinEdits
        from mesh_to_rig.localization import ui_text
        assert ui_text("en", "zh") == "zh"
        mesh = ue.load_asset(features["workflow"]["rebuilt"])
        assert features["workflow"]["locked_id"] in SkinEdits(mesh).locked
        api = ue.get_editor_subsystem(ue.SkeletalMeshEditorSubsystem)
        assert [api.get_num_verts(mesh, i) for i in range(api.get_lod_count(mesh))] == features["workflow"]["lod_vertices"]
        assert mesh.get_editor_property("default_animating_rig").create_control_rig().execute("Forwards Solve")
        transfer = features["transfer"]
        sequence = ue.load_asset(transfer["animation"])
        assert sequence.get_editor_property("skeleton") == ue.load_asset(results["Man"]["mesh"]).skeleton
        pose = ue.AnimationLibrary.get_bone_pose_for_frame
        assert abs(pose(sequence, "head", 4, False).rotation.rotator().yaw-20) < .1
        assert pose(sequence, "root", 8, False).translation.y > 7
        runpy.run_path(str(tests / "transfer.py"))["check_crouch"](
            ue.load_asset(results["Man"]["mesh"]), ue.load_asset(transfer["squat"]))
        retargeter = ue.load_asset(transfer["retargeter"])
        ctl = ue.IKRetargeterController.get_controller(retargeter)
        assert all(str(ctl.get_source_chain(n)) == n for n in transfer["chains"])
        runpy.run_path(str(tests / "panel.py"))["run"](results)
        ue.log("MTRTEST PERSISTENCE PASS")
        return
    features = {}
    for test in ("motion", "posing", "weight_edit", "discovery", "locomotion", "workflow", "transfer", "panel"):
        features[test] = runpy.run_path(str(tests / (test + ".py")))["run"](results)
    feature_path.write_text(json.dumps(features, allow_nan=False))
    ue.log(f"MTRTEST RELOADED {len(results)}")


execute()
