"""Executed in two separate editor processes by release.py."""
import json
from pathlib import Path
import runpy

import unreal as ue
from mesh_to_rig.stress import read_setup


def execute():
    project = Path(ue.Paths.convert_relative_path_to_full(ue.Paths.project_dir()))
    tests = project / "Plugins/MeshToRig/Tests"
    state = project / "results.json"
    if not state.exists():
        if not __debug__:
            raise RuntimeError("Release assertions disabled")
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
    features = {}
    for test in ("motion", "posing", "weight_edit", "discovery"):
        features[test] = runpy.run_path(str(tests / (test + ".py")))["run"](results)
    (project / "features.json").write_text(json.dumps(features, allow_nan=False))
    ue.log(f"MTRTEST RELOADED {len(results)}")


execute()
