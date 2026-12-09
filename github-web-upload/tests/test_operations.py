import itertools
import unittest

from graphlib_course import DirectedGraph, GraphOperations, UndirectedGraph


def signatures(g):
    return sorted((e.u, e.v, e.weight) if g.directed else
                  (*sorted((e.u, e.v)), e.weight) for e in g.edges())


class OperationsTests(unittest.TestCase):
    def setUp(self):
        self.g = UndirectedGraph(4)
        self.a = self.g.add_edge(1, 2, 2)
        self.b = self.g.add_edge(2, 1, 3)
        self.c = self.g.add_edge(2, 2, -1)
        self.d = self.g.add_edge(2, 3, 0)
        self.ops = GraphOperations(self.g)

    def test_vertex_induced(self):
        sub = self.ops.vertex_induced_subgraph([1, 2, 4, 1])
        self.assertEqual(sub.vertices(), (1, 2, 4))
        self.assertEqual(tuple(e.id for e in sub.edges()), (self.a, self.b, self.c))
        sub.remove_vertex(2)
        self.assertEqual(self.g.size, 4)

    def test_edge_induced(self):
        sub = self.ops.edge_induced_subgraph([self.c, self.a, self.c])
        self.assertEqual(sub.vertices(), (1, 2))
        self.assertEqual(tuple(e.id for e in sub.edges()), (self.c, self.a))
        self.assertEqual(self.ops.edge_induced_subgraph([]).order, 0)

    def test_spanning(self):
        sub = self.ops.spanning_subgraph([self.b])
        self.assertEqual(sub.vertices(), self.g.vertices())
        self.assertEqual(sub.edges(), (self.g.edge(self.b),))
        self.assertEqual(self.ops.spanning_subgraph([]).size, 0)

    def test_invalid_subgraphs(self):
        for fn in (self.ops.edge_induced_subgraph, self.ops.spanning_subgraph,
                   self.ops.vertex_induced_subgraph):
            with self.subTest(fn=fn), self.assertRaises(KeyError):
                fn([999])
        self.assertEqual(self.g.size, 4)

    def test_subgraph_id_allocation(self):
        sub = self.ops.spanning_subgraph([self.a])
        self.assertGreater(sub.add_edge(1, 2), self.d)
        self.assertEqual(sub.add_vertex(), 5)

    def test_directed_subgraphs(self):
        g = DirectedGraph(3)
        g.add_edge(2, 1)
        g.add_edge(1, 3)
        sub = GraphOperations(g).vertex_induced_subgraph([1, 2])
        self.assertTrue(sub.directed)
        self.assertEqual(signatures(sub), [(2, 1, 1)])

    def test_union_and_intersection_weighted_multisets(self):
        other = UndirectedGraph(2)
        other.add_edge(2, 1, 2)
        other.add_edge(1, 2, 2)
        other.add_vertex(5)
        union = self.ops.union(other)
        common = self.ops.intersection(other)
        self.assertEqual(union.vertices(), (1, 2, 3, 4, 5))
        self.assertEqual(signatures(union), [(1, 2, 2), (1, 2, 2), (1, 2, 3), (2, 2, -1), (2, 3, 0)])
        self.assertEqual(common.vertices(), (1, 2))
        self.assertEqual(signatures(common), [(1, 2, 2)])
        union.remove_vertex(2)
        self.assertEqual(self.g.size, 4)
        self.assertEqual(other.size, 2)

    def test_directed_set_operations_preserve_orientation(self):
        a, b = DirectedGraph(2), DirectedGraph(2)
        a.add_edge(1, 2)
        b.add_edge(2, 1)
        self.assertEqual(GraphOperations(a).union(b).size, 2)
        self.assertEqual(GraphOperations(a).intersection(b).size, 0)

    def test_direction_mismatch(self):
        for fn in (self.ops.union, self.ops.intersection, self.ops.disjoint_union):
            with self.subTest(fn=fn), self.assertRaises(ValueError):
                fn(DirectedGraph())

    def test_complement_exhaustive_four_vertices(self):
        pairs = list(itertools.combinations(range(1, 5), 2))
        for mask in range(1 << len(pairs)):
            g = UndirectedGraph(4)
            chosen = {p for i, p in enumerate(pairs) if mask & (1 << i)}
            for u, v in chosen:
                g.add_edge(u, v)
            comp = GraphOperations(g).complement()
            self.assertEqual({(e.u, e.v) for e in comp.edges()}, set(pairs) - chosen)
            self.assertEqual(signatures(GraphOperations(comp).complement()), signatures(g))
            for v in g.vertices():
                self.assertEqual(g.degree(v) + comp.degree(v), 3)

    def test_complement_weights_and_sparse_labels(self):
        g = UndirectedGraph(3)
        g.remove_vertex(2)
        g.add_vertex(8)
        g.add_edge(1, 3, 9)
        comp = GraphOperations(g).complement()
        self.assertEqual(signatures(comp), [(1, 8, 1), (3, 8, 1)])

    def test_simple_preconditions(self):
        for g in (self.g, DirectedGraph(2)):
            ops = GraphOperations(g)
            with self.assertRaises(ValueError):
                ops.complement()
            with self.assertRaises(ValueError):
                ops.join(UndirectedGraph(1))
        with self.assertRaises(ValueError):
            GraphOperations(UndirectedGraph()).join(self.g)

    def test_disjoint_union_relabels(self):
        other = UndirectedGraph(2)
        other.add_edge(1, 2, 7)
        result, left, right = self.ops.disjoint_union(other)
        self.assertEqual(left, {1: 1, 2: 2, 3: 3, 4: 4})
        self.assertEqual(right, {1: 5, 2: 6})
        self.assertEqual((result.order, result.size), (6, 5))
        self.assertEqual(result.edge(5).weight, 7)
        self.assertFalse(set(left.values()) & set(right.values()))

    def test_directed_disjoint_union(self):
        g = DirectedGraph(2)
        g.add_edge(2, 1)
        result, a, b = GraphOperations(g).disjoint_union(g)
        self.assertTrue(result.directed)
        self.assertTrue(result.has_edge(a[2], a[1]))
        self.assertTrue(result.has_edge(b[2], b[1]))

    def test_join(self):
        a, b = UndirectedGraph(2), UndirectedGraph(3)
        a.add_edge(1, 2, 8)
        b.add_edge(2, 3, 9)
        result, left, right = GraphOperations(a).join(b, weight=0)
        self.assertEqual((result.order, result.size), (5, 8))
        for u in left.values():
            for v in right.values():
                self.assertEqual(result.edges_between(u, v)[0].weight, 0)
        self.assertEqual((a.size, b.size), (1, 1))

    def test_empty_operands(self):
        empty = UndirectedGraph()
        ops = GraphOperations(empty)
        self.assertEqual(ops.complement().order, 0)
        self.assertEqual(ops.union(self.g).size, self.g.size)
        self.assertEqual(ops.intersection(self.g).order, 0)
        result, a, b = ops.join(UndirectedGraph(2))
        self.assertEqual((result.order, result.size, a, b), (2, 0, {}, {1: 1, 2: 2}))
        with self.assertRaises(TypeError):
            ops.join(empty, weight='invalid')
