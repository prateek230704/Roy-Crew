"""Standalone embedding test script for ROYCREW knowledge base.

Tests embedding generation via LM Studio's local OpenAI-compatible API.
Make sure LM Studio is running with the nomic-embed-text-v1.5 model loaded.
"""

import asyncio
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from config.app_config import AppConfig


async def test_embedding():
    """Test embedding generation via LM Studio."""
    config = AppConfig()
    client = config.get_client()

    print(f"LM Studio URL: {config.get_base_url()}")
    print(f"Embedding model: {config.get_embedding_model()}\n")

    test_texts = [
        "Nmap is a network scanning tool used for port discovery and service enumeration.",
        "SQL injection is a code injection technique used to attack data-driven applications.",
        "Cross-site scripting (XSS) allows attackers to inject malicious scripts into web pages.",
    ]

    print("Testing embedding generation via LM Studio...\n")

    for text in test_texts:
        response = await client.embeddings.create(
            model=config.get_embedding_model(),
            input=text,
        )
        embedding = response.data[0].embedding
        print(f"Text: {text[:60]}...")
        print(f"Embedding dimensions: {len(embedding)}")
        print(f"First 5 values: {embedding[:5]}\n")

    print("Embedding test complete.")


if __name__ == "__main__":
    asyncio.run(test_embedding())
