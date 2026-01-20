"""A2A Test Client.

This script demonstrates how to interact with an A2A server:
1. Discover the agent by fetching its Agent Card
2. Send messages to the agent
3. Receive streaming responses
"""

import asyncio
import logging
from typing import Any
from uuid import uuid4

import httpx

from a2a.client import A2ACardResolver, A2AClient
from a2a.types import (
    MessageSendParams,
    SendMessageRequest,
    SendStreamingMessageRequest,
)


async def main() -> None:
    """Main function demonstrating A2A client usage."""

    # Configure logging
    logging.basicConfig(level=logging.INFO)
    logger = logging.getLogger(__name__)

    # ========================================
    # Step 1: Connect to the A2A Server
    # ========================================
    base_url = 'http://localhost:9999'

    async with httpx.AsyncClient() as httpx_client:

        # ========================================
        # Step 2: Discover the Agent
        # ========================================
        # Use A2ACardResolver to fetch the agent's card
        # The card is served at /.well-known/agent.json

        resolver = A2ACardResolver(
            httpx_client=httpx_client,
            base_url=base_url,
        )

        logger.info(f"Fetching agent card from: {base_url}/.well-known/agent.json")

        try:
            agent_card = await resolver.get_agent_card()
            logger.info("✅ Successfully fetched agent card!")
            print("\n" + "=" * 60)
            print("📇 AGENT CARD")
            print("=" * 60)
            print(f"Name: {agent_card.name}")
            print(f"Description: {agent_card.description}")
            print(f"Version: {agent_card.version}")
            print(f"Capabilities: {agent_card.capabilities}")
            print(f"Skills: {[s.name for s in agent_card.skills]}")
            print("=" * 60 + "\n")
        except Exception as e:
            logger.error(f"Failed to fetch agent card: {e}")
            raise

        # ========================================
        # Step 3: Create A2A Client
        # ========================================
        client = A2AClient(
            httpx_client=httpx_client,
            agent_card=agent_card
        )
        logger.info("A2AClient initialized.")

        # ========================================
        # Step 4: Send a Message (Non-Streaming)
        # ========================================
        print("\n" + "=" * 60)
        print("📤 SENDING MESSAGE (Non-Streaming)")
        print("=" * 60)

        send_message_payload: dict[str, Any] = {
            'message': {
                'role': 'user',
                'parts': [
                    {'kind': 'text', 'text': 'Hello! What can you do?'}
                ],
                'messageId': uuid4().hex,
            },
        }

        request = SendMessageRequest(
            id=str(uuid4()),
            params=MessageSendParams(**send_message_payload)
        )

        logger.info("Sending message: 'Hello! What can you do?'")
        response = await client.send_message(request)

        print("\n📥 RESPONSE:")
        print("-" * 40)
        # Pretty print the response
        response_data = response.model_dump(mode='json', exclude_none=True)
        if 'result' in response_data:
            result = response_data['result']
            if 'status' in result:
                print(f"Status: {result['status'].get('state', 'unknown')}")
            if 'artifacts' in result:
                for artifact in result['artifacts']:
                    for part in artifact.get('parts', []):
                        if 'text' in part:
                            print(f"Agent says: {part['text']}")
        print("-" * 40)

        # ========================================
        # Step 5: Send a Message (Streaming)
        # ========================================
        print("\n" + "=" * 60)
        print("📤 SENDING MESSAGE (Streaming)")
        print("=" * 60)

        streaming_payload: dict[str, Any] = {
            'message': {
                'role': 'user',
                'parts': [
                    {'kind': 'text', 'text': 'Tell me something interesting!'}
                ],
                'messageId': uuid4().hex,
            },
        }

        streaming_request = SendStreamingMessageRequest(
            id=str(uuid4()),
            params=MessageSendParams(**streaming_payload)
        )

        logger.info("Sending streaming message: 'Tell me something interesting!'")
        print("\n📥 STREAMING RESPONSE:")
        print("-" * 40)

        stream_response = client.send_message_streaming(streaming_request)

        async for chunk in stream_response:
            chunk_data = chunk.model_dump(mode='json', exclude_none=True)
            if 'result' in chunk_data:
                result = chunk_data['result']
                if 'status' in result:
                    print(f"[Status: {result['status'].get('state', 'unknown')}]")
                if 'artifacts' in result:
                    for artifact in result['artifacts']:
                        for part in artifact.get('parts', []):
                            if 'text' in part:
                                print(f"Agent says: {part['text']}")

        print("-" * 40)
        print("\n✅ All tests completed successfully!")


if __name__ == '__main__':
    asyncio.run(main())
