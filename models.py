from datetime import datetime
from typing import Optional, Dict, Any
from pydantic import BaseModel, Field


class AuditEntry(BaseModel):
    """
    Schema đại diện cho một bản ghi audit log để kiểm toán quyết định
    của Agent và Human Reviewer trong workflow Human-in-the-Loop.
    """
    timestamp: str = Field(
        default_factory=lambda: datetime.now().isoformat(),
        description="Thời điểm diễn ra quyết định (ISO-8601 format)"
    )
    agent_id: str = Field(
        default="churn-risk-agent",
        description="Định danh của Agent đưa ra đề xuất"
    )
    action: str = Field(
        ...,
        description="Hành động được đề xuất hoặc thực thi (ví dụ: send_email, increase_credit_limit)"
    )
    confidence: float = Field(
        ...,
        ge=0.0,
        le=1.0,
        description="Điểm tự tin của agent đối với quyết định (0.0 đến 1.0)"
    )
    reviewer_id: str = Field(
        ...,
        description="Người kiểm duyệt (ví dụ: operator_01, reviewer_admin, hoặc system_auto)"
    )
    decision: str = Field(
        ...,
        description="Quyết định cuối cùng: approve, reject, edit, hoặc auto_executed"
    )
    details: Optional[Dict[str, Any]] = Field(
        default=None,
        description="Thông tin chi tiết bổ sung (reasoning, nội dung chỉnh sửa, payload)"
    )


class CustomerData(BaseModel):
    """
    Schema dữ liệu đầu vào của khách hàng để phục vụ đánh giá rủi ro rời bỏ (Churn Risk).
    """
    customer_id: str
    customer_name: Optional[str] = "Nguyễn Văn A"
    total_operating_income: float = Field(
        ...,
        description="Total Operating Income (TOI) của khách hàng (VNĐ)"
    )
    churn_probability: float = Field(
        ...,
        ge=0.0,
        le=1.0,
        description="Xác suất khách hàng có khả năng rời bỏ dịch vụ"
    )
    tenure_months: int = Field(
        default=12,
        description="Số tháng đã gắn bó với dịch vụ/ngân hàng"
    )
    current_credit_limit: float = Field(
        default=50_000_000,
        description="Hạn mức tín dụng hiện tại (VNĐ)"
    )
