# 第 5 章：匹配

`Matching(g)` 只接受无向图，以匹配边数最大为目标，权值不参与优化。一般匹配忽略自环；同端点平行边保留第一条作为证书。实现 `chapter05/matching.py`，测试 `tests.test_matching`。

| 方法 | 思路 / 时间上界 |
| --- | --- |
| `hungarian(left=None)` | 匈牙利增广路算法，内部 DFSAP，O(nm) 核心时间 |
| `hopcroft_karp(left=None)` | HKInit 初始化、HKBFS 分层、HKPaths 同时找最短增广路，O(n+m sqrt(n)) |
| `blossom()` | 一般图交错森林、奇花基点 LCA、收缩和增广，O(n³+m) |
| `perfect_matching()` | 运行一般图花算法，覆盖全部点返回结果，否则 None |
| `flow_matching(left=None)` | 二分图单位容量流归约，使用第 7 章 Edmonds-Karp |

前三种不是相互替代的调用别名。匈牙利和 HK 分别使用独立的增广逻辑；一般图最大匹配实际执行花收缩。

二分图接口省略 left 时通过 BFS 两色划分自动确定左右部，遍历全部分支；显式 left 是左部顶点列表，右部为其余点，所有边必须跨部，否则 ValueError。未知点 KeyError。二分图自环也会导致 ValueError。空图允许空匹配。

所有方法返回 `MatchingResult(edge_ids, pairs, unmatched, weight)`，提供 `cardinality`、`is_perfect` 属性。edge_ids 和 pairs 对应真实原边；weight 是选中边权值之和，**不代表权值最优**。空图匹配是完美匹配。赋权最小权完美匹配见第 6 章。

测试包括全部 5 点简单图、随机一般图/二分多重图，与独立匹配枚举对拍，并核验端点互异、具体边号和输入不变。
