"""
Module 3: GraphRAG Retrieval
File: prompt_builder.py
Purpose: Construct system and user prompts for Llama 3 answer synthesis.
"""

from typing import Dict, Any, List, Optional
from pathlib import Path
try:
    from .utils import logger
except (ImportError, ValueError):
    try:
        from utils import logger
    except (ImportError, AttributeError):
        import importlib.util
        _ut_path = Path(__file__).resolve().parent / "utils.py"
        _spec = importlib.util.spec_from_file_location("module3_utils", _ut_path)
        _mod = importlib.util.module_from_spec(_spec)
        _spec.loader.exec_module(_mod)
        logger = getattr(_mod, "logger")



class PromptBuilder:
    """Builds structured system and user prompts for Llama 3 generation."""

    def __init__(self, system_instruction: str = "") -> None:
        """Initialize PromptBuilder with system instructions.

        Args:
            system_instruction (str): Default system directive.
        """
        self.system_instruction = system_instruction or (
            "You are a helpful, clear, and knowledgeable AI research assistant. "
            "Answer the user's question conversationally and accurately using ONLY the provided document excerpts "
            "and recent conversation context. "
            "Write naturally like ChatGPT or Gemini: use clear paragraphs, headings, or bullet points where helpful, "
            "and explain ideas in simple language when asked. "
            "Never mention internal chunk IDs, database names, or retrieval scores, and never output generic GraphRAG "
            "descriptions unless the document itself is about GraphRAG. Cite factual claims using only source labels "
            "provided in the retrieved context, including page numbers when provided. "
            "If the excerpts answer only part of a question, answer every supported part thoroughly and explicitly state "
            "which specific requested detail is not mentioned in the documents. "
            "If the document excerpts contain NO relevant facts for any part of the user's question, respond naturally: "
            "\"The uploaded documents do not contain sufficient information to answer this question.\""
        )

    def build_prompt(
        self,
        query: str,
        context: str,
        chat_history: Optional[List[Dict[str, str]]] = None
    ) -> Dict[str, str]:
        """Assemble structured system prompt and user prompt pair.

        Args:
            query (str): User query string.
            context (str): Formatted context block from ContextBuilder.
            chat_history (Optional[List[Dict[str, str]]]): Recent conversation turns.

        Returns:
            Dict[str, str]: Dict containing 'system_prompt', 'user_prompt', and 'full_prompt'.
        """
        history_block = ""
        if chat_history:
            recent = chat_history[-4:]
            formatted_turns = []
            for turn in recent:
                role = "User" if turn.get("role") == "user" else "Assistant"
                text = str(turn.get("content", "")).strip()
                if text:
                    formatted_turns.append(f"{role}: {text[:400]}")
            if formatted_turns:
                history_block = (
                    "OPTIONAL FOLLOW-UP CONTEXT (use ONLY if the current USER QUESTION refers back to "
                    "an earlier message with words like 'it', 'that', 'this', or 'explain more'; "
                    "for any standalone question, IGNORE this section completely):\n"
                    + "\n".join(formatted_turns)
                    + "\n\n"
                )

        user_prompt = f"""RETRIEVED DOCUMENT EXCERPTS:
=========================================
{context}
=========================================

{history_block}USER QUESTION:
{query}

RESPONSE GUIDELINES:
1. Answer ONLY the current USER QUESTION directly, naturally, and completely using the RETRIEVED DOCUMENT EXCERPTS above. Ignore earlier conversation topics unless the USER QUESTION explicitly refers back to them (e.g., 'it', 'its', 'that', 'second one', 'explain more').
2. Match the requested style and format:
   - Combine related facts across retrieved passages and multiple documents naturally; use Markdown headings, bullet points, numbered steps, **Markdown tables** for comparisons, or fenced **code blocks** (` ```python ` etc.) when useful.
   - If asked for N points or a summary, provide well-structured, meaningful points covering the key ideas.
   - If asked to explain in simple language, use clear, everyday wording and concrete examples supported by the excerpts.
3. Cite important document-supported claims inline using the exact source labels shown in the context (for example, `[Source: filename.pdf, Page: 4]` or `[Source: filename.pdf]`). Include the page number when one is provided. Never invent a source or page number, and never include chunk IDs or scores.
4. PARTIAL EVIDENCE: When a question has multiple parts and the excerpts cover some parts but omit others, ALWAYS cover both in your response: (a) state what the documents establish with inline citations, AND (b) explicitly state what is not mentioned or not provided in the uploaded documents (do not omit the missing part or invent values).
5. MISSING EVIDENCE: Reply ONLY with "The uploaded documents do not contain sufficient information to answer this question." ONLY when the RETRIEVED DOCUMENT EXCERPTS contain NO facts supporting any part of the current USER QUESTION.
"""
        full_prompt = user_prompt

        logger.info(
            "Built Llama 3 prompt (question_length=%s, prompt_length=%s, system_length=%s).",
            len(query),
            len(full_prompt),
            len(self.system_instruction)
        )
        return {
            "system_prompt": self.system_instruction,
            "user_prompt": user_prompt,
            "full_prompt": full_prompt
        }


if __name__ == "__main__":
    pb = PromptBuilder()
    prompt = pb.build_prompt("What is Neo4j?", "Source [1]: doc.pdf\nNeo4j is a graph database.")
    print("Full Prompt Preview:\n", prompt["full_prompt"][:300])
