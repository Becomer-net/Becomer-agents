"""
LangChain integration example — requires OPENAI_API_KEY + BECOMER_API_KEY.

Shows BecomerMemory as a drop-in for LangChain's ConversationChain,
and BecomerAgentMemory for a ReAct agent that learns across sessions.
"""
import os
from becomer_agents import BecomerMemory, BecomerAgentMemory

BECOMER_KEY = os.environ["BECOMER_API_KEY"]
OPENAI_KEY  = os.environ["OPENAI_API_KEY"]

# ── Example 1: Drop-in ConversationChain memory ───────────────────────────────
from langchain.chains import ConversationChain
from langchain_openai import ChatOpenAI

memory = BecomerMemory(
    api_key=BECOMER_KEY,
    user_id="alice-123",    # isolate per end-user
    top_k=5,
)

chain = ConversationChain(
    llm=ChatOpenAI(model="gpt-4o", openai_api_key=OPENAI_KEY),
    memory=memory,
    verbose=True,
)

# Session 1
chain.predict(input="My name is Alice and I work at Stripe.")
chain.predict(input="I prefer TypeScript and dark mode.")

# Session 2 — memory persists automatically
chain2 = ConversationChain(
    llm=ChatOpenAI(model="gpt-4o", openai_api_key=OPENAI_KEY),
    memory=BecomerMemory(api_key=BECOMER_KEY, user_id="alice-123"),
)
response = chain2.predict(input="What do you know about me?")
print(response)
# → "You're Alice, you work at Stripe, you prefer TypeScript and dark mode."


# ── Example 2: Multi-tenant — one key, many users ────────────────────────────
def make_chain(user_id: str) -> ConversationChain:
    return ConversationChain(
        llm=ChatOpenAI(model="gpt-4o", openai_api_key=OPENAI_KEY),
        memory=BecomerMemory(api_key=BECOMER_KEY, user_id=user_id),
    )

alice_chain = make_chain("user-alice-001")
bob_chain   = make_chain("user-bob-002")

alice_chain.predict(input="I love TypeScript.")
bob_chain.predict(input="I prefer Python.")

# Alice's memory is completely isolated from Bob's
alice_resp = alice_chain.predict(input="What language do I prefer?")
# → TypeScript (Alice's memory)
bob_resp = bob_chain.predict(input="What language do I prefer?")
# → Python (Bob's memory)


# ── Example 3: Agent with semantic + episodic memory ─────────────────────────
from langchain.agents import initialize_agent, AgentType, load_tools

agent_memory = BecomerAgentMemory(
    api_key=BECOMER_KEY,
    agent_id="coding-agent-v1",
)

# Explicitly teach the agent facts it should always know
agent_memory.learn("Python f-strings are faster than .format() and str concatenation")
agent_memory.learn("Use dataclasses instead of plain dicts for structured data in Python 3.7+")
agent_memory.learn("Always handle rate limit errors with exponential backoff")

tools = load_tools(["python_repl"], llm=ChatOpenAI(openai_api_key=OPENAI_KEY))
agent = initialize_agent(
    tools, ChatOpenAI(model="gpt-4o", openai_api_key=OPENAI_KEY),
    agent=AgentType.ZERO_SHOT_REACT_DESCRIPTION,
    memory=agent_memory,
    verbose=True,
)

result = agent.run("Write a function to call an external API with retry logic")
# Agent recalls: "handle rate limit errors with exponential backoff"
# → function includes proper retry logic automatically
