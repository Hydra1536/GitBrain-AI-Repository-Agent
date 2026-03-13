from core.models import DocumentChunk
from pgvector.django import CosineDistance


def search_similar_chunks(query_embedding, repo_id, k=5):

    results = (
        DocumentChunk.objects
        .filter(repository_id=repo_id)
        .annotate(distance=CosineDistance("embedding", query_embedding))
        .order_by("distance")[:k]
    )

    return [
        {
            "content": r.content,
            "file_path": r.file_path
        }
        for r in results
    ]