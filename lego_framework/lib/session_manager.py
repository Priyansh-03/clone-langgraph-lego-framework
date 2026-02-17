import os
import json
import uuid
from datetime import datetime
from typing import Dict, Any, List, Optional

class SessionManager:
    def __init__(self, sessions_dir: str = "sessions"):
        self.sessions_dir = sessions_dir
        os.makedirs(self.sessions_dir, exist_ok=True)
        self.current_session_id = None
        self.current_log: List[Dict[str, Any]] = []

    def start_session(self, session_id: Optional[str] = None) -> str:
        """Starts a new session or loads an existing one."""
        if not session_id:
            session_id = str(uuid.uuid4())[:8]
        
        self.current_session_id = session_id
        session_path = self._get_session_path(session_id)
        
        if os.path.exists(session_path):
            try:
                with open(session_path, "r", encoding="utf-8") as f:
                    self.current_log = json.load(f)
            except:
                self.current_log = []
        else:
            self.current_log = []
            
        return session_id

    def capture_context_snapshot(self, context: Any) -> List[str]:
        """Returns a list of keys currently in the context state."""
        return list(context._state.keys())

    def log_transaction(self, 
                        user_query: Dict[str, str], 
                        routing: Dict[str, Any], 
                        agents: List[Dict[str, Any]],
                        context: Dict[str, List[str]],
                        final_output: Dict[str, Any],
                        msg_id: Optional[str] = None) -> str:
        """
        Logs a 'Golden Record' transaction.
        user_query: {raw, normalized, detected_intent}
        routing: {llm_used, planner_used, reason}
        agents: list of {agent_name, input_capabilities, output_capabilities, output_ref, status, duration_ms}
        context: {capabilities_before, capabilities_after}
        final_output: {capability, output_ref, rendered_text}
        """
        if not msg_id:
            msg_id = str(uuid.uuid4())[:8]
            
        transaction = {
            "session_id": self.current_session_id,
            "message_id": msg_id,
            "timestamp": datetime.now().isoformat(),
            "user_query": user_query,
            "routing": routing,
            "context": context,
            "agents": agents,
            "final_output": final_output
        }
        
        self.current_log.append(transaction)
        self._save()
        return msg_id

    def _get_session_path(self, session_id: str) -> str:
        return os.path.join(self.sessions_dir, f"{session_id}.json")

    def _save(self):
        if not self.current_session_id:
            return
            
        path = self._get_session_path(self.current_session_id)
        with open(path, "w") as f:
            json.dump(self.current_log, f, indent=2)

    def get_last_interaction(self) -> Optional[Dict[str, Any]]:
        return self.current_log[-1] if self.current_log else None
