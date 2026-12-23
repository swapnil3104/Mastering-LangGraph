# Notes — Document Chunking

> Module: **11 — RAG with LangGraph** | Subtopic: **03 — Document Chunking**

## 1. Introduction

Embedding models compress an entire piece of text into a single vector of fixed length. If you embed a 20-page manual as one vector, subtle facts cancel each other out and retrieval fails. Conversely, if you split text every 5 words, pronouns like "it" or "this policy" lose their antecedents. **Document chunking** balances semantic focus against contextual completeness.

## 2. What Is the Concept

Chunking divides loaded `Document` objects into smaller, overlapping, metadata-preserving units suitable for embedding, indexing, and prompt injection. Good chunking respects natural document boundaries—sections, paragraphs, sentences, code blocks, and tables—whenever possible.

## 3. Why It Is Important

- **Sharpens Embeddings:** Focused chunks represent one coherent idea, yielding cleaner cosine similarity rankings.
- **Fits Model Limits:** Keeps text inside embedding token limits and LLM prompt budgets.
- **Improves Precision & Recall:** Returning 3 targeted paragraphs beats returning 1 massive chapter filled with unrelated noise.
- **Enables Accurate Citations:** Chunk-level IDs and section headings point users straight to the right passage.

## 4. Core Concepts & Terminology

- **`chunk_size`:** Target maximum length (measured in characters or, preferably, tokens) of each chunk.
- **`chunk_overlap`:** Shared tail/head text repeated across adjacent chunks (commonly 10–20% of `chunk_size`) to preserve boundary facts.
- **Fixed-Size Chunking:** Sliding window slicing strictly by character/token count; fast but cuts mid-sentence.
- **Recursive Chunking:** Splits hierarchically using ordered separators (`["\n\n", "\n", ". ", " ", ""]`) until pieces fit `chunk_size`.
- **Structure-Aware Chunking:** Splits along Markdown headings, HTML tags, AST nodes (for code), or page sections.
- **Semantic Chunking:** Computes sentence embedding similarity shifts and inserts splits where topic coherence drops.
- **Parent-Child (Small-to-Big) Chunking:** Indexes small child chunks for sharp retrieval, then swaps in their larger parent section at generation time.

## 5. How It Works Internally

A LangGraph chunking workflow can route each document dynamically based on format or structure:

1. **Inspect Document:** Checks `metadata["format"]` or detects Markdown headings (`#`, `##`).
2. **Route to Strategy (`select_strategy`):** Chooses `markdown`, `recursive`, or `fixed` chunker via conditional edges.
3. **Split & Annotate:** Emits chunks with `chunk_id`, `parent_doc_id`, `chunk_index`, `section_heading`, `strategy`, and `char_len`.
4. **Validate Quality (`audit_chunks`):** Checks size bounds, flags empty/oversized chunks, and verifies overlap and metadata inheritance.

## 6. Architecture & Execution Flow

```mermaid
flowchart TD
    S((START)) --> IN["inspect_document"]
    IN --> R{"strategy?"}
    R -- "fixed" --> FX["fixed_size_chunk"]
    R -- "recursive" --> RC["recursive_chunk"]
    R -- "markdown" --> MD["markdown_header_chunk"]
    FX --> AU["audit_chunks"]
    RC --> AU
    MD --> AU
    AU --> E((END))
```

## 7. Important APIs, Classes, Methods & Parameters

| API / Symbol | Package | Purpose & Key Parameters |
| :--- | :--- | :--- |
| `RecursiveCharacterTextSplitter` | `langchain_text_splitters` | Splits text using `separators`, `chunk_size`, `chunk_overlap`, and `length_function`. |
| `MarkdownHeaderTextSplitter` | `langchain_text_splitters` | Splits Markdown along configured `(header_syntax, metadata_key)` pairs. |
| `CharacterTextSplitter` | `langchain_text_splitters` | Splits on a single separator with optional overlap. |
| `StateGraph` / `add_conditional_edges` | `langgraph.graph` | Routes documents to format-appropriate splitters and runs quality audits. |
| `Document.metadata` | `langchain_core.documents` | Carries `parent_doc_id`, `chunk_index`, and `section_heading` into downstream indexes. |

## 8. Syntax & Code Explanations

```python
def recursive_split(
    text: str,
    chunk_size: int = 200,
    chunk_overlap: int = 30,
    separators: tuple[str, ...] = ("\n\n", "\n", ". ", " "),
) -> list[str]:
    ...
```

- **Why ordered separators?** The splitter prefers breaking between paragraphs (`\n\n`) before falling back to lines (`\n`), sentences (`. `), or words (` `). That keeps coherent paragraphs intact whenever they fit `chunk_size`.
- **Why overlap?** When two clauses span a boundary, repeating the last `chunk_overlap` characters at the start of the next chunk preserves relational context without bloating index size dramatically.

## 9. Step-by-Step Implementation

1. Define `ChunkState` holding input `text`, `doc_id`, chosen `strategy`, `chunk_size`, `chunk_overlap`, output `chunks`, and audit `stats`.
2. Implement three pure-Python splitters: `fixed_size_split`, `recursive_split`, and `markdown_header_split`.
3. Attach contextual metadata (`parent_doc_id`, `chunk_index`, `section`, `strategy`, `char_len`) to every emitted chunk.
4. Build an `audit_chunks_node` computing `count`, `min_len`, `max_len`, `avg_len`, and `oversized_count`.
5. Compile the conditional `StateGraph` and run the same Markdown document through all three strategies, asserting bounds and heading preservation.

## 10. Practical Examples

See [code/01_document_chunking.py](./code/01_document_chunking.py). It runs all three strategies offline on a multi-section technical document and prints comparative metrics plus sample chunks.

In production, swap in `langchain_text_splitters` (`RecursiveCharacterTextSplitter.from_tiktoken_encoder` or `MarkdownHeaderTextSplitter`) so `chunk_size` matches your embedding model's exact tokenizer rather than raw character count.

## 11. Expected Output

*Illustrative output (the audit environment validates syntax with `py_compile`; `langgraph` is not preinstalled here):*

```text
Strategy: fixed     | count=5 | min=72  | max=180 | avg=152.4 | oversized=0
Strategy: recursive | count=5 | min=68  | max=179 | avg=145.0 | oversized=0
Strategy: markdown  | count=3 | min=158 | max=235 | avg=190.7 | oversized=0
Sample markdown chunk metadata: {'parent_doc_id': 'doc-arch', 'section': 'Vector Indexing', 'strategy': 'markdown', 'chunk_index': 1, 'char_len': 179}

All assertions passed!
```

## 12. Real-World Applications

- **API & Code Docs:** Heading- and AST-aware chunking prevents splitting function bodies away from their docstrings.
- **Legal Contracts:** Clause-based splitting keeps numbered obligations and exceptions together.
- **Customer Support Wikis:** Small-to-big chunking finds exact policy sentences while feeding the full FAQ card to the generator.
- **Financial Filings:** Table-aware chunking preserves row headers alongside numerical cells.

## 13. Advantages & Limitations

| Strategy | Advantages | Limitations |
| :--- | :--- | :--- |
| **Fixed-Size** | Simple, predictable sizes, zero parsing cost | Breaks sentences, code, and paragraphs arbitrarily |
| **Recursive** | Strong general-purpose default; respects paragraphs | Ignores semantic topic shifts within long dense prose |
| **Markdown / Structure-Aware** | Preserves headings, hierarchy, and contextual labels | Requires consistent upstream formatting; uneven section sizes |
| **Semantic Chunking** | Splits on true topic transitions | Extra embedding calls at index time; sensitive to threshold tuning |

## 14. Common Mistakes & Troubleshooting

- **Measuring Only Characters When Models Limit Tokens:** Dense code or URLs pack far more tokens per character than English prose; use token-aware lengths in production.
- **Zero Overlap on Narrative Text:** Causes missed facts when subject and value sit across a chunk split.
- **Excessive Overlap (>50%):** Doubles storage/embedding cost and fills top-$k$ retrieval with redundant copies of the same paragraph.
- **Orphaned Headings / Tables:** A heading stranded at the end of chunk $n$ while its body starts chunk $n+1$. Prepend the active heading (`Section: X\n...`) to every child chunk!
- **Dropping Metadata on Split:** Make sure every chunk inherits `source`, `title`, `tenant_id`, and `updated_at` from its parent document.

## 15. Best Practices

- Start with **recursive chunking** (e.g., 400–600 tokens, 10–15% overlap) or **structure-aware + recursive fallback** for Markdown/HTML.
- Prepend document title and section breadcrumb to each chunk before embedding (**contextual headers**).
- Never assume one universal `chunk_size`: benchmark 2–3 sizes against your evaluation dataset ([11 — RAG Evaluation](../11-rag-evaluation/README.md)).
- Keep tables and short code blocks intact when possible; use parent-child linking if they exceed retrieval chunk targets.

## 16. Comparison with Related Concepts

| Concept | When It Happens | Problem Solved |
| :--- | :--- | :--- |
| **Document Chunking** | Offline indexing | Right-sizing text units for sharp retrieval |
| **Contextual Retrieval** | Offline indexing | Prepending doc/section summary context to isolated chunks |
| **Reranking** | Online retrieval | Re-scoring candidate chunks more accurately after vector search |
| **Parent-Child Retrieval** | Offline + Online | Decoupling small retrieval unit from larger generation unit |

## 17. Key Takeaways

- Chunking directly governs retrieval precision, recall, and citation clarity.
- Prefer structure-aware splitting followed by recursive fallback over blind fixed-size slicing.
- Include modest overlap (10–20%), propagate parent metadata, and validate chunk distributions quantitatively before indexing.

## 18. Interview Questions & Answers

1. **Q: How do you pick the right `chunk_size` and `chunk_overlap`?**
   - **A:** Match `chunk_size` to the granularity of expected questions: factoid lookups favor smaller chunks (150–350 tokens); conceptual or procedural queries favor larger chunks (400–800 tokens). Start with 10–15% overlap and tune empirically using Recall@K and faithfulness on a labeled eval set.

2. **Q: Why does prepending section headings to chunks help retrieval?**
   - **A:** Isolated body paragraphs often say "it expires after 30 days" without naming the policy. Adding `Document: Billing | Section: Refund Window` embeds the missing entity directly into the chunk vector and gives the generator clear attribution.

3. **Q: What is parent-child (small-to-big) chunking?**
   - **A:** You index small child chunks (e.g., 150 tokens) for high-precision similarity matching, store a `parent_id` pointing to a larger section (e.g., 800 tokens), and pass the full parent section to the LLM after retrieval so surrounding context is never lost.

4. **Q: When does fixed-size chunking fail badly?**
   - **A:** On structured content like Markdown tables, JSON records, code functions, and legal clauses—mid-record cuts sever keys from values, headers from columns, and obligations from exceptions.

5. **Q: What validation metrics should you inspect after chunking a corpus?**
   - **A:** Check chunk count, min/median/p95/max length (flagging empty and oversized chunks), percentage of chunks containing valid metadata/headings, and a manual spot check of random boundary transitions.

## 19. Official Documentation & References

- [LangChain RAG Documentation](https://docs.langchain.com/oss/python/langchain/rag)
- [LangGraph Use the Graph API](https://docs.langchain.com/oss/python/langgraph/use-graph-api)
- [LangGraph Overview](https://docs.langchain.com/oss/python/langgraph/overview)
- [LangGraph Python API Reference](https://reference.langchain.com/python/langgraph/)
- [LangGraph GitHub Repository](https://github.com/langchain-ai/langgraph)
