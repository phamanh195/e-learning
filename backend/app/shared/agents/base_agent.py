from abc import ABC, abstractmethod

from langgraph.graph import END, START, StateGraph

from app.shared.agents.base_node import BaseNode


class BaseAgent[StateT](ABC):
    """LangGraph-orchestrated pipeline: a named, ordered sequence of `BaseNode`s.

    Subclasses supply the state schema (`state_type`) and node instances (dependency-injected
    via their own `__init__`, typically defaulted to the production implementation); this base
    wires them into a compiled graph and exposes `run`. The default edges chain nodes linearly
    in `_nodes()` order — override `_edges` for branching/conditional pipelines.
    """

    state_type: type[StateT]

    @abstractmethod
    def _nodes(self) -> dict[str, BaseNode[StateT]]:
        """Ordered {name: node} mapping — order determines the default linear edge chain."""

    def _edges(self) -> list[tuple[str, str]]:
        names = list(self._nodes())
        return [(START, names[0]), *zip(names, names[1:], strict=False), (names[-1], END)]

    def build_graph(self):
        graph = StateGraph(self.state_type)
        for name, node in self._nodes().items():
            graph.add_node(name, node)
        for src, dst in self._edges():
            graph.add_edge(src, dst)
        return graph.compile()

    async def run(self, initial_state: StateT) -> StateT:
        return await self.build_graph().ainvoke(initial_state)
