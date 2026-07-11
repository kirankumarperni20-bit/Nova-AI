import queue
import threading
from typing import Any, Dict

class ProcessQueueHandler:
    """
    Loguru handler that pushes log records to a multiprocessing Queue.
    Used by subprocesses (GUI, Voice) to delegate log writing to the main Core process.
    """

    def __init__(self, mp_queue: Any) -> None:
        self.queue = mp_queue

    def write(self, message: Any) -> None:
        """
        Invoked by loguru. Extracts record dict and enqueues it.
        """
        # message is a loguru Message string containing the record as attribute
        record = message.record
        
        # Serialize only picklable parts of the record
        log_payload = {
            "level": record["level"].name,
            "message": record["message"],
            "name": record["name"],
            "time": record["time"].timestamp(),
            "pathname": record["file"].path,
            "lineno": record["file"].line,
            "process": record["process"].id,
            "thread": record["thread"].id,
        }
        
        try:
            self.queue.put_nowait(log_payload)
        except Exception:
            # Fallback to sys.stderr if queue is blocked or full
            import sys
            print(f"[Queue Log Dropped] {log_payload['message']}", file=sys.stderr)


class QueueListenerWorker(threading.Thread):
    """
    Background worker thread running in the primary Core process.
    Listens to the log Queue and dispatches logs to the central logger.
    """

    def __init__(self, mp_queue: Any, logger_dispatcher: Any) -> None:
        super().__init__(daemon=True, name="LogQueueListener")
        self.queue = mp_queue
        self.logger = logger_dispatcher
        self._stop_event = threading.Event()

    def run(self) -> None:
        while not self._stop_event.is_set():
            try:
                # Block for 0.5s waiting for log items
                payload: Dict[str, Any] = self.queue.get(timeout=0.5)
                
                # Re-route the log using the main logger's dynamic parameters
                level = payload["level"]
                message = payload["message"]
                
                # loguru allow using the opt() method to override file, line, and name parameters
                self.logger.opt(
                    depth=0,
                    exception=None
                ).bind(
                    subprocess_name=payload["name"],
                    subprocess_pid=payload["process"]
                ).log(level, f"[ProcLog] {message}")
                
            except queue.Empty:
                continue
            except Exception:
                # Catch any ingestion crashes to prevent loop termination
                continue

    def stop(self) -> None:
        self._stop_event.set()
