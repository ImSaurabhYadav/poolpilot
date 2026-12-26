"""PoolPilot: concurrent task execution for Python."""

from .exceptions import PoolClosed, QueueFull
from .handles import TaskHandle
from .pool import TaskPool
from .states import TaskState

__all__ = ["PoolClosed", "QueueFull", "TaskHandle", "TaskPool", "TaskState"]
__version__ = "0.1.0"
