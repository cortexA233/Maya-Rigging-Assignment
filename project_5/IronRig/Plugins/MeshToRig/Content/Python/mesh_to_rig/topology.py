"""Read-only LOD topology shared by the viewport, fitters and skinning."""
from collections import defaultdict
from dataclasses import dataclass
from hashlib import sha256


@dataclass
class Part:
    key: str
    vertices: list
    faces: list


class Topology:
    """Bridge coincident boundary edges across normal/UV splits without welding the mesh."""

    def __init__(self, points, faces):
        self.points = points
        low = tuple(map(min, zip(*points)))
        span = max(b - a for a, b in zip(low, map(max, zip(*points))))
        if span <= 0:
            raise ValueError("The mesh has no extent.")
        coords = [tuple(round((x - a) * 1e6 / span) for x, a in zip(p, low)) for p in points]
        self.neighbors = [set() for p in points]
        counts = defaultdict(int)
        for a, b, c in faces:
            for i, j in ((a, b), (b, c), (c, a)):
                self.neighbors[i].add(j)
                self.neighbors[j].add(i)
                counts[min(i, j), max(i, j)] += 1
        boundaries = defaultdict(list)
        for (i, j), count in counts.items():
            if count == 1 and coords[i] != coords[j]:
                if coords[j] < coords[i]:
                    i, j = j, i
                boundaries[coords[i], coords[j]].append((i, j))
        for pairs in boundaries.values():
            if len(pairs) == 2:
                for i, j in zip(*pairs):
                    if i != j:
                        self.neighbors[i].add(j)
                        self.neighbors[j].add(i)

        self.parts = []
        self.part_at = [None] * len(points)
        for i in range(len(points)):
            if self.part_at[i] is not None:
                continue
            index = len(self.parts)
            pending = [i]
            self.part_at[i] = index
            ids = []
            while pending:
                v = pending.pop()
                ids.append(v)
                for j in self.neighbors[v]:
                    if self.part_at[j] is None:
                        self.part_at[j] = index
                        pending.append(j)
            ids.sort()
            # A geometry key survives changes in vertex order. Do not trust shell ordinals.
            key = sha256(repr(sorted({coords[v] for v in ids})).encode()).hexdigest()[:16]
            self.parts.append(Part(key, ids, []))
        for face in faces:
            self.parts[self.part_at[face[0]]].faces.append(face)
