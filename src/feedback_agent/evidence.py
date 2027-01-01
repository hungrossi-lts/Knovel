"""What a run actually retrieved. The report may cite only ids held here."""

import json
from typing import Any


class EvidenceLog:
    def __init__(self) -> None:
        self._records: dict[str, dict[str, Any]] = {}
        self._attempted: set[str] = set()

    def record_attempt(self, tool: str) -> None:
        self._attempted.add(tool)

    def add(self, tool: str, records: list[dict[str, Any]]) -> None:
        for record in records:
            source_id = record.get("source_id")
            if source_id and source_id not in self._records:
                self._records[source_id] = {**record, "retrieved_by": tool}

    def has(self, source_id: str) -> bool:
        return source_id in self._records

    def ids(self) -> set[str]:
        return set(self._records)

    def records_from(self, tools: set[str] | frozenset[str]) -> list[dict[str, Any]]:
        """Records retrieved by the given tools."""
        return [record for record in self._records.values() if record["retrieved_by"] in tools]

    def ids_from(self, tools: set[str] | frozenset[str]) -> set[str]:
        """Ids retrieved by the given tools, so a claim can be checked against the right kind of source."""
        return {record["source_id"] for record in self.records_from(tools)}

    def attempted(self) -> set[str]:
        return set(self._attempted)

    def as_prompt_block(self) -> str:
        return json.dumps(list(self._records.values()), indent=2, ensure_ascii=False)
