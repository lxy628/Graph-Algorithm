import itertools
import random
import unittest

from graphlib_course import DirectedGraph, GraphRecognition, UndirectedGraph
from tests.oracles import components


def brute_bipartite(g):
    vertices = g.vertices()
    for bits in itertools.product((0, 1), repeat=len(vertices)):
        colors = dict(zip(vertices, bits))
        if all(colors[e.u] != colors[e.v] for e in g.edges()):
            return True
    return False


class RecognitionTests(unittest.TestCase):
    def assert_certificate(self, g, result):
        if result.is_bipartite:
            self.assertIsNone(result.odd_cycle)
            left, right = result.parts
            self.assertEqual(set(left) | set(right), set(g.vertices()))
            self.assertFalse(set(left) & set(right))
            self.assertEqual(set(result.colors), set(g.vertices()))
            for e in g.edges():
                self.assertNotEqual(result.colors[e.u], result.colors[e.v])
        else:
            self.assertIsNone(result.parts)
            cycle = result.odd_cycle
            self.assertIsNotNone(cycle)
            self.assertEqual(cycle.vertices[0], cycle.vertices[-1])
            self.assertEqual(cycle.length % 2, 1)
            self.assertEqual(len(cycle.vertices), cycle.length + 1)
            self.assertEqual(len(set(cycle.vertices[:-1])), cycle.length)
            self.assertEqual(len(set(cycle.edge_ids)), cycle.length)
            for u, v, eid in zip(cycle.vertices, cycle.vertices[1:], cycle.edge_ids):
                e = g.edge(eid)
                self.assertEqual({u, v}, {e.u, e.v})

    def test_empty_and_singleton(self):
        g = UndirectedGraph()
        r = GraphRecognition(g)
        self.assertFalse(r.is_tree())
        self.assertTrue(r.is_forest())
        self.assertTrue(r.is_bipartite())
        self.assertEqual(r.bipartite_dfs().parts, ((), ()))
        g.add_vertex()
        self.assertTrue(r.is_tree())
        self.assertEqual(r.bipartite_bfs().parts, ((1,), ()))

    def test_tree_forest_and_cycle(self):
        g = UndirectedGraph(4)
        g.add_edge(1, 2)
        g.add_edge(2, 3)
        r = GraphRecognition(g)
        self.assertTrue(r.is_forest())
        self.assertFalse(r.is_tree())
        g.add_edge(3, 4)
        self.assertTrue(r.is_tree())
        g.add_edge(4, 1)
        self.assertFalse(r.is_forest())
        self.assertTrue(r.is_bipartite())
        g.add_edge(1, 3)
        self.assertFalse(r.is_bipartite())

    def test_loops_and_parallel_edges(self):
        g = UndirectedGraph(2)
        g.add_edge(1, 2, -3)
        g.add_edge(2, 1, 0)
        r = GraphRecognition(g)
        self.assertFalse(r.is_tree())
        self.assertFalse(r.is_forest())
        self.assertTrue(r.is_bipartite())
        loop = g.add_edge(2, 2)
        for result in (r.bipartite_dfs(), r.bipartite_bfs()):
            self.assert_certificate(g, result)
            self.assertEqual(result.odd_cycle.edge_ids, (loop,))

    def test_all_components_including_later_odd_cycle(self):
        g = UndirectedGraph(7)
        for u, v in [(1, 2), (4, 5), (5, 6), (6, 4)]:
            g.add_edge(u, v)
        r = GraphRecognition(g)
        for result in (r.bipartite_dfs(), r.bipartite_bfs()):
            self.assertFalse(result.is_bipartite)
            self.assert_certificate(g, result)

    def test_sparse_labels_insertion_order_and_snapshots(self):
        g = UndirectedGraph()
        for v in (20, 3, 9, 40):
            g.add_vertex(v)
        g.add_edge(20, 9)
        r = GraphRecognition(g)
        first = r.bipartite_dfs()
        self.assertEqual(first.parts, ((20, 3, 40), (9,)))
        first.colors.clear()
        self.assertEqual(len(r.bipartite_bfs().colors), 4)
        before = g.edges()
        r.is_tree()
        r.is_forest()
        self.assertEqual(g.edges(), before)
        g.add_edge(9, 9)
        self.assertFalse(r.is_bipartite())

    def test_directed_rejected(self):
        with self.assertRaises(ValueError):
            GraphRecognition(DirectedGraph())

    def test_long_chain_iterative_dfsbpt(self):
        g = UndirectedGraph(3000)
        for v in range(1, 3000):
            g.add_edge(v, v + 1)
        r = GraphRecognition(g)
        self.assertTrue(r.is_tree())
        for result in (r.bipartite_dfs(), r.bipartite_bfs()):
            self.assertTrue(result.is_bipartite)
            self.assert_certificate(g, result)
        g.add_edge(1, 2999)
        self.assert_certificate(g, r.bipartite_dfs())
        self.assertFalse(r.bipartite_bfs().is_bipartite)

    def test_all_five_vertex_simple_graphs(self):
        pairs = tuple(itertools.combinations(range(1, 6), 2))
        for mask in range(1 << len(pairs)):
            g = UndirectedGraph(5)
            for i, (u, v) in enumerate(pairs):
                if mask & (1 << i):
                    g.add_edge(u, v)
            edges = [(e.id, e.u, e.v) for e in g.edges()]
            partition = components(g.vertices(), edges)
            # An undirected forest has every edge as a bridge; independently delete edges.
            forest = all(len(components(g.vertices(), [e for e in edges if e[0] != eid]))
                         > len(partition) for eid, _, _ in edges)
            r = GraphRecognition(g)
            with self.subTest(mask=mask):
                self.assertEqual(r.is_forest(), forest)
                self.assertEqual(r.is_tree(), forest and len(partition) == 1)
                expected = brute_bipartite(g)
                for result in (r.bipartite_dfs(), r.bipartite_bfs()):
                    self.assertEqual(result.is_bipartite, expected)
                    self.assert_certificate(g, result)

    def test_seeded_multigraphs_against_color_enumeration(self):
        rng = random.Random(20261213)
        for case in range(150):
            g = UndirectedGraph(rng.randint(1, 7))
            for _ in range(rng.randrange(18)):
                g.add_edge(rng.randint(1, g.order), rng.randint(1, g.order), rng.randint(-5, 5))
            expected = brute_bipartite(g)
            before = (g.vertices(), g.edges(), g.adjacency_list())
            for result in (GraphRecognition(g).bipartite_dfs(), GraphRecognition(g).bipartite_bfs()):
                with self.subTest(case=case):
                    self.assertEqual(result.is_bipartite, expected)
                    self.assert_certificate(g, result)
            self.assertEqual((g.vertices(), g.edges(), g.adjacency_list()), before)
