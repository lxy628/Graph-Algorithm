"""DMP fragment embedding, general-graph extension, duals and supplementary five coloring."""
from __future__ import annotations

from collections import deque
from dataclasses import dataclass

from ..graph import Edge, Graph, UndirectedGraph
from ..chapter02 import Connectivity, Path
from ..chapter04.blocks import BlockDecomposition
from ..chapter09 import ColoringResult

Dart = tuple[int, int]


@dataclass(frozen=True)
class Face:
    """Boundary walks; the outer face may have one boundary per connected component."""

    boundaries: tuple[Path, ...]


@dataclass(frozen=True)
class PlanarEmbedding:
    """Combinatorial planar embedding snapshot; rotation darts are (edge ID, endpoint side 0/1).

    Side 0 leaves Edge.u and side 1 leaves Edge.v, even for self-loops. Faces are
    numbered from zero; face zero is the outer face, combining disconnected boundaries.
    """

    graph: Graph
    rotation: dict[int, tuple[Dart, ...]]
    faces: tuple[Face, ...]
    edge_faces: dict[int, tuple[int, int]]

    def dual_graph(self) -> UndirectedGraph:
        """One vertex 1..f per face; preserve edge IDs/weights, including dual loops/parallels."""
        dual = UndirectedGraph(len(self.faces))
        for edge in self.graph.edges():
            a,b = self.edge_faces[edge.id]
            dual._insert(Edge(edge.id,a+1,b+1,edge.weight))
        return dual

    def face_coloring(self) -> ColoringResult:
        """Five-color distinct adjacent faces via the simple dual; same-face bridge loops ignored."""
        dual = _simple_projection(self.dual_graph())
        result = PlanarColoring(dual).five_color()
        if result is None:
            raise RuntimeError('a planar embedding must have a planar dual')
        return ColoringResult({v-1:color for v,color in result.colors.items()},result.color_count)


@dataclass(frozen=True)
class PlanarityResult:
    """DMP decision plus a complete embedding when planar; no unsupported obstruction claim."""

    is_planar: bool
    embedding: PlanarEmbedding | None


def _simple_projection(graph: Graph) -> UndirectedGraph:
    projection = UndirectedGraph()
    for v in graph.vertices():
        projection.add_vertex(v)
    seen = set()
    for e in graph.edges():
        key = frozenset((e.u,e.v))
        if e.u != e.v and key not in seen:
            seen.add(key)
            projection._insert(e)
    return projection


def _initial_cycle(graph: Graph) -> list[int]:
    adj = graph.adjacency_list()
    root = graph.vertices()[0]
    parent,active = {root:None},{root}
    stack = [(root,iter(adj[root]))]
    while stack:
        u,iterator = stack[-1]
        entry = next(iterator,None)
        if entry is None:
            active.remove(u)
            stack.pop()
            continue
        v = entry[0]
        if v == parent[u]:
            continue
        if v in active:
            path = [u]
            while path[-1] != v:
                path.append(parent[path[-1]])
            return list(reversed(path))
        if v not in parent:
            parent[v] = u
            active.add(v)
            stack.append((v,iter(adj[v])))
    raise RuntimeError('a nontrivial biconnected block must contain a cycle')


def _dmp_block(graph: Graph) -> dict[int, tuple[int, ...]] | None:
    """DMP 10.1 on one simple block: admissible faces, forced fragments, path insertion."""
    vertices = graph.vertices()
    if graph.size == 0:
        return {v:() for v in vertices}
    if len(vertices) == 2:
        u,v = vertices
        return {u:(v,),v:(u,)}
    cycle = _initial_cycle(graph)
    faces = [cycle,list(reversed(cycle))]
    embedded = set(cycle)
    embedded_edges = {frozenset((u,v)) for u,v in zip(cycle,cycle[1:]+cycle[:1])}
    adj = {v:tuple(graph.neighbors(v)) for v in vertices}
    while len(embedded_edges) < graph.size:
        fragments = []
        for edge in graph.edges():
            key = frozenset((edge.u,edge.v))
            if edge.u in embedded and edge.v in embedded and key not in embedded_edges:
                fragments.append(((edge.u,edge.v),None))
        unseen = set(vertices) - embedded
        for root in vertices:
            if root not in unseen:
                continue
            unseen.remove(root)
            component,attachments = {root},{}
            queue = [root]
            for u in queue:
                for v in adj[u]:
                    if v in embedded:
                        attachments[v] = None
                    elif v in unseen:
                        unseen.remove(v)
                        component.add(v)
                        queue.append(v)
            fragments.append((tuple(attachments),component))
        face_sets = [set(face) for face in faces]
        choices = []
        for attachment,component in fragments:
            allowed = [i for i,face in enumerate(face_sets) if set(attachment) <= face]
            if not allowed:
                return None
            choices.append((attachment,component,allowed))
        if not choices:
            raise RuntimeError('unembedded edges must belong to a fragment')
        attachment,component,allowed = next((item for item in choices if len(item[2])==1),choices[0])
        if len(attachment) < 2:
            raise RuntimeError('block fragment must have two distinct attachment vertices')
        if component is None:
            path = list(attachment)
        else:
            source = attachment[0]
            attachment_set = set(attachment)
            parent,queue = {source:None},deque([source])
            target = None
            while queue and target is None:
                u = queue.popleft()
                for v in adj[u]:
                    if v in parent or (v not in component and (u == source or v not in attachment_set)):
                        continue
                    parent[v] = u
                    if v in attachment_set:
                        target = v
                        break
                    queue.append(v)
            if target is None:
                raise RuntimeError('fragment attachment path missing')
            path = [target]
            while path[-1] != source:
                path.append(parent[path[-1]])
            path.reverse()
        u,v = path[0],path[-1]
        face_index = allowed[0]
        face = faces[face_index]
        offset = face.index(u)
        face = face[offset:] + face[:offset]
        split = face.index(v)
        faces[face_index] = face[:split+1] + list(reversed(path[1:-1]))
        faces.append(face[split:]+[u]+path[1:-1])
        embedded.update(path)
        embedded_edges.update(frozenset((a,b)) for a,b in zip(path,path[1:]))
    successor = {v:{} for v in vertices}
    for face in faces:
        for i,v in enumerate(face):
            successor[v][face[i-1]] = face[(i+1)%len(face)]
    rotation = {}
    for v in vertices:
        first = next(iter(successor[v]))
        ordered,current = [],first
        while not ordered or current != first:
            ordered.append(current)
            current = successor[v][current]
        if len(ordered) != len(adj[v]):
            raise RuntimeError('DMP face rotation invariant violated')
        rotation[v] = tuple(ordered)
    return rotation


def _embedding(graph: Graph, rotation: dict[int, tuple[Dart, ...]]) -> PlanarEmbedding:
    edges = {e.id:e for e in graph.edges()}
    position = {v:{dart:i for i,dart in enumerate(darts)} for v,darts in rotation.items()}
    seen,raw = set(),[]
    for darts in rotation.values():
        for first in darts:
            if first in seen:
                continue
            current,vertices,edge_ids,walk = first,[],[],[]
            while current not in seen:
                seen.add(current)
                walk.append(current)
                eid,side = current
                edge = edges[eid]
                u,v = (edge.u,edge.v) if side == 0 else (edge.v,edge.u)
                vertices.append(u)
                edge_ids.append(eid)
                twin = (eid,1-side)
                current = rotation[v][(position[v][twin]+1)%len(rotation[v])]
            if current != first:
                raise RuntimeError('face walk failed to close at its first dart')
            vertices.append(vertices[0])
            raw.append((Path(tuple(vertices),tuple(edge_ids)),walk))
    components = Connectivity(graph).connected_components()
    component_of = {v:i for i,part in enumerate(components) for v in part}
    outer,inner,outer_components,dart_face = [],[],set(),{}
    for boundary,walk in raw:
        component = component_of[boundary.vertices[0]]
        if component not in outer_components:
            outer_components.add(component)
            outer.append(boundary)
            face_id = 0
        else:
            inner.append(Face((boundary,)))
            face_id = len(inner)
        for dart in walk:
            dart_face[dart] = face_id
    for v in graph.vertices():
        if not rotation[v]:
            outer.append(Path((v,),()))
    faces = (Face(tuple(outer)),*inner)
    if graph.order - graph.size + len(faces) != len(components) + 1:
        raise RuntimeError('embedding violates the planar Euler characteristic')
    edge_faces = {eid:(dart_face[eid,0],dart_face[eid,1]) for eid in edges}
    return PlanarEmbedding(graph.copy(),rotation,faces,edge_faces)


class Planarity:
    """General DMP planarity testing, including cut vertices, disconnected graphs, loops/parallels."""

    def __init__(self, graph: Graph) -> None:
        if graph.directed:
            raise ValueError('Planarity requires an undirected graph')
        self.graph = graph

    def dmp(self) -> PlanarityResult:
        """Project to simple blocks, run fragment DMP, join block rotations and restore extra edges."""
        simple = _simple_projection(self.graph)
        rotation_neighbors = {v:[] for v in simple.vertices()}
        for block in BlockDecomposition(simple).blocks():
            subgraph = simple._select(block.vertices,block.edge_ids)
            result = _dmp_block(subgraph)
            if result is None:
                return PlanarityResult(False,None)
            for v,neighbors in result.items():
                rotation_neighbors[v].extend(neighbors)
        parallels,loops = {},{v:[] for v in simple.vertices()}
        for edge in self.graph.edges():
            if edge.u == edge.v:
                loops[edge.u].extend(((edge.id,0),(edge.id,1)))
            else:
                key = tuple(sorted((edge.u,edge.v)))
                parallels.setdefault(key,[]).append(edge)
        rotation = {}
        for v in simple.vertices():
            darts = []
            for neighbor in rotation_neighbors[v]:
                group = parallels[tuple(sorted((v,neighbor)))]
                if v > neighbor:
                    group = reversed(group)
                darts.extend((edge.id,0 if edge.u == v else 1) for edge in group)
            darts.extend(loops[v])
            rotation[v] = tuple(darts)
        return PlanarityResult(True,_embedding(self.graph,rotation))

    def is_planar(self) -> bool:
        """Return the DMP decision; an empty graph is planar."""
        return self.dmp().is_planar

    def planar_embedding(self) -> PlanarEmbedding | None:
        """Return a full combinatorial embedding, or None if nonplanar."""
        return self.dmp().embedding


class PlanarColoring:
    """Supplementary five-color algorithm using planar rotation and Kempe chain swaps."""

    def __init__(self, graph: Graph) -> None:
        if graph.directed:
            raise ValueError('PlanarColoring requires an undirected graph')
        self.graph = graph

    def five_color(self) -> ColoringResult | None:
        """Remove degree<=5 vertices, restore with Kempe swaps; None for nonplanar graphs."""
        if any(e.u == e.v for e in self.graph.edges()):
            raise ValueError('self-loops preclude proper vertex coloring')
        embedding = Planarity(self.graph).planar_embedding()
        if embedding is None:
            return None
        adj = {v:set(self.graph.neighbors(v)) for v in self.graph.vertices()}
        remaining,order = set(adj),[]
        while remaining:
            v = next((v for v in adj if v in remaining and len(adj[v]&remaining)<=5),None)
            if v is None:
                raise RuntimeError('planar graph must contain a vertex of degree <=5')
            order.append(v)
            remaining.remove(v)
        edges = {e.id:e for e in self.graph.edges()}
        colors = {}
        def component(root,a,b):
            seen,queue = {root},[root]
            for u in queue:
                for v in adj[u]:
                    if v in colors and colors[v] in (a,b) and v not in seen:
                        seen.add(v)
                        queue.append(v)
            return seen
        for v in reversed(order):
            forbidden = {colors[u] for u in adj[v] if u in colors}
            available = next((c for c in range(1,6) if c not in forbidden),None)
            if available is not None:
                colors[v] = available
                continue
            neighbors = {}
            for eid,side in embedding.rotation[v]:
                edge = edges[eid]
                u = edge.v if side == 0 else edge.u
                if u in colors:
                    neighbors[u] = None
            around = tuple(neighbors)
            a,b = around[0],around[2]
            chain = component(a,colors[a],colors[b])
            if b in chain:
                a,b = around[1],around[3]
                chain = component(a,colors[a],colors[b])
                if b in chain:
                    raise RuntimeError('planar Kempe separation invariant violated')
            ca,cb = colors[a],colors[b]
            for u in chain:
                colors[u] = cb if colors[u] == ca else ca
            colors[v] = ca
        return ColoringResult(colors,max(colors.values(),default=0))
