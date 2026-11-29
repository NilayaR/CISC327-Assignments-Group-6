"""Assignment 4 end-to-end tests for Spencer (Member A).

  - Success:  add a book and a member, then check the book out
  - Boundary: add a book with 0 copies (the minimum allowed is 1)
"""

from datetime import date
from uuid import uuid4

from playwright.sync_api import Page, expect

BASE_URL = "http://127.0.0.1:5000"


# ------------------------------------------------------------
# Helpers
# ------------------------------------------------------------

def unique(prefix):
    return f"{prefix} {uuid4().hex[:8]}"

# This is just going to the page using the navigation bar
def open_page(page: Page, name):
    page.get_by_role("navigation").get_by_role("link", name=name, exact=True).click()
    expect(page.get_by_role("heading", name=name, exact=True)).to_be_visible()

# This finds the row that has a cell which contains the exact text
def row_with(page: Page, text):
    return page.get_by_role("row").filter(has=page.get_by_role("cell", name=text, exact=True))


def fill_book_form(page: Page, title, copies):
    page.get_by_label("Title").fill(title)
    page.get_by_label("Author").fill("Frank Herbert")
    page.get_by_label("ISBN").fill("9780441013593")
    page.get_by_label("Total Copies").fill(str(copies))


def expect_copies(page: Page, title, total, available):
    cells = row_with(page, title).get_by_role("cell")
    expect(cells.nth(4)).to_have_text(str(total))
    expect(cells.nth(5)).to_have_text(str(available))


# ------------------------------------------------------------
# Success: add a book and a member, then check the book out
# ------------------------------------------------------------

def test_checkout_creates_loan_and_reduces_available_copies(page: Page):
    title = unique("Dune")
    member_name = unique("Alice")
    email = f"{uuid4().hex[:8]}@example.com"
    page.goto(BASE_URL)

    open_page(page, "Books")
    fill_book_form(page, title, copies=2)
    page.get_by_role("button", name="Add Book").click()
    expect(row_with(page, title)).to_have_count(1)
    expect_copies(page, title, total=2, available=2)
    book_id = row_with(page, title).get_by_role("cell").first.inner_text()

    open_page(page, "Members")
    page.get_by_label("Name").fill(member_name)
    page.get_by_label("Email").fill(email)
    page.get_by_role("button", name="Add Member").click()
    expect(row_with(page, member_name)).to_have_count(1)
    expect(row_with(page, member_name)).to_contain_text(email)
    member_id = row_with(page, member_name).get_by_role("cell").first.inner_text()

    open_page(page, "Loans")
    page.get_by_label("Book ID").fill(book_id)
    page.get_by_label("Member ID").fill(member_id)
    page.get_by_role("button", name="Check Out").click()

    loan_row = page.get_by_role("row").filter(
        has=page.locator(f"td:nth-child(2):text-is('{book_id}')"))
    expect(loan_row).to_have_count(1)
    cells = loan_row.get_by_role("cell")
    expect(cells.nth(2)).to_have_text(member_id)
    expect(cells.nth(5)).to_have_text("-")
    expect(loan_row.get_by_role("button", name="Return")).to_be_visible()
    loan_date = date.fromisoformat(cells.nth(3).inner_text())
    due_date = date.fromisoformat(cells.nth(4).inner_text())
    assert (due_date - loan_date).days == 14

    open_page(page, "Books")
    expect_copies(page, title, total=2, available=1)


# ------------------------------------------------------------
# Boundary: book needs at least 1 copy
# ------------------------------------------------------------

def test_add_book_with_zero_copies_is_blocked(page: Page):
    title = unique("Zero Copies")
    page.goto(BASE_URL)
    open_page(page, "Books")

    fill_book_form(page, title, copies=0)
    page.get_by_role("button", name="Add Book").click()

    copies_input = page.get_by_label("Total Copies")
    expect(copies_input).to_be_focused()
    message = copies_input.evaluate("input => input.validationMessage")
    assert "greater than or equal to 1" in message

    expect(page.get_by_label("Title")).to_have_value(title)
    expect(copies_input).to_have_value("0")

    page.reload()
    expect(page.get_by_role("heading", name="Books", exact=True)).to_be_visible()
    expect(row_with(page, title)).to_have_count(0)

    fill_book_form(page, title, copies=1)
    page.get_by_role("button", name="Add Book").click()
    expect(row_with(page, title)).to_have_count(1)
    expect_copies(page, title, total=1, available=1)
