import itertools
import random
import unittest

from graphlib_course import Connectivity, DirectedGraph, GraphRecognition, UndirectedGraph
from graphlib_course.chapter04 import BlockDecomposition
from tests.oracles import components


def brute_blocks(g):
    """Enumerate vertex subsets and retain maximal connected subsets without cuts."""
    vertices = g.vertices()
    candidates = []
    for size in range(1, len(vertices) + 1):
        for subset in itertools.combinations(vertices, size):
            chosen = set(subset)
            edges = [(e.id, e.u, e.v) for e in g.edges() if e.u in chosen and e.v in chosen]
            if len(components(subset, edges)) != 1:
                continue
            if all(len(components([u for u in subset if u != v],
                                  [e for e in edges if e[1] != v and e[2] != v])) <= 1 for v in subset):
                candidates.append(frozenset(subset))
    return {part for part in candidates if not any(part < other for other in candidates)}


class BlockTests(unittest.TestCase):
    def assert_decomposition(self, g):
        before = (g.vertices(), g.edges(), g.adjacency_list())
        decomp = BlockDecomposition(g)
        result = decomp.decompose()
        self.assertEqual({frozenset(block.vertices) for block in result.blocks}, brute_blocks(g))
        edge_ids = [eid for block in result.blocks for eid in block.edge_ids]
        self.assertEqual(len(edge_ids), g.size)
        self.assertEqual(set(edge_ids), {e.id for e in g.edges()})
        self.assertEqual(result.articulation_points, Connectivity(g).articulation_points())
        for block in result.blocks:
            for eid in block.edge_ids:
                e = g.edge(eid)
                self.assertTrue({e.u, e.v} <= set(block.vertices))
        bc = decomp.block_cut_graph()
        self.assertTrue(GraphRecognition(bc.graph).is_forest())
        self.assertEqual(len(Connectivity(bc.graph).connected_components()),
                         len(Connectivity(g).connected_components()))
        self.assertEqual(bc.graph.order, len(result.blocks) + len(result.articulation_points))
        self.assertEqual(set(bc.cut_nodes), set(result.articulation_points))
        for index, block in enumerate(bc.blocks):
            self.assertEqual(set(bc.graph.neighbors(bc.block_nodes[index])),
                             {bc.cut_nodes[v] for v in block.vertices if v in bc.cut_nodes})
        self.assertEqual(before, (g.vertices(), g.edges(), g.adjacency_list()))

    def test_textbook_blocks_and_isolated_vertex(self):
        # Textbook P47-50, figures 4.2-4.4; same core as the chapter 2 example.
        g = UndirectedGraph(7)
        for u, v in [(1, 2), (2, 3), (1, 4), (2, 4), (3, 4), (2, 5), (5, 6)]:
            g.add_edge(u, v)
        result = BlockDecomposition(g).decompose()
        self.assertEqual([block.edge_ids for block in result.blocks], [(7,), (6,), (1, 2, 3, 4, 5), ()])
        self.assertEqual([block.vertices for block in result.blocks], [(5, 6), (2, 5), (1, 2, 3, 4), (7,)])
        self.assertEqual(result.articulation_points, (2, 5))
        self.assert_decomposition(g)

    def test_empty_singleton_and_bridges(self):
        for n in (0, 1, 4):
            g = UndirectedGraph(n)
            self.assert_decomposition(g)
            self.assertEqual(len(BlockDecomposition(g).blocks()), n)
        g = UndirectedGraph(4)
        for v in (2, 3, 4):
            g.add_edge(1, v)
        self.assert_decomposition(g)

    def test_parallel_edges_and_sparse_ids(self):
        g = UndirectedGraph()
        for v in (20, 3, 9):
            g.add_vertex(v)
        removed = g.add_edge(20, 3)
        g.remove_edge(removed)
        a, b, c = g.add_edge(20, 3), g.add_edge(3, 20, -1), g.add_edge(3, 9, 0)
        result = BlockDecomposition(g).blocks()
        self.assertEqual({block.edge_ids for block in result}, {(a, b), (c,)})
        self.assert_decomposition(g)

    def test_two_triangles_share_a_cut_vertex(self):
        g = UndirectedGraph(5)
        for u, v in ((1, 2), (2, 3), (3, 1), (3, 4), (4, 5), (5, 3)):
            g.add_edge(u, v)
        self.assert_decomposition(g)
        bc = BlockDecomposition(g).block_cut_graph()
        self.assertEqual(set(bc.cut_nodes), {3})
        self.assertEqual((bc.graph.order, bc.graph.size), (3, 2))

    def test_snapshots_and_later_mutation(self):
        g = UndirectedGraph(3)
        g.add_edge(1, 2)
        g.add_edge(2, 3)
        decomp = BlockDecomposition(g)
        old = decomp.block_cut_graph()
        old.graph.remove_vertex(1)
        self.assertEqual(g.size, 2)
        self.assertEqual(len(decomp.blocks()), 2)
        g.add_edge(1, 3)
        self.assertEqual(len(decomp.blocks()), 1)
        self.assertEqual(len(old.blocks), 2)

    def test_direction_and_loop_rejected(self):
        with self.assertRaises(ValueError):
            BlockDecomposition(DirectedGraph())
        g = UndirectedGraph(1)
        decomp = BlockDecomposition(g)
        g.add_edge(1, 1)
        for fn in (decomp.decompose, decomp.blocks, decomp.block_cut_graph):
            with self.assertRaises(ValueError):
                fn()

    def test_long_chain_without_recursion(self):
        g = UndirectedGraph(3000)
        for v in range(1, 3000):
            g.add_edge(v, v + 1)
        decomp = BlockDecomposition(g)
        result = decomp.decompose()
        self.assertEqual(len(result.blocks), 2999)
        self.assertEqual(result.articulation_points, tuple(range(2, 3000)))
        bc = decomp.block_cut_graph()
        self.assertEqual((bc.graph.order, bc.graph.size), (5997, 5996))
        self.assertTrue(GraphRecognition(bc.graph).is_tree())

    def test_all_five_vertex_simple_graphs(self):
        pairs = tuple(itertools.combinations(range(1, 6), 2))
        for mask in range(1 << len(pairs)):
            g = UndirectedGraph(5)
            for i, (u, v) in enumerate(pairs):
                if mask & (1 << i):
                    g.add_edge(u, v)
            with self.subTest(mask=mask):
                self.assert_decomposition(g)

    def test_seeded_loopless_multigraphs(self):
        rng = random.Random(20261217)
        for case in range(100):
            g = UndirectedGraph(rng.randint(2, 6))
            for _ in range(rng.randrange(15)):
                u, v = rng.sample(g.vertices(), 2)
                g.add_edge(u, v, rng.randint(-5, 5))
            with self.subTest(case=case):
                self.assert_decomposition(g)
