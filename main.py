"""
Qasim's Supermart — GroceryPOS v2.0
Features: Login screen, Product/Billing/Inventory/Reports pages,
          Cash/Card/Pay-Later payment, Customer info, Receipt + Print,
          Due bills tracking, Full SQLite persistence.
"""

import customtkinter as ctk
import tkinter as tk
from tkinter import ttk, messagebox
import sqlite3
from datetime import datetime
import os, tempfile, subprocess, sys

# ── Theme ──────────────────────────────────────────────────────────────────
ctk.set_appearance_mode("dark")
ctk.set_default_color_theme("green")

STORE_NAME   = "Qasim's Supermart"
STORE_ADDR   = "Main Market, Lahore, Punjab"
STORE_PHONE  = "0300-1234567"
DB_PATH      = os.path.join(os.path.dirname(os.path.abspath(__file__)), "grocery.db")

CREDENTIALS  = {"admin": "1234", "cashier": "0000"}   # username: password

# ═══════════════════════════════════════════════════════════════════════════
#  DATABASE
# ═══════════════════════════════════════════════════════════════════════════
def init_db():
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()

    c.execute("""CREATE TABLE IF NOT EXISTS products (
        id      INTEGER PRIMARY KEY AUTOINCREMENT,
        name    TEXT    NOT NULL,
        category TEXT,
        price   REAL    NOT NULL,
        stock   INTEGER NOT NULL
    )""")

    c.execute("""CREATE TABLE IF NOT EXISTS customers (
        id      INTEGER PRIMARY KEY AUTOINCREMENT,
        name    TEXT NOT NULL,
        phone   TEXT,
        email   TEXT,
        address TEXT
    )""")

    c.execute("""CREATE TABLE IF NOT EXISTS sales (
        id           INTEGER PRIMARY KEY AUTOINCREMENT,
        bill_no      TEXT,
        customer_id  INTEGER,
        customer_name TEXT,
        payment_method TEXT,   -- Cash / Card / Due
        paid         REAL DEFAULT 0,
        due_amount   REAL DEFAULT 0,
        total        REAL,
        date         TEXT,
        status       TEXT DEFAULT 'Paid'  -- Paid / Due
    )""")

    c.execute("""CREATE TABLE IF NOT EXISTS sale_items (
        id         INTEGER PRIMARY KEY AUTOINCREMENT,
        sale_id    INTEGER,
        product_id INTEGER,
        product_name TEXT,
        quantity   INTEGER,
        unit_price REAL,
        subtotal   REAL
    )""")

    # Seed products
    c.execute("SELECT COUNT(*) FROM products")
    if c.fetchone()[0] == 0:
        demo = [
            ("Basmati Rice (5kg)",   "Grains",     850,  50),
            ("Whole Wheat Bread",    "Bakery",      120,  30),
            ("Fresh Milk (1L)",      "Dairy",       180,  40),
            ("Eggs (12 pack)",       "Dairy",       220,  25),
            ("Sunflower Oil (1L)",   "Oils",        350,  20),
            ("Tomatoes (1kg)",       "Vegetables",   80,  60),
            ("Onions (1kg)",         "Vegetables",   60,  70),
            ("Bananas (dozen)",      "Fruits",      100,  45),
            ("Chicken Breast (1kg)", "Meat",        750,  15),
            ("Mineral Water (1.5L)", "Beverages",    60, 100),
            ("Orange Juice (1L)",    "Beverages",   250,  18),
            ("Chocolate Cookies",    "Snacks",      180,  35),
        ]
        c.executemany(
            "INSERT INTO products (name,category,price,stock) VALUES (?,?,?,?)", demo)

    conn.commit(); conn.close()

def get_conn():
    return sqlite3.connect(DB_PATH)

def next_bill_no():
    conn = get_conn(); c = conn.cursor()
    c.execute("SELECT COUNT(*) FROM sales")
    n = c.fetchone()[0] + 1
    conn.close()
    return f"QSM-{n:05d}"

# ═══════════════════════════════════════════════════════════════════════════
#  HELPERS
# ═══════════════════════════════════════════════════════════════════════════
def styled_table(parent, columns, height=12):
    style = ttk.Style()
    style.theme_use("clam")
    style.configure("Custom.Treeview",
        background="#1e2329", foreground="#e0e0e0",
        fieldbackground="#1e2329", rowheight=32,
        font=("Segoe UI", 11), borderwidth=0)
    style.configure("Custom.Treeview.Heading",
        background="#2d6a4f", foreground="white",
        font=("Segoe UI", 11, "bold"), relief="flat")
    style.map("Custom.Treeview",
        background=[("selected", "#40916c")],
        foreground=[("selected", "white")])
    frame = ctk.CTkFrame(parent, fg_color="#1e2329", corner_radius=10)
    tree  = ttk.Treeview(frame, columns=columns, show="headings",
                         height=height, style="Custom.Treeview")
    vsb = ttk.Scrollbar(frame, orient="vertical", command=tree.yview)
    tree.configure(yscrollcommand=vsb.set)
    vsb.pack(side="right", fill="y")
    tree.pack(fill="both", expand=True, padx=4, pady=4)
    return frame, tree

# ═══════════════════════════════════════════════════════════════════════════
#  LOGIN WINDOW
# ═══════════════════════════════════════════════════════════════════════════
class LoginWindow(ctk.CTk):
    def __init__(self):
        super().__init__()
        self.title(f"{STORE_NAME} — Login")
        self.geometry("480x560")
        self.resizable(False, False)
        self.configure(fg_color="#0f1318")
        self.logged_in = False
        self._build()
        self.protocol("WM_DELETE_WINDOW", self._on_close)

    def _on_close(self):
        self.destroy()

    def _build(self):
        # Top banner
        banner = ctk.CTkFrame(self, fg_color="#2d6a4f", corner_radius=0, height=6)
        banner.pack(fill="x")

        ctk.CTkLabel(self, text="🛒", font=("Segoe UI", 60)).pack(pady=(40, 4))
        ctk.CTkLabel(self, text=STORE_NAME,
                     font=("Segoe UI", 24, "bold"),
                     text_color="#52b788").pack()
        ctk.CTkLabel(self, text="Point of Sale System",
                     font=("Segoe UI", 13), text_color="#666").pack(pady=(2, 30))

        # Card
        card = ctk.CTkFrame(self, fg_color="#1a1f28", corner_radius=16)
        card.pack(padx=50, fill="x")

        ctk.CTkLabel(card, text="Sign In", font=("Segoe UI", 17, "bold")).pack(
            anchor="w", padx=24, pady=(20, 6))

        ctk.CTkLabel(card, text="Username", font=("Segoe UI", 12),
                     text_color="#aaa").pack(anchor="w", padx=24)
        self.user_entry = ctk.CTkEntry(card, height=40, corner_radius=8,
                                        font=("Segoe UI", 13),
                                        placeholder_text="admin / cashier")
        self.user_entry.pack(fill="x", padx=24, pady=(2, 12))

        ctk.CTkLabel(card, text="Password", font=("Segoe UI", 12),
                     text_color="#aaa").pack(anchor="w", padx=24)
        self.pass_entry = ctk.CTkEntry(card, height=40, corner_radius=8,
                                        font=("Segoe UI", 13), show="●",
                                        placeholder_text="••••")
        self.pass_entry.pack(fill="x", padx=24, pady=(2, 6))
        self.pass_entry.bind("<Return>", lambda e: self._login())

        self.err_label = ctk.CTkLabel(card, text="", text_color="#e07a5f",
                                       font=("Segoe UI", 11))
        self.err_label.pack(pady=2)

        ctk.CTkButton(card, text="Login →", command=self._login,
                      fg_color="#2d6a4f", hover_color="#40916c",
                      font=("Segoe UI", 14, "bold"), height=44,
                      corner_radius=10).pack(fill="x", padx=24, pady=(6, 24))

        ctk.CTkLabel(self, text=f"Default: admin / 1234  •  cashier / 0000",
                     font=("Segoe UI", 10), text_color="#444").pack(pady=16)

    def _login(self):
        u = self.user_entry.get().strip()
        p = self.pass_entry.get().strip()
        if CREDENTIALS.get(u) == p:
            self.logged_in = True
            self.destroy()
        else:
            self.err_label.configure(text="❌  Incorrect username or password")
            self.pass_entry.delete(0, "end")

# ═══════════════════════════════════════════════════════════════════════════
#  RECEIPT DIALOG
# ═══════════════════════════════════════════════════════════════════════════
class ReceiptDialog(ctk.CTkToplevel):
    def __init__(self, parent, sale_id):
        super().__init__(parent)
        self.title("Receipt")
        self.geometry("480x660")
        self.resizable(False, True)
        self.configure(fg_color="#181c22")
        self.grab_set()
        self.receipt_text = ""
        self._build(sale_id)

    def _build(self, sale_id):
        conn = get_conn(); c = conn.cursor()
        c.execute("SELECT * FROM sales WHERE id=?", (sale_id,))
        sale = c.fetchone()
        # sale: id,bill_no,customer_id,customer_name,payment_method,paid,due_amount,total,date,status
        c.execute("SELECT product_name,quantity,unit_price,subtotal FROM sale_items WHERE sale_id=?",
                  (sale_id,))
        items = c.fetchall()
        conn.close()

        if not sale:
            ctk.CTkLabel(self, text="Sale not found").pack()
            return

        _, bill_no, cust_id, cust_name, pay_method, paid, due, total, date, status = sale

        # Build receipt text
        lines = [
            "=" * 44,
            f"{'QASIM\'S SUPERMART':^44}",
            f"{STORE_ADDR:^44}",
            f"Phone: {STORE_PHONE:^38}",
            "=" * 44,
            f"Bill No : {bill_no}",
            f"Date    : {date}",
            f"Customer: {cust_name or 'Walk-in Customer'}",
            f"Payment : {pay_method}",
            "-" * 44,
            f"{'Item':<22} {'Qty':>4} {'Price':>8} {'Sub':>8}",
            "-" * 44,
        ]
        for it in items:
            name, qty, uprice, sub = it
            nm = (name[:20] + "..") if len(name) > 22 else name
            lines.append(f"{nm:<22} {qty:>4} {uprice:>8,.0f} {sub:>8,.0f}")

        lines += [
            "-" * 44,
            f"{'TOTAL':>36} {total:>7,.0f}",
            f"{'Paid':>36} {paid:>7,.0f}",
        ]
        if due > 0:
            lines.append(f"{'DUE':>36} {due:>7,.0f}")
        lines += [
            "=" * 44,
            f"{'Status: ' + status:^44}",
            "=" * 44,
            f"{'Thank you for shopping!':^44}",
            f"{'Please come again!':^44}",
            "=" * 44,
        ]
        self.receipt_text = "\n".join(lines)

        # Display
        ctk.CTkLabel(self, text="🧾  Receipt",
                     font=("Segoe UI", 18, "bold"),
                     text_color="#52b788").pack(pady=(16,6))

        txt = tk.Text(self, font=("Courier New", 10), bg="#1e2329",
                      fg="#e0e0e0", relief="flat", padx=14, pady=10,
                      wrap="none", highlightthickness=0)
        txt.pack(fill="both", expand=True, padx=16, pady=(0,10))
        txt.insert("end", self.receipt_text)
        txt.configure(state="disabled")

        bf = ctk.CTkFrame(self, fg_color="transparent")
        bf.pack(fill="x", padx=16, pady=(0,16))
        ctk.CTkButton(bf, text="🖨️  Print Receipt", command=self._print,
                      fg_color="#2d6a4f", hover_color="#40916c",
                      height=40, corner_radius=8,
                      font=("Segoe UI", 13, "bold")).pack(side="left", expand=True, fill="x", padx=(0,6))
        ctk.CTkButton(bf, text="💾  Save as TXT", command=self._save,
                      fg_color="#3d9be9", hover_color="#2980b9",
                      height=40, corner_radius=8).pack(side="left", expand=True, fill="x", padx=(6,0))

    def _print(self):
        try:
            tmp = tempfile.NamedTemporaryFile(mode="w", suffix=".txt",
                                              delete=False, encoding="utf-8")
            tmp.write(self.receipt_text); tmp.close()
            if sys.platform == "win32":
                os.startfile(tmp.name, "print")
            elif sys.platform == "darwin":
                subprocess.call(["lpr", tmp.name])
            else:
                subprocess.call(["lpr", tmp.name])
            messagebox.showinfo("Print", "Sent to printer!", parent=self)
        except Exception as e:
            messagebox.showerror("Print Error", str(e), parent=self)

    def _save(self):
        from tkinter import filedialog
        path = filedialog.asksaveasfilename(
            defaultextension=".txt",
            filetypes=[("Text files", "*.txt")],
            initialfile=f"receipt_{datetime.now():%Y%m%d_%H%M%S}.txt",
            parent=self)
        if path:
            with open(path, "w", encoding="utf-8") as f:
                f.write(self.receipt_text)
            messagebox.showinfo("Saved", f"Receipt saved to:\n{path}", parent=self)

# ═══════════════════════════════════════════════════════════════════════════
#  PAYMENT DIALOG
# ═══════════════════════════════════════════════════════════════════════════
class PaymentDialog(ctk.CTkToplevel):
    """
    Shows payment options: Cash, Card, Pay Later (Due).
    Collects customer info for Card & Due sales.
    Returns result via self.result dict.
    """
    def __init__(self, parent, cart_total):
        super().__init__(parent)
        self.title("Payment & Checkout")
        self.geometry("520x640")
        self.resizable(False, False)
        self.configure(fg_color="#12161c")
        self.grab_set()
        self.total = cart_total
        self.result = None
        self._method = tk.StringVar(value="Cash")
        self._build()

    def _build(self):
        ctk.CTkLabel(self, text="💳  Payment",
                     font=("Segoe UI", 22, "bold"),
                     text_color="#52b788").pack(pady=(20, 4))
        ctk.CTkLabel(self, text=f"Total Amount:  Rs {self.total:,.0f}",
                     font=("Segoe UI", 18, "bold"),
                     text_color="#f4a261").pack(pady=(0, 16))

        # Method selector
        mf = ctk.CTkFrame(self, fg_color="#1a1f28", corner_radius=14)
        mf.pack(fill="x", padx=30, pady=(0, 14))
        ctk.CTkLabel(mf, text="Select Payment Method",
                     font=("Segoe UI", 13, "bold")).pack(anchor="w", padx=16, pady=(14,6))
        btn_row = ctk.CTkFrame(mf, fg_color="transparent")
        btn_row.pack(fill="x", padx=16, pady=(0,14))
        for method, icon in [("Cash","💵"), ("Card","💳"), ("Pay Later","⏳")]:
            ctk.CTkRadioButton(btn_row, text=f"{icon}  {method}",
                               variable=self._method, value=method,
                               command=self._on_method_change,
                               font=("Segoe UI", 12),
                               fg_color="#2d6a4f").pack(side="left", padx=12)

        # Customer info frame (shown for Card & Pay Later)
        self.cust_frame = ctk.CTkFrame(self, fg_color="#1a1f28", corner_radius=14)
        self.cust_frame.pack(fill="x", padx=30, pady=(0, 14))
        ctk.CTkLabel(self.cust_frame, text="Customer Information",
                     font=("Segoe UI", 13, "bold")).pack(anchor="w", padx=16, pady=(14,6))

        self._cust_fields = {}
        for lbl, key, ph in [
            ("Full Name *", "name", "e.g. Ali Hassan"),
            ("Phone *",     "phone","e.g. 0300-0000000"),
            ("Email",       "email","e.g. ali@gmail.com"),
            ("Address",     "address","e.g. House 5, Block A"),
        ]:
            ctk.CTkLabel(self.cust_frame, text=lbl, font=("Segoe UI", 11),
                         text_color="#aaa").pack(anchor="w", padx=16)
            e = ctk.CTkEntry(self.cust_frame, height=34, corner_radius=8,
                             font=("Segoe UI", 12), placeholder_text=ph)
            e.pack(fill="x", padx=16, pady=(2,8))
            self._cust_fields[key] = e

        # Cash-specific: amount tendered
        self.cash_frame = ctk.CTkFrame(self, fg_color="#1a1f28", corner_radius=14)
        self.cash_frame.pack(fill="x", padx=30, pady=(0, 14))
        ctk.CTkLabel(self.cash_frame, text="Cash Tendered (Rs)",
                     font=("Segoe UI", 13, "bold")).pack(anchor="w", padx=16, pady=(14,4))
        self.cash_entry = ctk.CTkEntry(self.cash_frame, height=38, corner_radius=8,
                                        font=("Segoe UI", 14))
        self.cash_entry.insert(0, str(int(self.total)))
        self.cash_entry.pack(fill="x", padx=16, pady=(0,14))

        # Due-specific: partial payment
        self.due_frame = ctk.CTkFrame(self, fg_color="#1a1f28", corner_radius=14)
        ctk.CTkLabel(self.due_frame, text="Advance Payment (Rs) — leave 0 if full due",
                     font=("Segoe UI", 12, "bold")).pack(anchor="w", padx=16, pady=(14,4))
        self.due_entry = ctk.CTkEntry(self.due_frame, height=38, corner_radius=8,
                                       font=("Segoe UI", 14), placeholder_text="0")
        self.due_entry.pack(fill="x", padx=16, pady=(0,14))

        # Action buttons
        bf = ctk.CTkFrame(self, fg_color="transparent")
        bf.pack(fill="x", padx=30, pady=(6,20))
        ctk.CTkButton(bf, text="✅  Confirm Payment",
                      command=self._confirm,
                      fg_color="#2d6a4f", hover_color="#40916c",
                      font=("Segoe UI", 14, "bold"), height=46,
                      corner_radius=10).pack(side="left", expand=True, fill="x", padx=(0,8))
        ctk.CTkButton(bf, text="Cancel",
                      command=self.destroy,
                      fg_color="#444", hover_color="#555",
                      height=46, corner_radius=10).pack(side="left", width=100)

        self._on_method_change()

    def _on_method_change(self):
        m = self._method.get()
        # Show/hide frames
        if m == "Cash":
            self.cust_frame.pack_forget()
            self.cash_frame.pack(fill="x", padx=30, pady=(0,14),
                                 before=self.due_frame if self.due_frame.winfo_ismapped() else None)
            self.due_frame.pack_forget()
            # Re-order: cash above buttons
            self.cash_frame.lift()
        elif m == "Card":
            self.cash_frame.pack_forget()
            self.due_frame.pack_forget()
            self.cust_frame.pack(fill="x", padx=30, pady=(0,14))
        else:  # Pay Later
            self.cash_frame.pack_forget()
            self.cust_frame.pack(fill="x", padx=30, pady=(0,14))
            self.due_frame.pack(fill="x", padx=30, pady=(0,14))

    def _confirm(self):
        m = self._method.get()

        cust_name  = ""
        cust_phone = ""
        cust_email = ""
        cust_addr  = ""
        paid       = self.total
        due_amount = 0.0
        status     = "Paid"

        if m == "Cash":
            try:
                tendered = float(self.cash_entry.get())
            except ValueError:
                messagebox.showerror("Invalid", "Enter a valid cash amount.", parent=self)
                return
            if tendered < self.total:
                messagebox.showerror("Insufficient", "Cash tendered is less than total.", parent=self)
                return
            change = tendered - self.total
            paid   = self.total
            messagebox.showinfo("Change", f"Change to return: Rs {change:,.0f}", parent=self)

        elif m == "Card":
            cust_name  = self._cust_fields["name"].get().strip()
            cust_phone = self._cust_fields["phone"].get().strip()
            cust_email = self._cust_fields["email"].get().strip()
            cust_addr  = self._cust_fields["address"].get().strip()
            if not cust_name or not cust_phone:
                messagebox.showerror("Required", "Name and Phone are required for card payment.", parent=self)
                return

        else:  # Pay Later
            cust_name  = self._cust_fields["name"].get().strip()
            cust_phone = self._cust_fields["phone"].get().strip()
            cust_email = self._cust_fields["email"].get().strip()
            cust_addr  = self._cust_fields["address"].get().strip()
            if not cust_name or not cust_phone:
                messagebox.showerror("Required", "Name and Phone are required for pay-later.", parent=self)
                return
            try:
                advance = float(self.due_entry.get() or "0")
            except ValueError:
                advance = 0.0
            paid       = advance
            due_amount = self.total - advance
            status     = "Due" if due_amount > 0 else "Paid"

        self.result = {
            "method":     m,
            "cust_name":  cust_name,
            "cust_phone": cust_phone,
            "cust_email": cust_email,
            "cust_addr":  cust_addr,
            "paid":       paid,
            "due_amount": due_amount,
            "status":     status,
        }
        self.destroy()

# ═══════════════════════════════════════════════════════════════════════════
#  PAGES
# ═══════════════════════════════════════════════════════════════════════════

class DashboardPage(ctk.CTkFrame):
    def __init__(self, parent):
        super().__init__(parent, fg_color="transparent")
        self.cards_frame = ctk.CTkFrame(self, fg_color="transparent")
        ctk.CTkLabel(self, text=f"📊  Dashboard — {STORE_NAME}",
                     font=("Segoe UI", 24, "bold"),
                     text_color="#52b788").pack(anchor="w", padx=30, pady=(22,2))
        ctk.CTkLabel(self, text="Live overview of your store",
                     font=("Segoe UI", 12), text_color="#666").pack(anchor="w", padx=30, pady=(0,14))
        self.cards_frame.pack(fill="x", padx=30)
        self.tbl_frame = ctk.CTkFrame(self, fg_color="transparent")
        self.tbl_frame.pack(fill="both", expand=True, padx=30, pady=(14,10))
        self.refresh()

    def refresh(self):
        for w in self.cards_frame.winfo_children(): w.destroy()
        for w in self.tbl_frame.winfo_children():   w.destroy()

        conn = get_conn(); c = conn.cursor()
        c.execute("SELECT COUNT(*) FROM products"); total_p = c.fetchone()[0]
        c.execute("SELECT COUNT(*) FROM products WHERE stock <= 10"); low = c.fetchone()[0]
        today = datetime.now().strftime("%Y-%m-%d")
        c.execute("SELECT COALESCE(SUM(total),0) FROM sales WHERE date LIKE ?", (today+"%",))
        today_rev = c.fetchone()[0]
        c.execute("SELECT COALESCE(SUM(total),0) FROM sales"); total_rev = c.fetchone()[0]
        c.execute("SELECT COUNT(*) FROM sales WHERE status='Due'"); due_cnt = c.fetchone()[0]
        conn.close()

        for icon, lbl, val, color in [
            ("📦","Total Products", str(total_p),           "#52b788"),
            ("⚠️","Low Stock",      str(low),               "#e07a5f"),
            ("🛒","Today's Sales",  f"Rs {today_rev:,.0f}", "#3d9be9"),
            ("💰","Total Revenue",  f"Rs {total_rev:,.0f}", "#f4a261"),
            ("⏳","Due Bills",      str(due_cnt),           "#c77dff"),
        ]:
            card = ctk.CTkFrame(self.cards_frame, fg_color="#1e2329",
                                corner_radius=14, width=180, height=110)
            card.pack(side="left", padx=8, pady=4, expand=True, fill="x")
            card.pack_propagate(False)
            ctk.CTkLabel(card, text=icon, font=("Segoe UI", 28)).pack(pady=(14,2))
            ctk.CTkLabel(card, text=val, font=("Segoe UI", 19, "bold"),
                         text_color=color).pack()
            ctk.CTkLabel(card, text=lbl, font=("Segoe UI", 10),
                         text_color="#777").pack()

        ctk.CTkLabel(self.tbl_frame, text="Recent Transactions",
                     font=("Segoe UI", 15, "bold"),
                     text_color="#ccc").pack(anchor="w", pady=(4,8))

        cols = ("Bill No", "Customer", "Method", "Total", "Paid", "Due", "Status", "Date")
        tf, tree = styled_table(self.tbl_frame, cols, height=9)
        tf.pack(fill="both", expand=True)
        for col, w in zip(cols, [90, 140, 90, 90, 90, 90, 70, 160]):
            tree.heading(col, text=col); tree.column(col, width=w, anchor="center")

        conn = get_conn(); c = conn.cursor()
        c.execute("""SELECT bill_no,customer_name,payment_method,total,paid,due_amount,status,date
                     FROM sales ORDER BY id DESC LIMIT 20""")
        for r in c.fetchall():
            tree.insert("", "end", values=(
                r[0], r[1] or "Walk-in", r[2],
                f"Rs {r[3]:,.0f}", f"Rs {r[4]:,.0f}", f"Rs {r[5]:,.0f}",
                r[6], r[7]))
        conn.close()


class ProductsPage(ctk.CTkFrame):
    def __init__(self, parent):
        super().__init__(parent, fg_color="transparent")
        self._build()

    def _build(self):
        hdr = ctk.CTkFrame(self, fg_color="transparent")
        hdr.pack(fill="x", padx=30, pady=(22,8))
        ctk.CTkLabel(hdr, text="📦  Product Management",
                     font=("Segoe UI", 24, "bold"),
                     text_color="#52b788").pack(side="left")
        ctk.CTkButton(hdr, text="＋ Add Product", command=self._add,
                      fg_color="#2d6a4f", hover_color="#40916c",
                      height=38, corner_radius=8,
                      font=("Segoe UI", 13, "bold")).pack(side="right")

        sf = ctk.CTkFrame(self, fg_color="transparent")
        sf.pack(fill="x", padx=30, pady=(0,8))
        self.sv = tk.StringVar()
        self.sv.trace("w", lambda *_: self.load())
        ctk.CTkEntry(sf, textvariable=self.sv, placeholder_text="🔍 Search...",
                     height=36, corner_radius=8).pack(fill="x", expand=True)

        cols = ("ID","Name","Category","Price (Rs)","Stock","Status")
        self.tf, self.tree = styled_table(self, cols, height=16)
        self.tf.pack(fill="both", expand=True, padx=30, pady=(0,8))
        for col, w in zip(cols,[50,240,120,110,80,100]):
            self.tree.heading(col,text=col); self.tree.column(col,width=w,anchor="center")

        bf = ctk.CTkFrame(self, fg_color="transparent")
        bf.pack(padx=30, pady=(0,16), anchor="w")
        ctk.CTkButton(bf, text="✏️ Edit", command=self._edit,
                      fg_color="#3d9be9", hover_color="#2980b9",
                      width=110, height=36, corner_radius=8).pack(side="left", padx=(0,8))
        ctk.CTkButton(bf, text="🗑️ Delete", command=self._delete,
                      fg_color="#e07a5f", hover_color="#c0392b",
                      width=110, height=36, corner_radius=8).pack(side="left")
        self.load()

    def load(self):
        for r in self.tree.get_children(): self.tree.delete(r)
        q = self.sv.get().strip()
        conn = get_conn(); c = conn.cursor()
        if q:
            c.execute("SELECT * FROM products WHERE name LIKE ? OR category LIKE ?",
                      (f"%{q}%",f"%{q}%"))
        else:
            c.execute("SELECT * FROM products")
        for row in c.fetchall():
            st = "❌ Out" if row[4]==0 else "⚠️ Low" if row[4]<=10 else "✅ OK"
            self.tree.insert("","end",values=(row[0],row[1],row[2],
                                              f"{row[3]:,.0f}",row[4],st))
        conn.close()

    def _form(self, title, vals=None):
        d = ctk.CTkToplevel(self)
        d.title(title); d.geometry("400x380")
        d.grab_set(); d.resizable(False,False)
        d.configure(fg_color="#181c22")
        fields = {}
        for lbl, key, df in [
            ("Product Name","name",vals[0] if vals else ""),
            ("Category","category",vals[1] if vals else ""),
            ("Price (Rs)","price",vals[2] if vals else ""),
            ("Stock Qty","stock",vals[3] if vals else ""),
        ]:
            ctk.CTkLabel(d, text=lbl, font=("Segoe UI",12,"bold"),
                         text_color="#aaa").pack(anchor="w", padx=28, pady=(12,2))
            e = ctk.CTkEntry(d, height=36, corner_radius=8, font=("Segoe UI",12))
            e.insert(0, str(df)); e.pack(fill="x", padx=28)
            fields[key] = e
        result = {}
        def ok():
            try:
                result["name"]     = fields["name"].get().strip()
                result["category"] = fields["category"].get().strip()
                result["price"]    = float(fields["price"].get())
                result["stock"]    = int(fields["stock"].get())
                if not result["name"]: raise ValueError("Name required")
                d.destroy()
            except ValueError as ex:
                messagebox.showerror("Error", str(ex), parent=d)
        ctk.CTkButton(d, text="Save", command=ok, fg_color="#2d6a4f",
                      hover_color="#40916c", height=40, corner_radius=8,
                      font=("Segoe UI",13,"bold")).pack(fill="x", padx=28, pady=18)
        d.wait_window()
        return result

    def _add(self):
        data = self._form("Add Product")
        if data:
            conn = get_conn()
            conn.execute("INSERT INTO products (name,category,price,stock) VALUES (?,?,?,?)",
                         (data["name"],data["category"],data["price"],data["stock"]))
            conn.commit(); conn.close(); self.load()

    def _edit(self):
        sel = self.tree.selection()
        if not sel: messagebox.showwarning("Select","Select a product."); return
        pid = self.tree.item(sel[0])["values"][0]
        conn = get_conn(); c = conn.cursor()
        c.execute("SELECT name,category,price,stock FROM products WHERE id=?", (pid,))
        row = c.fetchone(); conn.close()
        data = self._form("Edit Product", vals=row)
        if data:
            conn = get_conn()
            conn.execute("UPDATE products SET name=?,category=?,price=?,stock=? WHERE id=?",
                         (data["name"],data["category"],data["price"],data["stock"],pid))
            conn.commit(); conn.close(); self.load()

    def _delete(self):
        sel = self.tree.selection()
        if not sel: messagebox.showwarning("Select","Select a product."); return
        pid = self.tree.item(sel[0])["values"][0]
        if messagebox.askyesno("Confirm","Delete this product?"):
            conn = get_conn()
            conn.execute("DELETE FROM products WHERE id=?", (pid,))
            conn.commit(); conn.close(); self.load()


class BillingPage(ctk.CTkFrame):
    def __init__(self, parent):
        super().__init__(parent, fg_color="transparent")
        self.cart = []   # list of dicts
        self._build()

    def _build(self):
        ctk.CTkLabel(self, text="🛒  Billing Counter",
                     font=("Segoe UI", 24, "bold"),
                     text_color="#52b788").pack(anchor="w", padx=30, pady=(22,6))

        main = ctk.CTkFrame(self, fg_color="transparent")
        main.pack(fill="both", expand=True, padx=30, pady=(0,10))

        # ── Left: product list ───────────────────────────────────────────
        left = ctk.CTkFrame(main, fg_color="#1e2329", corner_radius=14)
        left.pack(side="left", fill="both", expand=True, padx=(0,12))

        ctk.CTkLabel(left, text="Products",
                     font=("Segoe UI",14,"bold")).pack(anchor="w", padx=14, pady=(12,4))

        self.search_sv = tk.StringVar()
        self.search_sv.trace("w", lambda *_: self._load_prods())
        ctk.CTkEntry(left, textvariable=self.search_sv,
                     placeholder_text="🔍 Search...",
                     height=32, corner_radius=8).pack(fill="x", padx=14, pady=(0,6))

        style = ttk.Style(); style.theme_use("clam")
        style.configure("Bil.Treeview", background="#1e2329", foreground="#e0e0e0",
                        fieldbackground="#1e2329", rowheight=28, font=("Segoe UI",10))
        style.configure("Bil.Treeview.Heading", background="#2d6a4f",
                        foreground="white", font=("Segoe UI",10,"bold"))
        style.map("Bil.Treeview", background=[("selected","#40916c")])

        cols = ("ID","Name","Price","Stock")
        self.pt = ttk.Treeview(left, columns=cols, show="headings",
                               height=14, style="Bil.Treeview")
        for col, w in zip(cols,[40,200,90,60]):
            self.pt.heading(col,text=col); self.pt.column(col,width=w,anchor="center")
        self.pt.pack(fill="both", expand=True, padx=10, pady=(0,8))

        qf = ctk.CTkFrame(left, fg_color="transparent")
        qf.pack(fill="x", padx=12, pady=(0,10))
        ctk.CTkLabel(qf, text="Qty:", font=("Segoe UI",12)).pack(side="left")
        self.qty_sv = tk.StringVar(value="1")
        ctk.CTkEntry(qf, textvariable=self.qty_sv, width=60, height=32).pack(side="left",padx=8)
        ctk.CTkButton(qf, text="Add to Cart ➕", command=self._add_to_cart,
                      fg_color="#2d6a4f", hover_color="#40916c",
                      height=32, corner_radius=8).pack(side="left")

        self._load_prods()

        # ── Right: cart ──────────────────────────────────────────────────
        right = ctk.CTkFrame(main, fg_color="#1e2329", corner_radius=14, width=340)
        right.pack(side="right", fill="both")
        right.pack_propagate(False)

        ctk.CTkLabel(right, text="🧾  Cart",
                     font=("Segoe UI",14,"bold")).pack(anchor="w", padx=14, pady=(12,4))

        style.configure("Cart.Treeview", background="#1e2329", foreground="#e0e0e0",
                        fieldbackground="#1e2329", rowheight=26, font=("Segoe UI",10))
        style.configure("Cart.Treeview.Heading", background="#1e5c3a",
                        foreground="white", font=("Segoe UI",10,"bold"))
        style.map("Cart.Treeview", background=[("selected","#40916c")])

        ccols = ("Name","Qty","Sub (Rs)")
        self.ct = ttk.Treeview(right, columns=ccols, show="headings",
                               height=14, style="Cart.Treeview")
        for col, w in zip(ccols,[150,50,90]):
            self.ct.heading(col,text=col); self.ct.column(col,width=w,anchor="center")
        self.ct.pack(fill="both", expand=True, padx=10, pady=(0,6))

        ctk.CTkButton(right, text="🗑 Remove Selected", command=self._remove,
                      fg_color="#e07a5f", hover_color="#c0392b",
                      height=30, corner_radius=8).pack(fill="x", padx=12, pady=2)

        sep = ctk.CTkFrame(right, fg_color="#333", height=1)
        sep.pack(fill="x", padx=12, pady=8)

        self.total_lbl = ctk.CTkLabel(right, text="Total: Rs 0",
                                       font=("Segoe UI",20,"bold"),
                                       text_color="#f4a261")
        self.total_lbl.pack(pady=4)

        ctk.CTkButton(right, text="💳  Pay Now",
                      command=self._pay_now,
                      fg_color="#2d6a4f", hover_color="#40916c",
                      font=("Segoe UI",14,"bold"), height=44,
                      corner_radius=10).pack(fill="x", padx=12, pady=(4,4))
        ctk.CTkButton(right, text="🔄  Clear Cart", command=self._clear,
                      fg_color="#555", hover_color="#666",
                      height=32, corner_radius=8).pack(fill="x", padx=12, pady=(0,10))

    def _load_prods(self):
        for r in self.pt.get_children(): self.pt.delete(r)
        q = self.search_sv.get().strip()
        conn = get_conn(); c = conn.cursor()
        sql = "SELECT id,name,price,stock FROM products"
        params = ()
        if q:
            sql += " WHERE name LIKE ?"; params = (f"%{q}%",)
        c.execute(sql, params)
        for row in c.fetchall():
            self.pt.insert("","end",
                values=(row[0],row[1],f"Rs {row[2]:,.0f}",row[3]))
        conn.close()

    def _add_to_cart(self):
        sel = self.pt.selection()
        if not sel: messagebox.showwarning("Select","Select a product."); return
        try:
            qty = int(self.qty_sv.get())
            if qty <= 0: raise ValueError
        except ValueError:
            messagebox.showerror("Qty","Enter a valid quantity."); return
        vals = self.pt.item(sel[0])["values"]
        pid, name = vals[0], vals[1]
        price = float(str(vals[2]).replace("Rs ","").replace(",",""))
        stock = int(vals[3])
        if qty > stock:
            messagebox.showerror("Stock",f"Only {stock} in stock."); return
        for item in self.cart:
            if item["id"] == pid:
                item["qty"] += qty; break
        else:
            self.cart.append({"id":pid,"name":name,"price":price,"qty":qty})
        self._refresh_cart()

    def _refresh_cart(self):
        for r in self.ct.get_children(): self.ct.delete(r)
        total = 0
        for item in self.cart:
            sub = item["price"]*item["qty"]
            total += sub
            nm = item["name"][:18]
            self.ct.insert("","end", values=(nm, item["qty"], f"{sub:,.0f}"))
        self.total_lbl.configure(text=f"Total: Rs {total:,.0f}")

    def _remove(self):
        sel = self.ct.selection()
        if sel:
            idx = self.ct.index(sel[0])
            self.cart.pop(idx)
            self._refresh_cart()

    def _clear(self):
        self.cart.clear(); self._refresh_cart()

    def _pay_now(self):
        if not self.cart:
            messagebox.showwarning("Empty Cart","Add items first."); return
        total = sum(i["price"]*i["qty"] for i in self.cart)

        dlg = PaymentDialog(self, total)
        self.wait_window(dlg)
        if dlg.result is None:
            return  # cancelled

        r = dlg.result
        # Save customer if card/due
        cust_id = None
        if r["cust_name"]:
            conn = get_conn(); c = conn.cursor()
            c.execute("SELECT id FROM customers WHERE phone=?", (r["cust_phone"],))
            row = c.fetchone()
            if row:
                cust_id = row[0]
                c.execute("UPDATE customers SET name=?,email=?,address=? WHERE id=?",
                          (r["cust_name"],r["cust_email"],r["cust_addr"],cust_id))
            else:
                c.execute("INSERT INTO customers (name,phone,email,address) VALUES (?,?,?,?)",
                          (r["cust_name"],r["cust_phone"],r["cust_email"],r["cust_addr"]))
                cust_id = c.lastrowid
            conn.commit(); conn.close()

        # Verify stock again
        conn = get_conn(); c = conn.cursor()
        for item in self.cart:
            c.execute("SELECT stock FROM products WHERE id=?", (item["id"],))
            st = c.fetchone()[0]
            if item["qty"] > st:
                messagebox.showerror("Stock",f"Not enough stock for {item['name']}.")
                conn.close(); return

        bill_no = next_bill_no()
        now     = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        c.execute("""INSERT INTO sales
                     (bill_no,customer_id,customer_name,payment_method,paid,due_amount,total,date,status)
                     VALUES (?,?,?,?,?,?,?,?,?)""",
                  (bill_no, cust_id, r["cust_name"] or "Walk-in Customer",
                   r["method"], r["paid"], r["due_amount"], total, now, r["status"]))
        sale_id = c.lastrowid

        for item in self.cart:
            sub = item["price"]*item["qty"]
            c.execute("""INSERT INTO sale_items
                         (sale_id,product_id,product_name,quantity,unit_price,subtotal)
                         VALUES (?,?,?,?,?,?)""",
                      (sale_id, item["id"], item["name"], item["qty"], item["price"], sub))
            c.execute("UPDATE products SET stock=stock-? WHERE id=?",
                      (item["qty"], item["id"]))

        conn.commit(); conn.close()

        self.cart.clear(); self._refresh_cart()
        self._load_prods()

        if messagebox.askyesno("✅ Sale Complete",
            f"Bill No: {bill_no}\nTotal: Rs {total:,.0f}\n"
            f"Paid: Rs {r['paid']:,.0f}  |  Due: Rs {r['due_amount']:,.0f}\n\n"
            f"Open Receipt?"):
            ReceiptDialog(self, sale_id)


class InventoryPage(ctk.CTkFrame):
    def __init__(self, parent):
        super().__init__(parent, fg_color="transparent")
        self._build()

    def _build(self):
        ctk.CTkLabel(self, text="📋  Inventory & Stock",
                     font=("Segoe UI",24,"bold"),
                     text_color="#52b788").pack(anchor="w", padx=30, pady=(22,4))

        ff = ctk.CTkFrame(self, fg_color="transparent")
        ff.pack(fill="x", padx=30, pady=(0,8))
        ctk.CTkLabel(ff, text="Filter:", font=("Segoe UI",12)).pack(side="left", padx=(0,8))
        self.fv = tk.StringVar(value="All")
        for val in ["All","Low Stock (≤10)","Out of Stock"]:
            ctk.CTkRadioButton(ff, text=val, variable=self.fv, value=val,
                               command=self.load, fg_color="#2d6a4f").pack(side="left", padx=8)
        ctk.CTkButton(ff, text="🔄 Refresh", command=self.load,
                      fg_color="#3d9be9", hover_color="#2980b9",
                      height=30, width=90, corner_radius=8).pack(side="right")

        cols = ("ID","Name","Category","Price (Rs)","Stock","Status")
        self.tf, self.tree = styled_table(self, cols, height=16)
        self.tf.pack(fill="both", expand=True, padx=30, pady=(0,8))
        for col, w in zip(cols,[50,240,120,110,80,120]):
            self.tree.heading(col,text=col); self.tree.column(col,width=w,anchor="center")

        rf = ctk.CTkFrame(self, fg_color="#1e2329", corner_radius=10)
        rf.pack(fill="x", padx=30, pady=(0,16))
        ctk.CTkLabel(rf, text="Quick Restock — select product & enter qty:",
                     font=("Segoe UI",12)).pack(side="left", padx=14, pady=10)
        self.rq = ctk.CTkEntry(rf, width=80, placeholder_text="Qty",
                               height=32, corner_radius=8)
        self.rq.pack(side="left", padx=8)
        ctk.CTkButton(rf, text="Add Stock ✚", command=self._restock,
                      fg_color="#2d6a4f", hover_color="#40916c",
                      height=32, corner_radius=8).pack(side="left")
        self.load()

    def load(self):
        for r in self.tree.get_children(): self.tree.delete(r)
        conn = get_conn(); c = conn.cursor()
        f = self.fv.get()
        if f == "Low Stock (≤10)":
            c.execute("SELECT * FROM products WHERE stock>0 AND stock<=10")
        elif f == "Out of Stock":
            c.execute("SELECT * FROM products WHERE stock=0")
        else:
            c.execute("SELECT * FROM products")
        for row in c.fetchall():
            st = "❌ Out" if row[4]==0 else "⚠️ Low" if row[4]<=10 else "✅ Good"
            self.tree.insert("","end",
                values=(row[0],row[1],row[2],f"{row[3]:,.0f}",row[4],st))
        conn.close()

    def _restock(self):
        sel = self.tree.selection()
        if not sel: messagebox.showwarning("Select","Select a product."); return
        try:
            qty = int(self.rq.get()); assert qty > 0
        except:
            messagebox.showerror("Invalid","Enter a valid quantity."); return
        pid = self.tree.item(sel[0])["values"][0]
        conn = get_conn()
        conn.execute("UPDATE products SET stock=stock+? WHERE id=?", (qty,pid))
        conn.commit(); conn.close()
        self.rq.delete(0,"end"); self.load()


class CustomersPage(ctk.CTkFrame):
    """Shows all customers (card holders & due payers) with their info."""
    def __init__(self, parent):
        super().__init__(parent, fg_color="transparent")
        self._build()

    def _build(self):
        ctk.CTkLabel(self, text="👥  Customer Records",
                     font=("Segoe UI",24,"bold"),
                     text_color="#52b788").pack(anchor="w", padx=30, pady=(22,4))
        ctk.CTkLabel(self, text="Card payers and Pay-Later customers",
                     font=("Segoe UI",12), text_color="#666").pack(anchor="w", padx=30, pady=(0,12))

        cols = ("ID","Name","Phone","Email","Total Purchases","Due Amount")
        self.tf, self.tree = styled_table(self, cols, height=14)
        self.tf.pack(fill="both", expand=True, padx=30, pady=(0,10))
        for col, w in zip(cols,[50,180,130,200,140,120]):
            self.tree.heading(col,text=col); self.tree.column(col,width=w,anchor="center")

        bf = ctk.CTkFrame(self, fg_color="transparent")
        bf.pack(anchor="w", padx=30, pady=(0,16))
        ctk.CTkButton(bf, text="💳 Mark Due as Paid", command=self._clear_due,
                      fg_color="#2d6a4f", hover_color="#40916c",
                      height=36, corner_radius=8).pack(side="left", padx=(0,8))
        ctk.CTkButton(bf, text="🔄 Refresh", command=self.load,
                      fg_color="#3d9be9", hover_color="#2980b9",
                      height=36, corner_radius=8).pack(side="left")
        self.load()

    def load(self):
        for r in self.tree.get_children(): self.tree.delete(r)
        conn = get_conn(); c = conn.cursor()
        c.execute("""
            SELECT cu.id, cu.name, cu.phone, cu.email,
                   COALESCE(SUM(s.total),0),
                   COALESCE(SUM(s.due_amount),0)
            FROM customers cu
            LEFT JOIN sales s ON s.customer_id = cu.id
            GROUP BY cu.id
            ORDER BY cu.id DESC
        """)
        for row in c.fetchall():
            self.tree.insert("","end", values=(
                row[0], row[1], row[2], row[3] or "—",
                f"Rs {row[4]:,.0f}", f"Rs {row[5]:,.0f}"))
        conn.close()

    def _clear_due(self):
        sel = self.tree.selection()
        if not sel:
            messagebox.showwarning("Select","Select a customer."); return
        cid = self.tree.item(sel[0])["values"][0]
        name = self.tree.item(sel[0])["values"][1]
        due  = self.tree.item(sel[0])["values"][5]
        if not messagebox.askyesno("Confirm",
            f"Mark all due bills for {name} as Paid?\nDue: {due}"):
            return
        conn = get_conn()
        conn.execute("""UPDATE sales SET paid=total, due_amount=0, status='Paid'
                        WHERE customer_id=? AND status='Due'""", (cid,))
        conn.commit(); conn.close()
        self.load()


class DueBillsPage(ctk.CTkFrame):
    def __init__(self, parent):
        super().__init__(parent, fg_color="transparent")
        self._build()

    def _build(self):
        ctk.CTkLabel(self, text="⏳  Due Bills",
                     font=("Segoe UI",24,"bold"),
                     text_color="#c77dff").pack(anchor="w", padx=30, pady=(22,4))
        ctk.CTkLabel(self, text="Customers with outstanding payments",
                     font=("Segoe UI",12), text_color="#666").pack(anchor="w", padx=30, pady=(0,12))

        cols = ("Bill No","Customer","Phone","Method","Total","Paid","Due","Date")
        self.tf, self.tree = styled_table(self, cols, height=15)
        self.tf.pack(fill="both", expand=True, padx=30, pady=(0,10))
        for col, w in zip(cols,[90,150,110,80,90,90,90,160]):
            self.tree.heading(col,text=col); self.tree.column(col,width=w,anchor="center")

        bf = ctk.CTkFrame(self, fg_color="transparent")
        bf.pack(anchor="w", padx=30, pady=(0,16))
        ctk.CTkButton(bf, text="✅ Mark Selected as Paid", command=self._mark_paid,
                      fg_color="#2d6a4f", hover_color="#40916c",
                      height=36, corner_radius=8).pack(side="left", padx=(0,8))
        ctk.CTkButton(bf, text="🧾 View Receipt", command=self._view_receipt,
                      fg_color="#3d9be9", hover_color="#2980b9",
                      height=36, corner_radius=8).pack(side="left", padx=(0,8))
        ctk.CTkButton(bf, text="🔄 Refresh", command=self.load,
                      fg_color="#555", hover_color="#666",
                      height=36, corner_radius=8).pack(side="left")
        self.load()

    def load(self):
        for r in self.tree.get_children(): self.tree.delete(r)
        conn = get_conn(); c = conn.cursor()
        c.execute("""SELECT id,bill_no,customer_name,
                            (SELECT phone FROM customers WHERE id=sales.customer_id),
                            payment_method,total,paid,due_amount,date
                     FROM sales WHERE status='Due' ORDER BY id DESC""")
        for row in c.fetchall():
            cid, bill, cname, phone, method, total, paid, due, date = row
            self.tree.insert("","end", iid=str(cid),
                values=(bill, cname or "—", phone or "—", method,
                        f"Rs {total:,.0f}", f"Rs {paid:,.0f}",
                        f"Rs {due:,.0f}", date))
        conn.close()

    def _mark_paid(self):
        sel = self.tree.selection()
        if not sel: messagebox.showwarning("Select","Select a bill."); return
        sid = int(sel[0])
        conn = get_conn()
        conn.execute("UPDATE sales SET paid=total,due_amount=0,status='Paid' WHERE id=?", (sid,))
        conn.commit(); conn.close()
        self.load()

    def _view_receipt(self):
        sel = self.tree.selection()
        if not sel: messagebox.showwarning("Select","Select a bill."); return
        ReceiptDialog(self, int(sel[0]))


class ReportsPage(ctk.CTkFrame):
    def __init__(self, parent):
        super().__init__(parent, fg_color="transparent")
        self._build()

    def _build(self):
        ctk.CTkLabel(self, text="📈  Sales Reports",
                     font=("Segoe UI",24,"bold"),
                     text_color="#52b788").pack(anchor="w", padx=30, pady=(22,4))

        self.sum_frame = ctk.CTkFrame(self, fg_color="transparent")
        self.sum_frame.pack(fill="x", padx=30, pady=(0,10))

        ctk.CTkLabel(self, text="All Transactions",
                     font=("Segoe UI",15,"bold"),
                     text_color="#ccc").pack(anchor="w", padx=30, pady=(6,6))

        cols = ("Bill No","Customer","Method","Total","Paid","Due","Status","Date")
        self.tf, self.tree = styled_table(self, cols, height=14)
        self.tf.pack(fill="both", expand=True, padx=30, pady=(0,8))
        for col, w in zip(cols,[90,140,90,90,90,90,70,160]):
            self.tree.heading(col,text=col); self.tree.column(col,width=w,anchor="center")

        bf = ctk.CTkFrame(self, fg_color="transparent")
        bf.pack(anchor="w", padx=30, pady=(0,14))
        ctk.CTkButton(bf, text="🧾 View Receipt", command=self._view_receipt,
                      fg_color="#3d9be9", hover_color="#2980b9",
                      height=36, corner_radius=8).pack(side="left")
        self.load()

    def load(self):
        for w in self.sum_frame.winfo_children(): w.destroy()
        conn = get_conn(); c = conn.cursor()
        c.execute("SELECT COUNT(*),COALESCE(SUM(total),0),COALESCE(SUM(paid),0),COALESCE(SUM(due_amount),0) FROM sales")
        cnt, rev, paid, due = c.fetchone()
        today = datetime.now().strftime("%Y-%m-%d")
        c.execute("SELECT COALESCE(SUM(total),0) FROM sales WHERE date LIKE ?", (today+"%",))
        today_rev = c.fetchone()[0]
        conn.close()

        for icon, lbl, val, color in [
            ("🔢","Transactions",    str(cnt),              "#52b788"),
            ("💰","Total Revenue",   f"Rs {rev:,.0f}",      "#f4a261"),
            ("✅","Total Collected", f"Rs {paid:,.0f}",     "#3d9be9"),
            ("⏳","Total Due",       f"Rs {due:,.0f}",      "#c77dff"),
            ("📅","Today's Rev",    f"Rs {today_rev:,.0f}", "#e07a5f"),
        ]:
            card = ctk.CTkFrame(self.sum_frame, fg_color="#1e2329",
                                corner_radius=12, height=82)
            card.pack(side="left", expand=True, fill="x", padx=6)
            card.pack_propagate(False)
            ctk.CTkLabel(card, text=f"{icon}  {val}",
                         font=("Segoe UI",16,"bold"), text_color=color).pack(pady=(16,2))
            ctk.CTkLabel(card, text=lbl, font=("Segoe UI",10),
                         text_color="#777").pack()

        for r in self.tree.get_children(): self.tree.delete(r)
        conn = get_conn(); c = conn.cursor()
        c.execute("""SELECT id,bill_no,customer_name,payment_method,total,paid,due_amount,status,date
                     FROM sales ORDER BY id DESC""")
        for row in c.fetchall():
            sid,bill,cname,method,total,paid,due,status,date = row
            self.tree.insert("","end", iid=str(sid),
                values=(bill, cname or "Walk-in", method,
                        f"Rs {total:,.0f}", f"Rs {paid:,.0f}",
                        f"Rs {due:,.0f}", status, date))
        conn.close()

    def _view_receipt(self):
        sel = self.tree.selection()
        if not sel: messagebox.showwarning("Select","Select a sale row."); return
        ReceiptDialog(self, int(sel[0]))


# ═══════════════════════════════════════════════════════════════════════════
#  MAIN APP
# ═══════════════════════════════════════════════════════════════════════════
class GroceryApp(ctk.CTk):
    def __init__(self):
        super().__init__()
        self.title(f"🛒  {STORE_NAME} — POS System")
        self.geometry("1260x760")
        self.minsize(960, 640)
        self.configure(fg_color="#12161c")
        init_db()
        self._build_ui()

    def _build_ui(self):
        sidebar = ctk.CTkFrame(self, width=230, fg_color="#1a1f28", corner_radius=0)
        sidebar.pack(side="left", fill="y")
        sidebar.pack_propagate(False)

        logo = ctk.CTkFrame(sidebar, fg_color="#2d6a4f", corner_radius=0, height=90)
        logo.pack(fill="x"); logo.pack_propagate(False)
        ctk.CTkLabel(logo, text="🛒", font=("Segoe UI",30)).pack(pady=(10,0))
        ctk.CTkLabel(logo, text="Qasim's Supermart",
                     font=("Segoe UI",13,"bold"), text_color="white").pack()

        ctk.CTkLabel(sidebar, text="NAVIGATION",
                     font=("Segoe UI",10,"bold"),
                     text_color="#444").pack(anchor="w", padx=20, pady=(16,4))

        nav_items = [
            ("📊","Dashboard",  DashboardPage),
            ("📦","Products",   ProductsPage),
            ("🛒","Billing",    BillingPage),
            ("📋","Inventory",  InventoryPage),
            ("👥","Customers",  CustomersPage),
            ("⏳","Due Bills",  DueBillsPage),
            ("📈","Reports",    ReportsPage),
        ]
        self.nav_btns = {}; self.pages = {}; self.active = None

        content = ctk.CTkFrame(self, fg_color="#12161c", corner_radius=0)
        content.pack(side="right", fill="both", expand=True)

        for icon, name, PageClass in nav_items:
            page = PageClass(content)
            self.pages[name] = page
            btn = ctk.CTkButton(sidebar,
                text=f"  {icon}  {name}", anchor="w",
                font=("Segoe UI",13), height=44, corner_radius=8,
                fg_color="transparent", hover_color="#2d6a4f",
                text_color="#bbbbbb",
                command=lambda n=name: self.show_page(n))
            btn.pack(fill="x", padx=10, pady=2)
            self.nav_btns[name] = btn

        ctk.CTkLabel(sidebar, text=f"v2.0  •  {datetime.now():%d %b %Y}",
                     font=("Segoe UI",10), text_color="#333").pack(
                         side="bottom", pady=12)

        self.show_page("Dashboard")

    def show_page(self, name):
        if self.active:
            self.pages[self.active].pack_forget()
            self.nav_btns[self.active].configure(fg_color="transparent",
                                                  text_color="#bbbbbb")
        page = self.pages[name]
        if hasattr(page,"refresh"): page.refresh()
        if hasattr(page,"load"):    page.load()
        page.pack(fill="both", expand=True)
        self.nav_btns[name].configure(fg_color="#2d6a4f", text_color="white")
        self.active = name


# ═══════════════════════════════════════════════════════════════════════════
#  ENTRY POINT
# ═══════════════════════════════════════════════════════════════════════════
if __name__ == "__main__":
    login = LoginWindow()
    login.mainloop()
    if login.logged_in:
        app = GroceryApp()
        app.mainloop()
