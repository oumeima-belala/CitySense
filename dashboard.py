import datetime
import pandas as pd
import plotly.graph_objects as go
import streamlit as st
from streamlit_autorefresh import st_autorefresh

from common import *
import crud

st.set_page_config(layout="wide", page_title="CitySense")
st_autorefresh(interval=5000)  # rafraîchissement live toutes les 5 s
s = crud.s


def utc_today():
    return datetime.datetime.utcnow().date()


def rows_to_df(rows):
    """Convertit des Row Cassandra en DataFrame compatible Arrow (dates -> str)."""
    out = []
    for r in rows:
        d = {}
        for k, v in r._asdict().items():
            if v.__class__.__name__ == "Date":   # cassandra.util.Date
                v = str(v)
            d[k] = v
        out.append(d)
    return pd.DataFrame(out)


st.title("CitySense : qualité de l'air")

# ------------------------------------------------------------------ Capteur
sensors = sorted(r.sensor_id for r in s.execute("SELECT sensor_id FROM sensors"))
if not sensors:
    st.warning("Aucun capteur : lancez seed_sensors.py")
    st.stop()
sid = st.selectbox("Capteur", sensors)

# ------------------------------------------------------------------ Q2 + Q6
c1, c2 = st.columns([3, 2])
with c1:
    st.subheader("20 dernières mesures (Q2)")
    last = crud.last20(sid)
    if last:
        st.dataframe(rows_to_df(last), hide_index=True)
    else:
        st.info("Aucune mesure pour ce capteur")

with c2:
    st.subheader("Mesures dans la dernière heure (Q6)")
    n = crud.count_last_hour(sid)
    fig = go.Figure(go.Indicator(
        mode="gauge+number",
        value=n,
        title={"text": f"{sid} (attendu : 60/h)"},
        gauge={
            "axis": {"range": [0, 60]},
            "bar": {"color": "#2E86C1"},
            "steps": [
                {"range": [0, 30], "color": "#F5B7B1"},
                {"range": [30, 50], "color": "#FAD7A0"},
                {"range": [50, 60], "color": "#ABEBC6"},
            ],
        },
    ))
    fig.update_layout(height=300, margin=dict(l=20, r=20, t=60, b=10))
    st.plotly_chart(fig)

# ------------------------------------------------------------------ Q5
st.subheader("AQI moyen quotidien par district (Q5)")
q5 = []
for d in DISTRICTS:
    q5 += list(s.execute(
        "SELECT district_id, day, avg_aqi FROM daily_aqi_by_district WHERE district_id=%s LIMIT 14",
        (d,)))
if q5:
    df5 = pd.DataFrame([{"district_id": r.district_id, "day": str(r.day), "avg_aqi": r.avg_aqi}
                        for r in q5])
    st.bar_chart(df5.pivot(index="day", columns="district_id", values="avg_aqi").sort_index())
else:
    st.info("Aucune donnée Q5 : lancez `python daily_job.py`")

# ------------------------------------------------------------------ Q4
st.subheader("Alertes de spoofing (Q4)")
alerts = []
for delta in (0, 1):  # aujourd'hui et hier (UTC)
    day = utc_today() - datetime.timedelta(days=delta)
    alerts += list(s.execute("SELECT * FROM spoofing_alerts WHERE day=%s", (day,)))
if alerts:
    dfa = rows_to_df(alerts)
    cols = ["sensor_id", "district_a", "ts_a", "district_b", "ts_b", "detected_at", "day"]
    st.dataframe(dfa[[c for c in cols if c in dfa.columns]], hide_index=True)
else:
    st.success("Aucune alerte de spoofing")

# ------------------------------------------------------------------ TTL
st.subheader("Indicateur TTL (expiration automatique)")
t1, t2 = st.columns(2)

with t1:
    st.markdown("**Données réelles (TTL 30 jours)**")
    oldest = s.execute(
        "SELECT ts, TTL(aqi) AS ttl FROM readings_by_sensor WHERE sensor_id=%s ORDER BY ts ASC LIMIT 1",
        (sid,)).one()
    if oldest and oldest.ttl is not None:
        st.write(f"Plus ancienne mesure : {oldest.ts} UTC")
        st.write(f"Expire dans **{oldest.ttl / 86400:.2f} jours**")
        st.progress(min(1.0, oldest.ttl / 2592000), text=f"{oldest.ttl} s restantes sur 2 592 000 s")
    else:
        st.info("Pas de mesure")

with t2:
    st.markdown("**Démo accélérée (TTL 60 s)**")
    if st.button("Insérer une ligne de démo"):
        s.execute(
            "INSERT INTO ttl_demo (id, ts, note) VALUES (%s, %s, %s)",
            ("demo", datetime.datetime.utcnow(), "expire dans 60 s"))
    demo = list(s.execute("SELECT ts, note, TTL(note) AS ttl FROM ttl_demo WHERE id=%s", ("demo",)))
    if demo:
        for r in demo:
            remaining = r.ttl or 0
            st.progress(remaining / 60, text=f"{r.ts} UTC : expire dans {remaining} s")
    else:
        st.info("Aucune ligne de démo (expirée ou non insérée)")