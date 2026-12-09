import itertools
import unittest

from graphlib_course import DirectedGraph, UndirectedGraph
from graphlib_course.chapter04 import GraphConnectivity
from tests.oracles import components


def brute_connectivity(g, vertex):
    vertices = g.vertices()
    edges = [(e.id, e.u, e.v) for e in g.edges()]
    if len(vertices) <= 1 or len(components(vertices, edges)) != 1:
        return 0
    objects = vertices if vertex else tuple(e[0] for e in edges)
    for count in range(1, len(objects) + 1):
        for removed in itertools.combinations(objects, count):
            remaining = [v for v in vertices if not vertex or v not in removed]
            es = ([e for e in edges if e[1] in remaining and e[2] in remaining] if vertex
                  else [e for e in edges if e[0] not in removed])
            if (vertex and len(remaining) <= 1) or len(components(remaining, es)) > 1:
                return count
    raise AssertionError('missing cut')


class GraphConnectivityTests(unittest.TestCase):
    def assert_paths(self, g, result):
        self.assertEqual(result.value, len(result.paths))
        used_edges, used_internal = set(), set()
        for path in result.paths:
            self.assertEqual((path.vertices[0], path.vertices[-1]), (result.source, result.target))
            self.assertEqual(len(set(path.vertices)), len(path.vertices))
            self.assertFalse(used_edges & set(path.edge_ids))
            used_edges.update(path.edge_ids)
            if result.kind == 'vertex':
                internal = set(path.vertices[1:-1])
                self.assertFalse(used_internal & internal)
                used_internal.update(internal)
            for u, v, eid in zip(path.vertices, path.vertices[1:], path.edge_ids):
                e = g.edge(eid)
                self.assertEqual({u, v}, {e.u, e.v})

    def test_complete_and_empty_graphs(self):
        for n in range(6):
            g = UndirectedGraph(n)
            self.assertEqual(GraphConnectivity(g).vertex_connectivity(), 0)
            self.assertEqual(GraphConnectivity(g).edge_connectivity(), 0)
            for u, v in itertools.combinations(range(1, n + 1), 2):
                g.add_edge(u, v)
            expected = max(0, n - 1)
            self.assertEqual(GraphConnectivity(g).vertex_connectivity(), expected)
            self.assertEqual(GraphConnectivity(g).edge_connectivity(), expected)

    def test_parallel_edges_local_paths_and_global_edge_cut(self):
        g = UndirectedGraph(2)
        for _ in range(4):
            g.add_edge(1, 2)
        g.add_edge(1, 1)
        c = GraphConnectivity(g)
        self.assertEqual(c.edge_connectivity(), 4)
        for result in (c.edge_disjoint_paths(1, 2), c.vertex_disjoint_paths(1, 2)):
            self.assertEqual(result.value, 4)
            self.assert_paths(g, result)
        with self.assertRaises(ValueError):
            c.vertex_connectivity()

    def test_invalid_disconnected_and_snapshot(self):
        with self.assertRaises(ValueError):
            GraphConnectivity(DirectedGraph())
        g = UndirectedGraph(3)
        c = GraphConnectivity(g)
        self.assertEqual(c.edge_disjoint_paths(1, 3).paths, ())
        with self.assertRaises(ValueError):
            c.vertex_disjoint_paths(1, 1)
        with self.assertRaises(KeyError):
            c.edge_disjoint_paths(True, 3)
        g.add_edge(1, 2)
        g.add_edge(2, 3)
        before = g.edges()
        self.assert_paths(g, c.vertex_disjoint_paths(1, 3))
        self.assertEqual(g.edges(), before)

    def test_all_four_vertex_simple_graphs_against_deletion(self):
        pairs = tuple(itertools.combinations(range(1, 5), 2))
        for mask in range(1 << len(pairs)):
            g = UndirectedGraph(4)
            for i, (u, v) in enumerate(pairs):
                if mask & (1 << i):
                    g.add_edge(u, v)
            c = GraphConnectivity(g)
            with self.subTest(mask=mask):
                self.assertEqual(c.edge_connectivity(), brute_connectivity(g, False))
                self.assertEqual(c.vertex_connectivity(), brute_connectivity(g, True))
                for u, v in pairs:
                    self.assert_paths(g, c.edge_disjoint_paths(u, v))
                    self.assert_paths(g, c.vertex_disjoint_paths(u, v))
