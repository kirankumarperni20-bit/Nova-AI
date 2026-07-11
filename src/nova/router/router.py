import time
import concurrent.futures
from typing import Dict, Any, Optional
from loguru import logger

from nova.brain.schemas import IntentResult
from nova.router.registry import PluginRegistry
from nova.router.router_models import ActionResult
from nova.router.exceptions import RouterError, UnknownIntentError, PluginNotFoundError

class ActionRouter:
    """
    Decoupled Action Router Framework.
    Resolves plugin dependencies from registry, runs actions with thread pool timeouts,
    captures all exceptions, and logs telemetry metrics.
    """

    def __init__(self, registry: PluginRegistry, default_timeout: float = 5.0) -> None:
        self.registry = registry
        self.default_timeout = default_timeout

    def dispatch(self, intent_result: IntentResult) -> ActionResult:
        """
        Dispatch incoming intent to the resolved plugin.
        Enforces execution timeouts and guarantees structured results without crashing.
        """
        intent = intent_result.intent
        logger.info(f"ActionRouter: Incoming Intent received: '{intent}'")

        start_time = time.perf_counter()
        success = False
        output: Dict[str, Any] = {}
        error_msg: Optional[str] = None

        try:
            # 1. Resolve target plugin
            plugin = self.registry.resolve(intent)
            logger.info(f"ActionRouter: Intent '{intent}' resolved to plugin '{plugin.plugin_id}'")

            # 2. Execute plugin action in thread pool with timeout safeguards
            logger.debug(f"ActionRouter: Dispatching execution to '{plugin.plugin_id}.execute'...")
            with concurrent.futures.ThreadPoolExecutor(max_workers=1) as executor:
                # We submit the execute method.
                # Parameters map to execute(action_name, parameters_dict)
                future = executor.submit(plugin.execute, intent, intent_result.parameters)
                
                try:
                    res_dict = future.result(timeout=self.default_timeout)
                    
                    # Validate return structure
                    if isinstance(res_dict, dict):
                        success = res_dict.get("success", False)
                        output = res_dict.get("output", {})
                        error_msg = res_dict.get("error_message")
                    else:
                        success = False
                        error_msg = "Plugin returned invalid response structure (expected dict)."
                except concurrent.futures.TimeoutError:
                    success = False
                    error_msg = f"Execution timeout: exceeded limit of {self.default_timeout} seconds."
                    logger.error(f"ActionRouter: Timeout occurred during execution of '{plugin.plugin_id}'")
                except Exception as e:
                    success = False
                    error_msg = f"Plugin execution crash: {e}"
                    logger.error(f"ActionRouter: Crash occurred during execution of '{plugin.plugin_id}': {e}")

        except PluginNotFoundError as e:
            success = False
            error_msg = str(e)
            logger.warning(f"ActionRouter: Routing resolution failed: {e}")
        except Exception as e:
            success = False
            error_msg = f"Unexpected router dispatch error: {e}"
            logger.critical(f"ActionRouter: Critical routing error: {e}")

        # 3. Calculate telemetry metrics
        end_time = time.perf_counter()
        duration_ms = int((end_time - start_time) * 1000)

        # 4. Log completion metrics
        status_str = "SUCCESS" if success else "FAILURE"
        logger.info(
            f"ActionRouter: Dispatch completed with {status_str}. "
            f"Duration: {duration_ms}ms. Errors: {error_msg or 'None'}"
        )

        return ActionResult(
            success=success,
            output=output,
            error_message=error_msg,
            duration_ms=duration_ms
        )
