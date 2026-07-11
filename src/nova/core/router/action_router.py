import re
from uuid import uuid4
from datetime import datetime
from typing import Dict, Any, List, Optional
from loguru import logger

from nova.domain.entities import ExecutionLog
from nova.domain.router_interface import IActionRouter, IConfirmationGate
from nova.domain.memory_interfaces import IExecutionLogRepository

class ActionRouter(IActionRouter):
    """
    Main Plan execution loop.
    Coordinates variable interpolations, safety gates, execution dispatches,
    metrics logging, and self-healing repair tasks.
    """

    def __init__(
        self,
        confirmation_gate: IConfirmationGate,
        log_repository: IExecutionLogRepository,
        planner: Any = None
    ) -> None:
        self.gate = confirmation_gate
        self.log_repo = log_repository
        self.planner = planner
        # Compiled regex token to discover '{{step_X.output.Y}}' variables
        self.var_pattern = re.compile(r"\{\{step_(\d+)\.output\.(.*?)\}\}")

    def execute_plan(self, plan: Dict[str, Any], plugin_registry: Dict[str, Any]) -> bool:
        """
        Execute a complete validated plan.
        """
        plan_id = plan.get("plan_id", str(uuid4()))
        logger.info(f"Starting execution for Plan: {plan_id} (Goal: '{plan.get('goal')}')")

        # Execution scope caching step outputs
        # Key format: 'step_1' -> {'success': True, 'output': {...}}
        scope: Dict[str, Any] = {}

        for step in plan.get("steps", []):
            step_id = step.get("step_id")
            description = step.get("description", "")
            plugin_id = step.get("plugin_id")
            action = step.get("action")
            preconditions = step.get("preconditions", {})
            postconditions = step.get("postconditions", {})

            logger.info(f"Processing Step {step_id}: '{description}'...")

            # 1. Evaluate Preconditions
            if not self._check_preconditions(preconditions, scope):
                logger.error(f"Step {step_id} preconditions failed. Aborting execution.")
                self._write_log(step_id, plugin_id, action, "failed", 0, "Preconditions unmet.")
                return False

            # 2. Variable Interpolation
            try:
                raw_args = step.get("arguments", {})
                interpolated_args = self._interpolate_arguments(raw_args, scope)
            except Exception as e:
                err_msg = f"Variable interpolation failed: {e}"
                logger.error(err_msg)
                self._write_log(step_id, plugin_id, action, "failed", 0, err_msg)
                return False

            # 3. Security Safety Gate
            if not self.gate.confirm_action(plugin_id, action, interpolated_args):
                logger.warning(f"Step {step_id} execution denied by security confirmation gate.")
                self._write_log(step_id, plugin_id, action, "failed", 0, "Action denied by safety gate.")
                return False

            # 4. Dispatch Execution
            start_time = datetime.now()
            status = "failed"
            error_message = None
            step_result: Dict[str, Any] = {}

            plugin = plugin_registry.get(plugin_id)
            if not plugin:
                error_message = f"Plugin '{plugin_id}' is not loaded or registered."
                logger.error(error_message)
            else:
                try:
                    # Dynamically invoke execute() on target plugin
                    if hasattr(plugin, "execute"):
                        step_result = plugin.execute(action, interpolated_args)
                        
                        # Verify structured response
                        if step_result.get("success", False):
                            status = "success"
                        else:
                            error_message = step_result.get("message", "Plugin execution returned success=False.")
                    else:
                        error_message = f"Plugin '{plugin_id}' lacks execution protocol."
                except Exception as e:
                    error_message = str(e)
                    logger.error(f"Plugin execution crash on step {step_id}: {e}")

            # Calculate duration
            duration = int((datetime.now() - start_time).total_seconds() * 1000)
            self._write_log(step_id, plugin_id, action, status, duration, error_message)

            # 5. Evaluate Postconditions
            if status == "success" and postconditions:
                outputs = step_result.get("output", {})
                if not self._check_postconditions(postconditions, outputs):
                    status = "failed"
                    error_message = "Postconditions validation failed."
                    logger.warning(f"Step {step_id} postconditions unmet.")

            # Record result in scope
            scope[f"step_{step_id}"] = {
                "success": status == "success",
                "output": step_result.get("output", {})
            }

            # 6. Handle Failures & Plan Repair
            if status == "failed":
                logger.warning(f"Step {step_id} execution failed. Attempting self-healing repair...")
                repaired = self._attempt_plan_repair(step_id, error_message, plan, plugin_registry)
                if repaired:
                    logger.info("Plan repair succeeded. Workflow resumed.")
                    # If repair succeeded, we assume the goal is met or the rest of the plan is executed in the repair branch
                    return True
                else:
                    logger.error("Plan repair failed. Workflow terminated.")
                    return False

        logger.info(f"Plan {plan_id} completed successfully.")
        return True

    def _interpolate_arguments(self, args: Any, scope: Dict[str, Any]) -> Any:
        """
        Recursively traverse arguments structure and replace variable tokens.
        """
        if isinstance(args, str):
            # Scan for match
            match = self.var_pattern.search(args)
            if not match:
                return args

            step_num = match.group(1)
            path = match.group(2)

            step_key = f"step_{step_num}"
            if step_key not in scope:
                raise ValueError(f"Reference error: Step {step_num} has not executed yet.")

            step_output = scope[step_key].get("output", {})
            
            # Walk the path in output (nested dictionary resolution)
            val: Any = step_output
            for part in path.split("."):
                if isinstance(val, dict) and part in val:
                    val = val[part]
                else:
                    raise KeyError(f"Variable path '{path}' not found in step {step_num} outputs.")

            # Replace token
            replaced = self.var_pattern.sub(str(val), args)
            return replaced

        elif isinstance(args, dict):
            return {k: self._interpolate_arguments(v, scope) for k, v in args.items()}
        elif isinstance(args, list):
            return [self._interpolate_arguments(item, scope) for item in args]
        else:
            return args

    def _check_preconditions(self, preconditions: Dict[str, Any], scope: Dict[str, Any]) -> bool:
        """
        Check if previous step dependencies passed.
        Format: {'step_1_success': True}
        """
        for cond, expected_val in preconditions.items():
            if cond.endswith("_success"):
                dep_step = cond.replace("_success", "")
                if dep_step not in scope:
                    return False
                if scope[dep_step].get("success") != expected_val:
                    return False
        return True

    def _check_postconditions(self, postconditions: Dict[str, Any], outputs: Dict[str, Any]) -> bool:
        """
        Check output dictionary keys against expected properties.
        Format: {'file_exists': True}
        """
        for key, val in postconditions.items():
            if key not in outputs:
                return False
            # If the postcondition demands a boolean check
            if isinstance(val, bool) and bool(outputs[key]) != val:
                return False
        return True

    def _attempt_plan_repair(
        self,
        failed_step_id: int,
        error_msg: Optional[str],
        original_plan: Dict[str, Any],
        plugin_registry: Dict[str, Any]
    ) -> bool:
        """
        Trigger the AI Planner to generate a repair plan and execute it.
        """
        if not self.planner:
            logger.warning("No Planner injected. Plan Repair cannot execute.")
            return False

        logger.info(f"Requesting repair plan from AI Planner for step {failed_step_id} failure...")
        
        # Build contextual query for the planner
        repair_query = (
            f"Step {failed_step_id} failed with error: '{error_msg}'. "
            f"Original plan goal was: '{original_plan.get('goal')}'. "
            f"Generate a corrected plan to achieve this goal."
        )

        try:
            # Generate a new sub-plan
            repair_plan = self.planner.generate_plan(
                user_input=repair_query,
                available_plugins=list(plugin_registry.keys()), # Simplification for tests
                context="Self-Correction executing."
            )
            
            # Recursively execute the repair plan
            return self.execute_plan(repair_plan, plugin_registry)
        except Exception as e:
            logger.error(f"Plan repair loop failed: {e}")
            return False

    def _write_log(
        self,
        step_id: int,
        plugin_id: str,
        action: str,
        status: str,
        duration: int,
        error_msg: Optional[str]
    ) -> None:
        """
        Write execution metric record to repository.
        """
        try:
            log = ExecutionLog(
                id=str(uuid4()),
                step_name=f"step_{step_id}_{action}",
                plugin_id=plugin_id,
                status=status,
                duration_ms=duration,
                error_message=error_msg,
                timestamp=datetime.now()
            )
            self.log_repo.save(log)
        except Exception as e:
            logger.error(f"Failed to log execution metrics to database: {e}")
