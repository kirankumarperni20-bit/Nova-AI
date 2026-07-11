import os
import requests
from typing import Dict, Any, List
from loguru import logger

from nova.core.config.manager import ConfigManager

def run_startup_diagnostics(config: ConfigManager) -> Dict[str, Any]:
    """
    Perform a complete startup health check of the AI Brain subsystem.
    """
    logger.info("Starting AI Brain Diagnostic Health Check...")
    
    provider = config.get("ai.provider", "ollama").lower()
    model = config.get("ai.model", "unknown")
    
    report: Dict[str, Any] = {
        "config_loaded": config.is_loaded(),
        "provider_selected": provider,
        "model_selected": model,
        "api_key_loaded": False,
        "environment_variables_loaded": False,
        "errors": [],
        "warnings": []
    }

    # 1. Check if config file was loaded successfully
    if not config.is_loaded():
        report["errors"].append("Configuration manager is not loaded.")
        logger.error("Diagnostic: Configuration manager is not loaded.")

    # 2. Check API keys and Env overrides based on provider type
    if provider == "gemini":
        key = config.get_secret("gemini_api_key") or config.get("ai.gemini_api_key", "")
        env_key = os.environ.get("GEMINI_API_KEY", "")
        
        if env_key:
            report["environment_variables_loaded"] = True
            logger.info("Diagnostic: GEMINI_API_KEY environment variable detected.")
            
        if key or env_key:
            report["api_key_loaded"] = True
        else:
            report["errors"].append("Gemini API key is completely missing in both configs and environment variables.")
            logger.error("Diagnostic: Gemini API key is missing.")

    elif provider == "openai":
        key = config.get_secret("openai_api_key") or config.get("ai.openai_api_key", "")
        env_key = os.environ.get("OPENAI_API_KEY", "")
        
        if env_key:
            report["environment_variables_loaded"] = True
            logger.info("Diagnostic: OPENAI_API_KEY environment variable detected.")
            
        if key or env_key:
            report["api_key_loaded"] = True
        else:
            report["errors"].append("OpenAI API key is completely missing in both configs and environment variables.")
            logger.error("Diagnostic: OpenAI API key is missing.")

    elif provider == "ollama":
        # Ollama does not require keys, check endpoint connectivity
        host = config.get("ai.ollama_host", "http://localhost:11434")
        logger.info(f"Diagnostic: Pinging local Ollama host at {host}...")
        try:
            # 1.0 second timeout to avoid blocking main boot sequence
            res = requests.get(host, timeout=1.0)
            if res.status_code == 200:
                report["api_key_loaded"] = True # Mapped as operational
                logger.info("Diagnostic: Local Ollama server is online and responding.")
            else:
                report["warnings"].append(f"Ollama host returned status {res.status_code}.")
                logger.warning(f"Diagnostic: Ollama host returned status {res.status_code}.")
        except Exception as e:
            report["errors"].append(f"Local Ollama server is offline or unreachable at {host}: {e}")
            logger.error(f"Diagnostic: Ollama ping failed: {e}")

    else:
        report["errors"].append(f"Selected provider '{provider}' is not supported.")
        logger.error(f"Diagnostic: Unknown provider: {provider}")

    logger.info("AI Brain Diagnostic Health Check completed.")
    return report
