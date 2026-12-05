from backend.database.connection import get_db_connection


def find_user(field, value):
    if field not in {"id", "email"}:
        raise ValueError("Invalid lookup field.")

    connection = get_db_connection()
    cursor = connection.cursor(dictionary=True)

    try:
        cursor.execute(
            f"SELECT * FROM users WHERE {field} = %s",
            (value,)
        )
        return cursor.fetchone()
    finally:
        cursor.close()
        connection.close()


def get_user_by_email(email):
    return find_user("email", email.strip().lower())


def get_user_by_id(user_id):
    return find_user("id", user_id)


def create_user(full_name, email, password_hash, role="Analyst"):
    if role not in {"Admin", "Analyst"}:
        raise ValueError("Invalid user role.")

    connection = get_db_connection()
    cursor = connection.cursor()

    try:
        cursor.execute(
            """
            INSERT INTO users
                (full_name, email, password_hash, role)
            VALUES (%s, %s, %s, %s)
            """,
            (
                full_name.strip(),
                email.strip().lower(),
                password_hash,
                role
            )
        )

        user_id = cursor.lastrowid
        connection.commit()
        return user_id

    except Exception:
        connection.rollback()
        raise

    finally:
        cursor.close()
        connection.close()


def list_users():
    connection = get_db_connection()
    cursor = connection.cursor(dictionary=True)

    try:
        cursor.execute("""
            SELECT id, full_name, email, role,
                   is_active, created_at
            FROM users
            ORDER BY id DESC
        """)
        return cursor.fetchall()
    finally:
        cursor.close()
        connection.close()


def update_user_status(user_id, is_active):
    connection = get_db_connection()
    cursor = connection.cursor()

    try:
        cursor.execute("""
            UPDATE users
            SET is_active = %s,
                token_version = token_version + 1
            WHERE id = %s AND role = 'Analyst'
        """, (is_active, user_id))

        connection.commit()
        return cursor.rowcount > 0

    except Exception:
        connection.rollback()
        raise

    finally:
        cursor.close()
        connection.close()


def update_user_password(user_id, password_hash):
    connection = get_db_connection()
    cursor = connection.cursor()

    try:
        cursor.execute("""
            UPDATE users
            SET password_hash = %s,
                token_version = token_version + 1
            WHERE id = %s AND role = 'Analyst'
        """, (password_hash, user_id))

        connection.commit()
        return cursor.rowcount > 0

    except Exception:
        connection.rollback()
        raise

    finally:
        cursor.close()
        connection.close()


def revoke_user_sessions(user_id, token_version):
    connection = get_db_connection()
    cursor = connection.cursor()

    try:
        cursor.execute("""
            UPDATE users
            SET token_version = token_version + 1
            WHERE id = %s
              AND token_version = %s
        """, (user_id, token_version))

        connection.commit()
        return cursor.rowcount > 0

    except Exception:
        connection.rollback()
        raise

    finally:
        cursor.close()
        connection.close()
