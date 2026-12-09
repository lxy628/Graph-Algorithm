# 图论与算法课程库

Python 面向对象图算法期末项目，参考程龚编著《图论与算法》（清华大学出版社）。**版本 1.0.0：此前确认的第 1–10 章清单已实现**，包含近似算法、补充的哈密尔顿搜索、最大团近似、五色和面染色。明确排除全部 TSP 算法；LR 不列为必做且未实现。逐项接口和测试见 [覆盖表](docs/coverage.md)。

运行与测试只有 Python 标准库依赖，不调用 NetworkX 等图算法库。最低 Python 3.10，当前实测 Python 3.12 / macOS。最小权完美匹配采用精确指数级子集 DP，中国邮递员继承该限制；哈密尔顿搜索为阶乘级。详细适用条件和性能限制必须与结果一起阅读。

## Agent 快速验收

仓库获取后进入根目录，无需 pip 安装、联网或交互输入：

```bash
python3 --version                 # 要求 Python 3.10+
bash run.sh                      # 基础示例
bash run.sh --help
bash run.sh --list                # 列出已实现的全部章节接口
bash run.sh examples/full_case.py # 第 4–10 章跨章节验收示例
bash test.sh                     # 全量测试
bash test.sh chapter04           # 只运行指定章，chapter01..chapter10 均可
bash test.sh tests.test_matching  # 指定测试模块
bash test.sh tests.test_planarity.PlanarityTests.test_five_color_kempe_chain_fixture
```

默认 python3 版本较低时指定解释器，不会自动安装：

```bash
PYTHON=python3.12 bash test.sh
PYTHON=/path/to/python3.12 bash run.sh examples/full_case.py
```

`PYTHON` 是单个可执行文件名或路径。脚本检查版本并原样传播失败退出码；不依赖开发者机器路径，支持从仓库外调用。库 API 返回对象，不直接打印；演示走标准输出，异常与 unittest 走标准错误。GitHub 远程地址尚未配置，最终交付时另补真实链接，当前没有虚构远程地址。

## 自定义图与测试

优先通过 Python API 创建自己的图，**不要求 JSON**。无需改源码：

```python
from graphlib_course import UndirectedGraph, ShortestPaths, MST, Matching, Planarity
sample = UndirectedGraph(4)
for u, v, w in [(1, 2, 3), (2, 3, 2), (3, 4, 1), (1, 4, 9)]:
    sample.add_edge(u, v, w)
assert ShortestPaths(sample).dijkstra(1).distances[4] == 6
assert MST(sample).kruskal().weight == 6
assert Matching(sample).blossom().cardinality == 2
assert Planarity(sample).is_planar()
```

把用例存为 `.py` 文件，脚本自动把库加入导入路径，并把其他参数原样传给该文件：

```bash
bash /path/to/Graph-Algorithm-Library/run.sh /path/to/case.py
bash /path/to/Graph-Algorithm-Library/test.sh /path/to/custom_tests
bash /path/to/Graph-Algorithm-Library/test.sh /path/to/custom_tests/test_case.py
```

测试目录按 unittest 的 `test_*.py` 规则发现，递归子目录须含 `__init__.py`。路径相对于调用者当前目录。测试失败/导入失败退出 1，零测试退出 2，防止空跑通过。在根目录也可直接 `python3 -m unittest discover -s tests -v`。所有外部依赖均为空；pyproject.toml 仅提供可选打包配置，普通验收无需构建工具。

## 面向对象结构

```text
graphlib_course/
  graph.py / errors.py       # 图、稳定边号、共享异常
  chapter01/                 # GraphOperations
  chapter02/                 # Traversal、Connectivity、GraphMetrics、Path
  chapter03/                 # GraphRecognition、Eulerian、Hamiltonian
  chapter04/                 # BlockDecomposition、GraphConnectivity
  chapter05/                 # Matching
  chapter06/                 # ShortestPaths、MST、WeightedMatching、Postman
  chapter07/                 # DirectedAlgorithms、StrongOrientation、FlowNetwork、MaxFlow
  chapter08/                 # Covering
  chapter09/                 # Coloring
  chapter10/                 # Planarity、PlanarEmbedding、PlanarColoring
examples/                    # 每阶段及完整自定义验收示例
tests/                       # unittest + 独立枚举参照
docs/chapter01.md..chapter10.md
run.sh / test.sh
```

Graph 封装邻接表和边表；DirectedGraph/UndirectedGraph 通过继承固定方向，FlowNetwork 约束容量。算法类组合图对象，结果用 dataclass 承载证书，避免把所有逻辑堆入一个 Graph 类。默认不修改输入，图与结果之间不共享可变容器，重复调用不依赖隐藏缓存。所有公开类均从 `graphlib_course` 导入；包名避免与标准库 graphlib 冲突。

## 顶点、边及异常契约

- `Graph(n=0, directed=False)`、`UndirectedGraph(n=0)`、`DirectedGraph(n=0)` 创建 `1..n` 顶点。支持空图；`n` 必须为非负整数。
- 顶点 ID 是正整数；可显式 `add_vertex(10)`。自动 `add_vertex()` 返回超过历史最大 ID 的新编号。删除顶点不重编号，显式添加允许恢复已删除 ID。
- 每条边有独立正整数 ID。`add_edge(u, v, weight=1)` 要求端点存在；返回边 ID。删除边只影响该 ID。边 ID 自动递增且不复用。
- 权值只接受有限 `int`/`float`，支持负数和零，拒绝 bool、NaN、无穷和字符串。整数不受浮点范围限制。后续算法按自身前提决定是否允许负权。
- 无向自环度数为 2；有向自环入度和出度各为 1。总度定义为有向图入度加出度。边数中的每条自环记一次。
- 查询返回快照，边记录不可改；修改权值须删边再加边。`copy()` 与所有图运算不共享可变容器。
- `KeyError`：顶点/边不存在；`ValueError`：不合法编号、重复添加顶点、非有限权值、选项/图前提不满足；`TypeError`：权值类型或方向开关类型不合法。
- 遍历顶点和边默认按插入顺序；`degree_sequence()` 按度降序。无向 `Edge.u/v` 记录插入时的端点顺序，不表示方向。

## 第 1 章公共 API

| 接口 | 返回/含义 |
| --- | --- |
| `g.order` / `g.size` / `g.directed` | 顶点数 / 边数 / 方向，只读属性 |
| `g.vertices()` / `g.edges()` | 顶点 ID 元组 / `Edge(id, u, v, weight)` 元组 |
| `g.add_vertex(v=None)` / `g.remove_vertex(v)` | 返回顶点号 / 删点及全部关联边，返回 None |
| `g.add_edge(u,v,weight=1)` / `g.remove_edge(id)` | 返回边号 / 返回被删除 Edge |
| `g.edge(id)` / `g.edges_between(u,v)` | 单条 Edge / 指定端点间全部 Edge 元组 |
| `g.has_vertex(v)` / `g.has_edge(u,v)` | bool；后者要求端点存在 |
| `g.degree(v)` / `g.in_degree(v)` / `g.out_degree(v)` | 总度 / 入度 / 出度；无向图三者相等 |
| `g.degree_sequence()` / `g.max_degree()` / `g.min_degree()` | 度序列 / 最大度 / 最小度；空图后两者均为 0 |
| `g.incident_edges(v, direction='both')` | Edge 元组；direction 为 out/in/both，自环不重复 |
| `g.neighbors(v, direction='out')` | 去重的邻点元组；有向默认仅后继，支持 in/both |
| `g.is_simple()` / `g.copy()` | 无自环重边判定 / 独立副本 |
| `g.adjacency_list()` | `{顶点: ((邻点, 边号, 权值), ...)}`；有向只存出边，自环一次 |
| `g.adjacency_matrix(mode='count')` | `(顶点顺序, 二维列表)`；count 为边重数，缺边为 0，无向自环记 2、有向自环记 1 |
| `g.adjacency_matrix(mode='weight')` | 同上；重边取最小权，缺边为 None，零权不等于缺边 |
| `g.incidence_matrix()` | `(顶点顺序, 边号顺序, 二维列表)`；约定见下 |

矩阵不假定顶点连续，务必使用返回的行列顺序。权值邻接矩阵是有损导出，不能恢复重边，也不代表全源最短路矩阵：无自环时对角为 None。关联矩阵：无向普通边两端为 1、自环为 2；有向尾端 -1、头端 +1、自环整列 0。当前提供矩阵导出，构图入口是 Python 增边 API。

令 `ops = GraphOperations(g)`：

| 接口 | 规则 |
| --- | --- |
| `ops.vertex_induced_subgraph(vertices)` | 保留指定点及它们之间全部边，保留原点号、边号 |
| `ops.edge_induced_subgraph(edge_ids)` | 保留指定边和所有端点；空边集返回空图；重复边号去重 |
| `ops.spanning_subgraph(edge_ids)` | 保留所有顶点和指定边，含孤立点 |
| `ops.complement()` | 要求简单无向图；保留点号，非邻接点间加单位权边，忽略原权值 |
| `ops.union(other)` | 同方向；顶点取并；带权边多重集每项取最大重数 |
| `ops.intersection(other)` | 同方向；顶点取交；带权边多重集每项取最小重数 |
| `ops.disjoint_union(other)` | 同方向；返回 `(新图, 左顶点映射, 右顶点映射)`，顺序编号为 1..n+m |
| `ops.join(other, weight=1)` | 两图须简单无向；不交并后加入全部跨图边，返回新图和两个映射 |

并/交的边以 **(端点, 权值)** 为多重集键，无向端点忽略先后；同端点不同权值是不同项。因此简单同权图退化为常规集合运算；该带权重边推广是本库约定。并、交、不交并、联重新分配边号，不保证与输入一致。所有结果保留方向；并、交、不交并、联返回基础 `Graph`，子图、补图、副本保留具体图类。相关原理与复杂度见 [第 1 章说明](docs/chapter01.md)。

## 第 2 章公共 API

```python
from graphlib_course import UndirectedGraph, Traversal, Connectivity, GraphMetrics

g = UndirectedGraph(4)
first = g.add_edge(1, 2, 3)
g.add_edge(1, 2, 0)
# 无权算法一律按边数计长度，忽略存储的权值。
t = Traversal(g)
dfs = t.dfs(1)
bfs = t.bfs(1)
assert dfs.order == (1, 2)
assert bfs.tree.size == 1
shortest = t.shortest_paths(1)
assert shortest.distances[2] == 1
assert shortest.path_to(2).edge_ids == (first,)
assert shortest.path_to(4) is None
assert Connectivity(g).connected_components() == ((1, 2), (3,), (4,))
```

| 类与方法 | 返回/含义 |
| --- | --- |
| `Traversal(g).dfs(source=None)` / `.bfs(source=None)` | `TraversalResult`：发现顺序、根、父顶点/边、树深度、独立树；省略源点时遍历完整森林 |
| `.shortest_paths(source)` | `ShortestPathResult`：所有顶点到源点的最少边数（不可达为 `math.inf`），父节点和确切边号 |
| `.shortest_path(source, target)` / `result.path_to(target)` | `Path(vertices, edge_ids)`，其 `length` 为边数；不可达为 None |
| `Connectivity(g).connected_components()` | 分支元组，含孤立点 |
| `.is_connected()` / `.are_connected(u,v)` | 全图/两点连通性；空图不连通，单点图连通 |
| `.articulation_points()` / `.bridges()` | 割点 ID 元组 / 割边 ID 元组；支持自环、重边、不连通图 |
| `.cut_structure()` | 一次 DFS 返回 `CutResult`，含割点、割边和发现序号/low/父节点证书 |
| `GraphMetrics(g).distance_matrix()` | `(顶点顺序, 最少边数矩阵)`，对角 0，不可达 `math.inf` |
| `.eccentricity(v)` / `.eccentricities()` | 单点离心率 / 全部离心率字典 |
| `.radius()` / `.diameter()` / `.center()` | 半径 / 直径 / 有限中心的顶点元组 |

`Traversal` 支持有向出边遍历；`Connectivity` 与 `GraphMetrics` 只接受无向图，有向输入抛出 ValueError。有向强/弱连通判定留待第 7 章。DFS 深度是树深度，单源 BFS 深度才是最短距离。所有查询不修改原图；结果映射与树是独立快照，可修改但不应在恢复路径前改动父节点。

非空不连通图的离心率、半径、直径为无穷，有限中心为空元组。空图的矩阵/中心为空，半径/直径抛出 ValueError。未知顶点抛出 KeyError；最短路 API 必须指定存在的源点。完整字段、边界行为、教材对应位置与复杂度见 [第 2 章说明](docs/chapter02.md)。

## 第 3 章公共 API

```python
from graphlib_course import UndirectedGraph, GraphRecognition, Eulerian, Hamiltonian

cycle_graph = UndirectedGraph(4)
for u, v in ((1, 2), (2, 3), (3, 4), (4, 1)):
    cycle_graph.add_edge(u, v)
r = GraphRecognition(cycle_graph)
assert not r.is_tree() and not r.is_forest()
assert r.bipartite_dfs().parts == ((1, 3), (2, 4))
assert r.bipartite_bfs().is_bipartite
trail = Eulerian(cycle_graph).hierholzer(circuit=True)
assert set(trail.edge_ids) == {1, 2, 3, 4}
assert trail.vertices[0] == trail.vertices[-1]
assert Hamiltonian(cycle_graph).cycle().vertices == (1, 2, 3, 4, 1)
```

| 类与方法 | 返回/含义 |
| --- | --- |
| `GraphRecognition(g).is_tree()` / `.is_forest()` | 树 / 森林判定；空图不是树，是森林 |
| `.bipartite_dfs()` / `.bipartite_bfs()` | `BipartiteResult(is_bipartite, colors, parts, odd_cycle)`；失败时提供奇圈证据、parts 为 None |
| `.is_bipartite()` | bool，使用 BFS |
| `Eulerian(g).status()` / `.has_trail()` / `.has_circuit()` | 欧拉存在性，忽略孤立点，包含自环和重边 |
| `.fleury(start=None, *, circuit=False)` | 非割边优先的欧拉迹，返回 `Path` 或 None；circuit 必须作为关键字传入 |
| `.hierholzer(start=None, *, circuit=False)` | 拼接法的欧拉迹，返回 `Path` 或 None；线性时间，circuit 必须作为关键字传入 |
| `Hamiltonian(g).path(start=None)` / `.cycle(start=None)` | 补充的精确回溯搜索，返回 `Path` 或 None；阶乘级复杂度，适合小图 |

以上三类只接受无向图，忽略权值，不修改输入。`Path` 中包含顶点及确切边号；闭迹/圈重复起点一次。欧拉算法没有要求的迹时返回 None，存在合法迹但指定起点不兼容时抛出 ValueError，未知起点抛出 KeyError。无边图有零长度欧拉闭迹；空顶点集返回 `Path((), ())`。哈密尔顿空图无解，单点圈需要自环、两点圈需要两条平行边。完整前提、结果字段和教材对应见 [第 3 章说明](docs/chapter03.md)。

## 第 4–10 章 API 导航

| 章 / 类 | 公开接口 | 结果与文档 |
| --- | --- | --- |
| 4 `BlockDecomposition` | `decompose`, `blocks`, `block_cut_graph` | BlockResult / BlockCutResult；[说明](docs/chapter04.md) |
| 4 `GraphConnectivity` | `vertex_connectivity`, `edge_connectivity`, `vertex_disjoint_paths`, `edge_disjoint_paths` | int / DisjointPathsResult；[说明](docs/chapter04.md) |
| 5 `Matching` | `hungarian`, `hopcroft_karp`, `blossom`, `perfect_matching`, `flow_matching` | MatchingResult / None；[说明](docs/chapter05.md) |
| 6 `ShortestPaths` | `dijkstra`, `bellman_ford`, `floyd_warshall` | ShortestPathResult / AllPairsResult；[说明](docs/chapter06.md) |
| 6 `MST` | `prim`, `kruskal` | SpanningForestResult；默认返回生成森林 |
| 6 `WeightedMatching` | `minimum_weight_perfect_matching` | 精确 MatchingResult / None；**指数级 DP** |
| 6 `Postman` | `edmonds_johnson` | PostmanResult；tour 中原边号可重复 |
| 7 `DirectedAlgorithms` | `dfs`, `bfs`, `shortest_paths`, `strong_components`, `condensation`, `weak_components`, `is_strongly_connected`, `is_weakly_connected`, `floyd_warshall` | [有向图说明](docs/chapter07.md) |
| 7 `StrongOrientation` | `orient` | DirectedGraph / None；保留原边号 |
| 7 `MaxFlow` | `ford_fulkerson`, `edmonds_karp`, `min_cut`, `multi_source_sink` | FlowResult / MultiFlowResult，含逐边流与割 |
| 8 `Covering` | `maximum_edge_independent_set`, `minimum_edge_cover`, `maximal_edge_independent_set`, `edge_dominating_set_approx`, `independent_set_approx`, `vertex_cover_approx`, `dominating_set_approx`, `clique_approx` | [精确性和近似保证](docs/chapter08.md) |
| 9 `Coloring` | `dcec`, `md_matching`, `euler_partition`, `misra_gries`, `greedy_vertex` | ColoringResult / 匹配边号 / Path 元组；[说明](docs/chapter09.md) |
| 10 `Planarity` | `dmp`, `is_planar`, `planar_embedding` | PlanarityResult / PlanarEmbedding；[说明](docs/chapter10.md) |
| 10 `PlanarEmbedding` | `dual_graph`, `face_coloring` | 保留边号的对偶多重图 / ColoringResult |
| 10 `PlanarColoring` | `five_color` | ColoringResult / None，补充的 Kempe 链五色算法 |

结果可不唯一：验收应检查路径连通及权值、匹配端点互异、流量守恒与容量、欧拉迹逐边覆盖、颜色合法性、嵌入半边和 Euler 公式，不能只与某个固定答案逐项比较。

## 统一前提与无解行为

- 未知顶点/边：KeyError；不合法前提：ValueError；不合法基础类型：TypeError。负圈使用 `NegativeCycleError(ValueError)`。
- 无解通常返回 None，例如完美匹配、哈密尔顿、邮递员、欧拉构造、强连通定向、平面嵌入；布尔判定按自身名称返回 False。不可达距离是 math.inf、路径为 None。
- 割点/桥、块、连通度、匹配、MST、邮递员、覆盖、染色、平面类要求无向图；有向算法与流要求有向图。ShortestPaths 同时支持两者。
- 每种算法对自环/重边有单独前提：块要求无自环；全局点连通度与 Misra-Gries 要求简单图；DCEC 要求二分图；顶点覆盖/独立/支配近似要求简单图。不能把“底层图支持多重边”理解为“每种算法都允许所有输入”。
- 最短路的 Path.length 仍是边数；权距离读 distances。无权算法忽略权值。Dijkstra 不接受负边，邮递员要求非负权；Ford-Fulkerson 为保证终止仅接受 int 容量，Edmonds-Karp 支持有限非负浮点容量。

## 验证与性能限制

当前共 **143 项 unittest**，包含原有 95 项和本阶段 48 项。验证记录见 [validation.md](docs/validation.md)。测试覆盖空图、稀疏编号、重边、自环、断开图、无解、参数非法、快照与长链；使用固定种子对拍和小规模独立枚举验证最优性及近似界。

DCEC、Misra-Gries、DMP 分别实现教材要求的分治、扇换色和片段嵌入思想，未用普通贪心染色或 LR 代替。精确最小权完美匹配为子集 DP，未实现多项式赋权花算法，因此此功能及中国邮递员适合奇点较少的小图。哈密尔顿搜索为阶乘级；DMP/Misra-Gries 的直接实现也未追求教材优化版的最佳索引复杂度。详情见对应章节。

浮点运算遵循 Python 的精度和范围，精确权值/容量验收优先采用整数。教材扫描件不放入代码仓库。GitHub 发布前需配置真实远程地址；当前可通过本地 Git 仓库克隆并按上述脚本验证。
