# Notes — Document Loaders

> Module: **11 — RAG with LangGraph** | Subtopic: **02 — Document Loaders**

## 1. Introduction

Before a document can be chunked, embedded, or retrieved, it must be **loaded** from its native format (PDF, HTML, Markdown, JSON, CSV, Confluence, Notion, SQL, or object storage) into a uniform internal structure. In practice, poor extraction—broken tables, duplicated navigation bars, stripped headings, garbled Unicode, or missing metadata—causes more production RAG failures than choice of LLM or vector database.

Orchestrating document loading inside a **LangGraph `StateGraph`** turns brittle batch scripts into explicit pipelines with validation, normalization, SHA-256 deduplication, and dead-letter error quarantine.

## 2. What Is the Concept

A **document loader** converts raw source bytes or records into standardized `Document` objects containing:

- `page_content`: Clean, extracted textual representation ready for downstream chunking.
- `metadata`: Structured key-value provenance describing where the text came from, who owns it, when it was modified, and how it was parsed.

## 3. Why It Is Important

- **Garbage In, Garbage Out:** OCR artifacts, HTML `<script>` blocks, and mangled table columns silently poison embeddings and retrieval.
- **Incremental Syncing:** Content hashes and `updated_at` timestamps avoid re-embedding unchanged documents on every pipeline run.
- **Citations & Trust:** Without `source`, `page`, or `url` metadata, the generator cannot attribute answers accurately.
- **Security & ACLs:** Attaching `tenant_id`, `role`, or `visibility` at load time enables hard pre-filtering before retrieval.
- **Fault Isolation:** Quarantining one corrupted file prevents an entire ingestion batch from crashing.

## 4. Core Concepts & Terminology

- **`BaseLoader`:** Abstract interface defining `load()` (eager list) and `lazy_load()` (memory-efficient iterator/generator).
- **Provenance Metadata:** Identifying attributes (`doc_id`, `source`, `loader`, `ingested_at`, `page_number`).
- **Normalization:** Deterministic text cleanup (UTF-8 normalization, CRLF -> LF, collapsing excessive blank lines, stripping scripts/styles).
- **Content Hash:** Cryptographic digest (e.g., SHA-256) of normalized text used to detect exact duplicates and unchanged re-runs.
- **Boilerplate Stripping:** Removing repeated headers, footers, cookie banners, and navigation menus from HTML/PDF extracts.
- **Dead-Letter Quarantine:** Capturing failed or empty records with diagnostic reasons for inspection without aborting the batch.

## 5. How It Works Internally

A robust ingestion graph runs these stages sequentially (or fans out via LangGraph `Send` for large batches):

1. **Dispatch by Format (`load_raw`):** Selects the right parser based on MIME type, file extension, or record `kind` (Markdown, JSON, CSV, HTML, PDF).
2. **Parse & Capture Errors:** Wraps each parser so malformed payloads produce structured error entries rather than unhandled exceptions.
3. **Normalize (`normalize_docs`):** Strips HTML scripts/tags, normalizes line endings, collapses excess whitespace, and filters empty extracts.
4. **Deduplicate & Enrich (`deduplicate_docs`):** Computes SHA-256 digests of normalized content, drops exact duplicates, assigns deterministic `doc_id`s, and computes stats (word count, character count).
5. **Finalize (`summarize_report`):** Produces clean accepted documents alongside rejected/duplicate audit logs for observability.

## 6. Architecture & Execution Flow

```mermaid
flowchart TD
    S((START)) --> L["load_records (dispatch by format)"]
    L --> N["normalize_and_validate"]
    N --> D["deduplicate_by_hash"]
    D --> C{"Any Accepted Docs?"}
    C -- "Yes" --> R["build_ingestion_report"]
    C -- "No" --> Q["flag_empty_batch"]
    R --> E((END))
    Q --> E
```

## 7. Important APIs, Classes, Methods & Parameters

| API / Symbol | Package | Purpose & Key Parameters |
| :--- | :--- | :--- |
| `Document(page_content, metadata)` | `langchain_core.documents` | Standard container for text (`str`) and provenance (`dict[str, Any]`). |
| `BaseLoader.load()` | `langchain_core.document_loaders` | Loads all documents eagerly into memory as `list[Document]`. |
| `BaseLoader.lazy_load()` | `langchain_core.document_loaders` | Yields documents one by one to keep memory usage flat on large corpora. |
| `StateGraph` / `START` / `END` | `langgraph.graph` | Orchestrates extraction, validation, deduplication, and quarantine nodes. |
| `hashlib.sha256` | Python stdlib | Produces deterministic content fingerprints for incremental syncs. |
| `html.parser.HTMLParser` | Python stdlib | Lightweight streaming HTML text extractor ignoring `<script>`/`<style>`. |
| `unicodedata.normalize("NFKC", text)` | Python stdlib | Canonicalizes visually identical Unicode glyphs and ligatures. |

## 8. Syntax & Code Explanations

```python
import hashlib
import unicodedata


def normalize_text(raw: str) -> str:
    text = unicodedata.normalize("NFKC", raw)
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    lines = [" ".join(line.split()) for line in text.split("\n")]
    cleaned = "\n".join(line for line in lines if line)
    return cleaned.strip()


def content_hash(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()[:16]
```

- **Why `NFKC` normalization?** PDFs frequently contain ligatures like `ﬁ` (`U+FB01`) instead of `fi`; `NFKC` fixes them so lexical search and tokenizers match properly.
- **Why hash *normalized* text?** Minor whitespace or `\r\n` changes shouldn't trigger expensive re-embedding of unchanged content.

## 9. Step-by-Step Implementation

1. Define an input record contract (`source`, `kind`, `raw_content`, `metadata`).
2. Implement format-specific parsers (Markdown with frontmatter stripping, HTML with `<script>`/`<style>` removal, JSON flattening, CSV row serialization).
3. Wrap each parse call in targeted error handling so bad payloads land in `errors`.
4. Normalize text with `NFKC`, unified newlines, and empty-content checks.
5. Hash normalized text and drop duplicates while logging skipped sources.
6. Wire the stages into a LangGraph `StateGraph` with explicit conditional reporting and run assertions verifying counts, metadata preservation, and error capture.

## 10. Practical Examples

See [code/01_document_loaders.py](./code/01_document_loaders.py) for a complete offline multi-format loader graph supporting:

- Markdown (with optional YAML-style frontmatter parsed into metadata).
- HTML (removing `<script>` and `<style>` blocks cleanly with stdlib `HTMLParser`).
- JSON (extracting structured fields into readable sentences plus metadata).
- CSV (converting rows into labeled key-value sentences).
- Automatic duplicate detection via SHA-256 hash and safe quarantine of malformed JSON or blank documents.

In production, swap the in-memory parsers for LangChain integrations (e.g., `langchain_community` or dedicated doc-parsing APIs) while keeping the validation, hashing, and quarantine graph unchanged.

## 11. Expected Output

*Illustrative output (the audit environment validates syntax with `py_compile`; `langgraph` is not preinstalled here):*

```text
Loaded raw docs:   4
Accepted docs:     3
Duplicates found:  1
Errors captured:   2
Status:            partial_success
Accepted sources:  ['docs/rag.md', 'web/guide.html', 'data/faq.csv']
Errors:            [{'source': 'data/broken.json', 'reason': 'parse_error: ...'}, {'source': 'docs/empty.md', 'reason': 'empty_content'}]

All assertions passed!
```

## 12. Real-World Applications

- **Enterprise Knowledge Sync:** Polling Confluence, SharePoint, and Git repositories with hash-based incremental updates.
- **Documentation Crawlers:** Converting static HTML docs into clean Markdown/text while stripping navbars and footers.
- **Support Ticket & FAQ Ingestion:** Serializing CSV/JSON exports into searchable `Document` objects with product and date tags.
- **Regulatory PDF Pipelines:** Separating text extraction, table preservation, and OCR fallback with dead-letter review queues.

## 13. Advantages & Limitations

| Advantages | Limitations |
| :--- | :--- |
| Consistent `Document` contract across all formats | Complex PDFs, scanned images, and multi-column tables still need specialized parsers |
| Content hashing cuts re-embedding costs drastically | Exact hash dedup misses near-duplicates (use MinHash/SimHash when needed) |
| Error quarantine prevents single-file batch failures | Over-aggressive boilerplate stripping can accidentally drop meaningful content |
| Provenance metadata enables ACLs and citations | Format changes upstream (HTML redesigns) require parser regression tests |

## 14. Common Mistakes & Troubleshooting

- **Calling `load()` on Huge Directories:** Causes out-of-memory crashes; stream with `lazy_load()` and batch downstream.
- **Keeping `<script>`, `<style>`, or SVG Paths in HTML:** Pollutes embeddings with CSS/JavaScript tokens.
- **Losing Frontmatter or File Paths:** Stripping YAML headers without copying fields like `author`, `title`, or `updated_at` into `metadata`.
- **Ignoring Encoding Errors:** Opening files without `encoding="utf-8"` causes platform-dependent crashes on Windows (`cp1252`).
- **Silent Swallowing of Exceptions:** Catching errors without logging `source` and `reason` hides missing critical documents.

## 15. Best Practices

- Always specify `encoding="utf-8"` explicitly and apply Unicode `NFKC` normalization.
- Separate **raw extraction** from **normalization** and **deduplication** so each stage is independently testable.
- Record `loader` name and `parser_version` in metadata so you know which documents need reprocessing after a parser upgrade.
- Keep structured numeric/date fields in `metadata` rather than burying them solely inside prose text.
- Track ingestion metrics per run: `total_seen`, `accepted`, `duplicates`, `empty`, and `errors`.

## 16. Comparison with Related Concepts

| Concept | Role in RAG Pipeline | Primary Output |
| :--- | :--- | :--- |
| **Document Loader** | Extract raw text & metadata from native sources | Standardized `Document` list/stream |
| **Text Splitter / Chunker** | Break documents into retrieval-sized pieces | Smaller `Document` chunks with inherited metadata |
| **ETL / ELT Pipeline** | Broad data movement across databases & warehouses | Analytics tables or blob storage |
| **Incremental Indexing** | Sync only added, modified, or deleted records | Up-to-date vector/lexical store with no stale ghosts |

## 17. Key Takeaways

- High-quality text extraction and rich metadata are the highest-leverage foundation in RAG.
- Always normalize text, hash for deduplication, and quarantine malformed or empty records instead of failing entire batches.
- LangGraph `StateGraph` models multi-stage ingestion cleanly with explicit error audits and conditional status reporting.

## 18. Interview Questions & Answers

1. **Q: Why does `lazy_load()` matter compared to `load()` in production ingestion?**
   - **A:** `load()` materializes every document in RAM simultaneously, risking OOM failures on large folders or web crawls. `lazy_load()` yields documents as a generator so you can stream, chunk, embed, and upsert in bounded memory batches.

2. **Q: How do you handle document updates and deletions in an incremental RAG ingestion pipeline?**
   - **A:** Track a stable `source_id` alongside `content_hash`. If the hash matches the last run, skip re-embedding. If it changed, upsert new chunks and delete old chunks belonging to that `source_id`. If a `source_id` disappears from the authoritative listing, prune its chunks to avoid stale answers.

3. **Q: Why normalize Unicode (`NFKC`) before hashing and chunking?**
   - **A:** PDFs and copied web text frequently mix smart quotes, non-breaking spaces, and ligatures (`ﬁ`, `ﬂ`). Normalizing ensures consistent hashing, clean tokenization, and accurate keyword matching.

4. **Q: What should happen when one document out of 10,000 fails to parse?**
   - **A:** Never abort the entire job silently or loudly lose progress. Record the failing `source`, exception type, and message in a dead-letter quarantine list/queue, continue ingesting the remaining valid documents, and alert when the error rate exceeds a threshold.

5. **Q: How should CSV or JSON rows be formatted for RAG?**
   - **A:** Convert key fields into readable labeled prose (e.g., `Question: ... Answer: ...`) so semantic embeddings capture context, while also copying filterable attributes (`category`, `region`, `date`) into `metadata` for exact pre-filtering.

## 19. Official Documentation & References

- [LangChain RAG Documentation](https://docs.langchain.com/oss/python/langchain/rag)
- [LangGraph Use the Graph API](https://docs.langchain.com/oss/python/langgraph/use-graph-api)
- [LangGraph Overview](https://docs.langchain.com/oss/python/langgraph/overview)
- [LangGraph Python API Reference](https://reference.langchain.com/python/langgraph/)
- [LangGraph GitHub Repository](https://github.com/langchain-ai/langgraph)
