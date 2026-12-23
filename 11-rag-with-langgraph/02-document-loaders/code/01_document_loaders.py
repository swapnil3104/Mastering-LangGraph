"""Offline Multi-Format Document Loader Pipeline with LangGraph (>=1.0.0).

Demonstrates an ingestion StateGraph:
    START -> load_records -> normalize_and_validate -> deduplicate
          -> (build_report | flag_empty_batch) -> END

Supports Markdown (with frontmatter), HTML (script/style stripped), JSON, and
CSV using only Python stdlib + langgraph, with SHA-256 deduplication and
dead-letter error quarantine.
"""

from __future__ import annotations

import csv
import hashlib
import io
import json
import unicodedata
from html.parser import HTMLParser
from typing import Literal, TypedDict

from langgraph.graph import END, START, StateGraph


class _CleanHTMLParser(HTMLParser):
    """Minimal HTML text extractor that skips script/style blocks."""

    def __init__(self) -> None:
        super().__init__()
        self._skip_depth = 0
        self._parts: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        del attrs
        if tag.lower() in {"script", "style", "noscript"}:
            self._skip_depth += 1

    def handle_endtag(self, tag: str) -> None:
        if tag.lower() in {"script", "style", "noscript"} and self._skip_depth > 0:
            self._skip_depth -= 1

    def handle_data(self, data: str) -> None:
        if self._skip_depth == 0 and data.strip():
            self._parts.append(data.strip())

    def get_text(self) -> str:
        return "\n".join(self._parts)


def normalize_text(raw: str) -> str:
    """Canonicalize Unicode, line endings, and redundant whitespace."""
    text = unicodedata.normalize("NFKC", raw)
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    lines = [" ".join(line.split()) for line in text.split("\n")]
    return "\n".join(line for line in lines if line).strip()


def content_hash(text: str) -> str:
    """Return a stable short SHA-256 digest of normalized content."""
    return hashlib.sha256(text.encode("utf-8")).hexdigest()[:16]


def parse_markdown(raw: str) -> tuple[str, dict[str, object]]:
    """Extract optional simple key:value frontmatter from Markdown text."""
    metadata: dict[str, object] = {}
    body = raw
    if raw.startswith("---\n"):
        parts = raw.split("\n---\n", 1)
        if len(parts) == 2:
            header, body = parts[0][4:], parts[1]
            for line in header.splitlines():
                if ":" in line:
                    key, val = line.split(":", 1)
                    metadata[key.strip()] = val.strip()
    return body, metadata


def parse_html(raw: str) -> tuple[str, dict[str, object]]:
    """Strip scripts, styles, and tags from an HTML snippet."""
    parser = _CleanHTMLParser()
    parser.feed(raw)
    return parser.get_text(), {"format": "html"}


def parse_json_record(raw: str) -> tuple[str, dict[str, object]]:
    """Convert a JSON object into readable text while preserving metadata."""
    data = json.loads(raw)
    if not isinstance(data, dict):
        raise ValueError("Expected top-level JSON object")
    title = str(data.get("title", "Untitled"))
    body = str(data.get("body", ""))
    tags = data.get("tags", [])
    return f"{title}\n{body}".strip(), {"title": title, "tags": tags}


def parse_csv_rows(raw: str) -> list[tuple[str, dict[str, object]]]:
    """Serialize CSV rows into labeled text snippets with row metadata."""
    reader = csv.DictReader(io.StringIO(raw.strip()))
    results: list[tuple[str, dict[str, object]]] = []
    for idx, row in enumerate(reader, start=1):
        lines = [f"{k}: {v}" for k, v in row.items() if v is not None]
        results.append(("\n".join(lines), {"row_number": idx, "category": row.get("category", "general")}))
    return results


class IngestionState(TypedDict):
    """Typed state shared across the ingestion workflow."""

    raw_records: list[dict[str, object]]
    loaded_docs: list[dict[str, object]]
    normalized_docs: list[dict[str, object]]
    accepted_docs: list[dict[str, object]]
    duplicates: list[str]
    errors: list[dict[str, str]]
    status: str


RAW_RECORDS: list[dict[str, object]] = [
    {
        "source": "docs/rag.md",
        "kind": "markdown",
        "raw": "---\ntitle: RAG Intro\nowner: platform\n---\n# RAG Intro\nRetrieve relevant docs before generating.",
        "extra_meta": {"tenant": "eng"},
    },
    {
        "source": "docs/rag-copy.md",
        "kind": "markdown",
        "raw": "---\ntitle: RAG Intro Duplicate\nowner: platform\n---\n# RAG Intro\nRetrieve   relevant docs before generating.\r\n",
        "extra_meta": {"tenant": "eng"},
    },
    {
        "source": "web/guide.html",
        "kind": "html",
        "raw": "<html><head><style>body{color:red}</style><script>alert(1)</script></head><body><h1>LangGraph</h1><p>Use typed state.</p></body></html>",
        "extra_meta": {"tenant": "eng"},
    },
    {
        "source": "data/faq.csv",
        "kind": "csv",
        "raw": "category,question,answer\nrag,What is grounding?,Citing retrieved source evidence.\n",
        "extra_meta": {"tenant": "support"},
    },
    {
        "source": "data/broken.json",
        "kind": "json",
        "raw": "{not valid json",
        "extra_meta": {"tenant": "eng"},
    },
    {
        "source": "docs/empty.md",
        "kind": "markdown",
        "raw": "   \n\t\n  ",
        "extra_meta": {"tenant": "eng"},
    },
]


def build_ingestion_graph():
    """Compile a fault-tolerant document loading & deduplication StateGraph."""

    def load_records_node(state: IngestionState) -> dict[str, object]:
        loaded: list[dict[str, object]] = []
        errors: list[dict[str, str]] = list(state["errors"])

        for record in state["raw_records"]:
            source = str(record["source"])
            kind = str(record["kind"])
            raw = str(record["raw"])
            base_meta = dict(record.get("extra_meta", {}))  # type: ignore[arg-type]
            base_meta.update({"source": source, "loader": f"{kind}_loader"})

            try:
                if kind == "markdown":
                    text, meta = parse_markdown(raw)
                    loaded.append({"page_content": text, "metadata": {**base_meta, **meta}})
                elif kind == "html":
                    text, meta = parse_html(raw)
                    loaded.append({"page_content": text, "metadata": {**base_meta, **meta}})
                elif kind == "json":
                    text, meta = parse_json_record(raw)
                    loaded.append({"page_content": text, "metadata": {**base_meta, **meta}})
                elif kind == "csv":
                    for text, meta in parse_csv_rows(raw):
                        loaded.append({"page_content": text, "metadata": {**base_meta, **meta}})
                else:
                    errors.append({"source": source, "reason": f"unsupported_kind:{kind}"})
            except Exception as exc:  # noqa: BLE001 - intentional dead-letter quarantine
                errors.append({"source": source, "reason": f"parse_error:{type(exc).__name__}"})

        return {"loaded_docs": loaded, "errors": errors}

    def normalize_and_validate_node(state: IngestionState) -> dict[str, object]:
        normalized: list[dict[str, object]] = []
        errors: list[dict[str, str]] = list(state["errors"])

        for doc in state["loaded_docs"]:
            meta = dict(doc["metadata"])  # type: ignore[arg-type]
            clean = normalize_text(str(doc["page_content"]))
            if not clean:
                errors.append({"source": str(meta["source"]), "reason": "empty_content"})
                continue

            meta["content_hash"] = content_hash(clean)
            meta["char_count"] = len(clean)
            meta["word_count"] = len(clean.split())
            normalized.append({"page_content": clean, "metadata": meta})

        return {"normalized_docs": normalized, "errors": errors}

    def deduplicate_node(state: IngestionState) -> dict[str, object]:
        seen_hashes: set[str] = set()
        accepted: list[dict[str, object]] = []
        duplicates: list[str] = []

        for doc in state["normalized_docs"]:
            meta = dict(doc["metadata"])  # type: ignore[arg-type]
            digest = str(meta["content_hash"])
            if digest in seen_hashes:
                duplicates.append(str(meta["source"]))
                continue
            seen_hashes.add(digest)
            meta["doc_id"] = f"doc-{digest[:8]}"
            accepted.append({"page_content": doc["page_content"], "metadata": meta})

        return {"accepted_docs": accepted, "duplicates": duplicates}

    def route_outcome(state: IngestionState) -> Literal["build_report", "flag_empty_batch"]:
        return "build_report" if state["accepted_docs"] else "flag_empty_batch"

    def build_report_node(state: IngestionState) -> dict[str, object]:
        status = "partial_success" if state["errors"] else "success"
        return {"status": status}

    def flag_empty_batch_node(state: IngestionState) -> dict[str, object]:
        del state
        return {"status": "failed_empty_batch"}

    graph = StateGraph(IngestionState)
    graph.add_node("load_records", load_records_node)
    graph.add_node("normalize_and_validate", normalize_and_validate_node)
    graph.add_node("deduplicate", deduplicate_node)
    graph.add_node("build_report", build_report_node)
    graph.add_node("flag_empty_batch", flag_empty_batch_node)

    graph.add_edge(START, "load_records")
    graph.add_edge("load_records", "normalize_and_validate")
    graph.add_edge("normalize_and_validate", "deduplicate")
    graph.add_conditional_edges(
        "deduplicate",
        route_outcome,
        {"build_report": "build_report", "flag_empty_batch": "flag_empty_batch"},
    )
    graph.add_edge("build_report", END)
    graph.add_edge("flag_empty_batch", END)

    return graph.compile()


def main() -> None:
    """Execute the offline ingestion pipeline and assert quality invariants."""
    app = build_ingestion_graph()
    result: IngestionState = app.invoke(
        {
            "raw_records": RAW_RECORDS,
            "loaded_docs": [],
            "normalized_docs": [],
            "accepted_docs": [],
            "duplicates": [],
            "errors": [],
            "status": "",
        }
    )

    accepted_sources = [d["metadata"]["source"] for d in result["accepted_docs"]]  # type: ignore[index]
    print(f"Loaded raw docs:   {len(result['loaded_docs'])}")
    print(f"Accepted docs:     {len(result['accepted_docs'])}")
    print(f"Duplicates found:  {len(result['duplicates'])} -> {result['duplicates']}")
    print(f"Errors captured:   {len(result['errors'])} -> {result['errors']}")
    print(f"Status:            {result['status']}")
    print(f"Accepted sources:  {accepted_sources}")

    # Verify HTML stripped scripts/styles, dedup caught normalized copy, errors quarantined.
    assert result["status"] == "partial_success"
    assert len(result["accepted_docs"]) == 3
    assert result["duplicates"] == ["docs/rag-copy.md"]
    assert len(result["errors"]) == 2
    html_doc = next(
        d for d in result["accepted_docs"] if d["metadata"]["source"] == "web/guide.html"  # type: ignore[index]
    )
    assert "alert(1)" not in str(html_doc["page_content"])
    assert "color:red" not in str(html_doc["page_content"])
    assert "Use typed state." in str(html_doc["page_content"])
    md_doc = next(
        d for d in result["accepted_docs"] if d["metadata"]["source"] == "docs/rag.md"  # type: ignore[index]
    )
    assert md_doc["metadata"]["owner"] == "platform"  # type: ignore[index]
    print("\nAll assertions passed!")


if __name__ == "__main__":
    main()
