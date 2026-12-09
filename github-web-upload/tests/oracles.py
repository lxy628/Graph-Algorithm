"""Small independent test oracles, never used by the library."""
from math import inf


def components(vertices, edges):
    """Component partition by disjoint-set union, ignoring weights."""
    parent = {v: v for v in vertices}

    def root(v):
        while parent[v] != v:
            v = parent[v]
        return v

    for _, u, v in edges:
        parent[root(u)] = root(v)
    result = {}
    for v in vertices:
        result.setdefault(root(v), set()).add(v)
    return {frozenset(part) for part in result.values()}


def hop_matrix(vertices, edges, directed=False):
    """Cubic Floyd recurrence, independent of the library BFS under test."""
    index = {v: i for i, v in enumerate(vertices)}
    matrix = [[0 if u == v else inf for v in vertices] for u in vertices]
    for _, u, v in edges:
        i, j = index[u], index[v]
        matrix[i][j] = min(matrix[i][j], 1)
        if not directed:
            matrix[j][i] = min(matrix[j][i], 1)
    for k in range(len(vertices)):
        for i in range(len(vertices)):
            for j in range(len(vertices)):
                matrix[i][j] = min(matrix[i][j], matrix[i][k] + matrix[k][j])
    return matrix
