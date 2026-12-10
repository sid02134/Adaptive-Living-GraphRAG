"""
Module 4: LLM + Trust Engine
File: ollama_client.py
Purpose: Connect to Ollama API for Llama 3 generation with fallback response logic.
"""

import json
import sys
from pathlib import Path
from typing import Optional

try:
    from .config import Module4Config
    from .exceptions import LLMConnectionError
    from .utils import llm_logger
except (ImportError, ValueError):
    try:
        import importlib
        _mod = importlib.import_module("Module-4_LLM_Trust_Engine.config")
        Module4Config = _mod.Module4Config
    except (ImportError, AttributeError):
        import importlib.util
        if "Module-4_LLM_Trust_Engine.config" in sys.modules:
            Module4Config = sys.modules["Module-4_LLM_Trust_Engine.config"].Module4Config
        else:
            _cfg_path = Path(__file__).resolve().parent / "config.py"
            _spec = importlib.util.spec_from_file_location("Module-4_LLM_Trust_Engine.config", _cfg_path)
            _mod = importlib.util.module_from_spec(_spec)
            sys.modules["Module-4_LLM_Trust_Engine.config"] = _mod
            _spec.loader.exec_module(_mod)
            Module4Config = _mod.Module4Config
    try:
        from exceptions import LLMConnectionError
    except (ImportError, AttributeError):
        import importlib.util
        _ex_path = Path(__file__).resolve().parent / "exceptions.py"
        _spec = importlib.util.spec_from_file_location("mod4_exceptions", _ex_path)
        _mod = importlib.util.module_from_spec(_spec)
        _spec.loader.exec_module(_mod)
        LLMConnectionError = getattr(_mod, "LLMConnectionError")
    try:
        from utils import llm_logger
    except (ImportError, AttributeError):
        import importlib.util
        _ut_path = Path(__file__).resolve().parent / "utils.py"
        _spec = importlib.util.spec_from_file_location("mod4_utils", _ut_path)
        _mod = importlib.util.module_from_spec(_spec)
        _spec.loader.exec_module(_mod)
        llm_logger = getattr(_mod, "llm_logger")


class OllamaClient:
    """Manages HTTP REST calls to local Ollama Llama 3 service.

    Attributes:
        base_url (str): Ollama base URL.
        model_name (str): Model identifier (e.g., llama3).
        temperature (float): Generation temperature.
    """

    def __init__(
        self,
        base_url: str = Module4Config.OLLAMA_BASE_URL,
        model_name: str = Module4Config.LLM_MODEL_NAME,
        temperature: float = Module4Config.TEMPERATURE,
        request_timeout: Optional[int] = None
    ) -> None:
        """Initialize OllamaClient.

        Args:
            base_url (str): Base URL of local Ollama server.
            model_name (str): Llama 3 model name.
            temperature (float): Sampling temperature.
            request_timeout (Optional[int]): Request timeout in seconds.
        """
        self.base_url = base_url.rstrip("/")
        self.model_name = model_name
        self.temperature = temperature
        self.request_timeout = request_timeout or getattr(Module4Config, "REQUEST_TIMEOUT", 120)
        self._check_connection()

    def _check_connection(self) -> None:
        """Check connection status with Ollama service."""
        try:
            import urllib.request
            url = f"{self.base_url}/api/tags"
            req = urllib.request.Request(url, method="GET")
            with urllib.request.urlopen(req, timeout=2) as response:
                if response.status == 200:
                    llm_logger.info(f"Successfully connected to Ollama server at {self.base_url}")
                    return
        except Exception as e:
            llm_logger.warning(f"Ollama server not reachable at {self.base_url} ({e}). Initializing offline response fallback mode.")

    def generate(self, prompt: str, system_prompt: Optional[str] = None) -> str:
        """Send prompt to Ollama Llama 3 and return generated text answer.

        Args:
            prompt (str): User prompt text.
            system_prompt (Optional[str]): System instruction.

        Returns:
            str: Generated text response.

        Raises:
            LLMConnectionError: If generation fails completely.
        """
        if not prompt or not prompt.strip():
            return "No prompt provided."

        import time
        import urllib.request
        import urllib.error

        last_reason = "service unavailable"
        url = f"{self.base_url}/api/generate"

        for attempt, ctx_size in enumerate((3072, 2048), start=1):
            try:
                payload = {
                    "model": self.model_name,
                    "prompt": prompt,
                    "stream": False,
                    "options": {
                        "temperature": self.temperature,
                        "num_ctx": ctx_size,
                        "num_predict": 800
                    }
                }
                if system_prompt:
                    payload["system"] = system_prompt

                data = json.dumps(payload).encode("utf-8")
                req = urllib.request.Request(
                    url, data=data, headers={"Content-Type": "application/json"}, method="POST"
                )

                llm_logger.info(
                    f"Sending prompt request to Ollama (attempt={attempt}, model={self.model_name}, "
                    f"num_ctx={ctx_size}, prompt_len={len(prompt)} chars, timeout={self.request_timeout}s)..."
                )
                with urllib.request.urlopen(req, timeout=self.request_timeout) as response:
                    if response.status == 200:
                        res_body = json.loads(response.read().decode("utf-8"))
                        answer = res_body.get("response", "").strip()
                        llm_logger.info(f"Received LLM response ({len(answer)} chars).")
                        return answer
                    last_reason = f"HTTP {response.status}"
            except urllib.error.HTTPError as e:
                last_reason = f"HTTP Error {e.code}: {e.reason}"
                llm_logger.warning(f"Ollama attempt {attempt} failed: {last_reason}")
                if e.code >= 500 and attempt == 1:
                    time.sleep(1.5)
                    continue
                break
            except Exception as e:
                last_reason = str(e)
                llm_logger.warning(f"Ollama attempt {attempt} failed: {last_reason}")
                break

        llm_logger.warning(f"Ollama generation fallback activated due to: {last_reason}")
        return self._fallback_generate(prompt, reason=last_reason)

    def _fallback_generate(self, prompt: str, reason: str = "service unavailable") -> str:
        """Return a context-grounded error fallback when Ollama cannot respond (never generic canned claims)."""
        llm_logger.info(f"Executing extractive fallback response due to: {reason}")
        if "USER QUESTION:" in prompt:
            query_part = prompt.split("USER QUESTION:")[1]
            for marker in ("RESPONSE GUIDELINES:", "INSTRUCTIONS:"):
                query_part = query_part.split(marker)[0]
            query_part = query_part.strip()
        else:
            query_part = prompt.strip()[:120]

        # Extract any real retrieved source excerpts present in the prompt
        context_block = ""
        if "RETRIEVED DOCUMENT EXCERPTS:" in prompt:
            context_block = prompt.split("RETRIEVED DOCUMENT EXCERPTS:")[1].split("USER QUESTION:")[0]
        elif "RETRIEVED DOCUMENT CONTEXT:" in prompt:
            context_block = prompt.split("RETRIEVED DOCUMENT CONTEXT:")[1].split("USER QUESTION:")[0]
        elif "CONTEXT INFORMATION:" in prompt:
            context_block = prompt.split("CONTEXT INFORMATION:")[1].split("USER QUESTION:")[0]

        excerpts = []
        if context_block:
            for line in context_block.splitlines():
                stripped = line.strip()
                if stripped.startswith("[Source:") or stripped.startswith("#### Excerpt") or stripped.startswith("#### Source"):
                    excerpts.append(stripped)
                elif stripped and not stripped.startswith("=") and not stripped.startswith("###") and len(excerpts) <= 6:
                    if excerpts and len(excerpts[-1]) < 280:
                        excerpts[-1] += f" — {stripped[:200]}"

        if excerpts:
            joined = "\n".join(f"- {ex}" for ex in excerpts[:4])
            return (
                f"The local LLM service could not complete answer synthesis for '{query_part}' ({reason}). "
                f"However, the following relevant passages were retrieved from your documents:\n\n{joined}"
            )

        return (
            f"Unable to generate an answer for '{query_part}' because the local LLM service is currently "
            f"unavailable ({reason}). Please ensure Ollama is running and try again."
        )


if __name__ == "__main__":
    client = OllamaClient()
    ans = client.generate("Explain GraphRAG retrieval in simple terms.")
    print("Ollama Output Preview:\n", ans[:300])
