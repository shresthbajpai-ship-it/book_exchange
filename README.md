# Community Library & Book Exchange Hub

A full-stack Django web application for peer-to-peer academic book lending, swapping, and discovery.

## Features

- **Dynamic Homepage**: Live Available, Reserved, and Borrowed statistics, featured academic books, recently added listings, subject quick-links, "How It Works", and platform benefits.
- **Searchable Book Catalog**: Search by title, author, ISBN, or description; filter by category, availability status, and exchange type; sort and paginate results.
- **Book Listing Management**: Authenticated users can create, edit, delete, and update availability status (`Available`, `Reserved`, `Borrowed`) with ISBN validation and cover image upload.
- **Book Exchange Request Workflow**: Members can submit `Borrow`, `Swap`, or `Inquiry` requests (with constraints blocking self-requests and duplicate pending requests). Owners can approve or reject incoming requests, automatically updating book status and sharing contact information upon approval.
- **Member Dashboard & Profiles**: Tabbed dashboard for owned books, incoming requests, and sent requests, plus automatic `Profile` creation on registration, avatar upload, bio, and public member profiles.
- **Production & Render Ready**: Configured with WhiteNoise, Gunicorn, `dj-database-url`, `psycopg2-binary`, `render.yaml`, `Procfile`, and `build.sh`.

## Local Setup

```bash
cd book_exchange
python manage.py migrate
python manage.py seed_data
python manage.py runserver
```

### Demo Accounts (from `seed_data`)

- `ananya_cs` / `LibraryPass123!`
- `rohan_math` / `LibraryPass123!`
- `meera_eng` / `LibraryPass123!`

## Running Tests

```bash
python manage.py test
```
