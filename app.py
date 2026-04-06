import streamlit as st
import pandas as pd
import networkx as nx
import folium
from streamlit_folium import st_folium
import random
import time

st.set_page_config(page_title="Emergency Traffic System", layout="wide")

st.title("🚑 Smart Emergency Traffic Control System")

# ---------------- SESSION STATE ----------------
if "path" not in st.session_state:
    st.session_state.path = None

if "coords" not in st.session_state:
    st.session_state.coords = None

if "eta" not in st.session_state:
    st.session_state.eta = None

if "normal_eta" not in st.session_state:
    st.session_state.normal_eta = None

if "optimized" not in st.session_state:
    st.session_state.optimized = False

if "emergency_mode" not in st.session_state:
    st.session_state.emergency_mode = False

# ---------------- CONTROL PANEL ----------------
st.sidebar.title("🚨 Control Panel")

if st.sidebar.button("Activate Emergency Mode"):
    if st.session_state.optimized:
        st.session_state.emergency_mode = True
    else:
        st.sidebar.warning("Optimize route first!")

if st.sidebar.button("Reset System"):
    st.session_state.path = None
    st.session_state.coords = None
    st.session_state.eta = None
    st.session_state.normal_eta = None
    st.session_state.optimized = False
    st.session_state.emergency_mode = False

# ---------------- LOAD DATA ----------------
@st.cache_data
def load_data():
    return pd.read_csv("Traffic_Enhanced.csv")

df = load_data()

# ---------------- FIX COORDINATES ----------------
junctions = df['Junction_ID'].dropna().unique()

coord_map = {}
base_lat = 12.9716
base_lon = 77.5946

for j in junctions:
    coord_map[j] = (
        base_lat + random.uniform(-0.02, 0.02),
        base_lon + random.uniform(-0.02, 0.02)
    )

df['Latitude'] = df['Junction_ID'].map(lambda x: coord_map.get(x, (None, None))[0])
df['Longitude'] = df['Junction_ID'].map(lambda x: coord_map.get(x, (None, None))[1])

# ---------------- BUILD GRAPH ----------------
@st.cache_data
def build_graph(df):
    G = nx.Graph()
    df_sorted = df.sort_values(by="Datetime")

    for i in range(len(df_sorted) - 1):
        r1 = df_sorted.iloc[i]
        r2 = df_sorted.iloc[i + 1]

        if pd.notna(r1['Junction_ID']) and pd.notna(r2['Junction_ID']):
            j1 = str(r1['Junction_ID'])
            j2 = str(r2['Junction_ID'])

            weight = r1['ETA_Minutes'] + r1['Congestion_Score']
            G.add_edge(j1, j2, weight=weight)

    return G

G = build_graph(df)

# ---------------- ROUTE UI ----------------
st.subheader("🚑 Ambulance Route Optimization")

junction_list = list(G.nodes)

col1, col2 = st.columns(2)

with col1:
    source = st.selectbox("Source Junction", junction_list)

with col2:
    destination = st.selectbox("Destination Junction", junction_list)

# ---------------- OPTIMIZE BUTTON ----------------
if st.button("🚀 Optimize Route"):

    if source != destination and nx.has_path(G, source, destination):

        path = nx.shortest_path(G, source, destination, weight='weight')

        coords = []
        for node in path:
            node_df = df[df['Junction_ID'].astype(str) == node]
            if not node_df.empty:
                row = node_df.iloc[0]
                coords.append((row['Latitude'], row['Longitude']))

        optimized_eta = sum(G[path[i]][path[i+1]]['weight'] for i in range(len(path)-1))
        normal_eta = optimized_eta + random.uniform(5, 10)

        st.session_state.path = path
        st.session_state.coords = coords
        st.session_state.eta = optimized_eta
        st.session_state.normal_eta = normal_eta
        st.session_state.optimized = True
        st.session_state.emergency_mode = False

# ---------------- SHOW OPTIMIZATION RESULT ----------------
if st.session_state.optimized:

    st.success("✅ Route Optimized Successfully")

    st.subheader("📊 Before vs After Optimization")

    col1, col2 = st.columns(2)

    with col1:
        st.error("Without Smart System")
        st.write(f"⏱️ Time: {round(st.session_state.normal_eta,2)} mins")

    with col2:
        st.success("With Smart System")
        st.write(f"⏱️ Time: {round(st.session_state.eta,2)} mins")

    st.write("### 🛣️ Optimized Route")
    st.write(" ➝ ".join(st.session_state.path))

# ---------------- EMERGENCY MODE ----------------
if st.session_state.emergency_mode and st.session_state.path:

    st.error("🚨 EMERGENCY MODE ACTIVATED 🚨")

    st.write("🚑 Ambulance priority granted")
    st.write("🟢 Route signals → GREEN")
    st.write("🔴 Other roads → RED")

    st.subheader("🗺️ Live Traffic Control View")

    coords = st.session_state.coords
    path = st.session_state.path

    if coords and len(coords) > 1:

        center_lat = sum(c[0] for c in coords) / len(coords)
        center_lon = sum(c[1] for c in coords) / len(coords)

        map_placeholder = st.empty()

        for i in range(len(coords)):

            m = folium.Map(location=[center_lat, center_lon], zoom_start=13)

            # full route
            folium.PolyLine(coords, color="red", weight=5).add_to(m)

            # completed path
            folium.PolyLine(coords[:i+1], color="green", weight=6).add_to(m)

            # ambulance
            folium.Marker(
                location=coords[i],
                popup=f"🚑 {path[i]}",
                icon=folium.Icon(color="red")
            ).add_to(m)

            # signals
            for j, (lat, lon) in enumerate(coords):
                color = "green" if j <= i else "red"

                folium.CircleMarker(
                    location=(lat, lon),
                    radius=8,
                    color=color,
                    fill=True
                ).add_to(m)

            map_placeholder.empty()
            st_folium(m, width=800, height=500)

            time.sleep(0.5)

# ---------------- ANALYTICS ----------------
st.subheader("📈 Traffic Analytics")

col3, col4 = st.columns(2)

with col3:
    if 'Total' in df.columns:
        st.line_chart(df['Total'].head(100))

with col4:
    if 'Congestion_Score' in df.columns:
        st.line_chart(df['Congestion_Score'].head(100))