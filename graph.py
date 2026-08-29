import json
import os
from typing import TypedDict, Optional, Dict, Any, List
from datetime import datetime

from langgraph.graph import StateGraph, END
from langgraph.checkpoint.memory import MemorySaver

from models import AuditEntry


# ---------------------------------------------------------------------------
# 1. State Definition
# ---------------------------------------------------------------------------
class GraphState(TypedDict):
    """
    Trạng thái dùng chung xuyên suốt LangGraph workflow.
    Lưu trữ toàn bộ thông tin từ Customer data, suy luận của Agent, 
    quyết định phê duyệt của con người và kết quả thực thi.
    """
    customer_id: str
    customer_data: Optional[Dict[str, Any]]
    proposed_action: str
    confidence_score: float
    reasoning: str
    human_decision: Optional[str]  # "approve" | "reject" | "edit" | None
    edited_action: Optional[str]    # Nội dung action sau khi human chỉnh sửa
    reviewer_id: Optional[str]      # ID của reviewer phê duyệt
    routing_reason: Optional[str]   # Lý do kích hoạt luồng (Policy Override vs Escalation)
    execution_result: Optional[str] # Kết quả thực thi cuối cùng


# ---------------------------------------------------------------------------
# Helper: Logging Audit Trail
# ---------------------------------------------------------------------------
AUDIT_LOG_FILE = os.path.join(os.path.dirname(__file__), "audit_log.json")


def record_audit_entry(entry: AuditEntry) -> None:
    """
    Ghi một bản ghi AuditEntry mới vào file audit_log.json mà không ghi đè lịch sử cũ.
    """
    history: List[Dict[str, Any]] = []
    if os.path.exists(AUDIT_LOG_FILE):
        try:
            with open(AUDIT_LOG_FILE, "r", encoding="utf-8") as f:
                content = f.read().strip()
                if content:
                    history = json.loads(content)
        except Exception:
            history = []
    
    # Append bản ghi mới
    history.append(entry.model_dump())
    
    with open(AUDIT_LOG_FILE, "w", encoding="utf-8") as f:
        json.dump(history, f, ensure_ascii=False, indent=2)


# ---------------------------------------------------------------------------
# 2. Agent Reasoning Node
# ---------------------------------------------------------------------------
def evaluate_customer(state: GraphState) -> Dict[str, Any]:
    """
    Node đánh giá dữ liệu khách hàng (TOI, churn probability, tenure),
    thực hiện Agent Reasoning và trả về proposed_action, confidence_score, reasoning.
    """
    customer_id = state.get("customer_id", "UNKNOWN_CUST")
    data = state.get("customer_data") or {}
    
    toi = data.get("total_operating_income", 30_000_000)
    churn_prob = data.get("churn_probability", 0.65)
    tenure = data.get("tenure_months", 12)
    
    # Cho phép ghi đè từ state nếu đã được thiết lập trước (cho mục đích testing)
    if state.get("proposed_action") and state.get("confidence_score") is not None:
        proposed_action = state["proposed_action"]
        confidence_score = state["confidence_score"]
        reasoning = state.get(
            "reasoning",
            f"Predefined action {proposed_action} with confidence {confidence_score}"
        )
    else:
        # Agent Reasoning Logic
        if churn_prob >= 0.70 and toi >= 50_000_000:
            # Khách hàng VIP có nguy cơ rời bỏ cao -> Đề xuất tăng hạn mức tín dụng (High-risk action)
            proposed_action = "increase_credit_limit"
            confidence_score = 0.94
            reasoning = (
                f"Khách hàng {customer_id} có TOI cao ({toi:,.0f} VNĐ) và churn probability cao "
                f"({churn_prob*100:.1f}%). Đề xuất tăng hạn mức tín dụng thêm 20,000,000 VNĐ để giữ chân."
            )
        elif churn_prob >= 0.50:
            # Khách hàng có nguy cơ trung bình -> Gửi email ưu đãi/retention (Low-risk action)
            proposed_action = "send_email"
            if tenure >= 24:
                confidence_score = 0.91
                reasoning = (
                    f"Khách hàng {customer_id} đã gắn bó {tenure} tháng, churn probability {churn_prob*100:.1f}%. "
                    f"Đề xuất gửi email chăm sóc đặc biệt kèm ưu đãi điểm thưởng."
                )
            else:
                # Độ tự tin thấp hơn do thời gian gắn bó ngắn
                confidence_score = 0.78
                reasoning = (
                    f"Khách hàng {customer_id} mới tham gia ({tenure} tháng), churn probability {churn_prob*100:.1f}%. "
                    f"Độ tự tin đánh giá thấp ({confidence_score}), đề xuất gửi email voucher ưu đãi cần kiểm tra."
                )
        else:
            proposed_action = "send_email"
            confidence_score = 0.88
            reasoning = (
                f"Khách hàng {customer_id} có churn probability thấp ({churn_prob*100:.1f}%). "
                f"Đề xuất gửi email thông báo chương trình khách hàng thân thiết định kỳ."
            )
    
    return {
        "customer_id": customer_id,
        "proposed_action": proposed_action,
        "confidence_score": confidence_score,
        "reasoning": reasoning,
        "human_decision": None,
        "execution_result": None
    }


# ---------------------------------------------------------------------------
# 3. Conditional Edge: Confidence Routing + Hard Policy Rules
# ---------------------------------------------------------------------------
def route_action(state: GraphState) -> str:
    """
    Xác định nhánh tiếp theo kết hợp Hard Rules và Confidence Routing.
    
    - Rule 1 (Hard Policy Override): Action `increase_credit_limit` luôn đi đến 
      `execute_high_risk_action` để Human Review, bất kể confidence score.
    - Rule 2 (Auto-Execute): Low-risk action (`send_email`) với confidence >= 0.85 
      -> `execute_low_risk_action`.
    - Rule 3 (Escalate/Suggest): Low-risk action nhưng confidence < 0.85 
      -> `execute_high_risk_action` (bắt buộc Human Review).
    """
    action = state.get("proposed_action", "")
    confidence = state.get("confidence_score", 0.0)
    
    # Rule 1: Hard Policy Override
    if action == "increase_credit_limit":
        return "execute_high_risk_action"
    
    # Rule 2: Auto-Execute for Low-Risk with High Confidence
    if action == "send_email" and confidence >= 0.85:
        return "execute_low_risk_action"
    
    # Rule 3: Escalate if confidence < 0.85
    return "execute_high_risk_action"


# ---------------------------------------------------------------------------
# 4. Action Execution Nodes
# ---------------------------------------------------------------------------
def execute_low_risk_action(state: GraphState) -> Dict[str, Any]:
    """
    Tự động thực thi các hành động rủi ro thấp (Low-risk Action Auto-Execute).
    Ghi lại Audit Log với decision='auto_executed'.
    """
    customer_id = state.get("customer_id", "UNKNOWN")
    action = state.get("proposed_action", "send_email")
    confidence = state.get("confidence_score", 1.0)
    
    exec_msg = f"[AUTO-EXECUTED] Đã tự động gửi email CSKH thành công tới {customer_id}."
    
    # Ghi audit log tự động
    audit_entry = AuditEntry(
        agent_id="churn-risk-agent",
        action=action,
        confidence=confidence,
        reviewer_id="system_auto",
        decision="auto_executed",
        details={
            "customer_id": customer_id,
            "reasoning": state.get("reasoning"),
            "result": exec_msg
        }
    )
    record_audit_entry(audit_entry)
    
    return {
        "execution_result": exec_msg
    }


def execute_high_risk_action(state: GraphState) -> Dict[str, Any]:
    """
    Thực thi hành động sau khi có quyết định từ Human Operator (Approve, Reject, hoặc Edit).
    Node này bị chặn bởi `interrupt_before`, chỉ chạy khi workflow được resume.
    """
    customer_id = state.get("customer_id", "UNKNOWN")
    action = state.get("proposed_action", "")
    confidence = state.get("confidence_score", 0.0)
    decision = state.get("human_decision", "reject")
    reviewer = state.get("reviewer_id", "operator_01")
    edited_action = state.get("edited_action")
    
    if decision == "approve":
        exec_msg = (
            f"[APPROVED] Phê duyệt thành công bởi {reviewer}. "
            f"Hành động '{action}' đã được thực thi cho khách hàng {customer_id}."
        )
        final_action = action
    elif decision == "reject":
        exec_msg = (
            f"[REJECTED] Bị từ chối bởi {reviewer}. "
            f"Hành động '{action}' đối với khách hàng {customer_id} đã bị hủy bỏ (aborted)."
        )
        final_action = action
    elif decision == "edit":
        effective_action = edited_action if edited_action else f"{action} (edited)"
        exec_msg = (
            f"[EDITED & APPROVED] Người duyệt {reviewer} đã chỉnh sửa thành: '{effective_action}'. "
            f"Hành động chỉnh sửa đã được thực thi cho khách hàng {customer_id}."
        )
        final_action = effective_action
    else:
        exec_msg = f"[ABORTED] Quyết định không xác định ({decision}). Workflow kết thúc an toàn."
        final_action = action

    # Ghi lại Audit Log
    audit_entry = AuditEntry(
        agent_id="churn-risk-agent",
        action=final_action,
        confidence=confidence,
        reviewer_id=reviewer,
        decision=decision or "aborted",
        details={
            "customer_id": customer_id,
            "original_action": action,
            "edited_action": edited_action,
            "reasoning": state.get("reasoning"),
            "result": exec_msg
        }
    )
    record_audit_entry(audit_entry)
    
    return {
        "execution_result": exec_msg
    }


# ---------------------------------------------------------------------------
# 5. Graph Compilation with MemorySaver & Interrupt
# ---------------------------------------------------------------------------
def create_churn_risk_graph():
    """
    Xây dựng và compile LangGraph workflow với checkpointer MemorySaver 
    và interrupt_before trước execute_high_risk_action.
    """
    builder = StateGraph(GraphState)
    
    # Thêm các nodes
    builder.add_node("evaluate_customer", evaluate_customer)
    builder.add_node("execute_low_risk_action", execute_low_risk_action)
    builder.add_node("execute_high_risk_action", execute_high_risk_action)
    
    # Thiết lập Entry Point
    builder.set_entry_point("evaluate_customer")
    
    # Thêm Conditional Edge
    builder.add_conditional_edges(
        "evaluate_customer",
        route_action,
        {
            "execute_low_risk_action": "execute_low_risk_action",
            "execute_high_risk_action": "execute_high_risk_action"
        }
    )
    
    # Kết nối các Node kết thúc
    builder.add_edge("execute_low_risk_action", END)
    builder.add_edge("execute_high_risk_action", END)
    
    # Khởi tạo persistent checkpointer
    memory = MemorySaver()
    
    # Compile graph với interrupt_before
    graph = builder.compile(
        checkpointer=memory,
        interrupt_before=["execute_high_risk_action"]
    )
    
    return graph
