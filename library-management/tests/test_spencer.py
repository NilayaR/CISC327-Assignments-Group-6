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


# ------------------------------------------------------------
# Check out a book
# ------------------------------------------------------------

def test_checkout_creates_loan_with_member_and_14_day_due_date(client):
    book = make_book(client, copies=2)
    member = make_member(client)

    response = checkout(client, book["id"], member["id"])

    assert response.status_code == 201
    loan = response.get_json()
    assert loan["book_id"] == book["id"]
    assert loan["member_id"] == member["id"]
    assert loan["loan_date"] == date.today().isoformat()
    assert loan["due_date"] == (date.today() + LOAN_PERIOD).isoformat()
    assert loan["return_date"] is None
    assert client.get("/loans").get_json() == [loan]


def test_checkout_decrements_available_copies(client):
    book = make_book(client, copies=3)
    member = make_member(client)

    make_loan(client, book["id"], member["id"])
    make_loan(client, book["id"], member["id"])

    stored = client.get(f"/books/{book['id']}").get_json()
    assert stored["available_copies"] == 1
    assert stored["total_copies"] == 3


def test_checkout_nonexistent_book_returns_404_and_creates_no_loan(client):
    member = make_member(client)

    response = checkout(client, 999, member["id"])

    assert response.status_code == 404
    assert response.get_json()["error"] == "Book not found"
    assert client.get("/loans").get_json() == []


def test_checkout_rejected_when_no_copies_available(client):
    book = make_book(client, copies=1)
    alice = make_member(client, "Alice", "alice@example.com")
    bob = make_member(client, "Bob", "bob@example.com")
    make_loan(client, book["id"], alice["id"])

    response = checkout(client, book["id"], bob["id"])

    assert response.status_code == 400
    assert available_copies(client, book["id"]) == 0
    assert len(client.get("/loans").get_json()) == 1


def test_checkout_rejected_for_nonexistent_member(client):
    book = make_book(client)

    response = checkout(client, book["id"], 999)

    assert response.status_code == 404
    assert available_copies(client, book["id"]) == 1
    assert client.get("/loans").get_json() == []


def test_checkout_missing_member_id_returns_400(client):
    book = make_book(client)

    response = client.post("/loans", json={"book_id": book["id"]})

    assert response.status_code == 400
    assert available_copies(client, book["id"]) == 1


def test_ui_checkout_form_creates_loan_and_updates_book(client):
    book = make_book(client, copies=2)
    member = make_member(client)

    response = client.post("/ui/loans",
                           data={"book_id": str(book["id"]), "member_id": str(member["id"])})

    assert response.status_code == 302
    loans = client.get("/loans").get_json()
    assert len(loans) == 1
    assert loans[0]["member_id"] == member["id"]
    assert available_copies(client, book["id"]) == 1


# ------------------------------------------------------------
# Return a book
# ------------------------------------------------------------

def test_return_sets_return_date_and_restores_copy(client):
    book = make_book(client, copies=1)
    member = make_member(client)
    loan = make_loan(client, book["id"], member["id"])
    assert available_copies(client, book["id"]) == 0

    response = client.put(f"/loans/{loan['id']}/return")

    assert response.status_code == 200
    assert response.get_json()["return_date"] == date.today().isoformat()
    assert available_copies(client, book["id"]) == 1
    stored = client.get(f"/loans?book_id={book['id']}").get_json()[0]
    assert stored["return_date"] == date.today().isoformat()


def test_return_twice_is_rejected_and_does_not_add_extra_copy(client):
    book = make_book(client, copies=1)
    member = make_member(client)
    loan = make_loan(client, book["id"], member["id"])
    client.put(f"/loans/{loan['id']}/return")

    second = client.put(f"/loans/{loan['id']}/return")

    assert second.status_code == 400
    assert second.get_json()["error"] == "Loan already returned"
    assert available_copies(client, book["id"]) == 1


def test_return_nonexistent_loan_returns_404(client):
    response = client.put("/loans/999/return")

    assert response.status_code == 404
    assert response.get_json()["error"] == "Loan not found"


def test_book_can_be_checked_out_again_after_return(client):
    book = make_book(client, copies=1)
    alice = make_member(client, "Alice", "alice@example.com")
    bob = make_member(client, "Bob", "bob@example.com")
    first = make_loan(client, book["id"], alice["id"])
    client.put(f"/loans/{first['id']}/return")

    second = checkout(client, book["id"], bob["id"])

    assert second.status_code == 201
    assert second.get_json()["member_id"] == bob["id"]
    assert available_copies(client, book["id"]) == 0


def test_ui_return_button_marks_loan_returned(client):
    book = make_book(client, copies=1)
    member = make_member(client)
    loan = make_loan(client, book["id"], member["id"])

    response = client.post(f"/ui/loans/{loan['id']}/return")

    assert response.status_code == 302
    assert client.get("/loans").get_json()[0]["return_date"] == date.today().isoformat()
    assert available_copies(client, book["id"]) == 1


# ------------------------------------------------------------
# Search for loans
# ------------------------------------------------------------

def test_list_loans_without_filter_returns_all_loans(client):
    book1 = make_book(client, isbn="1")
    book2 = make_book(client, title="Emma", author="Jane Austen", isbn="2")
    member = make_member(client)
    make_loan(client, book1["id"], member["id"])
    make_loan(client, book2["id"], member["id"])

    loans = client.get("/loans").get_json()

    assert [l["book_id"] for l in loans] == [book1["id"], book2["id"]]


def test_filter_loans_by_book_id_returns_only_that_book(client):
    book1 = make_book(client, isbn="1")
    book2 = make_book(client, title="Emma", author="Jane Austen", isbn="2")
    member = make_member(client)
    make_loan(client, book1["id"], member["id"])
    make_loan(client, book2["id"], member["id"])

    loans = client.get(f"/loans?book_id={book2['id']}").get_json()

    assert len(loans) == 1
    assert loans[0]["book_id"] == book2["id"]


def test_filter_loans_by_member_id_returns_only_that_members_loans(client):
    book1 = make_book(client, isbn="1")
    book2 = make_book(client, title="Emma", author="Jane Austen", isbn="2")
    alice = make_member(client, "Alice", "alice@example.com")
    bob = make_member(client, "Bob", "bob@example.com")
    make_loan(client, book2["id"], alice["id"])
    make_loan(client, book1["id"], bob["id"])

    loans = client.get(f"/loans?member_id={alice['id']}").get_json()

    assert len(loans) == 1
    assert loans[0]["member_id"] == alice["id"]
    assert loans[0]["book_id"] == book2["id"]


def test_filter_loans_for_member_with_no_loans_returns_empty_list(client):
    book = make_book(client)
    alice = make_member(client, "Alice", "alice@example.com")
    make_member(client, "Bob", "bob@example.com")
    make_loan(client, book["id"], alice["id"])

    loans = client.get("/loans?member_id=999").get_json()

    assert loans == []


# ------------------------------------------------------------
# Renew a book
# ------------------------------------------------------------

def test_renew_extends_due_date_by_14_days(client):
    book = make_book(client)
    member = make_member(client)
    loan = make_loan(client, book["id"], member["id"])
    old_due = date.fromisoformat(loan["due_date"])

    response = client.put(f"/loans/{loan['id']}/renew")

    assert response.status_code == 200
    new_due = date.fromisoformat(response.get_json()["due_date"])
    assert new_due == old_due + LOAN_PERIOD
    stored = client.get("/loans").get_json()[0]
    assert stored["due_date"] == new_due.isoformat()
    assert stored["return_date"] is None


def test_renew_returned_loan_is_rejected(client):
    book = make_book(client)
    member = make_member(client)
    loan = make_loan(client, book["id"], member["id"])
    client.put(f"/loans/{loan['id']}/return")

    response = client.put(f"/loans/{loan['id']}/renew")

    assert response.status_code == 400
    assert response.get_json()["error"] == "Loan already returned"
    assert client.get("/loans").get_json()[0]["due_date"] == loan["due_date"]


def test_renew_nonexistent_loan_returns_404(client):
    response = client.put("/loans/999/renew")

    assert response.status_code == 404
    assert response.get_json()["error"] == "Loan not found"


def test_renew_rejected_when_another_member_has_reserved_the_book(client):
    book = make_book(client)
    alice = make_member(client, "Alice", "alice@example.com")
    bob = make_member(client, "Bob", "bob@example.com")
    loan = make_loan(client, book["id"], alice["id"])
    client.post("/reservations", json={"book_id": book["id"], "member_id": bob["id"]})

    response = client.put(f"/loans/{loan['id']}/renew")

    assert response.status_code == 400
    assert client.get("/loans").get_json()[0]["due_date"] == loan["due_date"]


# ------------------------------------------------------------
# Calculate a fine
# ------------------------------------------------------------

def test_fine_is_zero_for_loan_not_yet_due(client):
    book = make_book(client)
    member = make_member(client)
    loan = make_loan(client, book["id"], member["id"])

    response = client.get(f"/loans/{loan['id']}/fine")

    assert response.status_code == 200
    assert response.get_json() == {"loan_id": loan["id"], "fine_amount": 0.0}


def test_fine_is_zero_on_the_due_date(client):
    book = make_book(client)
    member = make_member(client)
    loan = make_loan(client, book["id"], member["id"])
    set_due_date(loan["id"], 0)

    assert client.get(f"/loans/{loan['id']}/fine").get_json()["fine_amount"] == 0.0


def test_fine_is_25_cents_per_day_overdue(client):
    book = make_book(client)
    member = make_member(client)
    loan = make_loan(client, book["id"], member["id"])

    set_due_date(loan["id"], -1)
    assert client.get(f"/loans/{loan['id']}/fine").get_json()["fine_amount"] == 0.25

    set_due_date(loan["id"], -10)
    assert client.get(f"/loans/{loan['id']}/fine").get_json()["fine_amount"] == 2.5


def test_fine_for_nonexistent_loan_returns_404(client):
    response = client.get("/loans/999/fine")

    assert response.status_code == 404
    assert response.get_json()["error"] == "Loan not found"


def test_fine_stops_growing_after_book_is_returned(client):
    book = make_book(client)
    member = make_member(client)
    loan = make_loan(client, book["id"], member["id"])
    client.put(f"/loans/{loan['id']}/return")
    store.loans[loan["id"]].due_date = date.today() - timedelta(days=10)
    store.loans[loan["id"]].return_date = date.today() - timedelta(days=5)

    fine = client.get(f"/loans/{loan['id']}/fine").get_json()["fine_amount"]

    assert fine == 1.25


def test_renewing_overdue_loan_does_not_erase_fine(client):
    book = make_book(client)
    member = make_member(client)
    loan = make_loan(client, book["id"], member["id"])
    set_due_date(loan["id"], -10)
    fine_before = client.get(f"/loans/{loan['id']}/fine").get_json()["fine_amount"]
    assert fine_before == 2.5

    client.put(f"/loans/{loan['id']}/renew")
    fine_after = client.get(f"/loans/{loan['id']}/fine").get_json()["fine_amount"]

    assert fine_after >= fine_before


# ------------------------------------------------------------
# List reservations
# ------------------------------------------------------------

def test_list_reservations_is_empty_initially(client):
    response = client.get("/reservations")

    assert response.status_code == 200
    assert response.get_json() == []


def test_list_reservations_filters_by_book_and_member(client):
    book1 = make_book(client, isbn="1")
    book2 = make_book(client, title="Emma", author="Jane Austen", isbn="2")
    alice = make_member(client, "Alice", "alice@example.com")
    bob = make_member(client, "Bob", "bob@example.com")
    client.post("/reservations", json={"book_id": book1["id"], "member_id": alice["id"]})
    client.post("/reservations", json={"book_id": book1["id"], "member_id": bob["id"]})
    client.post("/reservations", json={"book_id": book2["id"], "member_id": bob["id"]})

    all_res = client.get("/reservations").get_json()
    by_book = client.get(f"/reservations?book_id={book1['id']}").get_json()
    by_member = client.get(f"/reservations?member_id={bob['id']}").get_json()
    both = client.get(f"/reservations?book_id={book1['id']}&member_id={bob['id']}").get_json()

    assert len(all_res) == 3
    assert {r["member_id"] for r in by_book} == {alice["id"], bob["id"]}
    assert {r["book_id"] for r in by_member} == {book1["id"], book2["id"]}
    assert len(both) == 1
    assert both[0]["book_id"] == book1["id"] and both[0]["member_id"] == bob["id"]


def test_list_reservations_filter_with_no_match_returns_empty(client):
    book = make_book(client)
    member = make_member(client)
    client.post("/reservations", json={"book_id": book["id"], "member_id": member["id"]})

    assert client.get("/reservations?book_id=999").get_json() == []


# ------------------------------------------------------------
# Reserve a book
# ------------------------------------------------------------

def test_reserve_book_creates_unfulfilled_reservation(client):
    book = make_book(client)
    member = make_member(client)

    response = client.post("/reservations",
                           json={"book_id": book["id"], "member_id": member["id"]})

    assert response.status_code == 201
    reservation = response.get_json()
    assert reservation["book_id"] == book["id"]
    assert reservation["member_id"] == member["id"]
    assert reservation["reservation_date"] == date.today().isoformat()
    assert reservation["fulfilled"] is False
    assert client.get("/reservations").get_json() == [reservation]


def test_reserve_nonexistent_book_returns_404_and_creates_nothing(client):
    member = make_member(client)

    response = client.post("/reservations", json={"book_id": 999, "member_id": member["id"]})

    assert response.status_code == 404
    assert response.get_json()["error"] == "Book not found"
    assert client.get("/reservations").get_json() == []


def test_reserve_for_nonexistent_member_returns_404_and_creates_nothing(client):
    book = make_book(client)

    response = client.post("/reservations", json={"book_id": book["id"], "member_id": 999})

    assert response.status_code == 404
    assert response.get_json()["error"] == "Member not found"
    assert client.get("/reservations").get_json() == []


def test_reserved_book_cannot_be_checked_out_by_another_member(client):
    book = make_book(client, copies=1)
    alice = make_member(client, "Alice", "alice@example.com")
    bob = make_member(client, "Bob", "bob@example.com")
    carol = make_member(client, "Carol", "carol@example.com")
    loan = make_loan(client, book["id"], alice["id"])
    client.post("/reservations", json={"book_id": book["id"], "member_id": bob["id"]})
    client.put(f"/loans/{loan['id']}/return")

    response = checkout(client, book["id"], carol["id"])

    assert response.status_code == 400
    assert available_copies(client, book["id"]) == 1


# ------------------------------------------------------------
# Reservation Queue
# ------------------------------------------------------------

def reserve(client, book_id, member_id):
    return client.post("/reservations", json={"book_id": book_id, "member_id": member_id})


def test_first_in_queue_can_check_out_and_reservation_is_fulfilled(client):
    book = make_book(client, copies=1)
    alice = make_member(client, "Alice", "alice@example.com")
    bob = make_member(client, "Bob", "bob@example.com")
    loan = make_loan(client, book["id"], alice["id"])
    reservation = reserve(client, book["id"], bob["id"]).get_json()
    client.put(f"/loans/{loan['id']}/return")

    response = checkout(client, book["id"], bob["id"])

    assert response.status_code == 201
    assert response.get_json()["member_id"] == bob["id"]
    assert available_copies(client, book["id"]) == 0
    stored = client.get(f"/reservations?member_id={bob['id']}").get_json()
    assert stored[0]["id"] == reservation["id"]
    assert stored[0]["fulfilled"] is True


def test_queue_member_cannot_check_out_before_book_is_returned(client):
    book = make_book(client, copies=1)
    alice = make_member(client, "Alice", "alice@example.com")
    bob = make_member(client, "Bob", "bob@example.com")
    make_loan(client, book["id"], alice["id"])
    reserve(client, book["id"], bob["id"])

    response = checkout(client, book["id"], bob["id"])

    assert response.status_code == 400
    assert response.get_json()["error"] == "No copy is available for this reservation yet"
    assert available_copies(client, book["id"]) == 0
    assert len(client.get("/loans").get_json()) == 1


def test_queue_is_served_in_reservation_order(client):
    book = make_book(client, copies=1)
    alice = make_member(client, "Alice", "alice@example.com")
    bob = make_member(client, "Bob", "bob@example.com")
    carol = make_member(client, "Carol", "carol@example.com")
    first_loan = make_loan(client, book["id"], alice["id"])
    reserve(client, book["id"], bob["id"])
    reserve(client, book["id"], carol["id"])
    client.put(f"/loans/{first_loan['id']}/return")

    carol_too_early = checkout(client, book["id"], carol["id"])
    bob_loan = checkout(client, book["id"], bob["id"])
    client.put(f"/loans/{bob_loan.get_json()['id']}/return")
    carol_turn = checkout(client, book["id"], carol["id"])

    assert carol_too_early.status_code == 400
    assert bob_loan.status_code == 201
    assert carol_turn.status_code == 201
    assert all(r["fulfilled"] for r in client.get("/reservations").get_json())


def test_member_not_in_queue_can_take_a_spare_copy(client):
    book = make_book(client, copies=3)
    alice = make_member(client, "Alice", "alice@example.com")
    bob = make_member(client, "Bob", "bob@example.com")
    carol = make_member(client, "Carol", "carol@example.com")
    make_loan(client, book["id"], alice["id"])
    reserve(client, book["id"], bob["id"])

    response = checkout(client, book["id"], carol["id"])

    assert response.status_code == 201
    assert available_copies(client, book["id"]) == 1
    assert client.get("/reservations").get_json()[0]["fulfilled"] is False


def test_duplicate_reservation_by_same_member_is_rejected(client):
    book = make_book(client)
    member = make_member(client)
    reserve(client, book["id"], member["id"])

    response = reserve(client, book["id"], member["id"])

    assert response.status_code == 400
    assert response.get_json()["error"] == "Member already has an open reservation for this book"
    assert len(client.get("/reservations").get_json()) == 1


def test_renew_allowed_again_after_waiting_member_cancels(client):
    book = make_book(client, copies=1)
    alice = make_member(client, "Alice", "alice@example.com")
    bob = make_member(client, "Bob", "bob@example.com")
    loan = make_loan(client, book["id"], alice["id"])
    reservation = reserve(client, book["id"], bob["id"]).get_json()

    blocked = client.put(f"/loans/{loan['id']}/renew")
    cancel = client.delete(f"/reservations/{reservation['id']}")
    renewed = client.put(f"/loans/{loan['id']}/renew")

    assert blocked.status_code == 400
    assert blocked.get_json()["error"] == "Cannot renew: another member is waiting for this book"
    assert cancel.status_code == 204
    assert renewed.status_code == 200
    assert renewed.get_json()["due_date"] == (date.today() + 2 * LOAN_PERIOD).isoformat()


def test_cancel_reservation_lets_next_member_check_out(client):
    book = make_book(client, copies=1)
    alice = make_member(client, "Alice", "alice@example.com")
    bob = make_member(client, "Bob", "bob@example.com")
    carol = make_member(client, "Carol", "carol@example.com")
    loan = make_loan(client, book["id"], alice["id"])
    bob_res = reserve(client, book["id"], bob["id"]).get_json()
    reserve(client, book["id"], carol["id"])

    client.delete(f"/reservations/{bob_res['id']}")
    client.put(f"/loans/{loan['id']}/return")
    response = checkout(client, book["id"], carol["id"])

    assert response.status_code == 201
    assert [r["member_id"] for r in client.get("/reservations").get_json()] == [carol["id"]]


def test_cancel_nonexistent_reservation_returns_404(client):
    response = client.delete("/reservations/999")

    assert response.status_code == 404
    assert response.get_json()["error"] == "Reservation not found"


def test_cancel_fulfilled_reservation_is_rejected(client):
    book = make_book(client, copies=1)
    member = make_member(client)
    reservation = reserve(client, book["id"], member["id"]).get_json()
    make_loan(client, book["id"], member["id"])

    response = client.delete(f"/reservations/{reservation['id']}")

    assert response.status_code == 400
    assert response.get_json()["error"] == "Reservation already fulfilled"
    assert len(client.get("/reservations").get_json()) == 1
