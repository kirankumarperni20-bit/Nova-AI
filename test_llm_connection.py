import sys
import os
import time

from nova.core.config.manager import ConfigManager
from nova.brain.llm_provider import GeminiProvider, OpenAIProvider, OllamaProvider

def main():
    print("==================================================")
    print("      NOVA: LLM Connectivity Diagnostics Tool     ")
    print("==================================================")

    # 1. Load configuration
    config = ConfigManager()
    try:
        config.load()
        print("[OK] Configuration loaded successfully.")
    except Exception as e:
        print(f"[ERROR] Failed to load configuration: {e}")
        sys.exit(1)

    provider_name = config.get("ai.provider", "ollama").lower()
    model_name = config.get("ai.model", "llama3")
    print(f"Selected Provider: {provider_name}")
    print(f"Selected Model: {model_name}")

    # 2. Get API key (hiding it) and initialize provider
    api_key = ""
    api_key_loaded = False
    
    if provider_name == "gemini":
        api_key = config.get_secret("gemini_api_key") or config.get("ai.gemini_api_key", "")
        if not api_key:
            api_key = os.environ.get("GEMINI_API_KEY", "")
        api_key_loaded = bool(api_key)
        provider = GeminiProvider(api_key=api_key, model_name=model_name)
        
    elif provider_name == "openai":
        api_key = config.get_secret("openai_api_key") or config.get("ai.openai_api_key", "")
        if not api_key:
            api_key = os.environ.get("OPENAI_API_KEY", "")
        api_key_loaded = bool(api_key)
        provider = OpenAIProvider(api_key=api_key, model_name=model_name)
        
    elif provider_name == "ollama":
        api_key_loaded = True # Ollama is keyless local
        host_url = config.get("ai.ollama_host", "http://localhost:11434")
        provider = OllamaProvider(host_url=host_url, model_name=model_name)
        print(f"Ollama Host URL: {host_url}")
        
    else:
        print(f"[ERROR] Unsupported provider: {provider_name}")
        sys.exit(1)

    print(f"API Key Loaded: {api_key_loaded}")

    # 3. Send the prompt
    prompt = "Reply with exactly the word HELLO."
    system_instruction = "You are a test assistant. You must reply strictly with the requested word and no formatting."

    print(f"\nSending test prompt: '{prompt}'...")
    start_time = time.perf_counter()
    try:
        raw_response = provider.generate(prompt=prompt, system_instruction=system_instruction)
        end_time = time.perf_counter()
        elapsed_time = end_time - start_time
        
        print("\n--- RESULTS ---")
        print(f"Provider Name: {provider_name.upper()}")
        print(f"API Key Loaded: {api_key_loaded}")
        print(f"Raw Response: {raw_response.strip()}")
        print(f"Parsed Response: {raw_response.strip().upper()}")
        print(f"Execution Time: {elapsed_time:.3f} seconds")
        print("----------------")
        print("[OK] Connection test completed successfully.")
        
    except Exception as e:
        end_time = time.perf_counter()
        elapsed_time = end_time - start_time
        print("\n--- RESULTS ---")
        print(f"Provider Name: {provider_name.upper()}")
        print(f"API Key Loaded: {api_key_loaded}")
        print(f"[FAILED] Error occurred: {e}")
        print(f"Execution Time: {elapsed_time:.3f} seconds")
        print("----------------")
        sys.exit(1)

if __name__ == "__main__":
    main()
