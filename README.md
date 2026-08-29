# 🛡️ Track 3 - Day 27: Human-in-the-Loop LangGraph Workflow (Customer Churn Risk Assessment)

[![Python](https://img.shields.io/badge/Python-3.10%2B-blue.svg)](https://www.python.org/)
[![LangGraph](https://img.shields.io/badge/LangGraph-0.2%2B-orange.svg)](https://github.com/langchain-ai/langgraph)
[![Streamlit](https://img.shields.io/badge/Streamlit-1.35%2B-red.svg)](https://streamlit.io/)
[![Pydantic](https://img.shields.io/badge/Pydantic-2.0%2B-green.svg)](https://docs.pydantic.dev/)

Hệ thống đánh giá rủi ro khách hàng rời bỏ dịch vụ (**Customer Churn Risk**) được xây dựng trên nền tảng **LangGraph**, tích hợp cơ chế **Human-in-the-Loop (HITL)** với **Confidence Routing**, **Hard Policy Rules**, giao diện phê duyệt tương tác qua **Streamlit**, và hệ thống nhật ký kiểm toán bất biến (**Audit Trail Logging**).

---

## 📑 Mục lục
1. [Kiến trúc & Luồng Xử Lý (Workflow Architecture)](#-kiến-trúc--luồng-xử-lý-workflow-architecture)
2. [Cấu trúc Thư mục Dự án](#-cấu-trúc-thư-mục-dự-án)
3. [Quy Tắc Định Tuyến & Ngưỡng Rủi Ro](#-quy-tắc-định-tuyến--ngưỡng-rủi-ro)
4. [Hướng Dẫn Cài Đặt & Khởi Chạy](#-hướng-dẫn-cài-đặt--khởi-chạy)
5. [Cơ chế Human-in-the-Loop (Approve, Reject, Edit)](#-cơ-chế-human-in-the-loop-approve-reject-edit)
6. [Hệ Thống Audit Trail Log](#-hệ-thống-audit-trail-log)
7. [Kiểm Thử Tự Động (Automated Testing)](#-kiểm-thử-tự-động-automated-testing)
8. [Trả Lời Câu Hỏi Phản Tư (Reflection Questions)](#-trả-lời-câu-hỏi-phản-tư-reflection-questions)

---

## 🏗️ Kiến trúc & Luồng Xử Lý (Workflow Architecture)

Workflow đảm bảo rằng các quyết định tài chính có rủi ro cao hoặc những đề xuất mà Agent có độ tự tin thấp luôn được kiểm soát bởi con người trước khi thực thi.

```mermaid
flowchart TD
    Start([Customer Data Input]) --> Eval[evaluate_customer Node]
    Eval --> Routing{route_action Conditional Edge}
    
    Routing -- "Hard Policy: increase_credit_limit" --> HighRiskNode[execute_high_risk_action]
    Routing -- "Confidence < 0.85 (Escalation)" --> HighRiskNode
    Routing -- "Confidence >= 0.85 & Low-risk" --> LowRiskNode[execute_low_risk_action]
    
    LowRiskNode --> AutoLog[Audit Log: auto_executed] --> End([Finish Workflow])
    
    subgraph HITL_Interrupt [LangGraph Interrupt Before High-Risk Action]
        HighRiskNode -.-> |interrupt_before| PendingState[(Pending State in MemorySaver)]
        PendingState --> StreamlitUI[Streamlit Approval Interface]
        StreamlitUI --> |Approve / Reject / Edit| UpdateState[graph.update_state & graph.invoke None]
        UpdateState --> ResumeHighRisk[Resume execute_high_risk_action]
    end
    
    ResumeHighRisk --> AuditLogWrite[Append to audit_log.json] --> End
```

---

## 📁 Cấu trúc Thư mục Dự án

```text
day27-hitl/
├── app.py                     # Giao diện Streamlit: Action Review Card, Approve/Reject/Edit & Audit Explorer
├── graph.py                   # GraphState, evaluate_customer, route_action, MemorySaver & compilation
├── models.py                  # Pydantic schemas: AuditEntry, CustomerData
├── audit_log.json             # Nhật ký kiểm toán lưu vết toàn bộ quyết định
├── test_workflow.py           # Bộ test tự động kiểm thử 100% các nhánh HITL
├── requirements.txt           # Danh sách thư viện phụ thuộc
├── .gitignore                 # File cấu hình bỏ qua file nhạy cảm và cache
└── README.md                  # Tài liệu chi tiết và đáp án Reflection Questions
```

---

## ⚖️ Quy Tắc Định Tuyến & Ngưỡng Rủi Ro

Hệ thống áp dụng kết hợp giữa **Confidence Routing** và **Hard Policy Rules**:

| Quy tắc | Điều kiện | Nhánh điều hướng | Ý nghĩa nghiệp vụ |
| :--- | :--- | :--- | :--- |
| **Rule 1: Hard Policy Override** | `proposed_action == "increase_credit_limit"` | `execute_high_risk_action` *(Tạm dừng chờ duyệt)* | Hành động tài chính trọng yếu luôn cần phê duyệt của con người, **bất kể confidence score là bao nhiêu (kể cả 0.99)**. |
| **Rule 2: Auto-Execute** | `proposed_action == "send_email"` & `confidence_score >= 0.85` | `execute_low_risk_action` *(Tự động chạy)* | Hành động ít rủi ro và Agent có độ tự tin cao ($\ge 85\%$) được phép thực thi tự động. |
| **Rule 3: Escalate / Suggest** | `confidence_score < 0.85` | `execute_high_risk_action` *(Tạm dừng chờ duyệt)* | Bất kỳ hành động nào có độ tự tin thấp $(< 85\%)$ đều bị chặn để chuyển cho cán bộ đánh giá. |

---

## 🚀 Hướng Dẫn Cài Đặt & Khởi Chạy

### 1. Cài đặt môi trường & dependencies
Yêu cầu Python 3.10 trở lên:
```bash
pip install -r requirements.txt
```

### 2. Chạy bộ kiểm thử tự động
```bash
python test_workflow.py
```

### 3. Khởi chạy giao diện Streamlit
```bash
streamlit run app.py
```
Sau khi chạy lệnh trên, mở trình duyệt tại địa chỉ mặc định: `http://localhost:8501`.

---

## 👨‍💼 Cơ chế Human-in-the-Loop (Approve, Reject, Edit)

Khi Graph gặp node `execute_high_risk_action`, cờ `interrupt_before` sẽ tạm dừng luồng và giữ nguyên toàn bộ trạng thái trong checkpointer `MemorySaver`. Trên giao diện Streamlit, nhân viên vận hành (Operator) có 3 quyền quyết định:

1. **Approve (Phê duyệt)**:
   - Đồng ý với đề xuất ban đầu của Agent.
   - Gọi `graph.update_state(config, {"human_decision": "approve"})` sau đó resume bằng `graph.invoke(None, config)`.
   - Kết quả: Hành động được thực thi, ghi log `decision="approve"`.

2. **Reject (Từ chối)**:
   - Bác bỏ đề xuất của Agent (ví dụ khách hàng không đủ tiêu chuẩn cấp thêm tín dụng).
   - Gọi `graph.update_state(config, {"human_decision": "reject"})` sau đó resume bằng `graph.invoke(None, config)`.
   - Kết quả: Hành động bị hủy bỏ an toàn (`aborted`), ghi log `decision="reject"`.

3. **Edit (Chỉnh sửa & Phê duyệt)**:
   - Điều chỉnh tham số hoặc nội dung hành động (ví dụ: Agent đề xuất tăng 50 triệu $\rightarrow$ Người duyệt sửa thành tăng 20 triệu VNĐ).
   - Gọi `graph.update_state(config, {"human_decision": "edit", "edited_action": "<nội_dung_mới>"})` sau đó resume bằng `graph.invoke(None, config)`.
   - Kết quả: Thực thi nội dung đã chỉnh sửa, ghi log `decision="edit"`.

---

## 📜 Hệ Thống Audit Trail Log

Mọi quyết định (cả tự động lẫn do con người duyệt) đều được lưu trữ bất biến tại file [audit_log.json](file:///d:/Ai_Thuc_Chien/Lap/Track3-Day27-2A202601985-PhamTheDung/audit_log.json). Mỗi bản ghi tuân thủ schema Pydantic `AuditEntry`:

```json
[
  {
    "timestamp": "2026-08-29T11:37:34.537702",
    "agent_id": "churn-risk-agent",
    "action": "increase_credit_limit_20M",
    "confidence": 0.95,
    "reviewer_id": "manager_charlie",
    "decision": "edit",
    "details": {
      "customer_id": "CUST_EDIT_04",
      "original_action": "increase_credit_limit_50M",
      "edited_action": "increase_credit_limit_20M",
      "reasoning": "VIP customer asking for 50M limit.",
      "result": "[EDITED & APPROVED] Người duyệt manager_charlie đã chỉnh sửa thành: 'increase_credit_limit_20M'. Hành động chỉnh sửa đã được thực thi cho khách hàng CUST_EDIT_04."
    }
  }
]
```

---

## 🧪 Kiểm Thử Tự Động (Automated Testing)

File [test_workflow.py](file:///d:/Ai_Thuc_Chien/Lap/Track3-Day27-2A202601985-PhamTheDung/test_workflow.py) kiểm thử độc lập 4 kịch bản trọng yếu:
- **Test 1**: Kiểm tra Auto-Execute cho `send_email` với confidence $\ge 0.85$.
- **Test 2**: Kiểm tra Hard Policy Rule ngắt workflow trước khi tăng hạn mức (`increase_credit_limit`, confidence 0.99) và resume khi Approve.
- **Test 3**: Kiểm tra Escalation cho `send_email` khi confidence $< 0.85$ và resume khi Reject.
- **Test 4**: Kiểm tra luồng Human Edit action và xác minh dữ liệu ghi nhận trong `audit_log.json`.

---

## 💡 Trả Lời Câu Hỏi Phản Tư (Reflection Questions)

### Câu 1: Phân biệt `interrupt_before` vs `interrupt_after` cho kịch bản viết lại Retention Email
> **Câu hỏi:** Ở Bước 4, chúng ta đã dùng `interrupt_before=["execute_high_risk_action"]`. Nếu mục tiêu của bạn là để con người rewrite một customer retention email vừa được generate trước khi nó di chuyển đến một routing node, bạn sẽ dùng `interrupt_before` hay `interrupt_after`? Tại sao?

**Trả lời:**
- **Giải pháp lựa chọn:** Ta sẽ sử dụng **`interrupt_after=["generate_retention_email"]`** (hoặc `interrupt_before=["route_email_action"]` / `interrupt_before=["send_email_action"]`).
- **Lý do chuyên sâu:**
  1. **Thứ tự sinh dữ liệu trong State:** Để con người có thể *xem và viết lại (rewrite)* nội dung email, node sinh email (`generate_retention_email`) **bắt buộc phải chạy xong trước** để tạo ra bản nháp email (`draft_email`) và lưu vào `GraphState`.
  2. Nếu dùng `interrupt_before=["generate_retention_email"]`, Graph sẽ bị tạm dừng **trước khi** email được sinh ra. Khi đó State chưa hề có nội dung email nháp nào, con người không có dữ liệu để review hay chỉnh sửa.
  3. Do đó, việc cấu hình `interrupt_after=["generate_retention_email"]` cho phép node hoàn tất việc tạo nháp, sau đó Graph dừng lại, Streamlit hiển thị bản nháp cho người dùng sửa đổi thông qua `graph.update_state(config, {"draft_email": edited_email})` trước khi kích hoạt node routing/gửi email tiếp theo.

---

### Câu 2: Giải pháp UI/UX và Kiến trúc ngăn chặn "Alert Fatigue" khi có 500 actions bị kẹt dưới ngưỡng
> **Câu hỏi:** Giả sử Streamlit UI của bạn hiện đang ép human phải review 500 actions `send_email` mỗi ngày vì confidence của agent bị kẹt ở `0.82` (ngay dưới threshold `0.85`). Hãy nêu những thay đổi cụ thể về UI/UX hoặc architecture nào bạn có thể thực hiện để ngăn chặn Alert Fatigue (Hội chứng mệt mỏi vì cảnh báo)?

**Trả lời:**
Để giải quyết tình trạng kiệt sức cảnh báo (Alert Fatigue), cần phối hợp cả cải tiến **UI/UX** và **Kiến trúc Workflow**:

1. **Cải tiến về UI/UX:**
   - **Batch Review & Approval (Phê duyệt hàng loạt):** Phân cụm 500 email theo nhóm hành vi tương đồng (ví dụ: cùng độ tuổi gắn bó, cùng lý do churn) và hiển thị dạng danh sách bảng cho phép cán bộ tick chọn **"Batch Approve All"** thay vì bấm từng case đơn lẻ 500 lần.
   - **Triage & Priority Queue (Sắp xếp ưu tiên rủi ro):** Sắp xếp hàng đợi theo giá trị tài sản/TOI của khách hàng để ưu đãi cho khách hàng VIP được xem xét trước, các case phổ thông được duyệt nhanh.
   - **Visual Diff Highlighting:** Đối với các email nháp, làm nổi bật (highlight) chính xác những câu từ mà Agent chưa tự tin để người duyệt chỉ mất 2-3 giây đọc đúng đoạn cần sửa thay vì phải đọc toàn bộ bức thư.

2. **Cải tiến về Kiến trúc (Architecture):**
   - **Phân tầng Ngưỡng mềm (Tiered Confidence Bands & Async Spot-Check):**
     - *Zone 1 ($\ge 0.85$):* Auto-Execute trực tiếp.
     - *Zone 2 ($0.75 \le \text{Conf} < 0.85$):* **Auto-Execute kèm Delay Buffer (ví dụ: hoãn gửi 15 phút) hoặc Hậu kiểm ngẫu nhiên (Spot-check audit 10%)**. Nếu không có can thiệp hủy trong 15 phút, hệ thống tự động gửi đi mà không chặn luồng.
     - *Zone 3 ($< 0.75$):* Bắt buộc tiền kiểm (Block and Human Review).
   - **Active Learning & In-Context Calibration:** Thu thập các phản hồi Approve của con người đối với các case 0.82 để cập nhật vào Few-shot examples hoặc tinh chỉnh prompt/model của Agent, giúp Agent tự tin nâng điểm lên $\ge 0.85$ cho các trường hợp tương tự trong tương lai.

---

### Câu 3: Mối nguy hiểm của việc LLM tự đánh giá Confidence và phương pháp Calibration
> **Câu hỏi:** Bạn nhận thấy agent thường xuyên tự báo confidence là 0.95 khi đề xuất `increase_credit_limit`, nhưng nó lại thường xuyên sai về thu nhập thực tế của khách hàng. Tại sao việc chỉ phụ thuộc vào sự tự đánh giá confidence của LLM lại nguy hiểm? Và làm thế nào bạn có thể calibrate điểm số này trước bước routing?

**Trả lời:**

#### 1. Mối nguy hiểm khi chỉ dựa vào Self-Assessed Confidence của LLM:
- **Hiện tượng Ảo tưởng Tự tin (Overconfidence / Hallucination):** LLM được huấn luyện dựa trên cơ chế dự đoán token tiếp theo và kỹ thuật RLHF. Điều này thường khiến mô hình sinh ra giọng văn rất quả quyết, tự tin và đưa ra số điểm cao (như 0.95 hoặc 0.99) ngay cả khi dữ kiện cơ sở bị ảo giác hoặc tính toán sai lệch.
- **Thiếu tính xác suất thực tế (Not a True Bayesian Posterior):** Điểm số dạng chữ do LLM tự in ra không phản ánh đúng xác suất thống kê thực sự của bài toán mà chỉ là một chuỗi ký tự hợp lý về mặt ngôn ngữ.
- **Rủi ro tài chính & Tuân thủ pháp lý:** Trong ngành ngân hàng/tài chính, việc tin tưởng mù quáng vào điểm 0.95 của LLM để tự động cấp tín dụng sẽ dẫn đến rủi ro nợ xấu nghiêm trọng và vi phạm quy định quản trị rủi ro.

#### 2. Các phương pháp Calibrate (Hiệu chuẩn) điểm số trước bước Routing:
1. **Deterministic Ground-Truth Checks (Kiểm định dữ liệu tất định qua API/Tool Calling):**
   - Trước khi đưa điểm số vào routing, gọi các Tool/Function nội bộ để đối soát trực tiếp số liệu thu nhập (TOI) từ Database Core Banking.
   - Nếu dữ liệu thu nhập thực tế lệch so với nhận định của LLM, tự động áp dụng công thức phạt điểm: $\text{Confidence}_{\text{calibrated}} = \text{Confidence}_{\text{raw}} \times (1 - \text{Error Rate})$.
2. **Logprobs & Token Entropy Calibration (Đo độ hỗn loạn xác suất token):**
   - Sử dụng xác suất phân phối logarit (`logprobs`) của các token sinh ra quyết định thay vì chuỗi văn bản tự khai.
   - Tính toán Shannon Entropy trên các token quan trọng: Entropy càng cao nghĩa là mô hình càng phân vân $\rightarrow$ Giảm điểm confidence.
3. **Self-Consistency / Ensemble Sampling:**
   - Cho Agent sinh $K$ đường suy luận (ví dụ $K=5$) với nhiệt độ `temperature > 0`.
   - Tính tỷ lệ đồng thuận: Nếu cả 5 lần đều đề xuất tăng hạn mức thì độ tự tin cao; nếu 2/5 lần đề xuất phương án khác thì độ tự tin thực tế chỉ là $3/5 = 0.60$.
4. **Hậu kiểm Hiệu chuẩn Thống kê (Platt Scaling / Isotonic Regression):**
   - Thu thập tập dữ liệu kiểm thử gồm các cặp `(LLM raw confidence, Nhãn đúng/sai thực tế do chuyên gia thẩm định)`.
   - Huấn luyện một mô hình hồi quy logistic đơn giản (Platt Scaling) để map điểm 0.95 của LLM về đúng xác suất chính xác thực tế trong quá khứ (ví dụ 0.65).
5. **Hard Rule Guardrails (Hàng rào quy tắc cứng):**
   - Duy trì Hard Policy Rules như đã triển khai: Không cho phép bất kỳ cơ chế confidence nào được bypass các hành động tài chính nhạy cảm.
