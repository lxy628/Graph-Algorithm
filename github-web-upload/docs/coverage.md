# 固定算法范围与实现状态

以用户已确认并再次提供的十章清单为范围。此表用于追踪实现进度，不重新定义范围。第 1 章教材正文 P1–11 对应本次上传扫描件 PDF 第 20–30 页；目录在 PDF 第 8–10 页。后续章节的具体伪代码在实施时按教材核对。

各项均已有可调用代码与测试。辅助步骤按清单要求封装为内部方法，其调用关系和验证位置仍可追踪。

## 第 1 章 图的基本概念

以下全部已实现。

| 功能 | 公共接口 | 代码 / 测试 |
| --- | --- | --- |
| 邻接表、邻接矩阵、关联矩阵 | `Graph.adjacency_list/adjacency_matrix/incidence_matrix` | `graph.py` / `tests.test_graph` |
| 顶点、边的增加与删除 | `add_vertex/remove_vertex/add_edge/remove_edge` | 同上 |
| 顶点度、度序列、最大度、最小度 | `degree/degree_sequence/max_degree/min_degree` | 同上 |
| 生成子图 | `GraphOperations.spanning_subgraph` | `chapter01/operations.py` / `tests.test_operations` |
| 点导出子图、边导出子图 | `vertex_induced_subgraph/edge_induced_subgraph` | 同上 |
| 补图、交、并 | `complement/intersection/union` | 同上 |
| 不交并、联 | `disjoint_union/join` | 同上 |

## 第 2 章 连通和遍历

以下全部已实现，模块 `chapter02`；API 及复杂度见 [第 2 章说明](chapter02.md)。

| 功能 | 公共接口 | 测试 |
| --- | --- | --- |
| DFS | `Traversal.dfs` | `tests.test_traversal` |
| DFSCV 割点 | `Connectivity.articulation_points/cut_structure` | `tests.test_connectivity` |
| Bridge 割边 | `Connectivity.bridges/cut_structure` | 同上 |
| BFS | `Traversal.bfs` | `tests.test_traversal` |
| 连通性判定 | `Connectivity.is_connected/are_connected` | `tests.test_connectivity` |
| 连通分支划分 | `Connectivity.connected_components` | 同上 |
| 无权图最短路 | `Traversal.shortest_paths/shortest_path` | `tests.test_traversal` |
| DFS/BFS 树 | `Traversal.dfs/bfs` 返回值中的 `tree` | 同上 |
| 距离矩阵 | `GraphMetrics.distance_matrix` | `tests.test_metrics` |
| 离心率、半径、直径、中心 | `GraphMetrics.eccentricity/eccentricities/radius/diameter/center` | 同上 |

## 第 3 章 圈和遍历

以下全部已实现，模块 `chapter03`；API、教材对应及复杂度见 [第 3 章说明](chapter03.md)。

| 功能 | 公共接口 | 测试 |
| --- | --- | --- |
| 树的判定 | `GraphRecognition.is_tree` | `tests.test_recognition` |
| 森林的判定 | `GraphRecognition.is_forest` | 同上 |
| DFS 二分图判定 / DFSBpt | `GraphRecognition.bipartite_dfs` | 同上 |
| BFS 二分图判定 | `GraphRecognition.bipartite_bfs` | 同上 |
| 欧拉迹及欧拉回路判定 | `Eulerian.status/has_trail/has_circuit` | `tests.test_eulerian` |
| Fleury | `Eulerian.fleury` | 同上 |
| Hierholzer | `Eulerian.hierholzer` | 同上 |
| 哈密尔顿路搜索（补充） | `Hamiltonian.path` | `tests.test_hamiltonian` |
| 哈密尔顿圈搜索（补充） | `Hamiltonian.cycle` | 同上 |

哈密尔顿搜索采用回溯精确求解，文档注明阶乘级复杂度，权值不参与优化。

## 第 4 章 连通度

全部已实现；[API、前提和复杂度](chapter04.md)。

| 功能 | 接口 | 测试模块 |
| --- | --- | --- |
| 块的划分 / DFSBlk | `BlockDecomposition.decompose/blocks` | `tests.test_blocks` |
| 块-割点图 | `BlockDecomposition.block_cut_graph` | `tests.test_blocks` |
| 点连通度 | `GraphConnectivity.vertex_connectivity` | `tests.test_graph_connectivity` |
| 边连通度 | `GraphConnectivity.edge_connectivity` | `tests.test_graph_connectivity` |
| 内部顶点不相交路径 | `GraphConnectivity.vertex_disjoint_paths` | `tests.test_graph_connectivity` |
| 边不相交路径 | `GraphConnectivity.edge_disjoint_paths` | `tests.test_graph_connectivity` |

## 第 5 章 匹配

全部已实现；[API、前提和复杂度](chapter05.md)。

| 功能 | 接口 | 测试模块 |
| --- | --- | --- |
| 匈牙利 | `Matching.hungarian` | `tests.test_matching` |
| DFSAP | `Matching._dfsap（内部）` | `tests.test_matching` |
| Hopcroft-Karp | `Matching.hopcroft_karp` | `tests.test_matching` |
| HKInit | `Matching._hk_init（内部）` | `tests.test_matching` |
| HKBFS | `Matching._hk_bfs（内部）` | `tests.test_matching` |
| HKPaths | `Matching._hk_paths（内部）` | `tests.test_matching` |
| 一般图花算法 | `Matching.blossom` | `tests.test_matching` |
| 完美匹配 | `Matching.perfect_matching` | `tests.test_matching` |

## 第 6 章 赋权图

全部已实现；[API、前提和复杂度](chapter06.md)。

| 功能 | 接口 | 测试模块 |
| --- | --- | --- |
| Dijkstra | `ShortestPaths.dijkstra` | `tests.test_weighted` |
| Bellman-Ford | `ShortestPaths.bellman_ford` | `tests.test_weighted` |
| Prim | `MST.prim` | `tests.test_weighted` |
| Kruskal | `MST.kruskal` | `tests.test_weighted` |
| 最小权完美匹配（精确子集 DP） | `WeightedMatching.minimum_weight_perfect_matching` | `tests.test_weighted` |
| 中国邮递员 / Edmonds-Johnson | `Postman.edmonds_johnson` | `tests.test_weighted` |

## 第 7 章 有向图

全部已实现；[API、前提和复杂度](chapter07.md)。

| 功能 | 接口 | 测试模块 |
| --- | --- | --- |
| 有向图基本存储及操作 | `DirectedGraph` | `tests.test_graph` |
| 强连通定向 | `StrongOrientation.orient` | `tests.test_directed` |
| 有向 DFS / BFS | `DirectedAlgorithms.dfs/bfs` | `tests.test_directed` |
| Tarjan / DFSSCC | `DirectedAlgorithms.strong_components` | `tests.test_directed` |
| 缩点 | `DirectedAlgorithms.condensation` | `tests.test_directed` |
| 强/弱连通性 | `DirectedAlgorithms.is_strongly_connected/is_weakly_connected/weak_components` | `tests.test_directed` |
| 有向图无权最短路 | `DirectedAlgorithms.shortest_paths` | `tests.test_directed` |
| Floyd-Warshall | `DirectedAlgorithms.floyd_warshall` | `tests.test_weighted` |
| Ford-Fulkerson | `MaxFlow.ford_fulkerson` | `tests.test_flow` |
| Edmonds-Karp | `MaxFlow.edmonds_karp` | `tests.test_flow` |
| 最小割 | `MaxFlow.min_cut` | `tests.test_flow` |
| 多源多汇最大流 | `MaxFlow.multi_source_sink` | `tests.test_flow` |
| 流求二分图匹配 | `Matching.flow_matching` | `tests.test_matching` |

## 第 8 章 独立、覆盖和支配

全部已实现；[API、前提和复杂度](chapter08.md)。

| 功能 | 接口 | 测试模块 |
| --- | --- | --- |
| 最大边独立集（精确） | `Covering.maximum_edge_independent_set` | `tests.test_covering` |
| 最小边覆盖（精确） | `Covering.minimum_edge_cover` | `tests.test_covering` |
| 极大边独立集（贪心） | `Covering.maximal_edge_independent_set` | `tests.test_covering` |
| 最小边支配（2-近似） | `Covering.edge_dominating_set_approx` | `tests.test_covering` |
| 最大点独立集（近似） | `Covering.independent_set_approx` | `tests.test_covering` |
| 最小点覆盖（2-近似） | `Covering.vertex_cover_approx` | `tests.test_covering` |
| 最小点支配（近似） | `Covering.dominating_set_approx` | `tests.test_covering` |
| 最大团（补充近似） | `Covering.clique_approx` | `tests.test_covering` |

## 第 9 章 染色

全部已实现；[API、前提和复杂度](chapter09.md)。

| 功能 | 接口 | 测试模块 |
| --- | --- | --- |
| DCEC | `Coloring.dcec` | `tests.test_coloring` |
| MDMatching | `Coloring.md_matching` | `tests.test_coloring` |
| EulerPartition | `Coloring.euler_partition` | `tests.test_coloring` |
| Misra-Gries | `Coloring.misra_gries` | `tests.test_coloring` |
| 点染色近似 | `Coloring.greedy_vertex` | `tests.test_coloring` |

## 第 10 章 平面

全部已实现；[API、前提和复杂度](chapter10.md)。

| 功能 | 接口 | 测试模块 |
| --- | --- | --- |
| DMP | `Planarity.dmp` | `tests.test_planarity` |
| 一般图可平面性扩展 | `Planarity.is_planar` | `tests.test_planarity` |
| 平面嵌入 | `Planarity.planar_embedding` | `tests.test_planarity` |
| 对偶图 | `PlanarEmbedding.dual_graph` | `tests.test_planarity` |
| 五色（补充） | `PlanarColoring.five_color` | `tests.test_planarity` |
| 面染色（补充） | `PlanarEmbedding.face_coloring` | `tests.test_planarity` |

## 范围边界与最终检查

明确排除所有 TSP 算法，含最近邻点、Christofides-Serdyukov；LR 不作为必做且未实现。中国邮递员与最小权完美匹配保留。后者采用精确指数级 DP，不声称实现多项式赋权花算法。补充项目、近似与精确结果在相应章节分别标明。

当前清单没有待实现占位方法。GitHub 远程尚未配置；发布前应从真实远程 clone，执行 README 与外部自定义测试。本地验收包含干净 Git 克隆、全量和逐章测试、代码示例执行及失败退出码检查。
