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

def test_search_for_books(client):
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
    
    response = client.get("/books/1")
    
    assert response.status_code == 200
    
    data = response.get_json()
    assert data["title"] == "Test1"
    assert data["author"] == "A"
    assert data["isbn"] == "1"
    assert data ["total_copies"] == 1
    assert data["available_copies"] == 1     
    
def test_search_for_book_doesnt_exist(client):
    
     client.post("/books", json={
            "title": "Test1", "author": "A", 
            "isbn": "1", 
            "total_copies": 1
        })
     
     response = client.get("/books/500")
     assert response.status_code == 404
     data = response.get_json()
     assert data["error"] == "Book not found"
     
        
#Updates a book
#Deletes a book
#List all members 
#Create a member
#Find a member 



