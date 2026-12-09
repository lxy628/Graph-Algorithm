"""Chapter 2 DFS (2.1) and BFS (2.3), with explicit stacks/queues."""
from __future__ import annotations

from collections import deque
from math import inf

from ..graph import Graph
from .results import Path, ShortestPathResult, TraversalResult


class Traversal:
    """Traverse a live graph without modifying it; each call takes fresh data.

    source=None traverses a full forest in vertex insertion order. A specified
    source visits only reachable vertices. Directed graphs follow outgoing edges.
    Neighbor choices follow edge insertion order; weights are always ignored.
    """

    def __init__(self, graph: Graph) -> None:
        self.graph = graph

    def _walk(self, source: int | None, *, breadth_first: bool) -> TraversalResult:
        if source is not None and not self.graph.has_vertex(source):
            raise KeyError(f'unknown vertex: {source!r}')
        adj = self.graph.adjacency_list()
        parent = dict.fromkeys(adj)
        parent_edge = dict.fromkeys(adj)
        depth = dict.fromkeys(adj, inf)
        order, roots = [], []
        candidates = adj if source is None else (source,)
        for root in candidates:
            if depth[root] != inf:
                continue
            roots.append(root)
            depth[root] = 0
            order.append(root)
            if breadth_first:
                queue = deque([root])
                while queue:
                    u = queue.popleft()
                    for v, eid, _ in adj[u]:
                        if depth[v] == inf:
                            parent[v], parent_edge[v] = u, eid
                            depth[v] = depth[u] + 1
                            order.append(v)
                            queue.append(v)
            else:
                # Iterator frames reproduce recursive DFS, without recursion limits.
                stack = [(root, iter(adj[root]))]
                while stack:
                    u, edges = stack[-1]
                    entry = next(edges, None)
                    if entry is None:
                        stack.pop()
                        continue
                    v, eid, _ = entry
                    if depth[v] == inf:
                        parent[v], parent_edge[v] = u, eid
                        depth[v] = depth[u] + 1
                        order.append(v)
                        stack.append((v, iter(adj[v])))
        tree_edges = [parent_edge[v] for v in order if parent_edge[v] is not None]
        tree = self.graph._select(order, tree_edges)
        return TraversalResult(tuple(order), tuple(roots), parent, parent_edge, depth, tree)

    def dfs(self, source: int | None = None) -> TraversalResult:
        """Depth-first preorder, parents, depths and DFS tree/forest; O(n+m)."""
        return self._walk(source, breadth_first=False)

    def bfs(self, source: int | None = None) -> TraversalResult:
        """Breadth-first discovery order and BFS tree/forest; O(n+m)."""
        return self._walk(source, breadth_first=True)

    def shortest_paths(self, source: int) -> ShortestPathResult:
        """BFS minimum hop counts and exact parent edges from source; O(n+m)."""
        if not self.graph.has_vertex(source):
            raise KeyError(f'unknown vertex: {source!r}')
        result = self.bfs(source)
        return ShortestPathResult(source, result.depth, result.parent, result.parent_edge)

    def shortest_path(self, source: int, target: int) -> Path | None:
        """Minimum hop path; None if unreachable; unknown endpoints raise KeyError."""
        if not self.graph.has_vertex(target):
            raise KeyError(f'unknown vertex: {target!r}')
        return self.shortest_paths(source).path_to(target)
