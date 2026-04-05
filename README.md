# 🛒 Qasim's Supermart — POS System v2.0

A fully-featured Python Point of Sale system with login, payments, receipts, and customer management.

---

## 🚀 Quick Start

```bash
pip install customtkinter
python main.py
```

### Default Login Credentials
| Username | Password |
|---|---|
| `admin` | `1234` |
| `cashier` | `0000` |

---

## ✨ New Features in v2.0

| Feature | Details |
|---|---|
| 🔐 **Login Screen** | Username + password with "Qasim's Supermart" branding |
| 💵 **Cash Payment** | Enter amount tendered → auto-calculates change |
| 💳 **Card Payment** | Collects customer name, phone, email, address |
| ⏳ **Pay Later / Due** | Partial advance + tracks remaining due amount |
| 🧾 **Receipt** | Full itemized receipt after every sale |
| 🖨️ **Print Receipt** | Sends to printer OR saves as .txt file |
| 👥 **Customer Records** | All card/due customers with purchase history |
| ⏳ **Due Bills Page** | All unpaid bills — mark as paid, view receipt |
| 💾 **Database** | All purchases saved to SQLite automatically |

---

## 📁 Project Structure

```
grocery_store_v2/
├── main.py          ← Complete application
├── grocery.db       ← SQLite database (auto-created)
├── requirements.txt
└── README.md
```

---

## 🗄️ Database Tables

| Table | Purpose |
|---|---|
| `products` | Product catalog |
| `customers` | Card & due-payer info |
| `sales` | Every transaction (bill no, method, paid, due) |
| `sale_items` | Line items for each sale |

---

## 🎓 What You Learn

- **OOP in Python** — each page is a class
- **SQLite CRUD** — create, read, update, delete
- **GUI events** — buttons, dialogs, treeviews
- **Modular design** — payment dialog, receipt dialog separated
- **Real-world flow** — login → billing → payment → receipt

---

Made with ❤️ for Qasim's Supermart
