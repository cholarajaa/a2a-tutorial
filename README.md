# A2A Protocol Tutorial: Building Your First Agent

> **Agent-to-Agent (A2A)** is an open protocol that enables AI agents to communicate with each other, regardless of the underlying framework or vendor.

This tutorial walks you through building a simple "Hello World" A2A agent using the Python SDK. By the end, you'll understand the core concepts and be able to build your own A2A-compliant agents.

---

## 📚 Table of Contents

1. [What is A2A?](#what-is-a2a)
2. [Core Concepts](#core-concepts)
3. [Project Structure](#project-structure)
4. [Code Walkthrough](#code-walkthrough)
5. [Running the Tutorial](#running-the-tutorial)
6. [Testing the Agent](#testing-the-agent)
7. [How A2A Communication Works](#how-a2a-communication-works)
8. [Next Steps](#next-steps)

---

## 🤖 What is A2A?

**A2A (Agent-to-Agent)** is a protocol developed by Google and partners to solve a critical problem in the AI ecosystem: **how do AI agents talk to each other?**

### The Problem
- Different AI frameworks (LangChain, CrewAI, AutoGen, etc.) create agents that can't communicate
- No standard way to discover what an agent can do
- No standard way to send tasks to agents or receive results

### The Solution
A2A provides:
- **Discovery**: Agents publish an "Agent Card" describing their capabilities
- **Communication**: Standard JSON-RPC protocol for sending messages
- **Interoperability**: Any A2A-compliant agent can talk to any other

### Key Benefits
| Feature | Description |
|---------|-------------|
| **Framework Agnostic** | Works with any AI framework |
| **Discoverable** | Agents describe themselves via Agent Cards |
| **Streaming** | Support for real-time streaming responses |
| **Multi-turn** | Conversations can span multiple exchanges |
| **Extensible** | Built-in extension mechanism |

---

## 🧠 Core Concepts

### 1. Agent Card 📇

The **Agent Card** is like a business card for your agent. It's a JSON document served at `/.well-known/agent-card.json` that tells other agents:

- **Who** the agent is (name, description, version)
- **What** it can do (skills)
- **How** to interact with it (input/output modes, capabilities)

```json
{
  "name": "Hello World Agent",
  "description": "A simple greeting agent",
  "version": "1.0.0",
  "url": "http://localhost:9999/",
  "skills": [...],
  "capabilities": { "streaming": true }
}
```

### 2. Agent Skills 🎯

**Skills** describe specific capabilities of your agent. Each skill has:

| Field | Description | Example |
|-------|-------------|---------|
| `id` | Unique identifier | `"hello_world"` |
| `name` | Human-readable name | `"Returns hello world"` |
| `description` | What the skill does | `"Echoes your message with a greeting"` |
| `tags` | Searchable keywords | `["greeting", "echo"]` |
| `examples` | Sample inputs | `["hi", "hello"]` |

### 3. Agent Executor ⚙️

The **Agent Executor** is where your agent's logic lives. It:

1. Receives requests from the A2A server
2. Processes them using your agent logic
3. Sends responses back through an event queue

```
Client Request → A2A Server → Agent Executor → Your Agent Logic
                                    ↓
Client Response ← A2A Server ← Event Queue ← Result
```

### 4. Tasks & Messages 📨

Communication happens through **messages** within **tasks**:

- **Message**: A single exchange (user input or agent response)
- **Task**: A unit of work that may involve multiple messages
- **Parts**: Messages contain "parts" (text, files, data, etc.)

---

## 📁 Project Structure

```
a2a/
├── .venv/                      # Python virtual environment
├── requirements.txt            # Project dependencies
├── test_client.py             # Client to test the agent
├── README.md                  # This file
│
└── helloworld/                # The agent package
    ├── __init__.py            # Package marker
    ├── __main__.py            # Server entry point
    └── agent_executor.py      # Agent logic
```

---

## 💻 Code Walkthrough

### File 1: `helloworld/agent_executor.py`

This file contains the **brain** of your agent - the actual logic that processes requests.

```python
from a2a.server.agent_execution import AgentExecutor, RequestContext
from a2a.server.events import EventQueue
from a2a.utils import new_agent_text_message


class HelloWorldAgent:
    """The actual agent logic - simple and framework-agnostic."""

    async def invoke(self, message: str) -> str:
        """Process input and return a response.

        In a real agent, this might:
        - Call an LLM (GPT, Claude, Gemini, etc.)
        - Query a database
        - Call external APIs
        - Run complex reasoning chains
        """
        return f"Hello World! You said: '{message}'"


class HelloWorldAgentExecutor(AgentExecutor):
    """Bridges A2A protocol with your agent logic.

    The AgentExecutor is an abstract class from the A2A SDK that you
    must implement. It has two required methods:
    - execute(): Handle incoming requests
    - cancel(): Handle cancellation requests
    """

    def __init__(self):
        self.agent = HelloWorldAgent()

    async def execute(
        self,
        context: RequestContext,    # Contains the incoming message
        event_queue: EventQueue,    # Where to send responses
    ) -> None:
        """Called when a message is received from a client."""

        # 1. Extract the user's message text
        user_message = ""
        if context.message and context.message.parts:
            for part in context.message.parts:
                if hasattr(part, 'root') and hasattr(part.root, 'text'):
                    user_message = part.root.text
                    break
                elif hasattr(part, 'text'):
                    user_message = part.text
                    break

        # 2. Process with our agent
        result = await self.agent.invoke(user_message)

        # 3. Send the response back
        await event_queue.enqueue_event(new_agent_text_message(result))

    async def cancel(
        self, context: RequestContext, event_queue: EventQueue
    ) -> None:
        """Called when a client wants to cancel an ongoing task."""
        raise Exception("cancel not supported")
```

#### Key Concepts in agent_executor.py:

| Component | Purpose |
|-----------|---------|
| `AgentExecutor` | Abstract base class - you must implement `execute()` and `cancel()` |
| `RequestContext` | Contains all info about the incoming request (message, task ID, etc.) |
| `EventQueue` | Async queue to send responses back to the client |
| `new_agent_text_message()` | Helper to create properly formatted text responses |

---

### File 2: `helloworld/__main__.py`

This file sets up the **A2A server** - it defines how your agent presents itself and handles requests.

```python
import uvicorn
from a2a.server.apps import A2AStarletteApplication
from a2a.server.request_handlers import DefaultRequestHandler
from a2a.server.tasks import InMemoryTaskStore
from a2a.types import AgentCapabilities, AgentCard, AgentSkill

from agent_executor import HelloWorldAgentExecutor


def main():
    # =============================================
    # STEP 1: Define Agent Skills
    # =============================================
    # Skills tell clients what your agent can do

    skill = AgentSkill(
        id='hello_world',                           # Unique identifier
        name='Returns hello world',                 # Display name
        description='A greeting skill that echoes your message.',
        tags=['hello world', 'greeting', 'echo'],   # For discovery
        examples=['hi', 'hello world', 'say hello'], # Sample inputs
    )

    # =============================================
    # STEP 2: Create the Agent Card
    # =============================================
    # The Agent Card is your agent's "profile page"

    agent_card = AgentCard(
        name='Hello World Agent',
        description='A simple A2A agent that greets you.',
        url='http://localhost:9999/',       # Where to reach this agent
        version='1.0.0',
        default_input_modes=['text'],       # What input types accepted
        default_output_modes=['text'],      # What output types produced
        capabilities=AgentCapabilities(
            streaming=True                  # Supports streaming responses
        ),
        skills=[skill],                     # List of skills
    )

    # =============================================
    # STEP 3: Set Up Request Handler
    # =============================================
    # Handles incoming A2A requests and routes them

    request_handler = DefaultRequestHandler(
        agent_executor=HelloWorldAgentExecutor(),  # Your agent logic
        task_store=InMemoryTaskStore(),            # Stores task state
    )

    # =============================================
    # STEP 4: Create & Run the Server
    # =============================================

    server = A2AStarletteApplication(
        agent_card=agent_card,
        http_handler=request_handler,
    )

    # Run with uvicorn (ASGI server)
    uvicorn.run(server.build(), host='0.0.0.0', port=9999)


if __name__ == '__main__':
    main()
```

#### Key Concepts in __main__.py:

| Component | Purpose |
|-----------|---------|
| `AgentSkill` | Defines a capability your agent has |
| `AgentCard` | The public profile of your agent |
| `AgentCapabilities` | Flags for features (streaming, push notifications, etc.) |
| `DefaultRequestHandler` | Built-in handler that routes requests to your executor |
| `InMemoryTaskStore` | Stores task state (use Redis/DB in production) |
| `A2AStarletteApplication` | Creates the ASGI web application |

---

### File 3: `test_client.py`

This demonstrates how a **client** interacts with an A2A agent.

```python
import asyncio
import httpx
from uuid import uuid4

from a2a.client import A2ACardResolver, A2AClient
from a2a.types import MessageSendParams, SendMessageRequest


async def main():
    base_url = 'http://localhost:9999'

    async with httpx.AsyncClient() as httpx_client:

        # =============================================
        # STEP 1: Discover the Agent
        # =============================================
        # Fetch the Agent Card to learn about the agent

        resolver = A2ACardResolver(
            httpx_client=httpx_client,
            base_url=base_url,
        )

        agent_card = await resolver.get_agent_card()
        print(f"Found agent: {agent_card.name}")
        print(f"Skills: {[s.name for s in agent_card.skills]}")

        # =============================================
        # STEP 2: Create Client & Send Message
        # =============================================

        client = A2AClient(
            httpx_client=httpx_client,
            agent_card=agent_card
        )

        # Build the message payload
        payload = {
            'message': {
                'role': 'user',
                'parts': [{'kind': 'text', 'text': 'Hello!'}],
                'messageId': uuid4().hex,
            },
        }

        request = SendMessageRequest(
            id=str(uuid4()),
            params=MessageSendParams(**payload)
        )

        # Send and get response
        response = await client.send_message(request)
        print(response)


if __name__ == '__main__':
    asyncio.run(main())
```

---

## 🚀 Running the Tutorial

### Prerequisites
- Python 3.10 or higher
- Terminal access

### Step 1: Set Up Environment

```bash
cd /Users/gokarna/a2a

# Create virtual environment (if not already done)
python3 -m venv .venv

# Activate it
source .venv/bin/activate  # Mac/Linux
# .venv\Scripts\activate   # Windows

# Install dependencies
pip install -r requirements.txt
```

### Step 2: Start the Server

```bash
cd /Users/gokarna/a2a
.venv/bin/python helloworld/__main__.py
```

You should see:
```
============================================================
🚀 Starting Hello World A2A Server
============================================================
Agent Card: http://localhost:9999/.well-known/agent.json
Server URL: http://localhost:9999/
============================================================
INFO:     Uvicorn running on http://0.0.0.0:9999
```

### Step 3: Test (in another terminal)

```bash
cd /Users/gokarna/a2a
.venv/bin/python test_client.py
```

---

## 🧪 Testing the Agent

### Method 1: Python Test Client

```bash
.venv/bin/python test_client.py
```

### Method 2: curl Commands

**Fetch Agent Card:**
```bash
curl http://localhost:9999/.well-known/agent-card.json | python3 -m json.tool
```

**Send a Message:**
```bash
curl -X POST http://localhost:9999/ \
  -H "Content-Type: application/json" \
  -d '{
    "jsonrpc": "2.0",
    "id": "1",
    "method": "message/send",
    "params": {
      "message": {
        "role": "user",
        "parts": [{"kind": "text", "text": "Hello A2A!"}],
        "messageId": "test-123"
      }
    }
  }'
```

**Expected Response:**
```json
{
  "jsonrpc": "2.0",
  "id": "1",
  "result": {
    "kind": "message",
    "role": "agent",
    "parts": [
      {
        "kind": "text",
        "text": "Hello World! You said: 'Hello A2A!'"
      }
    ]
  }
}
```

### Method 3: Browser

Open: http://localhost:9999/.well-known/agent-card.json

---

## 🔄 How A2A Communication Works

```
┌─────────────────────────────────────────────────────────────────┐
│                        A2A PROTOCOL FLOW                        │
└─────────────────────────────────────────────────────────────────┘

  CLIENT                                               SERVER
    │                                                    │
    │  1. GET /.well-known/agent-card.json               │
    │ ──────────────────────────────────────────────────>│
    │                                                    │
    │  2. Agent Card (name, skills, capabilities)        │
    │ <──────────────────────────────────────────────────│
    │                                                    │
    │  3. POST / (JSON-RPC: message/send)                │
    │    {                                               │
    │      "method": "message/send",                     │
    │      "params": {                                   │
    │        "message": {                                │
    │          "role": "user",                           │
    │          "parts": [{"text": "Hello!"}]             │
    │        }                                           │
    │      }                                             │
    │    }                                               │
    │ ──────────────────────────────────────────────────>│
    │                                                    │
    │                                    ┌───────────────┤
    │                                    │ AgentExecutor │
    │                                    │   .execute()  │
    │                                    └───────────────┤
    │                                                    │
    │  4. Response (JSON-RPC result)                     │
    │    {                                               │
    │      "result": {                                   │
    │        "role": "agent",                            │
    │        "parts": [{"text": "Hello World!"}]         │
    │      }                                             │
    │    }                                               │
    │ <──────────────────────────────────────────────────│
    │                                                    │
```

### Protocol Details

| Aspect | Details |
|--------|---------|
| **Transport** | HTTP/HTTPS |
| **Format** | JSON-RPC 2.0 |
| **Discovery** | `/.well-known/agent-card.json` |
| **Methods** | `message/send`, `message/stream`, `tasks/get`, etc. |
| **Streaming** | Server-Sent Events (SSE) |

---

## 🎯 Next Steps

### 1. Add an LLM
Replace the simple echo with an actual AI:

```python
from langchain_openai import ChatOpenAI

class SmartAgent:
    def __init__(self):
        self.llm = ChatOpenAI(model="gpt-4")

    async def invoke(self, message: str) -> str:
        response = await self.llm.ainvoke(message)
        return response.content
```

### 2. Add More Skills
```python
skills = [
    AgentSkill(id='search', name='Web Search', ...),
    AgentSkill(id='calculate', name='Calculator', ...),
    AgentSkill(id='translate', name='Translator', ...),
]
```

### 3. Implement Streaming
For long responses, stream chunks back to the client:

```python
async def execute(self, context, event_queue):
    for chunk in generate_response():
        await event_queue.enqueue_event(
            new_agent_text_message(chunk)
        )
```

### 4. Multi-Agent Systems
Connect multiple A2A agents together:

```python
# Agent A discovers Agent B
resolver = A2ACardResolver(base_url="http://agent-b:8000")
agent_b_card = await resolver.get_agent_card()

# Agent A sends task to Agent B
client = A2AClient(agent_card=agent_b_card)
response = await client.send_message(...)
```

---

## 📖 Resources

- **A2A Protocol Docs**: https://a2a-protocol.org/
- **A2A GitHub**: https://github.com/a2aproject/A2A
- **A2A Samples**: https://github.com/a2aproject/a2a-samples
- **Python SDK Reference**: https://a2a-protocol.org/latest/sdk-reference/python/

---

## 🏆 Summary

You've learned:

| Concept | What You Know Now |
|---------|-------------------|
| **Agent Card** | How agents describe themselves for discovery |
| **Skills** | How to define what your agent can do |
| **AgentExecutor** | How to implement agent logic |
| **A2A Server** | How to run an A2A-compliant server |
| **A2A Client** | How to interact with A2A agents |

**Congratulations!** You now understand the fundamentals of the A2A protocol and can build interoperable AI agents! 🎉
