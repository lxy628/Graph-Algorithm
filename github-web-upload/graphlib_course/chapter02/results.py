"""Independent result records for traversal and unweighted paths."""
from __future__ import annotations

from dataclasses import dataclass
from math import inf

from ..graph import Graph

Distance = int | float


@dataclass(frozen=True)
class Path:
    """A vertex sequence and the exact edge IDs used, in traversal direction."""

    vertices: tuple[int, ...]
    edge_ids: tuple[int, ...]

    @property
    def length(self) -> int:
        """Number of edges, ignoring stored edge weights."""
        return len(self.edge_ids)


def _path_to(target: int, parent: dict[int, int | None],
             parent_edge: dict[int, int | None], depth: dict[int, Distance]) -> Path | None:
    if type(target) is not int or target not in parent:
        raise KeyError(f'unknown vertex: {target!r}')
    if depth[target] == inf:
        return None
    vertices, edges = [target], []
    while parent[target] is not None:
        edges.append(parent_edge[target])
        target = parent[target]
        vertices.append(target)
    return Path(tuple(reversed(vertices)), tuple(reversed(edges)))


@dataclass(frozen=True)
class TraversalResult:
    """Traversal snapshot; maps include unreachable vertices (depth=inf).

    Roots and unreachable vertices have parent/parent_edge=None. Tree contains
    visited vertices only and preserves original edge IDs, weights and direction.
    Maps and tree are independent mutable snapshots; frozen fields do not make
    those containers immutable. Do not alter parent maps before path_to().
    """

    order: tuple[int, ...]
    roots: tuple[int, ...]
    parent: dict[int, int | None]
    parent_edge: dict[int, int | None]
    depth: dict[int, Distance]
    tree: Graph

    def path_to(self, target: int) -> Path | None:
        """Root-to-target tree path, or None if target was not visited."""
        return _path_to(target, self.parent, self.parent_edge, self.depth)


@dataclass(frozen=True)
class ShortestPathResult:
    """Single-source shortest distances (hops or weights, per algorithm); unreachable is inf."""

    source: int
    distances: dict[int, Distance]
    parent: dict[int, int | None]
    parent_edge: dict[int, int | None]

    def path_to(self, target: int) -> Path | None:
        """Return an exact shortest edge path, or None if target is unreachable."""
        return _path_to(target, self.parent, self.parent_edge, self.distances)
