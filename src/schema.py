from pydantic import BaseModel
from typing import Optional, Literal, List, Tuple

Status = Literal["OK", "NG"]


class Defect(BaseModel):
    class_name: str
    confidence: float
    bbox: Tuple[float, float, float, float]


class Measurement(BaseModel):
    calibration_proxy_mm: Optional[float] = None
    manual_review: bool = False
    item: str
    measured_mm: float
    reference_mm: float
    tolerance_min_mm: float
    tolerance_max_mm: float
    absolute_error_mm: float
    relative_error_pct: float
    over_limit_mm: float
    status: Status


class Result(BaseModel):
    status: Status
    defects: List[Defect] = []
    anomaly_score: Optional[float] = None
    confidence: Optional[float] = None
    threshold: Optional[float] = None
    measurements: List[Measurement] = []
    visualization: str
    heatmap: Optional[str] = None
    explanation: Optional[str] = None
    calibration_id: Optional[str] = None
    reference_source: Optional[str] = None


class Response(BaseModel):
    sample_id: str
    dataset_id: Literal["D01", "D02", "D03", "MEASURE"]
    task_type: str = "visual_inspection"
    model_version: str
    inspection_result: Result
    elapsed_ms: float
