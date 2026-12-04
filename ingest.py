from common import *
import random, datetime, time
from cassandra.concurrent import execute_concurrent_with_args
from cassandra import ConsistencyLevel

s = connect()
ins1 = s.prepare("INSERT INTO readings_by_sensor (sensor_id,ts,aqi,pm25,pm10,no2,district_id) VALUES (?,?,?,?,?,?,?)")
ins2 = s.prepare("INSERT INTO readings_by_district (district_id,day,ts,sensor_id,aqi) VALUES (?,?,?,?,?)")
ins1.consistency_level = ins2.consistency_level = ConsistencyLevel.LOCAL_QUORUM

meta = {r.sensor_id: r.district_id for r in s.execute("SELECT sensor_id,district_id FROM sensors")}
now = datetime.datetime.utcnow().replace(second=0, microsecond=0)
p1, p2 = [], []
for minute in range(10):
    ts = now - datetime.timedelta(minutes=9-minute)
    for sid, dist in meta.items():
        # spoofing simulé : S007 change de district à la minute 5
        d = 'D5' if (sid == 'S007' and minute >= 7) else dist
        aqi = random.randint(20, 180)
        p1.append((sid, ts, aqi, aqi*0.4, aqi*0.7, random.uniform(10,80), d))
        p2.append((d, ts.date(), ts, sid, aqi))

t0 = time.time()
execute_concurrent_with_args(s, ins1, p1, concurrency=100)
execute_concurrent_with_args(s, ins2, p2, concurrency=100)
print(f"{len(p1)} mesures insérées en {time.time()-t0:.3f}s")