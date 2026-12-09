# 第 2 章：连通和遍历

实现：`graphlib_course/chapter02/`；公共导入均可从 `graphlib_course` 获取。版本 0.2.0。无需第三方依赖。所有算法默认不修改输入，调用算法对象的方法时读取当前图，结果是独立快照；没有隐藏缓存。

## 教材与实现对应

| 教材位置（正文 / PDF 页） | 算法 | 实现 | 测试 |
| --- | --- | --- | --- |
| 算法 2.1，P15 / PDF34 | DFS | `Traversal.dfs` | `tests.test_traversal` |
| 算法 2.2，P19 / PDF38 | DFSCV | `Connectivity.cut_structure/articulation_points` | `tests.test_connectivity` |
| P22 / PDF41 的割边判据 | Bridge | `Connectivity.bridges` | `tests.test_connectivity` |
| 算法 2.3，P25 / PDF44 | BFS | `Traversal.bfs` | `tests.test_traversal` |
| 2.1.2 | 连通性、连通分支 | `Connectivity` | `tests.test_connectivity` |
| 2.3 | 最短路、距离矩阵与度量 | `Traversal.shortest_paths`、`GraphMetrics` | `tests.test_traversal/test_metrics` |

已核对扫描件算法 2.1、2.2、2.3。图 2.7–2.8（正文 P20–21 / PDF39–40）的 DFS 顺序、父节点、发现序号和 low 值作为回归用例。本库在教材基本流程上增加了对不连通图、重边、自环和稀疏编号的处理；无向割点/割边算法仍按 DFS low 值判据实现。

## 直接调用示例

```python
from graphlib_course import UndirectedGraph, Traversal, Connectivity, GraphMetrics

g = UndirectedGraph(6)
for u, v in [(1, 2), (2, 3), (1, 4), (2, 4), (3, 4), (2, 5), (5, 6)]:
    g.add_edge(u, v)

t = Traversal(g)
assert t.dfs(1).order == (1, 2, 3, 4, 5, 6)
result = t.shortest_paths(1)
assert result.distances[6] == 3
assert result.path_to(6).vertices == (1, 2, 5, 6)
assert result.path_to(6).edge_ids == (1, 6, 7)
assert t.bfs(1).tree.size == 5
assert Connectivity(g).articulation_points() == (2, 5)
assert Connectivity(g).bridges() == (6, 7)
assert GraphMetrics(g).center() == (2, 5)
```

可运行文件：`bash run.sh examples/chapter02_case.py`。

## 遍历和最短路 API

`Traversal(graph)` 接受有向或无向图。**所有权值都忽略，每条边的路径长度为 1**，包含零权、负权和重边；此处“最短”指最少边数。赋权最短路由第 6 章 `ShortestPaths` 提供。

| 接口 | 返回 |
| --- | --- |
| `dfs(source=None)` | `TraversalResult`，DFS 首次发现顺序、父节点和 DFS 树/森林 |
| `bfs(source=None)` | `TraversalResult`，BFS 发现顺序、父节点和 BFS 树/森林 |
| `shortest_paths(source)` | `ShortestPathResult`，指定源点的最少边数和路径恢复信息 |
| `shortest_path(source, target)` | `Path` 或 None，单源 BFS 后恢复路径 |

指定 `source` 时仅访问从该点可达的顶点；省略或传入 None 时，按顶点插入顺序依次选择未访问点为根，遍历全部森林。有向遍历仅沿出边，森林不是强/弱连通分支划分。邻点按边插入顺序处理，不对编号排序；重边存在时优先使用最早遇到的边。

DFS 使用迭代器栈，保留递归 DFS 的逐层深入顺序，避免 Python 递归深度限制。BFS 入队时标记已发现，避免重复入队。`dfs(...).depth` 是 DFS 树深度，**不是最短距离**；`bfs(source).depth` 才是该源点的最短距离。全森林 BFS 中各根深度均为 0，不代表从某个统一源点出发的距离。

`TraversalResult` 字段：

- `order: tuple[int, ...]`：发现顺序，包含每个访问顶点一次。
- `roots: tuple[int, ...]`：树根顺序。
- `parent: dict[int, int | None]`、`parent_edge: dict[int, int | None]`：父顶点及确切父边 ID。
- `depth: dict[int, int | float]`：各树中的深度；未访问顶点为 `math.inf`。
- `tree: Graph`：只保留访问顶点、根和父边的独立图；保留原边号、权值和方向。森林边数等于访问点数减根数。无向树的 Edge.u/v 不一定是父/子顺序，应以 parent 字典判定。
- `path_to(target)`：从所在树根到 target 的 `Path`；未访问点返回 None。

所有映射都包含原图全部顶点。根及未访问点的 parent、parent_edge 为 None，二者可通过 depth 区分。树的顶点顺序遵循原图插入顺序，不一定等于访问顺序。

`ShortestPathResult` 字段是 `source`、`distances`、`parent`、`parent_edge`，以及 `path_to(target)`。距离包含所有顶点；不可达为 `math.inf`，路径为 None。源点到自身为距离 0、顶点元组 `(source,)`、空边元组。

`Path` 有 `vertices: tuple[int, ...]`、`edge_ids: tuple[int, ...]`、只读 `length`（边数）。有向路径按顶点顺序行进，每个边号对应原图同方向边；无向路径按相邻顶点确定行进方向。

结果类型采用 dataclass；字段不可重新赋值，内部字典和 tree 是可修改的独立快照，并不深度冻结。不要在调用 `path_to` 前自行修改父节点或距离映射。修改结果不会改变原图、另一轮结果；修改原图不会追溯改变旧结果。

## 连通与割点、割边

`Connectivity(graph)` 只接受无向图，有向输入立即抛出 `ValueError`，避免把可达性误认为等价关系。

| 接口 | 返回/含义 |
| --- | --- |
| `connected_components()` | 顶点元组的元组，包括孤立点；各分支按根插入顺序，内部为 BFS 发现顺序 |
| `is_connected()` | 恰有一个非空分支时为 True；空图为 False，单点图为 True |
| `are_connected(u, v)` | 是否有路径，现存顶点与自身总为 True |
| `articulation_points()` | 割点 ID 元组，按顶点插入顺序 |
| `bridges()` | **割边 ID** 元组，按原图边插入顺序；用 `g.edge(id)` 获取完整边 |
| `cut_structure()` | 一次 DFS 返回 `CutResult`，同时提供割点和割边 |

`CutResult` 包含 `articulation_points`、`bridges`、`discovery`、`low`、`parent`、`parent_edge`。发现序号从 1 开始，覆盖所有分支；low 是该 DFS 子树通过至多一条后向边能到达的最小祖先发现序号。对不连通原图，删除顶点/边使**原有分支数量增加**时才计作割点/割边；删除孤立点不构成割点。

DFS 完成子节点 v 的扫描后，将 low[v] 合并到父节点 u：

- DFS 树根有至少两个树孩子时是割点。
- 非根 u 有孩子 v 满足 `low[v] >= discovery[u]` 时是割点。
- 树边 (u,v) 满足 `low[v] > discovery[u]` 时是割边。

扫描邻接边时只跳过确切的 `parent_edge`，不能跳过所有连向父节点的边。第二条平行边必须作为后向边更新 low，因此平行边均不会被误判为割边；自环也不是割边。

多个割点/割边查询可调用一次 `cut_structure()` 后读取字段；单独调用 `articulation_points()` 和 `bridges()` 各进行一次扫描，不缓存结果。

## 距离矩阵、离心率及中心

`GraphMetrics(graph)` 只接受无向图，所有量使用最少边数，忽略权值。

| 接口 | 返回 |
| --- | --- |
| `distance_matrix()` | `(顶点顺序, 二维列表)`；行/列顺序相同，主对角为 0，不可达为 `math.inf` |
| `eccentricity(v)` | 单点离心率，最远顶点的距离 |
| `eccentricities()` | 顶点到离心率的字典 |
| `radius()` / `diameter()` | 最小 / 最大离心率 |
| `center()` | 有限离心率达到半径的全部顶点，按插入顺序 |

非空不连通图中，每个顶点都有不可达点，离心率、半径、直径均为无穷；本库约定其有限中心为空元组 `()`。空图返回空矩阵、空离心率字典和空中心；半径、直径未定义，抛出 `ValueError`。单点图各距离指标为 0，中心为该点；自环不会增加最短距离。

不存在的顶点（含 bool、字符串）及 `shortest_paths(None)` 抛出 `KeyError`。空图允许无源 DFS/BFS，返回空森林；指定任何源点均抛出 `KeyError`。

## 复杂度与验证

| 操作 | 时间 | 额外空间（含输出） |
| --- | --- | --- |
| DFS、BFS、单源最短路、连通分支、两点连通判定 | O(n+m) | O(n+m)，含邻接快照和树 |
| 路径恢复 `path_to` | O(路径边数+1) | 同左 |
| 割点、割边、`cut_structure` | O(n+m) | O(n+m) |
| 单点离心率 | O(n+m) | O(n+m) |
| 距离矩阵 | O(n(n+m)) | O(n²+n+m) |
| 全部离心率、半径、直径、中心 | O(n(n+m)) | O(n+m)，逐源计算 |

同一对象上的各次调用独立计算。矩阵和全图指标不适用于超大图的低延迟场景；大量单源路径查询应保留 `shortest_paths` 结果，避免逐目标重复 BFS。

验证包括教材 DFSCV 的完整 low 表、3,000 点长链、穷举 5 个点全部 1,024 种简单图并用删除法核验割点/割边、200 张随机多重图的同类对拍。遍历与最短路用小图递归 DFS 和独立 Floyd 递推对拍，图度量用独立距离矩阵核验；所有随机种子固定。测试中的 Floyd 仅作测试参照，不代表第 7 章库 API 已实现 Floyd-Warshall。
