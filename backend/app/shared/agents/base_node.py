from abc import ABC, abstractmethod


class BaseNode[StateT](ABC):
    """A single LangGraph step: reads `state`, returns a partial state update dict."""

    @abstractmethod
    async def __call__(self, state: StateT) -> dict: ...
