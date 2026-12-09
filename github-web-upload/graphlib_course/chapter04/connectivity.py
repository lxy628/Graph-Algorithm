"""Flow reductions for edge/vertex disjoint paths and global connectivity."""
from __future__ import annotations

from collections import deque
from dataclasses import dataclass
from itertools import combinations
from typing import Literal

from ..graph import Graph
from ..chapter02 import Connectivity, Path
from ..chapter07.flow import FlowNetwork, MaxFlow


@dataclass(frozen=True)
class DisjointPathsResult:
    """Maximum number of pairwise disjoint paths, with exact original edge IDs."""

    value: int
    paths: tuple[Path, ...]
    source: int
    target: int
    kind: Literal['edge', 'vertex']


class GraphConnectivity:
    """Undirected Menger reductions. Vertex connectivity requires a simple graph."""

    def __init__(self, graph: Graph) -> None:
        if graph.directed:
            raise ValueError('GraphConnectivity requires an undirected graph')
        self.graph = graph

    def _paths(self, source: int, target: int, *, vertex: bool) -> DisjointPathsResult:
        self.graph._require_vertex(source)
        self.graph._require_vertex(target)
        if source == target:
            raise ValueError('path endpoints must differ')
        network = FlowNetwork()
        incoming, outgoing = {}, {}
        bound = self.graph.size + self.graph.order + 1
        for v in self.graph.vertices():
            incoming[v] = network.add_vertex()
            outgoing[v] = network.add_vertex() if vertex else incoming[v]
            if vertex:
                network.add_edge(incoming[v], outgoing[v], bound if v in (source, target) else 1)
        mapping, pairs = {}, []
        for e in self.graph.edges():
            if e.u == e.v:
                continue
            a = network.add_edge(outgoing[e.u], incoming[e.v], 1)
            b = network.add_edge(outgoing[e.v], incoming[e.u], 1)
            mapping[a], mapping[b] = (e.id, e.u, e.v), (e.id, e.v, e.u)
            pairs.append((a, b))
        start, end = outgoing[source], incoming[target]
        result = MaxFlow(network).edmonds_karp(start, end)
        flow = dict(result.flow)
        # Opposite units on an undirected edge form a cancellable circulation.
        if not vertex:
            for a, b in pairs:
                cancel = min(flow[a], flow[b])
                flow[a] -= cancel
                flow[b] -= cancel
        adj = network.adjacency_list()
        paths = []
        for _ in range(result.value):
            parent = {start: None}
            queue = deque([start])
            while queue and end not in parent:
                u = queue.popleft()
                for v, eid, _ in adj[u]:
                    if flow[eid] > 0 and v not in parent:
                        parent[v] = (u, eid)
                        queue.append(v)
            if end not in parent:
                raise RuntimeError('flow decomposition invariant violated')
            arc_ids, current = [], end
            while current != start:
                p, eid = parent[current]
                arc_ids.append(eid)
                flow[eid] -= 1
                current = p
            vertices, edge_ids = [source], []
            for eid in reversed(arc_ids):
                if eid in mapping:
                    original, _, v = mapping[eid]
                    vertices.append(v)
                    edge_ids.append(original)
            paths.append(Path(tuple(vertices), tuple(edge_ids)))
        return DisjointPathsResult(result.value, tuple(paths), source, target, 'vertex' if vertex else 'edge')

    def edge_disjoint_paths(self, source: int, target: int) -> DisjointPathsResult:
        """Maximum edge-disjoint paths; loops ignored, parallel edges distinct."""
        return self._paths(source, target, vertex=False)

    def vertex_disjoint_paths(self, source: int, target: int) -> DisjointPathsResult:
        """Maximum internally vertex-disjoint paths, also using distinct edges."""
        return self._paths(source, target, vertex=True)

    def edge_connectivity(self) -> int:
        """Minimum edge cut size; zero for disconnected graphs or order <= 1."""
        vertices = self.graph.vertices()
        if len(vertices) <= 1 or not Connectivity(self.graph).is_connected():
            return 0
        return min(self.edge_disjoint_paths(vertices[0], v).value for v in vertices[1:])

    def vertex_connectivity(self) -> int:
        """Simple graph vertex connectivity; complete graphs have n-1, order <=1 has 0."""
        if not self.graph.is_simple():
            raise ValueError('vertex connectivity requires a simple undirected graph')
        vertices = self.graph.vertices()
        if len(vertices) <= 1 or not Connectivity(self.graph).is_connected():
            return 0
        nonadjacent = [(u, v) for u, v in combinations(vertices, 2) if not self.graph.has_edge(u, v)]
        return min((self.vertex_disjoint_paths(u, v).value for u, v in nonadjacent),
                   default=len(vertices) - 1)
