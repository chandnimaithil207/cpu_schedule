from dataclasses import dataclass, field
from typing import Optional
import math


@dataclass
class Task:
    tid: int
    name: str # ADDED: name field
    arrival: int
    burst: int
    priority: int = 0
    deadline: Optional[int] = None # ADDED: deadline field


    # runtime
    remaining: int = field(init=False)
    start_time: Optional[int] = None
    completion_time: Optional[int] = None


    def __post_init__(self):
        self.remaining = self.burst


    def copy(self):
        # UPDATED: to include name and deadline
        return Task(self.tid, self.name, self.arrival, self.burst, self.priority, self.deadline)


Timeline = list