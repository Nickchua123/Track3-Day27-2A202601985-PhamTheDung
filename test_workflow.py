import json
import os
import sys

# Ensure UTF-8 output encoding on Windows console
if sys.platform == "win32":
    import io
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
    sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8')

from graph import create_churn_risk_graph, AUDIT_LOG_FILE


def reset_audit_log():
    with open(AUDIT_LOG_FILE, "w", encoding="utf-8") as f:
        json.dump([], f)


def read_audit_log():
    if os.path.exists(AUDIT_LOG_FILE):
        with open(AUDIT_LOG_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    return []


def test_auto_execute_rule():
    print("\n--- TEST 1: Auto-Execute Rule (send_email, confidence >= 0.85) ---")
    reset_audit_log()
    graph = create_churn_risk_graph()
    config = {"configurable": {"thread_id": "test_thread_auto_01"}}
    
    initial_input = {
        "customer_id": "CUST_AUTO_01",
        "customer_data": {
            "total_operating_income": 20_000_000,
            "churn_probability": 0.30,
            "tenure_months": 24
        }
    }
    
    events = list(graph.stream(initial_input, config))
    state = graph.get_state(config)
    
    assert state.next == (), f"Expected graph to complete, but state.next is {state.next}"
    assert state.values.get("proposed_action") == "send_email"
    assert state.values.get("confidence_score") >= 0.85
    
    logs = read_audit_log()
    assert len(logs) == 1, f"Expected 1 audit log entry, found {len(logs)}"
    assert logs[0]["decision"] == "auto_executed"
    assert logs[0]["reviewer_id"] == "system_auto"
    print("[PASS] TEST 1 PASSED: Auto-Execute completed and logged successfully.")


def test_hard_policy_rule():
    print("\n--- TEST 2: Hard Policy Override Rule (increase_credit_limit, confidence 0.99 -> Human Review) ---")
    reset_audit_log()
    graph = create_churn_risk_graph()
    config = {"configurable": {"thread_id": "test_thread_hard_policy_02"}}
    
    initial_input = {
        "customer_id": "CUST_HARD_02",
        "proposed_action": "increase_credit_limit",
        "confidence_score": 0.99,
        "reasoning": "High net worth customer with high churn risk. Increase credit limit."
    }
    
    # 1. First invocation -> Should interrupt BEFORE execute_high_risk_action
    events = list(graph.stream(initial_input, config))
    state = graph.get_state(config)
    
    assert "execute_high_risk_action" in state.next, (
        f"Expected graph to be paused before execute_high_risk_action, but state.next={state.next}"
    )
    assert state.values.get("proposed_action") == "increase_credit_limit"
    assert state.values.get("confidence_score") == 0.99
    
    # Ensure audit log is not created yet
    logs = read_audit_log()
    assert len(logs) == 0, "Audit log should NOT have an entry before human decision."
    print("  -> Graph correctly interrupted before high risk execution.")
    
    # 2. Human approves
    graph.update_state(config, {"human_decision": "approve", "reviewer_id": "operator_alice"})
    graph.invoke(None, config)
    
    final_state = graph.get_state(config)
    assert final_state.next == (), "Graph should have finished after approval."
    
    logs = read_audit_log()
    assert len(logs) == 1
    assert logs[0]["decision"] == "approve"
    assert logs[0]["reviewer_id"] == "operator_alice"
    assert logs[0]["action"] == "increase_credit_limit"
    print("[PASS] TEST 2 PASSED: Hard Policy Rule interrupted graph and resumed with approval.")


def test_escalation_rule():
    print("\n--- TEST 3: Escalation Rule (send_email, confidence < 0.85 -> Human Review) ---")
    reset_audit_log()
    graph = create_churn_risk_graph()
    config = {"configurable": {"thread_id": "test_thread_escalate_03"}}
    
    initial_input = {
        "customer_id": "CUST_ESCALATE_03",
        "proposed_action": "send_email",
        "confidence_score": 0.78,
        "reasoning": "Low tenure customer with uncertain preferences."
    }
    
    # 1. Run -> Must interrupt
    events = list(graph.stream(initial_input, config))
    state = graph.get_state(config)
    assert "execute_high_risk_action" in state.next, "Low confidence should trigger escalation."
    print("  -> Low confidence successfully escalated to human review.")
    
    # 2. Human rejects
    graph.update_state(config, {"human_decision": "reject", "reviewer_id": "operator_bob"})
    graph.invoke(None, config)
    
    final_state = graph.get_state(config)
    assert final_state.next == ()
    
    logs = read_audit_log()
    assert len(logs) == 1
    assert logs[0]["decision"] == "reject"
    assert "[REJECTED]" in logs[0]["details"]["result"]
    print("[PASS] TEST 3 PASSED: Escalation interrupted graph and resumed with rejection.")


def test_edit_flow():
    print("\n--- TEST 4: Human Edit Flow (Edit proposed action before resuming) ---")
    reset_audit_log()
    graph = create_churn_risk_graph()
    config = {"configurable": {"thread_id": "test_thread_edit_04"}}
    
    initial_input = {
        "customer_id": "CUST_EDIT_04",
        "proposed_action": "increase_credit_limit_50M",
        "confidence_score": 0.95,
        "reasoning": "VIP customer asking for 50M limit."
    }
    
    events = list(graph.stream(initial_input, config))
    state = graph.get_state(config)
    assert "execute_high_risk_action" in state.next
    
    # Reviewer edits action from 50M to 20M
    graph.update_state(
        config, 
        {
            "human_decision": "edit",
            "edited_action": "increase_credit_limit_20M",
            "reviewer_id": "manager_charlie"
        }
    )
    graph.invoke(None, config)
    
    final_state = graph.get_state(config)
    assert final_state.next == ()
    
    logs = read_audit_log()
    assert len(logs) == 1
    assert logs[0]["decision"] == "edit"
    assert logs[0]["action"] == "increase_credit_limit_20M"
    assert logs[0]["reviewer_id"] == "manager_charlie"
    print("[PASS] TEST 4 PASSED: Edit action recorded and executed accurately.")


if __name__ == "__main__":
    print("==================================================")
    print("RUNNING AUTOMATED HITL LANGGRAPH TEST SUITE")
    print("==================================================")
    test_auto_execute_rule()
    test_hard_policy_rule()
    test_escalation_rule()
    test_edit_flow()
    print("\n==================================================")
    print("ALL 4 TESTS PASSED WITH 100% SUCCESS!")
    print("==================================================")
