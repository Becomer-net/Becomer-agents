"""
becomer-agents — Multi-tenant agent memory framework powered by BECOMER.

Core primitives:
    AgentNamespace       — memory namespace for a single agent
    SharedNamespace      — shared namespace across all agents in a pipeline
    PipelineNamespaces   — manages all namespaces for a run
    MultiAgentPipeline   — orchestrates agents with shared memory
    SelfImprovingPipeline — pipeline that learns from its own history
    PipelineVisualizer   — rich terminal visualization

LangChain integration:
    BecomerMemory        — drop-in BaseMemory replacement
    BecomerAgentMemory   — agent memory with episodic + semantic separation

Quick start:
    import os
    from becomer_agents import MultiAgentPipeline

    pipeline = MultiAgentPipeline(
        api_key=os.environ["BECOMER_API_KEY"],
        task_id="my-task-001",
        roles=["researcher", "executor"],
    )
"""
from .namespace import AgentNamespace, SharedNamespace, PipelineNamespaces
from .pipeline import MultiAgentPipeline, SelfImprovingPipeline
from .visual import PipelineVisualizer, print_memory_map

try:
    from .memory import BecomerMemory, BecomerAgentMemory
except ImportError:
    pass   # langchain not installed — that's fine

__version__ = "0.1.0"
__all__ = [
    "AgentNamespace",
    "SharedNamespace",
    "PipelineNamespaces",
    "MultiAgentPipeline",
    "SelfImprovingPipeline",
    "PipelineVisualizer",
    "print_memory_map",
    "BecomerMemory",
    "BecomerAgentMemory",
]
