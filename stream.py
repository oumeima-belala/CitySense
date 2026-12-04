"""Producteur live : chaque capteur émet 1 mesure par minute (Q1 en continu).
Alimente la jauge Q6, le panneau Q2 et la détection de spoofing Q4 du dashboard.

Usage : python stream.py [--interval 60] [--spoof-every 10] [--no-detect]
  --interval     secondes entre deux cycles (60 = réaliste ; 5 pour une démo rapide)
  --spoof-every  tous les N cycles, un capteur aléatoire déclare un autre district (0 = jamais)
  --no-detect    ne lance pas detect_spoofing après chaque cycle
Ctrl+C pour arrêter. Tolère la panne d'un nœud (LOCAL_QUORUM, RF=3).
"""
import argparse, random, time, datetime
from cassandra import ConsistencyLevel
from cassandra.concurrent import execute_concurrent_with_args
from common import *
import detect_spoofing

ap = argparse.ArgumentParser()
ap.add_argument("--interval", type=int, default=60)
ap.add_argument("--spoof-every", type=int, default=10)
ap.add_argument("--no-detect", action="store_true")
args = ap.parse_args()

s = connect()
ins1 = s.prepare("INSERT INTO readings_by_sensor (sensor_id,ts,aqi,pm25,pm10,no2,district_id) VALUES (?,?,?,?,?,?,?)")
ins2 = s.prepare("INSERT INTO readings_by_district (district_id,day,ts,sensor_id,aqi) VALUES (?,?,?,?,?)")
ins1.consistency_level = ins2.consistency_level = ConsistencyLevel.LOCAL_QUORUM

cycle = ok_total = err_total = 0
print(f"Streaming : 1 mesure/capteur toutes les {args.interval}s (Ctrl+C pour arrêter)\n")
try:
    while True:
        cycle += 1
        t0 = time.time()
        # relu à chaque cycle : un capteur déplacé via Q3 change de district
        meta = {r.sensor_id: r.district_id for r in s.execute("SELECT sensor_id, district_id FROM sensors")}
        now = datetime.datetime.utcnow()
        ts = now.replace(microsecond=0) if args.interval < 60 else now.replace(second=0, microsecond=0)
        spoofed = None
        if args.spoof_every and cycle % args.spoof_every == 0 and meta:
            spoofed = random.choice(list(meta))
        p1, p2 = [], []
        for sid, dist in meta.items():
            d = random.choice([x for x in DISTRICTS if x != dist]) if sid == spoofed else dist
            aqi = random.randint(20, 180)
            p1.append((sid, ts, aqi, aqi * 0.4, aqi * 0.7, random.uniform(10, 80), d))
            p2.append((d, ts.date(), ts, sid, aqi))
        r1 = execute_concurrent_with_args(s, ins1, p1, concurrency=50, raise_on_first_error=False)
        r2 = execute_concurrent_with_args(s, ins2, p2, concurrency=50, raise_on_first_error=False)
        err = sum(1 for ok, _ in r1 + r2 if not ok)
        ok_total += len(p1) + len(p2) - err
        err_total += err
        print(f"{ts:%H:%M:%S}  cycle {cycle}: {len(p1)} mesures, erreurs={err}"
              + (f"  [spoofing simulé : {spoofed}]" if spoofed else ""))
        if not args.no_detect:
            try:
                detect_spoofing.run()
            except Exception as e:
                print("  detect_spoofing :", type(e).__name__)
        time.sleep(max(0, args.interval - (time.time() - t0)))
except KeyboardInterrupt:
    print(f"\nArrêt : {ok_total} écritures réussies, {err_total} échecs")