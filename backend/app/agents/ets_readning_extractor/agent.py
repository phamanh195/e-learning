from pathlib import Path

from app.agents.ets_readning_extractor.nodes import AggregateNode, ExportNode, ExtractNode, InitNode
from app.agents.ets_readning_extractor.state import ExtractorState
from app.shared.agents.base_agent import BaseAgent
from app.shared.agents.base_node import BaseNode


class ETSReadingExtractionAgent(BaseAgent[ExtractorState]):
    """ETS reading extractor: init -> extract -> aggregate -> export.

    Each step's dependencies are injectable via the constructor, defaulting to the production
    implementation — pass an alternate node (e.g. a fake `ExtractNode` with a stub
    `extraction_agent_factory`) to swap Gemini/poppler out in tests without touching graph
    wiring.
    """

    state_type = ExtractorState

    def __init__(
        self,
        init_node: BaseNode[ExtractorState] | None = None,
        extract_node: BaseNode[ExtractorState] | None = None,
        aggregate_node: BaseNode[ExtractorState] | None = None,
        export_node: BaseNode[ExtractorState] | None = None,
        rpm_limit: int | None = None,
    ) -> None:
        self._init_node = init_node or InitNode()
        self._extract_node = extract_node or ExtractNode(rpm_limit=rpm_limit)
        self._aggregate_node = aggregate_node or AggregateNode()
        self._export_node = export_node or ExportNode()

    def _nodes(self) -> dict[str, BaseNode[ExtractorState]]:
        return {
            "init": self._init_node,
            "extract": self._extract_node,
            "aggregate": self._aggregate_node,
            "export": self._export_node,
        }


async def run(
    pdf_path: Path,
    book_name: str,
    resources_dir: Path,
    rpm_limit: int | None = None,
) -> ExtractorState:
    """Run the ETS reading extractor pipeline with default dependencies."""
    return await ETSReadingExtractionAgent(rpm_limit=rpm_limit).run(
        {"pdf_path": pdf_path, "book_name": book_name, "resources_dir": resources_dir}
    )
