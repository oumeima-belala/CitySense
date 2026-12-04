from common import *
import datetime
s = connect()

# Q2 : 20 dernières mesures d'un capteur (déjà triées DESC par la clé de clustering)
def last20(sensor_id):
    return list(s.execute("SELECT * FROM readings_by_sensor WHERE sensor_id=%s LIMIT 20", (sensor_id,)))

# Q3 : mise à jour des métadonnées (cohérence forte)
def update_sensor(sensor_id, lat=None, lon=None, district=None, status=None):
    stmt = SimpleStatement(
        "UPDATE sensors SET lat=%s, lon=%s, district_id=%s, status=%s, updated_at=%s WHERE sensor_id=%s",
        consistency_level=ConsistencyLevel.LOCAL_QUORUM)
    s.execute(stmt, (lat, lon, district, status, datetime.datetime.utcnow(), sensor_id))

# Q6 : mesures dans la dernière heure
def count_last_hour(sensor_id):
    since = datetime.datetime.utcnow() - datetime.timedelta(hours=1)
    return s.execute("SELECT COUNT(*) FROM readings_by_sensor WHERE sensor_id=%s AND ts>%s",
                     (sensor_id, since)).one()[0]