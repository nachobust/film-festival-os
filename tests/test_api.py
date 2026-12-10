from fastapi.testclient import TestClient


def make_festival(client: TestClient) -> dict:
    venue = client.post("/venues/venues", json={"name": "Cinema Lumière"}).json()
    screen = client.post("/venues/screens", json={"venue_id": venue["id"], "name": "Sala 1",
                                                  "capacity": 150}).json()
    for day in (17, 18, 19):
        r = client.post("/venues/availability", json={
            "screen_id": screen["id"],
            "starts_at": f"2027-09-{day}T10:00:00",
            "ends_at": f"2027-09-{day}T23:59:00",
        })
        assert r.status_code == 201, r.text
    films = []
    for i in range(3):
        r = client.post("/catalogue/films", json={
            "title": f"Film {i}", "director": "Someone", "country": "Spain", "year": 2027,
            "runtime_min": 95, "status": "selected", "expected_demand": 120,
        })
        assert r.status_code == 201, r.text
        films.append(r.json())
    return {"venue": venue, "screen": screen, "films": films}


def test_health(client):
    assert client.get("/health").json()["status"] == "ok"


def test_film_crud(client):
    r = client.post("/catalogue/films", json={"title": "Salt", "director": "A", "country": "Chile",
                                              "year": 2027, "runtime_min": 101})
    assert r.status_code == 201
    film_id = r.json()["id"]
    assert client.get(f"/catalogue/films/{film_id}").json()["status"] == "submitted"
    r = client.patch(f"/catalogue/films/{film_id}", json={"status": "shortlisted"})
    assert r.json()["status"] == "shortlisted"
    assert client.delete(f"/catalogue/films/{film_id}").status_code == 204
    assert client.get(f"/catalogue/films/{film_id}").status_code == 404


def test_selection_summary_and_decision(client):
    film = client.post("/catalogue/films", json={"title": "X", "director": "B", "country": "Iran",
                                                 "year": 2026, "runtime_min": 80}).json()
    committee = client.post("/selection/committees", json={"name": "C",
                                                           "kind": "selection"}).json()
    for i, score in enumerate([7, 9]):
        member = client.post("/selection/members", json={"committee_id": committee["id"],
                                                         "name": f"M{i}"}).json()
        client.post("/selection/evaluations", json={"film_id": film["id"],
                                                    "member_id": member["id"],
                                                    "score": score, "recommendation": "yes"})
    summary = client.get(f"/selection/films/{film['id']}/summary").json()
    assert summary["mean_score"] == 8.0
    assert summary["recommendations"]["yes"] == 2
    r = client.post(f"/selection/films/{film['id']}/decision", json={"status": "selected"})
    assert r.json()["status"] == "selected"


def test_schedule_commit_ticketing_and_analytics(client):
    make_festival(client)
    r = client.post("/programming/schedule", json={"commit": True})
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["violations"] == []
    assert body["committed"] is True
    assert body["metrics"]["screenings_scheduled"] == 6  # 3 films x 2 screenings

    screenings = client.get("/programming/screenings").json()
    assert len(screenings) == 6

    sid = screenings[0]["id"]
    assert client.post(f"/ticketing/screenings/{sid}/purchase",
                       json={"quantity": 2}).status_code == 201
    avail = client.get(f"/ticketing/screenings/{sid}/availability").json()
    assert avail == {"screening_id": sid, "capacity": 150, "sold": 2, "remaining": 148}

    sim = client.post("/ticketing/simulate", json={"seed": 1}).json()
    assert sim["screenings"] == 6
    overview = client.get("/analytics/overview").json()
    assert overview["screenings"] == 6
    assert overview["tickets_sold"] == sim["tickets_sold"] + 2


def test_purchase_rejects_overselling(client):
    make_festival(client)
    client.post("/programming/schedule", json={"commit": True})
    sid = client.get("/programming/screenings").json()[0]["id"]
    for _ in range(7):
        client.post(f"/ticketing/screenings/{sid}/purchase", json={"quantity": 20})
    r = client.post(f"/ticketing/screenings/{sid}/purchase", json={"quantity": 20})
    assert r.status_code == 409


def test_meetings_reject_clashes(client):
    people = [client.post("/accreditation/accreditations", json={
        "full_name": f"P{i}", "email": f"p{i}@example.com", "category": "industry",
        "status": "approved"}).json() for i in range(3)]
    base = {"starts_at": "2027-09-18T10:00:00", "ends_at": "2027-09-18T10:30:00"}
    r = client.post("/accreditation/meetings", json={
        "requester_id": people[0]["id"], "invitee_id": people[1]["id"], **base})
    assert r.status_code == 201
    r = client.post("/accreditation/meetings", json={
        "requester_id": people[2]["id"], "invitee_id": people[1]["id"], **base})
    assert r.status_code == 409


def test_budget_summary(client):
    client.post("/finance/budget-lines", json={"category": "sponsors", "description": "S",
                                               "kind": "income", "planned_cents": 1000,
                                               "actual_cents": 800})
    client.post("/finance/budget-lines", json={"category": "venues", "description": "V",
                                               "kind": "expense", "planned_cents": 600,
                                               "actual_cents": 700})
    s = client.get("/finance/summary").json()
    assert s["planned"]["balance_cents"] == 400
    assert s["actual"]["balance_cents"] == 100
