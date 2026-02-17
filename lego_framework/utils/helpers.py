import json
import re
import logging
from typing import Any, Optional, Dict

logger = logging.getLogger(__name__)

def extract_json_from_text(text: str) -> Optional[Any]:
    """
    Robustly extract JSON from text, handling markdown blocks and leading/trailing junk.
    """
    if not text:
        return None
    
    # 1. Try direct parse
    try:
        return json.loads(text.strip())
    except json.JSONDecodeError:
        pass
    
    # 2. Try markdown code block extraction
    # Matches ```json ... ``` or just ``` ... ```
    pattern = r"```(?:json)?\s*([\s\S]*?)\s*```"
    match = re.search(pattern, text)
    if match:
        try:
            return json.loads(match.group(1).strip())
        except json.JSONDecodeError:
            pass
            
    # 3. Try finding the first '{' or '[' and last '}' or ']'
    start_curly = text.find('{')
    start_square = text.find('[')
    
    # Check which one comes first
    if start_curly != -1 and (start_square == -1 or start_curly < start_square):
        start_idx = start_curly
        end_idx = text.rfind('}')
    elif start_square != -1:
        start_idx = start_square
        end_idx = text.rfind(']')
    else:
        return None
        
    if start_idx != -1 and end_idx != -1 and end_idx > start_idx:
        potential_json = text[start_idx:end_idx+1]
        try:
            return json.loads(potential_json)
        except json.JSONDecodeError as e:
            logger.error(f"Failed to parse extracted JSON: {e}")
            
    return None

def merge_dicts(base: Dict[str, Any], overlay: Dict[str, Any]) -> Dict[str, Any]:
    """Recursively merge two dictionaries."""
    result = base.copy()
    for key, value in overlay.items():
        if key in result and isinstance(result[key], dict) and isinstance(value, dict):
            result[key] = merge_dicts(result[key], value)
        else:
            result[key] = value
    return result
