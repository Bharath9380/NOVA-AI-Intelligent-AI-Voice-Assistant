import os
import logging
from typing import List, Dict, Optional, Any

import httpx
from dotenv import load_dotenv

load_dotenv()

logger = logging.getLogger(__name__)


class OpenRouterService:
    """Service for interacting with the OpenRouter API."""

    BASE_URL = "https://openrouter.ai/api/v1"

    def __init__(self, api_key: Optional[str] = None):
        self.api_key = api_key or os.environ.get("OPENROUTER_API_KEY")
        if not self.api_key:
            raise ValueError("OPENROUTER_API_KEY not configured")
        self.client = httpx.Client(
            base_url=self.BASE_URL,
            headers={
                "Authorization": f"Bearer {self.api_key}",
                "Content-Type": "application/json",
                "HTTP-Referer": "https://nova-ai.local",
                "X-Title": "Nova AI",
            },
            timeout=30.0,
        )

    def list_models(self) -> List[Dict[str, Any]]:
        """Fetch available models from OpenRouter API."""
        try:
            response = self.client.get("/models")
            response.raise_for_status()
            models_data = response.json()
            models = []
            for model in models_data.get("data", []):
                models.append({
                    "id": model.get("id", ""),
                    "name": model.get("name", model.get("id", "")),
                    "description": model.get("description", ""),
                    "context_length": model.get("context_length", 0),
                    "pricing": model.get("pricing", {}),
                    "top_provider": model.get("top_provider", {}),
                    "is_free": model.get("is_free", False),
                    "top_url": model.get("top_url", ""),
                    "available": model.get("available", True),
                })
            return models
        except httpx.HTTPStatusError as e:
            logger.error(f"OpenRouter API error: {e}")
            raise
        except Exception as e:
            logger.error(f"Error fetching models: {e}")
            raise

    def generate_response(
        self,
        model_id: str,
        messages: List[Dict[str, str]],
        system_prompt: Optional[str] = None,
        max_tokens: int = 2048,
        temperature: float = 0.7,
        timeout: int = 30,
    ) -> str:
        """Generate a response from the OpenRouter API."""
        try:
            payload = {
                "model": model_id,
                "messages": [
                    {"role": "system", "content": system_prompt} if system_prompt else {},
                    *messages,
                ],
                "max_tokens": max_tokens,
                "temperature": temperature,
            }
            # Filter out empty system messages
            payload["messages"] = [
                msg for msg in payload["messages"] if msg.get("content", "").strip()
            ]

            response = self.client.post(
                "/chat/completions",
                json=payload,
                timeout=timeout,
            )
            response.raise_for_status()

            data = response.json()
            if data.get("choices") and len(data["choices"]) > 0:
                return data["choices"][0].get("message", {}).get("content", "")
            return ""
        except httpx.TimeoutException:
            logger.error("OpenRouter API timeout")
            raise
        except httpx.HTTPStatusError as e:
            if e.response.status_code == 401:
                logger.error("OpenRouter API unauthorized - invalid API key")
                raise ValueError("Invalid OpenRouter API key")
            elif e.response.status_code == 429:
                logger.error("OpenRouter API rate limit exceeded")
                raise ValueError("Rate limit exceeded. Please try again later.")
            elif e.response.status_code >= 500:
                logger.error(f"OpenRouter API server error: {e}")
                raise ValueError("OpenRouter service unavailable. Please try again later.")
            raise
        except Exception as e:
            logger.error(f"Error generating OpenRouter response: {e}")
            raise

    def check_health(self) -> bool:
        """Check if the OpenRouter service is healthy."""
        try:
            response = self.client.get("/models", timeout=10.0)
            return response.status_code == 200
        except Exception:
            return False

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        self.client.close()


# Convenience function for quick usage
def get_openrouter_service() -> OpenRouterService:
    """Get an configured OpenRouter service instance."""
    return OpenRouterService()