import os
import glob
from typing import Dict, Any, List
from loguru import logger

from nova.plugins.base import BasePlugin

class ExplorerPlugin(BasePlugin):
    """
    Explorer Plugin for safe local filesystem lookups.
    Encapsulates list and search routines with error isolations.
    """

    def initialize(self) -> bool:
        logger.info("Initializing Explorer filesystem plugin...")
        return True

    def execute(self, action: str, arguments: Dict[str, Any]) -> Dict[str, Any]:
        """
        Map actions to internal filesystem methods.
        """
        action_lower = action.strip().lower()

        if action_lower == "search_files":
            return self._search_files(arguments)
        elif action_lower == "list_dir":
            return self._list_dir(arguments)
        else:
            return {
                "success": False,
                "output": {},
                "message": f"Action '{action}' not recognized in Explorer plugin."
            }

    def _search_files(self, arguments: Dict[str, Any]) -> Dict[str, Any]:
        directory = arguments.get("directory", ".").strip()
        pattern = arguments.get("pattern", "*").strip()

        if not os.path.exists(directory):
            return {
                "success": False,
                "output": {},
                "message": f"Directory path '{directory}' does not exist."
            }

        try:
            # Safely join and walk searching matches using standard glob
            search_path = os.path.join(directory, "**", pattern)
            # recursive=True allows recursive subfolder queries
            found_files = glob.glob(search_path, recursive=True)
            
            # Normalize path delimiters to forward slashes for cross-platform
            normalized = [f.replace("\\", "/") for f in found_files]
            
            logger.debug(f"Explorer found {len(normalized)} matching files in '{directory}'.")
            return {
                "success": True,
                "output": {"files": normalized},
                "message": f"Found {len(normalized)} files."
            }
        except Exception as e:
            logger.error(f"Explorer search failed: {e}")
            return {
                "success": False,
                "output": {},
                "message": f"File search runtime error: {e}"
            }

    def _list_dir(self, arguments: Dict[str, Any]) -> Dict[str, Any]:
        directory = arguments.get("directory", ".").strip()

        if not os.path.exists(directory):
            return {
                "success": False,
                "output": {},
                "message": f"Directory path '{directory}' does not exist."
            }

        try:
            items = os.listdir(directory)
            logger.debug(f"Explorer listed {len(items)} items in '{directory}'.")
            return {
                "success": True,
                "output": {"items": items},
                "message": f"Listed {len(items)} directory child items."
            }
        except Exception as e:
            logger.error(f"Explorer listing failed: {e}")
            return {
                "success": False,
                "output": {},
                "message": f"Directory list error: {e}"
            }

    def shutdown(self) -> None:
        logger.info("Deactivating Explorer filesystem plugin.")
