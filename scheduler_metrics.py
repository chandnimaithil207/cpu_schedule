from typing import List, Dict, Tuple
import math
from scheduler_models import Task


Timeline = List[Tuple[int,int,int]]


def compute_metrics(tasks: List[Task], timeline: Timeline) -> Dict:
    completion = {}
    for tid, s, e in timeline:
        completion[tid] = max(completion.get(tid, -math.inf), e)
    if not timeline:
        return {"per_task":{}, "avg_wait":0.0, "avg_tat":0.0, "throughput":0.0, "cpu_util":0.0, "makespan":0}
    first_arrival = min(t.arrival for t in tasks)
    last_completion = max(completion.values())
    per_task = {}
    total_wait = 0
    total_tat = 0
    total_burst = sum(t.burst for t in tasks)
    for t in tasks:
        c = completion.get(t.tid)
        if c is None:
            per_task[t.tid] = {"arrival":t.arrival,"burst":t.burst,"completion":None,"waiting":None,"turnaround":None}
            continue
        tat = c - t.arrival
        wt = tat - t.burst
        per_task[t.tid] = {"arrival":t.arrival,"burst":t.burst,"completion":c,"waiting":wt,"turnaround":tat}
        total_wait += wt
    total_tat += tat
    n = len([v for v in per_task.values() if v["completion"] is not None])
    avg_wait = total_wait / n if n else 0.0
    avg_tat = total_tat / n if n else 0.0
    makespan = last_completion - first_arrival if last_completion >= first_arrival else 0
    throughput = n / makespan if makespan > 0 else (float('inf') if n>0 else 0.0)
    cpu_util = (total_burst / makespan * 100.0) if makespan > 0 else 0.0
    return {"per_task": per_task, "avg_wait": avg_wait, "avg_tat": avg_tat, "throughput": throughput, "cpu_util": cpu_util, "makespan": makespan}