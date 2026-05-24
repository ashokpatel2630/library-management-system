import streamlit as st
import sqlite3
import pandas as pd
from datetime import datetime, date, timedelta
import hashlib

# ─────────────────────────────────────────────────────────────
#  DATABASE
# ─────────────────────────────────────────────────────────────
DB_PATH = "library.db"

def get_conn():
    return sqlite3.connect(DB_PATH, check_same_thread=False)

def init_db():
    conn = get_conn(); c = conn.cursor()
    c.executescript("""
    CREATE TABLE IF NOT EXISTS users (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        username TEXT UNIQUE NOT NULL,
        password TEXT NOT NULL,
        role TEXT NOT NULL DEFAULT 'member',
        name TEXT, email TEXT, phone TEXT,
        created_at TEXT DEFAULT CURRENT_TIMESTAMP,
        active INTEGER DEFAULT 1
    );
    CREATE TABLE IF NOT EXISTS books (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        isbn TEXT UNIQUE,
        title TEXT NOT NULL,
        author TEXT NOT NULL,
        category TEXT, publisher TEXT, year INTEGER,
        total_copies INTEGER DEFAULT 1,
        available INTEGER DEFAULT 1,
        added_at TEXT DEFAULT CURRENT_TIMESTAMP
    );
    CREATE TABLE IF NOT EXISTS issues (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        book_id INTEGER NOT NULL, user_id INTEGER NOT NULL,
        issue_date TEXT NOT NULL, due_date TEXT NOT NULL,
        return_date TEXT, fine REAL DEFAULT 0,
        fine_paid INTEGER DEFAULT 0, status TEXT DEFAULT 'issued',
        FOREIGN KEY(book_id) REFERENCES books(id),
        FOREIGN KEY(user_id) REFERENCES users(id)
    );
    """)
    admin_pass = hashlib.sha256("admin123".encode()).hexdigest()
    c.execute("INSERT OR IGNORE INTO users (username,password,role,name,email) VALUES (?,?,?,?,?)",
              ("admin", admin_pass, "admin", "Administrator", "admin@library.com"))
    member_pass = hashlib.sha256("member123".encode()).hexdigest()
    c.execute("INSERT OR IGNORE INTO users (username,password,role,name,email) VALUES (?,?,?,?,?)",
              ("alice", member_pass, "member", "Alice Johnson", "alice@example.com"))
    books = [
        ("978-0-06-112008-4","To Kill a Mockingbird","Harper Lee","Fiction","J.B. Lippincott",1960,3,3),
        ("978-0-7432-7356-5","1984","George Orwell","Dystopian","Secker & Warburg",1949,2,2),
        ("978-0-14-028329-7","The Great Gatsby","F. Scott Fitzgerald","Fiction","Scribner",1925,2,2),
        ("978-0-316-76948-0","The Catcher in the Rye","J.D. Salinger","Fiction","Little Brown",1951,1,1),
        ("978-0-06-093546-9","Sapiens","Yuval Noah Harari","Non-Fiction","Harper",2011,3,3),
        ("978-1-59474-488-9","Thinking Fast and Slow","Daniel Kahneman","Psychology","Farrar",2011,2,2),
        ("978-0-385-49081-5","The Da Vinci Code","Dan Brown","Thriller","Doubleday",2003,2,2),
        ("978-0-14-303943-3","Harry Potter and the Philosopher's Stone","J.K. Rowling","Fantasy","Bloomsbury",1997,4,4),
    ]
    c.executemany("INSERT OR IGNORE INTO books (isbn,title,author,category,publisher,year,total_copies,available) VALUES (?,?,?,?,?,?,?,?)", books)
    conn.commit(); conn.close()

def hash_pw(pw): return hashlib.sha256(pw.encode()).hexdigest()

def login(username, password):
    conn = get_conn()
    row = conn.execute(
        "SELECT id,username,role,name FROM users WHERE username=? AND password=? AND active=1",
        (username, hash_pw(password))
    ).fetchone()
    conn.close(); return row

FINE_PER_DAY = 2.0
LOAN_DAYS = 14

def calc_fine(due_date_str, return_date_str=None):
    due = datetime.strptime(due_date_str, "%Y-%m-%d").date()
    ret = datetime.strptime(return_date_str, "%Y-%m-%d").date() if return_date_str else date.today()
    return round(max(0, (ret - due).days * FINE_PER_DAY), 2)

# ─────────────────────────────────────────────────────────────
#  GLOBAL CSS — Espresso & Gold luxury theme
# ─────────────────────────────────────────────────────────────
CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Cormorant+Garamond:wght@400;600;700&family=Outfit:wght@300;400;500;600&display=swap');

:root {
  --gold:    #C9A84C;
  --gold2:   #E8C96A;
  --espresso:#1A0F00;
  --brown:   #2C1A09;
  --panel:   #211408;
  --card:    #2A1B0D;
  --border:  #4A3420;
  --text:    #F0E6D3;
  --muted:   #9A8070;
  --cream:   #F5EDD8;
  --danger:  #C0392B;
  --success: #27AE60;
  --warn:    #E67E22;
}

/* ── ROOT RESET ── */
html, body, [class*="css"], .main, .block-container {
  background-color: var(--espresso) !important;
  color: var(--text) !important;
  font-family: 'Outfit', sans-serif !important;
}
.block-container { padding: 2rem 2.5rem 4rem !important; max-width: 1200px; }

/* hide default streamlit chrome */
#MainMenu, footer, header { visibility: hidden; }
[data-testid="stDecoration"] { display:none; }
[data-testid="collapsedControl"] { color: var(--gold) !important; }

/* ── SIDEBAR ── */
[data-testid="stSidebar"] {
  background: linear-gradient(180deg, #100900 0%, #1A0F00 60%, #100900 100%) !important;
  border-right: 1px solid var(--border) !important;
}
[data-testid="stSidebar"] > div { padding-top: 0 !important; }
[data-testid="stSidebarNav"] { display: none; }

/* ── BUTTONS ── */
.stButton > button {
  background: transparent !important;
  border: 1px solid var(--border) !important;
  color: var(--muted) !important;
  border-radius: 6px !important;
  font-family: 'Outfit', sans-serif !important;
  font-size: 0.82rem !important;
  font-weight: 500 !important;
  letter-spacing: 0.04em !important;
  padding: 9px 14px !important;
  transition: all 0.2s ease !important;
  text-align: left !important;
}
.stButton > button:hover {
  border-color: var(--gold) !important;
  color: var(--gold) !important;
  background: rgba(201,168,76,0.07) !important;
}

/* Primary action buttons */
.stButton > button[kind="primary"] {
  background: linear-gradient(135deg, #B8922A, #C9A84C) !important;
  border: none !important;
  color: #1A0F00 !important;
  font-weight: 600 !important;
  letter-spacing: 0.06em !important;
  text-transform: uppercase !important;
  font-size: 0.78rem !important;
  border-radius: 4px !important;
}
.stButton > button[kind="primary"]:hover {
  background: linear-gradient(135deg, #C9A84C, #E8C96A) !important;
  box-shadow: 0 4px 20px rgba(201,168,76,0.3) !important;
  transform: translateY(-1px) !important;
}

/* ── INPUTS ── */
.stTextInput > div > div > input,
.stSelectbox > div > div,
.stNumberInput > div > div > input {
  background: var(--brown) !important;
  border: 1px solid var(--border) !important;
  border-radius: 6px !important;
  color: var(--text) !important;
  font-family: 'Outfit', sans-serif !important;
}
.stTextInput > div > div > input:focus,
.stSelectbox > div > div:focus {
  border-color: var(--gold) !important;
  box-shadow: 0 0 0 2px rgba(201,168,76,0.15) !important;
}
label, .stSelectbox label, .stTextInput label { color: var(--muted) !important; font-size: 0.78rem !important; letter-spacing: 0.06em !important; text-transform: uppercase !important; }

/* ── TABS ── */
[data-testid="stTabs"] [role="tablist"] {
  border-bottom: 1px solid var(--border) !important;
  gap: 0 !important;
}
[data-testid="stTabs"] [role="tab"] {
  background: transparent !important;
  color: var(--muted) !important;
  border: none !important;
  border-bottom: 2px solid transparent !important;
  border-radius: 0 !important;
  font-family: 'Outfit', sans-serif !important;
  font-size: 0.8rem !important;
  letter-spacing: 0.08em !important;
  text-transform: uppercase !important;
  padding: 10px 20px !important;
  transition: all 0.2s !important;
}
[data-testid="stTabs"] [role="tab"][aria-selected="true"] {
  color: var(--gold) !important;
  border-bottom-color: var(--gold) !important;
}
[data-testid="stTabs"] [role="tab"]:hover { color: var(--gold2) !important; }

/* ── DATAFRAME ── */
[data-testid="stDataFrame"] {
  border: 1px solid var(--border) !important;
  border-radius: 10px !important;
  overflow: hidden !important;
}
[data-testid="stDataFrame"] * { font-family: 'Outfit', sans-serif !important; }

/* ── METRIC ── */
[data-testid="stMetric"] {
  background: var(--card) !important;
  border: 1px solid var(--border) !important;
  border-radius: 10px !important;
  padding: 16px !important;
}
[data-testid="stMetricLabel"] { color: var(--muted) !important; font-size: 0.72rem !important; letter-spacing: 0.08em !important; text-transform: uppercase !important; }
[data-testid="stMetricValue"] { color: var(--cream) !important; font-size: 1.6rem !important; font-weight: 600 !important; }

/* ── DIVIDER ── */
hr { border-color: var(--border) !important; margin: 1.5rem 0 !important; }

/* ── ALERTS ── */
.stAlert { border-radius: 8px !important; border-left-width: 3px !important; }
[data-testid="stInfo"]    { background: rgba(201,168,76,0.08) !important; border-left-color: var(--gold) !important; color: var(--cream) !important; }
[data-testid="stSuccess"] { background: rgba(39,174,96,0.08) !important;  border-left-color: var(--success) !important; color: var(--cream) !important; }
[data-testid="stWarning"] { background: rgba(230,126,34,0.10) !important; border-left-color: var(--warn) !important; color: var(--cream) !important; }
[data-testid="stError"]   { background: rgba(192,57,43,0.10) !important;  border-left-color: var(--danger) !important; color: var(--cream) !important; }

/* ── SCROLLBAR ── */
::-webkit-scrollbar { width: 5px; height: 5px; }
::-webkit-scrollbar-track { background: var(--espresso); }
::-webkit-scrollbar-thumb { background: var(--border); border-radius: 3px; }
::-webkit-scrollbar-thumb:hover { background: var(--gold); }

/* ── FORM ── */
[data-testid="stForm"] {
  background: var(--panel) !important;
  border: 1px solid var(--border) !important;
  border-radius: 12px !important;
  padding: 1.5rem !important;
}

/* selectbox dropdown */
[data-baseweb="popover"] { background: var(--brown) !important; border: 1px solid var(--border) !important; }
[data-baseweb="menu"] li:hover { background: rgba(201,168,76,0.12) !important; }
</style>
"""

# ─────────────────────────────────────────────────────────────
#  REUSABLE UI COMPONENTS
# ─────────────────────────────────────────────────────────────

def stat_card(label, value, icon, accent="#C9A84C", sub=None):
    sub_html = f'<div style="font-size:0.72rem;color:#9A8070;margin-top:4px">{sub}</div>' if sub else ""
    st.markdown(f"""
    <div style="background:#2A1B0D;border:1px solid #4A3420;border-top:3px solid {accent};
                border-radius:10px;padding:20px 22px;height:100%;position:relative;overflow:hidden;">
      <div style="position:absolute;right:18px;top:14px;font-size:2rem;opacity:0.15">{icon}</div>
      <div style="font-size:0.68rem;color:#9A8070;letter-spacing:0.1em;text-transform:uppercase;font-weight:500">{label}</div>
      <div style="font-size:2.1rem;font-weight:600;color:#F5EDD8;margin-top:6px;font-family:'Outfit',sans-serif;line-height:1">{value}</div>
      {sub_html}
    </div>""", unsafe_allow_html=True)

def page_header(title, subtitle=None):
    sub_html = f'<div style="font-size:0.9rem;color:#9A8070;margin-top:4px;font-family:Outfit,sans-serif;font-weight:300">{subtitle}</div>' if subtitle else ""
    st.markdown(f"""
    <div style="border-bottom:1px solid #4A3420;padding-bottom:18px;margin-bottom:28px">
      <div style="font-size:0.68rem;color:#C9A84C;letter-spacing:0.16em;text-transform:uppercase;margin-bottom:6px">
        ◆ &nbsp; Arcana Library System
      </div>
      <h1 style="font-family:'Cormorant Garamond',serif;font-size:2.6rem;color:#F5EDD8;margin:0;font-weight:700;line-height:1">{title}</h1>
      {sub_html}
    </div>""", unsafe_allow_html=True)

def gold_badge(text, color="#C9A84C"):
    return f'<span style="background:rgba(201,168,76,0.15);color:{color};border:1px solid {color}40;border-radius:4px;padding:2px 8px;font-size:0.72rem;letter-spacing:0.06em;font-weight:500">{text}</span>'

def section_label(text):
    st.markdown(f'<div style="font-size:0.68rem;color:#9A8070;letter-spacing:0.12em;text-transform:uppercase;margin:24px 0 10px;font-weight:500">— &nbsp;{text}</div>', unsafe_allow_html=True)

# ─────────────────────────────────────────────────────────────
#  PAGES
# ─────────────────────────────────────────────────────────────

def page_dashboard():
    conn = get_conn()
    role = st.session_state.role

    total_books = conn.execute("SELECT SUM(total_copies) FROM books").fetchone()[0] or 0
    avail_books = conn.execute("SELECT SUM(available) FROM books").fetchone()[0] or 0
    issued_now  = conn.execute("SELECT COUNT(*) FROM issues WHERE status='issued'").fetchone()[0]
    total_users = conn.execute("SELECT COUNT(*) FROM users WHERE role='member'").fetchone()[0]
    overdue_cnt = conn.execute("SELECT COUNT(*) FROM issues WHERE status='issued' AND due_date < date('now')").fetchone()[0]
    total_fine  = conn.execute("SELECT COALESCE(SUM(fine),0) FROM issues WHERE fine_paid=0").fetchone()[0]

    page_header("Dashboard", f"Welcome back, {st.session_state.name.split()[0]}. Here's today's overview.")

    # Stat grid
    cols = st.columns(3)
    with cols[0]:
        stat_card("Total Volumes", total_books, "📚", "#C9A84C", f"{avail_books} available now")
    with cols[1]:
        stat_card("Active Issues", issued_now, "📤", "#E8C96A", f"{total_users} registered members")
    with cols[2]:
        if overdue_cnt > 0:
            stat_card("Overdue Books", overdue_cnt, "⚠️", "#C0392B", f"₹{total_fine:.2f} in unpaid fines" if role=="admin" else "Action required")
        else:
            stat_card("Overdue Books", "None", "✅", "#27AE60", "All books returned on time")

    st.markdown("<br>", unsafe_allow_html=True)

    if role == "admin":
        section_label("Recent Transactions")
        rows = conn.execute("""
            SELECT b.title, u.name, i.issue_date, i.due_date,
                   COALESCE(i.return_date,'—'), i.status, i.fine
            FROM issues i JOIN books b ON b.id=i.book_id JOIN users u ON u.id=i.user_id
            ORDER BY i.id DESC LIMIT 12
        """).fetchall()
        if rows:
            df = pd.DataFrame(rows, columns=["Book","Member","Issued","Due","Returned","Status","Fine ₹"])
            st.dataframe(df, use_container_width=True, hide_index=True,
                         column_config={
                             "Status": st.column_config.TextColumn("Status"),
                             "Fine ₹": st.column_config.NumberColumn("Fine ₹", format="₹%.2f")
                         })
        else:
            st.info("No transactions yet.")

        # Category breakdown
        section_label("Collection by Category")
        cat_rows = conn.execute("""
            SELECT category, COUNT(*) as titles, SUM(total_copies) as copies
            FROM books WHERE category IS NOT NULL GROUP BY category ORDER BY copies DESC
        """).fetchall()
        if cat_rows:
            df2 = pd.DataFrame(cat_rows, columns=["Category","Titles","Copies"])
            st.dataframe(df2, use_container_width=True, hide_index=True)
    else:
        section_label("My Current Books")
        rows = conn.execute("""
            SELECT b.title, b.author, i.issue_date, i.due_date,
                   CASE WHEN i.due_date < date('now') THEN '⚠ Overdue' ELSE '✓ Active' END,
                   i.fine
            FROM issues i JOIN books b ON b.id=i.book_id
            WHERE i.user_id=? AND i.status='issued' ORDER BY i.due_date
        """, (st.session_state.user_id,)).fetchall()
        if rows:
            df = pd.DataFrame(rows, columns=["Title","Author","Issued","Due","Status","Fine ₹"])
            st.dataframe(df, use_container_width=True, hide_index=True)
        else:
            st.info("You have no books currently checked out.")

    conn.close()


def page_books():
    conn = get_conn()
    role = st.session_state.role
    page_header("Book Catalogue", "Browse, search, and manage the library collection.")

    if role == "admin":
        tab1, tab2 = st.tabs(["Browse Collection", "Add New Book"])
    else:
        tabs = st.tabs(["Browse Collection"])
        tab1 = tabs[0]; tab2 = None

    with tab1:
        search = st.text_input("", placeholder="🔍  Search title, author, category, or ISBN …")
        rows = conn.execute("""
            SELECT isbn, title, author, category, year, total_copies, available
            FROM books
            WHERE title LIKE ? OR author LIKE ? OR category LIKE ? OR isbn LIKE ?
            ORDER BY title
        """, [f"%{search}%"]*4).fetchall()

        if rows:
            section_label(f"{len(rows)} volume{'s' if len(rows)!=1 else ''} found")
            df = pd.DataFrame(rows, columns=["ISBN","Title","Author","Category","Year","Total","Available"])
            st.dataframe(df, use_container_width=True, hide_index=True,
                         column_config={
                             "Available": st.column_config.ProgressColumn(
                                 "Available", min_value=0, max_value=10, format="%d"
                             )
                         })
        else:
            st.warning("No books matched your search.")

    if tab2:
        with tab2:
            with st.form("add_book"):
                section_label("Book Details")
                c1, c2 = st.columns(2)
                title  = c1.text_input("Title *")
                author = c2.text_input("Author *")
                isbn   = c1.text_input("ISBN")
                cat    = c2.text_input("Category")
                pub    = c1.text_input("Publisher")
                year   = c2.number_input("Year", 1000, 2100, 2024)
                copies = st.number_input("Number of Copies", 1, 100, 1)
                sub    = st.form_submit_button("Add to Collection", use_container_width=True, type="primary")
                if sub:
                    if not title or not author:
                        st.error("Title and Author are required.")
                    else:
                        try:
                            conn.execute(
                                "INSERT INTO books (isbn,title,author,category,publisher,year,total_copies,available) VALUES (?,?,?,?,?,?,?,?)",
                                (isbn or None, title, author, cat, pub, year, copies, copies)
                            )
                            conn.commit()
                            st.success(f"'{title}' has been added to the collection.")
                        except sqlite3.IntegrityError:
                            st.error("A book with this ISBN already exists.")
    conn.close()


def page_issue_return():
    conn = get_conn()
    role = st.session_state.role
    page_header("Issue & Return", "Check books in and out of the collection.")

    tab_issue, tab_return = st.tabs(["Issue a Book", "Process Return"])

    with tab_issue:
        if role == "admin":
            members = conn.execute("SELECT id,name,username FROM users WHERE role='member' AND active=1").fetchall()
            member_opts = {f"{r[1]}  ·  @{r[2]}": r[0] for r in members}
            sel_member = st.selectbox("Member", list(member_opts.keys()))
            user_id = member_opts[sel_member]
        else:
            user_id = st.session_state.user_id

        books_avail = conn.execute("SELECT id,title,author,category FROM books WHERE available > 0 ORDER BY title").fetchall()
        book_opts = {f"{r[1]}  —  {r[2]}  [{r[3]}]": r[0] for r in books_avail}

        if not book_opts:
            st.warning("No books are currently available for issue.")
        else:
            sel_book = st.selectbox("Select Book", list(book_opts.keys()))
            book_id  = book_opts[sel_book]
            issue_d  = date.today()
            due_d    = issue_d + timedelta(days=LOAN_DAYS)

            st.markdown(f"""
            <div style="background:#2A1B0D;border:1px solid #4A3420;border-left:3px solid #C9A84C;
                        border-radius:8px;padding:14px 18px;margin:12px 0;font-size:0.85rem;color:#F0E6D3">
              📅 &nbsp; Issue Date: <strong>{issue_d}</strong> &nbsp;→&nbsp; Due: <strong>{due_d}</strong>
              &nbsp; <span style="color:#9A8070">(14-day loan period)</span>
            </div>""", unsafe_allow_html=True)

            already = conn.execute(
                "SELECT id FROM issues WHERE user_id=? AND book_id=? AND status='issued'",
                (user_id, book_id)
            ).fetchone()

            if already:
                st.warning("This member already has this book issued.")
            elif st.button("Issue Book", use_container_width=True, type="primary"):
                conn.execute("INSERT INTO issues (book_id,user_id,issue_date,due_date) VALUES (?,?,?,?)",
                             (book_id, user_id, str(issue_d), str(due_d)))
                conn.execute("UPDATE books SET available=available-1 WHERE id=?", (book_id,))
                conn.commit()
                st.success("Book issued successfully.")
                st.balloons()

    with tab_return:
        if role == "admin":
            issued = conn.execute("""
                SELECT i.id, b.title, u.name, i.issue_date, i.due_date
                FROM issues i JOIN books b ON b.id=i.book_id JOIN users u ON u.id=i.user_id
                WHERE i.status='issued' ORDER BY i.due_date
            """).fetchall()
        else:
            issued = conn.execute("""
                SELECT i.id, b.title, u.name, i.issue_date, i.due_date
                FROM issues i JOIN books b ON b.id=i.book_id JOIN users u ON u.id=i.user_id
                WHERE i.status='issued' AND i.user_id=? ORDER BY i.due_date
            """, (st.session_state.user_id,)).fetchall()

        if not issued:
            st.info("No books currently out for return.")
        else:
            opts = {f"#{r[0]}  ·  {r[1]}  ·  {r[2]}  (due {r[4]})": r for r in issued}
            sel  = st.selectbox("Select Issue Record", list(opts.keys()))
            rec  = opts[sel]
            ret_date = date.today()
            fine_amt = calc_fine(rec[4], str(ret_date))

            col1, col2 = st.columns(2)
            col1.metric("Return Date", str(ret_date))
            col2.metric("Fine Due", f"₹{fine_amt:.2f}", delta="Overdue" if fine_amt > 0 else "On time")

            if st.button("Process Return", use_container_width=True, type="primary"):
                book_id = conn.execute("SELECT book_id FROM issues WHERE id=?", (rec[0],)).fetchone()[0]
                conn.execute("UPDATE issues SET status='returned',return_date=?,fine=? WHERE id=?",
                             (str(ret_date), fine_amt, rec[0]))
                conn.execute("UPDATE books SET available=available+1 WHERE id=?", (book_id,))
                conn.commit()
                st.success(f"Return processed. Fine: ₹{fine_amt:.2f}")
                if fine_amt > 0:
                    st.warning(f"Member owes ₹{fine_amt:.2f} in late return fees.")
    conn.close()


def page_fines():
    conn = get_conn()
    role = st.session_state.role
    page_header("Fine Ledger", "Track and collect overdue fees.")

    if role == "admin":
        live = conn.execute("""
            SELECT i.id, u.name, b.title, i.due_date, i.fine_paid
            FROM issues i JOIN users u ON u.id=i.user_id JOIN books b ON b.id=i.book_id
            WHERE i.status='issued' AND i.due_date < date('now')
        """).fetchall()
        if live:
            section_label("Currently Overdue — Live Fines")
            live_data = [[r[1], r[2], r[3], f"₹{calc_fine(r[3]):.2f}", "Paid" if r[4] else "Unpaid"] for r in live]
            df = pd.DataFrame(live_data, columns=["Member","Book","Due Date","Accrued Fine","Payment"])
            st.dataframe(df, use_container_width=True, hide_index=True)

        rows = conn.execute("""
            SELECT i.id, u.name, b.title, i.due_date, i.return_date, i.fine, i.fine_paid
            FROM issues i JOIN users u ON u.id=i.user_id JOIN books b ON b.id=i.book_id
            WHERE i.fine > 0 ORDER BY i.fine_paid, i.fine DESC
        """).fetchall()

        if rows:
            section_label("All Fine Records")
            df_data = [[r[1], r[2], r[3], r[4] or "—", f"₹{r[5]:.2f}", "✓ Paid" if r[6] else "✗ Unpaid"] for r in rows]
            df = pd.DataFrame(df_data, columns=["Member","Book","Due","Returned","Fine","Payment"])
            st.dataframe(df, use_container_width=True, hide_index=True)

            section_label("Collect Payment")
            unpaid = [(r[0], r[1], r[2], r[5]) for r in rows if not r[6]]
            if unpaid:
                opts = {f"#{r[0]}  ·  {r[1]}  ·  {r[2]}  ·  ₹{r[3]:.2f}": r[0] for r in unpaid}
                sel = st.selectbox("Select Fine Record", list(opts.keys()))
                if st.button("Mark as Paid", type="primary"):
                    conn.execute("UPDATE issues SET fine_paid=1 WHERE id=?", (opts[sel],))
                    conn.commit()
                    st.success("Fine marked as paid.")
                    st.rerun()
            else:
                st.success("All fines have been settled.")
        else:
            st.info("No fine records on file.")
    else:
        rows = conn.execute("""
            SELECT b.title, i.due_date, i.return_date, i.fine, i.fine_paid
            FROM issues i JOIN books b ON b.id=i.book_id
            WHERE i.user_id=? AND i.fine > 0
        """, (st.session_state.user_id,)).fetchall()
        if rows:
            df_data = [[r[0], r[1], r[2] or "—", f"₹{r[3]:.2f}", "✓ Paid" if r[4] else "✗ Unpaid"] for r in rows]
            st.dataframe(pd.DataFrame(df_data, columns=["Book","Due","Returned","Fine","Payment"]),
                         use_container_width=True, hide_index=True)
        else:
            st.success("Your account has no outstanding fines.")
    conn.close()


def page_users():
    conn = get_conn()
    page_header("Member Registry", "View, register, and manage library members.")
    tab1, tab2 = st.tabs(["All Members", "Register New Member"])

    with tab1:
        rows = conn.execute(
            "SELECT name,username,email,phone,created_at,active FROM users WHERE role='member' ORDER BY name"
        ).fetchall()
        if rows:
            df = pd.DataFrame(rows, columns=["Name","Username","Email","Phone","Joined","Active"])
            df["Active"] = df["Active"].map({1:"Active", 0:"Inactive"})
            st.dataframe(df, use_container_width=True, hide_index=True)

        section_label("Toggle Membership Status")
        members = conn.execute("SELECT id,name,username,active FROM users WHERE role='member'").fetchall()
        opts = {f"{r[1]}  (@{r[2]})  —  {'Active' if r[3] else 'Inactive'}": r for r in members}
        sel = st.selectbox("Select Member", list(opts.keys()))
        rec = opts[sel]
        label = "Deactivate Member" if rec[3] else "Activate Member"
        if st.button(label, type="primary"):
            conn.execute("UPDATE users SET active=? WHERE id=?", (0 if rec[3] else 1, rec[0]))
            conn.commit()
            st.success(f"Member status updated.")
            st.rerun()

    with tab2:
        with st.form("add_member"):
            section_label("New Member Details")
            c1, c2 = st.columns(2)
            name     = c1.text_input("Full Name *")
            username = c2.text_input("Username *")
            email    = c1.text_input("Email")
            phone    = c2.text_input("Phone")
            pw       = st.text_input("Password *", type="password")
            pw2      = st.text_input("Confirm Password *", type="password")
            sub = st.form_submit_button("Register Member", use_container_width=True, type="primary")
            if sub:
                if not all([name, username, pw]):
                    st.error("Name, username and password are required.")
                elif pw != pw2:
                    st.error("Passwords do not match.")
                else:
                    try:
                        conn.execute(
                            "INSERT INTO users (username,password,role,name,email,phone) VALUES (?,?,?,?,?,?)",
                            (username, hash_pw(pw), "member", name, email, phone)
                        )
                        conn.commit()
                        st.success(f"'{name}' has been registered.")
                    except sqlite3.IntegrityError:
                        st.error("Username already exists.")
    conn.close()


def page_profile():
    conn = get_conn()
    page_header("My Profile", "View your account details and update your password.")
    user = conn.execute("SELECT name,username,email,phone,created_at FROM users WHERE id=?",
                        (st.session_state.user_id,)).fetchone()
    if user:
        c1, c2, c3 = st.columns(3)
        c1.metric("Full Name", user[0])
        c2.metric("Username", f"@{user[1]}")
        c3.metric("Member Since", user[4][:10])
        c1.metric("Email", user[2] or "—")
        c2.metric("Phone", user[3] or "—")

    section_label("Change Password")
    with st.form("chpw"):
        old  = st.text_input("Current Password", type="password")
        c1, c2 = st.columns(2)
        new1 = c1.text_input("New Password", type="password")
        new2 = c2.text_input("Confirm New Password", type="password")
        sub  = st.form_submit_button("Update Password", type="primary")
        if sub:
            check = conn.execute("SELECT id FROM users WHERE id=? AND password=?",
                                 (st.session_state.user_id, hash_pw(old))).fetchone()
            if not check: st.error("Current password is incorrect.")
            elif new1 != new2: st.error("New passwords do not match.")
            elif len(new1) < 6: st.error("Password must be at least 6 characters.")
            else:
                conn.execute("UPDATE users SET password=? WHERE id=?",
                             (hash_pw(new1), st.session_state.user_id))
                conn.commit()
                st.success("Password updated successfully.")
    conn.close()


# ─────────────────────────────────────────────────────────────
#  SIDEBAR
# ─────────────────────────────────────────────────────────────
SIDEBAR_CSS = """
<style>
.nav-logo {
  padding: 28px 20px 20px;
  border-bottom: 1px solid #4A3420;
  margin-bottom: 20px;
}
.nav-logo-mark {
  font-size: 0.62rem;
  color: #C9A84C;
  letter-spacing: 0.2em;
  text-transform: uppercase;
  margin-bottom: 6px;
}
.nav-logo-name {
  font-family: 'Cormorant Garamond', serif;
  font-size: 1.5rem;
  color: #F5EDD8;
  font-weight: 700;
  line-height: 1.1;
}
.nav-user {
  font-size: 0.75rem;
  color: #9A8070;
  margin-top: 8px;
}
.nav-role {
  display: inline-block;
  background: rgba(201,168,76,0.15);
  color: #C9A84C;
  border: 1px solid #C9A84C40;
  border-radius: 3px;
  font-size: 0.62rem;
  letter-spacing: 0.08em;
  padding: 2px 7px;
  margin-top: 4px;
}
</style>
"""

def render_sidebar():
    role = st.session_state.role
    name = st.session_state.name

    st.markdown(SIDEBAR_CSS, unsafe_allow_html=True)
    st.markdown(f"""
    <div class="nav-logo">
      <div class="nav-logo-mark">◆ &nbsp; Est. 2024</div>
      <div class="nav-logo-name">Arcana<br>Library</div>
      <div class="nav-user">Signed in as <strong style="color:#F0E6D3">{name}</strong></div>
      <div class="nav-role">{'⬡ &nbsp;Administrator' if role=='admin' else '◇ &nbsp;Member'}</div>
    </div>
    """, unsafe_allow_html=True)

    pages = ["Dashboard", "Books", "Issue & Return", "Fines", "Profile"]
    icons = ["⊡", "⊞", "⇄", "◈", "◯"]
    if role == "admin":
        pages.insert(4, "Users")
        icons.insert(4, "⊹")

    if "page" not in st.session_state:
        st.session_state.page = pages[0]

    for icon, p in zip(icons, pages):
        active = st.session_state.page == p
        if active:
            st.markdown(f"""
            <div style="background:rgba(201,168,76,0.12);border-left:2px solid #C9A84C;
                        border-radius:0 6px 6px 0;padding:9px 16px;margin:2px 0;
                        font-size:0.82rem;color:#E8C96A;font-weight:500;letter-spacing:0.04em">
              {icon} &nbsp; {p}
            </div>""", unsafe_allow_html=True)
            st.button(p, key=f"nav_{p}", use_container_width=True)
        else:
            if st.button(f"{icon}  {p}", key=f"nav_{p}", use_container_width=True):
                st.session_state.page = p
                st.rerun()

    st.markdown("<div style='height:40px'></div>", unsafe_allow_html=True)
    if st.button("⎋  Sign Out", use_container_width=True):
        for k in list(st.session_state.keys()):
            del st.session_state[k]
        st.rerun()


# ─────────────────────────────────────────────────────────────
#  LOGIN PAGE
# ─────────────────────────────────────────────────────────────
LOGIN_CSS = """
<style>
.login-wrap {
  min-height: 80vh;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  padding: 60px 0 40px;
}
.login-mark {
  font-size: 0.65rem;
  color: #C9A84C;
  letter-spacing: 0.22em;
  text-transform: uppercase;
  margin-bottom: 10px;
  text-align: center;
}
.login-title {
  font-family: 'Cormorant Garamond', serif;
  font-size: 3.8rem;
  color: #F5EDD8;
  font-weight: 700;
  text-align: center;
  line-height: 1.05;
  margin-bottom: 6px;
}
.login-sub {
  font-size: 0.85rem;
  color: #9A8070;
  text-align: center;
  margin-bottom: 40px;
  font-weight: 300;
}
.login-rule {
  width: 40px;
  height: 1px;
  background: #C9A84C;
  margin: 0 auto 36px;
}
.cred-box {
  background: #211408;
  border: 1px solid #4A3420;
  border-radius: 8px;
  padding: 14px 18px;
  font-size: 0.8rem;
  color: #9A8070;
  margin-top: 16px;
  line-height: 1.8;
}
.cred-box code {
  background: rgba(201,168,76,0.12);
  color: #C9A84C;
  padding: 1px 5px;
  border-radius: 3px;
  font-size: 0.78rem;
}
</style>
"""

def render_login():
    st.markdown(LOGIN_CSS, unsafe_allow_html=True)
    st.markdown("""
    <div class="login-wrap">
      <div class="login-mark">◆ &nbsp; Library Management System &nbsp; ◆</div>
      <div class="login-title">Arcana<br>Library</div>
      <div class="login-rule"></div>
      <div class="login-sub">Sign in to access your library portal</div>
    </div>
    """, unsafe_allow_html=True)

    col = st.columns([1, 1.2, 1])[1]
    with col:
        with st.form("login_form"):
            username = st.text_input("Username")
            password = st.text_input("Password", type="password")
            sub = st.form_submit_button("Sign In", use_container_width=True, type="primary")
            if sub:
                user = login(username, password)
                if user:
                    st.session_state.logged_in = True
                    st.session_state.user_id   = user[0]
                    st.session_state.username  = user[1]
                    st.session_state.role      = user[2]
                    st.session_state.name      = user[3]
                    st.rerun()
                else:
                    st.error("Invalid credentials. Please try again.")

        st.markdown("""
        <div class="cred-box">
          <strong style="color:#F0E6D3">Demo Access</strong><br>
          Admin &nbsp;&nbsp;→ &nbsp;<code>admin</code> &nbsp;/&nbsp; <code>admin123</code><br>
          Member → &nbsp;<code>alice</code> &nbsp;/&nbsp; <code>member123</code>
        </div>
        """, unsafe_allow_html=True)


# ─────────────────────────────────────────────────────────────
#  MAIN
# ─────────────────────────────────────────────────────────────
def main():
    st.set_page_config(
        page_title="Arcana Library",
        page_icon="📚",
        layout="wide",
        initial_sidebar_state="expanded"
    )
    st.markdown(CSS, unsafe_allow_html=True)
    init_db()

    if "logged_in" not in st.session_state:
        st.session_state.logged_in = False

    if not st.session_state.logged_in:
        render_login()
        return

    with st.sidebar:
        render_sidebar()

    role = st.session_state.role
    page = st.session_state.get("page", "Dashboard")

    if   page == "Dashboard":    page_dashboard()
    elif page == "Books":        page_books()
    elif page == "Issue & Return": page_issue_return()
    elif page == "Fines":        page_fines()
    elif page == "Users" and role == "admin": page_users()
    elif page == "Profile":      page_profile()

if __name__ == "__main__":
    main()
