import itertools
import random
import unittest
from functools import lru_cache

from graphlib_course import UndirectedGraph
from graphlib_course.chapter05 import Matching


def brute_matching(g):
    vertices = g.vertices()
    pairs = {frozenset((e.u,e.v)) for e in g.edges() if e.u != e.v}
    @lru_cache(None)
    def best(remaining):
        if not remaining:
            return 0
        u, *rest = remaining
        return max([best(tuple(rest))] + [1 + best(tuple(v for v in rest if v != w))
                                         for w in rest if frozenset((u,w)) in pairs])
    return best(vertices)


class MatchingTests(unittest.TestCase):
    def assert_matching(self, g, result, expected):
        self.assertEqual(result.cardinality, expected)
        self.assertEqual(len(result.pairs), expected)
        vertices = [v for eid in result.edge_ids for v in (g.edge(eid).u,g.edge(eid).v)]
        self.assertEqual(len(vertices), len(set(vertices)))
        self.assertEqual(set(vertices) | set(result.unmatched), set(g.vertices()))
        self.assertEqual(result.weight, sum(g.edge(eid).weight for eid in result.edge_ids))

    def test_empty_and_parallel_loops(self):
        g = UndirectedGraph()
        self.assertTrue(Matching(g).perfect_matching().is_perfect)
        g.add_vertex(10)
        g.add_vertex(3)
        g.add_edge(10,10)
        g.add_edge(10,3)
        g.add_edge(3,10)
        self.assert_matching(g, Matching(g).blossom(), 1)
        with self.assertRaises(ValueError):
            Matching(g).hungarian()

    def test_odd_cycle_with_stems(self):
        g = UndirectedGraph(6)
        for u,v in ((1,2),(2,3),(3,1),(1,4),(2,5),(3,6)):
            g.add_edge(u,v)
        self.assert_matching(g, Matching(g).blossom(), 3)
        self.assertIsNotNone(Matching(g).perfect_matching())

    def test_all_five_vertex_simple_graphs(self):
        pairs = tuple(itertools.combinations(range(1,6),2))
        for mask in range(1 << len(pairs)):
            g=UndirectedGraph(5)
            for i,(u,v) in enumerate(pairs):
                if mask & (1 << i):
                    g.add_edge(u,v)
            self.assert_matching(g, Matching(g).blossom(), brute_matching(g))
            self.assertIsNone(Matching(g).perfect_matching())

    def test_seeded_general_graphs(self):
        rng=random.Random(20261219)
        for _ in range(250):
            g=UndirectedGraph(rng.randrange(1,11))
            for _ in range(rng.randrange(30)):
                g.add_edge(rng.randint(1,g.order),rng.randint(1,g.order),rng.randint(-3,3))
            before=g.edges()
            self.assert_matching(g,Matching(g).blossom(),brute_matching(g))
            self.assertEqual(g.edges(),before)

    def test_bipartite_algorithms_against_brute(self):
        rng=random.Random(20261220)
        for _ in range(180):
            g=UndirectedGraph(8)
            for u in (1,2,3,4):
                for v in (5,6,7,8):
                    if rng.random()<.4:
                        g.add_edge(u,v)
                        if rng.random()<.3:
                            g.add_edge(u,v)
            matching=Matching(g)
            expected=brute_matching(g)
            for method in (matching.hungarian,matching.hopcroft_karp,matching.flow_matching):
                self.assert_matching(g,method(),expected)
                self.assert_matching(g,method([1,2,3,4]),expected)
            if g.size:
                with self.assertRaises(ValueError):
                    matching.hopcroft_karp([])
            else:
                self.assertEqual(matching.hopcroft_karp([]).cardinality,0)
