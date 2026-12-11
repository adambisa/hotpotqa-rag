# hotpotqa-rag

Multi-hop question answering over Wikipedia, evaluated on HotpotQA. A two-hop retriever finds both pages a question needs far more often than single-pass search. With a local 7B model, no training, and retrieval over the whole corpus, it reaches **49.4 EM / 62.5 F1**, above the original HotpotQA distractor baseline (44.4 / 58.3).

All numbers are from 500 held-out HotpotQA dev questions (distractor setting), retrieving from all ~5.9k paragraphs at once.

## How it works

HotpotQA questions need two pages, and the second page is usually found only through an entity named on the first one (the "bridge").

1. **Hop 1:** vector + full-text search, fused with RRF, then reranked by a cross-encoder.
2. **Bridge:** the LLM reads the top 2 pages and names the entity to look up next.
3. **Hop 2:** search again with question + bridge.
4. **Merge:** combine both hops and rerank against question + bridge.
5. **Answer:** the LLM answers from the top 5 pages.

Stack: Postgres + pgvector, `bge-small-en-v1.5` embeddings, `bge-reranker-base` cross-encoder, `qwen2.5:7b` via Ollama, with LLM calls cached in Postgres.

## Results

**Answers** (EM / F1)

| Passages | EM | F1 |
|---|---|---|
| rerank top 5 | 40.4 | 51.9 |
| **multihop top 5** | **49.4** | **62.5** |
| gold pages (ceiling) | 60.4 | 74.6 |

**Retrieval, bridge questions:** % of questions with both gold pages in the top k

| Retriever | @2 | @5 | @10 |
|---|---|---|---|
| full-text | 17.6 | 34.8 | 51.2 |
| vector | 40.7 | 71.3 | 82.8 |
| hybrid (RRF) | 36.5 | 66.7 | 81.4 |
| rerank | 54.9 | 72.3 | 74.5 |
| **multihop** | **75.7** | **90.4** | **94.1** |

On comparison questions both entities are named in the question, so one search is enough: rerank and multihop both reach 91.3 / 98.9 / 100.

Notes:
- Hybrid search never beat plain vector search here, because full-text search is much weaker on this data. It is kept only as the reranker's candidate list.
- Reranking lifts @2 but caps @10, because it only reorders the top 20 candidates.
- Not "beats the paper": the 2018 baseline is a trained model. The point is that a training-free pipeline with a small local model clears it.

## How to run

Needs Docker, [uv](https://docs.astral.sh/uv/) and [Ollama](https://ollama.com).

**1. Database** (Postgres 17 + pgvector on port 5555)

```bash
cp .env.example .env
docker compose up -d
docker exec -i rag-db psql -U postgres -d rag < db/schema.sql
```

**2. Data and embeddings**

```bash
uv sync
# HotpotQA dev set, distractor setting (7,405 questions)
uv run python -c "from datasets import load_dataset; load_dataset('hotpotqa/hotpot_qa', 'distractor', split='validation').to_json('data/raw/hotpot_dev_distractor.jsonl')"
uv run python ingest.py             # 100 dev questions from data/sample/golden100.json
uv run python ingest.py --heldout   # + 500 held-out questions, disjoint from those
uv run python embeddings.py
ollama pull qwen2.5:7b
```

**3. Evaluate** (the results above use the held-out split)

```bash
uv run python evaluate.py --retriever multihop --scope global --split heldout
uv run python qa_eval.py --source multihop --split heldout --limit 500
```

**4. Demo replay**

```bash
uv run python extract_traces.py
cd demo && npm install && npm run dev
```

## License

Code: [MIT](LICENSE).

Data: `data/sample/golden100.json` and `demo/traces.json` contain text from [HotpotQA](https://hotpotqa.github.io/) (Yang et al., 2018), which is licensed [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/). Those files are shared under the same license.
