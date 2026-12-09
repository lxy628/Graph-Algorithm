import itertools
import random
import unittest

from graphlib_course import DirectedGraph, Hamiltonian, Path, UndirectedGraph


def brute_hamilton(g, *, start=None, cycle=False):
    vertices = g.vertices()
    if not vertices:
        return False
    counts = {}
    for e in g.edges():
        key = tuple(sorted((e.u, e.v)))
        counts[key] = counts.get(key, 0) + 1
    for order in itertools.permutations(vertices):
        if start is not None and order[0] != start:
            continue
        if any(tuple(sorted((u, v))) not in counts for u, v in zip(order, order[1:])):
            continue
        if not cycle:
            return True
        if len(order) == 1 and counts.get((order[0], order[0]), 0):
            return True
        if len(order) == 2 and counts.get(tuple(sorted(order)), 0) >= 2:
            return True
        if len(order) >= 3 and tuple(sorted((order[-1], order[0]))) in counts:
            return True
    return False


class HamiltonianTests(unittest.TestCase):
    def assert_valid(self, g, result, *, cycle=False, start=None):
        self.assertIsNotNone(result)
        vertices = result.vertices[:-1] if cycle else result.vertices
        self.assertEqual(set(vertices), set(g.vertices()))
        self.assertEqual(len(vertices), g.order)
        self.assertEqual(len(set(result.edge_ids)), len(result.edge_ids))
        self.assertEqual(result.length, g.order if cycle else g.order - 1)
        if cycle:
            self.assertEqual(result.vertices[0], result.vertices[-1])
        if start is not None:
            self.assertEqual(result.vertices[0], start)
        for u, v, eid in zip(result.vertices, result.vertices[1:], result.edge_ids):
            e = g.edge(eid)
            self.assertEqual({u, v}, {e.u, e.v})

    def test_empty_singleton_and_loop_conventions(self):
        empty = Hamiltonian(UndirectedGraph())
        self.assertIsNone(empty.path())
        self.assertIsNone(empty.cycle())
        g = UndirectedGraph(1)
        h = Hamiltonian(g)
        self.assertEqual(h.path(), Path((1,), ()))
        self.assertIsNone(h.cycle())
        eid = g.add_edge(1, 1)
        self.assertEqual(h.cycle(), Path((1, 1), (eid,)))

    def test_two_vertices_need_distinct_cycle_edges(self):
        g = UndirectedGraph(2)
        a = g.add_edge(2, 1)
        h = Hamiltonian(g)
        self.assertEqual(h.path(), Path((1, 2), (a,)))
        self.assertIsNone(h.cycle())
        b = g.add_edge(1, 2)
        self.assertEqual(h.cycle(), Path((1, 2, 1), (a, b)))
        self.assert_valid(g, h.cycle(2), cycle=True, start=2)

    def test_search_must_try_multiple_start_vertices(self):
        g = UndirectedGraph(3)
        g.add_edge(1, 2)
        g.add_edge(1, 3)
        h = Hamiltonian(g)
        self.assertIsNone(h.path(1))
        self.assertEqual(h.path(), Path((2, 1, 3), (1, 2)))
        self.assertIsNone(h.cycle())

    def test_star_with_no_path_and_disconnected_graph(self):
        g = UndirectedGraph(4)
        for v in (2, 3, 4):
            g.add_edge(1, v)
        self.assertIsNone(Hamiltonian(g).path())
        self.assertIsNone(Hamiltonian(g).cycle())
        g.remove_edge(3)
        self.assertIsNone(Hamiltonian(g).path())

    def test_backtracking_not_just_greedy(self):
        g = UndirectedGraph(5)
        # Starting 1->2 cannot cover the other branch and the leaf 5.
        for u, v in ((1, 2), (1, 3), (3, 4), (4, 2), (2, 5)):
            g.add_edge(u, v)
        h = Hamiltonian(g)
        self.assertEqual(h.path(1), Path((1, 3, 4, 2, 5), (2, 3, 4, 5)))
        self.assertIsNone(h.cycle())
        g.add_edge(5, 1)
        self.assertEqual(h.cycle(1), Path((1, 3, 4, 2, 5, 1), (2, 3, 4, 5, 6)))

    def test_sparse_labels_weights_and_repeat_calls(self):
        g = UndirectedGraph()
        for v in (30, 4, 9):
            g.add_vertex(v)
        for u, v, w in ((30, 4, -9), (4, 9, 0), (9, 30, 100)):
            g.add_edge(u, v, w)
        h = Hamiltonian(g)
        before = (g.vertices(), g.edges(), g.adjacency_list())
        old = h.cycle()
        self.assertEqual(old, h.cycle())
        self.assert_valid(g, old, cycle=True)
        self.assertEqual(h.path(9).vertices, (9, 4, 30))
        self.assertEqual(before, (g.vertices(), g.edges(), g.adjacency_list()))
        g.remove_edge(3)
        self.assertIsNone(h.cycle())
        self.assertEqual(old.length, 3)

    def test_directed_and_invalid_starts(self):
        with self.assertRaises(ValueError):
            Hamiltonian(DirectedGraph(2))
        for method in (Hamiltonian(UndirectedGraph(2)).path, Hamiltonian(UndirectedGraph(2)).cycle):
            for invalid in (0, 99, True, '1'):
                with self.assertRaises(KeyError):
                    method(invalid)

    def test_long_successful_path_uses_no_python_recursion(self):
        g = UndirectedGraph(1500)
        for v in range(1, 1500):
            g.add_edge(v, v + 1)
        self.assert_valid(g, Hamiltonian(g).path(1), start=1)

    def test_all_four_vertex_graphs_against_permutations(self):
        pairs = tuple(itertools.combinations(range(1, 5), 2))
        for mask in range(1 << len(pairs)):
            g = UndirectedGraph(4)
            for i, (u, v) in enumerate(pairs):
                if mask & (1 << i):
                    g.add_edge(u, v)
            for start in (None, *g.vertices()):
                for cycle in (False, True):
                    expected = brute_hamilton(g, start=start, cycle=cycle)
                    result = Hamiltonian(g).cycle(start) if cycle else Hamiltonian(g).path(start)
                    with self.subTest(mask=mask, start=start, cycle=cycle):
                        self.assertEqual(result is not None, expected)
                        if expected:
                            self.assert_valid(g, result, cycle=cycle, start=start)

    def test_seeded_multigraphs_against_permutations(self):
        rng = random.Random(20261216)
        for case in range(100):
            g = UndirectedGraph(rng.randint(1, 6))
            for _ in range(rng.randrange(15)):
                g.add_edge(rng.randint(1, g.order), rng.randint(1, g.order), rng.randint(-5, 5))
            start = rng.choice((None, *g.vertices()))
            for cycle in (False, True):
                expected = brute_hamilton(g, start=start, cycle=cycle)
                result = Hamiltonian(g).cycle(start) if cycle else Hamiltonian(g).path(start)
                with self.subTest(case=case, cycle=cycle):
                    self.assertEqual(result is not None, expected)
                    if expected:
                        self.assert_valid(g, result, cycle=cycle, start=start)
