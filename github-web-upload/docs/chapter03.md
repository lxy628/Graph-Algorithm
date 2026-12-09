# 第 3 章：圈和遍历

版本 0.3.0，代码位于 `graphlib_course/chapter03/`，所有公开类均从 `graphlib_course` 导入。运行和测试仅依赖 Python 标准库。

本章所有算法接受**无向**图，忽略权值，并保留重边和自环的拓扑意义。有向输入在构造算法对象时抛出 `ValueError`。算法对象读取当前图，不缓存结果、不修改原图；旧结果不会随原图变化。路径、迹与圈统一使用已有的 `Path(vertices, edge_ids)` 数据类型，`length` 表示边数。

## 教材对应与运行

| 功能 | 教材位置（正文 / 本次 PDF 页码） | 实现 | 测试 |
| --- | --- | --- | --- |
| 树判定、森林判定 | 3.1.2，P33–34 / PDF52–53；练习 3.8–3.9 | `GraphRecognition.is_tree/is_forest` | `tests.test_recognition` |
| DFSBpt | 算法 3.1，P36 / PDF55 | `GraphRecognition.bipartite_dfs` | 同上 |
| BFS 二分图判定 | 练习 3.15，P38 / PDF57 | `GraphRecognition.bipartite_bfs` | 同上 |
| 欧拉迹与回路判定 | 3.3.1，P38–39 / PDF57–58 | `Eulerian.status/has_trail/has_circuit` | `tests.test_eulerian` |
| Fleury | 算法 3.2，P40 / PDF59 | `Eulerian.fleury` | 同上 |
| Hierholzer | 算法 3.3，P42 / PDF61 | `Eulerian.hierholzer` | 同上 |
| 哈密尔顿路、圈 | 3.4 相关问题的补充实现 | `Hamiltonian.path/cycle` | `tests.test_hamiltonian` |

本次已读取教材扫描件的相关算法页。Fleury 按剩余图中的割边判断选择边；Hierholzer 采用栈实现子闭迹拼接。图 3.10、3.11 的顶点与边序列作为回归用例。补充的哈密尔顿搜索不作为教材编号算法，也不求解 TSP 或优化权值。

```bash
bash test.sh chapter03
bash run.sh examples/chapter03_case.py
```

```python
from graphlib_course import UndirectedGraph, GraphRecognition, Eulerian, Hamiltonian

g = UndirectedGraph(4)
for u, v in ((1, 2), (2, 3), (3, 4), (4, 1)):
    g.add_edge(u, v)

r = GraphRecognition(g)
assert not r.is_tree() and not r.is_forest()
assert r.bipartite_dfs().parts == ((1, 3), (2, 4))
assert r.bipartite_bfs().parts == ((1, 3), (2, 4))
for trail in (Eulerian(g).fleury(circuit=True), Eulerian(g).hierholzer(circuit=True)):
    assert trail.vertices[0] == trail.vertices[-1]
    assert set(trail.edge_ids) == {1, 2, 3, 4}
assert Hamiltonian(g).cycle().vertices == (1, 2, 3, 4, 1)

g.add_edge(1, 3)
result = r.bipartite_dfs()
assert not result.is_bipartite
assert result.parts is None
assert result.odd_cycle.length % 2 == 1
assert result.odd_cycle.vertices[0] == result.odd_cycle.vertices[-1]
```

## 树、森林与二分图

令 `r = GraphRecognition(g)`：

| 方法 | 返回 |
| --- | --- |
| `is_tree()` | 非空、连通且边数为 n-1 时为 True |
| `is_forest()` | 每个连通分支都是树时为 True；空图为 True |
| `bipartite_dfs()` | `BipartiteResult`，按 DFS 次序尝试两色划分 |
| `bipartite_bfs()` | 同类结果，按 BFS 次序尝试两色划分 |
| `is_bipartite()` | 只返回 bool，内部使用 BFS |

树/森林判定使用教材的等价刻画：无向图若有 c 个分支，则为森林当且仅当 `m=n-c`。多重图中的自环是长度 1 的圈，两条平行边构成长度 2 的圈，均使图不是森林；但重边本身不妨碍二分性。

两色算法遍历所有分支，按顶点插入顺序为每个新根着色 0，按边插入顺序检查邻点。成功时 `BipartiteResult` 为：

- `is_bipartite=True`。
- `colors`：包含全部顶点的 `{顶点: 0或1}` 字典。
- `parts=(左部顶点元组, 右部顶点元组)`，分别对应颜色 0、1，各部按原图顶点插入顺序返回。孤立点放在左部；空图为 `((), ())`。
- `odd_cycle=None`。

发现同色边时立即返回 `is_bipartite=False`、`parts=None`，`colors` 是截至冲突时的部分着色；`odd_cycle` 给出奇圈证据。证据的首尾顶点相同、其余顶点不重复、边号互异且长度为奇数。自环直接构成 `(v,v)`、单条自环边号的证据。构造证据时沿冲突边两端的父节点链找到共同祖先，再用冲突边闭合。`colors` 是独立但可修改的快照。

## 欧拉迹与欧拉回路

令 `e = Eulerian(g)`：

| 方法 | 返回 |
| --- | --- |
| `status()` | `EulerianStatus(has_trail, has_circuit, odd_vertices, active_vertices)` |
| `has_trail()` | 是否有遍历所有边恰好一次的迹，包含闭迹 |
| `has_circuit()` | 是否有遍历所有边恰好一次的闭迹 |
| `fleury(start=None, *, circuit=False)` | `Path` 或 None |
| `hierholzer(start=None, *, circuit=False)` | `Path` 或 None |

`odd_vertices` 为奇度点，`active_vertices` 为非孤立点，均按顶点插入顺序返回。只要求非孤立点属于同一分支；孤立点不必被经过。在此基础上，恰有 0 或 2 个奇度点时有欧拉迹，0 个时有欧拉回路。

构造结果的 `edge_ids` 恰好覆盖全部原图边且不重复，`vertices` 给出行进方向，相邻两个顶点由相应边连接。普通图中 `len(vertices)=m+1`；顶点可多次出现。权值不影响选择，不承诺最小权路线。

### 起点、无解与空图约定

- `start=None`：有两个奇点时选插入顺序中的第一个奇点；全偶时选第一个非孤立点。
- 显式起点必须存在。开放欧拉迹必须从奇点出发；全偶且有边时必须从非孤立点出发，否则 `ValueError`。
- `circuit=True` 要求闭迹；没有对应迹/闭迹时返回 None。不满足图本身的存在性条件时先返回 None，不额外检查已存在的起点是否兼容。
- 未知起点（含 bool、字符串）总是 `KeyError`；`circuit` 不是 bool 时 `TypeError`。
- 无边图约定存在长度为 0 的欧拉闭迹。有顶点时返回指定点或第一个顶点的 `Path((v,), ())`；没有顶点时返回 `Path((), ())`。这补充了教材主要讨论的非空情形。

### 两种独立算法

Fleury 在原图副本上工作。每一步计算剩余图的割边，优先选择当前点关联的非割边，没有非割边时才使用割边，随后删去已走边。割边判断复用第 2 章的 low 值算法，按确切边号区分重边；因此一对平行边不会被一起误判为割边，自环也可以正常消耗。

Hierholzer 维护每个点的邻接迭代器、已用边号集合及顶点/边栈。存在未使用边时沿边推进；无法继续时退栈并输出，最后反转。这等价于把新发现的子闭迹拼接到旧迹中。每个邻接条目扫描一次，保留线性复杂度；没有调用 Fleury 或逐次重新计算割边。

多个合法答案存在时，不要求两种算法输出相同序列；按边覆盖与连接关系验证即可。教材例图和固定插入顺序的回归测试另有确定结果。

## 哈密尔顿路与圈（补充）

`Hamiltonian(g).path(start=None)` 和 `.cycle(start=None)` 返回首个找到的 `Path`，无解时返回 None。未知起点抛出 KeyError。

搜索使用显式栈执行回溯，当前路径不重复顶点。路要求覆盖所有顶点；圈在覆盖所有点后再检查是否存在返回起点的未用边，并在结果中重复起点一次。

- 不指定起点的路径搜索会依次尝试所有顶点：不能只从编号最小的点出发，否则可能漏解。
- 圈经过所有点，可固定第一个点为起点，避免旋转等价的重复搜索；指定起点时从该点出发。
- 邻点按边插入顺序尝试，同一对端点的重边不重复扩展同一顶点状态；返回首条可用边。闭圈保留第二条平行边候选，以保证边号不重复。
- 空图无哈密尔顿路/圈，均返回 None。单点图有零长度路；只有实际存在自环才有长度 1 的圈。两点有路要求至少一条连接边，有圈要求至少两条平行连接边。简单图的圈自然至少有 3 个顶点。
- 非空不连通图直接无解；忽略权值。无搜索时间/状态上限，不会因隐藏截断而把“尚未找到”报告为“无解”。

这是精确的阶乘级搜索，适合小规模自定义用例。长链测试只验证成功路径不受 Python 递归深度限制，不代表对大规模一般图有性能保证。

## 复杂度与验证

以下 n 为顶点数，m 为边数，字典和集合操作按平均 O(1) 计。

| 功能 | 时间上界 | 额外空间（含结果） |
| --- | --- | --- |
| 树、森林判定 | O(n+m) | O(n+m) |
| DFS/BFS 二分图及奇圈证据 | O(n+m) | O(n+m) |
| 欧拉性质判定 | O(n+m) | O(n+m) |
| Fleury | O((m+1)(n+m))，非空边集可写为 O(m(n+m)) | O(n+m) |
| Hierholzer | O(n+m) | O(n+m) |
| 哈密尔顿精确回溯 | O(n·n!+n+m) 上界 | O(n+m)，不保存所有排列 |

新增 31 项 unittest，覆盖空图、孤立点、不连通图、稀疏编号、重边、自环、起点前提、快照和重复调用。验证方法包括：

- 5 点全部 1,024 种简单图的树/森林、两色判定；森林用删除法、二分图用枚举着色验证，逐个检查奇圈证据。
- 150 张固定种子多重图的二分性与枚举着色对拍。
- 180 张小多重图的欧拉存在性与独立边集合状态枚举对拍；150 条随机游走生成可行图，核验两算法完整边覆盖，并对 Fleury 每一步用删除法核验非割边优先规则。
- 4 点全部 64 种简单图，对所有起点和不指定起点两种调用，与排列枚举核验哈密尔顿路/圈；另有 100 张多重图对拍。
- 3,000 点二分链、3,000 点欧拉链、6,000 条自环和 1,500 点成功哈密尔顿路，验证迭代实现与边 ID 管理。

固定随机种子与实际执行入口见测试文件；教材 PDF 不随代码发布。
