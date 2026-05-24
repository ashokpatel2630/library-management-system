# 📚 Library Management System

A full-featured Library Management System built with **Python**, **Streamlit**, and **SQLite**.

---

## Features

| Feature | Description |
|---|---|
| 📤 Book Issuing | Issue books to members with a 14-day loan period |
| 💰 Fine Calculation | Automatic ₹2/day overdue fine calculation |
| 🔍 Search System | Search by title, author, category, or ISBN |
| 👥 User Management | Add, view, and manage library members |
| 📊 Dashboard | Real-time stats, recent transactions, overdue tracking |
| 🔐 Role-based Auth | Separate admin and member views |

---

## Tech Stack

- **Frontend**: Streamlit (Python)
- **Backend**: Python
- **Database**: SQLite

---

## Setup & Run

### 1. Install dependencies

```bash
pip install -r requirements.txt
```

### 2. Run the app

```bash
streamlit run app.py
```

The app opens at **http://localhost:8501**

---

## Default Login Credentials

| Role | Username | Password |
|---|---|---|
| 🛡 Admin | `admin` | `admin123` |
| 👤 Member | `alice` | `member123` |

---

## Admin Capabilities

- Add, search, and manage the entire book catalog
- Issue books to members
- Process book returns
- View and collect fines
- Add and manage member accounts

## Member Capabilities

- Browse and search books
- Request book issues (via admin)
- Return books
- View personal fine history
- Update own profile/password

---

## Fine Policy

- Loan period: **14 days**
- Fine rate: **₹2 per day** after due date
- Fines are automatically calculated on return
