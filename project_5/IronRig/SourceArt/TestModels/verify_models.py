"""Run with Unreal Editor 5.8 in a disposable project with Mesh to Rig enabled."""
import hashlib
import json
import runpy
from math import dist
from pathlib import Path
from uuid import uuid4

import unreal as ue
import mesh_to_rig as rig
from mesh_to_rig import binding, deformation
from mesh_to_rig.controls import bone
from mesh_to_rig.guides import orient
from mesh_to_rig.shape import ShapeCheck
from mesh_to_rig.topology import Topology


# Profile, static input, facing or chain axis, skin mode, guides excluding root.
CASES = [
    ("Biped", "Man_Quaternius/Man.glb", "+Y", "Smooth", 19),
    ("Biped", "Woman_Quaternius/Woman.glb", "+X", "Smooth", 19),
    ("Quadruped", "Fox_Khronos/Fox_Static.glb", "+Y", "Smooth", 21),
    ("Quadruped", "ShibaInu_Quaternius/ShibaInu.glb", "+Y", "Smooth", 17),
    ("Hexapod", "WorkerAnt_mujtaba-io/WorkerAnt.glb", "-Y", "Smooth", 27),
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


def check_biped_motion(name, mesh, bp, guides):
    """Measure the two T-pose fixtures in mesh space, independently of the binding masks."""
    points, faces, weights = deformation.read_binding(mesh)
    lateral = 0 if name == "Man" else 1
    floor = min(p[2] for p in points)
    height = max(p[2] for p in points) - floor
    core = [i for i, p in enumerate(points)
            if .46 < (p[2] - floor) / height < .78 and abs(p[lateral]) < .068 * height]
    assert len(core) > 250
    positive_left = name == "Man"
    for point, row in zip(points, weights):
        if point[2] < floor + height * .75:
            assert "head" not in row, (name, point, row)
        if point[2] < floor + height * .4 and abs(point[lateral]) > 1:
            opposite = "_r" if (point[lateral] > 0) == positive_left else "_l"
            assert not any(n.endswith(opposite) for n in row), (name, point, row)
    surface = ShapeCheck(points, faces, Topology(points, faces).part_at)
    forward = ue.Vector(*orient((1, 0, 0), guides.axes))
    for side in ("l", "r"):
        hand = "hand_" + side
        instance = bp.create_control_rig()
        assert instance.execute("Forwards Solve")
        hierarchy = instance.get_hierarchy()
        rest = {n: hierarchy.get_global_transform(bone(n)) for n in guides.positions}
        goal = deformation.control(hand + "_ik_ctrl")
        target = hierarchy.get_global_transform(goal)
        shoulder = rest["upperarm_" + side].translation
        reach = rest[hand].translation - shoulder
        direction = reach.normal()
        up = ue.Vector(0, 0, 1)
        target.translation += (up - direction * up.dot(direction)) * (.16 * reach.length()) - reach * .23
        hierarchy.set_control_value(deformation.control(hand + "_ik"), hierarchy.make_control_value_from_float(1.0))
        hierarchy.set_global_transform(goal, target)
        assert instance.execute("Forwards Solve")
        sign = 1 if rest[hand].translation.to_tuple()[lateral] > 0 else -1
        opposite = [i for i, p in enumerate(points) if sign * p[lateral] < -.2 * height]
        palm = [i for i, p in enumerate(points) if sign * p[lateral] > .4 * height]

        def check_arm(mode, pose):
            posed = deformation.estimate(points, weights, rest, pose)
            movement = [dist(a, b) for a, b in zip(points, posed)]
            drift = max(movement[i] for i in core + opposite)
            assert opposite and palm and min(movement[i] for i in palm) > 5
            assert drift < .01, (name, hand, mode, "torso or opposite arm drift (cm)", drift)
            ue.log(f"MTRTEST ISOLATION {name} {hand} {mode} core={len(core)} drift_cm={drift:.6f}")

        check_arm("IK", hierarchy)
        instance = bp.create_control_rig()
        assert instance.execute("Forwards Solve")
        hierarchy = instance.get_hierarchy()
        hierarchy.set_control_value(deformation.control(hand + "_ik"), hierarchy.make_control_value_from_float(0.0))
        fk = deformation.control("upperarm_" + side + "_ctrl")
        target = hierarchy.get_global_transform(fk)
        turn = ue.Rotator(pitch=25) if lateral == 0 else ue.Rotator(roll=25)
        target.rotation = turn.quaternion() * target.rotation
        hierarchy.set_global_transform(fk, target)
        assert instance.execute("Forwards Solve")
        check_arm("FK", hierarchy)

        # The original near-vertical stress probe steps toward mesh +Y. Also
        # exercise a stride toward the character's own forward axis.
        foot = "foot_" + side
        instance = bp.create_control_rig()
        assert instance.execute("Forwards Solve")
        hierarchy = instance.get_hierarchy()
        goal = deformation.control(foot + "_ik_ctrl")
        target = hierarchy.get_global_transform(goal)
        delta = rest["thigh_" + side].translation - target.translation
        target.translation += delta * .23 + forward * (.16 * delta.length())
        hierarchy.set_global_transform(goal, target)
        assert instance.execute("Forwards Solve")
        assert (hierarchy.get_global_transform(bone(foot)).translation - target.translation).length() < .01
        posed = deformation.estimate(points, weights, rest, hierarchy)
        stats, marks = surface.measure(posed)
        assert not marks and not stats["intersection_check_limited"], (name, foot, stats)
        ue.log(f"MTRTEST FORWARD STEP PASS {name} {foot}")
    skull = [row for p, row in zip(points, weights) if p[2] > floor + height * .93]
    assert len(skull) > 100 and all(row.get("head", 0) > .999 for row in skull), name


def check_curled_tail(mesh):
    points, _, weights = deformation.read_binding(mesh)
    tail = [row for p, row in zip(points, weights) if p[1] < -10 and p[2] > 50]
    assert len(tail) > 150 and all(not any(n.startswith("hind_") for n in row) for row in tail)


def check_insect(name, mesh, guides):
    """Check the actual test fixture geometry, independently of the solver's part assignments."""
    skin = ue.SkinWeightModifier()
    assert skin.set_skeletal_mesh(mesh)
    points, faces = binding.skin_geometry(mesh, skin.get_num_vertices())
    if name == "WorkerAnt":
        for chain in guides.limbs:
            assert len(chain.joints) == 4
            ankle = guides.positions[chain.joints[-2]]
            assert 3 < ankle[2] < 6 and min(dist(ankle, p) for p in points) < 1, ankle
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


def check_clearance(name, mesh, bp, guides):
    """Replay the original targets in both directions on each generated native rig."""
    points, faces, weights = deformation.read_binding(mesh)
    surface = ShapeCheck(points, faces, Topology(points, faces).part_at)
    stepping = name == "Woman"
    channel = deformation.control("foot_clearance" if stepping else "head_clearance")
    forward = ue.Vector(*orient((1, 0, 0), guides.axes))
    for sign in (1, -1):
        rig_instance = bp.create_control_rig()
        assert rig_instance.execute("Forwards Solve")
        h = rig_instance.get_hierarchy()
        rest = {n: h.get_global_transform(bone(n)) for n in guides.positions}
        side = "_l" if sign > 0 else "_r"
        joint = "foot" + side if stepping else "head"
        goal = deformation.control(joint + ("_ik_ctrl" if stepping else "_ctrl"))
        original = h.get_global_transform(goal)
        if stepping:
            delta = rest["thigh" + side].translation - original.translation
            inward = ue.Vector(0, sign, 0)
            axis = delta.normal()
            lift = delta * .23 + (inward - axis * inward.dot(axis)) * (delta.length() * .16)
            other = "foot_r" if sign > 0 else "foot_l"
        steps = 20 if stepping else 25
        for i in range(steps + 1):
            t = h.get_global_transform(goal)
            if stepping:
                t.translation = original.translation + lift * (i / steps)
            else:
                t.rotation = ue.Rotator(yaw=sign * i).quaternion() * original.rotation
            h.set_global_transform(goal, t)
            assert rig_instance.execute("Forwards Solve")
            actual = h.get_global_transform(bone(joint))
            shift = actual.translation - t.translation
            # Only forward clearance is permitted. Keep the input and planted foot intact.
            assert (h.get_global_transform(goal).translation - t.translation).length() < .001
            assert (shift - forward * shift.dot(forward)).length() < .001
            assert -.001 <= shift.dot(forward) <= (15 if stepping else 6)
            if stepping:
                assert (h.get_global_transform(bone(other)).translation - rest[other].translation).length() < .001
            else:
                assert abs(actual.rotation.rotator().yaw - sign * i) < .001
            posed = deformation.estimate(points, weights, rest, h)
            metrics, marks = surface.measure(posed)
            assert not metrics["intersection_check_limited"] and not marks, (name, sign, i, metrics)

        assert shift.length() > 1 and h.contains(channel)
        ue.log(f"MTRTEST CLEARANCE {name} {joint} sign={sign} samples={steps+1} offset_cm={shift.length():.5f}")
        for amount in (0., .5, 1.):
            h.set_control_value(channel, h.make_control_value_from_float(amount))
            assert rig_instance.execute("Forwards Solve")
            applied = h.get_global_transform(bone(joint)).translation - t.translation
            assert (applied - shift * amount).length() < .001
            if amount == 0:
                raw = deformation.estimate(points, weights, rest, h)
                metrics, _ = surface.measure(raw)
                assert metrics["new_intersections"] > 0 and not metrics["intersection_check_limited"]
                ue.log(f"MTRTEST BYPASS {name} {joint} sign={sign} pairs={metrics['new_intersections']}")
        assert rig_instance.execute("Backwards Solve") and rig_instance.execute("Forwards Solve")
        baked = deformation.estimate(points, weights, rest, h)
        assert max(map(dist, posed, baked)) < .01


def run():
    root = Path(__file__).resolve().parent
    output = "/Game/MeshToRigChecks_" + uuid4().hex[:8]
    accept = runpy.run_path(str(root / "release_gate.py"))["accept"]
    reference = json.loads((root.parents[2] / "assets/MeshToRig-1.5/validation.json").read_text())["models"]
    results = {}
    poses = 0
    for profile, relative, axis, skin, count in CASES:
        path = root / relative
        baseline = reference[path.stem]
        digest = hashlib.sha256(path.read_bytes()).hexdigest()
        if digest != baseline["sha256"] or path.stem in results:
            raise ValueError(f"Unexpected input: {path}")
        ue.log(f"MTRTEST {profile} {path.name}")
        source = import_static(path, f"{output}/Inputs/{path.stem}")
        dynamic = binding.read_mesh(source)[0]
        assert not ue.GeometryScript_BoneWeights.mesh_has_bone_weights(dynamic)[1], path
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
        if profile == "Biped":
            check_biped_motion(path.stem, mesh, bp, guides)
        if path.stem == "ShibaInu":
            check_curled_tail(mesh)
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
        if path.stem in ("Woman", "StagBeetle"):
            assert stress["status"] == "adjusted" and not stress["warnings"], stress["warnings"]
            case = "lift_foot_l" if path.stem == "Woman" else "head_turn"
            assert set(stress["adjustments"]) == {case}
            metrics = stress["poses"][case]
            if path.stem == "Woman":
                assert metrics["solver_error_cm"] < .001 and metrics["target_error_cm"] > 1
            check_clearance(path.stem, mesh, bp, guides)
        poses += accept(path.stem, stress, baseline["poses"])
        results[path.stem] = dict(profile=profile, sha256=digest, poses=len(stress["poses"]),
                                  status=stress["status"], adjustments=stress["adjustments"],
                                  mesh=mesh.get_path_name(), source=source.get_path_name())
        if path.stem == "WorkerAnt":
            assert not stress["warnings"], stress["warnings"]
            assert max(p["max_edge_ratio"] for p in stress["poses"].values()) < 1.8
        if path.stem == "StagBeetle":
            assert max(p["max_drift_cm"] or 0 for p in stress["poses"].values()) < .001
        ue.log(f"MTRTEST STRESS {path.stem}: {stress['status']} ({len(stress['poses'])} poses)")
    if poses != 78 or results.keys() != reference.keys():
        raise ValueError("Incomplete model or stress coverage")
    ue.log(f"MTRTEST STRESS SUMMARY {poses} poses, no warnings")
    ue.log(f"MTRTEST MODELS PASS {len(CASES)} {output}")
    return results


if __name__ == "__main__":
    run()
