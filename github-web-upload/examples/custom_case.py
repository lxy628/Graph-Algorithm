"""Agent example: build a new graph through the public API and assert properties."""
from graphlib_course import DirectedGraph, GraphOperations, UndirectedGraph

g = UndirectedGraph(4)
a = g.add_edge(1, 2, 3)
b = g.add_edge(2, 1, 0)
g.add_edge(2, 3, -1)
assert g.degree(2) == 3
assert [e.id for e in g.edges_between(1, 2)] == [a, b]
assert g.adjacency_matrix(mode='weight')[1][0][1] == 0
sub = GraphOperations(g).vertex_induced_subgraph([1, 2, 4])
assert sub.order == 3 and sub.size == 2
sub.remove_edge(a)
assert g.size == 3  # Independent result.
d = DirectedGraph(2)
d.add_edge(1, 2)
assert d.out_degree(1) == 1 and d.in_degree(1) == 0
print('Custom API case passed.')
