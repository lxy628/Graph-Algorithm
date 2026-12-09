"""Undirected connectivity and DFS low-link cut vertices/edges (DFSCV, 2.2)."""
from __future__ import annotations

from dataclasses import dataclass

from ..graph import Graph
from .traversal import Traversal


@dataclass(frozen=True)
class CutResult:
    """Cut vertex IDs, bridge edge IDs, and a complete DFS low-link certificate."""

    articulation_points: tuple[int, ...]
    bridges: tuple[int, ...]
    discovery: dict[int, int]
    low: dict[int, int]
    parent: dict[int, int | None]
    parent_edge: dict[int, int | None]


class Connectivity:
    """Undirected graph algorithms; accept loops, parallel edges and any weights.

    An empty graph is not connected. Cut vertices/edges increase the number of
    components upon deletion, even if the original graph is already disconnected.
    Directed input raises ValueError; strong/weak connectivity belongs to ch. 7.
    """

    def __init__(self, graph: Graph) -> None:
        if graph.directed:
            raise ValueError('Connectivity requires an undirected graph')
        self.graph = graph

    def connected_components(self) -> tuple[tuple[int, ...], ...]:
        """All components, including isolated vertices; O(n+m), insertion order."""
        adj = self.graph.adjacency_list()
        visited = set()
        components = []
        for root in adj:
            if root in visited:
                continue
            visited.add(root)
            component = [root]
            # Appending to a list while consuming it gives FIFO discovery order.
            for u in component:
                for v, _, _ in adj[u]:
                    if v not in visited:
                        visited.add(v)
                        component.append(v)
            components.append(tuple(component))
        return tuple(components)

    def is_connected(self) -> bool:
        """True exactly when there is one nonempty component; O(n+m)."""
        return len(self.connected_components()) == 1

    def are_connected(self, u: int, v: int) -> bool:
        """Whether a path joins existing vertices u and v, including the zero path."""
        if not self.graph.has_vertex(v):
            raise KeyError(f'unknown vertex: {v!r}')
        return Traversal(self.graph).shortest_paths(u).distances[v] != float('inf')

    def cut_structure(self) -> CutResult:
        """One iterative DFS for all cut vertices and bridges; O(n+m).

        Skip the parent EDGE, not all edges to the parent vertex; a second
        parallel edge is a back edge, so neither parallel edge is a bridge.
        """
        adj = self.graph.adjacency_list()
        discovery: dict[int, int] = {}
        low: dict[int, int] = {}
        parent = dict.fromkeys(adj)
        parent_edge = dict.fromkeys(adj)
        children = dict.fromkeys(adj, 0)
        cuts, bridges = set(), set()
        for root in adj:
            if root in discovery:
                continue
            discovery[root] = low[root] = len(discovery) + 1
            stack = [(root, iter(adj[root]))]
            while stack:
                u, edges = stack[-1]
                entry = next(edges, None)
                if entry is not None:
                    v, eid, _ = entry
                    if eid == parent_edge[u]:
                        continue
                    if v not in discovery:
                        parent[v], parent_edge[v] = u, eid
                        children[u] += 1
                        discovery[v] = low[v] = len(discovery) + 1
                        stack.append((v, iter(adj[v])))
                    else:
                        low[u] = min(low[u], discovery[v])
                    continue
                stack.pop()
                p = parent[u]
                if p is None:
                    if children[u] > 1:
                        cuts.add(u)
                else:
                    low[p] = min(low[p], low[u])
                    if parent[p] is not None and low[u] >= discovery[p]:
                        cuts.add(p)
                    if low[u] > discovery[p]:
                        bridges.add(parent_edge[u])
        return CutResult(tuple(v for v in adj if v in cuts),
                         tuple(e.id for e in self.graph.edges() if e.id in bridges),
                         discovery, low, parent, parent_edge)

    def articulation_points(self) -> tuple[int, ...]:
        """Cut vertex IDs in vertex insertion order; O(n+m)."""
        return self.cut_structure().articulation_points

    def bridges(self) -> tuple[int, ...]:
        """Bridge edge IDs in edge insertion order; O(n+m)."""
        return self.cut_structure().bridges
