"""Bipartite augmenting paths, Hopcroft-Karp, and Edmonds' unweighted blossom."""
from __future__ import annotations

from collections import deque
from dataclasses import dataclass
from math import inf
from typing import Iterable

from ..graph import Graph, Weight
from ..chapter03 import GraphRecognition
from ..chapter07.flow import FlowNetwork, MaxFlow


@dataclass(frozen=True)
class MatchingResult:
    """A matching using original edge IDs; weight is descriptive unless optimized."""

    edge_ids: tuple[int, ...]
    pairs: tuple[tuple[int, int], ...]
    unmatched: tuple[int, ...]
    weight: Weight

    @property
    def cardinality(self) -> int:
        """Number of matched edges."""
        return len(self.edge_ids)

    @property
    def is_perfect(self) -> bool:
        """Whether every vertex is matched, including the empty perfect matching."""
        return not self.unmatched


def matching_result(graph: Graph, edge_ids: Iterable[int]) -> MatchingResult:
    """Build an independent certificate from edge IDs in their given order."""
    ids = tuple(edge_ids)
    edges = [graph.edge(i) for i in ids]
    matched = {v for e in edges for v in (e.u, e.v)}
    return MatchingResult(ids, tuple((e.u, e.v) for e in edges),
                          tuple(v for v in graph.vertices() if v not in matched),
                          sum(e.weight for e in edges))


class Matching:
    """Maximum-cardinality undirected matching. Loops are ignored, parallels deduplicated."""

    def __init__(self, graph: Graph) -> None:
        if graph.directed:
            raise ValueError('Matching requires an undirected graph')
        self.graph = graph

    def _bipartition(self, left: Iterable[int] | None):
        if left is None:
            result = GraphRecognition(self.graph).bipartite_bfs()
            if not result.is_bipartite:
                raise ValueError('bipartite matching requires a bipartite graph')
            left, right = result.parts
        else:
            left = tuple(left)
            for v in left:
                self.graph._require_vertex(v)
            left = tuple(dict.fromkeys(left))
            chosen = set(left)
            right = tuple(v for v in self.graph.vertices() if v not in chosen)
            if any((e.u in chosen) == (e.v in chosen) for e in self.graph.edges()):
                raise ValueError('edges must cross the specified bipartition')
        chosen = set(left)
        adj, edge_ids = {u: [] for u in left}, {}
        for e in self.graph.edges():
            u, v = (e.u, e.v) if e.u in chosen else (e.v, e.u)
            if (u, v) not in edge_ids:
                edge_ids[u, v] = e.id
                adj[u].append(v)
        return tuple(left), tuple(right), adj, edge_ids

    @staticmethod
    def _flip(right: int, previous: dict[int, int], mate_left: dict[int, int],
              mate_right: dict[int, int]) -> None:
        while right is not None:
            left = previous[right]
            old = mate_left.get(left)
            mate_left[left], mate_right[right] = right, left
            right = old

    def _dfsap(self, root, adj, mate_left, mate_right) -> bool:
        """DFSAP: find and flip one alternating augmenting path from an unmatched left root."""
        previous, seen = {}, set()
        stack = [(root, iter(adj[root]))]
        while stack:
            u, iterator = stack[-1]
            v = next(iterator, None)
            if v is None:
                stack.pop()
                continue
            if v in seen:
                continue
            seen.add(v)
            previous[v] = u
            if v not in mate_right:
                self._flip(v, previous, mate_left, mate_right)
                return True
            partner = mate_right[v]
            stack.append((partner, iter(adj[partner])))
        return False

    def hungarian(self, left: Iterable[int] | None = None) -> MatchingResult:
        """DFS augmenting-path bipartite maximum matching; O(nm)."""
        left, _, adj, edge_ids = self._bipartition(left)
        mate_left, mate_right = {}, {}
        for u in left:
            self._dfsap(u, adj, mate_left, mate_right)
        return matching_result(self.graph, (edge_ids[u, mate_left[u]] for u in left if u in mate_left))

    @staticmethod
    def _hk_init(left, right):
        """HKInit: initialize an empty matching and phase-independent vertex lists."""
        return {}, {}

    @staticmethod
    def _hk_bfs(left, adj, mate_left, mate_right):
        """HKBFS: build alternating layers and distance to the nearest unmatched right."""
        distance = {u: 0 if u not in mate_left else inf for u in left}
        queue = deque(u for u in left if u not in mate_left)
        terminal = inf
        while queue:
            u = queue.popleft()
            if distance[u] >= terminal:
                continue
            for v in adj[u]:
                partner = mate_right.get(v)
                if partner is None:
                    terminal = distance[u] + 1
                elif distance[partner] == inf:
                    distance[partner] = distance[u] + 1
                    queue.append(partner)
        return distance, terminal

    def _hk_paths(self, left, adj, mate_left, mate_right, distance, terminal):
        """HKPaths: augment a blocking family of shortest alternating paths in layers."""
        iterators = {u: iter(adj[u]) for u in left}
        for root in left:
            if root in mate_left:
                continue
            stack, previous = [root], {}
            while stack:
                u = stack[-1]
                v = next(iterators[u], None)
                if v is None:
                    distance[u] = inf
                    stack.pop()
                    continue
                partner = mate_right.get(v)
                if partner is None and distance[u] + 1 == terminal:
                    previous[v] = u
                    self._flip(v, previous, mate_left, mate_right)
                    break
                if partner is not None and distance[partner] == distance[u] + 1:
                    previous[v] = u
                    stack.append(partner)

    def hopcroft_karp(self, left: Iterable[int] | None = None) -> MatchingResult:
        """Layered bipartite matching via HKInit/HKBFS/HKPaths; O(m sqrt(n)) core work."""
        left, right, adj, edge_ids = self._bipartition(left)
        mate_left, mate_right = self._hk_init(left, right)
        while True:
            distance, terminal = self._hk_bfs(left, adj, mate_left, mate_right)
            if terminal == inf:
                break
            self._hk_paths(left, adj, mate_left, mate_right, distance, terminal)
        return matching_result(self.graph, (edge_ids[u, mate_left[u]] for u in left if u in mate_left))

    def flow_matching(self, left: Iterable[int] | None = None) -> MatchingResult:
        """Bipartite matching through a unit-capacity maximum-flow reduction."""
        left, right, adj, edge_ids = self._bipartition(left)
        network = FlowNetwork()
        node = {v: network.add_vertex() for v in self.graph.vertices()}
        source, sink = network.add_vertex(), network.add_vertex()
        for u in left:
            network.add_edge(source, node[u])
        for v in right:
            network.add_edge(node[v], sink)
        mapping = {}
        for u in left:
            for v in adj[u]:
                mapping[network.add_edge(node[u], node[v])] = edge_ids[u, v]
        result = MaxFlow(network).edmonds_karp(source, sink)
        return matching_result(self.graph, (original for eid, original in mapping.items() if result.flow[eid]))

    def blossom(self) -> MatchingResult:
        """Edmonds alternating-forest blossom contraction for general graphs; O(n³)."""
        vertices = self.graph.vertices()
        index = {v: i for i, v in enumerate(vertices)}
        adj = [[] for _ in vertices]
        edge_ids = {}
        for e in self.graph.edges():
            if e.u == e.v:
                continue
            u, v = index[e.u], index[e.v]
            if (u, v) not in edge_ids:
                edge_ids[u, v] = edge_ids[v, u] = e.id
                adj[u].append(v)
                adj[v].append(u)
        n, mate = len(vertices), [-1] * len(vertices)
        for root in range(n):
            if mate[root] != -1:
                continue
            parent, base, used = [-1] * n, list(range(n)), [False] * n
            queue = deque([root])
            used[root] = True

            def lca(a, b):
                ancestors = set()
                while True:
                    a = base[a]
                    ancestors.add(a)
                    if mate[a] == -1:
                        break
                    a = parent[mate[a]]
                while base[b] not in ancestors:
                    b = parent[mate[base[b]]]
                return base[b]

            def mark_path(v, common, child, blossom):
                while base[v] != common:
                    blossom[base[v]] = blossom[base[mate[v]]] = True
                    parent[v] = child
                    child = mate[v]
                    v = parent[mate[v]]

            finish = -1
            while queue and finish == -1:
                u = queue.popleft()
                for v in adj[u]:
                    if base[u] == base[v] or mate[u] == v:
                        continue
                    if v == root or (mate[v] != -1 and parent[mate[v]] != -1):
                        common = lca(u, v)
                        contracted = [False] * n
                        mark_path(u, common, v, contracted)
                        mark_path(v, common, u, contracted)
                        for i in range(n):
                            if contracted[base[i]]:
                                base[i] = common
                                if not used[i]:
                                    used[i] = True
                                    queue.append(i)
                    elif parent[v] == -1:
                        parent[v] = u
                        if mate[v] == -1:
                            finish = v
                            break
                        partner = mate[v]
                        used[partner] = True
                        queue.append(partner)
            while finish != -1:
                previous = parent[finish]
                after = mate[previous] if previous != -1 else -1
                mate[finish], mate[previous] = previous, finish
                finish = after
        return matching_result(self.graph, (edge_ids[u, v] for u, v in enumerate(mate) if u < v))

    def perfect_matching(self) -> MatchingResult | None:
        """General perfect matching, or None if no perfect matching exists."""
        result = self.blossom()
        return result if result.is_perfect else None
