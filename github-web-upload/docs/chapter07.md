# 第 7 章：有向图和流网络

实现 `chapter07/directed.py`、`chapter07/flow.py`；最短路复用第 2、6 章。测试 `tests.test_directed`、`tests.test_flow`。

## 有向结构

`DirectedAlgorithms(g)` 只接受有向图。`dfs(source=None)`、`bfs(source=None)`、`shortest_paths(source)` 返回第 2 章对象，沿出边访问；`floyd_warshall()` 返回第 6 章 AllPairsResult。

- `strong_components()`：Tarjan/DFSSCC，显式 DFS 栈和活动顶点栈，O(n+m)；返回 `SCCResult(components, component_of)`。分支按 Tarjan 完成顺序，从 1 编号；分支内按原点插入顺序。
- `condensation()`：`CondensationResult(graph, components, component_of, edge_sources)`；graph 是去重后的 DAG，顶点为分支号，边权为 1；edge_sources 将缩图边号映射到原图跨分支边号元组。O(n+m)。
- `weak_components()`、`is_strongly_connected()`、`is_weakly_connected()`：忽略权值；空图两项判定为 False，单点图为 True。O(n+m)。
- `StrongOrientation(undirected).orient()`：原图连通且无割边时，DFS 树边向下、后向边向上，返回保留点号、边号、权值的 DirectedGraph。无解 None，空图 None，单点图允许；重边可定成相反方向。O(n+m)。

## 最大流、最小割

`FlowNetwork(n)` 继承 DirectedGraph，`add_edge(u,v,capacity=1)` 返回边号。容量非负；平行、反平行边各自保留，自环可存在但不传输有效 s-t 流。也可用一般 DirectedGraph，边权解释为容量。

`MaxFlow(g)` 的公开方法：

| 接口 | 约束 / 核心时间 |
| --- | --- |
| `ford_fulkerson(source,sink)` | DFS 寻找增广路，仅接受 int 容量以保证终止；O(mF) 伪多项式核心时间，加 O(n+m) 初始化 |
| `edmonds_karp(source,sink)` | BFS 寻找最短增广路，支持有限非负 int/float；O(nm²+n+m) |
| `min_cut(source,sink)` | Edmonds-Karp 的流和最小割证书 |
| `multi_source_sink(sources,sinks,algorithm='edmonds_karp')` | 加超级源汇归约；algorithm 为关键字，亦可 ford_fulkerson |

单源汇返回 `FlowResult(value, flow, source, sink, source_side, sink_side, cut_edges, cut_capacity)`。flow 将每条原边号映射到非负流量；满足容量约束、内部点守恒，value 等于 cut_capacity。分割覆盖全部原顶点，source_side 包含源点、sink_side 包含汇点；cut_edges 为从前者到后者的原边号。

源汇必须存在且不同（KeyError/ValueError），负容量 ValueError。每条原弧配有独立反向残量弧，反平行原弧不会互相覆盖。所有方法不修改原图。

多源多汇要求两组非空、互不相交的现存顶点。返回 MultiFlowResult，包含 value、flow、sources、sinks 和原顶点/原边上的割证书；人工点/边均移除。超级容量严格大于原容量总和，浮点上界不可有限表示时 ValueError。浮点容量受舍入误差影响，精确验收优先用整数。

第 7.21 的流匹配接口为 `Matching(bipartite_graph).flow_matching()`，见第 5 章。流测试使用随机小网络的全部 s-t 割枚举核验最优性和守恒；有向分支与逐对可达性对拍。
