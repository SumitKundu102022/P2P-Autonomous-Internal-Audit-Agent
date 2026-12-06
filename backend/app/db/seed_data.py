import os
import random
from datetime import datetime, timedelta
import psycopg2
from faker import Faker
from app.config import DATABASE_URL

fake = Faker("en_IN")


def seed_database():
    conn = psycopg2.connect(DATABASE_URL)
    cur = conn.cursor()

    employees_data = [
        ("Aarav Sharma", "Procurement", "Buyer", 25000.00),
        ("Priya Nair", "Procurement", "Buyer", 25000.00),
        ("Rohan Mehta", "Finance", "Manager", 50000.00),
        ("Sneha Kulkarni", "Finance", "Manager", 50000.00),
        ("Vikram Deshmukh", "Executive", "VP", 500000.00),
        ("Ananya Iyer", "Accounts Payable", "AP_Clerk", 15000.00),
    ]
    cur.executemany(
        """
        INSERT INTO employees (full_name, department, role, approval_limit)
        VALUES (%s, %s, %s, %s)
        """,
        employees_data,
    )

    cur.execute("SELECT emp_id, role, approval_limit FROM employees")
    emps = cur.fetchall()
    buyers = [e[0] for e in emps if e[1] == "Buyer"]
    managers = [e[0] for e in emps if e[1] == "Manager"]
    vps = [e[0] for e in emps if e[1] == "VP"]
    rohan_id = managers[0]

    categories = ["IT Hardware", "Office Supplies", "Cloud Services", "Logistics", "Consulting"]
    vendor_ids = []
    for i in range(15):
        creator = rohan_id if i == 0 else random.choice(buyers)
        v_name = "Apex Supplies Pvt Ltd" if i == 0 else fake.company()
        cur.execute(
            """
            INSERT INTO vendors (vendor_name, category, bank_account_number, created_by, is_approved)
            VALUES (%s, %s, %s, %s, %s) RETURNING vendor_id
            """,
            (v_name, random.choice(categories), fake.bban(), creator, True),
        )
        vendor_ids.append(cur.fetchone()[0])

    apex_vendor_id = vendor_ids[0]

    base_date = datetime.now() - timedelta(days=90)
    for i in range(200):
        v_id = random.choice(vendor_ids[1:])
        buyer = random.choice(buyers)
        amount = round(random.uniform(5000, 42000), 2)
        approver = random.choice(managers) if amount <= 50000 else vps[0]
        po_date = (base_date + timedelta(days=random.randint(1, 80))).date()

        cur.execute(
            """
            INSERT INTO purchase_orders (vendor_id, created_by, approved_by, po_amount, po_date)
            VALUES (%s, %s, %s, %s, %s) RETURNING po_id
            """,
            (v_id, buyer, approver, amount, po_date),
        )
        po_id = cur.fetchone()[0]

        inv_date = po_date + timedelta(days=random.randint(2, 10))
        submitted_at = datetime.combine(inv_date, datetime.min.time()) + timedelta(
            hours=random.randint(9, 17), minutes=random.randint(0, 59)
        )

        cur.execute(
            """
            INSERT INTO invoices (invoice_number, po_id, vendor_id, invoice_amount, invoice_date, submitted_at, approved_by, status)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
            """,
            (f"INV-{1000 + i}", po_id, v_id, amount, inv_date, submitted_at, approver, "PAID"),
        )

    today = datetime.now().date()

    # Scenario A: Duplicate Invoice
    dup_vendor = vendor_ids[2]
    cur.execute(
        "INSERT INTO purchase_orders (vendor_id, created_by, approved_by, po_amount, po_date) VALUES (%s, %s, %s, %s, %s) RETURNING po_id",
        (dup_vendor, buyers[0], managers[1], 38400.00, today - timedelta(days=10)),
    )
    dup_po = cur.fetchone()[0]
    for idx, inv_no in enumerate(["INV-DUP-901", "INV-DUP-901A"]):
        cur.execute(
            """
            INSERT INTO invoices (invoice_number, po_id, vendor_id, invoice_amount, invoice_date, submitted_at, approved_by, status)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
            """,
            (inv_no, dup_po, dup_vendor, 38400.00, today - timedelta(days=5 - idx), datetime.now() - timedelta(days=5 - idx), managers[1], "PAID"),
        )

    # Scenario B: Split Purchase
    for idx in range(3):
        inv_dt = today - timedelta(days=3 - idx)
        cur.execute(
            "INSERT INTO purchase_orders (vendor_id, created_by, approved_by, po_amount, po_date) VALUES (%s, %s, %s, %s, %s) RETURNING po_id",
            (apex_vendor_id, buyers[1], managers[1], 49500.00, inv_dt),
        )
        split_po = cur.fetchone()[0]
        cur.execute(
            """
            INSERT INTO invoices (invoice_number, po_id, vendor_id, invoice_amount, invoice_date, submitted_at, approved_by, status)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
            """,
            (f"INV-SPL-884{idx}", split_po, apex_vendor_id, 49500.00, inv_dt, datetime.combine(inv_dt, datetime.min.time()) + timedelta(hours=14), managers[1], "PENDING"),
        )

    # Scenario C: SoD Violation
    cur.execute(
        "INSERT INTO purchase_orders (vendor_id, created_by, approved_by, po_amount, po_date) VALUES (%s, %s, %s, %s, %s) RETURNING po_id",
        (apex_vendor_id, buyers[0], rohan_id, 46000.00, today - timedelta(days=2)),
    )
    sod_po = cur.fetchone()[0]
    cur.execute(
        """
        INSERT INTO invoices (invoice_number, po_id, vendor_id, invoice_amount, invoice_date, submitted_at, approved_by, status)
        VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
        """,
        ("INV-SOD-7701", sod_po, apex_vendor_id, 46000.00, today - timedelta(days=1), datetime.now() - timedelta(days=1), rohan_id, "PENDING"),
    )

    # Scenario D: Subtle ML Anomaly (No-PO, high amount, Sunday 2:15 AM)
    sunday_2am = datetime.now() - timedelta(days=(datetime.now().weekday() + 1) % 7)
    sunday_2am = sunday_2am.replace(hour=2, minute=15, second=0, microsecond=0)
    cur.execute(
        """
        INSERT INTO invoices (invoice_number, po_id, vendor_id, invoice_amount, invoice_date, submitted_at, approved_by, status)
        VALUES (%s, NULL, %s, %s, %s, %s, %s, %s)
        """,
        ("INV-ANOM-9999", vendor_ids[3], 145000.00, sunday_2am.date(), sunday_2am, vps[0], "PENDING"),
    )

    conn.commit()
    cur.close()
    conn.close()
    print("Seeded 200 normal P2P records + 4 injected control-failure scenarios successfully.")


if __name__ == "__main__":
    seed_database()
