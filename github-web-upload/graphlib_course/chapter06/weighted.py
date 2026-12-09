"""Weighted shortest paths, minimum spanning forests, perfect matching and postman."""
from __future__ import annotations

from dataclasses import dataclass
from functools import lru_cache
from heapq import heappop, heappush
from itertools import count
from math import inf

from ..graph import Graph, Weight
from ..errors import NegativeCycleError
from ..chapter02 import Connectivity, Path, ShortestPathResult
from ..chapter03 import Eulerian
from ..chapter05.matching import MatchingResult, matching_result


class ShortestPaths:
    """Directed or undirected weighted shortest paths; exact original parent edge IDs."""

    def __init__(self, graph: Graph) -> None:
        self.graph = graph

    def dijkstra(self, source: int) -> ShortestPathResult:
        """Nonnegative-weight single-source shortest paths; reject any negative edge."""
        self.graph._require_vertex(source)
        if any(e.weight < 0 for e in self.graph.edges()):
            raise ValueError('Dijkstra requires nonnegative weights')
        adj = self.graph.adjacency_list()
        distance = dict.fromkeys(adj, inf)
        parent, parent_edge = dict.fromkeys(adj), dict.fromkeys(adj)
        distance[source] = 0
        serial = count()
        heap = [(0, next(serial), source)]
        while heap:
            cost, _, u = heappop(heap)
            if cost != distance[u]:
                continue
            for v, eid, weight in adj[u]:
                candidate = cost + weight
                if candidate < distance[v]:
                    distance[v] = candidate
                    parent[v], parent_edge[v] = u, eid
                    heappush(heap, (candidate, next(serial), v))
        return ShortestPathResult(source, distance, parent, parent_edge)

    def bellman_ford(self, source: int) -> ShortestPathResult:
        """Allow negative edges; raise NegativeCycleError only for source-reachable cycles."""
        self.graph._require_vertex(source)
        vertices = self.graph.vertices()
        arcs = [(e.u, e.v, e.id, e.weight) for e in self.graph.edges()]
        if not self.graph.directed:
            arcs += [(e.v, e.u, e.id, e.weight) for e in self.graph.edges() if e.u != e.v]
        distance = dict.fromkeys(vertices, inf)
        parent, parent_edge = dict.fromkeys(vertices), dict.fromkeys(vertices)
        distance[source] = 0
        for _ in range(len(vertices) - 1):
            changed = False
            for u, v, eid, weight in arcs:
                if distance[u] != inf and distance[u] + weight < distance[v]:
                    distance[v] = distance[u] + weight
                    parent[v], parent_edge[v] = u, eid
                    changed = True
            if not changed:
                break
        if any(distance[u] != inf and distance[u] + weight < distance[v] for u,v,_,weight in arcs):
            raise NegativeCycleError('negative cycle reachable from source')
        return ShortestPathResult(source, distance, parent, parent_edge)

    def floyd_warshall(self) -> AllPairsResult:
        """All-pairs shortest paths; reject a negative cycle anywhere in the graph."""
        vertices = self.graph.vertices()
        distance = {u: {v: 0 if u == v else inf for v in vertices} for u in vertices}
        next_vertex, next_edge = {}, {}
        for u, entries in self.graph.adjacency_list().items():
            for v, eid, weight in entries:
                if weight < distance[u][v]:
                    distance[u][v] = weight
                    next_vertex[u,v], next_edge[u,v] = v, eid
        for k in vertices:
            for u in vertices:
                if distance[u][k] == inf:
                    continue
                for v in vertices:
                    if distance[k][v] == inf:
                        continue
                    candidate = distance[u][k] + distance[k][v]
                    if candidate < distance[u][v]:
                        distance[u][v] = candidate
                        next_vertex[u,v] = next_vertex[u,k]
                        next_edge[u,v] = next_edge[u,k]
        if any(distance[v][v] < 0 for v in vertices):
            raise NegativeCycleError('negative cycle in all-pairs graph')
        return AllPairsResult(vertices, distance, next_vertex, next_edge)


@dataclass(frozen=True)
class AllPairsResult:
    """Full distance maps and successor edge maps; unreachable pairs have inf."""

    vertices: tuple[int, ...]
    distances: dict[int, dict[int, Weight]]
    next_vertex: dict[tuple[int, int], int]
    next_edge: dict[tuple[int, int], int]

    def path(self, source: int, target: int) -> Path | None:
        """Recover a shortest path, with a zero-length self path and None if unreachable."""
        if type(source) is not int or source not in self.distances:
            raise KeyError(source)
        if type(target) is not int or target not in self.distances:
            raise KeyError(target)
        if self.distances[source][target] == inf:
            return None
        vertices, edges = [source], []
        while source != target:
            edges.append(self.next_edge[source,target])
            source = self.next_vertex[source,target]
            vertices.append(source)
        return Path(tuple(vertices), tuple(edges))


class _DisjointSet:
    def __init__(self, vertices):
        self.parent = {v:v for v in vertices}
        self.rank = dict.fromkeys(vertices, 0)

    def find(self, v):
        while self.parent[v] != v:
            self.parent[v] = self.parent[self.parent[v]]
            v = self.parent[v]
        return v

    def union(self, u, v):
        u, v = self.find(u), self.find(v)
        if u == v:
            return False
        if self.rank[u] < self.rank[v]:
            u, v = v, u
        self.parent[v] = u
        if self.rank[u] == self.rank[v]:
            self.rank[u] += 1
        return True


@dataclass(frozen=True)
class SpanningForestResult:
    """Minimum forest edge IDs, total weight, and vertex components."""

    edge_ids: tuple[int, ...]
    weight: Weight
    components: tuple[tuple[int, ...], ...]

    @property
    def is_tree(self) -> bool:
        """Whether this forest spans one nonempty connected graph."""
        return len(self.components) == 1


class MST:
    """Minimum spanning forests; isolated vertices retained, loops never selected."""

    def __init__(self, graph: Graph) -> None:
        if graph.directed:
            raise ValueError('MST requires an undirected graph')
        self.graph = graph

    def _result(self, ids, require_connected):
        components = Connectivity(self.graph).connected_components()
        if require_connected and len(components) != 1:
            raise ValueError('a connected nonempty graph is required')
        return SpanningForestResult(tuple(ids), sum(self.graph.edge(i).weight for i in ids), components)

    def kruskal(self, *, require_connected: bool = False) -> SpanningForestResult:
        """Sort edges then join different components using a disjoint-set forest."""
        sets = _DisjointSet(self.graph.vertices())
        chosen = [e.id for e in sorted(self.graph.edges(), key=lambda e:e.weight)
                  if sets.union(e.u,e.v)]
        return self._result(chosen, require_connected)

    def prim(self, start: int | None = None, *, require_connected: bool = False) -> SpanningForestResult:
        """Grow trees by cheapest crossing edges, restarting on unvisited components."""
        if start is not None:
            self.graph._require_vertex(start)
        adj = self.graph.adjacency_list()
        candidates = tuple(adj) if start is None else (start, *[v for v in adj if v != start])
        visited, chosen, serial = set(), [], count()
        for root in candidates:
            if root in visited:
                continue
            heap = [(0, next(serial), root, None)]
            while heap:
                _, _, u, eid = heappop(heap)
                if u in visited:
                    continue
                visited.add(u)
                if eid is not None:
                    chosen.append(eid)
                for v, edge, weight in adj[u]:
                    if v not in visited:
                        heappush(heap,(weight,next(serial),v,edge))
        return self._result(chosen, require_connected)


class WeightedMatching:
    """Exact minimum-weight perfect matching by subset DP (exponential, small graphs).

    The textbook names this optimization as a dependency but does not provide a
    numbered weighted blossom implementation. This implementation is exact, not
    a claim to implement polynomial weighted blossom. Weights may be negative.
    """

    def __init__(self, graph: Graph) -> None:
        if graph.directed:
            raise ValueError('WeightedMatching requires an undirected graph')
        self.graph = graph

    def minimum_weight_perfect_matching(self) -> MatchingResult | None:
        """O(n²2^n) upper bound; no perfect matching returns None; empty graph has one."""
        vertices = self.graph.vertices()
        if len(vertices) % 2:
            return None
        index = {v:i for i,v in enumerate(vertices)}
        best_edge = {}
        for e in self.graph.edges():
            if e.u == e.v:
                continue
            key = tuple(sorted((index[e.u],index[e.v])))
            if key not in best_edge or e.weight < self.graph.edge(best_edge[key]).weight:
                best_edge[key] = e.id
        @lru_cache(None)
        def solve(mask):
            if mask == 0:
                return 0, ()
            first = (mask & -mask).bit_length() - 1
            remaining = mask ^ (1 << first)
            optimum = None
            for j in range(first + 1,len(vertices)):
                if remaining & (1 << j) and (first,j) in best_edge:
                    sub = solve(remaining ^ (1 << j))
                    if sub is not None:
                        eid = best_edge[first,j]
                        candidate = (self.graph.edge(eid).weight + sub[0], (eid,*sub[1]))
                        if optimum is None or candidate[0] < optimum[0]:
                            optimum = candidate
            return optimum
        answer = solve((1 << len(vertices)) - 1)
        return None if answer is None else matching_result(self.graph,answer[1])


@dataclass(frozen=True)
class PostmanResult:
    """Closed postman walk; original edge IDs may repeat exactly as needed."""

    tour: Path
    weight: Weight
    duplicated_edges: tuple[int, ...]


class Postman:
    """Undirected nonnegative Chinese postman via shortest paths, parity matching and Euler tour."""

    def __init__(self, graph: Graph) -> None:
        if graph.directed:
            raise ValueError('Postman requires an undirected graph')
        self.graph = graph

    def edmonds_johnson(self, start: int | None = None) -> PostmanResult | None:
        """Exact route; disconnected edge support returns None; matching uses subset DP."""
        if start is not None:
            self.graph._require_vertex(start)
        if any(e.weight < 0 for e in self.graph.edges()):
            raise ValueError('postman requires nonnegative weights')
        active = tuple(v for v in self.graph.vertices() if self.graph.degree(v))
        if active:
            reached = Connectivity(self.graph).connected_components()
            active_set = set(active)
            if sum(any(v in active_set for v in part) for part in reached) != 1:
                return None
            if start is not None and start not in active:
                raise ValueError('postman start must be nonisolated')
        if start is None and active:
            start = active[0]
        odd = tuple(v for v in active if self.graph.degree(v) % 2)
        metric = Graph()
        for v in odd:
            metric.add_vertex(v)
        shortest = {v:ShortestPaths(self.graph).dijkstra(v) for v in odd}
        for i,u in enumerate(odd):
            for v in odd[i+1:]:
                metric.add_edge(u,v,shortest[u].distances[v])
        matching = WeightedMatching(metric).minimum_weight_perfect_matching()
        augmented = self.graph.copy()
        original = {e.id:e.id for e in augmented.edges()}
        duplicates = []
        for eid in matching.edge_ids:
            pair = metric.edge(eid)
            for edge_id in shortest[pair.u].path_to(pair.v).edge_ids:
                e = self.graph.edge(edge_id)
                original[augmented.add_edge(e.u,e.v,e.weight)] = edge_id
                duplicates.append(edge_id)
        trail = Eulerian(augmented).hierholzer(start,circuit=True)
        tour = Path(trail.vertices,tuple(original[eid] for eid in trail.edge_ids))
        return PostmanResult(tour,sum(self.graph.edge(eid).weight for eid in tour.edge_ids),tuple(duplicates))
