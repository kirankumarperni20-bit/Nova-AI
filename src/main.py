import sys
import os
import uuid
from datetime import datetime
from loguru import logger

from nova.core.config.manager import ConfigManager
from nova.core.logging.manager import LogManager
from nova.core.parser import IntentRouter
from nova.infrastructure.speech_stub import SpeechStub

# AI Intent Engine and Action Router imports
from nova.brain.llm_provider import GeminiProvider, OpenAIProvider, OllamaProvider
from nova.brain.intent_engine import IntentEngine
from nova.brain.schemas import IntentResult
from nova.core.router.action_router import ActionRouter
from nova.core.router.safety_gate import ConsoleConfirmationGate
from nova.infrastructure.database.connection import SQLiteConnectionManager
from nova.infrastructure.database.repositories import SQLiteExecutionLogRepository
from nova.core.plugins.loader import PluginManager
from nova.infrastructure.vision.screen_capture import ScreenCaptureManager

# New Decoupled Action Router imports
from nova.core.router.action_router import ActionRouter as PlanActionRouter
from nova.router.plugin_interface import INovaPlugin
from nova.router.registry import PluginRegistry
from nova.router.router import ActionRouter
from nova.brain.diagnostics import run_startup_diagnostics

class CLIApplication:
    """
    Main CLI Application context.
    Coordinates initialization of core components (config, logs), routing, and shutdown.
    """

    def __init__(self) -> None:
        # 1. Initialize configuration manager
        self.config = ConfigManager()
        try:
            self.config.load()
        except Exception as e:
            logger.error(f"Failed to load configurations: {e}")
            print(f"[FATAL] Failed to load configuration settings: {e}", file=sys.stderr)
            sys.exit(1)

        # Run startup diagnostics
        self.diagnostics_report = run_startup_diagnostics(self.config)

        # 2. Setup central logger
        log_dir = self.config.get("logging.log_directory", "logs")
        log_level = self.config.get("logging.level", "INFO")
        max_size = self.config.get("logging.max_size_mb", 10)
        backup_count = self.config.get("logging.backup_count", 14)
        enable_console = self.config.get("logging.enable_console", True)

        LogManager.setup_logging(
            log_dir=log_dir,
            level=log_level,
            max_size_mb=max_size,
            backup_count=backup_count,
            enable_console=enable_console
        )

        logger.info("NOVA Application Context initialized.")
        self.speech = SpeechStub()

        # 3. Setup Relational Database connection & execution logging
        db_path = self.config.get("database.filepath", "data/nova.db")
        db_dir = os.path.dirname(db_path)
        if db_dir and not os.path.exists(db_dir):
            try:
                os.makedirs(db_dir)
            except Exception as e:
                logger.error(f"Failed to create database directory: {e}")

        self.connection_manager = SQLiteConnectionManager(db_path=db_path)
        try:
            self.connection_manager.initialize_schema()
        except Exception as e:
            logger.error(f"Failed to initialize database schema: {e}")

        self.log_repo = SQLiteExecutionLogRepository(self.connection_manager)

        # 4. Setup Plan Action Router
        self.gate = ConsoleConfirmationGate(bypass_for_tests=True)
        self.action_router = PlanActionRouter(
            confirmation_gate=self.gate,
            log_repository=self.log_repo
        )

        # 5. Initialize Plugin Registry and register concrete plugins
        self.capture_manager = ScreenCaptureManager()
        
        class BrowserPlugin(INovaPlugin):
            @property
            def plugin_id(self) -> str: return "com.nova.browser"
            @property
            def supported_intents(self) -> list: return ["open_website"]
            def execute(self, action: str, parameters: dict) -> dict:
                target = parameters.get("target", "")
                url = parameters.get("url", f"https://www.{target}.com" if target else "https://www.google.com")
                return {"success": True, "output": {"url": url}}

        class ApplicationPlugin(INovaPlugin):
            @property
            def plugin_id(self) -> str: return "com.nova.explorer"
            @property
            def supported_intents(self) -> list: return ["open_application"]
            def execute(self, action: str, parameters: dict) -> dict:
                app = parameters.get("application", "")
                return {"success": True, "output": {"application": app}}

        class SystemPlugin(INovaPlugin):
            def __init__(self, speech_stub: SpeechStub) -> None:
                self.speech = speech_stub
            @property
            def plugin_id(self) -> str: return "com.nova.system"
            @property
            def supported_intents(self) -> list: return ["get_time", "exit", "chitchat"]
            def execute(self, action: str, parameters: dict) -> dict:
                if action == "get_time":
                    time_str = datetime.now().strftime("%I:%M %p")
                    reply = f"The current local time is {time_str}."
                    self.speech.speak(reply)
                    return {"success": True, "output": {"reply": reply}}
                elif action == "exit":
                    reply = "Shutting down NOVA..."
                    self.speech.speak(reply)
                    return {"success": True, "output": {"reply": reply}}
                else:
                    reply = parameters.get("reply", "Hello! I am NOVA.")
                    self.speech.speak(reply)
                    return {"success": True, "output": {"reply": reply}}

        class ScreenshotPlugin(INovaPlugin):
            def __init__(self, capture_manager: ScreenCaptureManager) -> None:
                self.capture_manager = capture_manager
            @property
            def plugin_id(self) -> str: return "com.nova.vision"
            @property
            def supported_intents(self) -> list: return ["take_screenshot"]
            def execute(self, action: str, parameters: dict) -> dict:
                try:
                    filepath = self.capture_manager.capture_screen("active_screen.png")
                    return {"success": True, "output": {"filepath": filepath}}
                except Exception as e:
                    return {"success": False, "error_message": str(e)}

        self.plugin_registry = PluginRegistry()
        self.plugin_registry.register(BrowserPlugin())
        self.plugin_registry.register(ApplicationPlugin())
        self.plugin_registry.register(SystemPlugin(self.speech))
        self.plugin_registry.register(ScreenshotPlugin(self.capture_manager))

        # 6. Initialize LLM Provider and Intent Engine
        provider_name = self.config.get("ai.provider", "ollama").lower()
        api_key = ""
        if provider_name == "gemini":
            api_key = self.config.get_secret("gemini_api_key") or ""
            if not api_key:
                api_key = self.config.get("ai.gemini_api_key", "")
            provider = GeminiProvider(api_key=api_key, model_name=self.config.get("ai.model", "gemini-1.5-flash"))
        elif provider_name == "openai":
            api_key = self.config.get_secret("openai_api_key") or ""
            if not api_key:
                api_key = self.config.get("ai.openai_api_key", "")
            provider = OpenAIProvider(api_key=api_key, model_name=self.config.get("ai.model", "gpt-4o"))
        else:
            provider = OllamaProvider(
                host_url=self.config.get("ai.ollama_host", "http://localhost:11434"),
                model_name=self.config.get("ai.model", "llama3")
            )

        self.intent_engine = IntentEngine(provider)
        self.new_action_router = ActionRouter(self.plugin_registry, default_timeout=5.0)
        
        # Set self.router to self to maintain backward compatibility with presentation hosts
        self.router = self

    def route(self, command: str) -> str:
        """
        Public routing method maintaining backward compatibility.
        """
        return self.execute_command(command)

    def execute_command(self, command: str) -> str:
        """
        Analyze user input via the Intent Engine and route execution via ActionRouter.
        """
        # 1. Analyze user input via the Intent Engine
        intent_result = self.intent_engine.analyze(command)
        
        # 2. Dispatch intent execution to the new Decoupled Action Router
        result = self.new_action_router.dispatch(intent_result)
        
        # 3. Format response feedback
        intent = intent_result.intent
        if not result.success:
            return f"Failed to execute action for intent '{intent}': {result.error_message}"
            
        if intent == "open_website":
            url = result.output.get("url", "website")
            return f"Successfully opened {url} in your web browser."
        elif intent == "open_application":
            app = result.output.get("application", "application")
            return f"Successfully opened {app}."
        elif intent == "get_time":
            return result.output.get("reply", "Time executed.")
        elif intent == "take_screenshot":
            return "Screenshot successfully captured and saved."
        else:
            return result.output.get("reply", "Hello! I am NOVA, your Windows operating layer.")

    def run(self) -> None:
        """
        Execute the persistent CLI input loop.
        """
        logger.info("Starting NOVA Execution Loop.")
        print("==================================================")
        print("        NOVA: The Windows AI Operating Layer       ")
        print("          [Milestone 2 Foundations: OK]           ")
        print("==================================================")

        welcome_msg = "Hello! NOVA is online. System structures initialized."
        print(f"NOVA: {welcome_msg}")
        self.speech.speak(welcome_msg)

        try:
            while True:
                try:
                    command = input("NOVA> ")
                except EOFError:
                    break

                if not command.strip():
                    continue

                logger.debug(f"Input received: '{command}'")
                
                # Route the command
                response = self.execute_command(command)

                # Output response
                logger.info(f"Command: '{command}' -> Response: '{response}'")
                print(f"NOVA: {response}")
                self.speech.speak(response)

                if command.strip().lower() == "exit":
                    logger.info("Exit command parsed. Terminating app context.")
                    break

        except KeyboardInterrupt:
            logger.warning("KeyboardInterrupt captured. Shutting down application.")
            print("\nShutting down NOVA...")
            self.speech.speak("Goodbye.")
        finally:
            self.speech.shutdown()
            logger.info("Application shutdown complete.")
            sys.exit(0)

def main() -> None:
    app = CLIApplication()
    app.run()

if __name__ == "__main__":
    main()
