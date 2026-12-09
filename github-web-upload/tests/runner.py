"""unittest runner that rejects empty discovery and propagates failures."""
import argparse
from pathlib import Path
import sys
import unittest


def main() -> int:
    """Run bundled tests, a module/test ID, or a custom test directory/file."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('target', nargs='?', default='all',
                        help='all, chapter01..chapter10, unittest module/test ID, or test directory/file')
    args = parser.parse_args()
    loader = unittest.TestLoader()
    root = Path(__file__).resolve().parent.parent
    chapters = {
        'chapter01': ('tests.test_graph', 'tests.test_operations'),
        'chapter02': ('tests.test_traversal', 'tests.test_connectivity', 'tests.test_metrics'),
        'chapter03': ('tests.test_recognition', 'tests.test_eulerian', 'tests.test_hamiltonian'),
        'chapter04': ('tests.test_blocks', 'tests.test_graph_connectivity'),
        'chapter05': ('tests.test_matching',),
        'chapter06': ('tests.test_weighted',),
        'chapter07': ('tests.test_flow', 'tests.test_directed'),
        'chapter08': ('tests.test_covering',),
        'chapter09': ('tests.test_coloring',),
        'chapter10': ('tests.test_planarity',),
    }
    if args.target == 'all':
        suite = loader.discover(str(root / 'tests'), top_level_dir=str(root))
    elif args.target in chapters:
        suite = loader.loadTestsFromNames(chapters[args.target])
    else:
        path = Path(args.target)
        if path.is_dir():
            suite = loader.discover(str(path.resolve()))
        elif path.is_file() and path.suffix == '.py':
            suite = loader.discover(str(path.resolve().parent), pattern=path.name)
        else:
            suite = loader.loadTestsFromName(args.target)
    if suite.countTestCases() == 0:
        print('ERROR: no test cases discovered', file=sys.stderr)
        return 2
    return 0 if unittest.TextTestRunner(verbosity=2).run(suite).wasSuccessful() else 1


if __name__ == '__main__':
    sys.exit(main())
