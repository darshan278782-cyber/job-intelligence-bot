"""
Unified AI Client.

Orchestrates all LLM calls across the application.
Tries OpenAI first, falling back to Ollama if OpenAI is not configured
or fails. Features Redis-based caching, structured logging, and error handling.
"""

from __future__ import annotations

import hashlib
import json
from typing import Any, Dict, List, Optional
import httpx
from openai import AsyncOpenAI

from app.config.settings import settings
from app.database.redis import redis_client
from app.utils.logger import structlog
from app.utils.retry import async_retry

logger = structlog.get_logger(__name__)


class AIClient:
    """Unified client for OpenAI and Ollama services with caching and fallback."""

    def __init__(self):
        self.openai_client = None
        if settings.openai_api_key:
            self.openai_client = AsyncOpenAI(
                api_key=settings.openai_api_key,
                timeout=settings.openai_timeout
            )
            logger.info("OpenAI client initialized", model=settings.openai_model)
        else:
            logger.warning("OpenAI API key not set. All AI operations will fall back to Ollama.")

    def _generate_cache_key(self, messages: List[Dict[str, str]], options: Dict[str, Any]) -> str:
        """Generate a stable cache key based on prompt messages and options."""
        serialized = json.dumps({"messages": messages, "options": options}, sort_keys=True)
        hash_val = hashlib.sha256(serialized.encode("utf-8")).hexdigest()
        return f"ai_cache:{hash_val}"

    async def get_cached_response(self, cache_key: str) -> Optional[str]:
        """Retrieve cached AI response if available."""
        try:
            if redis_client:
                cached = await redis_client.get(cache_key)
                if cached:
                    logger.debug("AI cache hit", key=cache_key)
                    return cached.decode("utf-8")
        except Exception as e:
            logger.warning("Failed to read from Redis cache", error=str(e))
        return None

    async def set_cached_response(self, cache_key: str, response: str) -> None:
        """Store AI response in Redis cache."""
        try:
            if redis_client:
                await redis_client.set(cache_key, response, ex=settings.redis_cache_ttl)
                logger.debug("AI response cached", key=cache_key)
        except Exception as e:
            logger.warning("Failed to write to Redis cache", error=str(e))

    async def generate_chat_completion(
        self,
        messages: List[Dict[str, str]],
        json_mode: bool = False,
        temperature: Optional[float] = None,
        max_tokens: Optional[int] = None,
        use_cache: bool = True,
        force_ollama: bool = False
    ) -> str:
        """
        Generate chat completion using OpenAI, falling back to Ollama.
        
        Args:
            messages: List of message dictionaries (role and content)
            json_mode: If True, requests JSON response from the LLM
            temperature: Sampling temperature (defaults to settings value)
            max_tokens: Max tokens to generate
            use_cache: If True, checks and writes to Redis cache
            force_ollama: If True, bypasses OpenAI and goes straight to Ollama
            
        Returns:
            The generated text response.
        """
        temp = temperature if temperature is not None else settings.openai_temperature
        max_t = max_tokens if max_tokens is not None else settings.openai_max_tokens
        
        options = {
            "json_mode": json_mode,
            "temperature": temp,
            "max_tokens": max_t,
            "force_ollama": force_ollama
        }
        
        cache_key = self._generate_cache_key(messages, options)
        
        if use_cache:
            cached = await self.get_cached_response(cache_key)
            if cached:
                return cached

        response_text = None
        
        # Try OpenAI if configured and not bypassed
        if self.openai_client and not force_ollama:
            try:
                response_text = await self._call_openai(messages, json_mode, temp, max_t)
                logger.info("Successfully generated completion via OpenAI")
            except Exception as e:
                logger.error("OpenAI call failed, attempting fallback to Ollama", error=str(e))

        # Fall back to Ollama if OpenAI wasn't used or failed
        if response_text is None:
            try:
                response_text = await self._call_ollama(messages, json_mode, temp)
                logger.info("Successfully generated completion via Ollama")
            except Exception as e:
                logger.error("Ollama call failed", error=str(e))
                raise RuntimeError(f"All AI services failed to generate completion: {str(e)}") from e

        if use_cache and response_text:
            await self.set_cached_response(cache_key, response_text)

        return response_text

    @async_retry(max_retries=3, base_delay=1.0)
    async def _call_openai(
        self,
        messages: List[Dict[str, str]],
        json_mode: bool,
        temperature: float,
        max_tokens: int
    ) -> str:
        """Call OpenAI API with retries."""
        if not self.openai_client:
            raise ValueError("OpenAI client not initialized")
            
        kwargs: Dict[str, Any] = {
            "model": settings.openai_model,
            "messages": messages,
            "temperature": temperature,
            "max_tokens": max_tokens
        }
        
        if json_mode:
            kwargs["response_format"] = {"type": "json_object"}
            
        logger.debug("Calling OpenAI API", model=settings.openai_model)
        response = await self.openai_client.chat.completions.create(**kwargs)
        content = response.choices[0].message.content
        return content or ""

    @async_retry(max_retries=2, base_delay=2.0)
    async def _call_ollama(
        self,
        messages: List[Dict[str, str]],
        json_mode: bool,
        temperature: float
    ) -> str:
        """Call local Ollama API with retries."""
        url = f"{settings.ollama_base_url}/api/chat"
        payload = {
            "model": settings.ollama_model,
            "messages": messages,
            "stream": False,
            "options": {
                "temperature": temperature
            }
        }
        
        if json_mode:
            payload["format"] = "json"
            
        logger.debug("Calling Ollama API", url=url, model=settings.ollama_model)
        
        async with httpx.AsyncClient(timeout=settings.ollama_timeout) as client:
            response = await client.post(url, json=payload)
            response.raise_for_status()
            result = response.json()
            content = result.get("message", {}).get("content", "")
            return content


# Global singleton instance
_ai_client = None

def get_ai_client() -> AIClient:
    """Get or create the global AIClient singleton."""
    global _ai_client
    if _ai_client is None:
        _ai_client = AIClient()
    return _ai_client
