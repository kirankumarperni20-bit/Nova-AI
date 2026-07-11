import os
import sys
from loguru import logger
from typing import Any, Optional

from nova.core.logging.filters import LogScrubber
from nova.core.logging.handlers import ProcessQueueHandler, QueueListenerWorker

class LogManager:
    """
    Manages Loguru logger configurations, handlers, rotations, and multi-process queues.
    """
    _listener_worker: Optional[QueueListenerWorker] = None

    @staticmethod
    def setup_logging(
        log_dir: str = "logs",
        level: str = "INFO",
        max_size_mb: int = 10,
        backup_count: int = 14,
        enable_console: bool = True
    ) -> None:
        """
        Configure the main logger handlers, rotations, and filters.
        """
        # Clear default loguru handlers
        logger.remove()

        # Ensure directory exists
        if not os.path.exists(log_dir):
            try:
                os.makedirs(log_dir)
            except Exception as e:
                print(f"[Logging Setup Error] Failed to create log dir '{log_dir}': {e}", file=sys.stderr)
                log_dir = "."

        log_file_path = os.path.join(log_dir, "nova.log")
        scrubber = LogScrubber()

        # Format layout definition
        log_format = (
            "<green>{time:YYYY-MM-DD HH:mm:ss.SSS}</green> | "
            "<level>{level: <8}</level> | "
            "<cyan>{name}</cyan>:<cyan>{function}</cyan>:<cyan>{line}</cyan> - "
            "<level>{message}</level>"
        )

        # 1. Add Rotating File Handler
        try:
            logger.add(
                log_file_path,
                rotation=f"{max_size_mb} MB",
                retention=backup_count,
                compression="zip",
                level=level,
                format=log_format,
                filter=scrubber,
                enqueue=True  # Loguru thread-safety queue
            )
        except Exception as e:
            print(f"[Logging Setup Error] Failed to add file handler: {e}", file=sys.stderr)

        # 2. Add Console Handler if enabled
        if enable_console:
            logger.add(
                sys.stdout,
                level=level,
                format=log_format,
                filter=scrubber,
                colorize=True
            )

        logger.info(f"Logging initialized. Level: {level}, File: {log_file_path}")

    @classmethod
    def start_ipc_queue_listener(cls, mp_queue: Any) -> None:
        """
        Start the background listener consuming logs from auxiliary processes.
        """
        if cls._listener_worker and cls._listener_worker.is_alive():
            return

        cls._listener_worker = QueueListenerWorker(mp_queue, logger)
        cls._listener_worker.start()
        logger.debug("IPC Log Queue Listener started.")

    @classmethod
    def stop_ipc_queue_listener(cls) -> None:
        """
        Terminate the background queue listener thread.
        """
        if cls._listener_worker:
            cls._listener_worker.stop()
            cls._listener_worker.join(timeout=1.0)
            cls._listener_worker = None
            logger.debug("IPC Log Queue Listener stopped.")
