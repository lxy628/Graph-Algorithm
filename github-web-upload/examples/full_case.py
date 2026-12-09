"""Cross-chapter acceptance example: all remaining required algorithm groups, no extra packages."""
from graphlib_course import (
    BlockDecomposition, Coloring, Covering, DirectedAlgorithms, DirectedGraph, FlowNetwork,
    GraphConnectivity, Matching, MaxFlow, MST, Planarity, PlanarColoring, Postman,
    ShortestPaths, StrongOrientation, UndirectedGraph, WeightedMatching,
)

g = UndirectedGraph(4)
for u,v,w in ((1,2,1),(2,3,1),(3,4,1),(4,1,1),(1,3,2)):
    g.add_edge(u,v,w)
assert len(BlockDecomposition(g).blocks()) == 1
assert BlockDecomposition(g).block_cut_graph().graph.order == 1
connectivity = GraphConnectivity(g)
assert connectivity.vertex_connectivity() == connectivity.edge_connectivity() == 2
assert connectivity.vertex_disjoint_paths(1,3).value == 3
assert connectivity.edge_disjoint_paths(1,3).value == 3
assert Matching(g).blossom().cardinality == 2
assert Matching(g).perfect_matching().is_perfect
assert MST(g).prim().weight == MST(g).kruskal().weight == 3
assert ShortestPaths(g).dijkstra(1).distances[3] == 2
assert WeightedMatching(g).minimum_weight_perfect_matching().weight == 2
assert Postman(g).edmonds_johnson().weight == 8

bipartite = UndirectedGraph(4)
for u,v in ((1,2),(2,3),(3,4),(4,1)):
    bipartite.add_edge(u,v)
for method in (Matching(bipartite).hungarian, Matching(bipartite).hopcroft_karp,
               Matching(bipartite).flow_matching):
    assert method().cardinality == 2
assert len(Coloring(bipartite).md_matching()) == 2
assert sum(t.length for t in Coloring(bipartite).euler_partition()) == 4
assert Coloring(bipartite).dcec().color_count == 2
assert Coloring(g).misra_gries().color_count <= g.max_degree()+1
vertex_colors = Coloring(g).greedy_vertex()
assert all(vertex_colors.colors[e.u] != vertex_colors.colors[e.v] for e in g.edges())

cover = Covering(g)
assert cover.maximum_edge_independent_set().cardinality == 2
assert len(cover.minimum_edge_cover()) == 2
for ids in (cover.maximal_edge_independent_set(), cover.edge_dominating_set_approx()):
    assert ids
independent = set(cover.independent_set_approx())
assert all(not {e.u,e.v} <= independent for e in g.edges())
covered = set(cover.vertex_cover_approx())
assert all({e.u,e.v} & covered for e in g.edges())
assert cover.dominating_set_approx() and cover.clique_approx()

network = FlowNetwork(3)
for u,v,c in ((1,2,3),(2,3,2),(1,3,1)):
    network.add_edge(u,v,c)
solver = MaxFlow(network)
assert solver.ford_fulkerson(1,3).value == solver.edmonds_karp(1,3).value == 3
assert solver.min_cut(1,3).cut_capacity == 3
assert solver.multi_source_sink([1,2],[3]).value == 3
oriented = StrongOrientation(bipartite).orient()
assert DirectedAlgorithms(oriented).is_strongly_connected()
assert DirectedAlgorithms(oriented).is_weakly_connected()
assert len(DirectedAlgorithms(oriented).strong_components().components) == 1
assert DirectedAlgorithms(oriented).condensation().graph.order == 1
assert len(DirectedAlgorithms(oriented).dfs(1).order) == 4
assert len(DirectedAlgorithms(oriented).bfs(1).order) == 4
assert DirectedAlgorithms(oriented).shortest_paths(1).distances[1] == 0

directed = DirectedGraph(3)
for u,v,w in ((1,2,-1),(2,3,2),(1,3,5)):
    directed.add_edge(u,v,w)
assert ShortestPaths(directed).bellman_ford(1).distances[3] == 1
assert DirectedAlgorithms(directed).floyd_warshall().distances[1][3] == 1

embedding = Planarity(g).dmp().embedding
assert embedding is not None
assert embedding.dual_graph().size == g.size
assert PlanarColoring(g).five_color().color_count <= 5
face_colors = embedding.face_coloring()
assert all(a == b or face_colors.colors[a] != face_colors.colors[b]
           for a,b in embedding.edge_faces.values())
print('All remaining chapters: custom API acceptance case passed.')
