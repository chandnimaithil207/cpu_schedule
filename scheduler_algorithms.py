import heapq
from typing import List, Tuple, Dict, Optional
from scheduler_models import Task
from scheduler_utils import _copy_tasks, _merge_segments

Timeline = List[Tuple[int,int,int]]


# FCFS
def fcfs(tasks: List[Task]) -> Timeline:
    tasks_c = sorted(_copy_tasks(tasks), key=lambda t: (t.arrival, t.tid))
    t = 0; timeline=[]
    # REPLACED the original flawed loop logic with the correct one from cpu_scheduler_app.py
    for task in tasks_c:
        if t < task.arrival:
            t = task.arrival
        start = t; end = start + task.burst
        timeline.append((task.tid, start, end))
        t = end
    return timeline

def sjf_nonpreemptive(tasks: List[Task]) -> Timeline:
    tasks_c = _copy_tasks(tasks)
    timeline = []
    time = 0
    rem = tasks_c[:]
    rem.sort(key=lambda x: (x.arrival, x.burst, x.tid))
    while rem:
        arrived = [r for r in rem if r.arrival <= time]
        if not arrived:
            time = rem[0].arrival
            arrived = [r for r in rem if r.arrival <= time]
        arrived.sort(key=lambda x: (x.burst, x.arrival, x.tid))
        cur = arrived[0]
        start = time; end = start + cur.burst
        timeline.append((cur.tid, start, end))
        time = end
        rem.remove(cur)
    return timeline

# SRTF (preemptive)
def srtf_preemptive(tasks: List[Task]) -> Timeline:
    tasks_c = _copy_tasks(tasks)
    by_arrival = {}
    for t in tasks_c:
        by_arrival.setdefault(t.arrival, []).append(t)
    time = min((t.arrival for t in tasks_c), default=0)
    ready = []
    timeline = []
    total_remaining = sum(t.burst for t in tasks_c)
    while total_remaining > 0:
        if time in by_arrival:
            for tt in by_arrival[time]:
                heapq.heappush(ready, (tt.remaining, tt.arrival, tt.tid, tt))
        if ready:
            rem, arr, tid, cur = heapq.heappop(ready)
            start = time
            run_for = 1
            end = start + run_for
            if timeline and timeline[-1][0] == cur.tid and timeline[-1][2] == start:
                prev = timeline[-1]; timeline[-1] = (prev[0], prev[1], end)
            else:
                timeline.append((cur.tid, start, end))
            cur.remaining -= run_for
            total_remaining -= run_for
            time = end
            if cur.remaining > 0:
                    heapq.heappush(ready, (cur.remaining, cur.arrival, cur.tid, cur))
            else:
                    cur.completion_time = time
        else:
            futures = [a for a in by_arrival.keys() if a > time]
            if not futures:
                break
            time = min(futures)
    return _merge_segments(timeline)

# Priority Non-preemptive
def priority_nonpreemptive(tasks: List[Task]) -> Timeline:
    tasks_c = _copy_tasks(tasks)
    timeline=[]; time=0; rem=tasks_c[:]; rem.sort(key=lambda x:(x.arrival, -x.priority, x.tid))
    while rem:
        arrived=[r for r in rem if r.arrival<=time]
        if not arrived:
            time=rem[0].arrival
            arrived=[r for r in rem if r.arrival<=time]
        arrived.sort(key=lambda x:(-x.priority, x.arrival, x.tid))
        cur=arrived[0]
        start=time; end=start+cur.burst
        timeline.append((cur.tid, start, end))
        time=end; rem.remove(cur)
    return timeline

# Priority Preemptive
def priority_preemptive(tasks: List[Task]) -> Timeline:
    tasks_c = _copy_tasks(tasks)
    by_arrival = {}
    for t in tasks_c:
        by_arrival.setdefault(t.arrival, []).append(t)
    time = min((t.arrival for t in tasks_c), default=0)
    timeline=[]; ready=[]; total_remaining=sum(t.burst for t in tasks_c)
    while total_remaining > 0:
        if time in by_arrival:
            for tt in by_arrival[time]:
                heapq.heappush(ready, (-tt.priority, tt.arrival, tt.tid, tt))
        if ready:
            negp, arr, tid, cur = heapq.heappop(ready)
            start = time; run_for = 1; end = start + run_for
            if timeline and timeline[-1][0] == cur.tid and timeline[-1][2] == start:
                prev = timeline[-1]; timeline[-1] = (prev[0], prev[1], end)
            else:
                timeline.append((cur.tid, start, end))
            cur.remaining -= run_for
            total_remaining -= run_for
            time = end
            if cur.remaining > 0:
                heapq.heappush(ready, (-cur.priority, cur.arrival, cur.tid, cur))
            else:
                cur.completion_time = time
        else:
            futures = [a for a in by_arrival.keys() if a > time]
            if not futures:
                break
            time = min(futures)
    return _merge_segments(timeline)




def round_robin(tasks: List[Task], quantum: int = 2) -> Timeline:
    if quantum <= 0:
        raise ValueError("Quantum must be positive")
    tasks_c = _copy_tasks(tasks)
    tasks_c.sort(key=lambda x:(x.arrival, x.tid))
    time = tasks_c[0].arrival if tasks_c else 0
    timeline = []
    queue = []
    i = 0
    n = len(tasks_c)
    # REPLACED the original flawed while loop logic with the correct one
    while i < n or queue:
        while i < n and tasks_c[i].arrival <= time:
            queue.append(tasks_c[i]); i += 1
        if not queue:
            if i < n: # Only advance time if there are still future tasks
                time = tasks_c[i].arrival
            continue
        # Process task
        cur = queue.pop(0)
        run = min(quantum, cur.remaining)
        start = time; end = start + run
        
        # Merge segments logic (already correct)
        if timeline and timeline[-1][0] == cur.tid and timeline[-1][2] == start:
            prev = timeline[-1]; timeline[-1] = (prev[0], prev[1], end)
        else:
            timeline.append((cur.tid, start, end))
        
        cur.remaining -= run
        time = end
        
        # Add newly arrived tasks after the current burst
        while i < n and tasks_c[i].arrival <= time:
            queue.append(tasks_c[i]); i += 1
            
        # Re-queue if not finished
        if cur.remaining > 0:
            queue.append(cur)
        else:
            cur.completion_time = time
            
    return _merge_segments(timeline)


# mapping
SCHEDULERS = {
    "FCFS": fcfs,
    "SJF (NP)": sjf_nonpreemptive,
    "SRTF": srtf_preemptive,
    "Priority (NP)": priority_nonpreemptive,
    "Priority (P)": priority_preemptive,
    "Round Robin": round_robin
}