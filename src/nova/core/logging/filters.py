import re
from typing import Any, Dict

class LogScrubber:
    """
    Log message filter that redacts API keys, credentials, and custom secret values.
    """

    def __init__(self) -> None:
        # Core patterns for common secret formats
        self._patterns = [
            (re.compile(r'(api[_-]key\s*[:=]\s*["\']?)([\w-]+)(["\']?)', re.IGNORECASE), r'\1[REDACTED]\3'),
            (re.compile(r'(bearer\s+)([\w.-]+)', re.IGNORECASE), r'\1[REDACTED]'),
            (re.compile(r'(password\s*[:=]\s*["\']?)([^\s"\']+)(["\']?)', re.IGNORECASE), r'\1[REDACTED]\3')
        ]

    def scrub(self, message: str) -> str:
        """
        Scan and redact secrets from a message string.
        """
        if not message:
            return message

        scrubbed = message

        # Apply static regex rules
        for pattern, replacement in self._patterns:
            scrubbed = pattern.sub(replacement, scrubbed)

        # Retrieve active secrets from ConfigManager to redact them dynamically
        try:
            from nova.core.config.manager import ConfigManager
            config = ConfigManager()
            for key in config._secrets:
                val = config.get_secret(key)
                if val and len(val) > 4:  # Avoid redacting short strings like 'yes'
                    # Escape value for safe regex replacing
                    escaped = re.escape(val)
                    scrubbed = re.sub(escaped, "[REDACTED]", scrubbed)
        except Exception:
            # Skip dynamic scrubbing if config manager is not initialized or fails
            pass

        return scrubbed

    def __call__(self, record: Dict[str, Any]) -> bool:
        """
        Loguru filter interface. Modifies the log record message in-place.
        """
        record["message"] = self.scrub(record["message"])
        return True
