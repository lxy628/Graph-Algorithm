import random
import unittest
from math import inf

from graphlib_course import DirectedGraph, Graph, Path, Traversal, UndirectedGraph
from tests.oracles import hop_matrix


class TraversalTests(unittest.TestCase):
    def setUp(self):
        self.g = UndirectedGraph(6)
        for u, v in [(1, 2), (1, 3), (2, 4), (4, 3), (3, 5)]:
            self.g.add_edge(u, v)

    def assert_valid_result(self, g, result):
        self.assertEqual(len(set(result.order)), len(result.order))
        self.assertEqual(set(result.tree.vertices()), set(result.order))
        self.assertEqual(result.tree.size, len(result.order) - len(result.roots))
        self.assertEqual(result.tree.directed, g.directed)
        self.assertEqual(set(result.parent), set(g.vertices()))
        self.assertEqual(set(result.parent_edge), set(g.vertices()))
        self.assertEqual(set(result.depth), set(g.vertices()))
        for v in g.vertices():
            path = result.path_to(v)
            if v not in result.order:
                self.assertIsNone(path)
                self.assertEqual(result.depth[v], inf)
                continue
            self.assertIn(path.vertices[0], result.roots)
            self.assertEqual(path.vertices[-1], v)
            self.assertEqual(path.length, result.depth[v])
            for u, w, eid in zip(path.vertices, path.vertices[1:], path.edge_ids):
                e = g.edge(eid)
                if g.directed:
                    self.assertEqual((e.u, e.v), (u, w))
                else:
                    self.assertEqual({e.u, e.v}, {u, w})
                self.assertEqual(result.tree.edge(eid), e)

    def test_dfs_preorder_and_tree(self):
        result = Traversal(self.g).dfs(1)
        self.assertEqual(result.order, (1, 2, 4, 3, 5))
        self.assertEqual(result.parent, {1: None, 2: 1, 3: 4, 4: 2, 5: 3, 6: None})
        self.assertEqual(result.depth[5], 4)
        self.assertEqual(result.path_to(5), Path((1, 2, 4, 3, 5), (1, 3, 4, 5)))
        self.assert_valid_result(self.g, result)

    def test_bfs_order_and_tree(self):
        result = Traversal(self.g).bfs(1)
        self.assertEqual(result.order, (1, 2, 3, 4, 5))
        self.assertEqual(result.parent[3], 1)
        self.assertEqual(result.parent[4], 2)
        self.assertEqual(result.depth, {1: 0, 2: 1, 3: 1, 4: 2, 5: 2, 6: inf})
        self.assert_valid_result(self.g, result)

    def test_forest_and_nonfirst_source(self):
        for method in ('dfs', 'bfs'):
            result = getattr(Traversal(self.g), method)()
            self.assertEqual(result.roots, (1, 6))
            self.assertEqual(result.depth[6], 0)
            self.assertEqual(result.path_to(6), Path((6,), ()))
            self.assert_valid_result(self.g, result)
            single = getattr(Traversal(self.g), method)(6)
            self.assertEqual(single.order, (6,))
            self.assertIsNone(single.path_to(1))

    def test_shortest_path_and_unreachable(self):
        traversal = Traversal(self.g)
        result = traversal.shortest_paths(1)
        self.assertEqual(result.source, 1)
        self.assertEqual(result.path_to(5), Path((1, 3, 5), (2, 5)))
        self.assertEqual(result.distances[6], inf)
        self.assertIsNone(result.path_to(6))
        self.assertIsNone(traversal.shortest_path(1, 6))
        self.assertEqual(traversal.shortest_path(1, 1), Path((1,), ()))

    def test_weights_parallel_edges_and_loops(self):
        g = UndirectedGraph(3)
        g.add_edge(1, 1, -100)
        first = g.add_edge(2, 1, 100)
        g.add_edge(1, 2, -100)
        direct = g.add_edge(1, 3, 99)
        g.add_edge(2, 3, -200)
        t = Traversal(g)
        self.assertEqual(t.shortest_path(1, 2).edge_ids, (first,))
        self.assertEqual(t.shortest_path(1, 3).edge_ids, (direct,))
        for result in (t.dfs(1), t.bfs(1)):
            self.assert_valid_result(g, result)
            self.assertNotIn(1, [e.id for e in result.tree.edges()])

    def test_directed_outgoing_reachability_and_forest(self):
        g = DirectedGraph(4)
        a, b = g.add_edge(2, 1), g.add_edge(3, 2)
        for method in ('dfs', 'bfs'):
            t = Traversal(g)
            self.assertEqual(getattr(t, method)(1).order, (1,))
            self.assertEqual(getattr(t, method)().roots, (1, 2, 3, 4))
            self.assert_valid_result(g, getattr(t, method)(3))
        self.assertEqual(Traversal(g).shortest_path(3, 1), Path((3, 2, 1), (b, a)))
        self.assertIsNone(Traversal(g).shortest_path(1, 3))

    def test_empty_graph_and_sparse_labels(self):
        for method in ('dfs', 'bfs'):
            result = getattr(Traversal(Graph()), method)()
            self.assertEqual((result.order, result.roots, result.depth), ((), (), {}))
            self.assertEqual(result.tree.order, 0)
        g = Graph()
        for v in (9, 2, 30):
            g.add_vertex(v)
        g.add_edge(9, 30)
        self.assertEqual(Traversal(g).bfs().order, (9, 30, 2))
        self.assertEqual(Traversal(g).bfs().roots, (9, 2))

    def test_invalid_vertices(self):
        t = Traversal(self.g)
        for invalid in (0, 99, True, '1'):
            for method in (t.dfs, t.bfs, t.shortest_paths):
                with self.subTest(invalid=invalid, method=method), self.assertRaises(KeyError):
                    method(invalid)
            for result in (t.bfs(1), t.shortest_paths(1)):
                with self.assertRaises(KeyError):
                    result.path_to(invalid)
            with self.assertRaises(KeyError):
                t.shortest_path(1, invalid)
        with self.assertRaises(KeyError):
            t.shortest_paths(None)

    def test_results_and_repeated_calls_are_independent(self):
        t = Traversal(self.g)
        before = (self.g.vertices(), self.g.edges(), self.g.adjacency_list())
        first, second = t.dfs(), t.bfs()
        t.shortest_paths(1)
        self.assertEqual(before, (self.g.vertices(), self.g.edges(), self.g.adjacency_list()))
        first.parent[2] = None
        first.tree.remove_vertex(1)
        self.assertEqual(second.parent[2], 1)
        self.assertEqual(self.g.order, 6)
        old = t.shortest_paths(1)
        self.g.add_edge(1, 6)
        self.assertEqual(old.distances[6], inf)
        self.assertEqual(t.shortest_paths(1).distances[6], 1)

    def test_long_chain_without_recursion(self):
        g = UndirectedGraph(3000)
        for v in range(1, 3000):
            g.add_edge(v, v + 1)
        for method in ('dfs', 'bfs'):
            result = getattr(Traversal(g), method)(1)
            self.assertEqual(len(result.order), 3000)
            self.assertEqual(result.depth[3000], 2999)
            self.assertEqual(result.path_to(3000).length, 2999)

    def test_seeded_against_recursive_dfs_and_floyd(self):
        rng = random.Random(20261210)
        for directed in (False, True):
            for _ in range(100):
                n = rng.randint(1, 8)
                g = Graph(n, directed=directed)
                for _ in range(rng.randrange(25)):
                    g.add_edge(rng.randint(1, n), rng.randint(1, n), rng.randint(-5, 5))
                expected = hop_matrix(g.vertices(), [(e.id, e.u, e.v) for e in g.edges()], directed)
                adj = g.adjacency_list()
                for source in g.vertices():
                    order, parent, seen = [], {}, set()

                    def dfs(u):
                        seen.add(u)
                        order.append(u)
                        for v, eid, _ in adj[u]:
                            if v not in seen:
                                parent[v] = (u, eid)
                                dfs(v)

                    dfs(source)
                    t = Traversal(g)
                    result = t.dfs(source)
                    self.assertEqual(result.order, tuple(order))
                    for v, (p, eid) in parent.items():
                        self.assertEqual((result.parent[v], result.parent_edge[v]), (p, eid))
                    self.assert_valid_result(g, result)
                    bfs = t.bfs(source)
                    self.assert_valid_result(g, bfs)
                    self.assertEqual([bfs.depth[v] for v in g.vertices()], expected[source - 1])

    def test_textbook_dfscv_example_dfs(self):
        # P20-21 (PDF P39-40), figures 2.7-2.8.
        g = UndirectedGraph(6)
        for u, v in [(1, 2), (2, 3), (1, 4), (2, 4), (3, 4), (2, 5), (5, 6)]:
            g.add_edge(u, v)
        result = Traversal(g).dfs(1)
        self.assertEqual(result.order, (1, 2, 3, 4, 5, 6))
        self.assertEqual(result.parent, {1: None, 2: 1, 3: 2, 4: 3, 5: 2, 6: 5})
