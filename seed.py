"""Creates the first admin account. Run once: python seed.py"""
from werkzeug.security import generate_password_hash

from app import create_app
from app.repositories.user_repository import UserRepository

ADMIN_EMAIL = "admin@campus.edu"
ADMIN_PASSWORD = "admin12345"

app = create_app()
repo = UserRepository(app.config["DATABASE"])

if repo.find_by_email(ADMIN_EMAIL) is None:
    repo.save(
        {
            "name": "Admin",
            "email": ADMIN_EMAIL,
            "password_hash": generate_password_hash(ADMIN_PASSWORD),
            "role": "admin",
        }
    )
    print("Admin created:", ADMIN_EMAIL, "/", ADMIN_PASSWORD)
else:
    print("Admin already exists")
