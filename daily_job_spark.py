import sys
from pyspark.sql import SparkSession
from pyspark.sql.functions import avg, count, current_timestamp, col, to_date, lit

# Option : python daily_job_spark.py 2026-11-25  (sinon : tous les jours présents)
day_arg = sys.argv[1] if len(sys.argv) > 1 else None

spark = (SparkSession.builder
         .appName("CitySense-Q5-daily-aqi")
         .config("spark.cassandra.connection.host", "cass1")
         .config("spark.cassandra.connection.port", "9042")
         .config("spark.cassandra.connection.localDC", "dc1")
         .getOrCreate())
spark.sparkContext.setLogLevel("WARN")

# 1) Lecture distribuée de la table (le connecteur découpe par plages de tokens)
df = (spark.read.format("org.apache.spark.sql.cassandra")
      .options(table="readings_by_district", keyspace="citysense")
      .load())

if day_arg:
    df = df.filter(col("day") == to_date(lit(day_arg)))

# 2) Agrégation : moyenne AQI + nombre de mesures par (district, jour)
res = (df.groupBy("district_id", "day")
         .agg(avg("aqi").alias("avg_aqi"),
              count("*").alias("nb_readings"))
         .withColumn("computed_at", current_timestamp()))

res.orderBy("district_id", "day").show(50, truncate=False)

# 3) Écriture dans la table des rapports quotidiens
(res.write.format("org.apache.spark.sql.cassandra")
    .options(table="daily_aqi_by_district", keyspace="citysense")
    .mode("append")
    .save())

print("Job Spark Q5 terminé")
spark.stop()