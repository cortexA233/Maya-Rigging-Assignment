"""Run with Unreal Editor 5.8 in a disposable project with Mesh to Rig enabled."""
from math import dist
from pathlib import Path
from uuid import uuid4

import unreal as ue
import mesh_to_rig as rig
from mesh_to_rig import binding, deformation
from mesh_to_rig.controls import bone
from mesh_to_rig.guides import orient
from mesh_to_rig.topology import Topology


# Profile, static input, facing or chain axis, skin mode, guides excluding root.
CASES = [
    ("Biped", "Man_Quaternius/Man.glb", "+Y", "Smooth", 19),
    ("Biped", "Woman_Quaternius/Woman.glb", "+X", "Smooth", 19),
    ("Quadruped", "Fox_Khronos/Fox_Static.glb", "+Y", "Smooth", 21),
    ("Quadruped", "ShibaInu_Quaternius/ShibaInu.glb", "+Y", "Smooth", 17),
    ("Hexapod", "WorkerAnt_mujtaba-io/WorkerAnt.glb", "-Y", "Smooth", 21),
    ("Hexapod", "StagBeetle_Vinish/StagBeetle.glb", "+Y", "Auto", 21),
    ("Spider", "Spider_Quaternius/Spider_Static.glb", "+Y", "Smooth", 27),
    ("Spider", "BlockSpider_jeremy/BlockSpider.glb", "-X", "Smooth", 27),
    ("Vehicle", "Sedan_Kenney/sedan.fbx", "+Y", "Rigid", 5),
    ("Vehicle", "Pickup_Quaternius/Pickup.fbx", "+Y", "Rigid", 5),
    ("Chain", "Fish_Quaternius/Fish.glb", "-Y", "Smooth", 8),
    ("Chain", "Snake_Quaternius/Snake.glb", "+Z", "Smooth", 8),
    ("Custom", "DeskLamp_Quaternius/DeskLamp.glb", "+Y", "Rigid", 2),
    ("Custom", "DeskFan_CreativeTrio/DeskFan.glb", "+Y", "Rigid", 2),
]

# Mesh-local cm. Place the second pivot at the lamp hinge or the fan hub.
CUSTOM = {
    "DeskLamp": ((0, 0, 3.5), (0, 9.5, 49)),
    "DeskFan": ((0, -4, 16.5), (0, 1.6, 16.5)),
}


def import_static(path, folder):
    pipeline = ue.InterchangeGenericAssetsPipeline()
    pipeline.common_meshes_properties.force_all_mesh_as_type = ue.InterchangeForceMeshType.IFMT_STATIC_MESH
    pipeline.mesh_pipeline.combine_static_meshes_behavior = ue.InterchangeCombineStaticMeshesBehavior.ALL
    pipeline.mesh_pipeline.import_skeletal_meshes = False
    pipeline.animation_pipeline.import_animations = False
    params = ue.ImportAssetParameters()
    params.is_automated = True
    params.replace_existing = False
    params.destination_name = "SM_" + path.stem
    params.override_pipelines = [ue.SoftObjectPath(pipeline.get_path_name())]
    manager = ue.InterchangeManager.get_interchange_manager_scripted()
    assets = manager.import_asset(folder, manager.create_source_data(str(path)), params)
    meshes = [a for a in assets if isinstance(a, ue.StaticMesh)]
    assert len(meshes) == 1, path
    for asset in assets:
        if not ue.EditorAssetLibrary.save_loaded_asset(asset, False):
            raise RuntimeError(f"Could not save {asset.get_path_name()}")
    return meshes[0]


def check_fk(name, mesh, instance, guides):
    # The stock audit has no IK or wheel probes for Chain and Custom.
    h = instance.get_hierarchy()
    initial = {key: h.get_global_transform(bone(key)) for key in guides.positions}
    joint = "tip" if name in CUSTOM else "link_04"
    ctrl = deformation.control(joint + "_ctrl")
    pose = h.get_global_transform(ctrl)
    rotation = {"DeskFan": ue.Rotator(pitch=25), "Fish": ue.Rotator(yaw=25)}.get(name, ue.Rotator(roll=25))
    pose.rotation = rotation.quaternion() * pose.rotation
    h.set_global_transform(ctrl, pose)
    assert instance.execute("Forwards Solve")
    skin = ue.SkinWeightModifier()
    assert skin.set_skeletal_mesh(mesh)
    points, _ = binding.skin_geometry(mesh, skin.get_num_vertices())
    weights = [{str(k): v for k, v in skin.get_vertex_weights(i).items()} for i in range(len(points))]
    posed = deformation.estimate(points, weights, initial, h)
    # Pick vertices by geometry, independently of the new skin weights.
    samples = [(x, y, z, dist((x, y, z), b)) for (x, y, z), b in zip(points, posed)]
    if name == "Fish":
        moving = [d for x, y, z, d in samples if y < -75]  # tail
        fixed = [d for x, y, z, d in samples if y > 45]  # nose
    elif name == "Snake":
        moving = [d for x, y, z, d in samples if z > 130]  # head
        fixed = [d for x, y, z, d in samples if z < 5]
    elif name == "DeskFan":
        moving = [d for x, y, z, d in samples if abs(x) > 8]  # blades
        fixed = [d for x, y, z, d in samples if z < 2]
    else:
        moving = [d for x, y, z, d in samples if y > 20]  # lamp shade
        fixed = [d for x, y, z, d in samples if z < 2]
    assert moving and fixed and min(moving) > 1 and max(fixed) < 0.01, name


def check_insect(name, mesh, guides):
    """Check the actual test fixture geometry, independently of the solver's part assignments."""
    skin = ue.SkinWeightModifier()
    assert skin.set_skeletal_mesh(mesh)
    points, faces = binding.skin_geometry(mesh, skin.get_num_vertices())
    if name == "WorkerAnt":
        for chain in guides.limbs:
            knee = guides.positions[chain.bend]
            assert min(dist(knee, p) for p in points) < 4, (name, chain.bend, knee)
            assert guides.positions[chain.end][2] < 1, chain.end
        return
    topology = Topology(points, faces)
    checked = 0
    legs = {n for limb in guides.limbs for n in limb.joints}
    seen = set()
    for part in topology.parts:
        pts = [points[i] for i in part.vertices]
        # The two broad wing covers, thorax plates, folded wings, eyes and antennae.
        stationary = (len(pts) > 200 or max(p[2] for p in pts) - min(p[2] for p in pts) < 0.01
                      or min(p[1] for p in pts) > 48 and min(p[2] for p in pts) > 30)
        for i in part.vertices:
            row = skin.get_vertex_weights(i)
            if stationary:
                assert not legs.intersection(map(str, row)), (name, i, row)
                checked += 1
            seen.update(map(str, row))
    assert checked >= 3000 and legs <= seen, (checked, legs - seen)


def run():
    root = Path(__file__).resolve().parent
    output = "/Game/MeshToRigChecks_" + uuid4().hex[:8]
    review = []
    poses = 0
    for profile, relative, axis, skin, count in CASES:
        path = root / relative
        ue.log(f"MTRTEST {profile} {path.name}")
        source = import_static(path, f"{output}/Inputs/{path.stem}")
        guides = rig.fit(source, profile, axis, segments=8)
        assert len(guides.positions) == count, path
        expected_ik = {"Biped": 4, "Quadruped": 4, "Hexapod": 6, "Spider": 8}
        assert len(guides.limbs) == expected_ik.get(profile, 0), path
        if profile == "Biped":
            forward = ue.Vector(*orient((1, 0, 0), guides.axes))
            for chain in guides.limbs:
                if chain.end.startswith("foot"):
                    a, b, c = (ue.Vector(*guides.positions[n]) for n in chain.joints)
                    line = (c - a).normal()
                    side = b - a - line * (b - a).dot(line)
                    assert side.normal().dot(forward) > .95, (path.stem, chain.end)
        if profile == "Vehicle":
            wheels = {n for n, spec in guides.modules.items() if spec["label"] == "Wheel"}
            assert len(wheels) == 4, path
            assert {n for n in wheels if guides.modules[n]["steer"]} == {"wheel_front_l", "wheel_front_r"}, path
        if profile == "Custom":
            guides.positions["base"], guides.positions["tip"] = CUSTOM[path.stem]
        mesh, bp = rig.generate(source, guides=guides, skin=skin, output=output + "/Rigs")
        if profile == "Hexapod":
            check_insect(path.stem, mesh, guides)
        instance = bp.create_control_rig()
        assert instance.execute("Forwards Solve")
        hierarchy = instance.get_hierarchy()
        for limb in guides.limbs:
            for start, end in zip(limb.joints, limb.joints[1:]):
                joint = hierarchy.get_global_transform(bone(start))
                direction = hierarchy.get_global_transform(bone(end)).translation - joint.translation
                assert joint.rotation.vector_forward().dot(direction.normal()) > .999, (path.stem, start)
        report = rig.audit_deformation(mesh, bp, guides)
        deformation.save_report(report)
        if profile in ("Chain", "Custom"):
            assert report["status"] == "no_ik_or_wheels", report["warnings"]
            check_fk(path.stem, mesh, instance, guides)
        else:
            assert report["status"] == "pass", report["warnings"]
        assert instance.execute("Backwards Solve")
        stress = rig.stress_test(mesh, bp, guides)
        poses += len(stress["poses"])
        if stress["warnings"]:
            review.append(path.stem)
        if path.stem == "WorkerAnt":
            assert max(p["max_edge_ratio"] for p in stress["poses"].values()) < 1.8
        if path.stem == "StagBeetle":
            assert max(p["max_drift_cm"] or 0 for p in stress["poses"].values()) < .001
        ue.log(f"MTRTEST STRESS {path.stem}: {stress['status']} ({len(stress['poses'])} poses)")
    ue.log(f"MTRTEST STRESS SUMMARY {poses} poses, manual review {review}")
    ue.log(f"MTRTEST MODELS PASS {len(CASES)} {output}")


if __name__ == "__main__":
    run()
