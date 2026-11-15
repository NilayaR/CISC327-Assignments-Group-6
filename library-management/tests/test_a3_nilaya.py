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