"""Agent Executor for the Hello World Agent.

This module defines the agent logic and how it processes requests.
The AgentExecutor is the bridge between the A2A protocol and your agent's logic.
"""

from a2a.server.agent_execution import AgentExecutor, RequestContext
from a2a.server.events import EventQueue
from a2a.utils import new_agent_text_message


class HelloWorldAgent:
    """Hello World Agent - A simple agent that returns 'Hello World'.

    This is a minimal example showing how to create an agent.
    In a real-world scenario, this could integrate with LLMs,
    databases, or other services.
    """

    async def invoke(self, message: str) -> str:
        """Process the incoming message and return a response.

        Args:
            message: The user's input message.

        Returns:
            A greeting response that echoes the user's message.
        """
        return f"Hello World! You said: '{message}'"


class HelloWorldAgentExecutor(AgentExecutor):
    """AgentExecutor implementation for the Hello World Agent.

    The AgentExecutor is responsible for:
    1. Receiving task requests from the A2A server
    2. Processing them using the agent logic
    3. Sending responses back through the event queue
    """

    def __init__(self):
        """Initialize the executor with an instance of our agent."""
        self.agent = HelloWorldAgent()

    async def execute(
        self,
        context: RequestContext,
        event_queue: EventQueue,
    ) -> None:
        """Execute a task request.

        This method is called when a new message is received from a client.
        It extracts the user's message, processes it through the agent,
        and enqueues the response.

        Args:
            context: Contains the request details including the user's message.
            event_queue: Queue to send response events back to the client.
        """
        # Extract the user's message text from the request
        user_message = ""
        if context.message and context.message.parts:
            for part in context.message.parts:
                if hasattr(part, 'root') and hasattr(part.root, 'text'):
                    user_message = part.root.text
                    break
                elif hasattr(part, 'text'):
                    user_message = part.text
                    break

        # Invoke the agent with the user's message
        result = await self.agent.invoke(user_message)

        # Send the response back to the client
        await event_queue.enqueue_event(new_agent_text_message(result))

    async def cancel(
        self, context: RequestContext, event_queue: EventQueue
    ) -> None:
        """Cancel an ongoing task.

        This simple agent doesn't support cancellation.
        In a more complex agent, you might want to implement
        proper cancellation logic here.

        Args:
            context: Contains the request details.
            event_queue: Queue to send events back to the client.

        Raises:
            Exception: Always raises since cancel is not supported.
        """
        raise Exception("cancel not supported")
