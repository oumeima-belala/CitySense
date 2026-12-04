import random, datetime
from common import *
s = connect()
ins = s.prepare("INSERT INTO sensors (sensor_id,lat,lon,district_id,status,updated_at) VALUES (?,?,?,?,?,?)")
for i in range(1, 11):
    s.execute(ins, (f"S{i:03d}", 36.3+random.random()/10, 6.6+random.random()/10,
                    DISTRICTS[i % 5], 'active', datetime.datetime.utcnow()))