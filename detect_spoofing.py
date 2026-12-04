from common import *
import datetime, time
s = connect()
sel = s.prepare("SELECT ts, district_id FROM readings_by_sensor WHERE sensor_id=? AND ts>?")
sel_alerts = s.prepare("SELECT sensor_id FROM spoofing_alerts WHERE day=? AND detected_at>?")
ins = s.prepare("INSERT INTO spoofing_alerts (day,detected_at,sensor_id,district_a,ts_a,district_b,ts_b) VALUES (?,?,?,?,?,?,?)")

def run(window_min=5):
    now = datetime.datetime.utcnow()
    since = now - datetime.timedelta(minutes=window_min)
    # capteurs déjà signalés dans la fenêtre : évite les alertes en double
    # quand le script est relancé en boucle (stream.py)
    already = set()
    for day in {now.date(), since.date()}:
        already |= {r.sensor_id for r in s.execute(sel_alerts, (day, since))}
    for sid in [r.sensor_id for r in s.execute("SELECT sensor_id FROM sensors")]:
        if sid in already:
            continue
        rows = list(s.execute(sel, (sid, since)))   # ordre ts DESC
        if len({r.district_id for r in rows}) > 1:
            a, b = rows[0], next(r for r in rows if r.district_id != rows[0].district_id)
            s.execute(ins, (now.date(), now, sid, a.district_id, a.ts, b.district_id, b.ts))
            print("ALERTE", sid, a.district_id, b.district_id)

if __name__ == "__main__":
    run()