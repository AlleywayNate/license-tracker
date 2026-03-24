"""
Software License Tracker CLI
Tracks software titles, license counts, assigned users, expiration dates.
Alerts when licenses are near capacity or expiring soon.
Exports to CSV. Built for a 10-person engineering office context.

Usage:
    python tracker.py seed
    python tracker.py list
    python tracker.py status
    python tracker.py assign --software "Procore" --user "Jane Smith"
    python tracker.py unassign --software "Procore" --user "Jane Smith"
    python tracker.py export
"""
import sqlite3, csv, os, sys, argparse
from datetime import date, datetime, timedelta

DB = os.path.join(os.path.dirname(__file__), "data", "licenses.db")
EXPORTS = os.path.join(os.path.dirname(__file__), "exports")
WARN_DAYS = 30      # alert if expiring within this many days
WARN_PCT  = 80      # alert if seat usage >= this percent

SCHEMA = """
CREATE TABLE IF NOT EXISTS software (
    id INTEGER PRIMARY KEY,
    name TEXT NOT NULL UNIQUE,
    vendor TEXT,
    total_seats INTEGER NOT NULL,
    cost_per_seat REAL,
    expiration_date TEXT,
    category TEXT
);
CREATE TABLE IF NOT EXISTS assignments (
    id INTEGER PRIMARY KEY,
    software_id INTEGER REFERENCES software(id),
    user_name TEXT NOT NULL,
    assigned_date TEXT NOT NULL,
    UNIQUE(software_id, user_name)
);
"""

SEED_SOFTWARE = [
    ("Procore", "Procore Technologies", 15, 249.00, "2026-12-31", "Project Management"),
    ("Bluebeam Revu", "Bluebeam", 10, 349.00, "2026-09-30", "Document Management"),
    ("AutoCAD", "Autodesk", 8, 220.00, "2026-06-15", "CAD/Design"),
    ("Revit", "Autodesk", 5, 310.00, "2026-06-15", "BIM"),
    ("Microsoft 365", "Microsoft", 20, 22.00, "2027-01-31", "Productivity"),
    ("Zoom", "Zoom Video", 20, 15.99, "2026-11-30", "Communication"),
    ("Adobe Acrobat", "Adobe", 6, 179.88, "2026-08-31", "Document Management"),
    ("Slack", "Salesforce", 20, 7.25, "2026-10-31", "Communication"),
]

SEED_ASSIGNMENTS = [
    ("Procore",       ["Alice Johnson","Bob Martinez","Carol Lee","David Kim","Eve Patel",
                       "Frank Torres","Grace Ng","Hank Brown","Iris Chen","Jack Williams",
                       "Karen Scott","Liam Davis","Mia Wilson"]),
    ("Bluebeam Revu", ["Alice Johnson","Bob Martinez","Carol Lee","David Kim","Eve Patel",
                       "Frank Torres","Grace Ng","Hank Brown","Iris Chen","Jack Williams"]),
    ("AutoCAD",       ["Bob Martinez","Carol Lee","David Kim","Eve Patel","Frank Torres",
                       "Grace Ng","Hank Brown","Iris Chen"]),
    ("Revit",         ["Bob Martinez","Carol Lee","David Kim","Eve Patel","Frank Torres"]),
    ("Microsoft 365", ["Alice Johnson","Bob Martinez","Carol Lee","David Kim","Eve Patel",
                       "Frank Torres","Grace Ng","Hank Brown","Iris Chen","Jack Williams",
                       "Karen Scott","Liam Davis","Mia Wilson","Nina Ross","Oscar Reyes"]),
    ("Zoom",          ["Alice Johnson","Bob Martinez","Carol Lee","David Kim","Eve Patel",
                       "Frank Torres","Grace Ng","Hank Brown","Iris Chen","Jack Williams",
                       "Karen Scott","Liam Davis","Mia Wilson","Nina Ross","Oscar Reyes",
                       "Paul Adams","Quinn Baker","Rachel Clark"]),
    ("Adobe Acrobat", ["Alice Johnson","Bob Martinez","Carol Lee","David Kim","Eve Patel","Frank Torres"]),
    ("Slack",         ["Alice Johnson","Bob Martinez","Carol Lee","David Kim","Eve Patel",
                       "Frank Torres","Grace Ng","Hank Brown","Iris Chen","Jack Williams",
                       "Karen Scott","Liam Davis","Mia Wilson","Nina Ross","Oscar Reyes",
                       "Paul Adams","Quinn Baker","Rachel Clark"]),
]

def get_conn():
    os.makedirs(os.path.dirname(DB), exist_ok=True)
    conn = sqlite3.connect(DB)
    conn.row_factory = sqlite3.Row
    return conn

def cmd_seed(_):
    conn = get_conn()
    conn.executescript(SCHEMA)
    conn.execute("DELETE FROM assignments")
    conn.execute("DELETE FROM software")
    for row in SEED_SOFTWARE:
        conn.execute("INSERT INTO software(name,vendor,total_seats,cost_per_seat,expiration_date,category) VALUES (?,?,?,?,?,?)", row)
    for sw_name, users in SEED_ASSIGNMENTS:
        sw = conn.execute("SELECT id FROM software WHERE name=?", (sw_name,)).fetchone()
        if sw:
            for u in users:
                conn.execute("INSERT OR IGNORE INTO assignments(software_id,user_name,assigned_date) VALUES (?,?,?)",
                             (sw["id"], u, date.today().isoformat()))
    conn.commit(); conn.close()
    print(f"Seeded {len(SEED_SOFTWARE)} software titles.")

def cmd_list(_):
    conn = get_conn()
    rows = conn.execute("""
        SELECT s.name, s.vendor, s.total_seats, s.cost_per_seat, s.expiration_date, s.category,
               COUNT(a.id) AS used_seats
        FROM software s LEFT JOIN assignments a ON s.id=a.software_id
        GROUP BY s.id ORDER BY s.category, s.name
    """).fetchall()
    conn.close()
    fmt = "{:<20} {:<18} {:>6} {:>5} {:>12} {:<22}"
    print(fmt.format("Software","Vendor","Seats","Used","Expires","Category"))
    print("-"*90)
    for r in rows:
        pct = r["used_seats"]/r["total_seats"]*100
        flag = " ⚠️" if pct >= WARN_PCT else ""
        print(fmt.format(r["name"][:19], r["vendor"][:17],
                         r["total_seats"], r["used_seats"],
                         r["expiration_date"], r["category"]) + flag)

def cmd_status(_):
    conn = get_conn()
    rows = conn.execute("""
        SELECT s.*, COUNT(a.id) AS used_seats
        FROM software s LEFT JOIN assignments a ON s.id=a.software_id
        GROUP BY s.id
    """).fetchall()
    conn.close()

    today = date.today()
    expiring = [r for r in rows if r["expiration_date"] and
                (datetime.strptime(r["expiration_date"],"%Y-%m-%d").date()-today).days <= WARN_DAYS]
    over_capacity = [r for r in rows if r["used_seats"]/r["total_seats"]*100 >= WARN_PCT]
    
    print("\n📊 LICENSE STATUS REPORT")
    print(f"   Generated: {today.isoformat()}\n")

    if over_capacity:
        print(f"⚠️  NEAR CAPACITY (≥{WARN_PCT}% seats used):")
        for r in over_capacity:
            pct = r["used_seats"]/r["total_seats"]*100
            available = r["total_seats"] - r["used_seats"]
            print(f"   {r['name']:<20} {r['used_seats']}/{r['total_seats']} seats ({pct:.0f}%) — {available} available")
    else:
        print("✅  No titles near capacity.")

    print()
    if expiring:
        print(f"🗓️  EXPIRING WITHIN {WARN_DAYS} DAYS:")
        for r in expiring:
            days = (datetime.strptime(r["expiration_date"],"%Y-%m-%d").date()-today).days
            print(f"   {r['name']:<20} expires {r['expiration_date']} ({days} days)")
    else:
        print(f"✅  No titles expiring within {WARN_DAYS} days.")

    total_annual = sum((r["cost_per_seat"] or 0) * r["total_seats"] * 12
                       if r["cost_per_seat"] and r["cost_per_seat"] < 100 else
                       (r["cost_per_seat"] or 0) * r["total_seats"]
                       for r in rows)
    print(f"\n💰 Est. annual license spend: ${total_annual:,.0f}")

def cmd_assign(args):
    conn = get_conn()
    sw = conn.execute("SELECT * FROM software WHERE name=?", (args.software,)).fetchone()
    if not sw:
        print(f"Software '{args.software}' not found."); conn.close(); return
    used = conn.execute("SELECT COUNT(*) as c FROM assignments WHERE software_id=?", (sw["id"],)).fetchone()["c"]
    if used >= sw["total_seats"]:
        print(f"⚠️  No seats available for {args.software} ({used}/{sw['total_seats']} used)."); conn.close(); return
    try:
        conn.execute("INSERT INTO assignments(software_id,user_name,assigned_date) VALUES (?,?,?)",
                     (sw["id"], args.user, date.today().isoformat()))
        conn.commit()
        print(f"✅ Assigned {args.software} to {args.user}. ({used+1}/{sw['total_seats']} seats used)")
    except sqlite3.IntegrityError:
        print(f"{args.user} already has a {args.software} license.")
    conn.close()

def cmd_unassign(args):
    conn = get_conn()
    sw = conn.execute("SELECT id FROM software WHERE name=?", (args.software,)).fetchone()
    if not sw:
        print(f"Software '{args.software}' not found."); conn.close(); return
    result = conn.execute("DELETE FROM assignments WHERE software_id=? AND user_name=?",
                          (sw["id"], args.user))
    conn.commit()
    if result.rowcount:
        print(f"✅ Unassigned {args.software} from {args.user}.")
    else:
        print(f"No assignment found for {args.user} → {args.software}.")
    conn.close()

def cmd_export(_):
    conn = get_conn()
    rows = conn.execute("""
        SELECT s.name, s.vendor, s.category, s.total_seats, s.cost_per_seat,
               s.expiration_date, COUNT(a.id) AS used_seats,
               s.total_seats - COUNT(a.id) AS available_seats,
               ROUND(COUNT(a.id)*100.0/s.total_seats,1) AS utilization_pct
        FROM software s LEFT JOIN assignments a ON s.id=a.software_id
        GROUP BY s.id ORDER BY utilization_pct DESC
    """).fetchall()
    conn.close()

    os.makedirs(EXPORTS, exist_ok=True)
    path = os.path.join(EXPORTS, f"license-report-{date.today().isoformat()}.csv")
    with open(path,"w",newline="") as f:
        w = csv.DictWriter(f, fieldnames=rows[0].keys())
        w.writeheader(); w.writerows(dict(r) for r in rows)
    print(f"Exported → {path}")

def main():
    p = argparse.ArgumentParser(description="Software License Tracker")
    sub = p.add_subparsers(dest="command")
    sub.add_parser("seed")
    sub.add_parser("list")
    sub.add_parser("status")
    a = sub.add_parser("assign")
    a.add_argument("--software", required=True); a.add_argument("--user", required=True)
    u = sub.add_parser("unassign")
    u.add_argument("--software", required=True); u.add_argument("--user", required=True)
    sub.add_parser("export")
    args = p.parse_args()
    {"seed":cmd_seed,"list":cmd_list,"status":cmd_status,
     "assign":cmd_assign,"unassign":cmd_unassign,"export":cmd_export}.get(
        args.command, lambda _: p.print_help())(args)

if __name__ == "__main__":
    main()
