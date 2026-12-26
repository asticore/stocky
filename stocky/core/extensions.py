import json
from pathlib import Path
from typing import Dict, List, Any, Optional
from stocky.core.config import BASE_DIR

class ExtensionRegistry:
    """
    Manages pluggable LLMs, MCP servers, and quantitative Skills for Stocky.
    Persists configuration to config/extensions.json so users can attach custom
    AI models, external MCP tool servers, and strategy skills dynamically.
    """
    def __init__(self, config_path: Optional[Path] = None):
        self.config_path = config_path or (BASE_DIR / "config" / "extensions.json")
        self._data = self._load()

    def _load(self) -> Dict[str, List[Dict[str, Any]]]:
        if self.config_path.exists():
            try:
                with open(self.config_path, "r") as f:
                    return json.load(f)
            except Exception:
                pass
        return {"llms": [], "mcps": [], "skills": []}

    def _save(self):
        self.config_path.parent.mkdir(parents=True, exist_ok=True)
        with open(self.config_path, "w") as f:
            json.dump(self._data, f, indent=2)

    def list_all(self) -> Dict[str, List[Dict[str, Any]]]:
        return self._data

    def add_llm(self, llm_id: str, name: str, provider: str, endpoint: str, model: str, role: str = "General") -> Dict[str, Any]:
        entry = {
            "id": llm_id,
            "name": name,
            "provider": provider,
            "endpoint": endpoint,
            "model": model,
            "enabled": True,
            "role": role
        }
        self._data["llms"] = [x for x in self._data["llms"] if x["id"] != llm_id] + [entry]
        self._save()
        return entry

    def add_mcp(self, mcp_id: str, name: str, transport: str, command: str, capabilities: List[str]) -> Dict[str, Any]:
        entry = {
            "id": mcp_id,
            "name": name,
            "transport": transport,
            "command": command,
            "enabled": True,
            "capabilities": capabilities
        }
        self._data["mcps"] = [x for x in self._data["mcps"] if x["id"] != mcp_id] + [entry]
        self._save()
        return entry

    def add_skill(self, skill_id: str, name: str, trigger: str, path: str = "custom") -> Dict[str, Any]:
        entry = {
            "id": skill_id,
            "name": name,
            "trigger": trigger,
            "enabled": True,
            "path": path
        }
        self._data["skills"] = [x for x in self._data["skills"] if x["id"] != skill_id] + [entry]
        self._save()
        return entry

    def toggle(self, category: str, item_id: str, enabled: bool) -> bool:
        if category not in self._data:
            return False
        for item in self._data[category]:
            if item["id"] == item_id:
                item["enabled"] = enabled
                self._save()
                return True
        return False
