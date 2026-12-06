# Library Management System (LMS)

A small Flask REST API for tracking books, members, and loans. Data is stored
**in memory** (plain Python objects, no database) and is reset every time the
app restarts — this project is meant to run before you've covered databases.

## Setup

```bash
python -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python run.py
```

The API runs at `http://127.0.0.1:5000`.

## Web UI

Open `http://127.0.0.1:5000/` in a browser for a basic HTML front end (plain
forms and tables, no JavaScript) to add/delete books and members, and check
books in/out:

| Page | Path |
|---|---|
| Home | `/` |
| Books | `/ui/books` |
| Members | `/ui/members` |
| Loans | `/ui/loans` |

This UI is separate from the JSON API below — it's there so you can see the
app working without a REST client, and calls the same in-memory store.

## Entities

- **Book**: `id, title, author, isbn, total_copies, available_copies`
- **Member**: `id, name, email, membership_date`
- **Loan**: `id, book_id, member_id, loan_date, due_date, return_date, reminder_sent`

## JSON API Endpoints

| Method | Path | Description |
|---|---|---|
| GET | `/books` | List all books |
| POST | `/books` | Create a book |
| GET | `/books/<id>` | Get one book |
| PUT | `/books/<id>` | Update a book |
| DELETE | `/books/<id>` | Delete a book |
| GET | `/members` | List all members |
| POST | `/members` | Create a member |
| GET | `/members/<id>` | Get one member |
| PUT | `/members/<id>` | Update a member |
| DELETE | `/members/<id>` | Delete a member |
| POST | `/loans` | Check out a book (`book_id`, `member_id`) |
| PUT | `/loans/<id>/return` | Return a loaned book |
| PUT | `/loans/<id>/renew` | Extend the due date by 14 days if the loan isn't overdue and no other member has an open reservation for the book |
| GET | `/loans?member_id=&book_id=` | Look up loans |
| POST | `/loans/reminders` | Send a return reminder for every unreturned loan due tomorrow that hasn't been reminded yet |
| GET | `/members/<id>/loaninfo` | Get member records |
| GET | `/reservations?book_id=&member_id=` | List reservations |
| POST | `/reservations` | Reserve a book if the member doesn't already have an open reservation for it |
| DELETE | `/reservations/<id>` | Cancel an open reservation that is not fulfilled |

## Tests

### Prerequisites

- [Docker Desktop](https://docs.docker.com/get-docker/) (macOS/Windows) or Docker Engine (Linux). Check with `docker --version` (should say Docker version ...).
- For the E2E tests: Python with the packages in `requirements.txt` and Playwright Chromium.

### Docker build/run/stop commands

All commands are run from the `library-management/` folder which is also where the `Dockerfile` is.

```bash
docker build -t cisc327-a4 .
docker run --rm --name cisc327 -p 5000:5000 cisc327-a4
docker stop cisc327
```

The container exposes port 5000. Once it is running, you can open `http://127.0.0.1:5000/` in a browser and see the library management system.

### Pre-built image (Docker Hub)

The image is also publicly published in a repository at
[hub.docker.com/r/spencerhum04/cisc-327-a4](https://hub.docker.com/r/spencerhum04/cisc-327-a4):

```bash
docker run --rm -p 5000:5000 spencerhum04/cisc-327-a4:latest
```

## End-to-End (E2E) Tests

The Playwright tests in `tests/e2e/` use a real Chromium browser against the
app at `http://127.0.0.1:5000`, so the app needs to be running first, either
locally or in Docker separately since they both use port 5000.

Also, all data is stored in memory inside the container. Nothing persists after the container stops so every docker run starts with an empty library.
