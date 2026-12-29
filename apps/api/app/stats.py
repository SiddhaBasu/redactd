"""Prints the anonymous usage totals.   python -m app.stats [days]   (on Fly: fly ssh console -a redactd-api)"""
import sys, time
from . import db

def main(days: int = 14):
    db.init_db()
    rows = db.counts(time.strftime("%Y-%m-%d", time.gmtime(time.time() - (days - 1) * 86400)))
    for day, event, n in rows: print(f"{day}  {event:<14} {n}")
    if not rows: print("Nothing counted yet.")

if __name__ == "__main__":
    main(int(sys.argv[1]) if len(sys.argv) > 1 else 14)
