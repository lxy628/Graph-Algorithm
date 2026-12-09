import itertools
import random
import unittest

from graphlib_course import DirectedGraph, UndirectedGraph
from graphlib_course.chapter07 import FlowNetwork, MaxFlow


def cut_value(g, source, sink):
    middle = [v for v in g.vertices() if v not in (source, sink)]
    return min(sum(e.weight for e in g.edges() if e.u in side and e.v not in side)
               for bits in itertools.product((False, True), repeat=len(middle))
               for side in [{source} | {v for v, bit in zip(middle, bits) if bit}])


class FlowTests(unittest.TestCase):
    def assert_flow(self, g, result):
        self.assertAlmostEqual(result.value, result.cut_capacity)
        self.assertEqual(set(result.flow), {e.id for e in g.edges()})
        balance = dict.fromkeys(g.vertices(), 0)
        for e in g.edges():
            value = result.flow[e.id]
            self.assertGreaterEqual(value, 0)
            self.assertLessEqual(value, e.weight)
            balance[e.u] -= value
            balance[e.v] += value
        for v, value in balance.items():
            self.assertAlmostEqual(value, -result.value if v == result.source else
                                   result.value if v == result.sink else 0)
        self.assertIn(result.source, result.source_side)
        self.assertIn(result.sink, result.sink_side)
        self.assertEqual(set(result.source_side) | set(result.sink_side), set(g.vertices()))
        self.assertFalse(set(result.source_side) & set(result.sink_side))

    def test_classic_network(self):
        g = FlowNetwork(6)
        for u, v, c in [(1,2,16),(1,3,13),(2,3,10),(3,2,4),(2,4,12),
                        (4,3,9),(3,5,14),(5,4,7),(4,6,20),(5,6,4)]:
            g.add_edge(u, v, c)
        before = g.edges()
        for method in (MaxFlow(g).edmonds_karp, MaxFlow(g).ford_fulkerson, MaxFlow(g).min_cut):
            result = method(1, 6)
            self.assertEqual(result.value, 23)
            self.assert_flow(g, result)
        self.assertEqual(g.edges(), before)

    def test_parallel_antiparallel_loops_zero_and_sparse_ids(self):
        g = FlowNetwork(3)
        g.remove_edge(g.add_edge(1, 2))
        for u, v, c in [(1,1,5),(1,2,2),(1,2,3),(2,1,8),(2,3,4),(1,3,0),(3,3,9)]:
            g.add_edge(u, v, c)
        result = MaxFlow(g).edmonds_karp(1, 3)
        self.assertEqual(result.value, 4)
        self.assert_flow(g, result)

    def test_float_capacities(self):
        g = FlowNetwork(3)
        g.add_edge(1, 2, .5)
        g.add_edge(2, 3, .25)
        result = MaxFlow(g).edmonds_karp(1, 3)
        self.assertEqual(result.value, .25)
        self.assert_flow(g, result)
        with self.assertRaises(ValueError):
            MaxFlow(g).ford_fulkerson(1, 3)

    def test_multi_source_sink(self):
        g = FlowNetwork(6)
        for u, v, c in [(1,3,3),(2,3,2),(3,4,4),(4,5,2),(4,6,3)]:
            g.add_edge(u, v, c)
        for algorithm in ('ford_fulkerson', 'edmonds_karp'):
            result = MaxFlow(g).multi_source_sink([1, 2], [5, 6], algorithm=algorithm)
            self.assertEqual(result.value, 4)
            self.assertEqual(result.cut_capacity, 4)
            self.assertEqual(set(result.flow), {e.id for e in g.edges()})
            self.assertEqual(set(result.source_side) | set(result.sink_side), set(g.vertices()))
        self.assertEqual(g.order, 6)

    def test_invalid_and_no_path(self):
        with self.assertRaises(ValueError):
            MaxFlow(UndirectedGraph())
        g = FlowNetwork(3)
        with self.assertRaises(ValueError):
            g.add_edge(1, 2, -1)
        with self.assertRaises(TypeError):
            g.add_edge(1, 2, True)
        self.assertEqual(MaxFlow(g).edmonds_karp(1, 3).value, 0)
        for u, v in ((1, 1),):
            with self.assertRaises(ValueError):
                MaxFlow(g).edmonds_karp(u, v)
        with self.assertRaises(KeyError):
            MaxFlow(g).edmonds_karp(True, 3)
        for sources, sinks in (([], [2]), ([1], [1]), ([1], [])):
            with self.assertRaises(ValueError):
                MaxFlow(g).multi_source_sink(sources, sinks)
        d = DirectedGraph(2)
        d.add_edge(1, 2, -1)
        with self.assertRaises(ValueError):
            MaxFlow(d).edmonds_karp(1, 2)

    def test_seeded_against_all_cuts(self):
        rng = random.Random(20261218)
        for case in range(180):
            g = FlowNetwork(rng.randint(2, 7))
            for _ in range(rng.randrange(22)):
                g.add_edge(rng.randint(1, g.order), rng.randint(1, g.order), rng.randrange(8))
            expected = cut_value(g, 1, g.order)
            for method in (MaxFlow(g).edmonds_karp, MaxFlow(g).ford_fulkerson):
                with self.subTest(case=case):
                    result = method(1, g.order)
                    self.assertEqual(result.value, expected)
                    self.assert_flow(g, result)
