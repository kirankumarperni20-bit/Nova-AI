class RouterError(Exception):
    """Base exception for Action Router errors."""
    pass


class UnknownIntentError(RouterError):
    """Raised when an incoming intent is not known to the system."""
    pass


class PluginNotFoundError(RouterError):
    """Raised when no registered plugin can handle the classified intent."""
    pass


class PluginExecutionError(RouterError):
    """Raised when a plugin crashes or reports a failure during execution."""
    pass


class TimeoutError(RouterError):
    """Raised when plugin execution exceeds the allowed duration threshold."""
    pass
