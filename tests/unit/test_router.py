import unittest
from unittest.mock import MagicMock
from nova.domain.entities import ExecutionLog
from nova.core.router.action_router import ActionRouter
from nova.core.router.safety_gate import ConsoleConfirmationGate

class MockPlugin:
    """
    Simulates a dynamic registered plugin.
    """
    def __init__(self, succeed: bool = True, output: dict = None) -> None:
        self.succeed = succeed
        self.output = output or {}
        self.invoked_args = None

    def execute(self, action: str, arguments: dict) -> dict:
        self.invoked_args = arguments
        return {"success": self.succeed, "output": self.output}


class TestActionRouter(unittest.TestCase):
    def setUp(self):
        # Mock dependencies
        self.log_repo = MagicMock()
        self.confirmation_gate = ConsoleConfirmationGate(bypass_for_tests=True, force_approval=True)
        self.planner = MagicMock()
        
        self.router = ActionRouter(
            confirmation_gate=self.confirmation_gate,
            log_repository=self.log_repo,
            planner=self.planner
        )

    def test_variable_interpolation(self):
        scope = {
            "step_1": {
                "success": True,
                "output": {
                    "download_path": "C:/downloads/notes.pdf",
                    "meta": {"size": 1024}
                }
            }
        }

        # 1. Simple replacement
        args = {"file_path": "{{step_1.output.download_path}}"}
        interpolated = self.router._interpolate_arguments(args, scope)
        self.assertEqual(interpolated["file_path"], "C:/downloads/notes.pdf")

        # 2. Nested dictionary replacement
        args_nested = {"nested": {"size_val": "{{step_1.output.meta.size}}"}}
        interpolated_nested = self.router._interpolate_arguments(args_nested, scope)
        self.assertEqual(interpolated_nested["nested"]["size_val"], "1024")

        # 3. Reference error (step not executed yet)
        args_err = {"file_path": "{{step_2.output.val}}"}
        with self.assertRaises(ValueError):
            self.router._interpolate_arguments(args_err, scope)

    def test_preconditions_validation(self):
        # 1. Met preconditions
        scope = {"step_1": {"success": True}}
        preconditions = {"step_1_success": True}
        self.assertTrue(self.router._check_preconditions(preconditions, scope))

        # 2. Unmet preconditions
        scope_fail = {"step_1": {"success": False}}
        self.assertFalse(self.router._check_preconditions(preconditions, scope_fail))

        # 3. Missing dependency step
        self.assertFalse(self.router._check_preconditions(preconditions, {}))

    def test_successful_execution_flow(self):
        plugin_id = "com.nova.mock"
        plugin = MockPlugin(succeed=True, output={"data_key": "data_val"})
        registry = {plugin_id: plugin}

        plan = {
            "plan_id": "plan-1",
            "goal": "Test Success",
            "steps": [
                {
                    "step_id": 1,
                    "description": "Run mock action",
                    "plugin_id": plugin_id,
                    "action": "test_action",
                    "arguments": {"key": "val"},
                    "preconditions": {},
                    "postconditions": {}
                }
            ]
        }

        success = self.router.execute_plan(plan, registry)
        self.assertTrue(success)
        self.assertEqual(plugin.invoked_args, {"key": "val"})
        
        # Verify log_repo.save was called
        self.assertTrue(self.log_repo.save.called)

    def test_safety_gate_denial(self):
        # Enforce denial in the test safety gate
        self.router.gate.force_approval = False

        plugin_id = "com.nova.terminal"
        plugin = MockPlugin()
        registry = {plugin_id: plugin}

        plan = {
            "steps": [
                {
                    "step_id": 1,
                    "description": "Run shell command",
                    "plugin_id": plugin_id,
                    # Action is in the dangerous actions list, so it triggers gate
                    "action": "execute_terminal",
                    "arguments": {"command": "rm -rf /"},
                    "preconditions": {}
                }
            ]
        }

        success = self.router.execute_plan(plan, registry)
        # Verify execution fails immediately
        self.assertFalse(success)
        # Verify log repository recorded the failed step
        self.assertTrue(self.log_repo.save.called)

    def test_plan_repair_loop_success(self):
        # Configure a step to fail
        plugin_id = "com.nova.mock"
        failing_plugin = MockPlugin(succeed=False)
        registry = {plugin_id: failing_plugin}

        plan = {
            "plan_id": "plan-original",
            "goal": "Test Repair",
            "steps": [
                {
                    "step_id": 1,
                    "description": "Failing operation",
                    "plugin_id": plugin_id,
                    "action": "fail_action",
                    "arguments": {},
                    "preconditions": {}
                }
            ]
        }

        # Mock the AI Planner to return a successful correction plan
        repair_plan = {
            "plan_id": "plan-repair",
            "steps": [
                {
                    "step_id": 1,
                    "description": "Recovery action",
                    "plugin_id": plugin_id,
                    "action": "recover_action",
                    "arguments": {},
                    "preconditions": {}
                }
            ]
        }
        self.planner.generate_plan.return_value = repair_plan

        # On the second plan execution (the repair plan), we want the mock plugin to succeed
        def side_effect(action, arguments):
            if action == "recover_action":
                return {"success": True, "output": {"repaired": True}}
            return {"success": False, "output": {}}

        failing_plugin.execute = side_effect

        success = self.router.execute_plan(plan, registry)
        # Verify that overall execution succeeds because of the repair plan
        self.assertTrue(success)
        self.assertTrue(self.planner.generate_plan.called)

if __name__ == "__main__":
    unittest.main()
