# 04 — Coding Challenges

Timed, end-to-end engineering challenges and debugging labs modeled on real production incidents and senior AI engineering take-home screens.

## Learning Objectives

- Diagnose and repair buggy LangGraph workflows (`InvalidUpdateError`, infinite cycles, lost checkpoints, duplicate side effects).
- Design bounded retry/reflection loops from ambiguous requirements.
- Build deterministic, mock-tested agentic pipelines without external API dependencies.

## Prerequisites

- [01 — Beginner Exercises](../01-beginner-exercises/README.md)
- [02 — Intermediate Exercises](../02-intermediate-exercises/README.md)
- [03 — Advanced Exercises](../03-advanced-exercises/README.md)

## Lesson Contents

| Path | Description |
| :--- | :--- |
| [notes.md](./notes.md) | Challenge rubric, debugging methodology, and solution architecture notes |
| [code/01_coding_challenge_solutions.py](./code/01_coding_challenge_solutions.py) | Reference offline solutions for core coding challenges |
| [references.md](./references.md) | Official docs for testing, debugging, and fault tolerance |

## Run the Example

```bash
python 16-practice-and-assessments/04-coding-challenges/code/01_coding_challenge_solutions.py
```

## Official Documentation

- [Testing LangGraph Apps](https://docs.langchain.com/oss/python/langgraph/test)
- [Durable Execution](https://docs.langchain.com/oss/python/langgraph/durable-execution)
