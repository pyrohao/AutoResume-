from abc import ABC, abstractmethod
from typing import Any
from backend.models import TaskContext


class BaseAgent(ABC):
    """Agent基类"""

    def __init__(self, name: str):
        self.name = name

    @abstractmethod
    async def execute(self, context: TaskContext) -> Any:
        """执行Agent逻辑"""
        pass

    def log(self, message: str):
        """日志输出"""
        print(f"[{self.name}] {message}")
