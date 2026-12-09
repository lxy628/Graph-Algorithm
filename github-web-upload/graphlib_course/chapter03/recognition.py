"""Tree/forest recognition and DFSBpt (3.1), plus its BFS counterpart."""
from __future__ import annotations

from collections import deque
from dataclasses import dataclass

from ..graph import Graph
from ..chapter02 import Connectivity, Path


@dataclass(frozen=True)
class BipartiteResult:
    """A complete 0/1 coloring and partition, or a partial coloring and odd cycle.

    On failure parts=None. The odd cycle is closed, including a repeated first
    vertex, and carries distinct edge IDs. Colors are an independent snapshot.
    """

    is_bipartite: bool
    colors: dict[int, int]
    parts: tuple[tuple[int, ...], tuple[int, ...]] | None
    odd_cycle: Path | None


def _odd_cycle(u: int, v: int, eid: int, parent: dict[int, int | None],
               parent_edge: dict[int, int | None]) -> Path:
    # The tree path from u to v, closed by the conflicting edge v--u.
    ancestors, up_edges = [u], []
    while parent[ancestors[-1]] is not None:
        current = ancestors[-1]
        up_edges.append(parent_edge[current])
        ancestors.append(parent[current])
    positions = {w: i for i, w in enumerate(ancestors)}
    down_vertices, down_edges = [], []
    current = v
    while current not in positions:
        down_vertices.append(current)
        down_edges.append(parent_edge[current])
        current = parent[current]
    index = positions[current]
    vertices = ancestors[:index + 1] + list(reversed(down_vertices)) + [u]
    edges = up_edges[:index] + list(reversed(down_edges)) + [eid]
    return Path(tuple(vertices), tuple(edges))


class GraphRecognition:
    """Undirected topology tests; weights are ignored, loops/parallel edges retained."""

    def __init__(self, graph: Graph) -> None:
        if graph.directed:
            raise ValueError('GraphRecognition requires an undirected graph')
        self.graph = graph

    def is_tree(self) -> bool:
        """A nonempty connected graph with n-1 edges; loops/parallel cycles fail."""
        return (self.graph.order > 0 and self.graph.size == self.graph.order - 1
                and Connectivity(self.graph).is_connected())

    def is_forest(self) -> bool:
        """Whether every component is a tree; the empty graph is a forest."""
        components = Connectivity(self.graph).connected_components()
        return self.graph.size == self.graph.order - len(components)

    def _bipartite(self, *, breadth_first: bool) -> BipartiteResult:
        adj = self.graph.adjacency_list()
        colors: dict[int, int] = {}
        parent = dict.fromkeys(adj)
        parent_edge = dict.fromkeys(adj)
        for root in adj:
            if root in colors:
                continue
            colors[root] = 0
            if breadth_first:
                queue = deque([root])
                while queue:
                    u = queue.popleft()
                    for v, eid, _ in adj[u]:
                        if v not in colors:
                            colors[v] = 1 - colors[u]
                            parent[v], parent_edge[v] = u, eid
                            queue.append(v)
                        elif colors[v] == colors[u]:
                            return BipartiteResult(False, colors, None,
                                                   _odd_cycle(u, v, eid, parent, parent_edge))
            else:
                stack = [(root, iter(adj[root]))]
                while stack:
                    u, edges = stack[-1]
                    entry = next(edges, None)
                    if entry is None:
                        stack.pop()
                        continue
                    v, eid, _ = entry
                    if v not in colors:
                        colors[v] = 1 - colors[u]
                        parent[v], parent_edge[v] = u, eid
                        stack.append((v, iter(adj[v])))
                    elif colors[v] == colors[u]:
                        return BipartiteResult(False, colors, None,
                                               _odd_cycle(u, v, eid, parent, parent_edge))
        parts = (tuple(v for v in adj if colors[v] == 0),
                 tuple(v for v in adj if colors[v] == 1))
        return BipartiteResult(True, colors, parts, None)

    def bipartite_dfs(self) -> BipartiteResult:
        """DFSBpt two-color test, returning a partition or odd-cycle witness; O(n+m)."""
        return self._bipartite(breadth_first=False)

    def bipartite_bfs(self) -> BipartiteResult:
        """BFS two-color test, returning a partition or odd-cycle witness; O(n+m)."""
        return self._bipartite(breadth_first=True)

    def is_bipartite(self) -> bool:
        """Whether the graph admits a two-coloring, using BFS; O(n+m)."""
        return self.bipartite_bfs().is_bipartite
