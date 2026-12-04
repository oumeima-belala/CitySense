import os
from cassandra.cluster import Cluster
from cassandra import ConsistencyLevel
from cassandra.query import SimpleStatement

CL_WRITE = ConsistencyLevel.LOCAL_QUORUM
CL_META = ConsistencyLevel.LOCAL_QUORUM

DISTRICTS = ['D1', 'D2', 'D3', 'D4', 'D5']

# Plusieurs points de contact : le driver peut démarrer même si un nœud est arrêté.
# Par défaut : 127.0.0.1 (cass1 publie le port 9042).
# Dans le réseau Docker / sous Linux : CONTACT_POINTS=172.30.0.2,172.30.0.3,172.30.0.4
CONTACT_POINTS = os.environ.get("CONTACT_POINTS", "127.0.0.1").split(",")

def connect():
    cluster = Cluster(CONTACT_POINTS, port=9042)
    return cluster.connect('citysense')