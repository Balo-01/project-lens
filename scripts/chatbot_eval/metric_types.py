from dataclasses import dataclass
from typing import Optional, Dict, Any

@dataclass
class MetricResult:
    name: str
    score: float
    passed: bool
    reason: Optional[str] = None
    extra: Optional[Dict[str, Any]] = None  