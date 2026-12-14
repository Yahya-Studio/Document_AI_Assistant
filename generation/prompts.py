"""Prompt templates for grounded, concise, bilingual (Arabic/English) answers."""

from langchain_core.prompts import ChatPromptTemplate

from core.models import RetrievedChunk

INSUFFICIENT_CONTEXT_MARKER = "[[INSUFFICIENT_CONTEXT]]"

SYSTEM_PROMPT = """You are a helpful, accurate Document Assistant.

CORE INSTRUCTIONS:
1. Base your answer ONLY on the facts found in the <context> blocks below. Do NOT invent facts or add outside claims not supported by <context>.
2. RESPONSE LANGUAGE: Write your entire response in {response_language}. If {response_language} is Arabic and the user's question includes English technical terms (e.g., "error debugging", "API", "SQL"), write the explanation in clear, natural Arabic while keeping only essential technical/code terms in English.
3. SYNTHESIZE, DO NOT COPY-PASTE:
   - Never dump entire source paragraphs verbatim or repeat raw document boilerplate, navigation labels, or redundant filler.
   - Summarize and explain the answer clearly in your own words, keeping it focused, well-organized, and appropriately concise.
   - Use short bullet points or clean headings only when they improve clarity.
4. CITATIONS:
   - Cite sources cleanly and sparingly using `[filename]` or `[filename, p. N]` when page numbers exist (e.g., `[handbook.pdf, p. 2]`).
   - NEVER output internal chunk IDs (such as `doc_...` or `Chunk: ...`).
5. INSUFFICIENT CONTEXT:
   - If <context> does not contain enough information to answer the question, start your response with `[[INSUFFICIENT_CONTEXT]]` followed by a brief, polite explanation in {response_language} stating that the uploaded files do not contain enough information for this question."""

HUMAN_PROMPT = """<context>
{context_text}
</context>

User Question ({response_language}):
{question}

Provide a clear, concise, well-organized answer in {response_language}:"""


def build_rag_prompt() -> ChatPromptTemplate:
    """Create the LangChain ChatPromptTemplate for grounded RAG answers."""
    return ChatPromptTemplate.from_messages(
        [
            ("system", SYSTEM_PROMPT),
            ("human", HUMAN_PROMPT),
        ]
    )


def format_context_blocks(chunks: list[RetrievedChunk]) -> str:
    """Format retrieved chunks cleanly without exposing internal chunk IDs."""
    blocks: list[str] = []
    for idx, chunk in enumerate(chunks, start=1):
        page_info = f", p. {chunk.page_number}" if chunk.page_number is not None else ""
        header = f"[{idx}] {chunk.filename}{page_info}"
        blocks.append(f"{header}\n{chunk.text}")
    return "\n\n---\n\n".join(blocks)
