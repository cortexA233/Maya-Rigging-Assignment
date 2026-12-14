"""Cross-section fitting and continuous skinning for lowered arms on upright bipeds."""
from dataclasses import dataclass
from math import dist

from .guides import bounds, midpoint
from .topology import groups


def sloping_arms(surface):
    """Follow the isolated arm contours below the armpits of an A-pose."""
    height, floor, mid = surface.size[2], surface.low[2], surface.center[1]
    bands = {i: surface.section(2, floor + i * height / 100) for i in (49, 51, 53, 55, 65, 79)}
    arms = {}
    for side, sign in (("_l", -1), ("_r", 1)):
        def reach(p):
            return (p[1] - mid) * sign

        def outer(i):
            row = sorted((p for p in bands[i] if reach(p) > 0), key=reach)
            if len(row) < 6:
                return []
            gap, index = max((reach(row[k])-reach(row[k-1]), k) for k in range(2, len(row)-2))
            return row[index:] if gap > .018*height and reach(row[index]) > .1*height else []

        elbow = outer(65)
        wrists = [band for i in (49, 51, 53, 55) if (band := outer(i))]
        # Sleeve cap is still joined to the chest here. Use its outer contour,
        # leaving about one arm radius between the pivot and the skin.
        cap = [p for p in bands[79] if reach(p) > .085*height]
        if not elbow or not wrists or not cap:
            return None
        wrist = min(wrists, key=lambda band: dist(*bounds(band)))
        hand = midpoint(*bounds(wrist))
        bend = midpoint(*bounds(elbow))
        radius = .5 * (max(map(reach, elbow)) - min(map(reach, elbow)))
        depth, _, z = midpoint(*bounds(cap))
        width = max(map(reach, cap)) - 1.25*radius
        if not .06*height < width < reach(bend) < reach(hand):
            return None
        arms[side] = (depth, mid + sign*width, z), bend, hand
    return arms


def ramp(value, start, end):
    t = min(1., max(0., (value - start) / (end - start)))
    return t * t * (3 - 2 * t)


@dataclass(frozen=True)
class Side:
    suffix: str
    width: float
    shoulder: float
    elbow: float
    wrist: tuple
    thigh: tuple
    knee: float
    ankle: tuple
    ball: tuple

    @property
    def leg(self):
        return self.thigh[2] - self.ankle[2]

    @property
    def forearm(self):
        return self.elbow - self.wrist[2]

    def foot_weights(self, point, forward):
        height = self.ankle[2]
        radius = .6 * min(self.thigh[2] - self.knee, self.knee - height)
        shin = ramp(point[2], self.knee + radius, self.knee - radius)
        foot = min(shin, ramp(point[2], height + .13*self.leg, height - .08*self.leg))
        toe = self.ball[forward]
        quarter = .25 * (toe - self.ankle[forward])
        ball = ramp(point[forward], toe - quarter, toe + quarter) * foot
        return 1 - shin, shin - foot, foot - ball, ball


def contour_weights(topology, guides):
    """Use smooth joint bands only on a single continuous, standard A-pose body."""
    points = topology.points
    p = guides.positions
    names = ("upperarm", "lowerarm", "hand", "thigh", "calf", "foot", "ball")
    trunk = ("pelvis", "spine_01", "spine_02", "neck_01", "head")
    if p.keys() != set(trunk) | {name + s for name in names for s in ("_l", "_r")}:
        return
    lateral = abs(guides.axes[1]) - 1
    forward = next(i for i, n in enumerate(guides.axes) if abs(n) == 1)
    mid = p["pelvis"][lateral]
    hip, waist, chest, neck, head = (p[n][2] for n in trunk)
    if not hip < waist < chest < neck < head:
        return
    sides = {}
    for suffix in ("_l", "_r"):
        shoulder, elbow, wrist, thigh, knee, ankle, ball = (p[n+suffix] for n in names)
        width = abs(shoulder[lateral] - mid)
        sign = 1 if shoulder[lateral] > mid else -1
        side = Side(suffix, width, shoulder[2], elbow[2], wrist, thigh, knee[2], ankle, ball)
        if (side.leg <= 0 or not .3 < (side.thigh[2]-side.knee)/side.leg < .7
                or min(side.shoulder - side.elbow, side.forearm) < .18*side.leg
                or not 0 < width < sign*(elbow[lateral]-mid) < sign*(wrist[lateral]-mid)
                or not thigh[2] < chest < side.shoulder < neck
                or sign*(thigh[lateral]-mid) <= 0 or abs(ankle[forward]-ball[forward]) < .001):
            return
        sides[sign] = side
    if len(sides) != 2:
        return

    # Below the armpits the horizontal cut leaves two arms and one trunk.
    # Track connectivity so a low wrist never captures the adjacent hip.
    cut = min(s.elbow + .15*(s.shoulder - s.elbow) for s in sides.values())
    if any(side.wrist[2] >= cut for side in sides.values()):
        return
    regions = list(groups(topology, (i for i, point in enumerate(points) if point[2] < cut)))
    if len(regions) != 3:
        return
    arm_vertices = set()
    for sign, side in sides.items():
        group = min(regions, key=lambda ids: min(dist(points[i], side.wrist) for i in ids))
        if arm_vertices.intersection(group) or any((points[i][lateral]-mid)*sign < 0 for i in group):
            return
        arm_vertices.update(group)

    rows = []
    for i, point in enumerate(points):
        z = point[2]
        x = point[lateral] - mid
        side = sides[1 if x >= 0 else -1]
        # Blend the wrist's connected region into a soft shoulder socket.
        t = ramp(z, cut, side.wrist[2] - .6*side.forearm)
        arm = (1-t)*ramp(abs(x), .76*side.width, 2*side.width) + t*(i in arm_vertices)
        legs = (1-arm)*ramp(z, side.thigh[2] + .2*side.leg, side.thigh[2] - .32*side.leg)
        torso = 1 - arm - legs
        skull = ramp(z, neck - .35*(head-neck), neck + .78*(head-neck))
        collar = max(skull, ramp(z, (chest+neck)/2, neck))
        ribs = ramp(z, (waist+chest)/2, chest)
        abdomen = ramp(z, hip, waist)
        row = dict(head=torso*skull, neck_01=torso*(collar-skull), spine_02=torso*(ribs-collar),
                   spine_01=torso*(abdomen-ribs), pelvis=torso*(1-abdomen))
        radius = max(side.shoulder - side.elbow, side.forearm)
        forearm = ramp(z, side.elbow + radius, side.elbow - radius)
        palm = min(forearm, ramp(z, side.wrist[2] + .6*side.forearm, side.wrist[2] - .6*side.forearm))
        row["upperarm" + side.suffix] = arm*(1-forearm)
        row["lowerarm" + side.suffix] = arm*(forearm-palm)
        row["hand" + side.suffix] = arm*palm

        # Allow a smooth transition at the shared pelvis seam only above the knees.
        half = abs(side.thigh[lateral]-mid)*.8
        seam = ramp(z, side.knee + .06*side.leg, side.thigh[2] - .2*side.leg)
        other = seam*ramp(abs(x), half, -half)
        split = side.foot_weights(point, forward)
        opposite = "_r" if side.suffix == "_l" else "_l"
        for suffix, share in ((side.suffix, 1-other), (opposite, other)):
            for name, fraction in zip(("thigh", "calf", "foot", "ball"), split):
                row[name+suffix] = legs*share*fraction
        strongest = sorted((w, n) for n, w in row.items() if w > 1e-6)[-4:]
        total = sum(w for w, _ in strongest)
        rows.append({n: w / total for w, n in strongest})
    return rows
