"""Eulerian recognition, Fleury (3.2), and Hierholzer (3.3)."""
from __future__ import annotations

from dataclasses import dataclass

from ..graph import Graph
from ..chapter02 import Connectivity, Path


@dataclass(frozen=True)
class EulerianStatus:
    """Existence tests including circuits as trails; isolated vertices are ignored."""

    has_trail: bool
    has_circuit: bool
    odd_vertices: tuple[int, ...]
    active_vertices: tuple[int, ...]


class Eulerian:
    """Undirected Euler trails preserving exact edge IDs, including loops and parallels.

    No edges admits a zero-length closed trail; an empty vertex set yields
    Path((), ()). With edges present, all nonisolated vertices must be connected.
    Methods work on copies/snapshots and never consume edges of the input graph.
    """

    def __init__(self, graph: Graph) -> None:
        if graph.directed:
            raise ValueError('Eulerian requires an undirected graph')
        self.graph = graph

    def status(self) -> EulerianStatus:
        """Check active-vertex connectivity and parity in O(n+m)."""
        degrees = {v: self.graph.degree(v) for v in self.graph.vertices()}
        active = tuple(v for v, degree in degrees.items() if degree)
        odd = tuple(v for v, degree in degrees.items() if degree % 2)
        nontrivial = [part for part in Connectivity(self.graph).connected_components()
                      if degrees[part[0]]]
        connected = len(nontrivial) <= 1
        return EulerianStatus(connected and len(odd) in (0, 2),
                              connected and not odd, odd, active)

    def has_trail(self) -> bool:
        """Whether a trail covers every edge exactly once (possibly closed)."""
        return self.status().has_trail

    def has_circuit(self) -> bool:
        """Whether a closed trail covers every edge exactly once."""
        return self.status().has_circuit

    def _prepare(self, start: int | None, circuit: bool) -> tuple[bool, int | None]:
        if type(circuit) is not bool:
            raise TypeError('circuit must be bool')
        if start is not None and not self.graph.has_vertex(start):
            raise KeyError(f'unknown vertex: {start!r}')
        status = self.status()
        if not status.has_trail or (circuit and not status.has_circuit):
            return False, None
        if not self.graph.size:
            vertices = self.graph.vertices()
            return True, start if start is not None else vertices[0] if vertices else None
        valid = status.odd_vertices or status.active_vertices
        if start is None:
            start = valid[0]
        elif start not in valid:
            raise ValueError('start must be odd for an open trail, otherwise nonisolated')
        return True, start

    def fleury(self, start: int | None = None, *, circuit: bool = False) -> Path | None:
        """Follow residual nonbridge edges first; O((m+1)(n+m)) time, O(n+m) space.

        Return None when no required trail/circuit exists. An incompatible start
        on an otherwise feasible graph raises ValueError; unknown starts KeyError.
        """
        feasible, start = self._prepare(start, circuit)
        if not feasible:
            return None
        if start is None:
            return Path((), ())
        residual = self.graph.copy()
        vertices, edge_ids = [start], []
        current = start
        while residual.size:
            candidates = residual.incident_edges(current)
            chosen = candidates[0]
            if len(candidates) > 1:
                bridges = set(Connectivity(residual).bridges())
                chosen = next((e for e in candidates if e.id not in bridges), chosen)
            current = chosen.v if chosen.u == current else chosen.u
            vertices.append(current)
            edge_ids.append(chosen.id)
            residual.remove_edge(chosen.id)
        return Path(tuple(vertices), tuple(edge_ids))

    def hierholzer(self, start: int | None = None, *, circuit: bool = False) -> Path | None:
        """Splice residual tours via an iterative stack; O(n+m) time and space."""
        feasible, start = self._prepare(start, circuit)
        if not feasible:
            return None
        if start is None:
            return Path((), ())
        adj = {v: iter(entries) for v, entries in self.graph.adjacency_list().items()}
        used: set[int] = set()
        vertices, edge_ids = [start], []
        reverse_vertices, reverse_edges = [], []
        while vertices:
            current = vertices[-1]
            entry = next(adj[current], None)
            while entry is not None and entry[1] in used:
                entry = next(adj[current], None)
            if entry is None:
                reverse_vertices.append(vertices.pop())
                if edge_ids:
                    reverse_edges.append(edge_ids.pop())
            else:
                neighbor, eid, _ = entry
                used.add(eid)
                vertices.append(neighbor)
                edge_ids.append(eid)
        return Path(tuple(reversed(reverse_vertices)), tuple(reversed(reverse_edges)))
