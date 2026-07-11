import unittest
from nova.core.planner.agent_planner import AgentPlanner
from tests.mocks.mock_llm import MockLLMClient

class TestAgentPlanner(unittest.TestCase):
    def setUp(self):
        self.llm_client = MockLLMClient()
        self.planner = AgentPlanner(self.llm_client)
        self.mock_plugins = [
            {
                "plugin_id": "com.nova.explorer",
                "actions": ["search_files", "open_folder"]
            }
        ]

    def test_classify_intent(self):
        # Verify LLM-driven classifications
        self.assertEqual(self.planner.classify_intent("Hello there"), "CHITCHAT")
        self.assertEqual(self.planner.classify_intent("Exit app"), "DIRECT_COMMAND")
        self.assertEqual(self.planner.classify_intent("find python files"), "MULTI_STEP_PLAN")

        # Verify fallback rules
        self.assertEqual(self.planner.classify_intent("hi"), "CHITCHAT")
        self.assertEqual(self.planner.classify_intent("exit"), "DIRECT_COMMAND")

    def test_generate_plan_success(self):
        plan = self.planner.generate_plan(
            user_input="Find my text files",
            available_plugins=self.mock_plugins,
            context="Workspace is in C:/code"
        )
        
        # Verify plan contains key attributes
        self.assertIsNotNone(plan)
        self.assertEqual(plan["plan_id"], "plan-mock-123")
        self.assertEqual(plan["goal"], "Test goal compilation")
        self.assertEqual(len(plan["steps"]), 2)
        
        # Verify step structures
        step_1 = plan["steps"][0]
        self.assertEqual(step_1["step_id"], 1)
        self.assertEqual(step_1["plugin_id"], "com.nova.explorer")
        self.assertEqual(step_1["action"], "search_files")
        self.assertEqual(step_1["arguments"], {"pattern": "*.txt"})

    def test_generate_plan_self_healing_retry(self):
        # We pass the keyword trigger to simulate validation failure on first attempt
        plan = self.planner.generate_plan(
            user_input="force_fail_validation",
            available_plugins=self.mock_plugins,
            context="Mock context"
        )
        
        # Verify the planner successfully self-healed, retried, and returned a valid plan
        self.assertIsNotNone(plan)
        self.assertEqual(plan["plan_id"], "plan-mock-123")
        self.assertEqual(len(plan["steps"]), 2)

if __name__ == "__main__":
    unittest.main()
