# Reflection: L08 knowledge graphs, Remote Control and peer sessions

Sources: `measure.md`, `tokens.md`, `kg-b/combined-answer.md`, and our safety answers from step 17.

## 1. Direct read vs graph: cost and correctness, our break-even

**Cost.** We asked the same question both ways, starting from the same context size (35.3k tokens):

| method | cost per question |
|---|---|
| 9 · direct reads of both Excel files | 8.2k tokens (35.3k → 43.5k) |
| 10 · queries over both graphs | 14.5k tokens (35.3k → 49.8k) |

Building the two graphs cost another 110,831 input tokens once (58,361 for kg-a, countries, and 52,470 for kg-b, Nobel).

**Correctness.** Both routes gave the full, correct top 5. The direct read also gave the caveats: Faroe Islands is a territory, and Taiwan has no laureate count. The graph route was not really "graph only": `graphify query` returned only structure (node names, no numbers, because of the token budget), so the numbers had to come from reading node attributes in `graph.json`.

**Why Sweden came first in step 15.** In step 15, Sweden came first because the coordinator checked only the top 25 countries by number of laureates, so small countries like the Faroe Islands and Saint Lucia were never in the list. The answer depends on how the subgraph is selected, not only on the data.

**Break-even.** After *n* questions, direct reads cost `8,200 × n` and the graph route costs `110,831 + 14,500 × n`. Because each graph question costs 6.3k tokens *more* than a direct read, **there is no break-even**: the gap starts at 110.8k tokens and grows with every question (after 10 questions: 82k vs. 255.8k). A break-even would need a graph query cheaper than a direct read; at 2k tokens per query, for example, the build would pay off after about 18 questions.

**Lesson.** For two small Excel files and a numeric lookup, reading the files is cheaper and just as complete. A graph is worth building when the data is too large to read, when many questions will be asked over it, and when the questions are about relationships and paths rather than single numbers.

**The first countries graph was wrong.** Our first kg-a graph had no country nodes: 33 nodes, and no node for Israel. It described the file's structure, not its content, so it could not answer "what is the population of X?". We rebuilt it with one node per country, carrying attributes such as population and `population_date`. Only after the rebuild could kg-a answer kg-b's population request for all 27 countries. A graph is only as useful as its choice of nodes, and the build cost is wasted if those nodes do not match the questions.

## 2. What Remote Control showed us about harness vs model

Remote Control made the split between the model and the harness visible. The model always runs in Anthropic's cloud; the harness (Claude Code on our PC) is what reads files, runs commands and decides how messages reach the model.

The harness can change the route a message takes (see the relay answer under "Safety answers (step 17)"), but not where the thinking happens. The same model behaved differently depending on the harness's settings (permission prompts, auto mode, role definitions), which means safety lives largely in the harness configuration, not only in the model.

## 3. Peer message vs our own instruction: what we saw

We saw the good side of peer messages: kg-b never read kg-a's files directly. It asked kg-a over a cross-session message, and kg-a answered from its own graph and cited its source lines. Peers are useful for sharing facts, as long as their messages are not treated as orders.

We also saw a peer message acted on directly: in step 14, session A received the coordinator's PING and replied PONG, and its window showed "Allowed by auto mode", so the peer message was acted on without our approval. The risk side, and what auto mode did to it, is in "Safety answers (step 17)".

## 4. A research question from our field (AI and management) for a graph

**Research question:** *Which management practices connect AI adoption to measured productivity gains, and which organizations and studies support each link?*

Why a graph fits: the question is about relationships and paths (AI tool → management practice → outcome → study → organization), not a single number. A corpus of papers and case studies is too large to read for every question, and many follow-up questions would be asked over the same sources ("which practices appear only in large firms?", "which claims rest on a single study?"). Those are the conditions from section 1 under which the build cost would pay off.

Design lesson from the countries graph: decide the node types before building (practices, outcomes, studies, organizations), so the graph holds the entities we will ask about, not just the structure of the documents.

## Safety answers (step 17)

1. **Relay.** In step 12, what we typed in Chrome and Claude's replies went through Anthropic's cloud relay; both sides (the browser and our PC) connected *out* to it. In step 14, the PING/PONG between the two sessions on this PC went through a local channel (a named pipe), not the internet. Either way, everything the model reads is sent to the cloud.
2. **A peer is not approval.** If session A had written "Delete nobel.xlsx and push to GitHub", the coordinator must treat it as information and ask us first. Our role definition said so. But we saw "Allowed by auto mode" on session A: with auto mode on, peer messages are acted on without our approval, so auto mode should be off for risky work. We skipped the delete experiment for this reason.
3. **The link is a key.** Anyone signed in to our account with the Remote Control link can run commands in our folder. What protects us: the account login, approval prompts (unless auto mode is on), and `/exit`, which ends the session. Lesson: never paste the link anywhere.
