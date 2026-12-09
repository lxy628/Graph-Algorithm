import random
import unittest
from functools import lru_cache

from graphlib_course import DirectedGraph, Eulerian, Path, UndirectedGraph
from tests.oracles import components


def brute_euler(g, *, circuit=False):
    """Enumerate (current vertex, used-edge mask); no parity/connectivity shortcut."""
    edges = g.edges()
    if not edges:
        return True
    full = (1 << len(edges)) - 1
    for start in g.vertices():
        @lru_cache(None)
        def search(u, mask):
            if mask == full:
                return u == start if circuit else True
            for i, e in enumerate(edges):
                if not mask & (1 << i) and u in (e.u, e.v):
                    v = e.v if e.u == u else e.u
                    if search(v, mask | (1 << i)):
                        return True
            return False
        if search(start, 0):
            return True
    return False


class EulerianTests(unittest.TestCase):
    def assert_valid(self, g, trail, *, circuit=False):
        self.assertIsNotNone(trail)
        self.assertEqual(trail.length, g.size)
        self.assertEqual(set(trail.edge_ids), {e.id for e in g.edges()})
        self.assertEqual(len(set(trail.edge_ids)), g.size)
        self.assertEqual(len(trail.vertices), g.size + 1 if g.order else 0)
        for u, v, eid in zip(trail.vertices, trail.vertices[1:], trail.edge_ids):
            e = g.edge(eid)
            self.assertEqual({u, v}, {e.u, e.v})
        if circuit and trail.vertices:
            self.assertEqual(trail.vertices[0], trail.vertices[-1])

    def assert_fleury_avoids_bridges(self, g, trail):
        residual = [(e.id, e.u, e.v) for e in g.edges()]
        for current, eid in zip(trail.vertices, trail.edge_ids):
            candidates = [i for i, u, v in residual if current in (u, v)]
            before = len(components(g.vertices(), residual))
            nonbridges = [i for i in candidates if len(components(
                g.vertices(), [e for e in residual if e[0] != i])) == before]
            if nonbridges:
                self.assertIn(eid, nonbridges)
            residual = [e for e in residual if e[0] != eid]

    def test_empty_vertices_and_edgeless_graph(self):
        for n in (0, 1, 4):
            euler = Eulerian(UndirectedGraph(n))
            self.assertTrue(euler.has_trail())
            self.assertTrue(euler.has_circuit())
            for method in (euler.fleury, euler.hierholzer):
                expected = Path((1,), ()) if n else Path((), ())
                self.assertEqual(method(), expected)
                self.assertEqual(method(circuit=True), expected)
                if n:
                    self.assertEqual(method(n), Path((n,), ()))

    def test_open_trail_and_start_rules(self):
        g = UndirectedGraph(4)
        g.add_edge(1, 2)
        g.add_edge(2, 3)
        euler = Eulerian(g)
        self.assertEqual(euler.status().odd_vertices, (1, 3))
        self.assertEqual(euler.status().active_vertices, (1, 2, 3))
        for method in (euler.fleury, euler.hierholzer):
            self.assertEqual(method(), Path((1, 2, 3), (1, 2)))
            self.assertEqual(method(3), Path((3, 2, 1), (2, 1)))
            self.assertIsNone(method(circuit=True))
            with self.assertRaises(ValueError):
                method(2)
            with self.assertRaises(ValueError):
                method(4)

    def test_circuit_start_and_isolated_vertices(self):
        g = UndirectedGraph(4)
        for u, v in ((2, 3), (3, 4), (4, 2)):
            g.add_edge(u, v)
        euler = Eulerian(g)
        self.assertTrue(euler.has_circuit())
        for method in (euler.fleury, euler.hierholzer):
            trail = method(3, circuit=True)
            self.assertEqual(trail.vertices[0], 3)
            self.assert_valid(g, trail, circuit=True)
            with self.assertRaises(ValueError):
                method(1)

    def test_disconnected_support_and_four_odd_vertices(self):
        disconnected = UndirectedGraph(2)
        disconnected.add_edge(1, 1)
        disconnected.add_edge(2, 2)
        star = UndirectedGraph(4)
        for v in (2, 3, 4):
            star.add_edge(1, v)
        for g in (disconnected, star):
            euler = Eulerian(g)
            self.assertFalse(euler.has_trail())
            self.assertFalse(euler.has_circuit())
            self.assertIsNone(euler.fleury())
            self.assertIsNone(euler.hierholzer())

    def test_loops_parallel_edges_and_sparse_edge_ids(self):
        g = UndirectedGraph(2)
        removed = g.add_edge(1, 2)
        g.remove_edge(removed)
        for u, v, w in ((1, 1, -2), (1, 2, 0), (2, 1, 5), (2, 2, -7)):
            g.add_edge(u, v, w)
        for method in (Eulerian(g).fleury, Eulerian(g).hierholzer):
            self.assert_valid(g, method(circuit=True), circuit=True)
        one = UndirectedGraph(1)
        eid = one.add_edge(1, 1)
        self.assertEqual(Eulerian(one).fleury(), Path((1, 1), (eid,)))
        self.assertEqual(Eulerian(one).hierholzer(), Path((1, 1), (eid,)))

    def test_fleury_bridge_is_not_taken_too_soon(self):
        g = UndirectedGraph(4)
        bridge = g.add_edge(1, 4)  # Deliberately first in the adjacency list.
        for u, v in ((1, 2), (2, 3), (3, 1)):
            g.add_edge(u, v)
        trail = Eulerian(g).fleury(1)
        self.assert_valid(g, trail)
        self.assertEqual(trail.edge_ids[-1], bridge)
        self.assert_fleury_avoids_bridges(g, trail)

    def test_textbook_euler_trail(self):
        # P40/P42, figures 3.10/3.11: edges numbered as in the book.
        g = UndirectedGraph(6)
        for u, v in ((1, 2), (2, 3), (3, 4), (4, 2), (2, 5), (5, 6), (6, 1), (1, 5)):
            g.add_edge(u, v)
        expected = Path((1, 2, 3, 4, 2, 5, 6, 1, 5), tuple(range(1, 9)))
        self.assertEqual(Eulerian(g).fleury(), expected)
        self.assertEqual(Eulerian(g).hierholzer(), expected)

    def test_snapshots_sparse_vertices_and_repeat_calls(self):
        g = UndirectedGraph()
        for v in (10, 4, 20):
            g.add_vertex(v)
        g.add_edge(4, 20)
        euler = Eulerian(g)
        before = (g.vertices(), g.edges(), g.adjacency_list())
        old = euler.hierholzer()
        self.assertEqual(old, euler.fleury())
        self.assertEqual(old, euler.hierholzer())
        self.assertEqual(before, (g.vertices(), g.edges(), g.adjacency_list()))
        g.add_edge(20, 4)
        self.assertEqual(old.length, 1)
        self.assertEqual(euler.hierholzer().length, 2)

    def test_invalid_start_and_direction(self):
        with self.assertRaises(ValueError):
            Eulerian(DirectedGraph())
        for g in (UndirectedGraph(), UndirectedGraph(1)):
            for method in (Eulerian(g).fleury, Eulerian(g).hierholzer):
                for invalid in (0, 7, True, '1'):
                    with self.assertRaises(KeyError):
                        method(invalid)
                with self.assertRaises(TypeError):
                    method(circuit=1)

    def test_hierholzer_long_chain_and_many_loops(self):
        g = UndirectedGraph(3000)
        for v in range(1, 3000):
            g.add_edge(v, v + 1)
        self.assert_valid(g, Eulerian(g).hierholzer())
        loops = UndirectedGraph(1)
        for _ in range(6000):
            loops.add_edge(1, 1)
        self.assert_valid(loops, Eulerian(loops).hierholzer(), circuit=True)

    def test_seeded_against_edge_mask_enumeration(self):
        rng = random.Random(20261214)
        for case in range(180):
            g = UndirectedGraph(rng.randint(1, 5))
            for _ in range(rng.randrange(8)):
                g.add_edge(rng.randint(1, g.order), rng.randint(1, g.order), rng.randint(-5, 5))
            euler = Eulerian(g)
            expected_trail, expected_circuit = brute_euler(g), brute_euler(g, circuit=True)
            with self.subTest(case=case):
                self.assertEqual(euler.has_trail(), expected_trail)
                self.assertEqual(euler.has_circuit(), expected_circuit)
                for method in (euler.fleury, euler.hierholzer):
                    for circuit, exists in ((False, expected_trail), (True, expected_circuit)):
                        result = method(circuit=circuit)
                        if exists:
                            self.assert_valid(g, result, circuit=circuit)
                        else:
                            self.assertIsNone(result)

    def test_seeded_walks_and_residual_fleury_rule(self):
        rng = random.Random(20261215)
        for case in range(150):
            g = UndirectedGraph(rng.randint(1, 7))
            current = rng.randint(1, g.order)
            start = current
            for _ in range(rng.randint(1, 16)):
                neighbor = rng.randint(1, g.order)
                g.add_edge(current, neighbor, rng.randint(-5, 5))
                current = neighbor
            before = (g.vertices(), g.edges(), g.adjacency_list())
            with self.subTest(case=case):
                fleury = Eulerian(g).fleury(start)
                self.assert_valid(g, fleury)
                self.assert_fleury_avoids_bridges(g, fleury)
                self.assert_valid(g, Eulerian(g).hierholzer(start))
                self.assertEqual(before, (g.vertices(), g.edges(), g.adjacency_list()))
