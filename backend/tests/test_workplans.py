def test_workplan_report_and_supervisor_score_feed_performance_index(client, auth_headers):
    employee_response = client.post(
        "/api/employees",
        headers=auth_headers,
        json={
            "name": "Morgan Lee",
            "email": "morgan.lee@example.com",
            "department": "Operations",
            "job_title": "Operations Analyst",
        },
    )
    employee_id = employee_response.json()["id"]
    workplan_response = client.post(
        "/api/workplans",
        headers=auth_headers,
        json={
            "employee_id": employee_id,
            "title": "Quarterly service improvements",
            "period": "2026 Q4",
            "tasks": ["Review process", "Publish dashboard", "Train team", "Measure results"],
        },
    )
    assert workplan_response.status_code == 201
    workplan_id = workplan_response.json()["id"]

    report_response = client.post(
        "/api/reports",
        headers=auth_headers,
        json={
            "workplan_id": workplan_id,
            "summary": "Completed the review and published the dashboard.",
            "completed_tasks": ["Review process", "Publish dashboard"],
        },
    )
    assert report_response.status_code == 201
    assert report_response.json()["self_reported_percentage"] == 50.0
    assert client.post(
        "/api/reports",
        headers=auth_headers,
        json={
            "workplan_id": workplan_id,
            "summary": "A duplicate report should be rejected.",
            "completed_tasks": [],
        },
    ).status_code == 409

    evaluation_response = client.post(
        "/api/evaluations",
        headers=auth_headers,
        json={
            "employee_id": employee_id,
            "evaluation_date": "2026-12-01",
            "dimensions": [
                {"dimension_name": "Outcomes and Impact", "score": 3},
                {"dimension_name": "Communication and responsiveness", "score": 4},
            ],
        },
    )
    assert evaluation_response.status_code == 201

    overview = client.get("/api/performance/overview", headers=auth_headers).json()
    employee_performance = next(item for item in overview if item["employee_id"] == employee_id)
    assert employee_performance["self_reported_percentage"] == 50.0
    assert employee_performance["supervisor_score"] == 70.0
    assert employee_performance["performance_index"] == 60.0


def test_structured_workplan_tasks_and_unknown_report_task(client, auth_headers):
    employee = client.post(
        "/api/employees",
        headers=auth_headers,
        json={
            "name": "Structured Employee",
            "email": "structured@example.com",
            "department": "Operations",
            "job_title": "Coordinator",
        },
    ).json()
    workplan = client.post(
        "/api/workplans",
        headers=auth_headers,
        json={
            "employee_id": employee["id"],
            "title": "Structured plan",
            "period": "2026 Q4",
            "tasks": [
                {"title": "One", "owner_role": "employee", "status": "Not Started", "kpi": "K1"},
                {"title": "Two", "owner_role": "supervisor", "status": "In Progress", "kpi": "K2"},
                {"title": "Three", "owner_role": "hr", "status": "Complete", "kpi": "K3"},
            ],
        },
    )
    assert workplan.status_code == 201
    assert len(workplan.json()["tasks"]) == 3
    report = client.post(
        "/api/reports",
        headers=auth_headers,
        json={"workplan_id": workplan.json()["id"], "summary": "Two tasks completed", "completed_tasks": ["One", "Two"]},
    )
    assert report.status_code == 201
    assert report.json()["self_reported_percentage"] == 66.7
    unknown = client.post(
        "/api/reports",
        headers=auth_headers,
        json={"workplan_id": workplan.json()["id"], "summary": "Unknown task attempt", "completed_tasks": ["Unknown"]},
    )
    assert unknown.status_code == 422
