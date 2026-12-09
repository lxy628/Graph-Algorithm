import dataclasses
import random
import unittest

from graphlib_course import DirectedGraph, Graph, UndirectedGraph


class GraphTests(unittest.TestCase):
    def test_default_vertices(self):
        g = UndirectedGraph(3)
        self.assertEqual(g.vertices(), (1, 2, 3))
        self.assertEqual((g.order, g.size), (3, 0))
        self.assertFalse(g.directed)
        self.assertTrue(DirectedGraph().directed)

    def test_empty(self):
        g = Graph()
        self.assertEqual(g.degree_sequence(), ())
        self.assertEqual((g.max_degree(), g.min_degree()), (0, 0))
        self.assertEqual(g.adjacency_matrix(), ((), []))
        self.assertEqual(g.incidence_matrix(), ((), (), []))
        self.assertTrue(g.is_simple())

    def test_invalid_constructors(self):
        for n in (-1, True, 1.5, '3'):
            with self.subTest(n=n), self.assertRaises(ValueError):
                Graph(n)
        with self.assertRaises(TypeError):
            Graph(directed=1)

    def test_vertex_ids_and_deletion(self):
        g = Graph(3)
        g.remove_vertex(2)
        self.assertEqual(g.add_vertex(), 4)
        self.assertEqual(g.add_vertex(10), 10)
        self.assertEqual(g.add_vertex(), 11)
        self.assertEqual(g.vertices(), (1, 3, 4, 10, 11))
        for v in (0, -1, True, '1'):
            with self.subTest(v=v), self.assertRaises(ValueError):
                g.add_vertex(v)
        with self.assertRaises(ValueError):
            g.add_vertex(1)
        self.assertFalse(g.has_vertex(True))

    def test_parallel_edges_and_stable_ids(self):
        g = UndirectedGraph(2)
        first = g.add_edge(1, 2, 0)
        second = g.add_edge(2, 1, -2.5)
        self.assertEqual([e.id for e in g.edges_between(1, 2)], [first, second])
        self.assertEqual(g.edges_between(1, 2), g.edges_between(2, 1))
        self.assertEqual(g.remove_edge(first).weight, 0)
        self.assertEqual(g.edges_between(1, 2)[0].id, second)
        self.assertGreater(g.add_edge(1, 2), second)

    def test_undirected_loop_degree(self):
        g = UndirectedGraph(2)
        g.add_edge(1, 1)
        g.add_edge(1, 2)
        self.assertEqual(g.degree(1), 3)
        self.assertEqual(g.in_degree(1), 3)
        self.assertEqual(g.out_degree(1), 3)
        self.assertEqual(len(g.incident_edges(1)), 2)
        self.assertEqual(g.neighbors(1), (1, 2))
        self.assertEqual(g.degree_sequence(), (3, 1))
        self.assertEqual((g.min_degree(), g.max_degree()), (1, 3))

    def test_directed_orientation(self):
        g = DirectedGraph(3)
        a = g.add_edge(1, 2)
        b = g.add_edge(2, 2)
        c = g.add_edge(3, 2)
        self.assertEqual(g.edges_between(2, 1), ())
        self.assertEqual(g.neighbors(2), (2,))
        self.assertEqual(g.neighbors(2, direction='in'), (1, 2, 3))
        self.assertEqual(g.neighbors(2, direction='both'), (2, 1, 3))
        self.assertEqual((g.in_degree(2), g.out_degree(2), g.degree(2)), (3, 1, 4))
        self.assertEqual({e.id for e in g.incident_edges(2)}, {a, b, c})

    def test_remove_vertex_all_incidence(self):
        for cls in (DirectedGraph, UndirectedGraph):
            with self.subTest(cls=cls):
                g = cls(3)
                for u, v in ((1, 2), (2, 1), (2, 2), (3, 2)):
                    g.add_edge(u, v)
                survivor = g.add_edge(1, 3)
                g.remove_vertex(2)
                self.assertEqual(g.vertices(), (1, 3))
                self.assertEqual(tuple(e.id for e in g.edges()), (survivor,))
                self.assertEqual(g.neighbors(1), (3,))
                self.assertEqual(g.size, 1)

    def test_invalid_edges_are_atomic(self):
        g = Graph(2)
        for weight, error in [(True, TypeError), ('x', TypeError), (float('nan'), ValueError),
                              (float('inf'), ValueError), (-float('inf'), ValueError)]:
            with self.subTest(weight=weight), self.assertRaises(error):
                g.add_edge(1, 2, weight)
        for u, v in ((1, 3), (0, 1), (True, 1)):
            with self.assertRaises(KeyError):
                g.add_edge(u, v)
        self.assertEqual(g.size, 0)
        self.assertEqual(g.add_edge(1, 2, 10 ** 400), 1)

    def test_invalid_queries(self):
        g = Graph(1)
        for fn in (g.degree, g.in_degree, g.out_degree, g.neighbors, g.incident_edges,
                   g.remove_vertex, g.edge, g.remove_edge):
            with self.subTest(fn=fn), self.assertRaises(KeyError):
                fn(8)
        with self.assertRaises(ValueError):
            g.incident_edges(1, direction='invalid')
        with self.assertRaises(ValueError):
            g.adjacency_matrix(mode='invalid')
        with self.assertRaises(KeyError):
            g.edges_between(1, 2)

    def test_snapshot_and_copy_independence(self):
        for cls in (Graph, UndirectedGraph, DirectedGraph):
            with self.subTest(cls=cls):
                g = cls(2)
                eid = g.add_edge(1, 2)
                copy = g.copy()
                self.assertIs(type(copy), cls)
                self.assertEqual(copy.directed, g.directed)
                with self.assertRaises(dataclasses.FrozenInstanceError):
                    g.edge(eid).weight = 9
                with self.assertRaises(AttributeError):
                    g.directed = True
                adj = g.adjacency_list()
                adj.clear()
                copy.remove_vertex(1)
                self.assertEqual(g.size, 1)
                snapshot = g.edges()
                g.remove_edge(eid)
                self.assertEqual(len(snapshot), 1)

    def test_simple(self):
        g = Graph(2)
        g.add_edge(1, 2, 7)
        self.assertTrue(g.is_simple())
        g.add_edge(2, 1, 3)
        self.assertFalse(g.is_simple())
        d = DirectedGraph(2)
        d.add_edge(1, 2)
        d.add_edge(2, 1)
        self.assertTrue(d.is_simple())
        d.add_edge(1, 1)
        self.assertFalse(d.is_simple())

    def test_adjacency_representations(self):
        g = UndirectedGraph(3)
        g.remove_vertex(2)
        a, b, c = g.add_edge(1, 3, 0), g.add_edge(3, 1, -2), g.add_edge(1, 1, 5)
        self.assertEqual(g.adjacency_matrix(), ((1, 3), [[2, 2], [2, 0]]))
        self.assertEqual(g.adjacency_matrix(mode='weight'), ((1, 3), [[5, -2], [-2, None]]))
        self.assertEqual(g.adjacency_list(), {1: ((3, a, 0), (3, b, -2), (1, c, 5)),
                                            3: ((1, a, 0), (1, b, -2))})

    def test_incidence_matrices(self):
        for cls, expected in [(UndirectedGraph, [[1, 2], [1, 0]]),
                              (DirectedGraph, [[-1, 0], [1, 0]])]:
            g = cls(2)
            a, b = g.add_edge(1, 2), g.add_edge(1, 1)
            self.assertEqual(g.incidence_matrix(), ((1, 2), (a, b), expected))

    def test_directed_matrix(self):
        g = DirectedGraph(2)
        g.add_edge(1, 2, 0)
        self.assertEqual(g.adjacency_matrix(), ((1, 2), [[0, 1], [0, 0]]))
        self.assertEqual(g.adjacency_matrix(mode='weight'), ((1, 2), [[None, 0], [None, None]]))

    def test_seeded_mutation_against_edge_list(self):
        rng = random.Random(20261209)
        for cls in (UndirectedGraph, DirectedGraph):
            g, reference = cls(6), {}
            for _ in range(250):
                if reference and rng.random() < .4:
                    eid = rng.choice(list(reference))
                    g.remove_edge(eid)
                    del reference[eid]
                else:
                    u, v, w = rng.randint(1, 6), rng.randint(1, 6), rng.randint(-3, 3)
                    reference[g.add_edge(u, v, w)] = (u, v, w)
                self.assertEqual(g.size, len(reference))
                self.assertEqual(sum(g.degree(v) for v in g.vertices()), 2 * g.size)
                for vertex in g.vertices():
                    total = sum((u == vertex) + (v == vertex) for u, v, _ in reference.values())
                    self.assertEqual(g.degree(vertex), total)
                    if g.directed:
                        self.assertEqual(g.in_degree(vertex), sum(v == vertex for _, v, _ in reference.values()))
                        self.assertEqual(g.out_degree(vertex), sum(u == vertex for u, _, _ in reference.values()))
                _, matrix = g.adjacency_matrix()
                for u in range(1, 7):
                    for v in range(1, 7):
                        expected = sum((a == u and b == v) or (not g.directed and a == v and b == u)
                                       for a, b, _ in reference.values())
                        if not g.directed and u == v:
                            expected *= 2
                        self.assertEqual(matrix[u-1][v-1], expected)

    def test_textbook_seven_bridges_matrices(self):
        # Textbook P5 (PDF P24), equations 1.2 and 1.5.
        g = UndirectedGraph(4)
        for u, v in [(1, 2), (1, 2), (2, 3), (2, 3), (1, 4), (2, 4), (3, 4)]:
            g.add_edge(u, v)
        self.assertEqual(g.adjacency_matrix()[1],
                         [[0, 2, 0, 1], [2, 0, 2, 1], [0, 2, 0, 1], [1, 1, 1, 0]])
        self.assertEqual(g.incidence_matrix()[2],
                         [[1, 1, 0, 0, 1, 0, 0], [1, 1, 1, 1, 0, 1, 0],
                          [0, 0, 1, 1, 0, 0, 1], [0, 0, 0, 0, 1, 1, 1]])

    def test_textbook_loop_matrices(self):
        # Textbook P5 (PDF P24), equations 1.3 and 1.6.
        g = UndirectedGraph(2)
        g.add_edge(1, 2)
        g.add_edge(2, 2)
        self.assertEqual(g.adjacency_matrix()[1], [[0, 1], [1, 2]])
        self.assertEqual(g.incidence_matrix()[2], [[1, 0], [1, 2]])
        for row, vertex in zip(g.adjacency_matrix()[1], g.vertices()):
            self.assertEqual(sum(row), g.degree(vertex))
