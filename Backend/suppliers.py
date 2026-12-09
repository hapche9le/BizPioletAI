
from database.connection import get_connection
from Backend.auth import require_role


# Validate supplier information and remove unnecessary spaces.
# Parameters: Supplier name, phone, email, and location.
# Returns: A tuple containing the validated information.
def _validate_supplier(name, phone, email, location):
    name = str(name).strip()
    phone = str(phone).strip()
    email = str(email).strip()
    location = str(location).strip()

    if not name:
        raise ValueError("Supplier name is required.")

    return name, phone, email, location


# Retrieve all suppliers from the database.
# Parameters: None.
# Returns: A list of supplier dictionaries.
def get_all_suppliers(authenticated_user_id):

    require_role(
        authenticated_user_id,
        ("manager", "admin")
    )

    with get_connection() as connection:
        rows = connection.execute(
            """SELECT id, supplier_code, name, phone, email, location
               FROM suppliers ORDER BY id"""
        ).fetchall()

    return [dict(row) for row in rows]


# Add a supplier to the database.
# Parameters: Supplier name, phone, email, and location.
# Returns: The ID of the newly created supplier.
def add_supplier(
    name,
    phone="",
    email="",
    location="",
    authenticated_user_id=None
):

    require_role(
        authenticated_user_id,
        ("manager", "admin")
    )

    values = _validate_supplier(name, phone, email, location)

    with get_connection() as connection:
        next_id = connection.execute(
            """SELECT COALESCE(
                   (SELECT seq FROM sqlite_sequence WHERE name = 'suppliers'), 0
               ) + 1"""
        ).fetchone()[0]

        supplier_code = f"S{next_id:03d}"

        cursor = connection.execute(
            """INSERT INTO suppliers
               (supplier_code, name, phone, email, location)
               VALUES (?, ?, ?, ?, ?)""",
            (supplier_code, *values)
        )

        return cursor.lastrowid


# Update an existing supplier.
# Parameters: Supplier ID and the new supplier information.
# Returns: Nothing.
def update_supplier(
    supplier_id,
    name,
    phone="",
    email="",
    location="",
    authenticated_user_id=None
):

    require_role(
        authenticated_user_id,
        ("manager", "admin")
    )

    values = _validate_supplier(name, phone, email, location)

    with get_connection() as connection:
        cursor = connection.execute(
            """UPDATE suppliers
               SET name = ?, phone = ?, email = ?, location = ?
               WHERE id = ?""",
            (*values, supplier_id)
        )

        if cursor.rowcount == 0:
            raise ValueError("Supplier was not found.")


# Delete a supplier from the database.
# Parameters: Supplier ID.
# Returns: Nothing.
def delete_supplier(supplier_id, authenticated_user_id):

    require_role(
        authenticated_user_id,
        ("manager", "admin")
    )
    with get_connection() as connection:
        cursor = connection.execute(
            "DELETE FROM suppliers WHERE id = ?", (supplier_id,)
        )

        if cursor.rowcount == 0:
            raise ValueError("Supplier was not found.")
