"""
LLM abstraction layer - supports multiple providers: Ollama, Groq, OpenAI, Anthropic.
All agents use this module for LLM calls.
"""
import asyncio
import httpx
import json
import logging
import os
import time
from typing import Any, Dict, List, Optional
from enum import Enum

logger = logging.getLogger(__name__)

# ─── LLM Provider Configuration ───────────────────────────────────────
class LLMProvider(str, Enum):
    OLLAMA = "ollama"
    GROQ = "groq"
    OPENAI = "openai"
    ANTHROPIC = "anthropic"

# Provider environment variables
LLM_PROVIDER = os.getenv("LLM_PROVIDER", "ollama").lower()
LLM_TIMEOUT = int(os.getenv("LLM_TIMEOUT", "120"))
LLM_MAX_RETRIES = int(os.getenv("LLM_MAX_RETRIES", "3"))

# Ollama Configuration
OLLAMA_BASE_URL = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")
OLLAMA_MODEL = os.getenv("OLLAMA_MODEL", "llama3.2")

# Groq Configuration
GROQ_API_KEY = os.getenv("GROQ_API_KEY", "")
GROQ_MODEL = os.getenv("GROQ_MODEL", "mixtral-8x7b-32768")

# OpenAI Configuration
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "")
OPENAI_MODEL = os.getenv("OPENAI_MODEL", "gpt-3.5-turbo")

# Anthropic Configuration
ANTHROPIC_API_KEY = os.getenv("ANTHROPIC_API_KEY", "")
ANTHROPIC_MODEL = os.getenv("ANTHROPIC_MODEL", "claude-3-haiku-20240307")


class LLMClient:
    """Unified LLM client supporting multiple providers."""

    def __init__(
        self,
        provider: str = LLM_PROVIDER,
        model: Optional[str] = None,
        api_key: Optional[str] = None,
        base_url: Optional[str] = None,
        timeout: int = LLM_TIMEOUT,
    ):
        self.provider = provider.lower()
        self.timeout = timeout
        self._client: Optional[httpx.AsyncClient] = None
        
        # Set provider-specific defaults
        if self.provider == LLMProvider.OLLAMA:
            self.base_url = base_url or OLLAMA_BASE_URL
            self.model = model or OLLAMA_MODEL
            self.api_key = None
        elif self.provider == LLMProvider.GROQ:
            self.base_url = "https://api.groq.com/openai/v1"
            self.model = model or GROQ_MODEL
            self.api_key = api_key or GROQ_API_KEY
            if not self.api_key:
                logger.warning("Groq API key not configured. Set GROQ_API_KEY environment variable.")
        elif self.provider == LLMProvider.OPENAI:
            self.base_url = "https://api.openai.com/v1"
            self.model = model or OPENAI_MODEL
            self.api_key = api_key or OPENAI_API_KEY
            if not self.api_key:
                logger.warning("OpenAI API key not configured. Set OPENAI_API_KEY environment variable.")
        elif self.provider == LLMProvider.ANTHROPIC:
            self.base_url = "https://api.anthropic.com"
            self.model = model or ANTHROPIC_MODEL
            self.api_key = api_key or ANTHROPIC_API_KEY
            if not self.api_key:
                logger.warning("Anthropic API key not configured. Set ANTHROPIC_API_KEY environment variable.")
        else:
            raise ValueError(f"Unknown LLM provider: {provider}")
        
        logger.info(f"LLM initialized - Provider: {self.provider}, Model: {self.model}")

    async def _get_client(self) -> httpx.AsyncClient:
        if self._client is None or self._client.is_closed:
            headers = {}
            if self.api_key:
                headers["Authorization"] = f"Bearer {self.api_key}"
            
            self._client = httpx.AsyncClient(
                base_url=self.base_url,
                timeout=httpx.Timeout(self.timeout),
                headers=headers,
            )
        return self._client

    async def close(self):
        if self._client and not self._client.is_closed:
            await self._client.aclose()

    async def generate(
        self,
        prompt: str,
        system_prompt: Optional[str] = None,
        temperature: float = 0.7,
        max_tokens: int = 2048,
        stream: bool = False,
    ) -> str:
        """Generate a response from the LLM."""
        messages = []
        if system_prompt:
            messages.append({"role": "system", "content": system_prompt})
        messages.append({"role": "user", "content": prompt})

        return await self.chat(
            messages=messages,
            temperature=temperature,
            max_tokens=max_tokens,
        )

    async def chat(
        self,
        messages: List[Dict[str, str]],
        temperature: float = 0.7,
        max_tokens: int = 2048,
    ) -> str:
        """Chat with the LLM using message history."""
        
        for attempt in range(LLM_MAX_RETRIES):
            try:
                client = await self._get_client()
                start = time.time()
                
                if self.provider == LLMProvider.OLLAMA:
                    response = await self._ollama_chat(client, messages, temperature, max_tokens)
                elif self.provider == LLMProvider.GROQ:
                    response = await self._groq_chat(client, messages, temperature, max_tokens)
                elif self.provider == LLMProvider.OPENAI:
                    response = await self._openai_chat(client, messages, temperature, max_tokens)
                elif self.provider == LLMProvider.ANTHROPIC:
                    response = await self._anthropic_chat(client, messages, temperature, max_tokens)
                else:
                    raise ValueError(f"Unknown provider: {self.provider}")
                
                duration = (time.time() - start) * 1000
                logger.debug(f"LLM call took {duration:.0f}ms (attempt {attempt+1})")
                return response
                
            except httpx.HTTPStatusError as e:
                logger.error(f"LLM HTTP error (attempt {attempt+1}): {e.status_code} - {e}")
                if attempt == LLM_MAX_RETRIES - 1:
                    raise
                await asyncio.sleep(2 ** attempt)
            except Exception as e:
                logger.error(f"LLM error (attempt {attempt+1}): {e}")
                if attempt == LLM_MAX_RETRIES - 1:
                    raise RuntimeError(f"LLM unavailable after {LLM_MAX_RETRIES} attempts: {e}")
                await asyncio.sleep(2 ** attempt)

        return "LLM response unavailable."

    async def _ollama_chat(
        self,
        client: httpx.AsyncClient,
        messages: List[Dict[str, str]],
        temperature: float,
        max_tokens: int,
    ) -> str:
        """Ollama API call."""
        payload = {
            "model": self.model,
            "messages": messages,
            "stream": False,
            "options": {
                "temperature": temperature,
                "num_predict": max_tokens,
            },
        }
        response = await client.post("/api/chat", json=payload)
        response.raise_for_status()
        data = response.json()
        return data["message"]["content"]

    async def _groq_chat(
        self,
        client: httpx.AsyncClient,
        messages: List[Dict[str, str]],
        temperature: float,
        max_tokens: int,
    ) -> str:
        """Groq API call (compatible with OpenAI API)."""
        payload = {
            "model": self.model,
            "messages": messages,
            "temperature": temperature,
            "max_tokens": max_tokens,
        }
        response = await client.post("/chat/completions", json=payload)
        response.raise_for_status()
        data = response.json()
        return data["choices"][0]["message"]["content"]

    async def _openai_chat(
        self,
        client: httpx.AsyncClient,
        messages: List[Dict[str, str]],
        temperature: float,
        max_tokens: int,
    ) -> str:
        """OpenAI API call."""
        payload = {
            "model": self.model,
            "messages": messages,
            "temperature": temperature,
            "max_tokens": max_tokens,
        }
        response = await client.post("/chat/completions", json=payload)
        response.raise_for_status()
        data = response.json()
        return data["choices"][0]["message"]["content"]

    async def _anthropic_chat(
        self,
        client: httpx.AsyncClient,
        messages: List[Dict[str, str]],
        temperature: float,
        max_tokens: int,
    ) -> str:
        """Anthropic API call."""
        # Anthropic requires a different message format
        payload = {
            "model": self.model,
            "messages": messages,
            "temperature": temperature,
            "max_tokens": max_tokens,
        }
        response = await client.post("/messages", json=payload)
        response.raise_for_status()
        data = response.json()
        return data["content"][0]["text"]

    async def generate_json(
        self,
        prompt: str,
        system_prompt: Optional[str] = None,
        temperature: float = 0.3,
    ) -> Dict[str, Any]:
        """Generate a JSON-structured response."""
        json_system = (system_prompt or "") + "\nYou must respond ONLY with valid JSON. No markdown, no explanation."
        raw = await self.generate(prompt, system_prompt=json_system, temperature=temperature)
        # Strip markdown code fences if present
        raw = raw.strip()
        if raw.startswith("```"):
            raw = raw.split("```")[1]
            if raw.startswith("json"):
                raw = raw[4:]
        raw = raw.strip().rstrip("```")
        try:
            return json.loads(raw)
        except json.JSONDecodeError as e:
            logger.error(f"Failed to parse LLM JSON: {e}\nRaw: {raw[:200]}")
            return {"error": "JSON parse failed", "raw": raw}

    async def health_check(self) -> bool:
        """Check if LLM provider is configured and accessible."""
        try:
            # For cloud-based providers, just check configuration (avoid wasting API credits)
            if self.provider == LLMProvider.GROQ:
                return bool(self.api_key and self.model)
            elif self.provider == LLMProvider.OPENAI:
                return bool(self.api_key and self.model)
            elif self.provider == LLMProvider.ANTHROPIC:
                return bool(self.api_key and self.model)
            
            # For Ollama, check if the service is reachable
            elif self.provider == LLMProvider.OLLAMA:
                try:
                    client = await self._get_client()
                    response = await client.get("/api/tags", timeout=httpx.Timeout(5.0))
                    data = response.json()
                    models = [m["name"] for m in data.get("models", [])]
                    model_base = self.model.split(":")[0]
                    return any(model_base in m for m in models)
                except Exception as e:
                    logger.debug(f"Ollama health check failed: {e}")
                    return False
            
            return False
        except Exception as e:
            logger.debug(f"Health check error: {e}")
            return False
        except Exception as e:
            logger.warning(f"LLM health check failed: {e}")
            return False


# Global singleton
_llm_client: Optional[LLMClient] = None


def get_llm_client() -> LLMClient:
    """Get or create the global LLM client."""
    global _llm_client
    if _llm_client is None:
        _llm_client = LLMClient()
    return _llm_client
