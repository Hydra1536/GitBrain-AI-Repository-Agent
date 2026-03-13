def build_prompt(question, context):

    prompt = f"""
You are a senior software engineer.

Use the following repository context to answer the question.

Repository Context:
{context}

Question:
{question}

Answer clearly and reference the code when possible.
"""

    return prompt