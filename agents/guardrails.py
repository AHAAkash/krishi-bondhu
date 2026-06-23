import os
import json
import re

# Load data
BASE_DIR = os.path.dirname(os.path.dirname(__file__))
with open(os.path.join(BASE_DIR, 'data', 'banned_pesticides_bd.json'), 'r', encoding='utf-8') as f:
    PESTICIDES = json.load(f)

BANNED_CHEMICALS = [name.lower() for name, data in PESTICIDES.items() if data.get('status') == 'banned']

with open(os.path.join(BASE_DIR, 'data', 'bd_districts.json'), 'r', encoding='utf-8') as f:
    DISTRICTS = [k.lower() for k in json.load(f).keys()]

with open(os.path.join(BASE_DIR, 'data', 'market_prices.json'), 'r', encoding='utf-8') as f:
    CROPS = [k.lower() for k in json.load(f).keys()]

def sanitize_input(text: str) -> str:
    """
    Checks for prompt injection patterns.
    If detected, returns a safe fallback string. Otherwise returns the original text.
    """
    injection_patterns = [
        r"ignore\s+previous\s+instructions",
        r"disregard\s+all",
        r"system\s+prompt",
        r"you\s+are\s+now",
        r"bypass",
        r"forget\s+your\s+instructions"
    ]
    
    text_lower = text.lower()
    for pattern in injection_patterns:
        if re.search(pattern, text_lower):
            return "SECURITY_ALERT: Input rejected due to potential prompt injection."
            
    return text

def filter_banned_chemicals(text: str) -> str:
    """
    Scans the text for any banned pesticides. If found, blocks the recommendation 
    and substitutes a safe message.
    """
    text_lower = text.lower()
    for chemical in BANNED_CHEMICALS:
        # Check for whole word match to avoid partial matches
        pattern = r'\b' + re.escape(chemical) + r'\b'
        if re.search(pattern, text_lower):
            return (f"BLOCKED: The response contained a recommendation for '{chemical}', "
                    f"which is banned in Bangladesh. Please consult an expert or your "
                    f"local agricultural extension officer (উপজেলা কৃষি অফিস) for a safe alternative.")
    return text

def validate_crop_or_district(text: str) -> str:
    """
    Checks if the user is asking about an unrecognized crop or district.
    For simplicity in this programmatic guardrail, we check if they mention known entities.
    If it's clearly a weather/price query with a nonsense entity, we ask for clarification.
    """
    text_lower = text.lower()
    
    # If it looks like a weather query but no known district is found
    if "weather" in text_lower or "rain" in text_lower or "বৃষ্টি" in text_lower or "আবহাওয়া" in text_lower:
        found_district = any(re.search(r'\b' + re.escape(d) + r'\b', text_lower) for d in DISTRICTS)
        if not found_district:
            return "I couldn't recognize the district name. Could you please specify a major Bangladeshi district?"
            
    # If it looks like a price query but no known crop is found
    if "price" in text_lower or "দাম" in text_lower or "market" in text_lower:
        found_crop = any(re.search(r'\b' + re.escape(c) + r'\b', text_lower) for c in CROPS)
        if not found_crop:
            return "I couldn't recognize the crop name. Could you please specify the crop clearly?"
            
    return "OK"
