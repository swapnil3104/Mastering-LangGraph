"""Offline Document Chunking Strategies with LangGraph (>=1.0.0).

Compares three chunking strategies inside a conditional StateGraph:
    START -> inspect -> (fixed | recursive | markdown) -> audit -> END

Uses only Python stdlib + langgraph with zero API keys or external installs.
"""

from __future__ import annotations

import re
from typing import Literal, TypedDict

from langgraph.graph import END, START, StateGraph


SAMPLE_MARKDOWN = """# RAG Architecture

RAG pairs external retrieval with language model generation so answers stay fresh and verifiable. Offline indexing prepares clean passages ahead of runtime.

## Chunking Guidelines

Choose chunk sizes that match question granularity. Recursive splitting prefers paragraph and sentence breaks before falling back to words. Always add 10 to 20 percent overlap so facts spanning boundaries stay intact.

## Vector Indexing

Store chunk embeddings alongside immutable provenance metadata such as doc_id, source, section, and tenant_id. Pre-filtering metadata guarantees access control before similarity ranking runs.
"""


def fixed_size_split(text: str, chunk_size: int, chunk_overlap: int) -> list[str]:
    """Split text using a fixed character window with overlap."""
    if chunk_overlap >= chunk_size:
        raise ValueError("chunk_overlap must be smaller than chunk_size")
    step = chunk_size - chunk_overlap
    chunks: list[str] = []
    start = 0
    while start < len(text):
        piece = text[start : start + chunk_size].strip()
        if piece:
            chunks.append(piece)
        if start + chunk_size >= len(text):
            break
        start += step
    return chunks


def _recursive_units(text: str, chunk_size: int, separators: tuple[str, ...]) -> list[str]:
    """Recursively break text on ordered separators until units fit chunk_size."""
    cleaned = text.strip()
    if not cleaned:
        return []
    if len(cleaned) <= chunk_size or not separators:
        return [cleaned]

    sep = separators[0]
    rest = separators[1:]
    parts = cleaned.split(sep)
    if len(parts) == 1:
        return _recursive_units(cleaned, chunk_size, rest)

    units: list[str] = []
    current = ""
    for part in parts:
        candidate = part if not current else f"{current}{sep}{part}"
        if len(candidate) <= chunk_size:
            current = candidate
        else:
            if current:
                units.append(current.strip())
            if len(part) <= chunk_size:
                current = part
            else:
                units.extend(_recursive_units(part, chunk_size, rest))
                current = ""
    if current:
        units.append(current.strip())
    return units


def recursive_split(
    text: str,
    chunk_size: int,
    chunk_overlap: int,
    separators: tuple[str, ...] = ("\n\n", "\n", ". ", " "),
) -> list[str]:
    """Split text along natural boundaries with bounded trailing overlap."""
    if chunk_overlap >= chunk_size:
        raise ValueError("chunk_overlap must be smaller than chunk_size")
    base_units = _recursive_units(text, chunk_size, separators)
    if not base_units or chunk_overlap == 0:
        return base_units

    overlapped: list[str] = [base_units[0]]
    for idx in range(1, len(base_units)):
        prev_tail = base_units[idx - 1][-chunk_overlap:].lstrip()
        candidate = f"{prev_tail} {base_units[idx]}".strip()
        if len(candidate) <= chunk_size:
            overlapped.append(candidate)
        else:
            room = max(0, chunk_size - len(base_units[idx]) - 1)
            prefix = base_units[idx - 1][-room:].lstrip() if room > 0 else ""
            overlapped.append(f"{prefix} {base_units[idx]}".strip() if prefix else base_units[idx])
    return overlapped


def markdown_header_split(text: str, chunk_size: int, chunk_overlap: int) -> list[tuple[str, str]]:
    """Split Markdown by heading sections and sub-split oversized sections."""
    heading_re = re.compile(r"^(#{1,3})\s+(.+)$")
    sections: list[tuple[str, list[str]]] = []
    current_heading = "Introduction"
    buffer: list[str] = []

    for line in text.splitlines():
        match = heading_re.match(line.strip())
        if match:
            if buffer:
                sections.append((current_heading, buffer))
                buffer = []
            current_heading = match.group(2).strip()
        else:
            buffer.append(line)
    if buffer:
        sections.append((current_heading, buffer))

    chunks: list[tuple[str, str]] = []
    for heading, lines in sections:
        body = "\n".join(lines).strip()
        if not body:
            continue
        header_prefix = f"[{heading}] "
        available = max(60, chunk_size - len(header_prefix))
        for sub in recursive_split(body, chunk_size=available, chunk_overlap=min(chunk_overlap, available // 3)):
            chunks.append((heading, f"{header_prefix}{sub}"))
    return chunks


class ChunkState(TypedDict):
    """Typed state shared across the chunking comparison graph."""

    doc_id: str
    text: str
    strategy: Literal["fixed", "recursive", "markdown"]
    chunk_size: int
    chunk_overlap: int
    chunks: list[dict[str, object]]
    stats: dict[str, object]


def build_chunking_graph():
    """Compile a conditional StateGraph supporting three chunking strategies."""

    def inspect_node(state: ChunkState) -> dict[str, object]:
        if state["chunk_overlap"] >= state["chunk_size"]:
            raise ValueError("chunk_overlap must be less than chunk_size")
        return {}

    def route_strategy(state: ChunkState) -> Literal["fixed", "recursive", "markdown"]:
        return state["strategy"]

    def fixed_node(state: ChunkState) -> dict[str, object]:
        pieces = fixed_size_split(state["text"], state["chunk_size"], state["chunk_overlap"])
        chunks = [
            {
                "content": p,
                "metadata": {
                    "parent_doc_id": state["doc_id"],
                    "chunk_index": i,
                    "section": "full-doc",
                    "strategy": "fixed",
                    "char_len": len(p),
                },
            }
            for i, p in enumerate(pieces)
        ]
        return {"chunks": chunks}

    def recursive_node(state: ChunkState) -> dict[str, object]:
        pieces = recursive_split(state["text"], state["chunk_size"], state["chunk_overlap"])
        chunks = [
            {
                "content": p,
                "metadata": {
                    "parent_doc_id": state["doc_id"],
                    "chunk_index": i,
                    "section": "full-doc",
                    "strategy": "recursive",
                    "char_len": len(p),
                },
            }
            for i, p in enumerate(pieces)
        ]
        return {"chunks": chunks}

    def markdown_node(state: ChunkState) -> dict[str, object]:
        pieces = markdown_header_split(state["text"], state["chunk_size"], state["chunk_overlap"])
        chunks = [
            {
                "content": p,
                "metadata": {
                    "parent_doc_id": state["doc_id"],
                    "chunk_index": i,
                    "section": heading,
                    "strategy": "markdown",
                    "char_len": len(p),
                },
            }
            for i, (heading, p) in enumerate(pieces)
        ]
        return {"chunks": chunks}

    def audit_node(state: ChunkState) -> dict[str, object]:
        lengths = [len(str(c["content"])) for c in state["chunks"]]
        oversized = sum(1 for length in lengths if length > state["chunk_size"])
        stats = {
            "strategy": state["strategy"],
            "count": len(lengths),
            "min_len": min(lengths) if lengths else 0,
            "max_len": max(lengths) if lengths else 0,
            "avg_len": round(sum(lengths) / len(lengths), 1) if lengths else 0.0,
            "oversized": oversized,
        }
        return {"stats": stats}

    graph = StateGraph(ChunkState)
    graph.add_node("inspect", inspect_node)
    graph.add_node("fixed", fixed_node)
    graph.add_node("recursive", recursive_node)
    graph.add_node("markdown", markdown_node)
    graph.add_node("audit", audit_node)

    graph.add_edge(START, "inspect")
    graph.add_conditional_edges(
        "inspect",
        route_strategy,
        {"fixed": "fixed", "recursive": "recursive", "markdown": "markdown"},
    )
    graph.add_edge("fixed", "audit")
    graph.add_edge("recursive", "audit")
    graph.add_edge("markdown", "audit")
    graph.add_edge("audit", END)

    return graph.compile()


def main() -> None:
    """Run all three chunking strategies and validate size/metadata invariants."""
    app = build_chunking_graph()
    results: dict[str, ChunkState] = {}

    for strategy in ("fixed", "recursive", "markdown"):
        out: ChunkState = app.invoke(
            {
                "doc_id": "doc-arch",
                "text": SAMPLE_MARKDOWN,
                "strategy": strategy,  # type: ignore[typeddict-item]
                "chunk_size": 240,
                "chunk_overlap": 30,
                "chunks": [],
                "stats": {},
            }
        )
        results[strategy] = out
        s = out["stats"]
        print(
            f"Strategy: {s['strategy']:<9} | count={s['count']} | "
            f"min={s['min_len']} | max={s['max_len']} | avg={s['avg_len']} | "
            f"oversized={s['oversized']}"
        )

    md_chunks = results["markdown"]["chunks"]
    sections = [c["metadata"]["section"] for c in md_chunks]  # type: ignore[index]
    print(f"\nMarkdown sections preserved: {sections}")
    print(f"Sample metadata: {md_chunks[1]['metadata']}")

    for name, res in results.items():
        assert res["stats"]["count"] >= 3, f"Expected multiple chunks for {name}"
        assert res["stats"]["oversized"] == 0, f"Oversized chunks found in {name}"
    assert "Chunking Guidelines" in sections
    assert "Vector Indexing" in sections
    print("\nAll assertions passed!")


if __name__ == "__main__":
    main()
