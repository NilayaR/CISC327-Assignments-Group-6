#tests for check out, return, return date shows and copies go back up workflow 1
from uuid import uuid4

from playwright.sync_api import Page, expect

BASE_URL = "http://127.0.0.1:5000"

def test_book_checkout(page: Page):

    unique = uuid4().hex[:8]
    
    booktitle = f"Test1{unique}"
    member_name = f"Anna{unique}"
    member_email = f"anna{unique}@gmail.com"
    page.goto(BASE_URL)
    
    #Going to books page
    page.get_by_role("navigation").get_by_role("link", name = "Books", exact = True).click()
    expect(page.get_by_role("heading", name = "Books", exact = True)).to_be_visible()
    
    #setting up books page
    page.get_by_label("Title").fill(booktitle)
    page.get_by_label("Author").fill("A")
    page.get_by_label("ISBN").fill("1234")
    page.get_by_label("Total Copies").fill("2")
    
    page.get_by_role("button", name = "Add Book").click()
    book_row = page.get_by_role("row").filter(has=page.get_by_role("cell", name=booktitle, exact=True))
    expect(book_row).to_be_visible()
    book_id = book_row.get_by_role("cell").first.inner_text()
    
    #Going to Members page
    page.get_by_role("navigation").get_by_role("link", name="Members").click()
    expect(page.get_by_role("heading", name = "Members", exact = True)).to_be_visible()
    
    #setting up Members page
    page.get_by_label("Name").fill(member_name)
    page.get_by_label("Email").fill(member_email)
    
    page.get_by_role("button", name = "Add Member").click()
    member_row = page.get_by_role("row").filter(has=page.get_by_role("cell", name=member_name, exact=True))
    expect(member_row).to_be_visible()
    member_id = member_row.get_by_role("cell").first.inner_text()
    
    
    #Going to Loans page 
    page.get_by_role("navigation").get_by_role("link", name="Loans").click()
    expect(page.get_by_role("heading", name = "Loans", exact = True)).to_be_visible()
    
    #setting up Loans page
    page.get_by_label("Book ID").fill(book_id)
    page.get_by_label("Member ID").fill(member_id)
    page.get_by_role("button", name="Check Out").click()  
    loan_row = page.get_by_role("row").filter(has=page.get_by_role("cell", name=member_id, exact=True))
    expect(loan_row).to_be_visible()  
    
    page.get_by_role("navigation").get_by_role("link", name = "Books", exact = True).click()
    expect(page.get_by_role("heading", name = "Books", exact = True)).to_be_visible()
    expect(book_row.get_by_role("cell").nth(5)).to_have_text("1")

def test_check_book_return_date_and_copies(page: Page):
    
    unique = uuid4().hex[:8]
    
    booktitle = f"Test1{unique}"
    member_name = f"Anna{unique}"
    member_email = f"anna{unique}@gmail.com"
    page.goto(BASE_URL)
    
    #Going to books page
    page.get_by_role("navigation").get_by_role("link", name = "Books", exact = True).click()
    expect(page.get_by_role("heading", name = "Books", exact = True)).to_be_visible()
    
    #setting up books page
    page.get_by_label("Title").fill(booktitle)
    page.get_by_label("Author").fill("A")
    page.get_by_label("ISBN").fill("1234")
    page.get_by_label("Total Copies").fill("2")
    
    page.get_by_role("button", name = "Add Book").click()
    book_row = page.get_by_role("row").filter(has=page.get_by_role("cell", name=booktitle, exact=True))
    expect(book_row).to_be_visible()
    book_id = book_row.get_by_role("cell").first.inner_text()
    
    #Going to Members page
    page.get_by_role("navigation").get_by_role("link", name="Members").click()
    expect(page.get_by_role("heading", name = "Members", exact = True)).to_be_visible()
    
    #setting up Members page
    page.get_by_label("Name").fill(member_name)
    page.get_by_label("Email").fill(member_email)
    
    page.get_by_role("button", name = "Add Member").click()
    member_row = page.get_by_role("row").filter(has=page.get_by_role("cell", name=member_name, exact=True))
    expect(member_row).to_be_visible()
    member_id = member_row.get_by_role("cell").first.inner_text()
    
    #Going to Loans page 
    page.get_by_role("navigation").get_by_role("link", name="Loans").click()
    expect(page.get_by_role("heading", name = "Loans", exact = True)).to_be_visible()
    
    #setting up Loans page
    page.get_by_label("Book ID").fill(book_id)
    page.get_by_label("Member ID").fill(member_id)
    page.get_by_role("button", name="Check Out").click()  
    loan_row = page.get_by_role("row").filter(has=page.get_by_role("cell", name=member_id, exact=True))
    expect(loan_row).to_be_visible()
    
    
    #returning 
    loan_info = page.request.get(f"{BASE_URL}/loans?member_id={member_id}&book_id={book_id}")
    loan_id = loan_info.json()[0]["id"]
    returnloan = page.request.put(f"{BASE_URL}/loans/{loan_id}/return")
    assert returnloan.status == 200
    
    #reload page
    page.reload()
    expect(page.get_by_role("heading", name = "Loans", exact = True)).to_be_visible()
    loan_row = page.get_by_role("row").filter(has=page.get_by_role("cell", name=str(book_id), exact=True))
    expect(loan_row.get_by_role("cell").nth(5)).not_to_be_empty()
    
    page.get_by_role("navigation").get_by_role("link", name = "Books", exact = True).click()
    expect(page.get_by_role("heading", name = "Books", exact = True)).to_be_visible()
    expect(book_row.get_by_role("cell").nth(5)).to_have_text("2")

    
 # Tests for add a member with an invalid email workflow 2
 
def test_valid_email_check(page: Page):
    unique = uuid4().hex[:8]
    member_name = f"Anna{unique}"
    member_email = f"anna{unique}.123"
    page.goto(BASE_URL)

    #Going to Members page
    page.get_by_role("navigation").get_by_role("link", name="Members").click()
    expect(page.get_by_role("heading", name = "Members", exact = True)).to_be_visible()
    
    #setting up Members page
    page.get_by_label("Name").fill(member_name)
    
    email_entered = page.get_by_label("Email")
    email_entered.fill(member_email)
    page.get_by_role("button", name = "Add Member").click()
    
    message = email_entered.evaluate("input => input.validationMessage")
    assert f"Please include an '@' in the email address. '{member_email}' is missing an '@'." in message
    
    member_row = page.get_by_role("row").filter(has=page.get_by_role("cell", name=member_name, exact=True))
    expect(member_row).to_have_count(0)
    

    