"""Chapter 4: block decomposition; flow-dependent connectivity follows later."""
from .blocks import Block, BlockCutResult, BlockDecomposition, BlockResult

__all__ = ['Block', 'BlockResult', 'BlockCutResult', 'BlockDecomposition']
from .connectivity import DisjointPathsResult, GraphConnectivity

__all__ += ['GraphConnectivity', 'DisjointPathsResult']
