from common import *
import datetime
import sys

s = connect()
sel = s.prepare("SELECT aqi FROM readings_by_district WHERE district_id=? AND day=?")
ins = s.prepare("INSERT INTO daily_aqi_by_district (district_id,day,avg_aqi,nb_readings,computed_at) VALUES (?,?,?,?,?)")

def daily_job(day):
    for d in DISTRICTS:
        vals = [r.aqi for r in s.execute(sel, (d, day))]
        if vals:
            s.execute(ins, (d, day, sum(vals) / len(vals), len(vals), datetime.datetime.utcnow()))
            print(f"{day} {d}: moyenne={sum(vals)/len(vals):.1f} sur {len(vals)} mesures")

if __name__ == "__main__":
    # sans argument : aujourd'hui ; sinon : python daily_job.py 2026-11-25
    if len(sys.argv) > 1:
        day = datetime.date.fromisoformat(sys.argv[1])
    else:
        day = datetime.datetime.utcnow().date()
    daily_job(day)