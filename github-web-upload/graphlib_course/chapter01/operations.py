"""Chapter 1 operations. Results never mutate their operands."""
from __future__ import annotations

from collections import Counter
from typing import Iterable

from ..graph import Graph, Weight


class GraphOperations:
    """Compose graph operations around a graph object.

    Subgraphs preserve IDs. Union/intersection use weighted edge multisets and
    allocate new edge IDs. Complement and join require simple undirected inputs.
    """

    def __init__(self, graph: Graph) -> None:
        self.graph = graph

    def vertex_induced_subgraph(self, vertices: Iterable[int]) -> Graph:
        """Keep selected vertices and all edges whose endpoints are selected."""
        selected = set(vertices)
        for v in selected:
            self.graph._require_vertex(v)
        return self.graph._select(selected, (e.id for e in self.graph.edges() if e.u in selected and e.v in selected))

    def edge_induced_subgraph(self, edge_ids: Iterable[int]) -> Graph:
        """Keep selected edges and exactly their endpoints; empty selection is empty."""
        ids = tuple(dict.fromkeys(edge_ids))
        edges = [self.graph.edge(i) for i in ids]
        return self.graph._select({v for e in edges for v in (e.u, e.v)}, ids)

    def spanning_subgraph(self, edge_ids: Iterable[int]) -> Graph:
        """Keep all vertices and selected edges, including isolated vertices."""
        ids = tuple(dict.fromkeys(edge_ids))
        for eid in ids:
            self.graph.edge(eid)
        return self.graph._select(self.graph.vertices(), ids)

    @staticmethod
    def _simple(graph: Graph) -> None:
        if graph.directed or not graph.is_simple():
            raise ValueError("operation requires a simple undirected graph")

    def complement(self) -> Graph:
        """Simple undirected complement, with unit edge weights; ignore input weights."""
        self._simple(self.graph)
        result = self.graph._select(self.graph.vertices(), ())
        vertices = self.graph.vertices()
        adjacent = {frozenset((e.u, e.v)) for e in self.graph.edges()}
        for i, u in enumerate(vertices):
            for v in vertices[i + 1:]:
                if frozenset((u, v)) not in adjacent:
                    result.add_edge(u, v)
        return result

    @staticmethod
    def _counts(graph: Graph) -> Counter[tuple[int, int, Weight]]:
        return Counter((e.u, e.v, e.weight) if graph.directed else
                       (*sorted((e.u, e.v)), e.weight) for e in graph.edges())

    def _combine(self, other: Graph, *, intersection: bool) -> Graph:
        if self.graph.directed != other.directed:
            raise ValueError("graph directions must match")
        left, right = self._counts(self.graph), self._counts(other)
        counts = left & right if intersection else left | right
        vertices = dict.fromkeys(self.graph.vertices())
        if intersection:
            vertices = {v: None for v in vertices if other.has_vertex(v)}
        else:
            vertices.update(dict.fromkeys(other.vertices()))
        result = Graph(directed=self.graph.directed)
        for v in vertices:
            result.add_vertex(v)
        for (u, v, weight), count in counts.items():
            for _ in range(count):
                result.add_edge(u, v, weight)
        return result

    def union(self, other: Graph) -> Graph:
        """Weighted multiset union: max multiplicity for each (endpoints, weight)."""
        return self._combine(other, intersection=False)

    def intersection(self, other: Graph) -> Graph:
        """Common vertices and min multiplicity for each (endpoints, weight)."""
        return self._combine(other, intersection=True)

    def disjoint_union(self, other: Graph) -> tuple[Graph, dict[int, int], dict[int, int]]:
        """Return (graph, left_vertex_map, right_vertex_map); relabel to 1..n+m."""
        if self.graph.directed != other.directed:
            raise ValueError("graph directions must match")
        result = Graph(directed=self.graph.directed)
        maps = []
        for graph in (self.graph, other):
            mapping = {v: result.add_vertex() for v in graph.vertices()}
            for e in graph.edges():
                result.add_edge(mapping[e.u], mapping[e.v], e.weight)
            maps.append(mapping)
        return result, maps[0], maps[1]

    def join(self, other: Graph, *, weight: Weight = 1) -> tuple[Graph, dict[int, int], dict[int, int]]:
        """Disjoint union plus all cross edges; return graph and vertex maps."""
        self._simple(self.graph)
        self._simple(other)
        # Validate the cross weight even when one operand is empty.
        probe = Graph(1)
        probe.add_edge(1, 1, weight)
        result, left, right = self.disjoint_union(other)
        for u in left.values():
            for v in right.values():
                result.add_edge(u, v, weight)
        return result, left, right
