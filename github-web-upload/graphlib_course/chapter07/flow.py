"""Independent Ford-Fulkerson and Edmonds-Karp augmenting-path implementations."""
from __future__ import annotations

from collections import deque
from dataclasses import dataclass
from math import inf, isfinite, nextafter
from typing import Iterable, Literal

from ..graph import DirectedGraph, Graph, Weight


class FlowNetwork(DirectedGraph):
    """Directed multigraph whose weights are finite nonnegative capacities."""

    def add_edge(self, u: int, v: int, capacity: Weight = 1) -> int:
        """Add a directed capacity edge; zero capacities, parallels and loops are valid."""
        if type(capacity) not in (int, float):
            raise TypeError('capacity must be int or float')
        if capacity < 0:
            raise ValueError('capacity must be nonnegative')
        return super().add_edge(u, v, capacity)


@dataclass(frozen=True)
class FlowResult:
    """Feasible edge flows plus a minimum cut certificate, referring to source IDs."""

    value: Weight
    flow: dict[int, Weight]
    source: int
    sink: int
    source_side: tuple[int, ...]
    sink_side: tuple[int, ...]
    cut_edges: tuple[int, ...]
    cut_capacity: Weight


@dataclass(frozen=True)
class MultiFlowResult:
    """Multi-terminal maximum flow with artificial vertices/edges removed."""

    value: Weight
    flow: dict[int, Weight]
    sources: tuple[int, ...]
    sinks: tuple[int, ...]
    source_side: tuple[int, ...]
    sink_side: tuple[int, ...]
    cut_edges: tuple[int, ...]
    cut_capacity: Weight


class MaxFlow:
    """Directed capacity algorithms; parallel and antiparallel edges stay independent."""

    def __init__(self, graph: Graph) -> None:
        if not graph.directed:
            raise ValueError('MaxFlow requires a directed graph')
        self.graph = graph

    def _capacities(self, *, integral: bool = False) -> None:
        for e in self.graph.edges():
            if e.weight < 0:
                raise ValueError('capacities must be nonnegative')
            if integral and type(e.weight) is not int:
                raise ValueError('Ford-Fulkerson requires integer capacities for termination')

    def _solve(self, source: int, sink: int, *, bfs: bool) -> FlowResult:
        self.graph._require_vertex(source)
        self.graph._require_vertex(sink)
        if source == sink:
            raise ValueError('source and sink must differ')
        self._capacities(integral=not bfs)
        adj = {v: [] for v in self.graph.vertices()}
        ends, residual, forward = [], [], {}
        for e in self.graph.edges():
            index = len(ends)
            forward[e.id] = index
            ends.extend(((e.u, e.v), (e.v, e.u)))
            residual.extend((e.weight, 0))
            adj[e.u].append(index)
            adj[e.v].append(index + 1)
        value = 0
        while True:
            parent = {source: None}
            pending = deque([source])
            while pending and sink not in parent:
                u = pending.popleft() if bfs else pending.pop()
                for index in adj[u]:
                    v = ends[index][1]
                    if residual[index] > 0 and v not in parent:
                        parent[v] = index
                        pending.append(v)
                        if v == sink:
                            break
            if sink not in parent:
                break
            path, current = [], sink
            while current != source:
                index = parent[current]
                path.append(index)
                current = ends[index][0]
            delta = min(residual[index] for index in path)
            for index in path:
                residual[index] -= delta
                residual[index ^ 1] += delta
            value += delta
        reachable = {source}
        pending = [source]
        for u in pending:
            for index in adj[u]:
                v = ends[index][1]
                if residual[index] > 0 and v not in reachable:
                    reachable.add(v)
                    pending.append(v)
        cut = tuple(e for e in self.graph.edges() if e.u in reachable and e.v not in reachable)
        return FlowResult(value, {e.id: e.weight - residual[forward[e.id]] for e in self.graph.edges()},
                          source, sink, tuple(v for v in adj if v in reachable),
                          tuple(v for v in adj if v not in reachable),
                          tuple(e.id for e in cut), sum(e.weight for e in cut))

    def ford_fulkerson(self, source: int, sink: int) -> FlowResult:
        """DFS augmenting paths with integer capacities; O(mF) augmenting work."""
        return self._solve(source, sink, bfs=False)

    def edmonds_karp(self, source: int, sink: int) -> FlowResult:
        """BFS shortest augmenting paths; O(nm²) time, O(n+m) space."""
        return self._solve(source, sink, bfs=True)

    def min_cut(self, source: int, sink: int) -> FlowResult:
        """Return maximum flow and its minimum cut via Edmonds-Karp."""
        return self.edmonds_karp(source, sink)

    def multi_source_sink(self, sources: Iterable[int], sinks: Iterable[int], *,
                          algorithm: Literal['edmonds_karp', 'ford_fulkerson'] = 'edmonds_karp') -> MultiFlowResult:
        """Add bounded superterminals, solve, then remove all artificial identifiers."""
        sources, sinks = tuple(sources), tuple(sinks)
        for v in (*sources, *sinks):
            self.graph._require_vertex(v)
        sources, sinks = tuple(dict.fromkeys(sources)), tuple(dict.fromkeys(sinks))
        if not sources or not sinks or set(sources) & set(sinks):
            raise ValueError('nonempty disjoint source and sink sets required')
        for v in (*sources, *sinks):
            self.graph._require_vertex(v)
        if algorithm not in ('edmonds_karp', 'ford_fulkerson'):
            raise ValueError('unknown maximum-flow algorithm')
        self._capacities(integral=algorithm == 'ford_fulkerson')
        network = self.graph.copy()
        super_source, super_sink = network.add_vertex(), network.add_vertex()
        total = sum(e.weight for e in self.graph.edges())
        bound = total + 1 if type(total) is int else nextafter(total, inf)
        if isinstance(bound,float) and not isfinite(bound):
            raise ValueError('total floating capacity is too large for a finite superterminal bound')
        # Graph uses weight=... while FlowNetwork's public name is capacity.
        for v in sources:
            network.add_edge(super_source, v, bound)
        for v in sinks:
            network.add_edge(v, super_sink, bound)
        result = getattr(MaxFlow(network), algorithm)(super_source, super_sink)
        originals = set(self.graph.vertices())
        original_edges = {e.id for e in self.graph.edges()}
        return MultiFlowResult(result.value, {e.id: result.flow[e.id] for e in self.graph.edges()},
                               sources, sinks, tuple(v for v in result.source_side if v in originals),
                               tuple(v for v in result.sink_side if v in originals),
                               tuple(eid for eid in result.cut_edges if eid in original_edges), result.cut_capacity)
