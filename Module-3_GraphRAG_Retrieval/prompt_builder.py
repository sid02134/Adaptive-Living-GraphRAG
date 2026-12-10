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
            "If the document excerpts do not contain the answer to the user's question, respond naturally: "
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
1. Answer ONLY the current USER QUESTION directly, naturally, and completely using the RETRIEVED DOCUMENT EXCERPTS above. Ignore earlier conversation topics unless the USER QUESTION explicitly refers back to them.
2. Match the requested style and format:
   - If asked for N points or a summary, provide well-structured, meaningful points covering the key ideas.
   - If asked to explain in simple language, use clear, everyday wording and examples grounded in the document.
   - If asked for methodology, objectives, findings, limitations, or conclusions, provide a thorough explanation based on the document.
3. Cite important document-supported claims inline using the exact source labels shown in the context. Include the page number when one is provided. Never invent a source or page number, and never include chunk IDs or scores.
4. Do NOT add a disclaimer saying information is missing if you already answered the question from the context.
5. CRITICAL: If the RETRIEVED DOCUMENT EXCERPTS do not contain facts answering the current USER QUESTION (for example, unrelated numbers, prices, people, or topics absent from the document), reply ONLY with:
"The uploaded documents do not contain sufficient information to answer this question."
Do NOT invent facts and do NOT answer an earlier question instead.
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
