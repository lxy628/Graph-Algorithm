"""Supplementary exact Hamiltonian search; not a TSP solver."""
from __future__ import annotations

from ..graph import Graph
from ..chapter02 import Connectivity, Path


class Hamiltonian:
    """Iterative backtracking for an undirected Hamiltonian path/cycle.

    Weights are ignored. Return the first solution in insertion order, or None.
    Worst-case factorial time: intended for small graphs, with no silent cutoff.
    A cycle uses distinct edges; one vertex requires a loop and two vertices
    require two parallel edges. Empty graphs have no Hamiltonian path/cycle.
    """

    def __init__(self, graph: Graph) -> None:
        if graph.directed:
            raise ValueError('Hamiltonian requires an undirected graph')
        self.graph = graph

    def _search(self, start: int | None, *, cycle: bool) -> Path | None:
        if start is not None and not self.graph.has_vertex(start):
            raise KeyError(f'unknown vertex: {start!r}')
        if not self.graph.order or not Connectivity(self.graph).is_connected():
            return None
        adj = self.graph.adjacency_list()
        # Parallel choices are equivalent for extending a simple vertex path.
        # Keep up to two closing edges so a two-vertex cycle uses a distinct edge.
        choices, closing_edges = {}, {}
        for u, entries in adj.items():
            neighbors = {}
            for v, eid, _ in entries:
                ids = neighbors.setdefault(v, [])
                if len(ids) < 2:
                    ids.append(eid)
            choices[u] = tuple((v, ids[0]) for v, ids in neighbors.items())
            closing_edges[u] = neighbors
        roots = (start,) if start is not None else (next(iter(adj)),) if cycle else tuple(adj)
        for root in roots:
            vertices, edge_ids = [root], []
            seen, used_edges = {root}, set()
            stack = [iter(choices[root])]
            while stack:
                if len(vertices) == len(adj):
                    if not cycle:
                        return Path(tuple(vertices), tuple(edge_ids))
                    closing = next((eid for eid in closing_edges[vertices[-1]].get(root, ())
                                    if eid not in used_edges), None)
                    if closing is not None:
                        return Path(tuple(vertices + [root]), tuple(edge_ids + [closing]))
                    entry = None
                else:
                    entry = next(stack[-1], None)
                if entry is None:
                    stack.pop()
                    seen.remove(vertices.pop())
                    if edge_ids:
                        used_edges.remove(edge_ids.pop())
                    continue
                neighbor, eid = entry
                if neighbor in seen:
                    continue
                vertices.append(neighbor)
                edge_ids.append(eid)
                seen.add(neighbor)
                used_edges.add(eid)
                stack.append(iter(choices[neighbor]))
        return None

    def path(self, start: int | None = None) -> Path | None:
        """Find a spanning simple vertex path, optionally with a fixed start."""
        return self._search(start, cycle=False)

    def cycle(self, start: int | None = None) -> Path | None:
        """Find a spanning closed simple cycle, repeating its start once at the end."""
        return self._search(start, cycle=True)
