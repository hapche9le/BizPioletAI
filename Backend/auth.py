
import hashlib
import hmac
import secrets

from database.connection import get_connection


HASH_ITERATIONS = 310000


def get_authenticated_user(user_id):
    """Resolve and validate an authenticated account from the database."""

    if user_id is None:
        raise PermissionError("Authentication is required.")

    try:
        user_id = int(user_id)
    except (TypeError, ValueError) as error:
        raise PermissionError(
            "A valid authenticated user is required."
        ) from error

    with get_connection() as connection:
        user = connection.execute(
            """
            SELECT id, full_name, email, role, is_active
            FROM users
            WHERE id = ?
            """,
            (user_id,)
        ).fetchone()

    if user is None:
        raise PermissionError(
            "The authenticated account was not found."
        )

    if not user["is_active"]:
        raise PermissionError(
            "The authenticated account is inactive."
        )

    return dict(user)


def require_role(user_id, allowed_roles):
    """Require an active authenticated account with one of the allowed roles."""

    if isinstance(allowed_roles, str):
        allowed_roles = (allowed_roles,)
    else:
        allowed_roles = tuple(allowed_roles)

    user = get_authenticated_user(user_id)

    if user["role"] not in allowed_roles:
        allowed = ", ".join(allowed_roles)
        raise PermissionError(
            f"Permission denied. Required role: {allowed}."
        )

    return user


def hash_password(password, salt=None):

    if len(password) < 8:
        raise ValueError(
            "Password must contain at least 8 characters."
        )

    salt = salt or secrets.token_hex(16)

    password_hash = hashlib.pbkdf2_hmac(
        "sha256",
        password.encode("utf-8"),
        bytes.fromhex(salt),
        HASH_ITERATIONS
    ).hex()

    return salt, password_hash


def verify_password(password, salt, stored_hash):

    _, calculated_hash = hash_password_for_check(
        password,
        salt
    )

    return hmac.compare_digest(
        calculated_hash,
        stored_hash
    )


def hash_password_for_check(password, salt):

    password_hash = hashlib.pbkdf2_hmac(
        "sha256",
        password.encode("utf-8"),
        bytes.fromhex(salt),
        HASH_ITERATIONS
    ).hex()

    return salt, password_hash


def owner_exists():

    with get_connection() as connection:

        row = connection.execute(
            """
            SELECT COUNT(*)
            FROM users
            WHERE role = 'admin'
            """
        ).fetchone()

    return row[0] > 0


# Retrieve active profiles for the login screen.
# Password hashes and salts are never returned.
def get_login_profiles():

    with get_connection() as connection:

        users = connection.execute(
            """
            SELECT id, full_name, email, role
            FROM users
            WHERE is_active = 1
            ORDER BY full_name COLLATE NOCASE
            """
        ).fetchall()

    return [
        {
            "id": user["id"],
            "full_name": user["full_name"],
            "email": user["email"],
            "role": user["role"]
        }
        for user in users
    ]


def create_owner(name, email, password):

    name = name.strip()
    email = email.strip().lower()

    if not name or not email:
        raise ValueError("Name and email are required.")

    if "@" not in email:
        raise ValueError("Enter a valid email address.")

    salt, password_hash = hash_password(password)

    with get_connection() as connection:

        existing = connection.execute(
            """
            SELECT id
            FROM users
            WHERE email = ?
            """,
            (email,)
        ).fetchone()

        if existing:
            raise ValueError(
                "This email is already registered."
            )

        # Only allow the initial administrator to be created here.
        admin_exists = connection.execute(
            """
            SELECT id
            FROM users
            WHERE role = 'admin'
            LIMIT 1
            """
        ).fetchone()

        if admin_exists:
            raise ValueError(
                "An administrator account already exists."
            )

        cursor = connection.execute(
            """
            INSERT INTO users (
                full_name,
                email,
                password_hash,
                password_salt,
                role,
                is_active
            )
            VALUES (?, ?, ?, ?, 'admin', 1)
            """,
            (
                name,
                email,
                password_hash,
                salt
            )
        )

        return cursor.lastrowid


# Shared authentication logic.
def _authenticate_user(user, password):

    if user is None:
        return None

    if not user["is_active"]:
        raise ValueError(
            "This account has been deactivated."
        )

    if not verify_password(
        password,
        user["password_salt"],
        user["password_hash"]
    ):
        return None

    return {
        "id": user["id"],
        "full_name": user["full_name"],
        "email": user["email"],
        "role": user["role"]
    }


# Authenticate using the selected profile's database ID.
def login_user_by_id(user_id, password):

    with get_connection() as connection:

        user = connection.execute(
            """
            SELECT
                id,
                full_name,
                email,
                password_hash,
                password_salt,
                role,
                is_active
            FROM users
            WHERE id = ?
            """,
            (user_id,)
        ).fetchone()

    return _authenticate_user(user, password)


# Keep the original email-based login for compatibility.
def login_user(email, password):

    email = email.strip().lower()

    with get_connection() as connection:

        user = connection.execute(
            """
            SELECT
                id,
                full_name,
                email,
                password_hash,
                password_salt,
                role,
                is_active
            FROM users
            WHERE email = ?
            """,
            (email,)
        ).fetchone()

    return _authenticate_user(user, password)


def change_password(user_id, current_password, new_password):

    with get_connection() as connection:

        user = connection.execute(
            """
            SELECT password_hash, password_salt
            FROM users
            WHERE id = ?
            """,
            (user_id,)
        ).fetchone()

        if user is None:
            raise ValueError("Account not found.")

        if not verify_password(
            current_password,
            user["password_salt"],
            user["password_hash"]
        ):
            raise ValueError(
                "Current password is incorrect."
            )

        salt, password_hash = hash_password(new_password)

        connection.execute(
            """
            UPDATE users
            SET password_hash = ?,
                password_salt = ?,
                updated_at = CURRENT_TIMESTAMP
            WHERE id = ?
            """,
            (
                password_hash,
                salt,
                user_id
            )
        )
