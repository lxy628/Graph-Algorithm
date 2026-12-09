"""Course graph algorithms; Python standard library only."""
from .graph import DirectedGraph, Edge, Graph, UndirectedGraph, Weight
from .chapter01.operations import GraphOperations
from .chapter02 import (Connectivity, CutResult, GraphMetrics, Path,
                        ShortestPathResult, Traversal, TraversalResult)

from .chapter03 import BipartiteResult, Eulerian, EulerianStatus, GraphRecognition, Hamiltonian

__all__ = ['Graph', 'UndirectedGraph', 'DirectedGraph', 'Edge', 'Weight', 'GraphOperations',
           'Traversal', 'TraversalResult', 'ShortestPathResult', 'Path',
           'Connectivity', 'CutResult', 'GraphMetrics',
           'GraphRecognition', 'BipartiteResult', 'Eulerian', 'EulerianStatus', 'Hamiltonian']
__version__ = '1.0.0'

from .errors import NegativeCycleError
from .chapter04 import Block, BlockCutResult, BlockDecomposition, BlockResult, DisjointPathsResult, GraphConnectivity
from .chapter05 import Matching, MatchingResult
from .chapter06 import AllPairsResult, MST, Postman, PostmanResult, ShortestPaths, SpanningForestResult, WeightedMatching
from .chapter07 import CondensationResult, DirectedAlgorithms, FlowNetwork, FlowResult, MaxFlow, MultiFlowResult, SCCResult, StrongOrientation
from .chapter08 import Covering
from .chapter09 import Coloring, ColoringResult
from .chapter10 import Face, PlanarColoring, PlanarEmbedding, Planarity, PlanarityResult

__all__ += ['NegativeCycleError', 'Block', 'BlockResult', 'BlockCutResult', 'BlockDecomposition',
            'DisjointPathsResult', 'GraphConnectivity', 'Matching', 'MatchingResult', 'AllPairsResult',
            'MST', 'Postman', 'PostmanResult', 'ShortestPaths', 'SpanningForestResult', 'WeightedMatching',
            'CondensationResult', 'DirectedAlgorithms', 'FlowNetwork', 'FlowResult', 'MaxFlow',
            'MultiFlowResult', 'SCCResult', 'StrongOrientation', 'Covering', 'Coloring', 'ColoringResult',
            'Face', 'PlanarColoring', 'PlanarEmbedding', 'Planarity', 'PlanarityResult']
