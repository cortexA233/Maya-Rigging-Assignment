"""Check both sides of a real wheel/trim regression, without using an existing user rig."""
import unreal as ue
import mesh_to_rig as rig
from mesh_to_rig import binding, editing
from mesh_to_rig.samples import create_samples
from mesh_to_rig.topology import Topology


def test():
    source = create_samples()["Vehicle"]
    _, points, faces = binding.read_mesh(source)
    g = rig.fit(source, "Vehicle")
    # The rover's highest component is the roof. It must not turn with a front wheel.
    topology = Topology(points, faces)
    roof = max(topology.parts, key=lambda p: max(points[i][2] for i in p.vertices))
    bad = editing.assign_parts(g, [roof.key], "wheel_front_l")
    for tree, status in [(bad, "review"), (g, "pass")]:
        mesh, asset = rig.generate(source, guides=tree, skin="Rigid", output="/Game/TestDrift")
        report = rig.audit_deformation(mesh, asset, tree)
        assert report["status"] == status, report
        assert (report["probes"]["travel_cm"]["max_drift_cm"] > 1) == (status == "review")
    ue.log("MTRTEST DEFORMATION PASS")


test()
