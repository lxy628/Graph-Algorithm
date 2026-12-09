"""Custom chapter 2 API case, runnable via bash run.sh examples/chapter02_case.py."""
from math import inf

from graphlib_course import Connectivity, GraphMetrics, Traversal, UndirectedGraph

g = UndirectedGraph(6)
for u, v in [(1, 2), (2, 3), (1, 4), (2, 4), (3, 4), (2, 5), (5, 6)]:
    g.add_edge(u, v)

t = Traversal(g)
assert t.dfs(1).order == (1, 2, 3, 4, 5, 6)
shortest = t.shortest_paths(1)
assert shortest.distances[6] == 3
assert shortest.path_to(6).vertices == (1, 2, 5, 6)
assert shortest.path_to(6).edge_ids == (1, 6, 7)
assert t.bfs(1).tree.size == 5
assert Connectivity(g).articulation_points() == (2, 5)
assert Connectivity(g).bridges() == (6, 7)
metrics = GraphMetrics(g)
assert metrics.eccentricities() == {1: 3, 2: 2, 3: 3, 4: 3, 5: 2, 6: 3}
assert metrics.center() == (2, 5)

g.add_vertex(10)
assert t.shortest_path(1, 10) is None
assert t.shortest_paths(1).distances[10] == inf
assert Connectivity(g).connected_components()[-1] == (10,)
assert metrics.center() == ()
print('Chapter 2 custom API case passed.')
