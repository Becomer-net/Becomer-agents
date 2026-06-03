"""
AgentNamespace — the core primitive.

Composes two dimensions into one BECOMER user_id:
  {task_id}.{role}   e.g. "task-abc.researcher"
  {task_id}.shared   e.g. "task-abc.shared"

Dot (.) is valid in BECOMER's sanitize_user_tag (alphanumeric + -_.@+).
Max tag length 128 chars enforced here.
"""
import json
import os
import time
import urllib.request
from typing import List, Optional

_RATE_DELAY = 0.35  # ~170 req/min max; stays under Pro 120 req/min safely
# Free tier (20 req/min): caller should set BECOMER_RATE_DELAY=3.5


def _delay():
    delay = float(os.environ.get("BECOMER_RATE_DELAY", _RATE_DELAY))
    time.sleep(delay)


class _ScopedClient:
    """
    Thin REST client that injects user_id into every request body.
    Self-contained — no SDK version dependency.
    """

    def __init__(self, api_key: str, user_id: str, base_url: str = "https://becomer.net"):
        self._key = api_key
        self._user_id = user_id
        self._base = base_url

    def _post(self, path: str, body: dict, _retry: bool = True) -> dict:
        payload = json.dumps({**body, "user_id": self._user_id}).encode()
        req = urllib.request.Request(
            self._base + path,
            data=payload,
            headers={
                "Authorization": f"Bearer {self._key}",
                "Content-Type": "application/json",
            },
            method="POST",
        )
        try:
            with urllib.request.urlopen(req, timeout=15) as r:
                return json.loads(r.read().decode())
        except urllib.error.HTTPError as e:
            if e.code == 429 and _retry:
                wait = int(e.headers.get("Retry-After", 60))
                print(f"\n  [BECOMER] Rate limit hit — waiting {wait}s before retry...")
                time.sleep(wait)
                return self._post(path, body, _retry=False)
            if e.code == 402:
                raise RuntimeError(
                    "BECOMER quota exceeded. Upgrade to Pro at https://becomer.net/dashboard.html"
                ) from e
            raise

    def store(self, content: str) -> dict:
        return self._post("/v1/store", {"content": content})

    def recall(self, query: str, top_k: int = 5) -> List[str]:
        r = self._post("/v1/recall", {"query": query, "top_k": top_k})
        return r.get("memories", [])

    def sync(self) -> dict:
        return self._post("/v1/sync", {})

    def forget(self) -> dict:
        return self._post("/v1/forget", {"forget_all": True})


class AgentNamespace:
    """Memory namespace for a single agent in a pipeline."""

    def __init__(self, api_key: str, task_id: str, role: str):
        tag = f"{task_id}.{role}"
        if len(tag) > 128:
            raise ValueError(f"Namespace tag too long ({len(tag)} chars): {tag}")
        self.task_id = task_id
        self.role = role
        self.namespace = tag
        self._mem = _ScopedClient(api_key, user_id=tag)
        self._stores = 0
        self._recalls = 0

    def store(self, fact: str) -> bool:
        """Store one atomic fact. One fact per call — do not bundle."""
        result = self._mem.store(fact)
        _delay()
        self._stores += 1
        return result.get("ok", False)

    def store_many(self, facts: List[str]) -> List[bool]:
        """Store multiple atomic facts sequentially."""
        return [self.store(f) for f in facts]

    def recall(self, query: str, top_k: int = 5) -> List[str]:
        """Recall relevant memories. Use specific queries for best results."""
        results = self._mem.recall(query, top_k=top_k)
        _delay()
        self._recalls += 1
        return results

    def sync(self):
        """Call at session end to consolidate working memory."""
        result = self._mem.sync()
        _delay()
        return result

    def forget(self):
        """Delete all memories in this namespace."""
        return self._mem.forget()

    @property
    def stats(self) -> dict:
        return {
            "namespace": self.namespace,
            "stores": self._stores,
            "recalls": self._recalls,
        }


class SharedNamespace(AgentNamespace):
    """Shared memory namespace readable and writable by all agents in a pipeline."""

    def __init__(self, api_key: str, task_id: str):
        super().__init__(api_key, task_id, "shared")


class PipelineNamespaces:
    """
    Manages all namespaces for a pipeline run.

    Usage:
        ns = PipelineNamespaces(api_key, task_id="task-abc", roles=["researcher", "executor"])
        ns.researcher.store("API endpoint: POST /payments")
        ns.shared.recall("what endpoints were found?")
    """

    def __init__(self, api_key: str, task_id: str, roles: List[str]):
        self._api_key = api_key
        self.task_id = task_id
        self.shared = SharedNamespace(api_key, task_id)
        self._agents: dict[str, AgentNamespace] = {
            role: AgentNamespace(api_key, task_id, role) for role in roles
        }

    def __getattr__(self, role: str) -> AgentNamespace:
        if role.startswith("_"):
            raise AttributeError(role)
        if role not in self._agents:
            self._agents[role] = AgentNamespace(self._api_key, self.task_id, role)
        return self._agents[role]

    def all_stats(self) -> List[dict]:
        stats = [self.shared.stats]
        stats += [ns.stats for ns in self._agents.values()]
        return stats

    def sync_all(self):
        """Call sync on all namespaces at session end."""
        self.shared.sync()
        for ns in self._agents.values():
            ns.sync()

    def forget_all(self):
        """Delete all memories across all namespaces. Use carefully."""
        self.shared.forget()
        for ns in self._agents.values():
            ns.forget()
