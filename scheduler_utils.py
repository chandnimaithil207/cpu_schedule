from typing import List, Tuple
import math
from scheduler_models import Task


Timeline = List[Tuple[int,int,int]]


def _copy_tasks(tasks: List[Task]) -> List[Task]:
    return [t.copy() for t in tasks]


def _merge_segments(segments: Timeline) -> Timeline:
    if not segments:
        return []
    merged = [segments[0]]
    for tid, s, e in segments[1:]:
        last_tid, ls, le = merged[-1]
        if tid == last_tid and abs(s - le) <= 0:
            merged[-1] = (last_tid, ls, e)
        else:
            merged.append((tid, s, e))
    return merged