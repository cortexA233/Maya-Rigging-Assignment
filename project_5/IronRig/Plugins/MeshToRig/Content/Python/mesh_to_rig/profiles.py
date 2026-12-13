"""Built-in fits. Register additional fitters with register_profile(name, function)."""

import json
from copy import deepcopy
from math import dist, isfinite

from .guides import Guides, bounds, midpoint


PROFILES = {}


def register_profile(name, fitter):
    """A fitter takes (Surface, segment_count) and returns a Guides tree in facing space."""
    if not name.strip() or name in PROFILES or not callable(fitter):
        raise ValueError(f"Invalid or duplicate profile: {name}")
    PROFILES[name] = fitter


def load_profile(path):
    """Read a branching template, with coordinates relative to the mesh bounds."""
    data = json.loads(path.read_text(encoding="utf-8-sig"))
    name = path.stem

    def fit_template(surface, segments):
        guides = Guides()
        for joint, parent, point in data["joints"]:
            # Saved guide edits may extend past the mesh, for example a tail tip.
            if len(point) != 3 or not all(isinstance(x, (int, float)) and isfinite(x)
                                         and (data.get("version") in (2, 3) or 0 <= x <= 1) for x in point):
                raise ValueError(f"{joint} needs three valid normalized coordinates.")
            location = [a + t * span for a, t, span in zip(surface.low, point, surface.size)]
            guides.joint(joint, parent, location)
        for start, bend, end, pole in data.get("ik", []):
            guides.ik(start, bend, end, pole)
        modules = data.get("modules", {})
        if not isinstance(modules, dict):
            raise ValueError("Expected a modules object keyed by guide name.")
        for joint, spec in modules.items():
            if joint in guides.modules or not isinstance(spec, dict):
                raise ValueError(f"Invalid or duplicate module at {joint}.")
            module = dict(spec)
            if module.get("label") == "Wheel" and "reference_span" in data:
                span = data["reference_span"]
                if not isinstance(span, (float, int)) or not isfinite(span) or span <= 0:
                    raise ValueError("Expected a positive reference_span.")
                module["radius_cm"] = float(module.get("radius_cm", 0)) * max(surface.size) / span
            guides.modules[joint] = module
        guides.skin_rules = deepcopy(data.get("skin_rules", {}))
        guides.part_owners = deepcopy(data.get("part_owners", {}))
        guides.validate()
        if "reference_span" in data and guides.skin_rules:
            span = data["reference_span"]
            if not isinstance(span, (float, int)) or not isfinite(span) or span <= 0:
                raise ValueError("Expected a positive reference_span.")
            for rule in guides.skin_rules.values():
                if "blend_distance" in rule:
                    rule["blend_distance"] *= max(surface.size) / span
        return guides

    if not isinstance(data, dict) or not isinstance(data.get("joints"), list):
        raise ValueError("Expected a joints list.")
    register_profile(name, fit_template)


def center(points, default):
    return midpoint(*bounds(points)) if points else default


def interpolate(a, b, fraction):
    return tuple(x + fraction * (y - x) for x, y in zip(a, b))


def split(points, axis):
    """Separate the two sides of a slice at its largest interior gap."""
    ordered = sorted(points, key=lambda p: p[axis])
    if len(ordered) < 4:
        raise ValueError("Could not separate the legs. Check the body type and facing axis.")
    margin = max(1, len(ordered) // 16)
    cut = max(range(margin, len(ordered) - margin + 1),
              key=lambda i: ordered[i][axis] - ordered[i - 1][axis])
    return ordered[:cut], ordered[cut:]


def legs(surface, guides, parent, tag, feet, knees, hip_z, direction):
    height = surface.size[2]
    for side, foot, knee in zip(("_l", "_r"), split(feet, 1), split(knees, 1)):
        ankle = surface.snap(center(foot, None), height * (0.12 if tag else 0.085))
        bend = surface.snap(center(knee, None), height * 0.1)
        base = surface.snap((bend[0], bend[1], hip_z), height * (0.12 if tag else 0.09))
        if min(dist(base, bend), dist(ankle, bend)) < 0.04 * height:
            raise ValueError("Could not resolve separate hip, knee and ankle pivots.")
        upper = guides.joint(tag + "thigh" + side, parent, base)
        lower = guides.joint(tag + "calf" + side, upper, bend)
        end = guides.joint(tag + "foot" + side, lower, ankle)
        guides.ik(upper, lower, end, (direction, 0, 0))
        if not tag:
            floor = surface.low[2]
            sole = [p for p in surface.points if p[2] < floor + 0.055 * height
                    and (p[1] < surface.center[1]) == (side == "_l")]
            if sole:
                tip = max(p[0] for p in sole)
                if tip - ankle[0] > 0.035 * height:
                    guides.joint("ball" + side, end,
                                 (ankle[0] + (tip - ankle[0]) * 0.62, ankle[1], floor + 0.02 * height))


def biped(surface, segments):
    _, width, height = surface.size
    if height <= 0 or width < 0.38 * height:
        raise ValueError("Use an upright T/A pose with arms away from the torso. Check facing.")
    mid = surface.center[1]
    floor = surface.low[2]
    half = width / 2
    def height_at(t):
        return floor + height * t

    def torso(t):
        z = height_at(t)
        row = [p for p in surface.section(2, z) if abs(p[1] - mid) < half * 0.30]
        p = center(row, (surface.center[0], mid, z))
        return p[0], mid, z

    arms = {}
    for side, sign in (("_l", -1), ("_r", 1)):
        def arm_point(t):
            y = mid + half * sign * t
            row = [p for p in surface.section(1, y) if p[2] > height_at(0.30)]
            return center(row, (surface.center[0], y, height_at(0.76)))
        elbow = surface.snap(arm_point(0.50), height * 0.09)
        wrist = surface.snap(arm_point(0.83), height * 0.10)
        shoulder = interpolate(elbow, wrist, -0.90)
        shoulder = (shoulder[0], mid + sign * min(width * 0.10, height * 0.13),
                    max(height_at(0.66), min(shoulder[2], height_at(0.86))))
        shoulder = surface.snap(shoulder, height * 0.095)
        arms[side] = shoulder, elbow, wrist

    joint_height = (arms["_l"][0][2] + arms["_r"][0][2]) * 0.5
    hips = [p for p in surface.spheres if height_at(0.39) < p[2] < height_at(0.58)
            and 0.015 * height < abs(p[1] - mid) < 0.16 * height]
    pelvis_pos = midpoint(*hips) if len(hips) == 2 else torso(0.50)
    neck_pos = surface.snap((arms["_l"][0][0], mid, joint_height + 0.035 * height), height * 0.05)
    head_pos = surface.snap(torso(0.875), height * 0.08)
    if head_pos[2] <= neck_pos[2] + height * 0.02:
        head_pos = torso(0.91)

    guides = Guides()
    pelvis = guides.joint("pelvis", "root", pelvis_pos)
    waist = guides.joint("spine_01", pelvis, interpolate(pelvis_pos, neck_pos, 0.24))
    chest = guides.joint("spine_02", waist, interpolate(pelvis_pos, neck_pos, 0.58))
    neck = guides.joint("neck_01", chest, neck_pos)
    guides.joint("head", neck, head_pos)
    legs(surface, guides, pelvis, "", surface.section(2, height_at(0.105)),
         surface.section(2, height_at(0.28)), pelvis_pos[2], 1)
    for side, (shoulder, elbow, wrist) in arms.items():
        upper = guides.joint("upperarm" + side, chest, shoulder)
        lower = guides.joint("lowerarm" + side, upper, elbow)
        hand = guides.joint("hand" + side, lower, wrist)
        guides.ik(upper, lower, hand, (-1, 0, 0))
    return guides


def quadruped(surface, segments):
    height = surface.size[2]
    floor = surface.low[2]
    if height <= 0 or surface.size[0] < height * 0.45:
        raise ValueError("Choose the forward axis along the animal's body.")
    rear_feet, fore_feet = split(surface.section(2, floor + 0.12 * height), 0)
    rear_knees, fore_knees = split(surface.section(2, floor + 0.32 * height), 0)
    rear = center(rear_knees, None)
    fore = center(fore_knees, None)
    if fore[0] - rear[0] < 0.16 * height:
        raise ValueError("The front and rear leg pairs need to be separated.")
    mid = (rear[1] + fore[1]) * 0.5
    trunk = surface.section(0, (rear[0] + fore[0]) * 0.5)
    back_z = max(floor + height * 0.53, center(trunk, surface.center)[2])
    rump = (rear[0], mid, back_z)
    chest = (fore[0], mid, back_z)
    muzzle = [p for p in surface.points if p[0] > fore[0] and p[2] > back_z]
    head = center(muzzle, (surface.high[0], mid, floor + height * 0.85))
    guides = Guides()
    hips = guides.joint("pelvis", "root", rump)
    spine = guides.joint("spine_01", hips, midpoint(rump, chest))
    shoulders = guides.joint("chest", spine, chest)
    neck = guides.joint("neck_01", shoulders, interpolate(chest, head, 0.46))
    guides.joint("head", neck, head)
    legs(surface, guides, hips, "hind_", rear_feet, rear_knees, back_z, 1)
    legs(surface, guides, shoulders, "front_", fore_feet, fore_knees, back_z, -1)
    # A tail is optional. Include it only if the model extends well beyond the rump.
    length = fore[0] - rear[0]
    # Bent rear knees can sit far ahead of the rump. Measure from the hips too.
    rear_x = min(rear[0], *(guides.positions["hind_thigh" + side][0] for side in ("_l", "_r")))
    if rear_x - surface.low[0] > 0.35 * length:
        parent = hips
        for i in range(1, 5):
            x = rear[0] - (rear[0] - surface.low[0]) * i / 4.4
            section = [p for p in surface.section(0, x) if abs(p[1] - mid) < 0.14 * height]
            if not section:
                break
            parent = guides.joint(f"tail_{i:02d}", parent, center(section, None))
    return guides


def multi_leg(surface, pairs):
    """Find separate feet at ground level, then follow each row toward the trunk."""
    length, width, height = surface.size
    cx, cy, _ = surface.center
    floor = surface.low[2]
    if min(surface.size) <= 0:
        raise ValueError("A multi-leg fit requires a 3D mesh.")
    guides = Guides()
    z = floor + height * 0.58
    body = guides.joint("thorax", "root", (cx, cy, z))
    guides.joint("abdomen", body, (cx - length * 0.21, cy, z))
    guides.joint("head", body, (cx + length * 0.18, cy, z + height * 0.05))
    section = surface.section(2, floor + height * 0.08)
    for side, sign in (("_l", -1), ("_r", 1)):
        feet = sorted((p for p in section if sign * (p[1] - cy) > 0), reverse=True)
        groups = []
        for point in feet:
            if not groups or groups[-1][-1][0] - point[0] > length * 0.035:
                groups.append([])
            groups[-1].append(point)
        if len(groups) != pairs:
            raise ValueError(f"Expected {pairs} distinct feet on each side. Check the pose and forward axis.")
        for number, group in enumerate(groups, 1):
            foot = surface.snap(center(group, None), height * 0.09)
            dx = foot[0] - cx
            base = surface.snap((cx + dx * 0.32, cy + sign * width * 0.1, z), height * 0.10)
            bend = surface.snap((cx + dx * 0.7, cy + (foot[1] - cy) * 0.72,
                                 floor + height * 0.90), height * 0.15)
            suffix = f"_{number:02d}{side}"
            hip = guides.joint("hip" + suffix, body, base)
            knee = guides.joint("knee" + suffix, hip, bend)
            tip = guides.joint("foot" + suffix, knee, foot)
            guides.ik(hip, knee, tip, (0, 0, 1))
    return guides


def vehicle(surface, segments):
    """Fit four independent round tire shells with axles along the lateral axis."""
    length, width, height = surface.size
    cx, cy, _ = surface.center
    wheels = {}
    for part in surface.parts:
        points = [surface.points[i] for i in part]
        lo, hi = bounds(points)
        x, y, z = midpoint(lo, hi)
        dx, dy, dz = (b - a for a, b in zip(lo, hi))
        if (len(points) < 12 or dx <= 0 or abs(dx - dz) > 0.12 * dx or dy > dx
                or lo[2] > surface.low[2] + 0.06 * height or abs(y - cy) < 0.20 * width
                or abs(x - cx) < 0.09 * length):
            continue
        # Reject square blocks whose diagonal exceeds a tire's circular envelope.
        if max(dist((px, pz), (x, z)) for px, _, pz in points) > dx * 0.57:
            continue
        name = ("front" if x > cx else "rear") + ("_l" if y < cy else "_r")
        if name not in wheels or dx > wheels[name][0]:
            wheels[name] = (dx, (x, y, z))
    if len(wheels) != 4:
        raise ValueError("Vehicle needs four distinct, round tire shells on the ground. Check the forward axis.")
    guides = Guides()
    guides.joint("chassis", "root", surface.center)
    for name, (diameter, point) in sorted(wheels.items()):
        joint = guides.joint("wheel_" + name, "chassis", point)
        guides.label(joint, "Wheel", radius_cm=diameter * 0.5, steer=name.startswith("front"))
    return guides


def chain(surface, segments):
    if not 2 <= segments <= 64:
        raise ValueError("Use 2 to 64 joints for a chain.")
    guides = Guides()
    parent = "root"
    for i in range(segments):
        # Slice along the requested base-to-tip direction, following the local center.
        x = surface.low[0] + surface.size[0] * (i + 0.5) / segments
        point = center(surface.section(0, x), (x, *surface.center[1:]))
        parent = guides.joint(f"link_{i + 1:02d}", parent, point)
    return guides


def custom(surface, segments):
    guides = Guides()
    guides.joint("base", "root", surface.center)
    guides.joint("tip", "base", interpolate(surface.center, surface.high, 0.45))
    return guides


register_profile("Biped", biped)
register_profile("Quadruped", quadruped)
register_profile("Hexapod", lambda surface, segments: multi_leg(surface, 3))
register_profile("Spider", lambda surface, segments: multi_leg(surface, 4))
register_profile("Vehicle", vehicle)
register_profile("Chain", chain)
register_profile("Custom", custom)
