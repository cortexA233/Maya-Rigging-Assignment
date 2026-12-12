"""Built-in fits. Register additional fitters with register_profile(name, function)."""

import json
from math import dist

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
            if len(point) != 3 or not all(isinstance(x, (int, float)) and 0 <= x <= 1 for x in point):
                raise ValueError(f"{joint} needs three coordinates in [0, 1].")
            location = [a + t * span for a, t, span in zip(surface.low, point, surface.size)]
            guides.joint(joint, parent, location)
        for start, bend, end, pole in data.get("ik", []):
            guides.ik(start, bend, end, pole)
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
        ankle = surface.snap(center(foot, None), height * 0.085)
        bend = surface.snap(center(knee, None), height * 0.1)
        base = surface.snap((bend[0], bend[1], hip_z), height * 0.09)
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
    if rear[0] - surface.low[0] > 0.35 * length:
        parent = hips
        for i in range(1, 5):
            x = rear[0] - (rear[0] - surface.low[0]) * i / 4.4
            section = [p for p in surface.section(0, x) if abs(p[1] - mid) < 0.14 * height]
            if not section:
                break
            parent = guides.joint(f"tail_{i:02d}", parent, center(section, None))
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


register_profile("Biped", biped)
register_profile("Quadruped", quadruped)
register_profile("Chain", chain)
