"""Choose compiler concurrency inside the actual build container."""
import os
from pathlib import Path

GIB = 1024 ** 3


def _read(path):
    try:
        return path.read_text().strip()
    except OSError:
        return ''


def _limits(proc, root):
    # A container normally sees its own cgroup as /. On a host, include parents.
    for line in _read(proc / 'self/cgroup').splitlines():
        if line.startswith('0::/'):
            relative = Path(line[4:].lstrip('/'))
            if '..' not in relative.parts:
                current = root / relative
                while current != root:
                    yield current
                    current = current.parent
            break
    yield root


def build_jobs(proc=Path('/proc'), root=Path('/sys/fs/cgroup')):
    """Leave 1 GiB for other work and budget 3 GiB per heavy C++ compile."""
    try:
        cpus = len(os.sched_getaffinity(0))
    except (AttributeError, OSError):
        cpus = os.cpu_count() or 1
    available = []
    for line in _read(proc / 'meminfo').splitlines():
        if line.startswith('MemAvailable:'):
            available.append(int(line.split()[1]) * 1024)
    for group in _limits(proc, root):
        quota = _read(group / 'cpu.max').split()
        if len(quota) == 2 and quota[0].isdigit() and int(quota[1]) > 0:
            cpus = min(cpus, max(1, int(quota[0]) // int(quota[1])))
        used = _read(group / 'memory.current')
        for name in ('memory.max', 'memory.high'):
            limit = _read(group / name)
            if limit.isdigit():
                available.append(max(0, int(limit) - int(used or 0)))
    free = min(available, default=0)
    jobs = max(1, min(cpus, (free - GIB) // (3 * GIB)))
    print(f'Build parallelism: {jobs} jobs (CPU limit {cpus}, available {free / GIB:.1f} GiB)', flush=True)
    return jobs
