import duckdb
from pathlib import Path

# Project directory
BASE_DIR = Path(__file__).resolve().parent

# SQL directory
SQL_DIR = BASE_DIR / "sql"

# DuckDB database file
DB_PATH = BASE_DIR / "project.duckdb"


def main():

    print("Starting SQL Pipeline...")

    # Connect to DuckDB
    con = duckdb.connect(str(DB_PATH))

    try:

        # SQL execution order
        sql_files = [
            "dim_category.sql",
            "fact.sql",
            "daily.sql"
        ]

        # Execute SQL files
        for filename in sql_files:

            file_path = SQL_DIR / filename

            print(f"\nExecuting {filename}...")

            if not file_path.exists():
                raise FileNotFoundError(
                    f"SQL file not found: {file_path}"
                )

            query = file_path.read_text(
                encoding="utf-8"
            )

            con.execute(query)

            print(f"SUCCESS: {filename}")

        # Display created tables
        print("\nAll tables created successfully!")

        tables = con.execute(
            "SHOW TABLES"
        ).fetchall()

        print("\nCreated Tables:")

        for table in tables:
            print(table[0])

        # Display daily summary
        print("\nDaily Table Data:")

        result = con.execute(
            "SELECT * FROM daily"
        ).fetchall()

        for row in result:
            print(row)

    finally:

        # Close connection
        con.close()

        print("\nDatabase connection closed.")


if __name__ == "__main__":
    main()