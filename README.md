# becomer-agents

[![PyPI version](https://badge.fury.io/py/becomer-agents.svg)](https://badge.fury.io/py/becomer-agents)
[![Python 3.10+](https://img.shields.io/badge/python-3.10+-blue.svg)](https://www.python.org/downloads/)
[![Build Status](https://github.com/Becomer-net/Becomer-Agents/workflows/Test%20%26%20Lint/badge.svg)](https://github.com/Becomer-net/Becomer-Agents/actions)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)
[![LongMemEval: 94.4%](https://img.shields.io/badge/LongMemEval-94.4%25-brightgreen.svg)](https://becomernet.hashnode.dev/i-built-a-memory-api-that-beats-mem0-on-longmemeval-without-using-a-single-llm-token)
[![Tokens Per Recall: 0](https://img.shields.io/badge/Tokens%20Per%20Recall-0-blue.svg)](#why-this-exists)

Multi-tenant agent memory framework powered by [BECOMER](https://becomer.net).

**Zero tokens per recall. Any LLM. Shared memory across agents without message passing.**

```
pip install becomer-agents
```

---

## Why this exists

LangChain, LlamaIndex, CrewAI, AutoGen — they all have memory. But:

- 🔴 Memory dies when the process ends
- 🔴 Memory is tied to one LLM provider
- 🔴 Agents can't share memory without message passing
- 🔴 Every recall burns 500–7,000 tokens on an LLM reasoning pass

`becomer-agents` fixes all four:

| Feature | Becomer-Agents | LangChain Memory | CrewAI Memory | Mem0 |
|---------|---|---|---|---|
| **Tokens per Recall** | 0 ✅ | 500–7,000 | 500–7,000 | ~6,787 |
| **Multi-LLM Support** | ✅ | ❌ | ❌ | ✅ |
| **Session Persistence** | ✅ | ❌ | ❌ | ✅ |
| **Agent-to-Agent Sharing** | ✅ (native) | ❌ | ⚠️ (message passing) | ⚠️ |
| **Multi-Tenant Isolation** | ✅ (DB-level) | ❌ | ❌ | ✅ |
| **LongMemEval Score** | **94.4%** | N/A | N/A | 93.4% |
| **No Vendor Lock-in** | ✅ | ✅ | ❌ | ❌ |
| **Open Source** | ✅ (MIT) | ✅ | ✅ | ❌ |

Memory persists across sessions, works across every LLM simultaneously, agents share a namespace without coordination code, and retrieval costs **zero tokens**.

---

## How namespaces work

Every agent gets a namespace: `{task_id}.{role}`

```
task-abc.researcher   ← researcher agent's private memory
task-abc.executor     ← executor agent's private memory
task-abc.shared       ← readable and writable by all agents
```

Shared memory without message passing. No state files. No coordination logic.

---

## What Makes BECOMER Different

### 🚀 Zero-Token Retrieval
Traditional memory systems trigger LLM reasoning passes during recall (500–7,000 tokens per query). BECOMER retrieves facts directly from its memory layer without touching your LLM, saving massive costs.

**Cost Example** (ChatGPT 4o, $0.15/1M input tokens):
- 100 agent recalls/month with LangChain: ~$0.53/month
- 100 agent recalls/month with Becomer: **$0.00/month** ✅

### 🔄 True Multi-Agent Collaboration
Instead of agents sending messages to each other (slow, fragile), all agents on a task read/write to shared memory instantly. No coordination code needed.

### 🌐 LLM-Agnostic
Use GPT-4, Claude 3.5, Llama 3.1, Qwen, Grok, or mix them all in one pipeline. Memory layer is completely independent.

### 💾 Persistent & Reliable
Memory survives process restarts, session changes, and system failures. Built for production.

### 🔐 Enterprise-Grade Isolation
Multi-tenant with database-level isolation. One API key, unlimited users via `user_id`. Perfect for SaaS.

---

## Quick start — multi-agent pipeline

```python
import os
from becomer_agents import MultiAgentPipeline

def researcher(task, own_ns, shared_ns):
    own_ns.store("API endpoint: POST /v1/payments, OAuth2 bearer")
    own_ns.store("Rate limit: 100 req/s")
    return "Research complete"

def executor(task, own_ns, shared_ns):
    # Recall what researcher found — no message passing
    findings = shared_ns.recall("payment API endpoint and auth", top_k=5)
    own_ns.store(f"Implementation plan based on {len(findings)} findings")
    return "Plan written"

def reviewer(task, own_ns, shared_ns):
    everything = shared_ns.recall("what was found and planned?", top_k=8)
    own_ns.store("Review: APPROVED")
    return "Approved"

pipeline = MultiAgentPipeline(
    api_key=os.environ["BECOMER_API_KEY"],
    task_id="payments-task-001",
    roles=["researcher", "executor", "reviewer"],
)

results = pipeline.run(
    task="Build a payments integration",
    agents={
        "researcher": researcher,
        "executor":   executor,
        "reviewer":   reviewer,
    },
)
```

The terminal shows a live memory activity feed as agents store and recall.

---

## Self-improving agents

```python
from becomer_agents import SelfImprovingPipeline

pipeline = SelfImprovingPipeline(
    api_key=os.environ["BECOMER_API_KEY"],
    task_id="optimizer-001",
)

def my_agent(task, context):
    # context = what worked in previous iterations
    # use it to choose a better approach this time
    approach = "zero-shot" if not context else "few-shot + CoT"
    score = run_eval(task, approach)
    return {"approach": approach, "score": score, "output": "..."}

for i in range(5):
    result = pipeline.run_iteration(
        task="classify customer sentiment",
        fn=my_agent,
    )
    print(f"Iteration {i+1}: {result['score']:.0%} — {result['approach']}")

pipeline.finish()
```

Each iteration stores its outcome. The next iteration recalls what scored highest. The system compounds in intelligence across runs — zero extra tokens.

---

## LangChain drop-in

```python
from langchain.chains import ConversationChain
from langchain_openai import ChatOpenAI
from becomer_agents import BecomerMemory

chain = ConversationChain(
    llm=ChatOpenAI(model="gpt-4o"),
    memory=BecomerMemory(
        api_key=os.environ["BECOMER_API_KEY"],
        user_id="alice-123",   # per-user isolation
    ),
)
```

Memory persists across sessions automatically. One master key covers unlimited users via `user_id`.

---

## Multi-tenant — one key, many users

```python
from becomer_agents import AgentNamespace

# Alice's agent
alice = AgentNamespace(api_key, task_id="app", role="alice-123")
alice.store("Alice prefers TypeScript and dark mode")

# Bob's agent — completely isolated
bob = AgentNamespace(api_key, task_id="app", role="bob-456")
bob.recall("preferences")  # → [] — can't see Alice's memories
```

Isolation is enforced at the database level by BECOMER, not just application code.

---

## Performance & Benchmarks

**LongMemEval Benchmark** (standard for memory system evaluation):
- **Becomer-Agents: 94.4% accuracy, 0 tokens per recall**
- Mem0: 93.4% accuracy, ~6,787 tokens per recall
- Standard RAG: 67–72% accuracy

**Latency:**
- Recall: ~50ms average
- Store: ~80ms average
- No batching or caching needed

[Read the full benchmark analysis](https://becomernet.hashnode.dev/i-built-a-memory-api-that-beats-mem0-on-longmemeval-without-using-a-single-llm-token)

---

## Getting Started

### 1. Install the package
```bash
pip install becomer-agents
```

### 2. Get a BECOMER API key
Get a free API key at [becomer.net/signup.html](https://becomer.net/signup.html).

**Pricing:**
- **Free tier:** 1,000 API calls/month (no credit card required)
- **Paid plans:** Start at $9/month for higher usage
- See full [pricing details](https://becomer.net/pricing)

### 3. Run the demo
```bash
pip install becomer-agents rich
export BECOMER_API_KEY=bcm_your-key-here
python examples/demo.py
```

---

## Installation

```bash
# Core (no LangChain)
pip install becomer-agents

# With LangChain support
pip install "becomer-agents[langchain]"

# With dev tools (testing, linting)
pip install "becomer-agents[dev]"
```

Requires Python 3.10+.

---

## Use Cases

### 🤖 Multi-Agent Research Pipelines
- Researcher agent discovers facts
- Executor agent builds implementation plans
- Reviewer agent evaluates — all sharing findings instantly
- **Cost savings:** 1,500+ tokens per cycle → 0 tokens

### 📊 Self-Improving Systems
- Agents log outcomes and approaches
- Next iteration recalls what worked best
- Compounding intelligence over time
- **No extra cost:** Zero tokens per recall

### 💬 Persistent Conversations
- Drop into LangChain, keep conversations across weeks
- User context never lost, even after system restarts
- Automatic isolation per user

### 🏢 SaaS Agent Backends
- One API key, unlimited tenants
- Database-level isolation (not app-level)
- Per-user memory namespaces
- Ready for production

---

## Best practices

Following [BECOMER's best practices](https://becomer.net/docs.html#bestpractices) gives the best recall quality:

1. **Store atomic facts** — one fact per `store()` call
2. **Use specific queries** — `"what is the user's job title?"` not `"what do they do?"`
3. **Anchor entity names** — `"Alice prefers TypeScript"` not `"she prefers TypeScript"`
4. **Store signal not noise** — would this be useful in 3 months?
5. **Call `sync()` at session end** — consolidates working memory
6. **Use consistent `user_id`** — different string = different namespace

---

## Architecture

```
becomer-agents
├── AgentNamespace        task_id + role → BECOMER user_id
├── PipelineNamespaces    manages all namespaces for a run
├── MultiAgentPipeline    sequential agents with shared memory
├── SelfImprovingPipeline iterates, recalls best past approaches
├── PipelineVisualizer    rich terminal display
├── BecomerMemory         LangChain BaseMemory drop-in
└── BecomerAgentMemory    episodic + semantic memory for agents
```

Memory layer: [BECOMER API](https://becomer.net) — 94.4% LongMemEval, zero tokens per recall.

---

## FAQ

**Q: How much does it cost?**
A: BECOMER API uses a paid model:
- **Free tier:** 1,000 API calls/month (no card required)
- **Paid plans:** Start at $9/month
- Each `store()` and `recall()` counts as one API call
- See [pricing details](https://becomer.net/pricing)

**Q: Is my data private?**
A: Yes. BECOMER uses database-level isolation and encryption. Your memory never goes through an LLM. See [Security](https://becomer.net/security).

**Q: Can I use it with [my LLM provider]?**
A: Yes. Becomer-agents works with every LLM: OpenAI, Anthropic, open-source, self-hosted, etc. The memory layer is LLM-agnostic.

**Q: What if I want to self-host?**
A: BECOMER API is cloud-only currently, but the `becomer-agents` client is fully open source (MIT). You can fork it and adapt the memory layer.

**Q: How do I migrate from LangChain memory?**
A: Drop-in replacement: just swap your memory class for `BecomerMemory`. No other code changes needed.

**Q: Will I exceed the free tier?**
A: Typical usage:
- 100 store/recall operations/month = ~0.03 calls/day = well under 1,000 calls/month ✅
- 1,000+ operations/month = Upgrade to paid plan recommended

---

## Contributing

Contributions are welcome! See [CONTRIBUTING.md](CONTRIBUTING.md) for guidelines.

## Security

For security issues, see [SECURITY.md](SECURITY.md).

## Links

- **BECOMER API:** [becomer.net](https://becomer.net)
- **Documentation:** [becomer.net/docs.html](https://becomer.net/docs.html)
- **Pricing:** [becomer.net/pricing](https://becomer.net/pricing)
- **Free API key:** [becomer.net/signup.html](https://becomer.net/signup.html)
- **Benchmark article:** [Your AI Agents Are Burning Thousands of Tokens on Memory](https://becomernet.hashnode.dev/i-built-a-memory-api-that-beats-mem0-on-longmemeval-without-using-a-single-llm-token)
- **GitHub organization:** [github.com/Becomer-net](https://github.com/Becomer-net)
- **Report a bug:** [Issues](https://github.com/Becomer-net/Becomer-Agents/issues)
- **Ask a question:** [Discussions](https://github.com/Becomer-net/Becomer-Agents/discussions)

## License

MIT License — see [LICENSE](LICENSE) for details.
