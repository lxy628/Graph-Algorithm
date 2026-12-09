"""Undirected minimum-hop distance matrix and eccentricity-based metrics."""
from __future__ import annotations

from math import inf

from ..graph import Graph
from .results import Distance
from .traversal import Traversal


class GraphMetrics:
    """Unweighted metrics for undirected graphs; stored edge weights are ignored.

    Unreachable distances and eccentricities are inf. A disconnected nonempty
    graph has radius=diameter=inf and no finite center (center=()). An empty graph
    has an empty matrix/center; radius and diameter raise ValueError.
    No caching: later calls reflect changes to the graph.
    """

    def __init__(self, graph: Graph) -> None:
        if graph.directed:
            raise ValueError('GraphMetrics requires an undirected graph')
        self.graph = graph

    def distance_matrix(self) -> tuple[tuple[int, ...], list[list[Distance]]]:
        """Return (vertex order, minimum-hop matrix), with diagonal zero and inf gaps."""
        vertices = self.graph.vertices()
        traversal = Traversal(self.graph)
        matrix = []
        for u in vertices:
            distances = traversal.shortest_paths(u).distances
            matrix.append([distances[v] for v in vertices])
        return vertices, matrix

    def eccentricity(self, vertex: int) -> Distance:
        """Maximum minimum-hop distance from an existing vertex; O(n+m)."""
        return max(Traversal(self.graph).shortest_paths(vertex).distances.values())

    def eccentricities(self) -> dict[int, Distance]:
        """Eccentricity of every vertex; O(n(n+m)) time, O(n+m) working space."""
        return {v: self.eccentricity(v) for v in self.graph.vertices()}

    def radius(self) -> Distance:
        """Minimum eccentricity; ValueError for an empty graph."""
        if not self.graph.order:
            raise ValueError('radius is undefined for an empty graph')
        return min(self.eccentricities().values())

    def diameter(self) -> Distance:
        """Maximum eccentricity; ValueError for an empty graph."""
        if not self.graph.order:
            raise ValueError('diameter is undefined for an empty graph')
        return max(self.eccentricities().values())

    def center(self) -> tuple[int, ...]:
        """Vertices of minimum finite eccentricity, or () if no finite center exists."""
        eccentricities = self.eccentricities()
        radius = min(eccentricities.values(), default=inf)
        return tuple(v for v, e in eccentricities.items() if e == radius and e != inf)
