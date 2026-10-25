"""Tests for Spencer's assigned features (Table B).

Features covered:
  - Update member info      (PUT  /members/<id>)              R2
  - Delete a member         (DELETE /members/<id>)            R2
  - Check out a book        (POST /loans, POST /ui/loans)     R8, R9
  - Return a book           (PUT  /loans/<id>/return, UI)     R8, R9
  - Search for loans        (GET  /loans?member_id=&book_id=) R11
  - Renew a book            (PUT  /loans/<id>/renew)          R13
  - Calculate a fine        (GET  /loans/<id>/fine)           R15
  - List reservations       (GET  /reservations)              R11
  - Reserve a book          (POST /reservations)              R11, R13
"""

from datetime import date, timedelta

from app import store

LOAN_PERIOD = timedelta(days=14)


# ------------------------------------------------------------
# Helpers
# ------------------------------------------------------------

def make_book(client, title="Dune", author="Frank Herbert", isbn="111", copies=1):
    response = client.post("/books", json={
        "title": title, "author": author, "isbn": isbn, "total_copies": copies,
    })
    assert response.status_code == 201
    return response.get_json()


def make_member(client, name="Alice", email="alice@example.com"):
    response = client.post("/members", json={"name": name, "email": email})
    assert response.status_code == 201
    return response.get_json()


def checkout(client, book_id, member_id):
    return client.post("/loans", json={"book_id": book_id, "member_id": member_id})


def make_loan(client, book_id, member_id):
    response = checkout(client, book_id, member_id)
    assert response.status_code == 201
    return response.get_json()


def set_due_date(loan_id, days_from_today):
    store.loans[loan_id].due_date = date.today() + timedelta(days=days_from_today)


def available_copies(client, book_id):
    return client.get(f"/books/{book_id}").get_json()["available_copies"]


# ------------------------------------------------------------
# Update member info
# ------------------------------------------------------------

def test_update_member_changes_name_and_email_and_persists(client):
    member = make_member(client)

    response = client.put(f"/members/{member['id']}",
                          json={"name": "Alice Smith", "email": "asmith@example.com"})

    assert response.status_code == 200
    assert response.get_json()["name"] == "Alice Smith"
    stored = client.get(f"/members/{member['id']}").get_json()
    assert stored["name"] == "Alice Smith"
    assert stored["email"] == "asmith@example.com"


def test_update_member_partial_update_keeps_other_fields(client):
    member = make_member(client)

    client.put(f"/members/{member['id']}", json={"email": "new@example.com"})

    stored = client.get(f"/members/{member['id']}").get_json()
    assert stored["email"] == "new@example.com"
    assert stored["name"] == "Alice"
    assert stored["membership_date"] == member["membership_date"]
    assert stored["id"] == member["id"]


def test_update_member_only_changes_that_member(client):
    alice = make_member(client, "Alice", "alice@example.com")
    bob = make_member(client, "Bob", "bob@example.com")

    client.put(f"/members/{alice['id']}", json={"name": "Alicia"})

    assert client.get(f"/members/{bob['id']}").get_json()["name"] == "Bob"


def test_update_nonexistent_member_returns_404(client):
    response = client.put("/members/999", json={"name": "Ghost"})

    assert response.status_code == 404
    assert response.get_json()["error"] == "Member not found"
    assert client.get("/members").get_json() == []


# ------------------------------------------------------------
# Delete a member
# ------------------------------------------------------------

def test_delete_member_removes_it_from_get_and_list(client):
    alice = make_member(client, "Alice", "alice@example.com")
    bob = make_member(client, "Bob", "bob@example.com")

    response = client.delete(f"/members/{alice['id']}")

    assert response.status_code == 204
    assert client.get(f"/members/{alice['id']}").status_code == 404
    remaining = client.get("/members").get_json()
    assert [m["id"] for m in remaining] == [bob["id"]]


def test_delete_member_twice_returns_404_second_time(client):
    member = make_member(client)

    assert client.delete(f"/members/{member['id']}").status_code == 204
    second = client.delete(f"/members/{member['id']}")

    assert second.status_code == 404
    assert second.get_json()["error"] == "Member not found"


def test_delete_nonexistent_member_returns_404_and_changes_nothing(client):
    make_member(client)

    response = client.delete("/members/999")

    assert response.status_code == 404
    assert len(client.get("/members").get_json()) == 1


