import itertools
import random
import unittest

from graphlib_course import Connectivity, DirectedGraph, UndirectedGraph
from tests.oracles import components


class ConnectivityTests(unittest.TestCase):
    def assert_deletion_oracle(self, g):
        vertices = g.vertices()
        edges = [(e.id, e.u, e.v) for e in g.edges()]
        partition = components(vertices, edges)
        before = (g.vertices(), g.edges(), g.adjacency_list())
        conn = Connectivity(g)
        result = conn.cut_structure()
        expected_cuts = tuple(v for v in vertices if len(components(
            [u for u in vertices if u != v],
            [(eid, u, w) for eid, u, w in edges if u != v and w != v])) > len(partition))
        expected_bridges = tuple(eid for eid, _, _ in edges if len(components(
            vertices, [(i, u, v) for i, u, v in edges if i != eid])) > len(partition))
        self.assertEqual(result.articulation_points, expected_cuts)
        self.assertEqual(result.bridges, expected_bridges)
        actual = conn.connected_components()
        self.assertEqual({frozenset(part) for part in actual}, partition)
        self.assertEqual(conn.is_connected(), len(partition) == 1)
        self.assertEqual(set(result.discovery.values()), set(range(1, g.order + 1)))
        for v in vertices:
            self.assertLessEqual(result.low[v], result.discovery[v])
            self.assertGreaterEqual(result.low[v], 1)
        self.assertEqual(before, (g.vertices(), g.edges(), g.adjacency_list()))

    def test_empty_and_singleton(self):
        empty = Connectivity(UndirectedGraph())
        self.assertFalse(empty.is_connected())
        self.assertEqual(empty.connected_components(), ())
        self.assertEqual(empty.articulation_points(), ())
        self.assertEqual(empty.bridges(), ())
        one = Connectivity(UndirectedGraph(1))
        self.assertTrue(one.is_connected())
        self.assertTrue(one.are_connected(1, 1))
        self.assertEqual(one.connected_components(), ((1,),))
        self.assertEqual(one.articulation_points(), ())

    def test_components_and_pair_connectivity(self):
        g = UndirectedGraph(6)
        g.add_edge(1, 3)
        g.add_edge(3, 2)
        g.add_edge(4, 5)
        conn = Connectivity(g)
        self.assertEqual(conn.connected_components(), ((1, 3, 2), (4, 5), (6,)))
        self.assertTrue(conn.are_connected(1, 2))
        self.assertFalse(conn.are_connected(1, 6))
        self.assertTrue(conn.are_connected(6, 6))
        for u, v in [(1, 7), (7, 1), (True, 1), (1, True)]:
            with self.assertRaises(KeyError):
                conn.are_connected(u, v)

    def test_root_children_special_case(self):
        g = UndirectedGraph(3)
        g.add_edge(2, 1)
        g.add_edge(2, 3)
        self.assertEqual(Connectivity(g).articulation_points(), (2,))
        star = UndirectedGraph(4)
        for v in (2, 3, 4):
            star.add_edge(1, v)
        self.assertEqual(Connectivity(star).articulation_points(), (1,))
        star.add_edge(2, 3)
        star.add_edge(3, 4)
        self.assertEqual(Connectivity(star).articulation_points(), ())

    def test_parallel_edges_not_bridges_and_self_loop(self):
        g = UndirectedGraph(4)
        g.add_edge(1, 2)
        g.add_edge(2, 1, -1)
        bridge = g.add_edge(2, 3, 0)
        g.add_edge(2, 2)
        g.add_edge(4, 4)
        self.assertEqual(Connectivity(g).bridges(), (bridge,))
        self.assertEqual(Connectivity(g).articulation_points(), (2,))
        self.assert_deletion_oracle(g)

    def test_disconnected_cut_vertices(self):
        g = UndirectedGraph(8)
        for u, v in [(1, 2), (2, 3), (4, 5), (5, 6), (6, 4), (6, 7)]:
            g.add_edge(u, v)
        self.assertEqual(Connectivity(g).articulation_points(), (2, 6))
        self.assert_deletion_oracle(g)

    def test_sparse_labels_and_snapshot(self):
        g = UndirectedGraph()
        for v in (20, 4, 9):
            g.add_vertex(v)
        for u, v in ((20, 4), (4, 9)):
            g.add_edge(u, v)
        conn = Connectivity(g)
        first = conn.cut_structure()
        self.assertEqual(first.articulation_points, (4,))
        g.add_edge(20, 9)
        self.assertEqual(conn.bridges(), ())
        self.assertEqual(first.bridges, (1, 2))
        self.assert_deletion_oracle(g)

    def test_directed_rejected(self):
        with self.assertRaises(ValueError):
            Connectivity(DirectedGraph(2))

    def test_textbook_dfscv_certificate(self):
        # Textbook P20-21, figures 2.7-2.8 and the d/parent/low table.
        g = UndirectedGraph(6)
        for u, v in [(1, 2), (2, 3), (1, 4), (2, 4), (3, 4), (2, 5), (5, 6)]:
            g.add_edge(u, v)
        result = Connectivity(g).cut_structure()
        self.assertEqual(result.articulation_points, (2, 5))
        self.assertEqual(result.bridges, (6, 7))
        self.assertEqual(result.discovery, {1: 1, 2: 2, 3: 3, 4: 4, 5: 5, 6: 6})
        self.assertEqual(result.low, {1: 1, 2: 1, 3: 1, 4: 1, 5: 5, 6: 6})
        self.assertEqual(result.parent, {1: None, 2: 1, 3: 2, 4: 3, 5: 2, 6: 5})

    def test_long_chain_without_recursion(self):
        g = UndirectedGraph(3000)
        for v in range(1, 3000):
            g.add_edge(v, v + 1)
        result = Connectivity(g).cut_structure()
        self.assertEqual(result.articulation_points, tuple(range(2, 3000)))
        self.assertEqual(result.bridges, tuple(range(1, 3000)))

    def test_all_simple_graphs_five_vertices_against_deletion(self):
        pairs = list(itertools.combinations(range(1, 6), 2))
        for mask in range(1 << len(pairs)):
            g = UndirectedGraph(5)
            for i, (u, v) in enumerate(pairs):
                if mask & (1 << i):
                    g.add_edge(u, v)
            with self.subTest(mask=mask):
                self.assert_deletion_oracle(g)

    def test_seeded_multigraphs_against_deletion(self):
        rng = random.Random(20261211)
        for i in range(200):
            g = UndirectedGraph(rng.randint(0, 7))
            if g.order:
                for _ in range(rng.randrange(22)):
                    g.add_edge(rng.randint(1, g.order), rng.randint(1, g.order), rng.randint(-5, 5))
            with self.subTest(case=i):
                self.assert_deletion_oracle(g)
