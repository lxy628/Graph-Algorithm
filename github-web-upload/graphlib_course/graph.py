"""Mutable adjacency-list graphs with stable vertex and edge identifiers."""
from __future__ import annotations

from dataclasses import dataclass
from math import isfinite
from typing import Iterable, Literal, Union

Weight = Union[int, float]


@dataclass(frozen=True)
class Edge:
    """Immutable edge; u/v record insertion orientation, even in undirected graphs."""

    id: int
    u: int
    v: int
    weight: Weight = 1


class Graph:
    """A weighted multigraph. Vertices are positive integers; n creates 1..n.

    Parallel edges and loops are supported. Endpoint vertices must already exist.
    Queries return snapshots. Deleting vertices never renumbers surviving objects.
    """

    def __init__(self, n: int = 0, *, directed: bool = False) -> None:
        if type(n) is not int or n < 0:
            raise ValueError("n must be a nonnegative integer")
        if type(directed) is not bool:
            raise TypeError("directed must be bool")
        self._directed = directed
        self._out: dict[int, dict[int, None]] = {v: {} for v in range(1, n + 1)}
        self._in: dict[int, dict[int, None]] = {v: {} for v in range(1, n + 1)}
        self._edges: dict[int, Edge] = {}
        self._next_vertex = n + 1
        self._next_edge = 1

    @property
    def directed(self) -> bool:
        """Whether edges have an orientation (read only)."""
        return self._directed

    @property
    def order(self) -> int:
        """Number of vertices."""
        return len(self._out)

    @property
    def size(self) -> int:
        """Number of edges, counting each loop and parallel edge separately."""
        return len(self._edges)

    def vertices(self) -> tuple[int, ...]:
        """Vertex IDs in insertion order."""
        return tuple(self._out)

    def edges(self) -> tuple[Edge, ...]:
        """Edges in insertion order (immutable records)."""
        return tuple(self._edges.values())

    def _require_vertex(self, v: int) -> None:
        if type(v) is not int or v not in self._out:
            raise KeyError(f"unknown vertex: {v!r}")

    def has_vertex(self, v: int) -> bool:
        """Test membership without treating bool as an integer vertex."""
        return type(v) is int and v in self._out

    def add_vertex(self, v: int | None = None) -> int:
        """Add a positive integer vertex, or allocate a never-used automatic ID."""
        if v is None:
            v = self._next_vertex
        if type(v) is not int or v <= 0:
            raise ValueError("vertex ID must be a positive integer")
        if v in self._out:
            raise ValueError(f"vertex already exists: {v}")
        self._out[v], self._in[v] = {}, {}
        self._next_vertex = max(self._next_vertex, v + 1)
        return v

    def add_edge(self, u: int, v: int, weight: Weight = 1) -> int:
        """Add one edge and return its unique, never-reused positive ID."""
        self._require_vertex(u)
        self._require_vertex(v)
        if type(weight) not in (int, float):
            raise TypeError("weight must be int or float, excluding bool")
        if isinstance(weight, float) and not isfinite(weight):
            raise ValueError("weight must be finite")
        eid = self._next_edge
        self._insert(Edge(eid, u, v, weight))
        return eid

    def _insert(self, edge: Edge) -> None:
        self._edges[edge.id] = edge
        self._out[edge.u][edge.id] = None
        self._in[edge.v][edge.id] = None
        if not self.directed:
            self._out[edge.v][edge.id] = None
            self._in[edge.u][edge.id] = None
        self._next_edge = max(self._next_edge, edge.id + 1)

    def edge(self, edge_id: int) -> Edge:
        """Look up an edge; unknown IDs raise KeyError."""
        if type(edge_id) is not int or edge_id not in self._edges:
            raise KeyError(f"unknown edge: {edge_id!r}")
        return self._edges[edge_id]

    def remove_edge(self, edge_id: int) -> Edge:
        """Remove exactly one edge by ID and return its record."""
        edge = self.edge(edge_id)
        del self._edges[edge_id]
        for table in (self._out, self._in):
            for v in (edge.u, edge.v):
                table[v].pop(edge_id, None)
        return edge

    def remove_vertex(self, v: int) -> None:
        """Remove v and all incident edges, including incoming directed edges."""
        self._require_vertex(v)
        for eid in tuple(dict.fromkeys((*self._out[v], *self._in[v]))):
            self.remove_edge(eid)
        del self._out[v], self._in[v]

    def edges_between(self, u: int, v: int) -> tuple[Edge, ...]:
        """All u-to-v edges, in insertion order; reverse direction only if undirected."""
        self._require_vertex(u)
        self._require_vertex(v)
        edges = (self._edges[eid] for eid in self._out[u])
        return tuple(e for e in edges if
                     (e.v if self.directed or e.u == u else e.u) == v)

    def has_edge(self, u: int, v: int) -> bool:
        """Whether an edge joins existing vertices u and v."""
        return bool(self.edges_between(u, v))

    def incident_edges(self, v: int, *, direction: Literal['out', 'in', 'both'] = 'both') -> tuple[Edge, ...]:
        """Incident edge snapshot; loops appear once, even for direction='both'."""
        self._require_vertex(v)
        if direction not in ('out', 'in', 'both'):
            raise ValueError("direction must be out, in, or both")
        ids = self._out[v] if direction == 'out' else self._in[v]
        if direction == 'both':
            ids = dict.fromkeys((*self._out[v], *self._in[v]))
        return tuple(self._edges[eid] for eid in ids)

    def neighbors(self, v: int, *, direction: Literal['out', 'in', 'both'] = 'out') -> tuple[int, ...]:
        """Distinct neighbors in index order; both lists outgoing before incoming."""
        result: dict[int, None] = {}
        for e in self.incident_edges(v, direction=direction):
            result[e.v if e.u == v else e.u] = None
        return tuple(result)

    def out_degree(self, v: int) -> int:
        """Outgoing degree; for an undirected graph this is the ordinary degree."""
        self._require_vertex(v)
        if not self.directed:
            return len(self._out[v]) + sum(self._edges[i].u == self._edges[i].v for i in self._out[v])
        return len(self._out[v])

    def in_degree(self, v: int) -> int:
        """Incoming degree; a directed loop contributes one."""
        self._require_vertex(v)
        return len(self._in[v]) if self.directed else self.out_degree(v)

    def degree(self, v: int) -> int:
        """Total degree (in + out if directed); each loop contributes two."""
        return self.out_degree(v) + self.in_degree(v) if self.directed else self.out_degree(v)

    def degree_sequence(self) -> tuple[int, ...]:
        """Total degrees sorted in nonincreasing order."""
        return tuple(sorted((self.degree(v) for v in self._out), reverse=True))

    def max_degree(self) -> int:
        """Maximum total degree, or zero for the empty graph."""
        return max((self.degree(v) for v in self._out), default=0)

    def min_degree(self) -> int:
        """Minimum total degree, or zero for the empty graph."""
        return min((self.degree(v) for v in self._out), default=0)

    def is_simple(self) -> bool:
        """Whether there are no loops or parallel edges (weights are ignored)."""
        seen = set()
        for e in self._edges.values():
            key = (e.u, e.v) if self.directed else tuple(sorted((e.u, e.v)))
            if e.u == e.v or key in seen:
                return False
            seen.add(key)
        return True

    def adjacency_list(self) -> dict[int, tuple[tuple[int, int, Weight], ...]]:
        """Map vertex to (neighbor, edge_id, weight) outgoing entries; loops appear once."""
        return {v: tuple((e.v if e.u == v else e.u, e.id, e.weight)
                         for e in self.incident_edges(v, direction='out')) for v in self._out}

    def adjacency_matrix(self, *, mode: Literal['count', 'weight'] = 'count') -> tuple[tuple[int, ...], list[list[Weight | None]]]:
        """Return (vertex_order, matrix). Count mode counts multiplicity (undirected loops twice, directed once).

        Weight mode uses minimum parallel-edge weight and None for absence;
        diagonal entries are None unless an actual loop exists.
        """
        if mode not in ('count', 'weight'):
            raise ValueError("mode must be count or weight")
        vertices = self.vertices()
        index = {v: i for i, v in enumerate(vertices)}
        matrix = [[0 if mode == 'count' else None for _ in vertices] for _ in vertices]
        for e in self._edges.values():
            pairs = [(e.u, e.v)]
            if not self.directed and e.u != e.v:
                pairs.append((e.v, e.u))
            for u, v in pairs:
                i, j = index[u], index[v]
                old = matrix[i][j]
                increment = 2 if not self.directed and u == v else 1
                matrix[i][j] = old + increment if mode == 'count' else e.weight if old is None else min(old, e.weight)
        return vertices, matrix

    def incidence_matrix(self) -> tuple[tuple[int, ...], tuple[int, ...], list[list[int]]]:
        """Return (vertices, edge_ids, matrix). Directed: tail -1, head +1.

        Undirected loops have entry 2; directed loops yield a zero column.
        """
        vertices, edges = self.vertices(), self.edges()
        index = {v: i for i, v in enumerate(vertices)}
        matrix = [[0 for _ in edges] for _ in vertices]
        for j, e in enumerate(edges):
            matrix[index[e.u]][j] += -1 if self.directed else 1
            matrix[index[e.v]][j] += 1
        return vertices, tuple(e.id for e in edges), matrix

    def _select(self, vertices: Iterable[int], edge_ids: Iterable[int]) -> Graph:
        selected = set(vertices)
        result = self.__class__(directed=self.directed) if type(self) is Graph else self.__class__()
        for v in self._out:
            if v in selected:
                result.add_vertex(v)
        for eid in edge_ids:
            result._insert(self.edge(eid))
        result._next_edge = self._next_edge
        result._next_vertex = self._next_vertex
        return result

    def copy(self) -> Graph:
        """Independent graph with the same immutable edge records and stable IDs."""
        return self._select(self._out, self._edges)


class UndirectedGraph(Graph):
    """Weighted undirected multigraph with vertices initially numbered 1..n."""

    def __init__(self, n: int = 0) -> None:
        super().__init__(n, directed=False)


class DirectedGraph(Graph):
    """Weighted directed multigraph with vertices initially numbered 1..n."""

    def __init__(self, n: int = 0) -> None:
        super().__init__(n, directed=True)
