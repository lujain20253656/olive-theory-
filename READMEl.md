# Olive Theory — runnable Python adaptation

A local educational adaptation of the accessible Olive Theory Market source, not the original TypeScript project renamed to .py. The storefront uses Python (Flask), Jinja HTML templates, CSS and SQLite. HTML/CSS are necessary browser files; business logic is in .py files.


Source inspected: Olive Theory Market snapshot a6450742, accessed 22 December 2026.
GitHub repository: NOT SUPPLIED. No repository was created or uploaded by this delivery.

## Requirements
Python 3.10 or newer, pip, a browser and internet access for the initial dependency installation. No Node.js, paid service, cloud account or API key is required to run the Python application. SQLite is included with Python.

## Install and run (Windows)
Open a terminal in the extracted folder:

```powershell
py -m venv .venv
.venv\Scripts\activate
python -m pip install -r requirements.txt
python app.py
```

If PowerShell blocks activation, run `.venv\Scripts\python.exe -m pip install -r requirements.txt` and `.venv\Scripts\python.exe app.py` directly.

## Install and run (macOS/Linux)
```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python app.py
```
Open http://127.0.0.1:5000 . Stop with Ctrl+C.

## Store owner account
In the same activated environment, run:
```sh
python -m flask --app app create-admin
```
Enter a new email, display name and password when prompted. There is no shared default administrator password. Public registration always creates a customer, even if the email is admin@olivetheory.com. This intentionally fixes the original source's email-based admin assignment.

## Try the complete demo
1. Browse/search/filter; open The Little Prince.
2. Register a customer using a test email and a password of at least eight characters.
3. Add two copies to the cart. The total is $19.98 for the source seed.
4. Enter a test shipping address. Use ONLY test card 4242 4242 4242 4242, expiry 12/30, CVC 123.
5. View your order; the cart is empty and stock has dropped by two.
6. Create an admin with the local command, sign in, edit products and update the order status.
7. To simulate a declined payment, use 0000 0000 0000 0000. No order or stock change occurs.

## Tests
```sh
python -m unittest discover -s tests -v
```
15 automated tests cover quantity, stock limits, atomic totals, declined payment, checkout stock revalidation, empty carts, validation, isolation, permissions, CSRF, auth protection, search, safe registration and admin CRUD/status.

## Files
- app.py: local launch entry point.
- olive_theory/__init__.py: factory, signing key, request protection and persistence setup.
- olive_theory/database.py: schema and demonstration seed.
- olive_theory/rules.py: pure validation.
- olive_theory/store.py: cart and transactional checkout.
- olive_theory/views.py: HTTP pages and server-side permissions.
- olive_theory/cli.py: explicit admin creation.
- olive_theory/templates/: browser page templates.
- olive_theory/static/style.css: olive/cream styling with locally drawn product labels.
- tests/test_store.py: automated tests.
- requirements.txt: Python dependencies.

## Persistence and reset
The database and session signing key are generated under `instance/` on first launch. They are deliberately excluded from this ZIP and Git. New accounts and orders persist across restarts. To reset the local demonstration, stop the server, back up any needed data, then delete the instance folder and restart.

## Differences and limits
The deployed website and accessible snapshot differ in imagery, headlines and product rows. This adaptation uses the inspected source migration seed (13 demonstration products), not a live database export. Product descriptions are shortened. All visual product panels are CSS labels, not the original product photos. No production accounts, orders, uploaded assets, passwords or secrets are included. Categories are text on products rather than a separate management table. Order-item snapshots are stored but are not expanded on the order-list page. No real payment, email verification, password-reset service, file upload, external integration or automated delivery tracking is implemented. Admins manually set one of Placed, Packed, Shipped, Delivered; this is not a monotonic workflow.

## Before public deployment
Do not expose Flask's development server. Use a production WSGI server, HTTPS, secure cookies, a deployment-managed SECRET_KEY, reviewed hosting/storage/backups and a real payment provider. Do not enter real payment card details. This is a tested local educational project, not a certified production commerce system.

## GitHub handoff
Create an empty repository in your GitHub account, then upload the extracted source (exclude instance/, .venv/ and credentials). Supply the repository URL to replace the visibly marked GitHub field on the report cover. A website URL is not a GitHub repository URL. No upload has been performed.
