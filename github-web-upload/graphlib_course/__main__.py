"""Noninteractive demonstration; custom cases use the Python API."""
import argparse

from . import (Connectivity, DirectedGraph, Eulerian, GraphMetrics, GraphOperations,
               GraphRecognition, Hamiltonian, Traversal, UndirectedGraph)


def main() -> None:
    """Run the demonstration or enumerate implemented feature groups."""
    parser = argparse.ArgumentParser(description='图论与算法课程库：十章算法库；默认展示基础示例；自定义图请使用 Python API。')
    parser.add_argument('--list', action='store_true', help='列出当前已实现的功能')
    args = parser.parse_args()
    if args.list:
        print('chapter01: graph, degree, adjacency_list, adjacency_matrix, incidence_matrix,')
        print('vertex_induced_subgraph, edge_induced_subgraph, spanning_subgraph,')
        print('complement, union, intersection, disjoint_union, join')
        print('chapter02: dfs, bfs, shortest_paths, shortest_path, connected_components,')
        print('is_connected, are_connected, articulation_points, bridges, cut_structure,')
        print('distance_matrix, eccentricity, eccentricities, radius, diameter, center')
        print('chapter03: is_tree, is_forest, bipartite_dfs, bipartite_bfs, is_bipartite,')
        print('Eulerian.status/has_trail/has_circuit/fleury/hierholzer, Hamiltonian.path/cycle')
        print('chapter04: BlockDecomposition.blocks/decompose/block_cut_graph,')
        print('GraphConnectivity.vertex_connectivity/edge_connectivity/vertex_disjoint_paths/edge_disjoint_paths')
        print('chapter05: Matching.hungarian/hopcroft_karp/blossom/perfect_matching')
        print('chapter06: ShortestPaths.dijkstra/bellman_ford, MST.prim/kruskal,')
        print('WeightedMatching.minimum_weight_perfect_matching, Postman.edmonds_johnson')
        print('chapter07: DirectedAlgorithms.strong_components/condensation/weak_components,')
        print('is_strongly_connected/is_weakly_connected/floyd_warshall, StrongOrientation.orient,')
        print('MaxFlow.ford_fulkerson/edmonds_karp/min_cut/multi_source_sink, Matching.flow_matching')
        print('chapter08: Covering.maximum_edge_independent_set/minimum_edge_cover,')
        print('maximal_edge_independent_set/edge_dominating_set_approx/independent_set_approx,')
        print('vertex_cover_approx/dominating_set_approx/clique_approx')
        print('chapter09: Coloring.dcec/md_matching/euler_partition/misra_gries/greedy_vertex')
        print('chapter10: Planarity.dmp/is_planar/planar_embedding, PlanarEmbedding.dual_graph/face_coloring,')
        print('PlanarColoring.five_color')
        return
    g = UndirectedGraph(4)
    first = g.add_edge(1, 2, 3)
    g.add_edge(1, 2, 0)
    g.add_edge(2, 3, -2)
    print('vertices:', g.vertices())
    print('edges:', g.edges())
    print('degree sequence:', g.degree_sequence())
    print('adjacency counts:', g.adjacency_matrix())
    print('minimum weights:', g.adjacency_matrix(mode='weight'))
    print('spanning subgraph:', GraphOperations(g).spanning_subgraph([first]).edges())
    d = DirectedGraph(2)
    d.add_edge(1, 2)
    print('directed neighbors:', d.neighbors(1), d.neighbors(2))
    print('DFS forest:', Traversal(g).dfs().order)
    print('BFS distances:', Traversal(g).shortest_paths(1).distances)
    print('hop shortest path:', Traversal(g).shortest_path(1, 3))
    print('components:', Connectivity(g).connected_components())
    print('cut vertices / bridge IDs:', Connectivity(g).articulation_points(), Connectivity(g).bridges())
    print('hop distance matrix:', GraphMetrics(g).distance_matrix())
    print('tree / forest:', GraphRecognition(g).is_tree(), GraphRecognition(g).is_forest())
    print('bipartition:', GraphRecognition(g).bipartite_dfs().parts)
    print('Euler trail:', Eulerian(g).hierholzer())
    print('Hamiltonian path:', Hamiltonian(g).path())


if __name__ == '__main__':
    main()
