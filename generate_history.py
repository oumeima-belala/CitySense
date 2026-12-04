"""Génère un historique multi-jours (readings_by_sensor + readings_by_district)
puis lance le job Q5 pour chaque jour -> le graphique Q5 du dashboard a plusieurs jours.

Usage : python generate_history.py [--days 14] [--step 5] [--no-job]
  --days  nombre de jours d'historique avant aujourd'hui (max 29, TTL = 30 j)
  --step  une mesure toutes les N minutes par capteur (défaut 5)

Le TTL de chaque ligne est ajusté à son âge (30 j - âge) : une mesure vieille de
14 jours expire dans 16 jours, comme si elle avait été écrite à l'époque.
"""
import argparse, math, random, datetime
from cassandra import ConsistencyLevel
from cassandra.concurrent import execute_concurrent_with_args
from common import *
import daily_job

TTL_MAX = 2592000
BASE = {'D1': 45, 'D2': 70, 'D3': 95, 'D4': 60, 'D5': 110}   # AQI moyen typique / district

ap = argparse.ArgumentParser()
ap.add_argument("--days", type=int, default=14)
ap.add_argument("--step", type=int, default=5)
ap.add_argument("--no-job", action="store_true")
args = ap.parse_args()
if not 1 <= args.days <= 29:
    raise SystemExit("--days doit être entre 1 et 29 (TTL de 30 jours)")

s = connect()
sensors = {r.sensor_id: r.district_id for r in s.execute("SELECT sensor_id, district_id FROM sensors")}
if not sensors:
    raise SystemExit("Aucun capteur : lancez seed_sensors.py")

ins1 = s.prepare("INSERT INTO readings_by_sensor (sensor_id,ts,aqi,pm25,pm10,no2,district_id) "
                 "VALUES (?,?,?,?,?,?,?) USING TTL ?")
ins2 = s.prepare("INSERT INTO readings_by_district (district_id,day,ts,sensor_id,aqi) "
                 "VALUES (?,?,?,?,?) USING TTL ?")
ins1.consistency_level = ins2.consistency_level = ConsistencyLevel.LOCAL_QUORUM

now = datetime.datetime.utcnow()
today = now.date()
total = 0

for ago in range(args.days, -1, -1):
    day = today - datetime.timedelta(days=ago)
    # niveau de pollution propre à chaque (district, jour) -> barres différentes
    factor = {d: random.uniform(0.75, 1.3) for d in DISTRICTS}
    start = datetime.datetime.combine(day, datetime.time(0, 0))
    end = min(start + datetime.timedelta(days=1), now)
    p1, p2 = [], []
    ts = start
    while ts < end:
        ttl = TTL_MAX - int((now - ts).total_seconds())
        if ttl > 0:
            # pic de pollution aux heures de pointe (~8h et ~18h)
            rush = 1 + 0.25 * math.sin((ts.hour + ts.minute / 60 - 8) / 24 * 2 * math.pi * 2)
            for sid, dist in sensors.items():
                aqi = int(min(300, max(10, BASE[dist] * factor[dist] * rush + random.gauss(0, 8))))
                p1.append((sid, ts, aqi, aqi * 0.4, aqi * 0.7, random.uniform(10, 80), dist, ttl))
                p2.append((dist, day, ts, sid, aqi, ttl))
        ts += datetime.timedelta(minutes=args.step)
    r1 = execute_concurrent_with_args(s, ins1, p1, concurrency=100, raise_on_first_error=False)
    r2 = execute_concurrent_with_args(s, ins2, p2, concurrency=100, raise_on_first_error=False)
    errors = sum(1 for ok, _ in r1 + r2 if not ok)
    total += len(p1)
    print(f"{day} : {len(p1)} mesures x 2 tables, erreurs={errors}")

print(f"\nHistorique généré : {total} mesures par table")

if not args.no_job:
    print("\nCalcul Q5 pour chaque jour (daily_job.py)...")
    for ago in range(args.days, -1, -1):
        daily_job.daily_job(today - datetime.timedelta(days=ago))
    print("Q5 terminé : rafraîchissez le dashboard.")