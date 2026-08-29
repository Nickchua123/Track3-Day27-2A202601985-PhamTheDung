import json
import os
import uuid
import streamlit as st
from datetime import datetime

from graph import create_churn_risk_graph, AUDIT_LOG_FILE
from models import AuditEntry

# ---------------------------------------------------------------------------
# Streamlit Page Config & Custom Styling
# ---------------------------------------------------------------------------
st.set_page_config(
    page_title="HITL Customer Churn Assessment",
    page_icon="🛡️",
    layout="wide",
    initial_sidebar_state="expanded"
)

st.markdown("""
<style>
    .main-header {
        font-size: 2.2rem;
        font-weight: 700;
        color: #1E293B;
        margin-bottom: 0.2rem;
    }
    .sub-header {
        color: #64748B;
        font-size: 1.05rem;
        margin-bottom: 1.5rem;
    }
    .card {
        border-radius: 12px;
        padding: 20px;
        background-color: #FFFFFF;
        box-shadow: 0 4px 12px rgba(0,0,0,0.05);
        border: 1px solid #E2E8F0;
        margin-bottom: 20px;
    }
    .badge-high-risk {
        background-color: #FEE2E2;
        color: #991B1B;
        padding: 4px 10px;
        border-radius: 20px;
        font-size: 0.85rem;
        font-weight: 600;
        display: inline-block;
    }
    .badge-low-risk {
        background-color: #DCFCE7;
        color: #166534;
        padding: 4px 10px;
        border-radius: 20px;
        font-size: 0.85rem;
        font-weight: 600;
        display: inline-block;
    }
    .badge-escalation {
        background-color: #FEF3C7;
        color: #92400E;
        padding: 4px 10px;
        border-radius: 20px;
        font-size: 0.85rem;
        font-weight: 600;
        display: inline-block;
    }
    .metric-value {
        font-size: 1.8rem;
        font-weight: 700;
        color: #0F172A;
    }
</style>
""", unsafe_allow_html=True)


# ---------------------------------------------------------------------------
# Session State Initialization
# ---------------------------------------------------------------------------
if "graph" not in st.session_state:
    st.session_state.graph = create_churn_risk_graph()

if "thread_id" not in st.session_state:
    st.session_state.thread_id = f"thread_{uuid.uuid4().hex[:8]}"

if "reviewer_id" not in st.session_state:
    st.session_state.reviewer_id = "operator_admin"

if "workflow_message" not in st.session_state:
    st.session_state.workflow_message = None


def get_audit_logs():
    if os.path.exists(AUDIT_LOG_FILE):
        try:
            with open(AUDIT_LOG_FILE, "r", encoding="utf-8") as f:
                content = f.read().strip()
                if content:
                    return json.loads(content)
        except Exception:
            return []
    return []


# ---------------------------------------------------------------------------
# Sidebar: Operator Controls & Test Scenarios
# ---------------------------------------------------------------------------
with st.sidebar:
    st.header("⚙️ Cấu hình Operator")
    st.session_state.reviewer_id = st.text_input("Reviewer ID / Tên cán bộ", value=st.session_state.reviewer_id)
    
    st.caption(f"Session Thread ID: `{st.session_state.thread_id}`")
    if st.button("🔄 Tạo phiên làm việc mới (New Thread)", use_container_width=True):
        st.session_state.thread_id = f"thread_{uuid.uuid4().hex[:8]}"
        st.session_state.workflow_message = None
        st.rerun()

    st.markdown("---")
    st.subheader("🎯 Kịch bản Kiểm thử Nhanh")
    
    # Preset 1: Auto-execute
    if st.button("⚡ Case 1: Low-Risk + High Conf\n(Auto-Execute)", use_container_width=True):
        st.session_state.thread_id = f"thread_{uuid.uuid4().hex[:8]}"
        config = {"configurable": {"thread_id": st.session_state.thread_id}}
        payload = {
            "customer_id": "CUST_VIP_AUTO",
            "proposed_action": "send_email",
            "confidence_score": 0.92,
            "reasoning": "Khách hàng thân thiết có churn prob 40%, gửi email chăm sóc định kỳ."
        }
        st.session_state.graph.invoke(payload, config)
        st.session_state.workflow_message = ("success", "Hành động Low-Risk đã được tự động thực thi (Auto-Executed) thành công!")
        st.rerun()

    # Preset 2: Hard Policy Override
    if st.button("🛡️ Case 2: High-Risk + High Conf\n(Hard Rule Override)", use_container_width=True):
        st.session_state.thread_id = f"thread_{uuid.uuid4().hex[:8]}"
        config = {"configurable": {"thread_id": st.session_state.thread_id}}
        payload = {
            "customer_id": "CUST_VIP_FINANCE",
            "proposed_action": "increase_credit_limit",
            "confidence_score": 0.98,
            "reasoning": "Khách hàng TOI 120M, churn prob 85%. Đề xuất tăng hạn mức tín dụng 50,000,000 VNĐ."
        }
        st.session_state.graph.invoke(payload, config)
        st.session_state.workflow_message = ("warning", "Workflow bị tạm dừng bởi Hard Policy Rule (Tăng hạn mức tín dụng)!")
        st.rerun()

    # Preset 3: Low-Risk Escalation
    if st.button("⚠️ Case 3: Low-Risk + Low Conf\n(Escalation Review)", use_container_width=True):
        st.session_state.thread_id = f"thread_{uuid.uuid4().hex[:8]}"
        config = {"configurable": {"thread_id": st.session_state.thread_id}}
        payload = {
            "customer_id": "CUST_UNCERTAIN_01",
            "proposed_action": "send_email",
            "confidence_score": 0.76,
            "reasoning": "Khách hàng mới gắn bó 3 tháng, dữ liệu hành vi chưa đủ độ tin cậy."
        }
        st.session_state.graph.invoke(payload, config)
        st.session_state.workflow_message = ("warning", "Workflow bị tạm dừng do Confidence Score (76%) < 85%!")
        st.rerun()


# ---------------------------------------------------------------------------
# Main View
# ---------------------------------------------------------------------------
st.markdown('<div class="main-header">🛡️ LangGraph HITL Churn Risk Management</div>', unsafe_allow_html=True)
st.markdown('<div class="sub-header">Hệ thống đánh giá rủi ro khách hàng rời bỏ kết hợp Agent Reasoning, Confidence Routing & Human Approval</div>', unsafe_allow_html=True)

if st.session_state.workflow_message:
    msg_type, msg_text = st.session_state.workflow_message
    if msg_type == "success":
        st.success(msg_text)
    elif msg_type == "warning":
        st.warning(msg_text)
    elif msg_type == "info":
        st.info(msg_text)
    elif msg_type == "error":
        st.error(msg_text)

# Layout 2 Cột: Đánh giá khách hàng & Xử lý Pending Action
tab1, tab2 = st.tabs(["📋 Đánh Giá & Phê Duyệt (HITL Console)", "📜 Nhật Ký Kiểm Toán (Audit Trail)"])

with tab1:
    col_input, col_action = st.columns([1, 1], gap="large")
    
    # ------------------ CỘT TRÁI: FORM KHÁCH HÀNG ------------------
    with col_input:
        st.subheader("1. Đánh giá Khách hàng Mới")
        with st.form("customer_eval_form"):
            c_id = st.text_input("Customer ID", value="CUST_" + uuid.uuid4().hex[:5].upper())
            c_name = st.text_input("Tên khách hàng", value="Nguyễn Văn Bảo")
            c_toi = st.number_input("Total Operating Income (TOI - VNĐ/tháng)", value=65_000_000, step=5_000_000)
            c_churn = st.slider("Tỷ lệ dự đoán rời bỏ (Churn Probability)", min_value=0.0, max_value=1.0, value=0.75, step=0.05)
            c_tenure = st.number_input("Số tháng gắn bó (Tenure Months)", value=18, min_value=1, step=1)
            
            submit_btn = st.form_submit_button("🚀 Gửi Agent Đánh Giá", use_container_width=True)
            
            if submit_btn:
                # Tạo thread mới cho khách hàng này
                st.session_state.thread_id = f"thread_{c_id}"
                config = {"configurable": {"thread_id": st.session_state.thread_id}}
                
                input_payload = {
                    "customer_id": c_id,
                    "customer_data": {
                        "total_operating_income": c_toi,
                        "churn_probability": c_churn,
                        "tenure_months": c_tenure
                    }
                }
                
                # Chạy graph
                events = list(st.session_state.graph.stream(input_payload, config))
                
                state = st.session_state.graph.get_state(config)
                if state.next:
                    st.session_state.workflow_message = ("warning", f"Đã tạm dừng graph chờ phê duyệt cho khách hàng {c_id}.")
                else:
                    st.session_state.workflow_message = ("success", f"Khách hàng {c_id} đã được xử lý tự động (Auto-Executed)!")
                st.rerun()

    # ------------------ CỘT PHẢI: ACTION REVIEW CARD ------------------
    with col_action:
        st.subheader("2. Human Approval Interface (HITL)")
        
        config = {"configurable": {"thread_id": st.session_state.thread_id}}
        current_state = st.session_state.graph.get_state(config)
        
        if current_state and current_state.next and "execute_high_risk_action" in current_state.next:
            values = current_state.values
            p_action = values.get("proposed_action", "")
            conf = values.get("confidence_score", 0.0)
            c_id = values.get("customer_id", "N/A")
            reason = values.get("reasoning", "Không có lý do chi tiết.")
            
            # Phân loại lý do giữ lại review
            is_policy_override = (p_action == "increase_credit_limit")
            
            st.markdown(f"""
            <div class="card">
                <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 12px;">
                    <span style="font-weight: 700; font-size: 1.1rem; color: #1E293B;">Pending Action Card</span>
                    {f'<span class="badge-high-risk">🛡️ Hard Policy Override</span>' if is_policy_override else '<span class="badge-escalation">⚠️ Confidence Escalation</span>'}
                </div>
                <div style="margin-bottom: 10px;">
                    <strong>Mã khách hàng:</strong> <code style="font-size: 1rem;">{c_id}</code>
                </div>
                <div style="margin-bottom: 10px;">
                    <strong>Hành động đề xuất:</strong> <span style="font-weight: 600; color: #0284C7;">{p_action}</span>
                </div>
                <div style="margin-bottom: 10px;">
                    <strong>Độ tự tin Agent (Confidence):</strong> <strong>{conf*100:.1f}%</strong>
                </div>
            </div>
            """, unsafe_allow_html=True)
            
            st.progress(conf, text=f"Confidence Score: {conf:.2f} / 1.00 (Ngưỡng Auto-Execute: 0.85)")
            
            with st.container():
                st.markdown(f"**💡 Lý giải của Agent (Reasoning):**")
                st.info(reason)
            
            st.markdown("---")
            st.markdown("### ✍️ Quyết định của Reviewer")
            
            col_b1, col_b2, col_b3 = st.columns(3)
            
            with col_b1:
                if st.button("✅ Approve", type="primary", use_container_width=True):
                    st.session_state.graph.update_state(
                        config,
                        {
                            "human_decision": "approve",
                            "reviewer_id": st.session_state.reviewer_id
                        }
                    )
                    st.session_state.graph.invoke(None, config)
                    st.session_state.workflow_message = ("success", f"Đã duyệt và thực thi hành động '{p_action}' cho khách hàng {c_id}!")
                    st.rerun()
                    
            with col_b2:
                if st.button("❌ Reject", type="secondary", use_container_width=True):
                    st.session_state.graph.update_state(
                        config,
                        {
                            "human_decision": "reject",
                            "reviewer_id": st.session_state.reviewer_id
                        }
                    )
                    st.session_state.graph.invoke(None, config)
                    st.session_state.workflow_message = ("error", f"Đã từ chối hành động '{p_action}' cho khách hàng {c_id}. Action aborted.")
                    st.rerun()

            with col_b3:
                show_edit = st.checkbox("✏️ Edit Action", value=False)
                
            if show_edit:
                with st.container():
                    st.markdown("#### 🛠️ Chỉnh sửa chi tiết hành động")
                    default_edit = f"{p_action} (Điều chỉnh tăng 20,000,000 VNĐ thay vì 50,000,000 VNĐ)" if "increase" in p_action else f"{p_action} (Sửa nội dung email tặng voucher 10%)"
                    edited_input = st.text_area("Hành động / Nội dung điều chỉnh:", value=default_edit)
                    
                    if st.button("💾 Xác nhận & Phê duyệt sửa đổi (Apply Edit)", type="primary", use_container_width=True):
                        st.session_state.graph.update_state(
                            config,
                            {
                                "human_decision": "edit",
                                "edited_action": edited_input,
                                "reviewer_id": st.session_state.reviewer_id
                            }
                        )
                        st.session_state.graph.invoke(None, config)
                        st.session_state.workflow_message = ("info", f"Đã lưu chỉnh sửa và thực thi hành động '{edited_input}' cho khách hàng {c_id}!")
                        st.rerun()
                        
        elif current_state and current_state.values.get("execution_result"):
            st.success("✅ **Trạng thái:** Workflow đã hoàn thành.")
            st.code(current_state.values.get("execution_result"), language="text")
        else:
            st.info("ℹ️ Không có hành động nào đang ở trạng thái chờ duyệt (Pending State). Vui lòng chọn khách hàng hoặc bấm kịch bản test ở sidebar.")


# ---------------------------------------------------------------------------
# Tab 2: Audit Trail Explorer
# ---------------------------------------------------------------------------
with tab2:
    st.subheader("📜 Nhật Ký Kiểm Toán Toàn Diện (Audit Trail Log)")
    logs = get_audit_logs()
    
    if logs:
        # Metrics Bar
        m1, m2, m3, m4 = st.columns(4)
        total_evals = len(logs)
        auto_count = sum(1 for log in logs if log.get("decision") == "auto_executed")
        appr_count = sum(1 for log in logs if log.get("decision") == "approve")
        rej_count = sum(1 for log in logs if log.get("decision") == "reject")
        edit_count = sum(1 for log in logs if log.get("decision") == "edit")
        
        m1.metric("Tổng quyết định", total_evals)
        m2.metric("Tự động (Auto)", f"{auto_count} ({auto_count/total_evals*100:.0f}%)")
        m3.metric("Phê duyệt (Approved)", f"{appr_count}")
        m4.metric("Từ chối / Chỉnh sửa", f"{rej_count} / {edit_count}")
        
        st.markdown("---")
        
        # Display table
        table_data = []
        for log in reversed(logs):
            table_data.append({
                "Thời gian": log.get("timestamp", ""),
                "Reviewer": log.get("reviewer_id", ""),
                "Quyết định": log.get("decision", "").upper(),
                "Hành động": log.get("action", ""),
                "Độ tự tin": f"{log.get('confidence', 0.0)*100:.1f}%",
                "Agent": log.get("agent_id", "")
            })
            
        st.dataframe(table_data, use_container_width=True)
        
        st.markdown("#### 🔍 Chi tiết JSON Logs")
        st.json(logs)
        
        # Download button
        st.download_button(
            label="📥 Tải xuống Audit Log (JSON)",
            data=json.dumps(logs, ensure_ascii=False, indent=2),
            file_name=f"audit_log_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json",
            mime="application/json"
        )
    else:
        st.info("Chưa có bản ghi kiểm toán nào được lưu. Hãy chạy một kịch bản đánh giá để ghi nhận log.")
