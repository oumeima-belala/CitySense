# CitySense : ordre d'exécution

```bash
docker compose up -d
docker exec -i cass1 cqlsh < schema.cql          # (attendre que les 3 nœuds soient UN)
pip install cassandra-driver streamlit streamlit-autorefresh pandas plotly

python seed_sensors.py
python generate_history.py --days 14             # historique multi-jours + Q5 par jour
python stream.py                                 # producteur live (terminal dédié)
streamlit run dashboard.py                       # autre terminal
```

## Execution des noeuds

```bash
# TTL 30 j + TWCS (une capture par table : pas DESCRIBE KEYSPACE, qui est tronqué)
docker exec -it cass1 cqlsh -e "DESCRIBE TABLE citysense.readings_by_sensor"
docker exec -it cass1 cqlsh -e "DESCRIBE TABLE citysense.readings_by_district"
docker exec -it cass1 cqlsh -e "DESCRIBE TABLE citysense.spoofing_alerts"

# TTL restant d'une ligne
docker exec -it cass1 cqlsh -e "SELECT sensor_id, ts, TTL(aqi) FROM citysense.readings_by_sensor WHERE sensor_id='S001' ORDER BY ts ASC LIMIT 3"

# état du cluster (HA)
docker exec -it cass1 nodetool status
```

## Job Spark Q5 (bonus)

```bash
docker network ls | grep citynet                 # noter le nom exact, ex. monprojet_citynet
docker run --rm -it --network monprojet_citynet -v "$PWD":/app -w /app apache/spark:3.5.1 \
  /opt/spark/bin/spark-submit \
  --conf spark.jars.ivy=/tmp/ivy \
  --packages com.datastax.spark:spark-cassandra-connector_2.12:3.5.0 \
  daily_job_spark.py                             # ou : ... daily_job_spark.py 2026-12-03
```

Vérification :
```bash
docker exec -it cass1 cqlsh -e "SELECT * FROM citysense.daily_aqi_by_district LIMIT 20"
```
Faire une capture de la sortie `show()` de Spark + du résultat cqlsh.