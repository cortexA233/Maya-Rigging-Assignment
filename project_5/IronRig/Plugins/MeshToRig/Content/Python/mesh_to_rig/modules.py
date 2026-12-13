"""Compile per-guide labels into independent native rig operations."""
from dataclasses import dataclass
from math import isfinite

LABELS = ("FK", "TwoBoneIK", "Wheel")
ALLOWED = {"FK": set(), "TwoBoneIK": {"pole", "default_ik"}, "Wheel": {"radius_cm", "steer"}}


@dataclass(frozen=True)
class Limb:
    start: str
    bend: str
    end: str
    pole: tuple
    default_ik: bool


def positive(value):
    return type(value) in (float, int) and isfinite(value) and value > 0


def validate_module(name, module):
    if not isinstance(module, dict) or module.get("label") not in LABELS:
        raise ValueError(f"Unknown rig label on {name}. Choose FK, TwoBoneIK or Wheel.")
    label = module["label"]
    unknown = set(module) - {"label", "scale"} - ALLOWED[label]
    if unknown:
        raise ValueError(f"Unexpected {label} attributes on {name}: {sorted(unknown)}")
    if not positive(module.get("scale", 1)):
        raise ValueError(f"Control scale must be positive on {name}.")
    if label == "Wheel":
        if not positive(module.get("radius_cm")) or type(module.get("steer", False)) is not bool:
            raise ValueError(f"Wheel {name} needs a positive radius_cm and a boolean steer option.")
    if label == "TwoBoneIK":
        pole = module.get("pole", (0, 0, 1))
        if (not isinstance(pole, (tuple, list)) or len(pole) != 3 or not any(pole)
                or not all(type(x) in (int, float) and isfinite(x) for x in pole)
                or type(module.get("default_ik", True)) is not bool):
            raise ValueError(f"Check the fallback pole and default_ik on {name}.")


def resolve_limbs(parents, modules):
    """An IK label consumes its two direct ancestors. Reject contradictory solvers."""
    for name, module in modules.items():
        if name not in parents:
            raise ValueError(f"Missing guide {name}.")
        validate_module(name, module)
    busy = {n for n, m in modules.items() if m["label"] == "Wheel"}
    limbs = []
    for end, bend in parents.items():
        module = modules.get(end, {})
        if module.get("label") != "TwoBoneIK":
            continue
        start = parents.get(bend)
        if start not in parents:
            raise ValueError(f"{end} needs two parent joints above it for TwoBoneIK.")
        if busy.intersection((start, bend, end)):
            raise ValueError(f"Each joint can belong to only one IK or wheel solver. Check {end}.")
        busy.update((start, bend, end))
        limbs.append(Limb(start, bend, end, tuple(module.get("pole", (0, 0, 1))),
                          module.get("default_ik", True)))
    return limbs
