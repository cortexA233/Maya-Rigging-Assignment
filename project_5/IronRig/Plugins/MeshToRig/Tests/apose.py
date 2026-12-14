"""Optional IronRig fixture. Run only in a disposable project with the static A-pose."""
from math import dist

import unreal as ue
import mesh_to_rig as mtr
from mesh_to_rig.binding import read_mesh
from mesh_to_rig.discovery import classify
from mesh_to_rig.guides import Surface
from mesh_to_rig.profiles import biped
from mesh_to_rig.skinning import compute_weights


def run(source):
    dynamic, points, faces = read_mesh(source)
    assert not ue.GeometryScript_BoneWeights.mesh_has_bone_weights(dynamic)[1]
    guess = mtr.recommend(source)
    assert (guess["profile"], guess["facing"], guess["skin"]) == ("Biped", "+Y", "Smooth")
    assert not guess["ambiguous"]
    guides = mtr.fit_smart(source)
    assert len(guides.limbs) == 4 and len(guides.positions) == 19

    # Bounds measured on the fixture's shoulder caps, elbow creases, wrists and ankles.
    for suffix, sign in (("_l", 1), ("_r", -1)):
        for joint, low, high, bottom, top in (("upperarm", 15, 23, 143, 154),
                                               ("lowerarm", 26, 36, 118, 130),
                                               ("hand", 39, 46, 94, 104),
                                               ("foot", 8, 18, 7, 16)):
            x, _, z = guides.positions[joint + suffix]
            assert low <= sign*x <= high and bottom <= z <= top, (joint, suffix, x, z)

    def transform(point):
        x, y, z = point
        return -y*.75 + 10, x*.75 - 20, z*.75 + 5

    rotated = [transform(p) for p in points]
    rotated_guess = classify(rotated, faces)
    assert (rotated_guess["profile"], rotated_guess["facing"]) == ("Biped", "-X")
    surface = Surface(rotated, faces, rotated_guess["facing"])
    aligned = surface.to_mesh(biped(surface, 8))
    for name, point in guides.positions.items():
        assert dist(transform(point), aligned.positions[name]) < .01, name
    a = compute_weights(points, faces, guides, "Smooth")
    b = compute_weights(rotated, faces, aligned, "Smooth")
    assert max(abs(u.get(n, 0)-v.get(n, 0)) for u, v in zip(a, b) for n in u.keys() | v.keys()) < .001

    mesh, bp = mtr.generate(source, guides=guides, skin=guess["skin"], output="/Game/TestAPose")
    assert len(bp.get_hierarchy().get_bones()) == 20
    assert mtr.audit_deformation(mesh, bp, guides)["status"] == "pass"
    report = mtr.stress_test(mesh, bp, guides)
    assert len(report["poses"]) == 6 and report["status"] == "pass", report["warnings"]
    ue.log("MTRTEST APOSE PASS")


if __name__ == "__main__":
    run(ue.load_asset("/Game/APose/SM_APose"))
