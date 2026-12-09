import itertools
import unittest

from graphlib_course import UndirectedGraph
from graphlib_course.chapter08 import Covering


def subsets(items):
    return (set(chosen) for size in range(len(items)+1) for chosen in itertools.combinations(items,size))


class CoveringTests(unittest.TestCase):
    def test_all_four_vertex_simple_graphs_and_approximation_guarantees(self):
        pairs=list(itertools.combinations(range(1,5),2))
        for mask in range(1<<len(pairs)):
            g=UndirectedGraph(4)
            for i,(u,v) in enumerate(pairs):
                if mask&(1<<i):
                    g.add_edge(u,v)
            c=Covering(g)
            vertex_sets=list(subsets(g.vertices()))
            independent=[s for s in vertex_sets if all(not {e.u,e.v}<=s for e in g.edges())]
            covers=[s for s in vertex_sets if all(s&{e.u,e.v} for e in g.edges())]
            closed={v:set(g.neighbors(v))|{v} for v in g.vertices()}
            dominating=[s for s in vertex_sets if set().union(*(closed[v] for v in s))==set(g.vertices())]
            optimum_ind=max(map(len,independent))
            optimum_cover=min(map(len,covers))
            optimum_dom=min(map(len,dominating))
            chosen=set(c.independent_set_approx())
            self.assertIn(chosen,independent)
            self.assertGreaterEqual(len(chosen)*(g.max_degree()+1),optimum_ind)
            cover=set(c.vertex_cover_approx())
            self.assertIn(cover,covers)
            self.assertLessEqual(len(cover),2*optimum_cover)
            dom=set(c.dominating_set_approx())
            self.assertIn(dom,dominating)
            harmonic=sum(1/i for i in range(1,g.max_degree()+2))
            self.assertLessEqual(len(dom),harmonic*optimum_dom+1e-12)
            clique=c.clique_approx()
            self.assertTrue(all(g.has_edge(u,v) for u,v in itertools.combinations(clique,2)))
            edge_sets=list(subsets(tuple(e.id for e in g.edges())))
            dominating_edges=[s for s in edge_sets if all(any(
                {g.edge(eid).u,g.edge(eid).v}&{e.u,e.v} for eid in s) for e in g.edges())]
            ed=c.edge_dominating_set_approx()
            self.assertIn(set(ed),dominating_edges)
            self.assertLessEqual(len(ed),2*min(map(len,dominating_edges)))
            edge_cover=c.minimum_edge_cover()
            possible=[s for s in edge_sets if {v for eid in s for v in (g.edge(eid).u,g.edge(eid).v)}==set(g.vertices())]
            if possible:
                self.assertIsNotNone(edge_cover)
                self.assertIn(set(edge_cover),possible)
                self.assertEqual(len(edge_cover),min(map(len,possible)))
            else:
                self.assertIsNone(edge_cover)

    def test_empty_isolates_and_non_simple_preconditions(self):
        empty=Covering(UndirectedGraph())
        self.assertEqual(empty.minimum_edge_cover(),())
        self.assertEqual(empty.vertex_cover_approx(),())
        self.assertEqual(empty.dominating_set_approx(),())
        g=UndirectedGraph(2)
        self.assertIsNone(Covering(g).minimum_edge_cover())
        self.assertEqual(Covering(g).dominating_set_approx(),(1,2))
        g.add_edge(1,2)
        g.add_edge(1,2)
        self.assertEqual(len(Covering(g).minimum_edge_cover()),1)
        with self.assertRaises(ValueError):
            Covering(g).independent_set_approx()
