from datetime import date, timedelta
from app import store
from unittest.mock import call, patch


#test for update book if book not found

def test_book_update_failed(client):
       
     bookadded = { 
                "title": "Test1", "author": "A", 
                "isbn": "1", 
                "total_copies": 1
                }
     
     response = client.post("/books", json = bookadded)

    
     bookupdate = { 
                "title": "Test11", "author": "B", 
                "isbn": "1", 
                "total_copies": 1
                }
     
     updated = client.put("/books/200", json=bookupdate)
     assert updated.status_code == 404
     data = updated.get_json()
     assert data["error"] == "Book not found"
     
#test for delete book if book not found

def test_book_delete_failed(client):
       
     bookadded = { 
                "title": "Test1", "author": "A", 
                "isbn": "1", 
                "total_copies": 1
                }
     
     response = client.post("/books", json = bookadded)

    
     bookupdate = { 
                "title": "Test11", "author": "B", 
                "isbn": "1", 
                "total_copies": 1
                }
     
     updated = client.delete("/books/200", json=bookupdate)
     assert updated.status_code == 404
     data = updated.get_json()
     assert data["error"] == "Book not found"
     
#Tests update member if member not found for member records

def test_member_records_member_not_found(client):
    
     member = client.post("/members", json={
            "name": "anna", 
            "email": "anna@gmail.com"
            })  
     
     response = client.get("/members/200/loaninfo")
     
     assert response.status_code == 404
     data = response.get_json()
     assert data["error"] == "Member not found"
     
#Tests that the home page displays

def test_home_page_display(client):
    
    response = client.get("/")
    assert response.status_code == 200
    assert b"Manage Books" in response.data
    assert b"Manage Members" in response.data
    assert b"Manage Loans" in response.data
    
    #NOTIFICATION TESTS
    
    #Tests if reminder notification fails to send even though loan is due tomorrow
    
def test_reminder_fails_for_loan_due(client, monkeypatch):
    monkeypatch.setattr("app.routes.loans.send_notification", lambda recipient, subject, message: False)
    
    book = client.post("/books", json={
           "title": "Test1", "author": "A", 
           "isbn": "1", 
           "total_copies": 1
       })
    
    member = client.post("/members", json={
        "name": "anna", 
        "email": "anna@gmail.com"
    })

    memberid = member.get_json()["id"]
    bookid = book.get_json()["id"]
     
    loan = client.post("/loans", json={"book_id": bookid, "member_id": memberid})   
    
    loanid = loan.get_json()["id"]
    loandata = store.loans[loanid]
    loandata.due_date = date.today() +  timedelta(days=1)
    
    response = client.post("/loans/reminders")
    assert response.status_code == 200
    
    assert response.get_json() == [{"loan_id": loanid, "notified": False}]
    assert loandata.reminder_sent is False
    
    #Tests if no loan is due tomorrow no reminder is sent
   
def test_not_due_no_reminder(client):
    book = client.post("/books", json={
               "title": "Test1", "author": "A", 
               "isbn": "1", 
               "total_copies": 1
           })
        
    member = client.post("/members", json={
            "name": "anna", 
            "email": "anna@gmail.com"
        })
    
    memberid = member.get_json()["id"]
    bookid = book.get_json()["id"]
         
    loan = client.post("/loans", json={"book_id": bookid, "member_id": memberid})   
    loanid = loan.get_json()["id"]
    loandata = store.loans[loanid]
     
    with patch("app.routes.loans.send_notification") as mock_send:
         response = client.post("/loans/reminders")
    
    assert response.status_code == 200
    assert loandata.reminder_sent is False
    mock_send.assert_not_called()
     
# Tests if a loan thats due tomorrows reminder has already been sent do not send another

def test_only_send_one_reminder(client):
    book = client.post("/books", json={
                   "title": "Test1", "author": "A", 
                   "isbn": "1", 
                   "total_copies": 1
               })
            
    member = client.post("/members", json={
                "name": "anna", 
                "email": "anna@gmail.com"
            })
        
    memberid = member.get_json()["id"]
    bookid = book.get_json()["id"]
             
    loan = client.post("/loans", json={"book_id": bookid, "member_id": memberid})   
    loanid = loan.get_json()["id"]
    loandata = store.loans[loanid]
    loandata.due_date = date.today() +  timedelta(days=1)
    loandata.reminder_sent = True
     
    with patch("app.routes.loans.send_notification") as mock_send:
         response = client.post("/loans/reminders")
         
    assert response.status_code == 200
    assert loandata.reminder_sent is True
    mock_send.assert_not_called()
