# Expense Tracker — EECE 439 Assignment 3

A small full-stack expense tracker built with **Python and Django**. Users can create an account, record their expenses, see a dashboard of their spending, and filter their expense history. It runs locally with SQLite and is set up so it can later be moved to Docker and a cloud database such as PostgreSQL.


## Team Members: Group #8
- Ahmad Karnib
- Sidra Smadi
- Sleiman Koumaira
- Theana Mansour

---

## Assignment requirements

| # | Requirement | Where it is in the app |
|---|---|---|
| 1 | **User accounts:** register, login / logout, profile | `/register/`, `/login/`, Logout button in the navbar, `/profile/` |
| 2 | **Expenses:** add, edit, delete, view history | `/add_expense/`, `/edit_expense/<id>/`, `/delete_expense/<id>/` (with a confirmation page), `/expense_history/` |
| 3 | **Categories:** Food, Transport, Bills, Shopping, Entertainment, Other | Category dropdown on the expense form |
| 4 | **Dashboard:** total spending this month, spending by category, recent expenses, monthly summary | `/` (home page after login) |
| 5 | **Filtering:** by category, by date, by amount | Filters card on the Expenses page (category, from / to date, min / max amount, can be combined) |

Each user only sees and changes **their own** expenses. Trying to open someone else's expense returns a 404 page.

---

## Extra features we added

### Design
- Clean, simple interface built with **Bootstrap 5** and **Font Awesome** icons, styled in **Berytus Red (`#840132`)**.
- Works on phones too: the menu collapses and tables scroll sideways.
- Navbar with three items: **Dashboard · Expenses · Profile**. "Expenses" stays highlighted on all expense pages (list, add, edit, delete).
- Amounts are shown in dollars with thousands separators, e.g. `$1,450.00`.

### Live checks on the register page
Problems show up **while filling the form**, not only after pressing Register:
- **Username:** checked as soon as you leave the field ("This username is available." or "A user with that username already exists.").
- **Email:** checked when you leave the field (valid format, and not already used by another account).
- **Password:** each of Django's password rules gets a ✓ or ✗ while you type.
- **Password confirmation:** shows "Passwords match." or "The two passwords don't match." while you type.

The server checks everything again when the form is sent, so invalid data can never be saved.

### Friendlier expense form
- The **description example changes with the category**: Food → "e.g. Lunch", Bills → "e.g. Rent", Shopping → "e.g. Clothes", Transport → "e.g. Taxi to campus", Entertainment → "e.g. Cinema tickets", Other / none → "e.g. Gift".
- Clear error messages, e.g. "Please enter an amount.", "Please choose a category.", "The amount must be more than 0.", "Use at most 2 decimal places, e.g. 12.50".

### Upcoming expenses
An expense dated **after today** is "upcoming":
- It gets a yellow **Upcoming** tag in the lists.
- It is **not counted in the totals** until its date arrives. The dashboard lists upcoming expenses in their own section and shows a small "+ $X upcoming" line under the totals.

---

## How to run

From inside the `website` folder:

**Windows**
```
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
python manage.py migrate
python manage.py runserver
```

**Mac / Linux**
```
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
python3 manage.py migrate
python3 manage.py runserver
```

Then open **http://127.0.0.1:8000/** and register an account.

> Bootstrap and Font Awesome are loaded from a CDN, so an internet connection is needed for the styling.

**Admin page (optional):** `python manage.py createsuperuser`, then go to http://127.0.0.1:8000/admin/

---

## Tests

```
python manage.py test
```

31 automated tests cover:
- Registering, logging in and out, and the profile page
- Login-only pages redirecting to the login page
- Adding, editing and deleting expenses
- Invalid input (negative / zero / text amounts, wrong category, invalid date, empty description, too many decimals)
- Users not being able to see or change other users' expenses
- Dashboard totals, category totals, recent expenses and monthly summary
- Every filter on its own and combined, plus invalid filters
- The live register checks (username, email, password rules)
- Upcoming expenses being kept out of the totals

---

## Pages

| URL | Page |
|---|---|
| `/` | Dashboard |
| `/register/` | Register |
| `/login/` | Login |
| `/profile/` | Profile |
| `/expense_history/` | Expenses list with filters |
| `/add_expense/` | Add Expense |
| `/edit_expense/<id>/` | Edit Expense |
| `/delete_expense/<id>/` | Delete Expense (confirmation page) |
| `/register/check_field/` | Used by the register page to check the username and email live |
| `/register/check_password/` | Used by the register page to check the password rules live |

---

## Database

SQLite is used locally (`db.sqlite3` is created by `migrate`). 
