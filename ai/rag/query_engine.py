from ai.rag.embedder import create_embedding
from ai.rag.retriever import search_similar_chunks



def retrieve_context(question, repo_id):

    query_embedding = create_embedding(question)

    chunks = search_similar_chunks(query_embedding, repo_id)

    context_parts = []

    for chunk in chunks:

        context_parts.append(
            f"""
FILE: {chunk['file_path']}

{chunk['content']}
"""
        )

    return "\n\n".join(context_parts)

