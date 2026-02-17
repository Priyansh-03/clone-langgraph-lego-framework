from datetime import datetime
from typing import Dict, Any

class DateTimeProvider:
    """
    Capability to provide real-time date and time information.
    """
    def get_now(self, format: str = "%A, %B %d, %Y %I:%M %p") -> str:
        return datetime.now().strftime(format)
    
    def get_context(self) -> Dict[str, Any]:
        now = datetime.now()
        return {
            "full_datetime": now.strftime("%A, %B %d, %Y %I:%M %p"),
            "date": now.strftime("%Y-%m-%d"),
            "time": now.strftime("%H:%M:%S"),
            "timezone": "local",
            "iso": now.isoformat()
        }
