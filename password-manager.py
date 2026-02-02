import os
from os import path

from db import init_db

import sqlite3

import bcrypt
from cryptography.fernet import Fernet

KEY_FILE = 'secret.key'


def load_fernet():
    if not os.path.exists(KEY_FILE):
        key = Fernet.generate_key()
        with open(KEY_FILE, "wb") as f:
            f.write(key)
    else:
        with open(KEY_FILE, "rb") as f:
            key = f.read()

    return Fernet(key)

FERNET = load_fernet()

def hash_password(password):
    return bcrypt.hashpw(password.encode(), bcrypt.gensalt())


def verify_password(password, password_hash):
    return bcrypt.checkpw(password.encode(), password_hash)

def encrypt_site_password(password):
    return FERNET.encrypt(password.encode())


def decrypt_site_password(token):
    return FERNET.decrypt(token).decode()


def create_user(username, password, db):
    conn = db
    cur = conn.cursor()

    pw_hash = hash_password(password)

    cur.execute(
        "INSERT INTO users (username, password_hash) VALUES (?, ?)",
        (username, pw_hash)
    )
    conn.commit()


def get_site(user_id, site_name, db):
    conn = db
    cur = conn.cursor()

    cur.execute("""
        SELECT site_username, site_password
        FROM sites
        WHERE user_id = ? AND website = ?
    """, (user_id, site_name))

    row = cur.fetchone()

    if not row:
        return None

    site_username, enc_pw = row
    return {
        "website": site_name,
        "username": site_username,
        "password": decrypt_site_password(enc_pw)
    }

def add_site(user_id, website, site_username, site_password, db):
    conn = db
    cur = conn.cursor()

    encrypted_pw = encrypt_site_password(site_password)

    cur.execute("""
        INSERT INTO sites (user_id, website, site_username, site_password)
        VALUES (?, ?, ?, ?)
    """, (user_id, website, site_username, encrypted_pw))

    conn.commit()

def delete_site(user_id, website, db):
    conn = db
    cur = conn.cursor()

    cur.execute("""
        DELETE FROM sites
        WHERE user_id = ? AND website = ?
    """, (user_id, website))

    deleted = cur.rowcount  # number of rows affected
    conn.commit()

    return deleted > 0

def update_site_password(user_id, website, new_password, db):
    conn = db
    cur = conn.cursor()

    encrypted_pw = encrypt_site_password(new_password)

    cur.execute("""
        UPDATE sites
        SET site_password = ?
        WHERE user_id = ? AND website = ?
    """, (encrypted_pw, user_id, website))

    updated = cur.rowcount
    conn.commit()

    return updated > 0



def authenticate_user(username, password, db):
    conn = db
    cur = conn.cursor()

    cur.execute(
        "SELECT id, password_hash FROM users WHERE username = ?",
        (username,)
    )

    row = cur.fetchone()

    if not row:
        return None

    user_id, pw_hash = row
    if verify_password(password, pw_hash):
        return user_id
    return None



def main():

    init_db()

    pass_cur = sqlite3.connect('manager.db')


    print("Welcome to Password Manager")
    print("Type Y if you have an account or N if you don't")
    has_account = str(input())
    entered_user = ""
    entered_pass = ""
    if has_account == 'Y':
        entered_user = str(input("Enter your username: "))
        entered_pass = str(input("Enter your password: "))
        user_id = authenticate_user(entered_user, entered_pass, pass_cur)
    if has_account == 'N':
        entered_user = str(input("Enter your username: "))
        entered_pass = str(input("Enter your password: "))
        create_user(entered_user, entered_pass, pass_cur)
        user_id = authenticate_user(entered_user, entered_pass, pass_cur)

    print("Welcome" + str(user_id))
    quit = False

    while quit == False:
        print("What would you like to do:\n"
               "Fetch Password (f):\n"
               "Add Password (a):\n"
               "Delete Password (d):\n"
               "Update Password (u):\n"
               "Quit (q):\n" )
        option = str(input())

        if option == 'f':
            print("Which site do you want the password for?")
            req_site = str(input())
            site = get_site(user_id, req_site, pass_cur)
            print(site)
        elif option == 'a':
            print("What is the site you want to add?")
            site = str(input())
            print("What is the username/email?")
            user = str(input())
            print("What is the password?")
            pw = str(input())
            add_site(user_id, site, user, pw, pass_cur)
        elif option == 'd':
            print("For which site do you want to detele your password from?")
            site = str(input())
            deleted = delete_site(user_id, site, pass_cur)
            if deleted:
                print("Passowrd Deleted!")
            else:
                print("Failed to delete password")
        elif option == 'u':
            print("Which website do you need to update your password for?")
            site = str(input())
            print("What is the new password you would like?")
            pw = str(input())
            update = update_site_password(user_id, site, pw, pass_cur)
            if update:
                print("Password Updated!")
            else:
                print("Password was not updated")
        else:
            print("Closing program")
            quit = True
        
    pass_cur.close()


if __name__ == '__main__':
    main()