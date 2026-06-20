from datetime import timedelta

from app.models import Registration
from app.utils.datetime import utc_now


def test_register_user_success(client) -> None:
    event_response = client.post(
        "/events",
        json={
            "name": "Launch Session",
            "total_seats": 2,
            "event_date": (utc_now() + timedelta(days=7)).isoformat(),
        },
    )

    response = client.post(
        "/registrations",
        json={"user_name": "Ahmad", "event_id": event_response.json()["id"]},
    )

    assert response.status_code == 201
    assert response.json()["message"] == "Registration successful"
    assert isinstance(response.json()["id"], int)


def test_register_user_rejects_duplicate_registration(client) -> None:
    event_response = client.post(
        "/events",
        json={
            "name": "API Clinic",
            "total_seats": 2,
            "event_date": (utc_now() + timedelta(days=7)).isoformat(),
        },
    )
    event_id = event_response.json()["id"]

    first_response = client.post("/registrations", json={"user_name": "Ahmad", "event_id": event_id})
    second_response = client.post("/registrations", json={"user_name": "Ahmad", "event_id": event_id})

    assert first_response.status_code == 201
    assert second_response.status_code == 409
    assert second_response.json() == {"detail": "User already registered for this event"}


def test_register_user_rejects_full_event(client) -> None:
    event_response = client.post(
        "/events",
        json={
            "name": "Small Group",
            "total_seats": 1,
            "event_date": (utc_now() + timedelta(days=7)).isoformat(),
        },
    )
    event_id = event_response.json()["id"]

    first_response = client.post("/registrations", json={"user_name": "Ali", "event_id": event_id})
    second_response = client.post("/registrations", json={"user_name": "Sara", "event_id": event_id})

    assert first_response.status_code == 201
    assert second_response.status_code == 409
    assert second_response.json() == {"detail": "Event is full"}


def test_register_user_rejects_unknown_event(client) -> None:
    response = client.post("/registrations", json={"user_name": "Ahmad", "event_id": 999})

    assert response.status_code == 404
    assert response.json() == {"detail": "Event not found"}


def test_cancel_registration_marks_it_cancelled_and_frees_seat(client, db_session) -> None:
    event_response = client.post(
        "/events",
        json={
            "name": "Cancellation Flow",
            "total_seats": 1,
            "event_date": (utc_now() + timedelta(days=3)).isoformat(),
        },
    )
    event_id = event_response.json()["id"]

    registration_response = client.post("/registrations", json={"user_name": "Ahmad", "event_id": event_id})
    registration_id = registration_response.json()["id"]

    registrations_page = client.get(f"/events/{event_id}/registrations")
    assert registrations_page.status_code == 200
    assert "Ahmad" in registrations_page.text

    cancel_response = client.post(f"/registrations/{registration_id}/cancel")
    assert cancel_response.status_code == 200
    assert cancel_response.json() == {"message": "Registration cancelled"}

    refreshed_registration = db_session.get(Registration, registration_id)
    assert refreshed_registration is not None
    assert refreshed_registration.status.value == "CANCELLED"

    events_response = client.get("/events")
    assert events_response.status_code == 200
    assert events_response.json()[0]["available_seats"] == 1
    assert events_response.json()[0]["total_registrations"] == 0

    refreshed_page = client.get(f"/events/{event_id}/registrations")
    assert refreshed_page.status_code == 200
    assert "Ahmad" not in refreshed_page.text


def test_cancel_registration_rejects_unknown_registration(client) -> None:
    response = client.post("/registrations/999/cancel")

    assert response.status_code == 404
    assert response.json() == {"detail": "Registration not found"}
