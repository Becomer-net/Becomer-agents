"""
LangChain BaseMemory integration.

Drop-in replacement for any LangChain memory class.
Enforces atomic storage and specific recall per BECOMER best practices.
"""
from __future__ import annotations

from typing import Any, Dict, List, Optional

from becomer import Client

try:
    from langchain.memory import BaseMemory
    from langchain.schema import BaseMessage

    LANGCHAIN_AVAILABLE = True
except ImportError:
    LANGCHAIN_AVAILABLE = False
    BaseMemory = object  # fallback so class definition doesn't break


class BecomerMemory(BaseMemory):
    """
    BECOMER-backed persistent memory for LangChain chains and agents.

    Memories persist across sessions, servers, and LLMs.
    Zero tokens consumed on recall.

    Usage:
        from langchain.chains import ConversationChain
        from langchain_openai import ChatOpenAI
        from becomer_agents import BecomerMemory

        memory = BecomerMemory(
            api_key=os.environ["BECOMER_API_KEY"],
            user_id="alice-123",          # optional: per-user isolation
        )
        chain = ConversationChain(
            llm=ChatOpenAI(model="gpt-4o"),
            memory=memory,
        )
    """

    def __init__(
        self,
        api_key: str,
        user_id: Optional[str] = None,
        top_k: int = 5,
        memory_key: str = "history",
        input_key: str = "input",
        output_key: str = "output",
    ):
        if not LANGCHAIN_AVAILABLE:
            raise ImportError("pip install langchain  — required for BecomerMemory")
        self._mem = Client(api_key, user_id=user_id)
        self._top_k = top_k
        self._memory_key = memory_key
        self._input_key = input_key
        self._output_key = output_key

    @property
    def memory_variables(self) -> List[str]:
        return [self._memory_key]

    def load_memory_variables(self, inputs: Dict[str, Any]) -> Dict[str, Any]:
        query = inputs.get(self._input_key, "")
        memories = self._mem.recall(query, top_k=self._top_k)
        history = "\n".join(f"- {m}" for m in memories) if memories else ""
        return {self._memory_key: history}

    def save_context(self, inputs: Dict[str, Any], outputs: Dict[str, Any]) -> None:
        user_input = inputs.get(self._input_key, "")
        ai_output = outputs.get(self._output_key, "")
        # Store atomically: one fact per store call
        if user_input:
            self._mem.store(f"User said: {user_input[:300]}")
        if ai_output:
            self._mem.store(f"Assistant responded: {ai_output[:300]}")

    def clear(self) -> None:
        self._mem.sync()  # consolidate before clearing
        self._mem.forget()


class BecomerAgentMemory(BaseMemory):
    """
    BECOMER memory for LangChain agents.

    Separates episodic memory (what happened) from semantic memory (what was learned).
    Episodic: stored per-message
    Semantic: stored explicitly via .learn()

    Usage:
        memory = BecomerAgentMemory(
            api_key=os.environ["BECOMER_API_KEY"],
            agent_id="coding-agent-v1",
        )
        memory.learn("Python f-strings are faster than .format()")
        # ... agent runs ...
        context = memory.recall_context("how to format strings in Python")
    """

    def __init__(
        self,
        api_key: str,
        agent_id: str,
        top_k: int = 5,
        memory_key: str = "agent_memory",
    ):
        if not LANGCHAIN_AVAILABLE:
            raise ImportError(
                "pip install langchain  — required for BecomerAgentMemory"
            )
        self._mem = Client(api_key, user_id=agent_id)
        self._agent_id = agent_id
        self._top_k = top_k
        self._memory_key = memory_key

    @property
    def memory_variables(self) -> List[str]:
        return [self._memory_key]

    def load_memory_variables(self, inputs: Dict[str, Any]) -> Dict[str, Any]:
        query = inputs.get("input", inputs.get("question", ""))
        return {self._memory_key: self.recall_context(query)}

    def save_context(self, inputs: Dict[str, Any], outputs: Dict[str, Any]) -> None:
        task = inputs.get("input", "")
        result = outputs.get("output", "")
        if task and result:
            # Store the task-result pair as a single atomic fact
            self._mem.store(f"Task: {task[:150]} → Result summary: {result[:150]}")

    def learn(self, fact: str) -> bool:
        """Explicitly store a semantic fact the agent should remember."""
        return self._mem.store(fact).get("ok", False)

    def recall_context(self, query: str) -> str:
        """Return recalled context as a formatted string for system prompt injection."""
        memories = self._mem.recall(query, top_k=self._top_k)
        if not memories:
            return ""
        return "Relevant context from memory:\n" + "\n".join(
            f"• {m}" for m in memories
        )

    def clear(self) -> None:
        self._mem.sync()
        self._mem.forget()
