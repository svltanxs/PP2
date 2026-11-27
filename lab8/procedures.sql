
-- 1. Insert or update a contact

CREATE OR REPLACE PROCEDURE upsert_contact(
    p_first_name VARCHAR(50),
    p_last_name VARCHAR(50),
    p_phone VARCHAR(20)
)
LANGUAGE plpgsql
AS $$
BEGIN
    IF EXISTS (
        SELECT 1
        FROM phonebook
        WHERE first_name = p_first_name
          AND last_name = p_last_name
    ) THEN
        UPDATE phonebook
        SET phone = p_phone
        WHERE first_name = p_first_name
          AND last_name = p_last_name;
    ELSE
        INSERT INTO phonebook(first_name, last_name, phone)
        VALUES (p_first_name, p_last_name, p_phone);
    END IF;
END;
$$;


-- 2. Insert many users

CREATE OR REPLACE PROCEDURE add_many_users(
    new_first_names VARCHAR(50)[],
    new_last_names VARCHAR(50)[],
    new_phones VARCHAR(20)[],
    OUT incorrect_data TEXT[]
)
LANGUAGE plpgsql
AS $$
DECLARE
    i INT;
BEGIN
    incorrect_data := ARRAY[]::TEXT[];

    IF array_length(new_first_names, 1)
       IS DISTINCT FROM array_length(new_last_names, 1)
       OR array_length(new_first_names, 1)
       IS DISTINCT FROM array_length(new_phones, 1) THEN

        RAISE EXCEPTION 'All arrays must have equal length';
    END IF;

    FOR i IN 1..COALESCE(array_length(new_first_names, 1), 0)
    LOOP
        IF new_phones[i] ~ '^\+7[0-9]{10}$' THEN

            INSERT INTO phonebook(first_name, last_name, phone)
            VALUES (
                new_first_names[i],
                new_last_names[i],
                new_phones[i]
            );

        ELSE
            incorrect_data := array_append(
                incorrect_data,
                'Name: ' || new_first_names[i] ||
                ' ' || new_last_names[i] ||
                ', Phone: ' || new_phones[i]
            );
        END IF;
    END LOOP;
END;
$$;


-- 3. Delete contact by name or phone

CREATE OR REPLACE PROCEDURE delete_contact(
    p_first_name VARCHAR(50) DEFAULT NULL,
    p_last_name VARCHAR(50) DEFAULT NULL,
    p_phone VARCHAR(20) DEFAULT NULL
)
LANGUAGE plpgsql
AS $$
BEGIN
    IF p_first_name IS NULL
       AND p_last_name IS NULL
       AND p_phone IS NULL THEN

        RAISE EXCEPTION 'Provide a name or phone';

    ELSIF p_phone IS NOT NULL THEN
        DELETE FROM phonebook
        WHERE phone = p_phone;

    ELSIF p_first_name IS NOT NULL
          AND p_last_name IS NOT NULL THEN
        DELETE FROM phonebook
        WHERE first_name = p_first_name
          AND last_name = p_last_name;

    ELSIF p_first_name IS NOT NULL THEN
        DELETE FROM phonebook
        WHERE first_name = p_first_name;

    ELSE
        DELETE FROM phonebook
        WHERE last_name = p_last_name;
    END IF;
END;
$$;
