import sqlite3
from colorama import init, Style, Fore
import json
from datetime import datetime


def log_action(action, isbn, login):
    log_entry = {
        "timestamp" : datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "action" : action,
        "isbn" : isbn,
        "user" : login
    }
    try:
        with open("library_history.json", "r", encoding="utf-8") as file:
            history = json.load(file)
    except (FileNotFoundError, json.JSONDecodeError):
        history = []

    history.append(log_entry)
    with open("library_history.json", "w", encoding="utf-8") as file:
        json.dump(history, file, ensure_ascii=False, indent=4)

def log_action_users(action, login, password):
    log_entry = {
        "timestamp" : datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "action" : action,
        "user" : login,
        "password": password
    }
    try:
        with open("library_history.json", "r", encoding="utf-8") as file:
            history = json.load(file)
    except (FileNotFoundError, json.JSONDecodeError):
        history = []

    history.append(log_entry)
    with open("library_history.json", "w", encoding="utf-8") as file:
        json.dump(history, file, ensure_ascii=False, indent=4)

class User:
    def __init__(self, login, password):
        self.__login = login
        self.__password = password
        self.conn = sqlite3.connect("library.db")
        self.cursor = self.conn.cursor()
        self.create_table()

    def create_table(self):
        self.cursor.execute("CREATE TABLE IF NOT EXISTS Users (id INTEGER PRIMARY KEY, login TEXT UNIQUE, password TEXT, status TEXT)")
        self.cursor.execute("CREATE TABLE IF NOT EXISTS BorrowedBooks (user_login TEXT, isbn TEXT, FOREIGN KEY(user_login) REFERENCES Users(login), FOREIGN KEY(isbn) REFERENCES Books(isbn))")
        self.conn.commit()

    def add_user(self, status):
        self.__status = status
        self.cursor.execute("SElECT * FROM Users WHERE login = ?", (self.__login,))
        record = self.cursor.fetchone()
        if record:
            print(Fore.RED + "\nThis user already exists!\nTry again." + Style.RESET_ALL)
        else:
            self.cursor.execute("INSERT OR IGNORE INTO Users(login, password, status) VALUES (?, ?, ?)", (self.__login, self.__password, self.__status))
            self.conn.commit()
            print(Fore.GREEN + "\nSuccessfully registered." + Style.RESET_ALL)
            log_action_users("add_user", self.__login, self.__password)


class Admin(User):
    def __init__(self, login, password):
        super().__init__(login, password)
        self.__status = "Admin"
        super().add_user(self.__status)

class Member(User):
    def __init__(self, login, password):
        super().__init__(login, password)
        self.__status = "Member"
        super().add_user(self.__status)

class Book:
    def __init__(self, title, author, isbn, is_available):
        self.title = title
        self.author = author
        self.isbn = isbn
        self.is_available = bool(is_available)

    def print_book(self):
        print(f"• Title: {self.title}, Author: {self.author}, ISBN: {self.isbn}, Availability: {self.is_available}")

class DigitalBook:
    def __init__(self, title, author, isbn, download_count):
        self.title = title
        self.author = author
        self.isbn = isbn
        self.download_count = download_count

    def print_book(self):
        print(f"• Title: {self.title}, Author: {self.author}, ISBN: {self.isbn}, Downloads: {self.download_count}")

class Library:
    def __init__(self):
        self.conn = sqlite3.connect("library.db")
        self.cursor = self.conn.cursor()
        self.create_table()
        self.__list_books = self.load_books()
        self.__list_digital_books = self.load_digital_books()

    def create_table(self):
        self.cursor.execute(
            "CREATE TABLE IF NOT EXISTS Books (id INTEGER PRIMARY KEY, title TEXT, author TEXT, isbn TEXT UNIQUE, is_available INTEGER)")
        self.cursor.execute(
            "CREATE TABLE IF NOT EXISTS DigitalBooks (id INTEGER PRIMARY KEY, title TEXT, author TEXT, isbn TEXT UNIQUE, download_count INTEGER DEFAULT 0)")
        self.conn.commit()

    def load_books(self):
        self.cursor.execute("SELECT title, author, isbn, is_available FROM Books")
        books = [Book(title, author, isbn, is_available) for title, author, isbn, is_available in self.cursor.fetchall()]
        return books

    def load_digital_books(self):
        self.cursor.execute("SELECT title, author, isbn, download_count FROM DigitalBooks")
        return [DigitalBook(title, author, isbn, download_count) for title, author, isbn, download_count in self.cursor.fetchall()]

    def add_book(self, title, author, isbn, login):
        self.cursor.execute("SELECT * FROM DigitalBooks WHERE isbn = ?", (isbn,))
        record = self.cursor.fetchone()
        if record:
            print(Fore.RED + "\nDigital Book with this ISBN already exists.")
        else:
            try:
                self.cursor.execute("INSERT INTO Books (title, author, isbn, is_available) VALUES (?, ?, ?, 1)", (title, author, isbn))
                self.conn.commit()
                self.__list_books.append(Book(title, author, isbn, 1))
                print(Fore.GREEN + "\nBook added successfully.")
                log_action("add_book", isbn, login)
            except sqlite3.IntegrityError:
                print(Fore.RED + "\nBook with this ISBN already exists.")

    def add_digital_book(self, title, author, isbn, login):
        self.cursor.execute("SELECT * FROM Books WHERE isbn = ?", (isbn,))
        record = self.cursor.fetchone()
        if record:
            print(Fore.RED + "\nBook with this ISBN already exists.")
        else:
            try:
                self.cursor.execute("INSERT INTO DigitalBooks (title, author, isbn, download_count) VALUES (?, ?, ?, 0)",(title, author, isbn))
                self.conn.commit()
                self.__list_digital_books.append(DigitalBook(title, author, isbn, 0))
                print(Fore.GREEN + "\nDigital Book added successfully.")
                log_action("add_digital_book", isbn, login)
            except sqlite3.IntegrityError:
                print(Fore.RED + "\nDigital Book with this ISBN already exists.")

    def delete_book(self, isbn, login):
        self.cursor.execute("SELECT isbn, is_available FROM Books WHERE isbn=?", (isbn,))
        book = self.cursor.fetchone()
        if book is None:
            self.delete_digital_book(isbn)
        elif book[1] == 0:
            print(Fore.RED + "\nBook with this ISBN is borrowed.")
        else:
            self.cursor.execute("DELETE FROM Books WHERE isbn=?", (isbn,))
            self.conn.commit()
            self.__list_books = self.load_books()
            print(Fore.GREEN + "\nBook deleted successfully.")
            log_action("delete_book", isbn, login)

    def delete_digital_book(self, isbn, login):
        self.cursor.execute("SELECT * FROM DigitalBooks WHERE isbn=?", (isbn,))
        book = self.cursor.fetchone()
        if book is None:
            print(Fore.RED + "\nBook with this ISBN doesn't exist.")
        else:
            self.cursor.execute("DELETE FROM DigitalBooks WHERE isbn=?", (isbn,))
            self.conn.commit()
            self.__list_digital_books = self.load_digital_books()
            print(Fore.GREEN + "\nBook deleted successfully.")
            log_action("delete_digital_book", isbn, login)


    def list_books(self):
        if self.__list_books is None:
            print("Nothing.")
        else:
            for book in self.__list_books:
                book.print_book()

    def list_digital_books(self):
        if not self.__list_digital_books:
            print("No digital books available.")
        else:
            for book in self.__list_digital_books:
                book.print_book()

    def list_books_availability(self, availability):
        count = 0
        for book in self.__list_books:
            if book.is_available == availability:
                book.print_book()
                count += 1

        if count == 0:
            print("Nothing.")

    def borrow_book(self, isbn, member_name):
        self.cursor.execute("SELECT is_available FROM Books WHERE isbn = ?", (isbn,))
        book = self.cursor.fetchone()
        if not book:
            print(Fore.RED + "\nBook not found.")
            return
        if not book[0]:
            print(Fore.RED + "\nBook is already borrowed.")
            return
        self.cursor.execute("UPDATE Books SET is_available = 0 WHERE isbn = ?", (isbn,))
        self.cursor.execute("INSERT INTO BorrowedBooks (user_login, isbn) VALUES (?, ?)", (member_name, isbn))
        self.conn.commit()
        self.__list_books = self.load_books()
        print(Fore.GREEN + f"\n{member_name} borrowed the book.")
        log_action("borrow_book", isbn, member_name)

    def return_book(self, isbn, member_name):
        self.cursor.execute("SELECT * FROM BorrowedBooks WHERE user_login = ? AND isbn = ?", (member_name, isbn))
        record = self.cursor.fetchone()
        if not record:
            print(Fore.RED + "\nYou did not borrow this book.")
            return
        self.cursor.execute("UPDATE Books SET is_available = 1 WHERE isbn = ?", (isbn,))
        self.cursor.execute("DELETE FROM BorrowedBooks WHERE user_login = ? AND isbn = ?", (member_name, isbn))
        self.conn.commit()
        self.__list_books = self.load_books()
        print(Fore.GREEN + "\nBook returned successfully.")
        log_action("return_book", isbn, member_name)

    def download_digital_book(self, isbn, login):
        self.cursor.execute("SELECT title, author, isbn, download_count FROM DigitalBooks WHERE isbn = ?", (isbn,))
        book = self.cursor.fetchone()
        if book:
            new_count = book[3] + 1
            self.cursor.execute("UPDATE DigitalBooks SET download_count = ? WHERE isbn = ?", (new_count, isbn))
            self.conn.commit()
            print(Fore.GREEN + f"\nDownloaded '{book[0]}' successfully. Total downloads: {new_count}")
            self.__list_digital_books = self.load_digital_books()
            log_action("download_digital_book", isbn, login)
        else:
            print(Fore.RED + "\nDigital book not found.")

    def list_usersbooks(self, login):
        self.cursor.execute(
            "SELECT Books.title, Books.author, Books.isbn FROM BorrowedBooks INNER JOIN Books ON BorrowedBooks.isbn = Books.isbn WHERE BorrowedBooks.user_login = ?",
            (login,))
        records = self.cursor.fetchall()
        if not records:
            print(Fore.RED + "\nYou do not have any books borrowed.")
        else:
            print("\nBooks borrowed by", login, ":")
            for title, author, isbn in records:
                print(f"• Title: {title}, Author: {author}, ISBN: {isbn}")

    def list_users(self, status):
        self.cursor.execute("SELECT login FROM Users WHERE status = ?", (status,))
        records = self.cursor.fetchall()
        if not records:
            print(Fore.RED + f"\nWe don't have <status>s yet.")
        else:
            print(f"\nList {status}s:")
            for record in records:
                print(f"• {record[0]}")

    def search_book(self, text):
        self.cursor.execute("SELECT title, author, isbn, is_available FROM Books WHERE title = ? OR author = ?", (text, text))
        records = self.cursor.fetchall()

        if not records:
            print(Fore.RED + "\nBooks are not found in Library.")
        else:
            print("\nResult of search in Library:")
            for record in records:
                title, author, isbn, is_available  = record
                print(f"• Title: {title}, Author: {author}, ISBN: {isbn}, Available: {True if is_available else False}")

        self.cursor.execute("SELECT title, author, isbn, download_count FROM DigitalBooks WHERE title = ? OR author = ?",(text, text))
        records = self.cursor.fetchall()

        if not records:
            print(Fore.RED + "\nBooks are not found in DigitalLibrary.")
        else:
            print("\nResult of search in DigitalLibrary:")
            for record in records:
                title, author, isbn, download_count = record
                print(f"• Title: {title}, Author: {author}, ISBN: {isbn}, Downloads:: {download_count}")



def main():

    try:
        init(autoreset=True)
        library = Library()
        while True:
            print("\n----Welcome to the Library Book Manager----")
            print("1. Login")
            print("2. Register")
            print("3. Exit")
            choice = input("Choose an option: ")
            if choice == "1":
                login = input("Enter your login: ")
                password = input("Enter your password: ")
                conn = sqlite3.connect("library.db")
                cursor = conn.cursor()
                try:
                    cursor.execute("SELECT * FROM Users WHERE login = ? and password = ?", (login, password))
                    record = cursor.fetchone()
                    if not record:
                        print(Fore.RED + "\nLogin or password incorrect.")
                        print(Fore.RED + "Try again.")
                        continue
                    else:
                        status = record[3]
                        print(Fore.GREEN + "\nSuccessfully logged in.")

                except:
                    print(Fore.RED + "\nWe don't have an account yet, crate new account.")
                    break


            elif choice == "2":
                conn = sqlite3.connect("library.db")
                cursor = conn.cursor()
                print("Are you Admin or Member?")
                choice = input("Choose an option (Admin or Member): ")
                if choice == "Admin":
                    login = input("Enter your login: ")
                    password = input("Enter your password: ")
                    Admin(login, password)
                    continue

                elif choice == "Member":
                    login = input("Enter your login: ")
                    password = input("Enter your password: ")
                    Member(login, password)
                    continue


                else:
                    print(Fore.RED + "\nWrong choice.")
                    print(Fore.RED + "Try again.")
                    return

            elif choice == "3":
                print("\nExiting.")
                return

            else:
                print(Fore.RED + "\nWrong choice.")
                print(Fore.RED + "Try again.")
                continue

            if status == "Admin":
                while True:
                    print("\nLibrary Management System for Administration")
                    print("1. List Books")
                    print("2. Add Book")
                    print("3. Delete Book")
                    print("4. List Users")
                    print("5. Information about User's Books")
                    print("6. Exit")
                    choice = input("Choose an option: ")

                    if choice == "1":
                        while True:
                            print("\nChoose filter for books:")
                            print("1. All Books")
                            print("2. Book with Availability: True")
                            print("3. Book with Availability: False")
                            choice = input("Choose an option: ")
                            if choice == "1":
                                print("\nList of all books in library:")
                                library.list_books()
                                library.list_digital_books()
                                break

                            elif choice == "2":
                                print("\nList of books with 'Availability: True' in library:")
                                library.list_books_availability(True)
                                break

                            elif choice == "3":
                                print("\nList of books with 'Availability: False' in library:")
                                library.list_books_availability(False)
                                break

                            else:
                                print(Fore.RED + "\nWrong choice.")
                                print(Fore.RED + "Try again.")


                    elif choice == "2":
                        while True:
                            print("\nChoose a library:")
                            print("1. Library")
                            print("2. Digital Library")
                            choice = input("Choose an option: ")
                            if choice == "1":
                                print("\nWrite information to add book:")
                                isbn = input("Enter ISBN: ")
                                title = input("Enter title: ")
                                author = input("Enter author: ")
                                library.add_book(title, author, isbn, login)
                                break

                            elif choice == "2":
                                print("\nWrite information to add book:")
                                isbn = input("Enter ISBN: ")
                                title = input("Enter title: ")
                                author = input("Enter author: ")
                                library.add_digital_book(title, author, isbn, login)
                                break

                            else:
                                print(Fore.RED + "\nWrong choice.")
                                print(Fore.RED + "Try again.")


                    elif choice == "3":
                        print("\nDeleting book:")
                        isbn = input("Enter ISBN: ")
                        library.delete_book(isbn, login)

                    elif choice == "4":
                        while True:
                            print("\nChoose user's status:")
                            print("1. Admins")
                            print("2. Members ")
                            choice = input("Choose an option: ")
                            if choice == "1":
                                status = "Admin"
                            elif choice == "2":
                                status = "Member"
                            else:
                                print(Fore.RED + "\nWrong choice.")
                                print(Fore.RED + "Try again.")
                                continue

                            library.list_users(status)
                            break

                    elif choice == "5":
                        while True:
                            print("\nInformation about User's Books:")
                            login = input("Enter user's login: ")
                            cursor.execute("SELECT * FROM Users WHERE login = ? AND status = ?", (login, "Member"))
                            records = cursor.fetchall()
                            if not records:
                                print(Fore.RED + "\nNo such user or it's not a member.")
                                print(Fore.RED + "Try again.")
                                continue
                            else:
                                cursor.execute("SELECT Books.title, Books.author, Books.isbn FROM BorrowedBooks INNER JOIN Books ON BorrowedBooks.isbn = Books.isbn WHERE BorrowedBooks.user_login = ?",(login,))
                                records = cursor.fetchall()
                                if not records:
                                    print(Fore.RED + "\nThis member doesn't have any books.")
                                else:
                                    print("\nBooks borrowed by", login, ":")
                                    for title, author, isbn in records:
                                        print(f"• Title: {title}, Author: {author}, ISBN: {isbn}")
                                break


                    elif choice == "6":
                        print("\nExiting.")
                        return

                    else:
                        print(Fore.RED + "\nWrong choice.")

            elif status == "Member":
                while True:
                    print("\nLibrary Management System for Member")
                    print("1. List Books")
                    print("2. Borrow Book")
                    print("3. Return Book")
                    print("4. List My Books")
                    print("5. Search Books")
                    print("6. Download Digital Book")
                    print("7. Exit")
                    choice = input("Choose an option: ")

                    if choice == "1":
                        while True:
                            print("\nChoose filter for books:")
                            print("1. All Books")
                            print("2. Book with Availability: True")
                            print("3. Book with Availability: False")
                            choice = input("Choose an option: ")
                            if choice == "1":
                                print("\nList of all books in library:")
                                library.list_books()
                                library.list_digital_books()
                                break

                            elif choice == "2":
                                print("\nList of books with 'Availability: True' in library:")
                                library.list_books_availability(True)
                                break

                            elif choice == "3":
                                print("\nList of books with 'Availability: False' in library:")
                                library.list_books_availability(False)
                                break

                            else:
                                print(Fore.RED + "\nWrong choice.")
                                print(Fore.RED + "Try again.")



                    elif choice == "2":
                        print("\nBorrow Book in library:")
                        isbn = input("Enter ISBN: ")
                        library.borrow_book(isbn, login)

                    elif choice == "3":
                        print("\nReturn Book in library:")
                        isbn = input("Enter ISBN: ")
                        library.return_book(isbn, login)

                    elif choice == "4":
                        library.list_usersbooks(login)

                    elif choice == "5":
                        print("\nSearch Books in library:")
                        text = input("Enter book title or author: ")
                        library.search_book(text)

                    elif choice == "6":
                        print("\nDownload Digital Book in library:")
                        isbn = input("Enter ISBN: ")
                        library.download_digital_book(isbn, login)

                    elif choice == "7":
                        print("\nExiting.")
                        return

                    else:
                        print(Fore.RED + "\nWrong choice.")

            else:
                print(Fore.RED + "\nWrong choice.")
    except:
        print(Fore.RED + "\n\nSomething went wrong." + Style.RESET_ALL)


if __name__ == "__main__":
    main()