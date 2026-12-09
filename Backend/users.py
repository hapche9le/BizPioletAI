
from database.connection import get_connection
from Backend.auth import hash_password


# Function to retrieve all registered users.
def get_all_users():

    with get_connection() as connection:

        users = connection.execute(
            """
            SELECT
                id,
                full_name,
                email,
                role,
                is_active,
                created_at
            FROM users
            ORDER BY id
            """
        ).fetchall()

    return [dict(user) for user in users]


# Function to create a new employee or manager account.
def add_user(full_name, email, password, role):

    full_name = full_name.strip()
    email = email.strip().lower()

    if not full_name:
        raise ValueError("Enter the user's full name.")

    if not email or "@" not in email:
        raise ValueError("Enter a valid email address.")

    if role not in ("manager", "employee"):
        raise ValueError(
            "Only manager or employee accounts can be created here."
        )

    # hash_password returns salt first, then password hash.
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
                "An account with this email already exists."
            )

        connection.execute(
            """
            INSERT INTO users (
                full_name,
                email,
                password_hash,
                password_salt,
                role
            )
            VALUES (?, ?, ?, ?, ?)
            """,
            (
                full_name,
                email,
                password_hash,
                salt,
                role
            )
        )


# Function to activate or deactivate an account.
def change_user_status(user_id, is_active):

    with get_connection() as connection:

        cursor = connection.execute(
            """
            UPDATE users
            SET is_active = ?,
                updated_at = CURRENT_TIMESTAMP
            WHERE id = ?
            """,
            (int(is_active), user_id)
        )

        if cursor.rowcount == 0:
            raise ValueError("User account was not found.")


# Function to change a user's role.
def change_user_role(user_id, role):

    if role not in ("admin", "manager", "employee"):
        raise ValueError("Invalid account role.")

    with get_connection() as connection:

        user = connection.execute(
            """
            SELECT role
            FROM users
            WHERE id = ?
            """,
            (user_id,)
        ).fetchone()

        if user is None:
            raise ValueError("User account was not found.")

        if user["role"] == "admin" and role != "admin":

            admin_count = connection.execute(
                """
                SELECT COUNT(*)
                FROM users
                WHERE role = 'admin'
                """
            ).fetchone()[0]

            if admin_count <= 1:
                raise ValueError(
                    "You cannot remove the last administrator."
                )

        connection.execute(
            """
            UPDATE users
            SET role = ?,
                updated_at = CURRENT_TIMESTAMP
            WHERE id = ?
            """,
            (role, user_id)
        )


# Function to reset a user's password.
def reset_user_password(user_id, new_password):

    salt, password_hash = hash_password(new_password)

    with get_connection() as connection:

        cursor = connection.execute(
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

        if cursor.rowcount == 0:
            raise ValueError("User account was not found.")
