import sys
import os
import threading
from loguru import logger

# Set 'src' folder on top of import paths automatically
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "src")))

from main import CLIApplication
from nova.presentation.gui.dashboard import DashboardApp
from nova.presentation.api.server import APIServerThread

if __name__ == "__main__":
    logger.info("Booting NOVA Desktop GUI app...")
    
    # 1. Initialize the central CLIApplication context (setting up Configs, Logs, and Routers)
    core_app = CLIApplication()
    
    # 2. Start background FastAPI local API server (on default port 8000)
    api_server = APIServerThread(host="127.0.0.1", port=8000, core_app=core_app)
    api_server.start()
    
    # 2. Launch CustomTkinter window on main thread
    try:
        app = DashboardApp(core_app=core_app)
        app.mainloop()
    except Exception as e:
        logger.error(f"GUI crash: {e}")
    finally:
        # 3. Clean shutdown background API thread on window close
        api_server.stop()
