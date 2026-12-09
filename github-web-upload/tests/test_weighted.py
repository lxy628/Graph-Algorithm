import itertools
import random
import unittest
from heapq import heappop, heappush
from math import inf

from graphlib_course import DirectedGraph, UndirectedGraph
from graphlib_course.chapter06 import MST, Postman, ShortestPaths, WeightedMatching
from graphlib_course.errors import NegativeCycleError
from tests.oracles import components


def brute_forest_weight(g):
    vertices = g.vertices()
    es = [(e.id,e.u,e.v) for e in g.edges()]
    target = components(vertices,es)
    count = len(vertices) - len(target)
    return min(sum(e.weight for e in chosen) for chosen in itertools.combinations(g.edges(),count)
               if components(vertices,[(e.id,e.u,e.v) for e in chosen]) == target)


def brute_perfect_weight(g):
    costs=[]
    for chosen in itertools.combinations(g.edges(),g.order//2):
        vs=[v for e in chosen for v in (e.u,e.v)]
        if len(vs)==g.order and len(set(vs))==g.order:
            costs.append(sum(e.weight for e in chosen))
    return min(costs,default=None)


def brute_postman(g, start):
    edges=g.edges()
    full=(1<<len(edges))-1
    costs={(start,0):0}
    heap=[(0,start,0)]
    while heap:
        cost,u,mask=heappop(heap)
        if cost!=costs[u,mask]:
            continue
        if u==start and mask==full:
            return cost
        for i,e in enumerate(edges):
            if u not in (e.u,e.v):
                continue
            v=e.v if e.u==u else e.u
            state=(v,mask|(1<<i))
            candidate=cost+e.weight
            if candidate<costs.get(state,inf):
                costs[state]=candidate
                heappush(heap,(candidate,*state))
    return None


class WeightedTests(unittest.TestCase):
    def test_shortest_paths_parallel_zero_sparse_and_unreachable(self):
        g=DirectedGraph(5)
        for u,v,w in ((1,2,8),(1,2,2),(2,3,0),(1,3,7),(3,4,1)):
            g.add_edge(u,v,w)
        for method in (ShortestPaths(g).dijkstra,ShortestPaths(g).bellman_ford):
            result=method(1)
            self.assertEqual(result.distances,{1:0,2:2,3:2,4:3,5:inf})
            self.assertEqual(result.path_to(4).edge_ids,(2,3,5))
            self.assertIsNone(result.path_to(5))
        floyd=ShortestPaths(g).floyd_warshall()
        self.assertEqual(floyd.path(1,4).edge_ids,(2,3,5))
        self.assertEqual(floyd.path(1,1).length,0)
        self.assertIsNone(floyd.path(5,1))

    def test_negative_edges_cycles_and_reachability(self):
        g=DirectedGraph(4)
        g.add_edge(1,2,-2)
        g.add_edge(2,3,1)
        self.assertEqual(ShortestPaths(g).bellman_ford(1).distances[3],-1)
        with self.assertRaises(ValueError):
            ShortestPaths(g).dijkstra(1)
        g.add_edge(4,4,-1)
        self.assertEqual(ShortestPaths(g).bellman_ford(1).distances[4],inf)
        with self.assertRaises(NegativeCycleError):
            ShortestPaths(g).floyd_warshall()
        g.add_edge(3,4,0)
        with self.assertRaises(NegativeCycleError):
            ShortestPaths(g).bellman_ford(1)
        u=UndirectedGraph(2)
        u.add_edge(1,2,-1)
        with self.assertRaises(NegativeCycleError):
            ShortestPaths(u).bellman_ford(1)

    def test_seeded_shortest_paths_crosscheck_and_valid_paths(self):
        rng=random.Random(20261221)
        for directed in (False,True):
            for _ in range(70):
                g=DirectedGraph(6) if directed else UndirectedGraph(6)
                for _ in range(rng.randrange(15)):
                    g.add_edge(rng.randint(1,6),rng.randint(1,6),rng.randrange(10))
                floyd=ShortestPaths(g).floyd_warshall()
                for source in g.vertices():
                    dijkstra=ShortestPaths(g).dijkstra(source)
                    bellman=ShortestPaths(g).bellman_ford(source)
                    self.assertEqual(dijkstra.distances,floyd.distances[source])
                    self.assertEqual(bellman.distances,dijkstra.distances)
                    for target in g.vertices():
                        for path in (dijkstra.path_to(target),floyd.path(source,target)):
                            if path is not None:
                                self.assertEqual(sum(g.edge(e).weight for e in path.edge_ids),dijkstra.distances[target])
                                for u,v,eid in zip(path.vertices,path.vertices[1:],path.edge_ids):
                                    e=g.edge(eid)
                                    self.assertEqual((e.u,e.v),(u,v)) if directed else self.assertEqual({e.u,e.v},{u,v})

    def test_mst_against_enumeration(self):
        rng=random.Random(20261222)
        for _ in range(120):
            g=UndirectedGraph(rng.randint(0,5))
            if g.order:
                for _ in range(rng.randrange(9)):
                    g.add_edge(rng.randint(1,g.order),rng.randint(1,g.order),rng.randint(-6,6))
            expected=brute_forest_weight(g)
            for result in (MST(g).prim(),MST(g).kruskal()):
                self.assertEqual(result.weight,expected)
                self.assertEqual(len(result.edge_ids),g.order-len(result.components))
                self.assertEqual(components(g.vertices(),[(e.id,e.u,e.v) for e in g.edges() if e.id in result.edge_ids]),
                                 {frozenset(part) for part in result.components})

    def test_weighted_perfect_matching_against_enumeration(self):
        rng=random.Random(20261223)
        for _ in range(100):
            g=UndirectedGraph(rng.choice((0,2,4,6)))
            if g.order:
                for _ in range(rng.randrange(13)):
                    g.add_edge(rng.randint(1,g.order),rng.randint(1,g.order),rng.randint(-5,8))
            expected=brute_perfect_weight(g)
            result=WeightedMatching(g).minimum_weight_perfect_matching()
            self.assertEqual(None if result is None else result.weight,expected)
            if result:
                self.assertTrue(result.is_perfect)
        self.assertIsNone(WeightedMatching(UndirectedGraph(3)).minimum_weight_perfect_matching())

    def test_postman_against_covered_edge_state_search(self):
        rng=random.Random(20261224)
        for _ in range(100):
            g=UndirectedGraph(rng.randint(1,4))
            for _ in range(rng.randrange(7)):
                g.add_edge(rng.randint(1,g.order),rng.randint(1,g.order),rng.randrange(5))
            start=next((v for v in g.vertices() if g.degree(v)),1)
            expected=brute_postman(g,start)
            before=g.edges()
            result=Postman(g).edmonds_johnson(start)
            self.assertEqual(None if result is None else result.weight,expected)
            if result is not None:
                self.assertEqual(result.tour.vertices[0],result.tour.vertices[-1])
                self.assertEqual(set(result.tour.edge_ids),{e.id for e in g.edges()})
                self.assertEqual(result.tour.length,g.size+len(result.duplicated_edges))
            self.assertEqual(g.edges(),before)

    def test_boundaries_and_preconditions(self):
        self.assertEqual(Postman(UndirectedGraph()).edmonds_johnson().tour.vertices,())
        with self.assertRaises(ValueError):
            MST(DirectedGraph())
        with self.assertRaises(ValueError):
            MST(UndirectedGraph(2)).prim(require_connected=True)
        g=UndirectedGraph(2)
        g.add_edge(1,2,-2)
        with self.assertRaises(ValueError):
            Postman(g).edmonds_johnson()
        with self.assertRaises(KeyError):
            ShortestPaths(g).dijkstra(True)
