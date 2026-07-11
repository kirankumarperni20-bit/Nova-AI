# NOVA Workspace Customization Rules

These rules apply to all AI agents and developers working on the NOVA repository. They enforce coding standards, security constraints, architectural integrity, and software development workflows.

---

## 🛡️ Security Guardrails (Non-Negotiable)

1. **Explicit Permission Required**:
   - Never write code that deletes files, edits registry entries, or runs terminal commands silently.
   - All destructive actions *must* go through the `ActionRouter` safety verification gate, prompting the user for confirmation.
2. **Offline-First Priority**:
   - Default all voice processing (transcription, synthesis) and database operations to run locally.
   - Use cloud API fallbacks only when configured by the user explicitly.
3. **No Unsafe Python Executions**:
   - Do not use `eval()` or `exec()` for running untrusted plugin code.
   - Avoid executing dynamically generated shell scripts without checking the exact string against safety regex.

---

## 🏗️ Architecture Rules

1. **Strict Clean Architecture Layers**:
   - Presentation (GUI, Web APIs) may only depend on the Application layer.
   - Application (Planners, Routers, Use cases) may only depend on the Domain layer.
   - Domain (Interfaces, Core entities) must have *zero dependencies* on external libraries or other layers (except standard library).
   - Infrastructure (SQLite, Playwright, Faster Whisper) implements the interfaces declared in the Domain layer.
2. **Dependency Injection**:
   - Avoid direct instantiation of infrastructure classes inside the Application layer. Use abstract base classes and pass dependencies via constructors or initializers.
3. **Single Responsibility Principle (SRP)**:
   - Keep classes and functions focused. A module must have only one reason to change. If a class performs both database access and layout rendering, it violates SRP and must be split.

---

## 💻 Coding Standards

- **Formatting**: Always format Python files using standard PEP 8 spacing, using modern ruff or black formatting rules.
- **Type Hints**: Type hints are *mandatory* for all function signatures and public attributes. Use `typing.Any` only as a last resort.
- **Naming Conventions**:
  - Classes: PascalCase (e.g. `ActionRouter`, `BasePlugin`)
  - Functions, variables, files, and modules: snake_case (e.g. `execute_action`, `db_helper.py`)
  - Constants: UPPER_SNAKE_CASE (e.g. `DEFAULT_POLLING_INTERVAL_SEC`)
- **Documentation**:
  - Every file must start with a docstring explaining its purpose.
  - Every public class and function must include a docstring following the Google Python Style Guide format.
- **Logging**:
  - Use the centralized `nova.core.logging` module.
  - Log every action startup, failure, and execution time using the appropriate severity level (`INFO`, `WARNING`, `ERROR`).

---

## 🧪 Testing Requirements

1. **Unit Tests**:
   - Every class must have matching unit tests under `tests/unit/`.
   - Test files must follow the name `test_<module_name>.py`.
2. **Mocking**:
   - Always mock external web requests, OS automation calls (mouse/keyboard), and API calls (Gemini/OpenAI) using `pytest-mock` or standard unittest mocks.
3. **Coverage**:
   - Ensure the test suite maintains coverage above 85%.
