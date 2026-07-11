import json
import sys
from typing import Any, Dict, Optional, Type
import requests
from pydantic import BaseModel
from loguru import logger

from nova.domain.planner_interface import ILLMClient

class GeminiClient(ILLMClient):
    """
    Adapter for Google's Gemini Generative AI Cloud API.
    Supports native JSON schema enforcement parameters.
    """

    def __init__(self, api_key: str, model_name: str = "gemini-1.5-flash") -> None:
        self.api_key = api_key
        self.model_name = model_name
        self._initialized = False

        if not api_key:
            raise ValueError("Gemini API Key is missing. Configure a valid key in settings.")

        try:
            import google.generativeai as genai
            genai.configure(api_key=self.api_key)
            self.genai = genai
            self._initialized = True
        except ImportError as e:
            logger.error(f"Google Generative AI library is not installed: {e}")
            raise RuntimeError("Gemini dependency missing: install google-generativeai") from e

    def generate_response(self, prompt: str, system_instruction: Optional[str] = None) -> str:
        if not self._initialized:
            raise RuntimeError("Gemini Client not initialized.")

        try:
            model = self.genai.GenerativeModel(
                model_name=self.model_name,
                system_instruction=system_instruction
            )
            response = model.generate_content(prompt)
            return response.text
        except Exception as e:
            logger.error(f"Gemini generation call failed: {e}")
            raise

    def generate_structured_json(
        self,
        prompt: str,
        schema: Type[BaseModel],
        system_instruction: Optional[str] = None
    ) -> str:
        if not self._initialized:
            raise RuntimeError("Gemini Client not initialized.")

        try:
            # Leverage Gemini's native Pydantic schema enforcement capabilities
            model = self.genai.GenerativeModel(
                model_name=self.model_name,
                system_instruction=system_instruction,
                generation_config={
                    "response_mime_type": "application/json",
                    "response_schema": schema
                }
            )
            response = model.generate_content(prompt)
            return response.text
        except Exception as e:
            logger.error(f"Gemini structured JSON generation call failed: {e}")
            raise


class OllamaClient(ILLMClient):
    """
    Adapter for local offline Ollama endpoints.
    Uses loopback HTTP requests to parse generations.
    """

    def __init__(self, host_url: str = "http://localhost:11434", model_name: str = "llama3") -> None:
        self.host_url = host_url.rstrip("/")
        self.model_name = model_name

    def generate_response(self, prompt: str, system_instruction: Optional[str] = None) -> str:
        url = f"{self.host_url}/api/generate"
        
        # Merge system instructions into prompt format
        full_prompt = prompt
        if system_instruction:
            full_prompt = f"System: {system_instruction}\nUser: {prompt}"

        payload = {
            "model": self.model_name,
            "prompt": full_prompt,
            "stream": False
        }

        try:
            response = requests.post(url, json=payload, timeout=30)
            response.raise_for_status()
            data = response.json()
            return data.get("response", "")
        except Exception as e:
            logger.error(f"Local Ollama generation HTTP call failed: {e}")
            raise

    def generate_structured_json(
        self,
        prompt: str,
        schema: Type[BaseModel],
        system_instruction: Optional[str] = None
    ) -> str:
        url = f"{self.host_url}/api/generate"
        
        # Inject JSON schema instructions into the prompt for local model guidance
        schema_json = json.dumps(schema.model_json_schema(), indent=2)
        guidance = (
            f"You MUST return a JSON object that adheres strictly to the following JSON schema:\n"
            f"{schema_json}\n"
            f"Do not return any surrounding conversation or markup; output only valid JSON.\n"
        )
        
        full_prompt = f"{guidance}\nUser Request: {prompt}"
        if system_instruction:
            full_prompt = f"System: {system_instruction}\n{full_prompt}"

        payload = {
            "model": self.model_name,
            "prompt": full_prompt,
            "format": "json",
            "stream": False
        }

        try:
            response = requests.post(url, json=payload, timeout=45)
            response.raise_for_status()
            data = response.json()
            return data.get("response", "")
        except Exception as e:
            logger.error(f"Local Ollama structured JSON HTTP call failed: {e}")
            raise
