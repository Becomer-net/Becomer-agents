"""
Rich-based terminal visualization for BECOMER agent pipelines.

Shows live memory activity, agent namespaces, and performance metrics.
"""
from __future__ import annotations

from datetime import datetime
from typing import List, Optional

try:
    from rich import box
    from rich.columns import Columns
    from rich.console import Console
    from rich.live import Live
    from rich.panel import Panel
    from rich.rule import Rule
    from rich.table import Table
    from rich.text import Text

    RICH_AVAILABLE = True
except ImportError:
    RICH_AVAILABLE = False

console = Console(force_terminal=True) if RICH_AVAILABLE else None

GOLD = "bold yellow"
MUTED = "dim white"
GREEN = "bold green"
CYAN = "bold cyan"
RED = "bold red"
WHITE = "white"


def _check_rich():
    if not RICH_AVAILABLE:
        raise ImportError("pip install rich  — required for visualization")


class MemoryEvent:
    def __init__(self, namespace: str, op: str, content: str, result=None):
        self.namespace = namespace
        self.op = op
        self.content = content
        self.result = result
        self.ts = datetime.now().strftime("%H:%M:%S")

    def render(self) -> Text:
        t = Text()
        t.append(f"  {self.ts} ", style=MUTED)
        if self.op == "store":
            t.append("▸ STORE  ", style=GOLD)
        elif self.op == "recall":
            t.append("◂ RECALL ", style=CYAN)
        elif self.op == "sync":
            t.append("⟳ SYNC   ", style=GREEN)
        elif self.op == "result":
            t.append("  ↳      ", style=MUTED)
        t.append(f"[{self.namespace}]  ", style=MUTED)
        t.append(
            self.content[:80] + ("…" if len(self.content) > 80 else ""), style=WHITE
        )
        return t


class PipelineVisualizer:
    """
    Live terminal display for a multi-agent pipeline run.

    Usage:
        viz = PipelineVisualizer(title="Research Pipeline", task_id="task-abc")
        viz.start()
        viz.log_store("task-abc.researcher", "API endpoint: POST /payments")
        viz.log_recall("task-abc.executor", "payment API details", results)
        viz.log_iteration(iteration=2, score=0.84, approach="chain-of-thought")
        viz.finish(summary="Task complete — 3 agents, 12 memories")
    """

    def __init__(self, title: str = "BECOMER Agent Pipeline", task_id: str = ""):
        _check_rich()
        self.title = title
        self.task_id = task_id
        self._events: List[MemoryEvent] = []
        self._iterations: List[dict] = []
        self._agents: dict[str, dict] = {}

    def _banner(self):
        console.print()
        console.print(
            Rule(
                f"[bold yellow]  BECOMER  [/bold yellow] {self.title}",
                style="yellow dim",
            )
        )
        if self.task_id:
            console.print(
                f"  [dim]task_id:[/dim] [yellow]{self.task_id}[/yellow]", end="  "
            )
            console.print(
                f"[dim]time:[/dim] [white]{datetime.now().strftime('%H:%M:%S')}[/white]"
            )
        console.print()

    def start(self):
        self._banner()
        console.print(f"  [dim]Memory activity[/dim]")
        console.print()

    def _emit(self, event: MemoryEvent):
        self._events.append(event)
        console.print(event.render())

    def log_store(self, namespace: str, fact: str):
        self._track_agent(namespace, "store")
        self._emit(MemoryEvent(namespace, "store", fact))

    def log_recall(self, namespace: str, query: str, results: List[str]):
        self._track_agent(namespace, "recall")
        self._emit(MemoryEvent(namespace, "recall", query))
        for r in results[:2]:
            self._emit(MemoryEvent(namespace, "result", r))

    def log_sync(self, namespace: str):
        self._track_agent(namespace, "sync")
        self._emit(MemoryEvent(namespace, "sync", "consolidated to long-term storage"))

    def log_agent_start(self, role: str, namespace: str):
        console.print()
        console.print(
            f"  [bold yellow]▶[/bold yellow] [bold white]{role.upper()}[/bold white]  [dim]{namespace}[/dim]"
        )

    def log_agent_done(self, role: str, output: str):
        console.print(f"  [bold green]✓[/bold green] [dim]{role}[/dim]  {output[:100]}")

    def log_iteration(self, iteration: int, score: float, approach: str):
        self._iterations.append({"i": iteration, "score": score, "approach": approach})
        bar_len = int(score * 20)
        bar = "█" * bar_len + "░" * (20 - bar_len)
        pct = f"{score*100:.0f}%"
        color = "green" if score >= 0.85 else "yellow" if score >= 0.7 else "red"
        console.print(
            f"  [dim]iter {iteration:02d}[/dim]  [{color}]{bar}[/{color}]  "
            f"[bold {color}]{pct}[/bold {color}]  [dim]{approach}[/dim]"
        )

    def _track_agent(self, namespace: str, op: str):
        if namespace not in self._agents:
            self._agents[namespace] = {"stores": 0, "recalls": 0, "syncs": 0}
        key = op + "s"
        if key in self._agents[namespace]:
            self._agents[namespace][key] += 1

    def namespace_table(self) -> Table:
        t = Table(box=box.SIMPLE, show_header=True, header_style=GOLD)
        t.add_column("Namespace", style="white", no_wrap=True)
        t.add_column("Stores", style="yellow", justify="right")
        t.add_column("Recalls", style="cyan", justify="right")
        for ns, counts in self._agents.items():
            t.add_row(
                ns,
                str(counts.get("stores", 0)),
                str(counts.get("recalls", 0)),
            )
        return t

    def iteration_table(self) -> Optional[Table]:
        if not self._iterations:
            return None
        t = Table(box=box.SIMPLE, show_header=True, header_style=GOLD)
        t.add_column("Iter", justify="right", style=MUTED)
        t.add_column("Score", justify="right")
        t.add_column("Approach", style="white")
        for row in self._iterations:
            score = row["score"]
            color = "green" if score >= 0.85 else "yellow" if score >= 0.7 else "red"
            t.add_row(
                str(row["i"]),
                f"[{color}]{score*100:.0f}%[/{color}]",
                row["approach"],
            )
        return t

    def finish(self, summary: str = ""):
        console.print()
        console.print(Rule(style="yellow dim"))
        console.print()

        tables = [self.namespace_table()]
        it = self.iteration_table()
        if it:
            tables.append(it)

        if len(tables) == 1:
            console.print(tables[0])
        else:
            console.print(Columns(tables, equal=False, expand=False))

        if summary:
            console.print()
            console.print(f"  [bold green]✓[/bold green]  {summary}")
        console.print()


def print_memory_map(namespaces_stats: List[dict]):
    """Print a simple memory map showing all agent namespaces and their stats."""
    _check_rich()
    t = Table(title="Memory Map", box=box.ROUNDED, border_style="yellow dim")
    t.add_column("Namespace", style="white")
    t.add_column("Role", style="dim")
    t.add_column("Stores", style="yellow", justify="right")
    t.add_column("Recalls", style="cyan", justify="right")
    for s in namespaces_stats:
        parts = s["namespace"].split(".")
        role = parts[-1] if len(parts) > 1 else "main"
        t.add_row(s["namespace"], role, str(s["stores"]), str(s["recalls"]))
    console.print(t)
