"""Measure reproducible local resource estimates with raw samples."""

import ctypes
import os
import platform
import statistics
import sys
import tempfile
from pathlib import Path
from time import perf_counter_ns

from nexusgraph.demo import CORPUS, seed, write_json
from nexusgraph.extraction import extract
from nexusgraph.retrieval import investigate


def timed(call):
    start = perf_counter_ns()
    call()
    return (perf_counter_ns() - start) / 1_000_000


def peak_process():
    if sys.platform == "win32":
        from ctypes import wintypes

        class Counters(ctypes.Structure):
            _fields_ = [
                ("cb", wintypes.DWORD), ("PageFaultCount", wintypes.DWORD),
                ("PeakWorkingSetSize", ctypes.c_size_t), ("WorkingSetSize", ctypes.c_size_t),
                ("QuotaPeakPagedPoolUsage", ctypes.c_size_t), ("QuotaPagedPoolUsage", ctypes.c_size_t),
                ("QuotaPeakNonPagedPoolUsage", ctypes.c_size_t), ("QuotaNonPagedPoolUsage", ctypes.c_size_t),
                ("PagefileUsage", ctypes.c_size_t), ("PeakPagefileUsage", ctypes.c_size_t),
            ]
        size = ctypes.sizeof(Counters)
        usage = Counters(cb=size)
        process = ctypes.windll.kernel32
        process.GetCurrentProcess.restype = wintypes.HANDLE
        function = ctypes.windll.psapi.GetProcessMemoryInfo
        function.argtypes = (wintypes.HANDLE, ctypes.POINTER(Counters), wintypes.DWORD)
        if function(process.GetCurrentProcess(), ctypes.byref(usage), size):
            return usage.PeakWorkingSetSize
        return None
    import resource

    value = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    return value if sys.platform == "darwin" else value * 1024


def main():
    docs = list(CORPUS.glob("*.md"))
    content = [doc.read_text(encoding="utf-8") for doc in docs]
    stages = {"read_parse_ms": [], "extract_ms": [], "db_build_ms": [], "duplicate_ingest_ms": [],
              "warm_graph_ms": [], "warm_query_ms": [], "incremental_write_ms": []}
    sizes = []
    kwargs = {"valid": "2025-08-20", "recorded": "2025-08-20"}
    with tempfile.TemporaryDirectory() as tmp:
        for i in range(30):
            path = Path(tmp) / f"graph-{i}.sqlite"
            stages["read_parse_ms"].append(timed(lambda: [doc.read_text(encoding="utf-8") for doc in docs]))
            stages["extract_ms"].append(timed(lambda: [extract(text) for text in content]))
            stages["db_build_ms"].append(timed(lambda: seed(path)))
            store = seed(path)
            stages["duplicate_ingest_ms"].append(timed(lambda: seed(path)))
            stages["warm_graph_ms"].append(timed(lambda: store.graph(**kwargs)))
            stages["warm_query_ms"].append(timed(lambda: investigate(
                store, "Where does the storage service that Signal Relay depends on run?", **kwargs
            )))
            sizes.append(path.stat().st_size)
            stages["incremental_write_ms"].append(timed(lambda: store.ingest(
                "new-source", "New source", "Red Team [Team] supports Beacon Gateway [Service] from 2025-08-18.",
                "2025-08-19",
            )))
    write_json(Path("evidence/resources.json"), {
        "platform": platform.platform(), "processor": os.getenv("PROCESSOR_IDENTIFIER"),
        "python": platform.python_version(), "logical_cpus": os.cpu_count(),
        "document_count": len(docs), "utf8_bytes": sum(len(text.encode()) for text in content),
        "process_peak_working_set_bytes": peak_process(), "sqlite_sizes_bytes": sizes,
        "median_ms": {key: statistics.median(values) for key,values in stages.items()},
        "samples": stages, "method": "Fresh database files; warm filesystem cache; no concurrent model in process",
    })


if __name__ == "__main__":
    main()
