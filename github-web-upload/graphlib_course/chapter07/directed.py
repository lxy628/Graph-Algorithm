"""Strong orientation, iterative Tarjan/DFSSCC, condensation and directed traversal."""
from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING

from ..graph import DirectedGraph, Edge, Graph
from ..chapter02 import Connectivity, ShortestPathResult, Traversal, TraversalResult

if TYPE_CHECKING:
    from ..chapter06 import AllPairsResult


@dataclass(frozen=True)
class SCCResult:
    """Strong components in Tarjan completion order; component IDs are 1..k."""

    components: tuple[tuple[int, ...], ...]
    component_of: dict[int, int]


@dataclass(frozen=True)
class CondensationResult:
    """A simple directed acyclic quotient, its partition and original crossing-edge IDs."""

    graph: DirectedGraph
    components: tuple[tuple[int, ...], ...]
    component_of: dict[int, int]
    edge_sources: dict[int, tuple[int, ...]]


class DirectedAlgorithms:
    """Algorithms for directed multigraphs. Components ignore weights and parallel copies."""

    def __init__(self, graph: Graph) -> None:
        if not graph.directed:
            raise ValueError('DirectedAlgorithms requires a directed graph')
        self.graph = graph

    def dfs(self, source: int | None = None) -> TraversalResult:
        """Outgoing DFS tree/forest, using the chapter 2 result type."""
        return Traversal(self.graph).dfs(source)

    def bfs(self, source: int | None = None) -> TraversalResult:
        """Outgoing BFS tree/forest, using the chapter 2 result type."""
        return Traversal(self.graph).bfs(source)

    def shortest_paths(self, source: int) -> ShortestPathResult:
        """Unweighted directed minimum-hop distances and exact paths."""
        return Traversal(self.graph).shortest_paths(source)

    def floyd_warshall(self) -> AllPairsResult:
        """Weighted all-pairs shortest paths; negative cycles raise NegativeCycleError."""
        from ..chapter06 import ShortestPaths
        return ShortestPaths(self.graph).floyd_warshall()

    def strong_components(self) -> SCCResult:
        """Tarjan/DFSSCC using an explicit DFS stack; O(n+m)."""
        adj = self.graph.adjacency_list()
        discovery, low, parent = {}, {}, {}
        active, on_stack, component_of = [], set(), {}
        groups = []
        for root in adj:
            if root in discovery:
                continue
            discovery[root] = low[root] = len(discovery)
            parent[root] = None
            active.append(root)
            on_stack.add(root)
            stack = [(root, iter(adj[root]))]
            while stack:
                u, iterator = stack[-1]
                entry = next(iterator, None)
                if entry is not None:
                    v = entry[0]
                    if v not in discovery:
                        parent[v] = u
                        discovery[v] = low[v] = len(discovery)
                        active.append(v)
                        on_stack.add(v)
                        stack.append((v,iter(adj[v])))
                    elif v in on_stack:
                        low[u] = min(low[u],discovery[v])
                    continue
                stack.pop()
                if low[u] == discovery[u]:
                    groups.append([])
                    while True:
                        v = active.pop()
                        on_stack.remove(v)
                        component_of[v] = len(groups)
                        if v == u:
                            break
                p = parent[u]
                if p is not None:
                    low[p] = min(low[p],low[u])
        for v in adj:
            groups[component_of[v]-1].append(v)
        return SCCResult(tuple(tuple(group) for group in groups),component_of)

    def condensation(self) -> CondensationResult:
        """Collapse SCCs, deduplicate quotient arcs and preserve their original edge provenance."""
        result = self.strong_components()
        graph = DirectedGraph(len(result.components))
        pairs, sources = {}, {}
        for e in self.graph.edges():
            u,v = result.component_of[e.u],result.component_of[e.v]
            if u == v:
                continue
            if (u,v) not in pairs:
                eid = graph.add_edge(u,v)
                pairs[u,v],sources[eid] = eid,[]
            sources[pairs[u,v]].append(e.id)
        return CondensationResult(graph,result.components,result.component_of,
                                  {eid:tuple(ids) for eid,ids in sources.items()})

    def weak_components(self) -> tuple[tuple[int, ...], ...]:
        """Connected components after forgetting orientation; O(n+m)."""
        visited, groups = set(),[]
        for root in self.graph.vertices():
            if root in visited:
                continue
            visited.add(root)
            group = [root]
            for u in group:
                for v in self.graph.neighbors(u,direction='both'):
                    if v not in visited:
                        visited.add(v)
                        group.append(v)
            groups.append(tuple(group))
        return tuple(groups)

    def is_strongly_connected(self) -> bool:
        """True for one nonempty SCC, including a singleton; false for empty graphs."""
        return len(self.strong_components().components) == 1

    def is_weakly_connected(self) -> bool:
        """True for one nonempty weak component; false for empty graphs."""
        return len(self.weak_components()) == 1


class StrongOrientation:
    """Robbins/DFS strong orientation of a connected undirected bridgeless graph."""

    def __init__(self, graph: Graph) -> None:
        if graph.directed:
            raise ValueError('StrongOrientation requires an undirected graph')
        self.graph = graph

    def orient(self) -> DirectedGraph | None:
        """Orient tree edges down and back edges up; None if no strong orientation exists."""
        connectivity = Connectivity(self.graph)
        if not connectivity.is_connected() or connectivity.bridges():
            return None
        result = DirectedGraph()
        for v in self.graph.vertices():
            result.add_vertex(v)
        adj = self.graph.adjacency_list()
        root = next(iter(adj))
        visited, used = {root},set()
        stack = [(root,iter(adj[root]))]
        while stack:
            u,iterator = stack[-1]
            entry = next(iterator,None)
            if entry is None:
                stack.pop()
                continue
            v,eid,_ = entry
            if eid in used:
                continue
            used.add(eid)
            result._insert(Edge(eid,u,v,self.graph.edge(eid).weight))
            if v not in visited:
                visited.add(v)
                stack.append((v,iter(adj[v])))
        return result
