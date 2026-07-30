"""RAG knowledge base with directory-based document loading and cosine similarity search."""

import os
from typing import Optional

import numpy as np
from openai import AsyncOpenAI

from config.app_config import AppConfig


class Kb:
    """Knowledge base with embedding-based retrieval."""

    def __init__(self, knowledge_dir: str):
        self.knowledge_dir = knowledge_dir
        self.config = AppConfig()
        self.client = self.config.get_client()
        self.embedding_model = self.config.get_embedding_model()
        self.documents: list[dict] = []
        self.embeddings: list[list[float]] = []
        self._loaded = False

    async def _ensure_loaded(self):
        """Load and embed documents if not already done."""
        if self._loaded:
            return
        await self._load_documents()
        self._loaded = True

    async def _load_documents(self):
        """Load all text files from the knowledge directory."""
        if not os.path.isdir(self.knowledge_dir):
            return

        for filename in os.listdir(self.knowledge_dir):
            filepath = os.path.join(self.knowledge_dir, filename)
            if not os.path.isfile(filepath):
                continue

            try:
                with open(filepath, "r", encoding="utf-8", errors="ignore") as f:
                    content = f.read().strip()
                if not content:
                    continue

                # Split into chunks for better retrieval
                chunks = self._chunk_text(content, chunk_size=500, overlap=50)
                for i, chunk in enumerate(chunks):
                    self.documents.append(
                        {
                            "source": filename,
                            "chunk_index": i,
                            "content": chunk,
                        }
                    )
            except Exception:
                continue

        # Generate embeddings for all chunks
        if self.documents:
            await self._generate_embeddings()

    def _chunk_text(
        self, text: str, chunk_size: int = 500, overlap: int = 50
    ) -> list[str]:
        """Split text into overlapping chunks."""
        words = text.split()
        chunks = []
        start = 0

        while start < len(words):
            end = start + chunk_size
            chunk = " ".join(words[start:end])
            chunks.append(chunk)
            start = end - overlap

        return chunks

    async def _generate_embeddings(self):
        """Generate embeddings for all document chunks."""
        batch_size = 20
        self.embeddings = []

        for i in range(0, len(self.documents), batch_size):
            batch = self.documents[i : i + batch_size]
            texts = [doc["content"] for doc in batch]

            try:
                response = await self.client.embeddings.create(
                    model=self.embedding_model,
                    input=texts,
                )
                for item in response.data:
                    self.embeddings.append(item.embedding)
            except Exception:
                # Fallback: zero embeddings
                for _ in batch:
                    self.embeddings.append([0.0] * 1536)

    async def search(
        self, query: str, top_k: int = 3, threshold: float = 0.3
    ) -> Optional[str]:
        """Search the knowledge base using cosine similarity."""
        await self._ensure_loaded()

        if not self.documents or not self.embeddings:
            return None

        try:
            response = await self.client.embeddings.create(
                model=self.embedding_model,
                input=query,
            )
            query_embedding = np.array(response.data[0].embedding)
        except Exception:
            return None

        # Compute cosine similarities
        doc_embeddings = np.array(self.embeddings)
        norms = np.linalg.norm(doc_embeddings, axis=1) * np.linalg.norm(
            query_embedding
        )
        # Avoid division by zero
        norms = np.where(norms == 0, 1, norms)
        similarities = np.dot(doc_embeddings, query_embedding) / norms

        # Get top-k results above threshold
        top_indices = np.argsort(similarities)[::-1][:top_k]
        results = []

        for idx in top_indices:
            if similarities[idx] >= threshold:
                doc = self.documents[idx]
                results.append(
                    f"[Source: {doc['source']}]\n{doc['content']}"
                )

        if results:
            return "\n\n---\n\n".join(results)
        return None

    def get_document_count(self) -> int:
        return len(self.documents)
