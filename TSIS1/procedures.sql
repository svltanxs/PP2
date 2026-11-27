-- ============================================================
-- Stored Procedures and Functions for Extended Contact Model
-- ============================================================

-- 1. Procedure to add or update a contact with group, email, birthday, and primary phone
CREATE OR REPLACE PROCEDURE upsert_contact_extended(
    p_first_name  VARCHAR,
    p_last_name   VARCHAR,
    p_email       VARCHAR,
    p_birthday    DATE,
    p_group_name  VARCHAR,
    p_phone       VARCHAR,
    p_phone_type  VARCHAR,
    INOUT p_contact_id INT DEFAULT NULL
)
LANGUAGE plpgsql AS $$
DECLARE
    v_group_id INT;
BEGIN
    -- Look up group_id by name if provided
    IF p_group_name IS NOT NULL AND p_group_name <> '' THEN
        SELECT id INTO v_group_id FROM groups WHERE LOWER(name) = LOWER(p_group_name);
        IF v_group_id IS NULL THEN
            INSERT INTO groups (name) VALUES (INITCAP(p_group_name)) RETURNING id INTO v_group_id;
        END IF;
    ELSE
        v_group_id := NULL;
    END IF;

    -- Check if contact already exists by first and last name
    SELECT id INTO p_contact_id FROM contacts
    WHERE first_name = p_first_name
      AND (last_name = p_last_name OR (last_name IS NULL AND p_last_name IS NULL));

    IF p_contact_id IS NOT NULL THEN
        -- Update existing contact details
        UPDATE contacts
        SET email = COALESCE(p_email, email),
            birthday = COALESCE(p_birthday, birthday),
            group_id = COALESCE(v_group_id, group_id)
        WHERE id = p_contact_id;
    ELSE
        -- Insert new contact
        INSERT INTO contacts (first_name, last_name, email, birthday, group_id)
        VALUES (p_first_name, p_last_name, p_email, p_birthday, v_group_id)
        RETURNING id INTO p_contact_id;
    END IF;

    -- If phone provided, add to phones table if not already present
    IF p_phone IS NOT NULL AND p_phone <> '' THEN
        IF NOT EXISTS (
            SELECT 1 FROM phones
            WHERE contact_id = p_contact_id AND phone = p_phone
        ) THEN
            INSERT INTO phones (contact_id, phone, type)
            VALUES (p_contact_id, p_phone, COALESCE(p_phone_type, 'mobile'));
        END IF;
    END IF;
END;
$$;


-- 2. Procedure to add an additional phone to an existing contact
CREATE OR REPLACE PROCEDURE add_phone_to_contact(
    p_contact_id INT,
    p_phone      VARCHAR,
    p_type       VARCHAR
)
LANGUAGE plpgsql AS $$
BEGIN
    IF NOT EXISTS (SELECT 1 FROM contacts WHERE id = p_contact_id) THEN
        RAISE EXCEPTION 'Contact with ID % does not exist.', p_contact_id;
    END IF;

    IF p_type NOT IN ('home', 'work', 'mobile') THEN
        RAISE EXCEPTION 'Phone type must be "home", "work", or "mobile". Received: %', p_type;
    END IF;

    IF NOT EXISTS (
        SELECT 1 FROM phones
        WHERE contact_id = p_contact_id AND phone = p_phone
    ) THEN
        INSERT INTO phones (contact_id, phone, type)
        VALUES (p_contact_id, p_phone, p_type);
    ELSE
        UPDATE phones
        SET type = p_type
        WHERE contact_id = p_contact_id AND phone = p_phone;
    END IF;
END;
$$;


-- 3. Procedure to delete a contact by ID (cascade deletes related phones)
CREATE OR REPLACE PROCEDURE delete_contact(p_contact_id INT)
LANGUAGE plpgsql AS $$
BEGIN
    DELETE FROM contacts WHERE id = p_contact_id;
END;
$$;


-- 4. Procedure to delete a single phone by phone ID
CREATE OR REPLACE PROCEDURE delete_phone(p_phone_id INT)
LANGUAGE plpgsql AS $$
BEGIN
    DELETE FROM phones WHERE id = p_phone_id;
END;
$$;


-- 5. Function to search contacts by keyword across name, email, and phones
CREATE OR REPLACE FUNCTION search_contacts_extended(p_query TEXT)
RETURNS TABLE (
    contact_id   INT,
    first_name   VARCHAR(50),
    last_name    VARCHAR(50),
    email        VARCHAR(100),
    birthday     DATE,
    group_name   VARCHAR(50),
    phones_info  TEXT
)
LANGUAGE plpgsql AS $$
BEGIN
    RETURN QUERY
    SELECT
        c.id,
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
    WHERE c.first_name ILIKE '%' || p_query || '%'
       OR c.last_name ILIKE '%' || p_query || '%'
       OR c.email ILIKE '%' || p_query || '%'
       OR p.phone ILIKE '%' || p_query || '%'
       OR g.name ILIKE '%' || p_query || '%'
    GROUP BY c.id, c.first_name, c.last_name, c.email, c.birthday, g.name
    ORDER BY c.id;
END;
$$;


-- 6. Function to fetch all contacts with formatted phone numbers and group
CREATE OR REPLACE FUNCTION get_all_contacts_extended()
RETURNS TABLE (
    contact_id   INT,
    first_name   VARCHAR(50),
    last_name    VARCHAR(50),
    email        VARCHAR(100),
    birthday     DATE,
    created_at   TIMESTAMP,
    group_name   VARCHAR(50),
    phones_info  TEXT
)
LANGUAGE plpgsql AS $$
BEGIN
    RETURN QUERY
    SELECT
        c.id,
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
    ORDER BY c.id;
END;
$$;


-- 7. Function: Search by email (partial match, e.g. 'gmail')
CREATE OR REPLACE FUNCTION search_by_email(p_email_pattern TEXT)
RETURNS TABLE (
    contact_id   INT,
    first_name   VARCHAR(50),
    last_name    VARCHAR(50),
    email        VARCHAR(100),
    birthday     DATE,
    created_at   TIMESTAMP,
    group_name   VARCHAR(50),
    phones_info  TEXT
)
LANGUAGE plpgsql AS $$
BEGIN
    RETURN QUERY
    SELECT
        c.id,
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
    WHERE c.email ILIKE '%' || p_email_pattern || '%'
    GROUP BY c.id, c.first_name, c.last_name, c.email, c.birthday, c.created_at, g.name
    ORDER BY c.id;
END;
$$;


-- 8. Function: Filter contacts by group name
CREATE OR REPLACE FUNCTION filter_by_group(p_group_name TEXT)
RETURNS TABLE (
    contact_id   INT,
    first_name   VARCHAR(50),
    last_name    VARCHAR(50),
    email        VARCHAR(100),
    birthday     DATE,
    created_at   TIMESTAMP,
    group_name   VARCHAR(50),
    phones_info  TEXT
)
LANGUAGE plpgsql AS $$
BEGIN
    RETURN QUERY
    SELECT
        c.id,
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
    JOIN groups g ON c.group_id = g.id
    LEFT JOIN phones p ON c.id = p.contact_id
    WHERE g.name ILIKE p_group_name
    GROUP BY c.id, c.first_name, c.last_name, c.email, c.birthday, c.created_at, g.name
    ORDER BY c.id;
END;
$$;


-- 9. Function: Paginated contacts with sorting (by name, birthday, or date added)
CREATE OR REPLACE FUNCTION get_contacts_page(
    page_number INT,
    page_size   INT,
    sort_by     TEXT DEFAULT 'name' -- 'name', 'birthday', 'date_added'
)
RETURNS TABLE (
    contact_id   INT,
    first_name   VARCHAR(50),
    last_name    VARCHAR(50),
    email        VARCHAR(100),
    birthday     DATE,
    created_at   TIMESTAMP,
    group_name   VARCHAR(50),
    phones_info  TEXT
)
LANGUAGE plpgsql AS $$
BEGIN
    IF page_number < 1 OR page_size < 1 THEN
        RAISE EXCEPTION 'page_number and page_size must be 1 or greater';
    END IF;

    RETURN QUERY
    SELECT
        c.id,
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
        CASE WHEN LOWER(sort_by) = 'birthday' THEN c.birthday END ASC NULLS LAST,
        CASE WHEN LOWER(sort_by) = 'date_added' THEN c.created_at END DESC NULLS LAST,
        CASE WHEN LOWER(sort_by) NOT IN ('birthday', 'date_added') THEN c.first_name END ASC,
        c.id ASC
    LIMIT page_size
    OFFSET (page_number - 1) * page_size;
END;
$$;
