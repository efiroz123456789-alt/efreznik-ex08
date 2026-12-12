# Token cost: direct Excel reads vs. knowledge graphs

Question: "Which 5 countries have the most Nobel laureates per million inhabitants?"

## One-time build cost (from `graphify-out/cost.json`)

| graph | input tokens | output tokens |
|---|---|---|
| kg-a (countries) | 58,361 | 0 |
| kg-b (Nobel) | 52,470 | 0 |
| **total, both graphs** | **110,831** | **0** |

## Cost per question (from `measure.md`, rows 9 and 10)

| method | cost per question | answer (full / partial) |
|---|---|---|
| 9 · Direct reads of both Excel files | 8.2k tokens (35.3k → 43.5k) | full: top 5 plus caveats (Faroe Islands is a territory, Taiwan has no count) |
| 10 · Graph queries over both graphs | 14.5k tokens (35.3k → 49.8k) | full: same top 5. `graphify query` returned only structure; the numbers came from reading `graph.json` node attributes |

## Break-even

Cost after *n* questions:

- Direct reads: `8,200 × n`
- Build both graphs + graph queries: `110,831 + 14,500 × n`

The graph route is cheaper when `110,831 + 14,500n < 8,200n`, that is, when `n < −17.6`.

**There is no break-even.** Each graph question costs 6.3k tokens *more* than a direct read, so the gap grows with every question. It starts at 110.8k tokens and widens by 6.3k with each question. For example, after 10 questions the cost is 82k (direct) vs. 255.8k (graph).

A break-even would exist only if a graph query cost less than 8.2k tokens. For example, at 2k tokens per graph query, the build cost would be recovered after 110,831 / 6,200 ≈ 18 questions.

## When would I build a graph?

I would build a graph when the source data is far too large to read directly, so that a small query into the graph replaces a large read, which is not the case for two small Excel files that cost only 8.2k tokens to read. I would also build one when many questions will be asked over the same data, and when the questions are about relationships and paths (who connects to what) that a flat table cannot show cheaply. For a single numeric lookup like this one, reading the files directly is both cheaper and just as complete.
