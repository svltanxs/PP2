"""PhoneBook Application - Extended Contact Model (TSIS 1)

Implements the 3.1 Extended Contact Model:
1. Multiple phone numbers per contact (1-to-many relationship in 'phones' table with types: home, work, mobile).
2. Email address in 'contacts' table.
3. Birthday (DATE) in 'contacts' table.
4. Contact groups/categories ('groups' table: Family, Work, Friend, Other).
"""

import csv
import datetime
import os
import re
import sys
import psycopg2
from psycopg2.extras import RealDictCursor

from connect import get_connection

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
SCHEMA_FILE = os.path.join(BASE_DIR, "schema.sql")
PROCEDURES_FILE = os.path.join(BASE_DIR, "procedures.sql")
CSV_FILE = os.path.join(BASE_DIR, "contacts.csv")

VALID_PHONE_TYPES = ("home", "work", "mobile")


def get_db():
    """Get active database connection."""
    conn = get_connection()
    if conn is None:
        raise RuntimeError("Failed to connect to PostgreSQL. Check database.ini.")
    return conn


def init_database():
    """Run schema.sql and procedures.sql to set up tables and stored procedures."""
    conn = get_db()
    try:
        with conn.cursor() as cur:
            if os.path.exists(SCHEMA_FILE):
                with open(SCHEMA_FILE, "r", encoding="utf-8") as f:
                    cur.execute(f.read())

            if os.path.exists(PROCEDURES_FILE):
                with open(PROCEDURES_FILE, "r", encoding="utf-8") as f:
                    cur.execute(f.read())
        conn.commit()
    finally:
        conn.close()


def is_valid_phone(phone: str) -> bool:
    """Validate phone format: optional '+' followed by 10 to 15 digits."""
    return bool(re.fullmatch(r"\+?\d{10,15}", phone.strip()))


def is_valid_email(email: str) -> bool:
    """Validate email format."""
    return bool(re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", email.strip()))


def parse_date(date_str: str):
    """Parse YYYY-MM-DD date string. Returns date object or None."""
    if not date_str:
        return None
    try:
        return datetime.datetime.strptime(date_str.strip(), "%Y-%m-%d").date()
    except ValueError:
        return None


def get_all_groups(conn):
    """Fetch list of all group records (id, name)."""
    with conn.cursor() as cur:
        cur.execute("SELECT id, name FROM groups ORDER BY id")
        return cur.fetchall()


def choose_or_create_group(conn, prompt="Select group: ") -> int | None:
    """Prompt user to pick an existing group or add a new one."""
    groups = get_all_groups(conn)
    if not groups:
        return None

    print("\nAvailable Groups:")
    for idx, (gid, name) in enumerate(groups, start=1):
        print(f"  {idx}. {name}")
    print("  0. None / Skip")
    print("  N. Create a new group")

    choice = input(prompt).strip()
    if choice == "0" or not choice:
        return None
    if choice.upper() == "N":
        new_name = input("Enter new group name: ").strip()
        if not new_name:
            return None
        with conn.cursor() as cur:
            cur.execute(
                "INSERT INTO groups (name) VALUES (%s) ON CONFLICT (name) DO UPDATE SET name=EXCLUDED.name RETURNING id",
                (new_name.capitalize(),),
            )
            return cur.fetchone()[0]

    try:
        idx_choice = int(choice)
        if 1 <= idx_choice <= len(groups):
            return groups[idx_choice - 1][0]
    except ValueError:
        pass

    # Match by name
    for gid, name in groups:
        if name.lower() == choice.lower():
            return gid
    return None


def print_contacts(rows):
    """Display contacts in a clean, formatted table."""
    if not rows:
        print("\nNo contacts found.")
        return

    print("\n" + "=" * 115)
    print(f"{'ID':<5}{'Full Name':<24}{'Email':<25}{'Birthday':<12}{'Group':<12}{'Phones (Type)':<35}")
    print("-" * 115)

    for row in rows:
        cid = row.get("contact_id") or row.get("id")
        fname = row.get("first_name", "")
        lname = row.get("last_name") or ""
        fullname = f"{fname} {lname}".strip()
        email = row.get("email") or "-"
        bday = str(row.get("birthday") or "-")
        grp = row.get("group_name") or "-"
        phones = row.get("phones_info") or "-"

        print(f"{cid:<5}{fullname:<24}{email:<25}{bday:<12}{grp:<12}{phones:<35}")
    print("=" * 115)


def show_all_contacts():
    """Retrieve and display all contacts with groups and multiple phones."""
    conn = get_db()
    try:
        with conn.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute("""
                SELECT
                    c.id AS contact_id,
                    c.first_name,
                    c.last_name,
                    c.email,
                    c.birthday,
                    g.name AS group_name,
                    COALESCE(
                        STRING_AGG(p.phone || ' (' || p.type || ')', ', ' ORDER BY p.id),
                        'None'
                    ) AS phones_info
                FROM contacts c
                LEFT JOIN groups g ON c.group_id = g.id
                LEFT JOIN phones p ON c.id = p.contact_id
                GROUP BY c.id, c.first_name, c.last_name, c.email, c.birthday, g.name
                ORDER BY c.id;
            """)
            rows = cur.fetchall()
            print_contacts(rows)
    finally:
        conn.close()


def search_contacts():
    """Search contacts by query string across name, email, phones, or group."""
    query = input("\nEnter search text (name, phone, email, or group): ").strip()
    if not query:
        print("Search text cannot be empty.")
        return

    conn = get_db()
    try:
        with conn.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute("""
                SELECT
                    c.id AS contact_id,
                    c.first_name,
                    c.last_name,
                    c.email,
                    c.birthday,
                    g.name AS group_name,
                    COALESCE(
                        STRING_AGG(p.phone || ' (' || p.type || ')', ', ' ORDER BY p.id),
                        'None'
                    ) AS phones_info
                FROM contacts c
                LEFT JOIN groups g ON c.group_id = g.id
                LEFT JOIN phones p ON c.id = p.contact_id
                WHERE c.first_name ILIKE %s
                   OR c.last_name ILIKE %s
                   OR c.email ILIKE %s
                   OR p.phone ILIKE %s
                   OR g.name ILIKE %s
                GROUP BY c.id, c.first_name, c.last_name, c.email, c.birthday, g.name
                ORDER BY c.id;
            """, (f"%{query}%", f"%{query}%", f"%{query}%", f"%{query}%", f"%{query}%"))
            rows = cur.fetchall()
            print_contacts(rows)
    finally:
        conn.close()


def add_contact():
    """Create a new contact with optional group, email, birthday, and multiple phones."""
    print("\n--- Add New Contact ---")
    first_name = input("First name (required): ").strip()
    if not first_name:
        print("First name is required!")
        return

    last_name = input("Last name (optional, press Enter to skip): ").strip() or None

    email = input("Email address (optional): ").strip() or None
    if email and not is_valid_email(email):
        print("Warning: Email format seems invalid. Saving anyway.")

    birthday_str = input("Birthday (YYYY-MM-DD, optional): ").strip()
    birthday = None
    if birthday_str:
        birthday = parse_date(birthday_str)
        if not birthday:
            print("Invalid date format. Expected YYYY-MM-DD. Birthday skipped.")

    conn = get_db()
    try:
        group_id = choose_or_create_group(conn)

        with conn.cursor() as cur:
            cur.execute("""
                INSERT INTO contacts (first_name, last_name, email, birthday, group_id)
                VALUES (%s, %s, %s, %s, %s)
                RETURNING id;
            """, (first_name, last_name, email, birthday, group_id))
            contact_id = cur.fetchone()[0]

            # Adding phone numbers (1-to-many relationship)
            print("\nNow let's add phone numbers for this contact (each can be home, work, or mobile).")
            while True:
                phone = input("Phone number (e.g. +77011234567, or press Enter to finish): ").strip()
                if not phone:
                    break

                if not is_valid_phone(phone):
                    print("Invalid phone format (must have 10-15 digits). Try again.")
                    continue

                phone_type = input("Phone type [home, work, mobile] (default: mobile): ").strip().lower()
                if not phone_type:
                    phone_type = "mobile"
                if phone_type not in VALID_PHONE_TYPES:
                    print(f"Invalid type '{phone_type}'. Choose from {VALID_PHONE_TYPES}. Using 'mobile'.")
                    phone_type = "mobile"

                cur.execute("""
                    INSERT INTO phones (contact_id, phone, type)
                    VALUES (%s, %s, %s);
                """, (contact_id, phone, phone_type))
                print(f"Added {phone_type} phone: {phone}")

        conn.commit()
        print(f"\nContact successfully created with ID {contact_id}!")
    finally:
        conn.close()


def add_phone_to_contact():
    """Add an extra phone number to an existing contact (1-to-many demonstration)."""
    print("\n--- Add Phone Number to Contact ---")
    show_all_contacts()
    contact_id_str = input("\nEnter Contact ID to add a phone to: ").strip()
    if not contact_id_str.isdigit():
        print("Invalid Contact ID.")
        return

    contact_id = int(contact_id_str)
    conn = get_db()
    try:
        with conn.cursor() as cur:
            cur.execute("SELECT first_name, last_name FROM contacts WHERE id = %s", (contact_id,))
            contact = cur.fetchone()
            if not contact:
                print(f"Contact with ID {contact_id} does not exist.")
                return

            print(f"Selected: {contact[0]} {contact[1] or ''}")
            phone = input("New phone number (e.g. +77011234567): ").strip()
            if not is_valid_phone(phone):
                print("Invalid phone format (must have 10-15 digits).")
                return

            phone_type = input("Phone type [home, work, mobile] (default: mobile): ").strip().lower()
            if not phone_type:
                phone_type = "mobile"
            if phone_type not in VALID_PHONE_TYPES:
                print(f"Invalid type. Must be one of {VALID_PHONE_TYPES}.")
                return

            cur.execute("""
                INSERT INTO phones (contact_id, phone, type)
                VALUES (%s, %s, %s);
            """, (contact_id, phone, phone_type))
        conn.commit()
        print(f"Added {phone_type} phone {phone} to contact {contact[0]}!")
    finally:
        conn.close()


def update_contact():
    """Update contact personal info (name, email, birthday, group)."""
    print("\n--- Update Contact Info ---")
    show_all_contacts()
    contact_id_str = input("\nEnter Contact ID to update: ").strip()
    if not contact_id_str.isdigit():
        print("Invalid Contact ID.")
        return

    contact_id = int(contact_id_str)
    conn = get_db()
    try:
        with conn.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute("SELECT * FROM contacts WHERE id = %s", (contact_id,))
            contact = cur.fetchone()
            if not contact:
                print(f"Contact with ID {contact_id} not found.")
                return

            print(f"\nEditing: {contact['first_name']} {contact['last_name'] or ''}")
            print("Leave blank to keep existing value.")

            new_first = input(f"First name [{contact['first_name']}]: ").strip() or contact['first_name']
            new_last = input(f"Last name [{contact['last_name'] or ''}]: ").strip() or contact['last_name']
            new_email = input(f"Email [{contact['email'] or ''}]: ").strip() or contact['email']

            curr_bday = str(contact['birthday'] or '')
            new_bday_str = input(f"Birthday (YYYY-MM-DD) [{curr_bday}]: ").strip()
            new_bday = parse_date(new_bday_str) if new_bday_str else contact['birthday']

            change_group = input("Change contact group? (y/n): ").strip().lower()
            new_group_id = contact['group_id']
            if change_group == "y":
                new_group_id = choose_or_create_group(conn)

            cur.execute("""
                UPDATE contacts
                SET first_name = %s, last_name = %s, email = %s, birthday = %s, group_id = %s
                WHERE id = %s;
            """, (new_first, new_last, new_email, new_bday, new_group_id, contact_id))

        conn.commit()
        print("Contact successfully updated!")
    finally:
        conn.close()


def delete_contact():
    """Delete a contact (demonstrating ON DELETE CASCADE for phones)."""
    print("\n--- Delete Contact ---")
    show_all_contacts()
    contact_id_str = input("\nEnter Contact ID to delete: ").strip()
    if not contact_id_str.isdigit():
        print("Invalid Contact ID.")
        return

    contact_id = int(contact_id_str)
    conn = get_db()
    try:
        with conn.cursor() as cur:
            cur.execute("SELECT first_name, last_name FROM contacts WHERE id = %s", (contact_id,))
            contact = cur.fetchone()
            if not contact:
                print("Contact not found.")
                return

            # Count associated phones
            cur.execute("SELECT COUNT(*) FROM phones WHERE contact_id = %s", (contact_id,))
            phone_count = cur.fetchone()[0]

            confirm = input(
                f"Are you sure you want to delete {contact[0]} {contact[1] or ''} "
                f"and all {phone_count} associated phone(s)? (y/n): "
            ).strip().lower()

            if confirm == "y":
                cur.execute("DELETE FROM contacts WHERE id = %s", (contact_id,))
                conn.commit()
                print("Contact and associated phones deleted successfully (CASCADE).")
            else:
                print("Deletion cancelled.")
    finally:
        conn.close()


def delete_single_phone():
    """Delete a specific phone entry from the phones table."""
    print("\n--- Delete Specific Phone Number ---")
    conn = get_db()
    try:
        with conn.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute("""
                SELECT p.id, c.first_name, c.last_name, p.phone, p.type
                FROM phones p
                JOIN contacts c ON p.contact_id = c.id
                ORDER BY c.id, p.id;
            """)
            phones = cur.fetchall()
            if not phones:
                print("No phone numbers available.")
                return

            print(f"\n{'Phone ID':<10}{'Contact':<25}{'Phone':<20}{'Type':<10}")
            print("-" * 65)
            for p in phones:
                cname = f"{p['first_name']} {p['last_name'] or ''}".strip()
                print(f"{p['id']:<10}{cname:<25}{p['phone']:<20}{p['type']:<10}")

            pid_str = input("\nEnter Phone ID to remove: ").strip()
            if not pid_str.isdigit():
                print("Invalid Phone ID.")
                return

            cur.execute("DELETE FROM phones WHERE id = %s", (int(pid_str),))
        conn.commit()
        print("Phone entry removed.")
    finally:
        conn.close()


def search_by_email():
    """3.2.2 Search contacts by email with partial match (e.g. 'gmail')."""
    pattern = input("\nEnter email or domain to search (e.g. gmail, work.kz): ").strip()
    if not pattern:
        print("Search text cannot be empty.")
        return

    conn = get_db()
    try:
        with conn.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute("SELECT * FROM search_by_email(%s)", (pattern,))
            rows = cur.fetchall()
            print_contacts(rows)
    finally:
        conn.close()


def sort_and_view_contacts():
    """3.2.3 Allow user to sort contacts by: name, birthday, or date added."""
    print("\n--- Sort Contacts ---")
    print("1. Name (A-Z)")
    print("2. Birthday (chronological)")
    print("3. Date Added (newest first)")
    sort_choice = input("Choose sorting criteria (1-3): ").strip()

    sort_map = {
        "1": "name",
        "2": "birthday",
        "3": "date_added",
    }
    sort_by = sort_map.get(sort_choice, "name")

    conn = get_db()
    try:
        with conn.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute("""
                SELECT
                    c.id AS contact_id,
                    c.first_name,
                    c.last_name,
                    c.email,
                    c.birthday,
                    c.created_at,
                    g.name AS group_name,
                    COALESCE(
                        STRING_AGG(p.phone || ' (' || p.type || ')', ', ' ORDER BY p.id),
                        'None'
                    ) AS phones_info
                FROM contacts c
                LEFT JOIN groups g ON c.group_id = g.id
                LEFT JOIN phones p ON c.id = p.contact_id
                GROUP BY c.id, c.first_name, c.last_name, c.email, c.birthday, c.created_at, g.name
                ORDER BY
                    CASE WHEN %s = 'birthday' THEN c.birthday END ASC NULLS LAST,
                    CASE WHEN %s = 'date_added' THEN c.created_at END DESC NULLS LAST,
                    CASE WHEN %s = 'name' THEN c.first_name END ASC,
                    c.id ASC;
            """, (sort_by, sort_by, sort_by))
            rows = cur.fetchall()
            print(f"\nContacts sorted by [{sort_by}]:")
            print_contacts(rows)
    finally:
        conn.close()


def paginated_navigation():
    """3.2.4 Paginated navigation console loop with next / prev / quit."""
    page_size_str = input("\nNumber of contacts per page (default 5): ").strip()
    page_size = int(page_size_str) if page_size_str.isdigit() and int(page_size_str) > 0 else 5

    print("\nSort pages by:")
    print("1. Name (default)")
    print("2. Birthday")
    print("3. Date Added")
    sc = input("Choose sorting (1-3, default 1): ").strip()
    sort_by = {"1": "name", "2": "birthday", "3": "date_added"}.get(sc, "name")

    conn = get_db()
    try:
        with conn.cursor() as cur:
            cur.execute("SELECT COUNT(*) FROM contacts")
            total_records = cur.fetchone()[0]
    finally:
        conn.close()

    if total_records == 0:
        print("\nNo contacts found in database.")
        return

    total_pages = max(1, (total_records + page_size - 1) // page_size)
    page_number = 1

    while True:
        conn = get_db()
        try:
            with conn.cursor(cursor_factory=RealDictCursor) as cur:
                cur.execute(
                    "SELECT * FROM get_contacts_page(%s, %s, %s)",
                    (page_number, page_size, sort_by)
                )
                rows = cur.fetchall()
        finally:
            conn.close()

        print(f"\n==================== Page {page_number} of {total_pages} (Sorted by: {sort_by}) ====================")
        print_contacts(rows)
        print(f"Page {page_number}/{total_pages} | Total contacts: {total_records}")

        command = input("\nNavigate: [next] / [prev] / [quit] (or n/p/q): ").strip().lower()
        if command in ("next", "n"):
            if page_number < total_pages:
                page_number += 1
            else:
                print(">>> You are already on the last page.")
        elif command in ("prev", "p"):
            if page_number > 1:
                page_number -= 1
            else:
                print(">>> You are already on the first page.")
        elif command in ("quit", "q", "exit"):
            print("Exiting pagination.")
            break
        else:
            print(">>> Invalid command. Type 'next', 'prev', or 'quit'.")


def filter_by_group():
    """3.2.1 Filter and view contacts belonging to a selected category."""
    conn = get_db()
    try:
        group_id = choose_or_create_group(conn, prompt="Select group to view: ")
        if group_id is None:
            print("No group selected.")
            return

        with conn.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute("""
                SELECT
                    c.id AS contact_id,
                    c.first_name,
                    c.last_name,
                    c.email,
                    c.birthday,
                    g.name AS group_name,
                    COALESCE(
                        STRING_AGG(p.phone || ' (' || p.type || ')', ', ' ORDER BY p.id),
                        'None'
                    ) AS phones_info
                FROM contacts c
                JOIN groups g ON c.group_id = g.id
                LEFT JOIN phones p ON c.id = p.contact_id
                WHERE c.group_id = %s
                GROUP BY c.id, c.first_name, c.last_name, c.email, c.birthday, g.name
                ORDER BY c.id;
            """, (group_id,))
            rows = cur.fetchall()
            print_contacts(rows)
    finally:
        conn.close()


def import_contacts_csv(filepath=CSV_FILE):
    """Import contacts, groups, and multiple phones from CSV file."""
    if not os.path.exists(filepath):
        print(f"CSV file not found at: {filepath}")
        return

    conn = get_db()
    inserted_contacts = 0
    inserted_phones = 0

    try:
        with open(filepath, "r", encoding="utf-8", newline="") as f:
            reader = csv.DictReader(f)
            with conn.cursor() as cur:
                for row in reader:
                    fname = row.get("first_name", "").strip()
                    if not fname:
                        continue

                    lname = row.get("last_name", "").strip() or None
                    phone = row.get("phone", "").strip()
                    phone_type = (row.get("phone_type", "") or "mobile").strip().lower()
                    if phone_type not in VALID_PHONE_TYPES:
                        phone_type = "mobile"

                    email = row.get("email", "").strip() or None
                    birthday_str = row.get("birthday", "").strip()
                    birthday = parse_date(birthday_str) if birthday_str else None
                    group_name = row.get("group_name", "").strip() or None

                    # Resolve or insert group
                    group_id = None
                    if group_name:
                        cur.execute("SELECT id FROM groups WHERE LOWER(name) = LOWER(%s)", (group_name,))
                        gres = cur.fetchone()
                        if gres:
                            group_id = gres[0]
                        else:
                            cur.execute(
                                "INSERT INTO groups (name) VALUES (%s) RETURNING id",
                                (group_name.capitalize(),)
                            )
                            group_id = cur.fetchone()[0]

                    # Find or insert contact
                    cur.execute("""
                        SELECT id FROM contacts
                        WHERE first_name = %s
                          AND (last_name = %s OR (last_name IS NULL AND %s IS NULL));
                    """, (fname, lname, lname))
                    cres = cur.fetchone()

                    if cres:
                        contact_id = cres[0]
                        # Update details if richer data provided
                        cur.execute("""
                            UPDATE contacts
                            SET email = COALESCE(%s, email),
                                birthday = COALESCE(%s, birthday),
                                group_id = COALESCE(%s, group_id)
                            WHERE id = %s;
                        """, (email, birthday, group_id, contact_id))
                    else:
                        cur.execute("""
                            INSERT INTO contacts (first_name, last_name, email, birthday, group_id)
                            VALUES (%s, %s, %s, %s, %s)
                            RETURNING id;
                        """, (fname, lname, email, birthday, group_id))
                        contact_id = cur.fetchone()[0]
                        inserted_contacts += 1

                    # Add phone if valid and not already added
                    if phone and is_valid_phone(phone):
                        cur.execute("""
                            SELECT 1 FROM phones
                            WHERE contact_id = %s AND phone = %s;
                        """, (contact_id, phone))
                        if not cur.fetchone():
                            cur.execute("""
                                INSERT INTO phones (contact_id, phone, type)
                                VALUES (%s, %s, %s);
                            """, (contact_id, phone, phone_type))
                            inserted_phones += 1

        conn.commit()
        print(f"\nImport completed: {inserted_contacts} new contacts, {inserted_phones} new phones.")
    finally:
        conn.close()


def view_groups():
    """Display all contact groups and count of members in each."""
    conn = get_db()
    try:
        with conn.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute("""
                SELECT g.id, g.name, COUNT(c.id) AS member_count
                FROM groups g
                LEFT JOIN contacts c ON g.id = c.group_id
                GROUP BY g.id, g.name
                ORDER BY g.id;
            """)
            groups = cur.fetchall()

            print("\n" + "=" * 40)
            print(f"{'Group ID':<10}{'Group Name':<20}{'Members':<10}")
            print("-" * 40)
            for g in groups:
                print(f"{g['id']:<10}{g['name']:<20}{g['member_count']:<10}")
            print("=" * 40)
    finally:
        conn.close()


def main():
    """Main application loop."""
    print("\n=======================================================")
    print("      PhoneBook - Extended Contact Model (TSIS 1)")
    print("=======================================================")

    # Initialize tables and procedures on first run
    try:
        init_database()
        print("Database schema and procedures initialized.")
    except Exception as err:
        print("Notice on database init:", err)

    while True:
        print("\n================ PHONEBOOK MENU ================")
        print("--- View & Search (3.2) ---")
        print("1. Show all contacts")
        print("2. Search contacts (by any keyword)")
        print("3. Search by email (partial match, e.g. gmail)")
        print("4. Filter by group (Family, Work, Friend, Other)")
        print("5. Sort contacts (by name, birthday, or date added)")
        print("6. Paginated navigation (next / prev / quit)")
        print("\n--- Manage Contacts (3.1) ---")
        print("7. Add new contact")
        print("8. Add additional phone number to contact")
        print("9. Update contact personal info")
        print("10. Delete a contact (CASCADE deletes phones)")
        print("11. Delete a specific phone number")
        print("12. View all groups")
        print("13. Import contacts from CSV")
        print("0. Exit")

        choice = input("\nChoose an option (0-13): ").strip()

        try:
            if choice == "1":
                show_all_contacts()
            elif choice == "2":
                search_contacts()
            elif choice == "3":
                search_by_email()
            elif choice == "4":
                filter_by_group()
            elif choice == "5":
                sort_and_view_contacts()
            elif choice == "6":
                paginated_navigation()
            elif choice == "7":
                add_contact()
            elif choice == "8":
                add_phone_to_contact()
            elif choice == "9":
                update_contact()
            elif choice == "10":
                delete_contact()
            elif choice == "11":
                delete_single_phone()
            elif choice == "12":
                view_groups()
            elif choice == "13":
                import_contacts_csv()
            elif choice == "0":
                print("\nGoodbye!")
                break
            else:
                print("Invalid option. Please choose between 0 and 13.")
        except psycopg2.Error as err:
            print("\n[Database Error]:", err)
        except Exception as err:
            print("\n[Application Error]:", err)


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\nProgram interrupted. Exiting.")
        sys.exit(0)
