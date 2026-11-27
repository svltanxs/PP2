# TSIS 1 — Extended Contact Model PhoneBook

Implementation of the **3.1 Extended Contact Model** for PostgreSQL and Python.

## Features Implemented

### 3.1 Extended Contact Model
1. **Multiple phone numbers per contact (1-to-many):**
   - Stored in `phones` table (`contact_id REFERENCES contacts(id) ON DELETE CASCADE`).
   - Types: `'home'`, `'work'`, `'mobile'`.
2. **Email address:** `email VARCHAR(100)` field in `contacts` table.
3. **Birthday:** `birthday DATE` field in `contacts` table.
4. **Contact groups / categories:** `groups` table (`Family`, `Work`, `Friend`, `Other`).
5. **Date added:** `created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP` field in `contacts` table.

### 3.2 Advanced Console Search & Filter
1. **Filter by group:** Option to select and display contacts belonging to a specific group category.
2. **Search by email:** Partial match query (e.g., searching `gmail` returns all `@gmail` contacts).
3. **Sort results:** Allows the user to sort output by:
   - `name` (A-Z)
   - `birthday` (chronological, with nulls last)
   - `date added` (newest contacts first)
4. **Paginated navigation:** Interactive loop that lets the user navigate pages with `next` / `prev` / `quit` (or `n` / `p` / `q`).

---

## File Structure

```
TSIS1/
├── phonebook.py      # Main CLI application supporting all operations
├── schema.sql        # Table definitions, constraints, indexes, and initial seeds
├── procedures.sql    # PostgreSQL stored procedures & functions
├── contacts.csv      # Sample data with multiple phones, emails, birthdays, and groups
├── config.py         # Loads database connection configuration from database.ini
├── connect.py        # Manages PostgreSQL connections via psycopg2
├── database.ini      # PostgreSQL connection settings (host, port, user, etc.)
└── README.md         # Documentation
```

---

## How to Run

1. Verify your PostgreSQL connection settings in [database.ini](file:///c:/Users/svlta/OneDrive/Desktop/folders/PP2/TSIS1/database.ini).
2. Run the application:
   ```bash
   python phonebook.py
   ```
   *(On first run, it automatically creates all tables and stored procedures from `schema.sql` and `procedures.sql`).*
3. You can import sample data directly by selecting option **10** (*Import contacts from CSV*).
