import random
import unittest
from math import inf

from graphlib_course import DirectedGraph, GraphMetrics, UndirectedGraph
from tests.oracles import hop_matrix


class MetricTests(unittest.TestCase):
    def test_path_metrics(self):
        g = UndirectedGraph(5)
        for v in range(1, 5):
            g.add_edge(v, v + 1)
        m = GraphMetrics(g)
        self.assertEqual(m.distance_matrix(), ((1, 2, 3, 4, 5),
                         [[0, 1, 2, 3, 4], [1, 0, 1, 2, 3], [2, 1, 0, 1, 2],
                          [3, 2, 1, 0, 1], [4, 3, 2, 1, 0]]))
        self.assertEqual(m.eccentricities(), {1: 4, 2: 3, 3: 2, 4: 3, 5: 4})
        self.assertEqual(m.eccentricity(2), 3)
        self.assertEqual((m.radius(), m.diameter(), m.center()), (2, 4, (3,)))

    def test_two_centers_and_cycle(self):
        g = UndirectedGraph(4)
        for u, v in ((1, 2), (2, 3), (3, 4)):
            g.add_edge(u, v)
        m = GraphMetrics(g)
        self.assertEqual(m.center(), (2, 3))
        g.add_edge(4, 1)
        self.assertEqual(m.center(), (1, 2, 3, 4))
        self.assertEqual((m.radius(), m.diameter()), (2, 2))

    def test_disconnected_extended_metrics(self):
        g = UndirectedGraph(3)
        g.add_edge(1, 2)
        m = GraphMetrics(g)
        self.assertEqual(m.distance_matrix()[1], [[0, 1, inf], [1, 0, inf], [inf, inf, 0]])
        self.assertEqual(m.eccentricities(), {1: inf, 2: inf, 3: inf})
        self.assertEqual((m.radius(), m.diameter(), m.center()), (inf, inf, ()))

    def test_empty_and_singleton(self):
        empty = GraphMetrics(UndirectedGraph())
        self.assertEqual(empty.distance_matrix(), ((), []))
        self.assertEqual(empty.eccentricities(), {})
        self.assertEqual(empty.center(), ())
        with self.assertRaises(ValueError):
            empty.radius()
        with self.assertRaises(ValueError):
            empty.diameter()
        with self.assertRaises(KeyError):
            empty.eccentricity(1)
        g = UndirectedGraph(1)
        g.add_edge(1, 1, -5)
        one = GraphMetrics(g)
        self.assertEqual(one.distance_matrix()[1], [[0]])
        self.assertEqual(one.eccentricities(), {1: 0})
        self.assertEqual((one.radius(), one.diameter(), one.center()), (0, 0, (1,)))

    def test_sparse_labels_weights_and_independence(self):
        g = UndirectedGraph()
        for v in (8, 2, 15):
            g.add_vertex(v)
        g.add_edge(8, 2, -5)
        g.add_edge(2, 15, 0)
        m = GraphMetrics(g)
        before = (g.vertices(), g.edges())
        self.assertEqual(m.distance_matrix(), ((8, 2, 15), [[0, 1, 2], [1, 0, 1], [2, 1, 0]]))
        self.assertEqual(m.center(), (2,))
        self.assertEqual((g.vertices(), g.edges()), before)
        matrix = m.distance_matrix()[1]
        matrix[0][1] = 99
        self.assertEqual(m.distance_matrix()[1][0][1], 1)
        g.add_edge(8, 15)
        self.assertEqual(m.diameter(), 1)
        for v in (True, '8', 99):
            with self.assertRaises(KeyError):
                m.eccentricity(v)

    def test_directed_rejected(self):
        with self.assertRaises(ValueError):
            GraphMetrics(DirectedGraph(2))

    def test_seeded_distances_and_metrics_against_floyd(self):
        rng = random.Random(20261212)
        for case in range(100):
            g = UndirectedGraph(rng.randint(1, 7))
            for _ in range(rng.randrange(20)):
                g.add_edge(rng.randint(1, g.order), rng.randint(1, g.order), rng.randint(-5, 5))
            expected = hop_matrix(g.vertices(), [(e.id, e.u, e.v) for e in g.edges()])
            eccentricities = {v: max(row) for v, row in zip(g.vertices(), expected)}
            radius, diameter = min(eccentricities.values()), max(eccentricities.values())
            center = tuple(v for v in g.vertices() if eccentricities[v] == radius and radius != inf)
            m = GraphMetrics(g)
            with self.subTest(case=case):
                self.assertEqual(m.distance_matrix()[1], expected)
                self.assertEqual(m.eccentricities(), eccentricities)
                self.assertEqual((m.radius(), m.diameter(), m.center()), (radius, diameter, center))
