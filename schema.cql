CREATE KEYSPACE IF NOT EXISTS citysense
WITH replication = {'class':'NetworkTopologyStrategy','dc1':3};
USE citysense;

-- Q3 : métadonnées (upsert natif de Cassandra)
CREATE TABLE sensors (
  sensor_id text PRIMARY KEY,
  lat double, lon double,
  district_id text,
  status text,               -- 'active' | 'maintenance' | 'relocated'
  updated_at timestamp
);

-- Q1/Q2 : 30 jours = 2 592 000 s
CREATE TABLE readings_by_sensor (
  sensor_id text,
  ts timestamp,
  aqi int, pm25 double, pm10 double, no2 double,
  district_id text,          -- district déclaré par le capteur (GPS/passerelle)
  PRIMARY KEY ((sensor_id), ts)
) WITH CLUSTERING ORDER BY (ts DESC)
  AND default_time_to_live = 2592000
  AND compaction = {'class':'TimeWindowCompactionStrategy',
                    'compaction_window_unit':'DAYS',
                    'compaction_window_size':1};

-- Lecture par district + job Q5 (dénormalisation volontaire)
CREATE TABLE readings_by_district (
  district_id text,
  day date,
  ts timestamp,
  sensor_id text,
  aqi int,
  PRIMARY KEY ((district_id, day), ts, sensor_id)
) WITH default_time_to_live = 2592000
  AND compaction = {'class':'TimeWindowCompactionStrategy',
                    'compaction_window_unit':'DAYS',
                    'compaction_window_size':1};

-- Q4
CREATE TABLE spoofing_alerts (
  day date,
  detected_at timestamp,
  sensor_id text,
  district_a text, ts_a timestamp,
  district_b text, ts_b timestamp,
  PRIMARY KEY ((day), detected_at, sensor_id)
) WITH CLUSTERING ORDER BY (detected_at DESC, sensor_id ASC)
  AND default_time_to_live = 2592000;

-- Q5 : rapports quotidiens publiés (pas de TTL, ce sont des rapports)
CREATE TABLE daily_aqi_by_district (
  district_id text,
  day date,
  avg_aqi double,
  nb_readings bigint,
  computed_at timestamp,
  PRIMARY KEY ((district_id), day)
) WITH CLUSTERING ORDER BY (day DESC);

-- Table de démonstration TTL (60 s) pour la preuve visuelle
CREATE TABLE ttl_demo (
  id text, ts timestamp, note text,
  PRIMARY KEY (id, ts)
) WITH default_time_to_live = 60;