# Software License Tracker

CLI tool for tracking software licenses, seat assignments, and renewal alerts across a small engineering office. Built as a portfolio project for Software Administrator roles at AEC (Architecture/Engineering/Construction) firms.

## Commands

```bash
python tracker.py seed                                    # load sample data (8 AEC titles)
python tracker.py list                                    # all titles with seat usage
python tracker.py status                                  # alerts for near-capacity and expiring soon
python tracker.py assign --software "Procore" --user "Jane Smith"
python tracker.py unassign --software "Procore" --user "Jane Smith"
python tracker.py export                                  # CSV report to exports/
```

## Sample Output — `status`

```
📊 LICENSE STATUS REPORT
   Generated: 2026-03-24

⚠️  NEAR CAPACITY (≥80% seats used):
   Bluebeam Revu        10/10 seats (100%) — 0 available
   AutoCAD              8/8 seats (100%) — 0 available
   Revit                5/5 seats (100%) — 0 available

💰 Est. annual license spend: $22,472
```

## Software Tracked (seeded data)

AEC tools modeled on real engineering office software stacks: Procore, Bluebeam Revu, AutoCAD, Revit, Microsoft 365, Zoom, Adobe Acrobat, Slack.

## Schema

```
software(id, name, vendor, total_seats, cost_per_seat, expiration_date, category)
assignments(id, software_id, user_name, assigned_date)
```

## Skills Demonstrated

- Python: argparse CLI, sqlite3, csv export, date arithmetic
- SQL: JOINs, conditional logic, utilization calculations
- Business logic: capacity thresholds, expiration warnings, license cost tracking
- Admin context: seat assignment enforcement (blocks over-allocation), audit trail via assigned_date
