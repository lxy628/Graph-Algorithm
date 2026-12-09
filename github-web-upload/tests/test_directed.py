import itertools
import random
import unittest

from graphlib_course import Connectivity, DirectedGraph, Traversal, UndirectedGraph
from graphlib_course.chapter07 import DirectedAlgorithms, StrongOrientation


class DirectedTests(unittest.TestCase):
    def test_scc_condensation_and_weak_components(self):
        g=DirectedGraph(7)
        for u,v in ((1,2),(2,1),(2,3),(3,4),(4,3),(4,5),(5,6),(6,5),(2,3)):
            g.add_edge(u,v)
        a=DirectedAlgorithms(g)
        result=a.strong_components()
        self.assertEqual({frozenset(c) for c in result.components},
                         {frozenset((1,2)),frozenset((3,4)),frozenset((5,6)),frozenset((7,))})
        quotient=a.condensation()
        self.assertEqual((quotient.graph.order,quotient.graph.size),(4,2))
        self.assertEqual(sum(len(es) for es in quotient.edge_sources.values()),3)
        self.assertEqual(a.weak_components(),((1,2,3,4,5,6),(7,)))
        self.assertFalse(a.is_weakly_connected())
        self.assertEqual(a.bfs(1).order,Traversal(g).bfs(1).order)

    def test_seeded_scc_against_pairwise_reachability(self):
        rng=random.Random(20261225)
        for _ in range(160):
            g=DirectedGraph(rng.randrange(9))
            if g.order:
                for _ in range(rng.randrange(25)):
                    g.add_edge(rng.randint(1,g.order),rng.randint(1,g.order))
            before=g.edges()
            reach={u:set(Traversal(g).dfs(u).order) for u in g.vertices()}
            scc=DirectedAlgorithms(g).strong_components()
            for u,v in itertools.product(g.vertices(),repeat=2):
                self.assertEqual(scc.component_of[u]==scc.component_of[v],v in reach[u] and u in reach[v])
            q=DirectedAlgorithms(g).condensation().graph
            self.assertTrue(all(len(c)==1 for c in DirectedAlgorithms(q).strong_components().components))
            self.assertEqual(g.edges(),before)

    def test_strong_orientation_all_four_vertex_graphs(self):
        pairs=list(itertools.combinations(range(1,5),2))
        for mask in range(1<<len(pairs)):
            g=UndirectedGraph(4)
            for i,(u,v) in enumerate(pairs):
                if mask&(1<<i):
                    g.add_edge(u,v)
            result=StrongOrientation(g).orient()
            expected=Connectivity(g).is_connected() and not Connectivity(g).bridges()
            self.assertEqual(result is not None,expected)
            if result is not None:
                self.assertTrue(DirectedAlgorithms(result).is_strongly_connected())
                self.assertEqual({e.id for e in result.edges()},{e.id for e in g.edges()})

    def test_parallel_orientation_singleton_and_long_scc(self):
        g=UndirectedGraph(2)
        g.add_edge(1,2)
        g.add_edge(1,2)
        self.assertTrue(DirectedAlgorithms(StrongOrientation(g).orient()).is_strongly_connected())
        self.assertIsNone(StrongOrientation(UndirectedGraph()).orient())
        self.assertIsNotNone(StrongOrientation(UndirectedGraph(1)).orient())
        d=DirectedGraph(3000)
        for v in range(1,3000):
            d.add_edge(v,v+1)
        d.add_edge(3000,1)
        self.assertTrue(DirectedAlgorithms(d).is_strongly_connected())
        self.assertFalse(DirectedAlgorithms(DirectedGraph()).is_strongly_connected())
