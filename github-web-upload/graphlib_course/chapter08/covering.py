"""Chapter 8: matching-based exact covers and independent/covering/dominating approximations."""
from __future__ import annotations

from ..graph import Graph
from ..chapter01 import GraphOperations
from ..chapter05 import Matching, MatchingResult


class Covering:
    """Undirected loopless graph algorithms; vertex approximations require simple graphs.

    Return original vertex/edge ID tuples, never claim greedy outputs are optimal.
    A minimum edge cover does not exist when an isolated vertex is present.
    """

    def __init__(self, graph: Graph) -> None:
        if graph.directed:
            raise ValueError('Covering requires an undirected graph')
        self.graph = graph

    def _loopless(self) -> None:
        if any(e.u == e.v for e in self.graph.edges()):
            raise ValueError('covering algorithms require a loopless graph')

    def _simple(self) -> None:
        if not self.graph.is_simple():
            raise ValueError('vertex approximations require a simple graph')

    def maximum_edge_independent_set(self) -> MatchingResult:
        """Exact maximum matching, using general-graph blossom."""
        self._loopless()
        return Matching(self.graph).blossom()

    def minimum_edge_cover(self) -> tuple[int, ...] | None:
        """Algorithm 8.1: maximum matching plus one edge per unmatched vertex; None if isolated."""
        self._loopless()
        if any(self.graph.degree(v) == 0 for v in self.graph.vertices()):
            return None
        matching = Matching(self.graph).blossom()
        chosen = dict.fromkeys(matching.edge_ids)
        for v in matching.unmatched:
            chosen[self.graph.incident_edges(v)[0].id] = None
        return tuple(chosen)

    def maximal_edge_independent_set(self) -> tuple[int, ...]:
        """Algorithm 8.2: insertion-order greedy maximal matching, not maximum matching."""
        self._loopless()
        used, chosen = set(),[]
        for e in self.graph.edges():
            if e.u not in used and e.v not in used:
                chosen.append(e.id)
                used.update((e.u,e.v))
        return tuple(chosen)

    def edge_dominating_set_approx(self) -> tuple[int, ...]:
        """A maximal matching is a 2-approximation to minimum edge domination."""
        return self.maximal_edge_independent_set()

    def independent_set_approx(self) -> tuple[int, ...]:
        """Algorithm 8.3: repeatedly select minimum residual-degree vertex; (Delta+1) bound."""
        self._simple()
        adj = {v:set(self.graph.neighbors(v)) for v in self.graph.vertices()}
        remaining, chosen = set(adj),[]
        while remaining:
            u = min((v for v in adj if v in remaining),key=lambda v:len(adj[v] & remaining))
            chosen.append(u)
            remaining.difference_update(adj[u] | {u})
        return tuple(chosen)

    def vertex_cover_approx(self) -> tuple[int, ...]:
        """Algorithm 8.4: take endpoints of a maximal matching, a 2-approximation."""
        self._simple()
        chosen = {v for eid in self.maximal_edge_independent_set()
                  for v in (self.graph.edge(eid).u,self.graph.edge(eid).v)}
        return tuple(v for v in self.graph.vertices() if v in chosen)

    def dominating_set_approx(self) -> tuple[int, ...]:
        """Algorithm 8.5: greedy maximum uncovered closed-neighborhood coverage; H_(Delta+1)."""
        self._simple()
        closed = {v:set(self.graph.neighbors(v)) | {v} for v in self.graph.vertices()}
        uncovered, chosen = set(closed),[]
        while uncovered:
            u = max(closed,key=lambda v:len(closed[v] & uncovered))
            chosen.append(u)
            uncovered.difference_update(closed[u])
        return tuple(chosen)

    def clique_approx(self) -> tuple[int, ...]:
        """Supplement: apply the independent-set approximation to the complement graph."""
        self._simple()
        return Covering(GraphOperations(self.graph).complement()).independent_set_approx()
