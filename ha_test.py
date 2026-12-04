"""Test de haute disponibilité : écrit 1 mesure par seconde et affiche OK / ECHEC.
Usage : python ha_test.py [LOCAL_QUORUM|ONE|ALL]     (Ctrl+C pour arrêter)
Pendant que ce script tourne, arrêtez / relancez des nœuds avec docker stop / start.
"""
import sys, time, random, datetime
from cassandra import ConsistencyLevel
from common import *

CL_NAME = sys.argv[1].upper() if len(sys.argv) > 1 else "LOCAL_QUORUM"
CL = getattr(ConsistencyLevel, CL_NAME)

s = connect()
ins = s.prepare("INSERT INTO readings_by_sensor (sensor_id,ts,aqi,pm25,pm10,no2,district_id) VALUES (?,?,?,?,?,?,?)")
ins.consistency_level = CL

ok = fail = 0
print(f"Écriture d'une mesure/s sur HA001 avec CL={CL_NAME} (Ctrl+C pour arrêter)\n")
try:
    while True:
        ts = datetime.datetime.utcnow().replace(microsecond=0)
        aqi = random.randint(20, 180)
        t0 = time.perf_counter()
        try:
            s.execute(ins, ("HA001", ts, aqi, aqi * 0.4, aqi * 0.7, 30.0, "D1"), timeout=5)
            ok += 1
            print(f"{ts:%H:%M:%S}  OK     ({(time.perf_counter() - t0) * 1000:.0f} ms)   total OK={ok} ECHEC={fail}")
        except Exception as e:
            fail += 1
            print(f"{ts:%H:%M:%S}  ECHEC  {type(e).__name__}   total OK={ok} ECHEC={fail}")
        time.sleep(1)
except KeyboardInterrupt:
    print(f"\nRésumé CL={CL_NAME} : {ok} écritures réussies, {fail} échecs")