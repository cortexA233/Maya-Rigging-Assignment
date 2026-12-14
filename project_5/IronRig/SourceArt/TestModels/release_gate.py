"""Strict checks for the fixed fourteen-model release set, independent of UE."""
from math import isfinite

ADJUSTED = {"Woman": "lift_foot_l", "StagBeetle": "head_turn"}


def accept(name, report, expected_count):
    poses = report["poses"]
    expected = {ADJUSTED[name]} if name in ADJUSTED else set()
    adjustments = report["adjustments"]
    if (report["warnings"] or report["status"] != ("adjusted" if expected else "pass")
            or len(poses) != expected_count or set(adjustments) != expected or not expected <= poses.keys()
            or any(not isfinite(v) or v <= 0 for v in adjustments.values())):
        raise ValueError(f"{name}: unexpected stress result ({len(poses)} poses, "
                         f"{report['status']}, {adjustments}, {report['warnings']})")
    for key, pose in poses.items():
        if pose["intersection_check_limited"] or pose["new_intersections"]:
            raise ValueError(f"{name}/{key}: incomplete or failed intersection check")
    return len(poses)
