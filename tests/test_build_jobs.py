import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tools'))
from build_jobs import GIB, build_jobs


@patch('os.sched_getaffinity', return_value=set(range(8)), create=True)
class BuildJobsTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        (self.root / 'self').mkdir()
        (self.root / 'meminfo').write_text(f'MemAvailable: {32 * GIB // 1024} kB\n')

    def jobs(self):
        return build_jobs(self.root, self.root)

    def test_affinity_and_unlimited_quota(self, _):
        (self.root / 'cpu.max').write_text('max 100000')
        self.assertEqual(self.jobs(), 8)

    def test_parent_cpu_quota(self, _):
        (self.root / 'self/cgroup').write_text('0::/parent/child')
        (self.root / 'parent').mkdir()
        (self.root / 'parent/cpu.max').write_text('350000 100000')
        self.assertEqual(self.jobs(), 3)

    def test_remaining_container_memory(self, _):
        (self.root / 'memory.max').write_text(str(16 * GIB))
        (self.root / 'memory.current').write_text(str(3 * GIB))
        self.assertEqual(self.jobs(), 4)
        (self.root / 'memory.high').write_text(str(4 * GIB))
        self.assertEqual(self.jobs(), 1)

    def test_host_memory_and_unknown_limits(self, _):
        (self.root / 'meminfo').write_text(f'MemAvailable: {11 * GIB // 1024} kB\n')
        self.assertEqual(self.jobs(), 3)
        (self.root / 'meminfo').unlink()
        self.assertEqual(self.jobs(), 1)
