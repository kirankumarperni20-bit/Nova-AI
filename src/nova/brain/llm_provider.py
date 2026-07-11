from abc import ABC, abstractmethod
import json
from typing import Dict, Any, Optional
import requests
from loguru import logger

class BaseLLMProvider(ABC):
    """
    Abstract Interface for LLM Providers.
    """

    @abstractmethod
    def generate(self, prompt: str, system_instruction: str) -> str:
        """
        Generate raw text/JSON from the model.

        Args:
            prompt: User context message.
            system_instruction: Core persona constraints.

        Returns:
            The raw text string from the model.
        """
        pass


class GeminiProvider(BaseLLMProvider):
    """
    Google Gemini API connector.
    """

    def __init__(self, api_key: str, model_name: str = "gemini-1.5-flash") -> None:
        self.api_key = api_key
        self.model_name = model_name
        self._initialized = False

        if not self.api_key:
            logger.warning("Gemini API key is empty.")
            return

        try:
            import google.generativeai as genai
            genai.configure(api_key=self.api_key)
            self.genai = genai
            self._initialized = True
        except ImportError as e:
            logger.error(f"google-generativeai module not found: {e}")

    def generate(self, prompt: str, system_instruction: str) -> str:
        if not self.api_key:
            raise RuntimeError("Gemini API Key is empty or not configured. Please set 'gemini_api_key' in config or GEMINI_API_KEY in environment variables.")
        if not self._initialized:
            raise RuntimeError("GeminiProvider is not initialized. Verify google-generativeai module is installed.")

        try:
            try:
                model = self.genai.GenerativeModel(
                    model_name=self.model_name,
                    system_instruction=system_instruction
                )
            except TypeError as te:
                if "system_instruction" in str(te):
                    logger.warning("GenerativeModel does not support system_instruction keyword. Falling back to prompt prefix wrapping.")
                    model = self.genai.GenerativeModel(model_name=self.model_name)
                    prompt = f"{system_instruction}\n\n{prompt}"
                else:
                    raise

            response = model.generate_content(prompt)
            return response.text
        except Exception as e:
            logger.error(f"Gemini API invocation failed: {e}")
            raise RuntimeError(f"Gemini API Call failed: {e}") from e


class OpenAIProvider(BaseLLMProvider):
    """
    OpenAI API connector.
    """

    def __init__(self, api_key: str, model_name: str = "gpt-4o") -> None:
        self.api_key = api_key
        self.model_name = model_name
        self._initialized = False

        if not self.api_key:
            logger.warning("OpenAI API key is empty.")
            return

        try:
            import openai
            self.client = openai.OpenAI(api_key=self.api_key)
            self._initialized = True
        except ImportError:
            logger.error("openai Python library is not installed.")

    def generate(self, prompt: str, system_instruction: str) -> str:
        if not self.api_key:
            raise RuntimeError("OpenAI API Key is empty or not configured. Please set 'openai_api_key' in config or OPENAI_API_KEY in environment variables.")
        if not self._initialized:
            # Fall back to raw HTTP requests to avoid requiring python-openai package dependency in CLI environments
            return self._generate_http_fallback(prompt, system_instruction)

        try:
            response = self.client.chat.completions.create(
                model=self.model_name,
                messages=[
                    {"role": "system", "content": system_instruction},
                    {"role": "user", "content": prompt}
                ],
                response_format={"type": "json_object"}
            )
            return response.choices[0].message.content or ""
        except Exception as e:
            logger.error(f"OpenAI client call failed: {e}")
            raise RuntimeError(f"OpenAI error: {e}") from e

    def _generate_http_fallback(self, prompt: str, system_instruction: str) -> str:
        url = "https://api.openai.com/v1/chat/completions"
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json"
        }
        payload = {
            "model": self.model_name,
            "messages": [
                {"role": "system", "content": system_instruction},
                {"role": "user", "content": prompt}
            ],
            "response_format": {"type": "json_object"}
        }
        try:
            res = requests.post(url, json=payload, headers=headers, timeout=20)
            res.raise_for_status()
            data = res.json()
            return data["choices"][0]["message"]["content"]
        except Exception as e:
            logger.error(f"OpenAI API fallback HTTP request failed: {e}")
            raise RuntimeError(f"OpenAI HTTP error: {e}") from e


class OllamaProvider(BaseLLMProvider):
    """
    Local Ollama connector.
    """

    def __init__(self, host_url: str = "http://localhost:11434", model_name: str = "llama3") -> None:
        self.host_url = host_url.rstrip("/")
        self.model_name = model_name

    def generate(self, prompt: str, system_instruction: str) -> str:
        url = f"{self.host_url}/api/generate"
        
        payload = {
            "model": self.model_name,
            "system": system_instruction,
            "prompt": prompt,
            "format": "json",
            "stream": False
        }

        try:
            res = requests.post(url, json=payload, timeout=30)
            res.raise_for_status()
            data = res.json()
            return data.get("response", "")
        except Exception as e:
            logger.error(f"Local Ollama API invocation failed: {e}")
            raise RuntimeError(f"Ollama error: {e}") from e
