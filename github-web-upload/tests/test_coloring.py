import itertools
import random
import unittest

from graphlib_course import UndirectedGraph
from graphlib_course.chapter09 import Coloring


class ColoringTests(unittest.TestCase):
    def assert_edge_coloring(self,g,result,bound):
        self.assertEqual(set(result.colors),{e.id for e in g.edges()})
        self.assertLessEqual(result.color_count,bound)
        self.assertEqual(result.color_count,max(result.colors.values(),default=0))
        for v in g.vertices():
            colors=[result.colors[e.id] for e in g.incident_edges(v)]
            self.assertEqual(len(colors),len(set(colors)))
            self.assertTrue(all(c>0 for c in colors))

    def test_all_five_vertex_simple_graphs_misra_gries(self):
        pairs=list(itertools.combinations(range(1,6),2))
        for mask in range(1<<len(pairs)):
            g=UndirectedGraph(5)
            for i,(u,v) in enumerate(pairs):
                if mask&(1<<i):
                    g.add_edge(u,v)
            self.assert_edge_coloring(g,Coloring(g).misra_gries(),g.max_degree()+1)
            vertex=Coloring(g).greedy_vertex()
            self.assertTrue(all(vertex.colors[e.u]!=vertex.colors[e.v] for e in g.edges()))
            self.assertLessEqual(vertex.color_count,g.max_degree()+1)

    def test_seeded_dense_graphs_misra_gries(self):
        rng=random.Random(20261226)
        for _ in range(200):
            g=UndirectedGraph(rng.randint(2,24))
            for u,v in itertools.combinations(g.vertices(),2):
                if rng.random()<.6:
                    g.add_edge(u,v)
            before=g.edges()
            self.assert_edge_coloring(g,Coloring(g).misra_gries(),g.max_degree()+1)
            self.assertEqual(g.edges(),before)

    def test_dcec_max_degree_matching_and_partition(self):
        rng=random.Random(20261227)
        for _ in range(160):
            g=UndirectedGraph(10)
            for u in range(1,6):
                for v in range(6,11):
                    for _ in range(rng.randrange(3)):
                        g.add_edge(u,v)
            solver=Coloring(g)
            selected=solver.md_matching()
            covered=[v for eid in selected for v in (g.edge(eid).u,g.edge(eid).v)]
            self.assertEqual(len(covered),len(set(covered)))
            self.assertTrue(all(v in covered for v in g.vertices() if g.degree(v)==g.max_degree()))
            partition=solver.euler_partition()
            ids=[eid for trail in partition for eid in trail.edge_ids]
            self.assertEqual(len(ids),g.size)
            self.assertEqual(set(ids),{e.id for e in g.edges()})
            endpoints=[]
            for trail in partition:
                if trail.vertices[0]==trail.vertices[-1]:
                    self.assertEqual(trail.length%2,0)
                else:
                    endpoints.extend((trail.vertices[0],trail.vertices[-1]))
            self.assertEqual(set(endpoints),{v for v in g.vertices() if g.degree(v)%2})
            self.assertEqual(len(endpoints),len(set(endpoints)))
            self.assert_edge_coloring(g,solver.dcec(),g.max_degree())

    def test_preconditions_and_empty(self):
        g=UndirectedGraph(3)
        for u,v in ((1,2),(2,3),(3,1)):
            g.add_edge(u,v)
        with self.assertRaises(ValueError):
            Coloring(g).dcec()
        g.add_edge(1,2)
        with self.assertRaises(ValueError):
            Coloring(g).misra_gries()
        g.add_edge(1,1)
        with self.assertRaises(ValueError):
            Coloring(g).greedy_vertex()
        self.assertEqual(Coloring(UndirectedGraph()).dcec().color_count,0)
