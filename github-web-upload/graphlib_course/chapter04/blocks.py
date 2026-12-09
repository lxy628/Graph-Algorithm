"""DFSBlk (4.1): vertex-biconnected blocks and their block-cut forest."""
from __future__ import annotations

from dataclasses import dataclass

from ..graph import Graph, UndirectedGraph


@dataclass(frozen=True)
class Block:
    """One maximal connected subgraph without a cut vertex; IDs refer to the input."""

    vertices: tuple[int, ...]
    edge_ids: tuple[int, ...]


@dataclass(frozen=True)
class BlockResult:
    """Blocks in DFS completion order and the discovery/low certificate."""

    blocks: tuple[Block, ...]
    articulation_points: tuple[int, ...]
    discovery: dict[int, int]
    low: dict[int, int]


@dataclass(frozen=True)
class BlockCutResult:
    """Independent block-cut forest and maps distinguishing its two node types.

    block_nodes maps zero-based block index to forest vertex ID; cut_nodes maps
    original cut vertex ID to forest vertex ID. Block records preserve source IDs.
    """

    graph: UndirectedGraph
    blocks: tuple[Block, ...]
    block_nodes: dict[int, int]
    cut_nodes: dict[int, int]


class BlockDecomposition:
    """Undirected loopless block decomposition, including parallels and isolated points.

    Bridges form two-vertex blocks; an isolated vertex forms a singleton block.
    Self-loops raise ValueError: their assignment to maximal vertex blocks is
    ambiguous at articulation points. Input graphs are never changed.
    """

    def __init__(self, graph: Graph) -> None:
        if graph.directed:
            raise ValueError('BlockDecomposition requires an undirected graph')
        self.graph = graph

    def decompose(self) -> BlockResult:
        """Iterative low-link DFS with an edge stack; O(n+m) time and space."""
        edges = self.graph.edges()
        if any(e.u == e.v for e in edges):
            raise ValueError('block decomposition requires a loopless graph')
        edge_map = {e.id: e for e in edges}
        adj = self.graph.adjacency_list()
        discovery, low = {}, {}
        parent, parent_edge = dict.fromkeys(adj), dict.fromkeys(adj)
        children = dict.fromkeys(adj, 0)
        memberships = {v: {} for v in adj}
        edge_blocks = {}
        pending = []
        cuts = set()
        block_count = 0
        for root in adj:
            if root in discovery:
                continue
            discovery[root] = low[root] = len(discovery) + 1
            if not adj[root]:
                memberships[root][block_count] = None
                block_count += 1
                continue
            stack = [(root, iter(adj[root]))]
            while stack:
                u, iterator = stack[-1]
                entry = next(iterator, None)
                if entry is not None:
                    v, eid, _ = entry
                    if eid == parent_edge[u]:
                        continue
                    if v not in discovery:
                        pending.append(eid)
                        parent[v], parent_edge[v] = u, eid
                        children[u] += 1
                        discovery[v] = low[v] = len(discovery) + 1
                        stack.append((v, iter(adj[v])))
                    elif discovery[v] < discovery[u]:
                        pending.append(eid)
                        low[u] = min(low[u], discovery[v])
                    continue
                stack.pop()
                p = parent[u]
                if p is None:
                    if children[u] > 1:
                        cuts.add(u)
                    continue
                low[p] = min(low[p], low[u])
                if low[u] >= discovery[p]:
                    if parent[p] is not None:
                        cuts.add(p)
                    while True:
                        eid = pending.pop()
                        edge_blocks[eid] = block_count
                        e = edge_map[eid]
                        memberships[e.u][block_count] = None
                        memberships[e.v][block_count] = None
                        if eid == parent_edge[u]:
                            break
                    block_count += 1
        # Two linear passes preserve source insertion order without per-block sorting.
        block_vertices = [[] for _ in range(block_count)]
        block_edges = [[] for _ in range(block_count)]
        for v in adj:
            for index in memberships[v]:
                block_vertices[index].append(v)
        for e in edges:
            block_edges[edge_blocks[e.id]].append(e.id)
        blocks = tuple(Block(tuple(vs), tuple(es)) for vs, es in zip(block_vertices, block_edges))
        return BlockResult(blocks, tuple(v for v in adj if v in cuts), discovery, low)

    def blocks(self) -> tuple[Block, ...]:
        """Return block descriptors; a fresh decomposition on each call."""
        return self.decompose().blocks

    def block_cut_graph(self) -> BlockCutResult:
        """Return the bipartite incidence forest of blocks and cut vertices; O(n+m)."""
        result = self.decompose()
        forest = UndirectedGraph(len(result.blocks))
        block_nodes = {i: i + 1 for i in range(len(result.blocks))}
        cut_nodes = {v: forest.add_vertex() for v in result.articulation_points}
        for i, block in enumerate(result.blocks):
            for v in block.vertices:
                if v in cut_nodes:
                    forest.add_edge(block_nodes[i], cut_nodes[v])
        return BlockCutResult(forest, result.blocks, block_nodes, cut_nodes)
