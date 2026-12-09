# 第 4 章：连通度

所有公开类型可从 `graphlib_course` 导入。实现 `chapter04/blocks.py` 与 `chapter04/connectivity.py`。只接受无向图；不修改输入。测试为 `tests.test_blocks`、`tests.test_graph_connectivity`。

## 块与块-割点图

教材算法 4.1 DFSBlk（正文 P49 / PDF68）使用 DFS 的 discovery/low 和边栈。在树边 (u,v) 回溯且 low[v]>=discovery[u] 时，弹出边直至 (u,v)，构成一个块。实现采用显式栈，并按父边号处理重边。支持不连通图、桥块和孤立顶点；自环的块归属在割点处有歧义，因此此 API 要求无自环，违反时 ValueError。

- `BlockDecomposition(g).decompose()` 返回 `BlockResult(blocks, articulation_points, discovery, low)`。
- `blocks()` 返回 `Block` 元组。每个 Block 含 `vertices`、`edge_ids`，引用原图编号；块按 DFS 完成顺序排列，块内点/边按原图插入顺序。
- `block_cut_graph()` 返回 `BlockCutResult(graph, blocks, block_nodes, cut_nodes)`。graph 是独立的无向二分森林；block_nodes 将从 0 开始的块下标映射为新图顶点；cut_nodes 将原割点映射为新图顶点。桥是两点一边块，孤立点是单点空边块。

三个操作的时间、空间均 O(n+m)。教材图 4.2–4.4、全部 5 点简单图与独立子集枚举对拍，另验证 3,000 点链和重边。

## 连通度和不相交路径

`GraphConnectivity(g)` 使用第 7 章单位容量最大流。`edge_disjoint_paths(source,target)` 返回最大数量的边不相交路径；`vertex_disjoint_paths(...)` 用拆点容量 1 返回内部顶点不相交路径。结果 `DisjointPathsResult(value, paths, source, target, kind)` 中 paths 是 `Path` 元组，保留确切原边号。

边模型将每条无向边拆成相反两条容量 1 的弧，求流后抵消同一条无向边上的相反流，防止重用原边。点模型将每个内部点拆成入/出点并加容量 1 的弧；端点不受内部点容量限制。所有返回路径均使用不同边，内部顶点条件由 kind 决定。自环忽略，平行边保留；相同端点 ValueError、未知端点 KeyError。

- `edge_connectivity()`：固定源点对其他点取最小流值，允许重边。
- `vertex_connectivity()`：只接受简单图，对不相邻点对求最小内部点不相交路径数；完全图返回 n-1。
- 阶 <=1 或不连通图的两种全局连通度均为 0。无两点路径时返回 value=0、paths=()。

单次归约后的网络规模为 N=O(n)、M=O(n+m)，使用 Edmonds-Karp 时间 O(NM²)，额外空间 O(n+m) 加输出；全局边连通度至多 n-1 次流，全局点连通度至多 n(n-1)/2 次流。全部 4 点简单图以独立删点/删边枚举核对全局值，并检查路径边号与不相交性。
