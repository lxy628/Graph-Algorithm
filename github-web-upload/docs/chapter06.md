# 第 6 章：赋权图

实现 `chapter06/weighted.py`，测试 `tests.test_weighted`。所有类从 `graphlib_course` 导入。TSP 不在本项目范围。

## 最短路

`ShortestPaths(g)` 接受有向/无向图、平行边和自环。

- `dijkstra(source)`：任何边权为负时 ValueError；二叉堆实现，O((n+m) log(n+m+1))，空间 O(n+m)。
- `bellman_ford(source)`：允许负边；O(nm+n) 时间，O(n+m) 空间。只有从 source 可达的负圈才抛出 `NegativeCycleError`。
- `floyd_warshall()`：O(n³+n+m) 时间、O(n²+m) 空间；任何分支存在负圈即抛出 `NegativeCycleError`。也作为第 7 章 Floyd-Warshall 接口。

前两项返回 `ShortestPathResult(source, distances, parent, parent_edge)`，`.path_to(target)` 返回真实边号的 Path；不可达距离为 math.inf、路径为 None。`Path.length` 始终是边数，权距离应读 distances。Floyd 返回 `AllPairsResult(vertices, distances, next_vertex, next_edge)`，distances[u][v] 为距离，`.path(u,v)` 恢复路径；自路径长度 0。未知点 KeyError。负圈异常继承 ValueError。无向负边构成负闭游走，若源点可达则 Bellman-Ford 无有限解。

## 最小生成森林

`MST(g)` 只接受无向图，支持负权、重边，忽略自环。`prim(start=None, require_connected=False)` 和 `kruskal(require_connected=False)` 的 require_connected 均是关键字参数。默认返回不连通图的最小生成森林，保留孤立点；要求连通时遇到空图/不连通图 ValueError。

结果 `SpanningForestResult(edge_ids, weight, components)`，`.is_tree` 表示是否一个非空连通生成树。Prim 在指定起点所在分支开始，随后处理剩余分支，堆时间 O((n+m)log(n+m+1))；Kruskal 使用并查集，O(n+m log(m+1))。二者空间 O(n+m)。

## 最小权完美匹配

`WeightedMatching(g).minimum_weight_perfect_matching()` 返回最小权 `MatchingResult`，无完美匹配为 None；空图返回权值 0 的完美匹配。无向图允许负权、平行边，自环不参与配对。

教材在此提出优化问题及其依赖关系，没有展开编号的赋权花算法。项目采用自主实现的精确子集动态规划，**不是多项式赋权花算法**：选择集合中第一个点，枚举其配对点并记忆剩余集合的最优值。时间上界 O(n²2^n)，空间上界 O(n2^n+m)，适合小规模图；没有隐藏搜索截断。大规模稠密图会很慢，这是当前性能限制。

## 中国邮递员

`Postman(g).edmonds_johnson(start=None)`：无向非负权图。先求奇度点间最短路，构造距离完全图并求最小权完美匹配，复制配对路径，最后用 Hierholzer 求欧拉回路。

返回 `PostmanResult(tour, weight, duplicated_edges)`。tour 是原顶点和原边号序列，允许重复边号；duplicated_edges 列出额外复制的原边号（可重复），weight 为整个闭游走权值。边的非孤立支撑不连通时 None，孤立点忽略；指定起点必须是现存非孤立点（无边图除外），否则 KeyError/ValueError。无边空图返回空闭游走与权值 0，负权拒绝。

设奇度点数 k，复杂度由 k 次 Dijkstra、O(k²) 距离图、O(k²2^k) 精确匹配及线性欧拉步骤组成，因此也受上述指数级匹配限制。测试用小图“当前位置 × 已覆盖边集合”的独立最短游走枚举验证总费用，MST 用森林枚举、匹配用边子集枚举验证。

所有浮点权值使用 Python 浮点运算及严格比较；大整数可精确处理，浮点溢出/舍入仍受 Python 数值表示限制。
