from datetime import timedelta

from app.utils.datetime import utc_now


def test_create_event_success(client) -> None:
    response = client.post(
        "/events",
        json={
            "name": "Python Workshop",
            "total_seats": 50,
            "event_date": (utc_now() + timedelta(days=10)).isoformat(),
        },
    )

    assert response.status_code == 201
    assert response.json()["message"] == "Event created successfully"
    assert isinstance(response.json()["id"], int)


def test_create_event_rejects_duplicate_name(client) -> None:
    payload = {
        "name": "Python Workshop",
        "total_seats": 50,
        "event_date": (utc_now() + timedelta(days=10)).isoformat(),
    }

    first_response = client.post("/events", json=payload)
    second_response = client.post("/events", json=payload)

    assert first_response.status_code == 201
    assert second_response.status_code == 409
    assert second_response.json() == {"detail": "Event name already exists"}


def test_create_event_rejects_past_date(client) -> None:
    response = client.post(
        "/events",
        json={
            "name": "Legacy Meetup",
            "total_seats": 20,
            "event_date": (utc_now() - timedelta(days=1)).isoformat(),
        },
    )

    assert response.status_code == 422
    assert "future datetime" in response.text


def test_list_events_returns_available_seats_and_active_registration_count(client) -> None:
    first_event = client.post(
        "/events",
        json={
            "name": "Python Workshop",
            "total_seats": 3,
            "event_date": (utc_now() + timedelta(days=2)).isoformat(),
        },
    ).json()
    second_event = client.post(
        "/events",
        json={
            "name": "Data Meetup",
            "total_seats": 2,
            "event_date": (utc_now() + timedelta(days=5)).isoformat(),
        },
    ).json()

    client.post("/registrations", json={"user_name": "Ali", "event_id": first_event["id"]})
    client.post("/registrations", json={"user_name": "Sara", "event_id": first_event["id"]})
    registration = client.post("/registrations", json={"user_name": "Umair", "event_id": second_event["id"]})
    client.post(f"/registrations/{registration.json().get('id', 999999)}/cancel")

    response = client.get("/events?sort=date")

    assert response.status_code == 200
    payload = response.json()
    assert payload[0]["name"] == "Python Workshop"
    assert payload[0]["available_seats"] == 1
    assert payload[0]["total_registrations"] == 2
    assert payload[1]["name"] == "Data Meetup"
    assert payload[1]["available_seats"] == 2
    assert payload[1]["total_registrations"] == 0


def test_list_events_upcoming_filters_out_past_events(client) -> None:
    client.post(
        "/events",
        json={
            "name": "Future Event",
            "total_seats": 5,
            "event_date": (utc_now() + timedelta(days=4)).isoformat(),
        },
    )

    response = client.get("/events?upcoming=true&sort=date")

    assert response.status_code == 200
    assert len(response.json()) == 1
    assert response.json()[0]["name"] == "Future Event"


def test_list_events_rejects_unsupported_sort_value(client) -> None:
    response = client.get("/events?sort=name")

    assert response.status_code == 400
    assert response.json() == {"detail": "Unsupported sort value"}
