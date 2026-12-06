from werkzeug.security import check_password_hash, generate_password_hash

ALLOWED_ROLES = ("student", "organizer")
MIN_PASSWORD_LENGTH = 8


class UserService:
    def __init__(self, repository):
        self.repository = repository

    def register(self, name, email, password, role="student"):
        if role not in ALLOWED_ROLES:
            raise ValueError("Invalid role")
        if len(password) < MIN_PASSWORD_LENGTH:
            raise ValueError("Password must be at least 8 characters")
        if self.repository.find_by_email(email) is not None:
            raise ValueError("Email already registered")

        user = {
            "name": name,
            "email": email,
            "password_hash": generate_password_hash(password),
            "role": role,
        }
        self.repository.save(user)
        return user

    def authenticate(self, email, password):
        user = self.repository.find_by_email(email)
        if user is None:
            return None
        if not check_password_hash(user["password_hash"], password):
            return None
        return user
