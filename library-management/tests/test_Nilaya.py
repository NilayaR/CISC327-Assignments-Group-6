from datetime import date, timedelta
from app.routes.loans import FINE_PER_DAY
from app import store

#Lists all books test

def test_List_all_books(client):
    client.post("/books", json={
        "title": "Test1", "author": "A",
        "isbn": "1", 
        "total_copies": 1
    })
    
    client.post("/books", json={
        "title": "Test2", "author": "B", 
        "isbn": "2", 
        "total_copies":1 
    })
   
    response = client.get("/books")
    assert response.status_code == 200
    allbooks = response.get_json()
    assert len(allbooks) == 2
    
#Adds a book test

# I made this test using suggested extension of def test_create_book_returns_created_book(client):to test GET /books after the POST since test_create_book_returns_created_book(client) already tests add a book

def test_add_book_with_get_id(client):
     bookadded = {
        "title": "Test2", "author": "A", 
        "isbn": "1", 
        "total_copies": 1
    }
     response = client.post("/books", json=bookadded)
     assert response.status_code == 201
     booksid = response.get_json()["id"]
     
     checkwithid = client.get(f"/books/{booksid}")
     
     assert checkwithid.status_code == 200
     data = checkwithid.get_json()
     
     assert data["title"] == "Test2"
     assert data["author"] == "A"
     assert data["isbn"] == "1"
     assert data ["total_copies"] == 1
     assert data["available_copies"] == 1     
    
#Search for a book tests

def test_search_for_books_by_name(client):
    
    client.post("/books", json={
        "title": "Test1", "author": "A", 
        "isbn": "1", 
        "total_copies": 1
    })
    
    client.post("/books", json={
        "title": "Test2", "author": "B", 
        "isbn": "2", 
        "total_copies":1 
    })
    
    client.post("/books", json={
        "title": "Test3", "author": "C", 
        "isbn": "3", 
        "total_copies":1 
    })
    
    response = client.get("/books?search=Test1")
    assert response.status_code == 200
    
    data = response.get_json()
    assert any(book["title"] == "Test1" for book in data)
    
def test_search_for_book_by_author(client):
      
       client.post("/books", json={
           "title": "Test1", "author": "A", 
           "isbn": "1", 
           "total_copies": 1
       })
       
       client.post("/books", json={
           "title": "Test2", "author": "B", 
           "isbn": "2", 
           "total_copies":1 
       })
       
       client.post("/books", json={
           "title": "Test3", "author": "C", 
           "isbn": "3", 
           "total_copies":1 
       })
       
       response = client.get("/books?search=A")
       assert response.status_code == 200
       
       data = response.get_json()
       assert any(book["author"] == "A" for book in data)
     
        
#Updates a book test
def test_book_update(client):
       
     bookadded = { 
                "title": "Test1", "author": "A", 
                "isbn": "1", 
                "total_copies": 1
                }
     
     response = client.post("/books", json = bookadded)
     booksid = response.get_json()["id"]   
     
     updatedbook = {
          "title": "updatedtitle", "author": "updatedname", 
                 "isbn": "1", 
                 "total_copies": 2,
                 "available_copies":2
         
     }
     
     updated = client.put(f"/books/{booksid}", json=updatedbook)
     assert updated.status_code == 200
    
     data = updated.get_json()
    
     assert data["title"] == "updatedtitle"
     assert data["author"] == "updatedname"
     assert data["isbn"] == "1"
     assert data ["total_copies"] == 2
     assert data["available_copies"] == 2   
          
#Deletes a book test
def test_book_can_be_deleted(client):
       
     bookadded = { 
                "title": "Test1", "author": "A", 
                "isbn": "1", 
                "total_copies": 1
                }
     
     response = client.post("/books", json = bookadded)
     booksid = response.get_json()["id"]  
     
     bookdelete = client.delete(f"/books/{booksid}")
     assert bookdelete.status_code == 204
     
     checkdeleted = client.get(f"/books/{booksid}")
     assert checkdeleted.status_code == 404

#List all members tests
def test_List_all_members(client):
    client.post("/members", json={
        "name": "anna", 
        "email": "anna@gmail.com"
    })
    
    client.post("/members", json={
         "name": "bob", 
        "email": "bob@gmail.com"
    })
   
    response = client.get("/members")
    assert response.status_code == 200
    allmembers = response.get_json()
    assert len(allmembers) == 2
    
#Create a member tests
def test_member_creation(client):
    
     memberadded = {
            "name": "anna", 
            "email": "anna@gmail.com"
        }
     
     response = client.post("/members", json = memberadded)
     assert response.status_code == 201
     data = response.get_json()
     
     assert data["name"] == "anna"
     assert data["email"] == "anna@gmail.com"
     assert data["id"] == 1       

#Find a member tests

def test_find_for_member(client):
    
    client.post("/members", json={
        "name": "anna", 
        "email": "anna@gmail.com"
    })
    
    client.post("/members", json={
         "name": "bob", 
        "email": "bob@gmail.com"
    })
   
    
    response = client.get("/members/1")
    
    assert response.status_code == 200
    
    data = response.get_json()
    assert data["name"] == "anna"
    assert data["email"] == "anna@gmail.com"
    assert data["id"] == 1    
    
def test_find_if_member_doesnt_exist(client):
    
     client.post("/members", json={
        "name": "anna", 
        "email": "anna@gmail.com"
        })
     
     response = client.get("/members/200")
     assert response.status_code == 404
     data = response.get_json()
     assert data["error"] == "Member not found"

#test1 for enhancement
def test_member_records_loans(client):
     member = client.post("/members", json={
        "name": "anna", 
        "email": "anna@gmail.com"
        })
     
     book = client.post("/books", json={
        "title": "Test1", "author": "A", 
        "isbn": "1", 
        "total_copies": 1
        })
     
     memberid = member.get_json()["id"]
     bookid = book.get_json()["id"]
     
     client.post("/loans", json={"book_id": bookid, "member_id": memberid})
     
     response = client.get(f"/members/{memberid}/loaninfo")
     assert response.status_code == 200
     data = response.get_json()
     
     assert len(data["allloans"]) == 1
     assert data["allloans"][0]["book_id"] == bookid
     assert data["allloans"][0]["member_id"] == memberid


#test2 enhancement 
def test_member_records_noloans(client):
     member = client.post("/members", json={
        "name": "anna", 
        "email": "anna@gmail.com"
        })    
     
     memberid = member.get_json()["id"]
     response = client.get(f"/members/{memberid}/loaninfo")
     assert response.status_code == 200
     
     data = response.get_json()
     assert data["member"] == memberid
     assert data["allloans"] == []
     assert data["overduefines"] == {}

#test3 enhancement
def test_member_records_fines(client):
    
     member = client.post("/members", json={
        "name": "anna", 
        "email": "anna@gmail.com"
        })
     
     book = client.post("/books", json={
        "title": "Test1", "author": "A", 
        "isbn": "1", 
        "total_copies": 1
        })
     
     memberid = member.get_json()["id"]
     bookid = book.get_json()["id"]
     
     loan = client.post("/loans", json={"book_id": bookid, "member_id": memberid})   
     
     loanid = loan.get_json()["id"]
     
     loandata = store.loans[loanid]
     loandata.due_date = date.today() - timedelta(days=7)
     
     response = client.get(f"/members/{memberid}/loaninfo")
     assert response.status_code == 200

     data = response.get_json()
     assert data["overduefines"]["1"]["overduedays"] == 7
     assert data["overduefines"]["1"]["totalfine"] == 7*FINE_PER_DAY