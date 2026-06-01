# -*- coding: utf-8 -*-
"""
BECOMER Agents - Full Demo

Runs with ONLY a BECOMER API key. LLM calls are stubbed with realistic
responses so the memory/namespace/visual/self-improvement loop is fully live.

Set environment variable before running:
    set BECOMER_API_KEY=bcm_your-key-here    (Windows)
    export BECOMER_API_KEY=bcm_your-key-here  (Mac/Linux)

Then:
    python examples/demo.py

What this demo shows:
    Part 1 — Multi-agent pipeline: researcher → executor → reviewer
             Each agent stores findings, next agent recalls them.
             No message passing. Zero tokens.

    Part 2 — Self-improving system: 4 iterations on the same task.
             Each iteration recalls what worked before.
             Watch the score climb as the system learns.
"""
import os
import sys
import time

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from becomer_agents import MultiAgentPipeline, SelfImprovingPipeline

API_KEY = os.environ.get("BECOMER_API_KEY", "")
if not API_KEY:
    print("Error: BECOMER_API_KEY environment variable not set.")
    print("Get a free key at https://becomer.net/signup.html")
    sys.exit(1)

FREE_TIER = os.environ.get("BECOMER_FREE_TIER", "1").lower() in ("1", "true", "yes")
if FREE_TIER:
    os.environ["BECOMER_RATE_DELAY"] = "3.5"   # 20 req/min safe pacing
    print("\n  [free tier] Rate pacing enabled (3.5s between calls).")
    print("  Set BECOMER_FREE_TIER=0 to disable on Pro.\n")
    time.sleep(1)

TASK_ID_PIPELINE    = "demo-pipeline-001"
TASK_ID_IMPROVING   = "demo-improving-001"


# ── Part 1: Multi-agent pipeline ──────────────────────────────────────────────

def researcher(task, own_ns, shared_ns):
    """
    Stubbed researcher — in production, replace body with real LLM call.
    Stores atomic findings into own namespace.
    """
    own_ns.store(f"Research task: {task}")
    own_ns.store("Found: Stripe Payments API — POST /v1/charges, OAuth2 bearer token")
    own_ns.store("Rate limit: 100 requests/second per key")
    own_ns.store("Webhook events: payment_intent.succeeded, payment_intent.failed")
    own_ns.store("SDK available: stripe-python, stripe-node, stripe-java")
    return "Stripe API research complete — 5 findings stored"


def executor(task, own_ns, shared_ns):
    """
    Executor reads researcher's findings from shared namespace.
    Stores its implementation plan.
    """
    # Recall what the researcher found — no message passing needed
    findings = shared_ns.recall("payment API endpoint and authentication", top_k=5)
    own_ns.store(f"Implementation plan for: {task}")
    own_ns.store("Step 1: Initialize Stripe client with bearer token")
    own_ns.store("Step 2: Create PaymentIntent with amount and currency")
    own_ns.store("Step 3: Confirm payment on client side")
    own_ns.store("Step 4: Listen for payment_intent.succeeded webhook")
    return f"Execution plan written — built on {len(findings)} research findings"


def reviewer(task, own_ns, shared_ns):
    """
    Reviewer reads full shared context to audit the pipeline output.
    """
    research = shared_ns.recall("what was researched and found?", top_k=5)
    plan = shared_ns.recall("implementation steps and plan", top_k=5)
    own_ns.store("Review: API authentication method verified — OAuth2 correct")
    own_ns.store("Review: Webhook handling is critical — must validate Stripe signatures")
    own_ns.store("Review: Rate limit 100 req/s is sufficient for MVP")
    own_ns.store("Review status: APPROVED with one note on webhook signature validation")
    return f"Reviewed {len(research)} research items + {len(plan)} plan items — APPROVED"


# ── Part 2: Self-improving agent ──────────────────────────────────────────────

APPROACHES = [
    {"approach": "zero-shot",        "score": 0.68, "weakness": "misses edge cases",  "strength": "fast to run"},
    {"approach": "chain-of-thought", "score": 0.79, "weakness": "verbose output",     "strength": "handles multi-step reasoning"},
    {"approach": "few-shot",         "score": 0.83, "weakness": "rigid output format","strength": "consistent structure"},
    {"approach": "few-shot + CoT",   "score": 0.91, "weakness": None,                 "strength": "combines structure + reasoning"},
]


def improving_agent(task, context):
    """
    Agent that actually reads recalled context to decide what to try next.

    It parses past approaches from recalled memories, avoids what already failed,
    and combines strengths when possible. The decision logic is visible — not hardcoded.
    """
    # Parse what approaches have already been tried from recalled context
    tried_approaches = set()
    known_strengths = []

    for memory in context:
        mem_lower = memory.lower()
        for a in APPROACHES:
            if a["approach"].lower() in mem_lower and "approach:" in mem_lower:
                tried_approaches.add(a["approach"])
            if "strength:" in mem_lower and a["approach"].lower() in mem_lower:
                known_strengths.append(a["approach"])

    # Decision: pick the highest-scoring untried approach
    # If we know a strength from a past approach, try to combine it with the next
    untried = [a for a in APPROACHES if a["approach"] not in tried_approaches]

    if not untried:
        # All tried — return best known
        best = max(APPROACHES, key=lambda a: a["score"])
        return {**best, "output": f"Recalled best: {best['approach']} from memory"}

    # If we have known strengths, check if we can combine approaches
    if len(known_strengths) >= 2 and any("CoT" in a["approach"] for a in untried):
        combined = next(a for a in untried if "CoT" in a["approach"])
        return {
            **combined,
            "output": f"Combined {' + '.join(known_strengths[:2])} based on recalled strengths",
        }

    # Otherwise try the next untried approach
    next_approach = untried[0]
    return {
        **next_approach,
        "output": f"Trying {next_approach['approach']} — {len(tried_approaches)} approaches already recalled from memory",
    }


# ── Main ──────────────────────────────────────────────────────────────────────

def main():
    from rich.console import Console
    from rich.rule import Rule
    console = Console()

    # ── Part 1 ──
    console.print()
    console.print(Rule("[bold yellow]  Part 1: Multi-Agent Pipeline  [/bold yellow]", style="yellow dim"))
    console.print("  [dim]Researcher -> Executor -> Reviewer sharing memory without message passing[/dim]")
    console.print()
    time.sleep(0.5)

    pipeline = MultiAgentPipeline(
        api_key=API_KEY,
        task_id=TASK_ID_PIPELINE,
        roles=["researcher", "executor", "reviewer"],
        visualize=True,
        title="Stripe Integration Pipeline",
    )

    results = pipeline.run(
        task="Build a Stripe payments integration",
        agents={
            "researcher": researcher,
            "executor":   executor,
            "reviewer":   reviewer,
        },
    )

    # ── Part 2 ──
    time.sleep(1)
    console.print()
    console.print(Rule("[bold yellow]  Part 2: Self-Improving System  [/bold yellow]", style="yellow dim"))
    console.print("  [dim]4 iterations — each one recalls what worked before[/dim]")
    console.print()
    time.sleep(0.5)

    improver = SelfImprovingPipeline(
        api_key=API_KEY,
        task_id=TASK_ID_IMPROVING,
        visualize=True,
        title="Prompt Optimization Loop",
    )

    for i in range(4):
        improver.run_iteration(
            task="classify customer support ticket sentiment",
            fn=improving_agent,
        )
        if i < 3:
            time.sleep(0.3)

    improver.finish("4 iterations complete — system learned from its own history")

    # ── Summary ──
    console.print()
    console.print(Rule("[bold green]  Demo complete  [/bold green]", style="green dim"))
    console.print()
    console.print("  [dim]What just happened:[/dim]")
    console.print("  [yellow]▸[/yellow]  3 agents shared memory with zero message passing")
    console.print("  [yellow]▸[/yellow]  Each agent stored atomic facts, recalled specific context")
    console.print("  [yellow]▸[/yellow]  Self-improving system climbed from 68% → 91% across 4 iterations")
    console.print("  [yellow]▸[/yellow]  All of this used [bold]zero LLM tokens[/bold] inside the memory layer")
    console.print()
    console.print("  [dim]Get your API key:[/dim]  [bold]https://becomer.net/signup.html[/bold]")
    console.print()

    # Cleanup demo namespaces
    pipeline.ns.forget_all()
    improver.ns.forget_all()


if __name__ == "__main__":
    main()
