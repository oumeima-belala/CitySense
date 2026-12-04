"""Test de charge CitySense : débit d'écriture (Q1) et latence de lecture (Q2).
Usage : python load_test.py [capteurs=100] [mesures_par_capteur=500]
Les données de test utilisent des capteurs LTxxxxx et un jour ancien (J-20) :
elles ne polluent ni la liste des capteurs ni les graphiques du dashboard.
"""
import sys, time, random, datetime, csv, statistics
from cassandra import ConsistencyLevel
from cassandra.concurrent import execute_concurrent_with_args
from common import *

N_SENSORS = int(sys.argv[1]) if len(sys.argv) > 1 else 100
N_READINGS = int(sys.argv[2]) if len(sys.argv) > 2 else 500

s = connect()
ins1 = s.prepare("INSERT INTO readings_by_sensor (sensor_id,ts,aqi,pm25,pm10,no2,district_id) VALUES (?,?,?,?,?,?,?)")
ins2 = s.prepare("INSERT INTO readings_by_district (district_id,day,ts,sensor_id,aqi) VALUES (?,?,?,?,?)")
sel = s.prepare("SELECT * FROM readings_by_sensor WHERE sensor_id=? LIMIT 20")

day = datetime.datetime.utcnow().date() - datetime.timedelta(days=20)
start = datetime.datetime.combine(day, datetime.time(0, 0))
sensors = [(f"LT{i:05d}", DISTRICTS[i % len(DISTRICTS)]) for i in range(N_SENSORS)]

p1, p2 = [], []
for k in range(N_READINGS):
    ts = start + datetime.timedelta(minutes=k)
    for sid, dist in sensors:
        aqi = random.randint(20, 180)
        p1.append((sid, ts, aqi, aqi * 0.4, aqi * 0.7, random.uniform(10, 80), dist))
        p2.append((dist, day, ts, sid, aqi))
random.shuffle(p1)
random.shuffle(p2)
print(f"{N_SENSORS} capteurs x {N_READINGS} mesures = {len(p1)} lignes par table "
      f"({2 * len(p1)} écritures par essai)\n")

results = []
for cl_name, cl in [("ONE", ConsistencyLevel.ONE), ("LOCAL_QUORUM", ConsistencyLevel.LOCAL_QUORUM)]:
    for conc in (32, 128):
        ins1.consistency_level = ins2.consistency_level = cl
        t0 = time.time()
        r1 = execute_concurrent_with_args(s, ins1, p1, concurrency=conc, raise_on_first_error=False)
        r2 = execute_concurrent_with_args(s, ins2, p2, concurrency=conc, raise_on_first_error=False)
        dt = time.time() - t0
        errors = sum(1 for ok, _ in r1 + r2 if not ok)
        total = len(p1) + len(p2)
        row = (cl_name, conc, total, round(dt, 2), round(total / dt), errors)
        results.append(row)
        print(f"CL={cl_name:13s} concurrence={conc:4d} : {total} écritures en {dt:6.2f}s "
              f"-> {total / dt:8.0f} écritures/s, erreurs={errors}")

# Latence Q2 : 20 dernières mesures d'un capteur (une seule partition)
lat = []
for _ in range(300):
    sid = random.choice(sensors)[0]
    t0 = time.perf_counter()
    rows = list(s.execute(sel, (sid,)))
    lat.append((time.perf_counter() - t0) * 1000)
lat.sort()
p50, p95, p99 = lat[len(lat) // 2], lat[int(len(lat) * 0.95)], lat[int(len(lat) * 0.99)]
print(f"\nQ2 (20 dernières mesures) sur 300 requêtes : "
      f"moyenne={statistics.mean(lat):.1f} ms, p50={p50:.1f} ms, p95={p95:.1f} ms, p99={p99:.1f} ms")

with open("load_test_results.csv", "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["consistency", "concurrency", "writes", "seconds", "writes_per_sec", "errors"])
    w.writerows(results)
    w.writerow([])
    w.writerow(["q2_p50_ms", "q2_p95_ms", "q2_p99_ms"])
    w.writerow([round(p50, 1), round(p95, 1), round(p99, 1)])
print("Résultats enregistrés dans load_test_results.csv")