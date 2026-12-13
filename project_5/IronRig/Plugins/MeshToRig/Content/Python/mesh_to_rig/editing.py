"""Guide tree edits are built on a copy. A failed validation leaves the preview intact."""
from copy import deepcopy
import json
import re

from .guides import FRAMES, Guides, midpoint, orient
from .profiles import PROFILES, load_profile


def branch(tree, start):
    if start not in tree.parents:
        raise ValueError("Select one joint guide.")
    names = {start}
    for name, parent in tree.parents.items():
        if parent in names:
            names.add(name)
    return [n for n in tree.parents if n in names]


def ordered(tree):
    """Reorder parents before children after reparenting. Reject cycles and broken IK."""
    result = Guides()
    pending = dict(tree.parents)
    while pending:
        count = len(pending)
        for name, parent in list(pending.items()):
            if parent == "root" or parent in result.positions:
                result.joint(name, parent, tree.positions[name])
                del pending[name]
        if len(pending) == count:
            raise ValueError(f"Missing parent or cycle at {next(iter(pending))}.")
    for limb in tree.limbs:
        result.ik(limb.start, limb.bend, limb.end, limb.pole)
    result.validate()
    return result


def set_joint(tree, selected, name, parent, point):
    candidate = deepcopy(tree)
    if selected is None:
        candidate.joint(name, parent, point)
    else:
        if selected not in tree.parents:
            raise ValueError("Select one joint guide.")
        if name != selected and name in tree.parents:
            raise ValueError(f"A guide named {name} already exists.")
        def rename(key):
            return name if key == selected else key
        candidate.parents = {rename(k): rename(v) for k, v in tree.parents.items()}
        candidate.parents[name] = parent
        candidate.positions = {rename(k): v for k, v in tree.positions.items()}
        candidate.positions[name] = tuple(point)
        for limb in candidate.limbs:
            limb.start, limb.bend, limb.end = map(rename, (limb.start, limb.bend, limb.end))
    return ordered(candidate)


def remove_branch(tree, selected):
    names = set(branch(tree, selected))
    candidate = deepcopy(tree)
    for name in names:
        del candidate.positions[name], candidate.parents[name]
    candidate.limbs = [l for l in candidate.limbs if not names.intersection((l.start, l.bend, l.end))]
    return ordered(candidate)


def opposite(name):
    if name.endswith(("_l", "_r")):
        return name[:-1] + ("r" if name.endswith("_l") else "l")
    return name


def copy_branch(tree, selected, facing, low, high, mirror=False):
    names = branch(tree, selected)
    candidate = deepcopy(tree)
    axis = abs(FRAMES[facing][1]) - 1
    center = midpoint(low, high)[axis]
    offset = 0.08 * max(b - a for a, b in zip(low, high))
    mapping = {}
    for name in names:
        if mirror:
            target = opposite(name)
            if target == name:
                raise ValueError("Mirror requires _l or _r on all joints in the branch.")
        else:
            side = name[-2:] if name.endswith(("_l", "_r")) else ""
            prefix = name.removesuffix(side)
            i = 1
            target = f"{prefix}_copy{side}"
            while target in candidate.positions:
                i += 1
                target = f"{prefix}_copy{i}{side}"
        mapping[name] = target
        parent = tree.parents[name]
        parent = mapping.get(parent, opposite(parent) if mirror else parent)
        position = list(tree.positions[name])
        if mirror:
            position[axis] = 2 * center - position[axis]
        else:
            position[2] += offset
        if target in tree.parents:
            if target in names or tree.parents[target] != parent:
                raise ValueError(f"Incompatible mirror hierarchy at {target}.")
            candidate.positions[target] = tuple(position)
        else:
            candidate.joint(target, parent, position)
    for limb in tree.limbs:
        if limb.start in mapping:
            start, bend, end = (mapping[n] for n in (limb.start, limb.bend, limb.end))
            pole = list(limb.pole)
            if mirror:
                pole[axis] *= -1
            candidate.limbs = [l for l in candidate.limbs if l.start != start]
            candidate.ik(start, bend, end, pole)
    return ordered(candidate), mapping[selected]


def profile_data(tree, facing, low, high):
    tree.validate()
    axes = FRAMES[facing]
    inverse = tuple(axes.index(i) + 1 if i in axes else -axes.index(-i) - 1 for i in (1, 2, 3))
    a, b = orient(low, inverse), orient(high, inverse)
    def normalize(point):
        xyz = orient(point, inverse)
        return [(v - min(l, h)) / abs(h - l) if l != h else 0.5 for v, l, h in zip(xyz, a, b)]
    return {"version": 2,
            "joints": [[n, p, normalize(tree.positions[n])] for n, p in tree.parents.items()],
            "ik": [[l.start, l.bend, l.end, orient(l.pole, inverse)] for l in tree.limbs]}


def save_profile(directory, name, data):
    if not re.fullmatch(r"[A-Za-z][A-Za-z0-9_]{0,63}", name):
        raise ValueError("Use a letter followed by letters, digits or underscores (64 characters maximum).")
    if name.lower() in {p.lower() for p in PROFILES}:
        raise ValueError("Profile already exists. Choose another name.")
    directory.mkdir(parents=True, exist_ok=True)
    path = directory / (name + ".json")
    with path.open("x", encoding="utf-8") as stream:
        json.dump(data, stream, indent=2, allow_nan=False)
    load_profile(path)
    return path
