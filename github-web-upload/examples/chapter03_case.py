"""Chapter 3: textbook Euler trail plus bipartite and Hamiltonian certificates."""
from graphlib_course import Eulerian, GraphRecognition, Hamiltonian, UndirectedGraph

# Textbook P40/P42, edges e1..e8 in the book's order.
g = UndirectedGraph(6)
for u, v in ((1, 2), (2, 3), (3, 4), (4, 2), (2, 5), (5, 6), (6, 1), (1, 5)):
    g.add_edge(u, v)

euler = Eulerian(g)
assert euler.has_trail() and not euler.has_circuit()
for trail in (euler.fleury(), euler.hierholzer()):
    assert trail.vertices == (1, 2, 3, 4, 2, 5, 6, 1, 5)
    assert trail.edge_ids == tuple(range(1, 9))
assert euler.hierholzer(circuit=True) is None
odd = GraphRecognition(g).bipartite_dfs().odd_cycle
assert odd is not None and odd.length % 2 == 1
assert odd.vertices[0] == odd.vertices[-1]

square = UndirectedGraph(4)
for u, v in ((1, 2), (2, 3), (3, 4), (4, 1)):
    square.add_edge(u, v, 0)
recognition = GraphRecognition(square)
assert recognition.bipartite_dfs().parts == ((1, 3), (2, 4))
assert recognition.bipartite_bfs().parts == ((1, 3), (2, 4))
assert not recognition.is_forest()
cycle = Hamiltonian(square).cycle()
assert cycle.vertices == (1, 2, 3, 4, 1)
assert cycle.edge_ids == (1, 2, 3, 4)
square.remove_edge(4)
assert recognition.is_tree()
assert recognition.is_forest()
assert Hamiltonian(square).cycle() is None
assert Hamiltonian(square).path().vertices == (1, 2, 3, 4)
print('Chapter 3 custom API case passed.')
