# Campus Event Manager

A small web app where students book campus events, organizers create them, and an admin approves them.
Built for CSE 3206 (Software Engineering Sessional), Lab 6.

<<<<<<< HEAD
=======
Status: ready for demo
>>>>>>> feature/readme-status-b

## Run
```
python -m venv venv
source venv/Scripts/activate     # Windows Git Bash (Linux: source venv/bin/activate)
pip install -r requirements.txt
python seed.py                   # creates admin: admin@campus.edu / admin12345
python run.py                    # open http://127.0.0.1:5000
```

## Test
```
pytest --cov=app
```
API documentation (Swagger): http://127.0.0.1:5000/apidocs/

## Modules
1. User and Login  2. Event Management  3. Booking and Tickets  4. Payment  5. Notifications

## Design patterns
- Factory: `app/services/tickets.py` (ticket types)
- Strategy: `app/services/discounts.py` (discount rules)
- Observer: `app/services/publisher.py` (notifications and refunds)

## Tools
pytest and unittest.mock (TDD, mocks), Selenium (UI test), GitHub Actions (CI), Swagger/OpenAPI (new tool), Git/GitHub.
