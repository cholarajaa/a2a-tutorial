"""A2A Hello World Server.

This module sets up and runs the A2A server with the Hello World agent.
It demonstrates:
1. Defining Agent Skills - what the agent can do
2. Creating an Agent Card - the agent's public profile
3. Setting up the request handler and server
"""

import uvicorn

from a2a.server.apps import A2AStarletteApplication
from a2a.server.request_handlers import DefaultRequestHandler
from a2a.server.tasks import InMemoryTaskStore
from a2a.types import (
    AgentCapabilities,
    AgentCard,
    AgentSkill,
)

# Import our agent executor
from agent_executor import HelloWorldAgentExecutor


def main():
    """Main entry point for the Hello World A2A server."""

    # ========================================
    # Step 1: Define Agent Skills
    # ========================================
    # Skills describe what your agent can do.
    # They help clients understand the agent's capabilities.

    skill = AgentSkill(
        id='hello_world',
        name='Returns hello world',
        description='A simple greeting skill that echoes your message with a hello world response.',
        tags=['hello world', 'greeting', 'echo'],
        examples=['hi', 'hello world', 'say hello'],
    )

    # ========================================
    # Step 2: Create the Agent Card
    # ========================================
    # The Agent Card is like a business card for your agent.
    # It's served at /.well-known/agent.json and tells clients
    # about your agent's name, capabilities, and how to interact with it.

    agent_card = AgentCard(
        name='Hello World Agent',
        description='A simple A2A agent that greets you and echoes your message. '
                   'This is a tutorial example demonstrating the A2A protocol basics.',
        url='http://localhost:9999/',
        version='1.0.0',
        default_input_modes=['text'],
        default_output_modes=['text'],
        capabilities=AgentCapabilities(streaming=True),
        skills=[skill],
    )

    # ========================================
    # Step 3: Set Up Request Handler
    # ========================================
    # The request handler manages incoming requests and routes them
    # to the appropriate executor. It also manages task state.

    request_handler = DefaultRequestHandler(
        agent_executor=HelloWorldAgentExecutor(),
        task_store=InMemoryTaskStore(),  # In-memory store for simplicity
    )

    # ========================================
    # Step 4: Create and Run the Server
    # ========================================
    # A2AStarletteApplication creates a Starlette ASGI app
    # that handles A2A protocol requests.

    server = A2AStarletteApplication(
        agent_card=agent_card,
        http_handler=request_handler,
    )

    print("=" * 60)
    print("🚀 Starting Hello World A2A Server")
    print("=" * 60)
    print(f"Agent Card: http://localhost:9999/.well-known/agent.json")
    print(f"Server URL: http://localhost:9999/")
    print("=" * 60)
    print("Press Ctrl+C to stop the server")
    print("=" * 60)

    # Run the server with uvicorn
    uvicorn.run(server.build(), host='0.0.0.0', port=9999)


if __name__ == '__main__':
    main()
