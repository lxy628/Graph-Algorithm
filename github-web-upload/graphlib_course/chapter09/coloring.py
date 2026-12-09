"""Textbook DCEC/MDMatching/EulerPartition, Misra-Gries, and degree-order vertex coloring."""
from __future__ import annotations

from collections import deque
from dataclasses import dataclass

from ..graph import Graph
from ..chapter02 import Path
from ..chapter03 import GraphRecognition
from ..chapter05 import Matching


@dataclass(frozen=True)
class ColoringResult:
    """Positive integer colors keyed by original vertex or edge IDs."""

    colors: dict[int, int]
    color_count: int


class Coloring:
    """Undirected coloring; DCEC accepts loopless bipartite multigraphs, Misra-Gries simple graphs."""

    def __init__(self, graph: Graph) -> None:
        if graph.directed:
            raise ValueError('Coloring requires an undirected graph')
        self.graph = graph

    def _bipartite(self):
        result = GraphRecognition(self.graph).bipartite_bfs()
        if not result.is_bipartite:
            raise ValueError('bipartite graph required')
        return result.parts

    def md_matching(self) -> tuple[int, ...]:
        """Algorithm 9.2: combine two restricted maximum matchings through their symmetric difference."""
        left,right = self._bipartite()
        degrees = {v:self.graph.degree(v) for v in self.graph.vertices()}
        delta = max(degrees.values(),default=0)
        if delta == 0:
            return ()
        critical_left = {v for v in left if degrees[v] == delta}
        critical_right = {v for v in right if degrees[v] == delta}
        first = self.graph._select(self.graph.vertices(),(e.id for e in self.graph.edges()
                                                         if e.u in critical_left or e.v in critical_left))
        second = self.graph._select(self.graph.vertices(),(e.id for e in self.graph.edges()
                                                          if e.u in critical_right or e.v in critical_right))
        m1 = set(Matching(first).hopcroft_karp(left).edge_ids)
        m2 = set(Matching(second).hopcroft_karp(left).edge_ids)
        selected, difference = m1 & m2,m1 ^ m2
        adj = {v:[] for v in self.graph.vertices()}
        for e in self.graph.edges():
            if e.id in difference:
                adj[e.u].append((e.v,e.id))
                adj[e.v].append((e.u,e.id))
        remaining = set(difference)
        # Components of the symmetric difference are paths or even cycles.
        seen = set()
        for root in adj:
            if root in seen or not adj[root]:
                continue
            component = [root]
            seen.add(root)
            for u in component:
                for v,_ in adj[u]:
                    if v not in seen:
                        seen.add(v)
                        component.append(v)
            endpoints = [v for v in component if len(adj[v]) == 1]
            critical = [v for v in endpoints if degrees[v] == delta]
            current = (critical or endpoints or component)[0]
            position = 0
            while True:
                candidate = next(((v,eid) for v,eid in adj[current] if eid in remaining),None)
                if candidate is None:
                    break
                current,eid = candidate
                remaining.remove(eid)
                if position % 2 == 0:
                    selected.add(eid)
                position += 1
        return tuple(e.id for e in self.graph.edges() if e.id in selected)

    def euler_partition(self) -> tuple[Path, ...]:
        """Algorithm 9.3: maximal residual trails, preferring odd-degree starting points."""
        self._bipartite()
        adj = {v:{} for v in self.graph.vertices()}
        for e in self.graph.edges():
            adj[e.u][e.id],adj[e.v][e.id] = e.v,e.u
        iterators = {v:iter(tuple(adj[v])) for v in adj}
        odd = deque(v for v in adj if len(adj[v]) % 2)
        roots = deque(adj)
        trails = []
        remaining = self.graph.size
        while remaining:
            while odd and len(adj[odd[0]]) % 2 == 0:
                odd.popleft()
            if odd:
                current = odd.popleft()
            else:
                while roots and not adj[roots[0]]:
                    roots.popleft()
                current = roots[0]
            vertices,edges = [current],[]
            while adj[current]:
                eid = next(iterators[current])
                while eid not in adj[current]:
                    eid = next(iterators[current])
                neighbor = adj[current].pop(eid)
                del adj[neighbor][eid]
                for v in (current,neighbor):
                    if len(adj[v]) % 2:
                        odd.append(v)
                edges.append(eid)
                vertices.append(neighbor)
                current = neighbor
                remaining -= 1
            trails.append(Path(tuple(vertices),tuple(edges)))
        return tuple(trails)

    def dcec(self) -> ColoringResult:
        """Algorithm 9.1: remove max-degree-covering matching if odd, then recursively split Euler trails."""
        self._bipartite()
        def color(graph):
            delta = graph.max_degree()
            if delta == 0:
                return {}
            if delta == 1:
                return {e.id:1 for e in graph.edges()}
            solver = Coloring(graph)
            if delta % 2:
                matching = set(solver.md_matching())
                residual = graph._select(graph.vertices(),(e.id for e in graph.edges() if e.id not in matching))
                result = color(residual)
                result.update({eid:delta for eid in matching})
                return result
            first,second = [],[]
            for trail in solver.euler_partition():
                first.extend(trail.edge_ids[::2])
                second.extend(trail.edge_ids[1::2])
            a = color(graph._select(graph.vertices(),first))
            b = color(graph._select(graph.vertices(),second))
            a.update({eid:c + delta//2 for eid,c in b.items()})
            return a
        colors = color(self.graph)
        return ColoringResult(colors,max(colors.values(),default=0))

    def misra_gries(self) -> ColoringResult:
        """Algorithm 9.4: maximal fans, alternating two-color path inversion and fan rotation."""
        if not self.graph.is_simple():
            raise ValueError('Misra-Gries requires a simple graph')
        adj = {v:{} for v in self.graph.vertices()}
        colors = {e.id:0 for e in self.graph.edges()}
        for e in self.graph.edges():
            adj[e.u][e.v] = adj[e.v][e.u] = e.id
        palette = range(1,self.graph.max_degree()+2)
        def used(v):
            return {colors[eid] for eid in adj[v].values()} - {0}
        for edge in self.graph.edges():
            u,v0 = edge.u,edge.v
            fan = [v0]
            in_fan = {v0}
            while True:
                forbidden = used(fan[-1])
                candidate = next((v for v,eid in adj[u].items() if v not in in_fan
                                  and colors[eid] != 0 and colors[eid] not in forbidden),None)
                if candidate is None:
                    break
                fan.append(candidate)
                in_fan.add(candidate)
            last_color = next(c for c in palette if c not in used(fan[-1]))
            center_color = next(c for c in palette if c not in used(u))
            k = next((i for i,v in enumerate(fan[:-1]) if colors[adj[u][v]] == last_color),None)
            w = len(fan)-1
            if k is not None:
                current,wanted = u,last_color
                path_vertices,path_edges = {u},[]
                while True:
                    entry = next(((v,eid) for v,eid in adj[current].items() if colors[eid] == wanted),None)
                    if entry is None:
                        break
                    current,eid = entry
                    path_vertices.add(current)
                    path_edges.append(eid)
                    wanted = center_color if wanted == last_color else last_color
                for eid in path_edges:
                    colors[eid] = center_color if colors[eid] == last_color else last_color
                if fan[k-1] not in path_vertices:
                    w = k-1
            for i in range(1,w+1):
                colors[adj[u][fan[i-1]]] = colors[adj[u][fan[i]]]
            colors[adj[u][fan[w]]] = last_color
        return ColoringResult(colors,max(colors.values(),default=0))

    def greedy_vertex(self) -> ColoringResult:
        """Algorithm 9.5: descending-degree order and smallest available positive color."""
        if any(e.u == e.v for e in self.graph.edges()):
            raise ValueError('a self-loop precludes proper vertex coloring')
        vertices = sorted(self.graph.vertices(),key=lambda v:-self.graph.degree(v))
        colors = {}
        for v in vertices:
            forbidden = {colors[u] for u in self.graph.neighbors(v) if u in colors}
            color = 1
            while color in forbidden:
                color += 1
            colors[v] = color
        return ColoringResult(colors,max(colors.values(),default=0))
