from database.connection import get_connection, initialize_database

#initialize the database before checking its tables
initialize_database()

#read the names of all tables stored in SQLite
with get_connection() as connection:
    tables = connection.execute(
        "SELECT name FROM sqlite_master WHERE type = 'table' ORDER BY name"
    ).fetchall()

#display the tables found in the database
for table in tables:
    print(table["name"])
