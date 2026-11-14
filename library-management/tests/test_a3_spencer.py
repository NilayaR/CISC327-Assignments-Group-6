"""Assignment 3 tests for Spencer (Member A).

Notification tests (success path) for the return reminder:
  - Send return reminders   (POST /loans/reminders)   stub + mock

Coverage-directed tests for the HTML UI routes in app/routes/views.py:
  - Books page              (GET/POST /ui/books)
  - Delete book page        (POST /ui/books/<id>/delete)
  - Members page            (GET/POST /ui/members)
  - Delete member page      (POST /ui/members/<id>/delete)
"""

from datetime import date, timedelta
from unittest.mock import call, patch

from app import store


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


def make_loan(client, book_id, member_id):
    response = client.post("/loans", json={"book_id": book_id, "member_id": member_id})
    assert response.status_code == 201
    return response.get_json()


def set_due_date(loan_id, days_from_today):
    store.loans[loan_id].due_date = date.today() + timedelta(days=days_from_today)


def make_loan_due_tomorrow(client, title="Dune", name="Alice", email="alice@example.com"):
    book = make_book(client, title=title)
    member = make_member(client, name=name, email=email)
    loan = make_loan(client, book["id"], member["id"])
    set_due_date(loan["id"], 1)
    return loan


def get_loan(client, loan_id):
    loans = client.get("/loans").get_json()
    return next(l for l in loans if l["id"] == loan_id)


# ------------------------------------------------------------
# Return reminder notification (success path)
# ------------------------------------------------------------

def test_reminder_sent_marks_loan_reminded(client, monkeypatch):
    # Stub: the notification service always succeeds.
    monkeypatch.setattr("app.routes.loans.send_notification",
                        lambda recipient, subject, message: True)
    loan = make_loan_due_tomorrow(client)

    response = client.post("/loans/reminders")

    assert response.status_code == 200
    assert response.get_json() == [{"loan_id": loan["id"], "notified": True}]
    assert get_loan(client, loan["id"])["reminder_sent"] is True


def test_reminder_called_with_member_email_subject_and_message(client):
    loan = make_loan_due_tomorrow(client)
    due = (date.today() + timedelta(days=1)).isoformat()

    with patch("app.routes.loans.send_notification", return_value=True) as mock_send:
        response = client.post("/loans/reminders")

    assert response.status_code == 200
    assert response.get_json() == [{"loan_id": loan["id"], "notified": True}]
    assert get_loan(client, loan["id"])["reminder_sent"] is True
    mock_send.assert_called_once_with(
        "alice@example.com",
        "Return reminder",
        f"Hi Alice, 'Dune' is due tomorrow ({due}).",
    )


def test_reminder_sent_to_each_member_with_a_loan_due_tomorrow(client):
    # Mock: two loans due tomorrow means one reminder to each member.
    alice_loan = make_loan_due_tomorrow(client, "Dune", "Alice", "alice@example.com")
    bob_loan = make_loan_due_tomorrow(client, "Emma", "Bob", "bob@example.com")
    due = (date.today() + timedelta(days=1)).isoformat()

    with patch("app.routes.loans.send_notification", return_value=True) as mock_send:
        response = client.post("/loans/reminders")

    assert response.status_code == 200
    assert response.get_json() == [
        {"loan_id": alice_loan["id"], "notified": True},
        {"loan_id": bob_loan["id"], "notified": True},
    ]
    assert get_loan(client, alice_loan["id"])["reminder_sent"] is True
    assert get_loan(client, bob_loan["id"])["reminder_sent"] is True
    assert mock_send.call_count == 2
    mock_send.assert_has_calls([
        call("alice@example.com", "Return reminder",
             f"Hi Alice, 'Dune' is due tomorrow ({due})."),
        call("bob@example.com", "Return reminder",
             f"Hi Bob, 'Emma' is due tomorrow ({due})."),
    ])


# ------------------------------------------------------------
# Books page
# ------------------------------------------------------------

def test_books_page_lists_existing_books(client):
    make_book(client, title="Dune", author="Frank Herbert")
    make_book(client, title="Emma", author="Jane Austen", isbn="222")

    response = client.get("/ui/books")

    assert response.status_code == 200
    html = response.get_data(as_text=True)
    assert "Dune" in html
    assert "Frank Herbert" in html
    assert "Emma" in html
    assert "Jane Austen" in html


def test_books_page_renders_with_no_books(client):
    response = client.get("/ui/books")

    assert response.status_code == 200
    html = response.get_data(as_text=True)
    assert "<h1>Books</h1>" in html
    assert "Add a Book" in html
    assert client.get("/books").get_json() == []


def test_books_page_form_adds_book_and_redirects(client):
    response = client.post("/ui/books", data={
        "title": "Dune", "author": "Frank Herbert", "isbn": "111", "total_copies": "3",
    })

    assert response.status_code == 302
    assert response.headers["Location"].endswith("/ui/books")
    books = client.get("/books").get_json()
    assert len(books) == 1
    assert books[0]["title"] == "Dune"
    assert books[0]["author"] == "Frank Herbert"
    assert books[0]["isbn"] == "111"
    assert books[0]["total_copies"] == 3
    assert books[0]["available_copies"] == 3


def test_books_page_form_with_one_copy_is_shown_on_page(client):
    client.post("/ui/books", data={
        "title": "Emma", "author": "Jane Austen", "isbn": "222", "total_copies": "1",
    })

    response = client.get("/ui/books")

    assert "Emma" in response.get_data(as_text=True)
    book = client.get("/books").get_json()[0]
    assert book["total_copies"] == 1
    assert book["available_copies"] == 1


# ------------------------------------------------------------
# Delete book page
# ------------------------------------------------------------

def test_delete_book_page_removes_book_and_redirects(client):
    dune = make_book(client, title="Dune")
    emma = make_book(client, title="Emma", isbn="222")

    response = client.post(f"/ui/books/{dune['id']}/delete")

    assert response.status_code == 302
    assert response.headers["Location"].endswith("/ui/books")
    assert client.get(f"/books/{dune['id']}").status_code == 404
    remaining = client.get("/books").get_json()
    assert [b["id"] for b in remaining] == [emma["id"]]


def test_delete_book_page_nonexistent_book_redirects_and_changes_nothing(client):
    book = make_book(client)

    response = client.post("/ui/books/999/delete")

    assert response.status_code == 302
    assert response.headers["Location"].endswith("/ui/books")
    remaining = client.get("/books").get_json()
    assert [b["id"] for b in remaining] == [book["id"]]


# ------------------------------------------------------------
# Members page
# ------------------------------------------------------------

def test_members_page_lists_existing_members(client):
    make_member(client, "Alice", "alice@example.com")
    make_member(client, "Bob", "bob@example.com")

    response = client.get("/ui/members")

    assert response.status_code == 200
    html = response.get_data(as_text=True)
    assert "Alice" in html
    assert "alice@example.com" in html
    assert "Bob" in html
    assert "bob@example.com" in html


def test_members_page_renders_with_no_members(client):
    response = client.get("/ui/members")

    assert response.status_code == 200
    html = response.get_data(as_text=True)
    assert "<h1>Members</h1>" in html
    assert "Add a Member" in html
    assert client.get("/members").get_json() == []


def test_members_page_form_adds_member_and_redirects(client):
    response = client.post("/ui/members",
                           data={"name": "Alice", "email": "alice@example.com"})

    assert response.status_code == 302
    assert response.headers["Location"].endswith("/ui/members")
    members = client.get("/members").get_json()
    assert len(members) == 1
    assert members[0]["name"] == "Alice"
    assert members[0]["email"] == "alice@example.com"
    assert members[0]["membership_date"] == date.today().isoformat()


# ------------------------------------------------------------
# Delete member page
# ------------------------------------------------------------

def test_delete_member_page_removes_member_and_redirects(client):
    alice = make_member(client, "Alice", "alice@example.com")
    bob = make_member(client, "Bob", "bob@example.com")

    response = client.post(f"/ui/members/{alice['id']}/delete")

    assert response.status_code == 302
    assert response.headers["Location"].endswith("/ui/members")
    assert client.get(f"/members/{alice['id']}").status_code == 404
    remaining = client.get("/members").get_json()
    assert [m["id"] for m in remaining] == [bob["id"]]


def test_delete_member_page_nonexistent_member_redirects_and_changes_nothing(client):
    member = make_member(client)

    response = client.post("/ui/members/999/delete")

    assert response.status_code == 302
    assert response.headers["Location"].endswith("/ui/members")
    remaining = client.get("/members").get_json()
    assert [m["id"] for m in remaining] == [member["id"]]
