"""
MultiAgentPipeline and SelfImprovingPipeline.

These orchestrate agents using BECOMER namespaces for shared memory
without message passing between agents.
"""
from __future__ import annotations

import time
from typing import Any, Callable, List, Optional

from .namespace import AgentNamespace, PipelineNamespaces
from .visual import PipelineVisualizer


class MultiAgentPipeline:
    """
    Orchestrates multiple agents sharing memory through BECOMER namespaces.

    Each agent:
    - Gets its own isolated namespace: {task_id}.{role}
    - Can read/write to a shared namespace: {task_id}.shared
    - Stores atomic facts (one per call)
    - Calls sync() at end of its turn

    Usage:
        pipeline = MultiAgentPipeline(
            api_key=os.environ["BECOMER_API_KEY"],
            task_id="research-task-001",
            roles=["researcher", "executor", "reviewer"],
        )
        result = pipeline.run(task="Build a payments integration", agents={
            "researcher": researcher_fn,
            "executor":   executor_fn,
            "reviewer":   reviewer_fn,
        })
    """

    def __init__(
        self,
        api_key: str,
        task_id: str,
        roles: List[str],
        visualize: bool = True,
        title: str = "",
    ):
        self.task_id = task_id
        self.ns = PipelineNamespaces(api_key, task_id, roles)
        self.visualize = visualize
        self._viz = (
            PipelineVisualizer(
                title=title or f"Pipeline: {task_id}",
                task_id=task_id,
            )
            if visualize
            else None
        )

    def run(self, task: str, agents: dict[str, Callable]) -> dict:
        """
        Run agents in sequence. Each agent receives:
            fn(task, own_ns, shared_ns, viz) -> str (output/findings)

        Output from each agent is stored atomically in the shared namespace.
        """
        if self._viz:
            self._viz.start()

        results = {}

        for role, fn in agents.items():
            own_ns = self.ns._agents.get(role) or self.ns.__getattr__(role)
            shared_ns = self.ns.shared

            if self._viz:
                self._viz.log_agent_start(role, own_ns.namespace)

            # Wrap namespaces to auto-log to visualizer
            logged_own = _LoggedNamespace(own_ns, self._viz)
            logged_shared = _LoggedNamespace(shared_ns, self._viz)

            output = fn(task, logged_own, logged_shared)
            results[role] = output

            # Store this agent's output in shared namespace (atomic fact)
            shared_ns.store(f"{role.capitalize()} output: {str(output)[:200]}")
            if self._viz:
                self._viz.log_store(shared_ns.namespace, f"{role} output stored")

            own_ns.sync()
            if self._viz:
                self._viz.log_sync(own_ns.namespace)
                self._viz.log_agent_done(role, str(output)[:80])

        self.ns.shared.sync()
        if self._viz:
            total_stores = sum(s["stores"] for s in self.ns.all_stats())
            total_recalls = sum(s["recalls"] for s in self.ns.all_stats())
            self._viz.finish(
                f"Pipeline complete — {len(agents)} agents · "
                f"{total_stores} stores · {total_recalls} recalls"
            )

        return results


class SelfImprovingPipeline:
    """
    A pipeline that stores every iteration's outcome and recalls
    the best past approaches before the next run.

    After N iterations, the system has learned from its own history.
    Each run gets smarter than the last — zero extra tokens.

    Usage:
        pipeline = SelfImprovingPipeline(
            api_key=os.environ["BECOMER_API_KEY"],
            task_id="optimizer-001",
        )
        for i in range(5):
            result = pipeline.run_iteration(
                task="classify customer sentiment",
                fn=my_agent_fn,
            )
    """

    def __init__(
        self,
        api_key: str,
        task_id: str,
        visualize: bool = True,
        title: str = "",
    ):
        self.task_id = task_id
        self.ns = PipelineNamespaces(api_key, task_id, roles=["learner"])
        self._iteration = 0
        self.visualize = visualize
        self._viz = (
            PipelineVisualizer(
                title=title or f"Self-Improving: {task_id}",
                task_id=task_id,
            )
            if visualize
            else None
        )

    def run_iteration(
        self,
        task: str,
        fn: Callable,  # fn(task, context: List[str]) -> dict with "approach", "score", "output"
    ) -> dict:
        """
        Run one iteration:
        1. Recall what worked best in past iterations
        2. Run fn with that context
        3. Store the outcome atomically
        4. Track performance progression
        """
        self._iteration += 1

        if self._iteration == 1 and self._viz:
            self._viz.start()

        shared = self.ns.shared
        logged = _LoggedNamespace(shared, self._viz)

        # Step 1: Recall best past approaches
        query = f"best scoring approach for task: {task[:60]}"
        past = logged.recall(query, top_k=5)

        # Step 2: Run the agent with recalled context
        result = fn(task, context=past)
        approach = result.get("approach", "unknown")
        score = float(result.get("score", 0.0))
        output = result.get("output", "")

        # Step 3: Store outcome — atomic facts, specific and anchored
        logged.store(f"Iteration {self._iteration} approach: {approach}")
        logged.store(f"Iteration {self._iteration} score: {score:.2f}")
        if result.get("weakness"):
            logged.store(f"Iteration {self._iteration} weakness: {result['weakness']}")
        if result.get("strength"):
            logged.store(f"Iteration {self._iteration} strength: {result['strength']}")

        # Step 4: Visualize progression
        if self._viz:
            self._viz.log_iteration(self._iteration, score, approach)

        return {
            "iteration": self._iteration,
            "approach": approach,
            "score": score,
            "output": output,
            "context_used": past,
        }

    def best_approach(self, task: str) -> List[str]:
        """Recall the highest-scoring approaches for a task."""
        return self.ns.shared.recall(
            f"highest score approach for: {task[:60]}", top_k=3
        )

    def finish(self, summary: str = ""):
        if self._viz:
            self.ns.shared.sync()
            self._viz.log_sync(self.ns.shared.namespace)
            self._viz.finish(summary or f"Completed {self._iteration} iterations")


class _LoggedNamespace:
    """Wraps an AgentNamespace to auto-log events to a visualizer."""

    def __init__(self, ns: AgentNamespace, viz: Optional[PipelineVisualizer]):
        self._ns = ns
        self._viz = viz

    def store(self, fact: str) -> bool:
        if self._viz:
            self._viz.log_store(self._ns.namespace, fact)
        return self._ns.store(fact)

    def store_many(self, facts: List[str]) -> List[bool]:
        return [self.store(f) for f in facts]

    def recall(self, query: str, top_k: int = 5) -> List[str]:
        results = self._ns.recall(query, top_k=top_k)
        if self._viz:
            self._viz.log_recall(self._ns.namespace, query, results)
        return results

    def sync(self):
        result = self._ns.sync()
        if self._viz:
            self._viz.log_sync(self._ns.namespace)
        return result

    @property
    def namespace(self):
        return self._ns.namespace

    @property
    def task_id(self):
        return self._ns.task_id

    @property
    def role(self):
        return self._ns.role
