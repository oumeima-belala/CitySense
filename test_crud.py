import crud

print("Q2 - 20 dernières mesures de S001 :")
for r in crud.last20("S001")[:5]:
    print("  ", r.ts, r.aqi)

print("Q6 - mesures dernière heure S001 :", crud.count_last_hour("S001"))

print("Q3 - mise à jour S003 (maintenance + nouveau district)")
crud.update_sensor("S003", lat=36.35, lon=6.65, district="D2", status="maintenance")
print(crud.s.execute("SELECT * FROM sensors WHERE sensor_id='S003'").one())