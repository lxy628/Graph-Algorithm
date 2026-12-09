import itertools
import random
import unittest

from graphlib_course import DirectedGraph, GraphRecognition, UndirectedGraph
from graphlib_course.chapter10 import Planarity, PlanarColoring
from tests.oracles import components


def kuratowski_minor(g):
    """Independent tiny-graph oracle: enumerate all contraction/deletion vertex minors.

    For n<=6, K5 or K3,3 minor characterizes nonplanarity; deleting arbitrary edges
    is implicit because extra edges never invalidate finding either subgraph.
    """
    original={frozenset((e.u,e.v)) for e in g.edges() if e.u!=e.v}
    vertices=tuple(frozenset((v,)) for v in g.vertices())
    seen=set()
    def search(parts):
        key=tuple(sorted(tuple(sorted(p)) for p in parts))
        if key in seen:
            return False
        seen.add(key)
        n=len(parts)
        adjacency={frozenset((i,j)) for i in range(n) for j in range(i+1,n)
                   if any(frozenset((u,v)) in original for u in parts[i] for v in parts[j])}
        if n>=5:
            for subset in itertools.combinations(range(n),5):
                if all(frozenset(pair) in adjacency for pair in itertools.combinations(subset,2)):
                    return True
        if n>=6:
            for subset in itertools.combinations(range(n),6):
                for left in itertools.combinations(subset,3):
                    right=set(subset)-set(left)
                    if all(frozenset((u,v)) in adjacency for u in left for v in right):
                        return True
        if n<=4:
            return False
        for i in range(n):
            if search(parts[:i]+parts[i+1:]):
                return True
        for i in range(n):
            for j in range(i+1,n):
                if frozenset((i,j)) in adjacency:
                    if search(tuple(parts[k] for k in range(n) if k not in (i,j))+(parts[i]|parts[j],)):
                        return True
        return False
    return search(vertices)


class PlanarityTests(unittest.TestCase):
    def assert_embedding(self,g,embedding):
        self.assertIsNotNone(embedding)
        expected={(e.id,s) for e in g.edges() for s in (0,1)}
        actual=[dart for rotation in embedding.rotation.values() for dart in rotation]
        self.assertEqual(set(actual),expected)
        self.assertEqual(len(actual),len(expected))
        for v,rotation in embedding.rotation.items():
            for eid,side in rotation:
                edge=g.edge(eid)
                self.assertEqual(v,edge.u if side==0 else edge.v)
        cc=len(components(g.vertices(),[(e.id,e.u,e.v) for e in g.edges()]))
        self.assertEqual(g.order-g.size+len(embedding.faces),cc+1)
        appearances={e.id:[] for e in g.edges()}
        for i,face in enumerate(embedding.faces):
            for boundary in face.boundaries:
                if boundary.edge_ids:
                    self.assertEqual(boundary.vertices[0],boundary.vertices[-1])
                    self.assertEqual(len(boundary.vertices),len(boundary.edge_ids)+1)
                for u,v,eid in zip(boundary.vertices,boundary.vertices[1:],boundary.edge_ids):
                    edge=g.edge(eid)
                    self.assertEqual({u,v},{edge.u,edge.v})
                    appearances[eid].append(i)
        for eid,faces in appearances.items():
            self.assertEqual(sorted(faces),sorted(embedding.edge_faces[eid]))
            self.assertEqual(len(faces),2)
        dual=embedding.dual_graph()
        self.assertEqual((dual.order,dual.size),(len(embedding.faces),g.size))

    def test_empty_trees_disconnected_loops_and_parallels(self):
        for n in (0,1,5):
            g=UndirectedGraph(n)
            self.assert_embedding(g,Planarity(g).planar_embedding())
        g=UndirectedGraph(6)
        for u,v in ((1,2),(2,3),(3,1),(3,4),(1,2),(2,1),(2,2),(5,5)):
            g.add_edge(u,v)
        before=g.edges()
        embedding=Planarity(g).planar_embedding()
        self.assert_embedding(g,embedding)
        self.assertEqual(g.edges(),before)
        dual=embedding.dual_graph()
        self.assertEqual({e.id for e in dual.edges()},{e.id for e in g.edges()})

    def test_k5_k33_subdivisions_and_petersen(self):
        k5=UndirectedGraph(5)
        for u,v in itertools.combinations(k5.vertices(),2):
            k5.add_edge(u,v)
        k33=UndirectedGraph(6)
        for u in (1,2,3):
            for v in (4,5,6):
                k33.add_edge(u,v)
        for g in (k5,k33):
            self.assertFalse(Planarity(g).is_planar())
            e=g.remove_edge(1)
            mid=g.add_vertex()
            g.add_edge(e.u,mid)
            g.add_edge(mid,e.v)
            self.assertFalse(Planarity(g).is_planar())
        p=UndirectedGraph(10)
        for i in range(5):
            p.add_edge(i+1,(i+1)%5+1)
            p.add_edge(i+1,i+6)
            p.add_edge(i+6,(i+2)%5+6)
        self.assertFalse(Planarity(p).is_planar())

    def test_all_five_vertex_graphs(self):
        pairs=list(itertools.combinations(range(1,6),2))
        for mask in range(1<<len(pairs)):
            g=UndirectedGraph(5)
            for i,(u,v) in enumerate(pairs):
                if mask&(1<<i):
                    g.add_edge(u,v)
            result=Planarity(g).dmp()
            self.assertEqual(result.is_planar,g.size!=10)
            if result.is_planar:
                self.assert_embedding(g,result.embedding)

    def test_seeded_six_vertex_graphs_against_minor_enumeration(self):
        rng=random.Random(20261228)
        for case in range(130):
            g=UndirectedGraph(6)
            for u,v in itertools.combinations(g.vertices(),2):
                if rng.random()<.65:
                    g.add_edge(u,v)
            expected=not kuratowski_minor(g)
            result=Planarity(g).dmp()
            with self.subTest(case=case):
                self.assertEqual(result.is_planar,expected)
                if expected:
                    self.assert_embedding(g,result.embedding)

    def test_five_color_and_face_color(self):
        rng=random.Random(20261229)
        for n in range(3,21):
            # Start with K3 and repeatedly insert a vertex in a triangular face.
            g=UndirectedGraph(3)
            for u,v in ((1,2),(2,3),(3,1)):
                g.add_edge(u,v)
            faces=[(1,2,3)]
            for _ in range(3,n):
                a,b,c=faces.pop(rng.randrange(len(faces)))
                v=g.add_vertex()
                for u in (a,b,c):
                    g.add_edge(u,v)
                faces.extend(((a,b,v),(b,c,v),(c,a,v)))
            embedding=Planarity(g).planar_embedding()
            self.assert_embedding(g,embedding)
            result=PlanarColoring(g).five_color()
            self.assertLessEqual(result.color_count,5)
            self.assertTrue(all(result.colors[e.u]!=result.colors[e.v] for e in g.edges()))
            result=embedding.face_coloring()
            self.assertLessEqual(result.color_count,5)
            self.assertTrue(all(a==b or result.colors[a]!=result.colors[b] for a,b in embedding.edge_faces.values()))

    def test_direction_and_coloring_loop_preconditions(self):
        with self.assertRaises(ValueError):
            Planarity(DirectedGraph())
        g=UndirectedGraph(1)
        g.add_edge(1,1)
        with self.assertRaises(ValueError):
            PlanarColoring(g).five_color()

    def test_five_color_kempe_chain_fixture(self):
        # Generated by planar triangular-face insertions and legal diagonal flips.
        # This ordering reaches the two-color Kempe swap, not just greedy restoration.
        pairs = [(6, 21), (4, 6), (1, 24), (1, 20), (15, 16), (11, 21), (1, 21), (6, 9), (11, 13), (2, 17), (15, 19), (19, 23), (17, 18), (13, 22), (6, 12), (2, 8), (10, 13), (8, 12), (10, 19), (2, 12), (1, 15), (2, 7), (7, 8), (14, 18), (11, 15), (11, 22), (9, 14), (10, 25), (7, 11), (8, 15), (5, 18), (2, 4), (3, 8), (13, 23), (6, 14), (15, 22), (2, 14), (5, 17), (7, 15), (6, 15), (15, 25), (10, 15), (7, 17), (15, 21), (1, 16), (10, 23), (6, 8), (13, 19), (9, 18), (4, 14), (6, 7), (14, 17), (21, 24), (7, 9), (6, 24), (20, 21), (19, 25), (13, 15), (5, 7), (7, 18), (20, 24), (7, 21), (16, 21), (3, 6), (19, 22), (3, 15), (1, 6), (21, 22), (2, 6)]
        g=UndirectedGraph(25)
        for u,v in pairs:
            g.add_edge(u,v)
        result=PlanarColoring(g).five_color()
        self.assertIsNotNone(result)
        self.assertLessEqual(result.color_count,5)
        self.assertTrue(all(result.colors[e.u]!=result.colors[e.v] for e in g.edges()))
