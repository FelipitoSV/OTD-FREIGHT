# ==============================================================================
# SISTEMA: OTD ERP (ENTERPRISE RESOURCE PLANNING)
# CLIENTE: OTD FREIGHT
# VERSION: V2.20 (IN-APP SANDBOX LAUNCHER + CUSTOM IP)
# ==============================================================================
import streamlit as st
import pandas as pd
import sqlite3
from datetime import datetime, timedelta, date
import io
import time
import os
import shutil
import base64
import calendar
import xml.etree.ElementTree as ET
import subprocess
import sys
import signal

# --- 1. CONFIGURACIÓN ---from datetime import datetime

# Generar fecha y hora actual
fecha_publicacion = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

# Ejemplo de inserción en la tabla boletas
run_query(
    "INSERT INTO boletas (movimiento, descripcion, tracto, operador, fecha_publicacion) VALUES (?, ?, ?, ?, ?)",
    (movimiento, descripcion, tracto, operador, fecha_publicacion)
)


LOGO_FILE = "OTD Logo.png" 

st.set_page_config(
    page_title="OTD Freight", 
    page_icon="🚛",
    layout="wide",
    initial_sidebar_state="collapsed"
)

APP_VERSION = "V2.20 (Sandbox IP)" 
ADMIN_PASSWORD = "2526"
BACKUP_DIR = "backups"
DB_NAME = "hydra_v1.db"

# --- HELPER: IMAGEN ---
def get_image_base64(path):
    try:
        with open(path, "rb") as f: return f"data:image/png;base64,{base64.b64encode(f.read()).decode()}"
    except: return None

# --- 2. SISTEMA DE RESPALDO ---
def run_auto_backup():
    if not os.path.exists(BACKUP_DIR): os.makedirs(BACKUP_DIR)
    try:
        backups = sorted([f for f in os.listdir(BACKUP_DIR) if f.endswith(".db")], reverse=True)
        if not backups or (datetime.now() - datetime.strptime(backups[0].replace("backup_", "").replace(".db", ""), "%Y%m%d_%H%M") > timedelta(hours=1)):
            if os.path.exists(DB_NAME):
                shutil.copy(DB_NAME, f"{BACKUP_DIR}/backup_{datetime.now().strftime('%Y%m%d_%H%M')}.db")
    except: pass

run_auto_backup()

# --- 3. GLOBALES ---
if 'menu_actual' not in st.session_state: st.session_state.menu_actual = "OPERACIONES"
if 'admin_unlocked' not in st.session_state: st.session_state.admin_unlocked = False

# --- 4. CSS ---
BACKGROUND_URL = "https://images.unsplash.com/photo-1451187580459-43490279c0fa?q=80&w=2072&auto=format&fit=crop"
st.markdown(f"""
    <style>
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;600;800&display=swap');
    html, body, [class*="css"] {{ font-family: 'Inter', sans-serif; }}
    [data-testid="stAppViewContainer"] {{
        background-color: #0f172a !important;
        background-image: linear-gradient(rgba(15, 23, 42, 0.85), rgba(15, 23, 42, 0.95)), url('{BACKGROUND_URL}');
        background-size: cover; background-attachment: fixed;
    }}
    .block-container {{ padding-top: 4.5rem !important; max-width: 95% !important; }}
    [data-testid="stForm"], .stDataFrame, .admin-panel, .filter-box, div[data-testid="stExpander"] {{
        background-color: rgba(30, 41, 59, 0.6) !important;
        backdrop-filter: blur(12px); border: 1px solid rgba(255, 255, 255, 0.1); border-radius: 16px; padding: 20px;
    }}
    .top-nav {{
        background: rgba(0, 43, 91, 0.8); padding: 12px 25px; border-radius: 16px; color: white;
        display: flex; align-items: center; justify-content: space-between; margin-bottom: 25px;
    }}
    .stTextInput input, .stSelectbox div[data-baseweb="select"] > div, .stNumberInput input, .stDateInput input {{
        background-color: rgba(15, 23, 42, 0.6) !important; color: #e2e8f0 !important;
    }}
    .stButton > button {{ border-radius: 10px; font-weight: 600; background-color: rgba(255,255,255,0.05); color: white; }}
    div[data-testid="stVerticalBlock"] > div > .stButton > button[kind="primary"] {{ 
        background: linear-gradient(135deg, #002B5B 0%, #004e92 100%); color: white; 
    }}
    </style>
    """, unsafe_allow_html=True)

# --- 5. DB & HELPERS ---
def run_query(query, params=()):
    conn = sqlite3.connect(DB_NAME); c = conn.cursor()
    try:
        c.execute(query, params)
        if query.lower().strip().startswith("select") or query.lower().strip().startswith("pragma"):
            res = c.fetchall()
            conn.close()
            return res
        else:
            conn.commit()
            conn.close()
            return True
    except Exception as e:
        st.error(f"DB Error: {e}")
        conn.close()
        return False

def check_col_exists(table, col):
    try:
        info = run_query(f"PRAGMA table_info({table})")
        for col_info in info:
            if col_info[1] == col: return True
        return False
    except: return False

def init_db():
    run_query('''CREATE TABLE IF NOT EXISTS panel (fecha TEXT, movimiento TEXT, cliente TEXT, operador TEXT, tracto TEXT, caja TEXT, factura TEXT, folio_cp TEXT, bascula TEXT, costo_final REAL, moneda TEXT, ip_log TEXT, status_dia TEXT DEFAULT 'CONFIRMADO', ups TEXT, profepa TEXT)''')
    run_query('''CREATE TABLE IF NOT EXISTS gastos (fecha TEXT, factura TEXT, tracto TEXT, caja TEXT, estado TEXT, operador TEXT, costo_cruce REAL, moneda TEXT)''')
    run_query('''CREATE TABLE IF NOT EXISTS boletas (fecha TEXT, movimiento TEXT, descripcion TEXT, tracto TEXT, caja TEXT, d_caja TEXT, yarda TEXT, operador TEXT, sellos TEXT, folio_cp TEXT, boleta TEXT, cobro TEXT)''')
    run_query('''CREATE TABLE IF NOT EXISTS config (clave TEXT PRIMARY KEY, valor TEXT)''')
    run_query('''CREATE TABLE IF NOT EXISTS flota (tracto TEXT PRIMARY KEY, operador TEXT, placas TEXT)''') 
    run_query('''CREATE TABLE IF NOT EXISTS vencimientos (id INTEGER PRIMARY KEY AUTOINCREMENT, unidad TEXT, tipo TEXT, fecha_venc TEXT, notas TEXT)''')
    run_query('''CREATE TABLE IF NOT EXISTS cat_vencimientos (tipo TEXT PRIMARY KEY)''')
    run_query('''CREATE TABLE IF NOT EXISTS mantenimiento (unidad TEXT PRIMARY KEY, ultimo_servicio_millas REAL, intervalo_millas REAL, fecha_servicio TEXT)''')
    run_query('''CREATE TABLE IF NOT EXISTS notepad (id INTEGER PRIMARY KEY, contenido TEXT)''')
    run_query("INSERT OR IGNORE INTO notepad (id, contenido) VALUES (1, '')")
    
    if not check_col_exists("flota", "placas"): run_query("ALTER TABLE flota ADD COLUMN placas TEXT")
    if not check_col_exists("panel", "ups"): run_query("ALTER TABLE panel ADD COLUMN ups TEXT")
    if not check_col_exists("panel", "profepa"): run_query("ALTER TABLE panel ADD COLUMN profepa TEXT")
    
    if not run_query("SELECT count(*) FROM cat_vencimientos")[0][0]:
        for d in ["SEGURO MEX", "SEGURO USA", "PLACAS", "LICENCIA", "F.MECANICA", "VERIF. HUMO"]: 
            run_query("INSERT OR IGNORE INTO cat_vencimientos VALUES (?)", (d,))

init_db()

# --- 6. MOTOR XML ---
def parse_cfdi_xml(file_obj, flota_map):
    try:
        tree = ET.parse(file_obj)
        root = tree.getroot()
        ns = {'cfdi': 'http://www.sat.gob.mx/cfd/4', 'cp31': 'http://www.sat.gob.mx/CartaPorte31'}
        
        fecha_emision = root.get('Fecha', '')[:10]
        folio_xml = root.get('Folio', '') 
        moneda = root.get('Moneda', 'MXN')
        total = float(root.get('Total', '0'))
        folio_cp_final = f"FAC{folio_xml}" if folio_xml else ""
        
        receptor = root.find('cfdi:Receptor', ns)
        nombre_receptor = receptor.get('Nombre', '').upper()
        
        row = {
            "Fecha": fecha_emision,
            "Factura": "", 
            "Cliente": "OTROS",
            "Movimiento": "PENDIENTE",
            "Camión": "S/D",
            "Chofer": "",
            "Caja": "",
            "Folio CP": folio_cp_final,
            "Báscula": False,
            "UPS": False,
            "Tarimas": False,
            "Profepa": False, 
            "Placas Detectadas": "",
            "Total XML": total,
            "Moneda": moneda,
            "Es Gasto": False
        }

        if "VIDRIO DECORATIVO" in nombre_receptor: row["Cliente"] = "VDO"
        elif "OTD FREIGHT" in nombre_receptor: row["Cliente"] = "Kwalu"
        else: 
            row["Es Gasto"] = True
            row["Cliente"] = "PROVEEDOR"

        complemento = root.find('cfdi:Complemento', ns)
        cp = complemento.find('cp31:CartaPorte', ns) if complemento is not None else None
        
        if cp:
            figura = cp.find('cp31:FiguraTransporte', ns)
            if figura:
                for t in figura.findall('cp31:TiposFigura', ns):
                    if t.get('TipoFigura') == '01': row["Chofer"] = t.get('NombreFigura', '')

            ubicaciones = cp.find('cp31:Ubicaciones', ns)
            pais_origen, pais_destino = "", ""
            if ubicaciones:
                for ubi in ubicaciones.findall('cp31:Ubicacion', ns):
                    tipo = ubi.get('TipoUbicacion')
                    domicilio = ubi.find('cp31:Domicilio', ns)
                    pais = domicilio.get('Pais', '') if domicilio is not None else ''
                    if tipo == 'Origen': pais_origen = pais
                    if tipo == 'Destino': pais_destino = pais
            
            if pais_origen == "MEX" and pais_destino == "USA": row["Movimiento"] = "EXPORTACION"
            elif pais_origen == "USA" and pais_destino == "MEX": row["Movimiento"] = "IMPORTACION"
            else: row["Movimiento"] = "TRANSFER"

            mercancias = cp.find('cp31:Mercancias', ns)
            if mercancias:
                auto = mercancias.find('cp31:Autotransporte', ns)
                if auto:
                    vehiculo = auto.find('cp31:IdentificacionVehicular', ns)
                    if vehiculo is not None:
                        placa = vehiculo.get('PlacaVM', '')
                        row["Placas Detectadas"] = placa
                        if placa in flota_map: row["Camión"] = flota_map[placa]
                        else: row["Camión"] = "" 

        return row
    except: return None

# --- HELPERS ---
def get_tc():
    res = run_query("SELECT valor FROM config WHERE clave='TC'")
    return float(res[0][0]) if res else 20.0

def set_tc(valor): run_query("INSERT OR REPLACE INTO config (clave, valor) VALUES ('TC', ?)", (str(valor),))

def cargar_dataframe(table, date_filter=None):
    query = f"SELECT rowid, * FROM {table}" 
    if date_filter:
        query += " WHERE fecha = ? ORDER BY rowid DESC"
        params = (date_filter,)
    else:
        query += " ORDER BY fecha DESC, rowid DESC LIMIT 50"
        params = ()
        
    conn = sqlite3.connect(DB_NAME)
    df = pd.read_sql_query(query, conn, params=params)
    conn.close()
    
    if 'fecha' in df.columns:
        df['fecha'] = pd.to_datetime(df['fecha'], errors='coerce')
        
    return df

def smart_save_camion(camion, chofer="", placas=""):
    if not camion: return ""
    clean_c = camion.strip().upper()
    if clean_c.isdigit(): clean_c = f"F{clean_c}"
    exists = run_query("SELECT 1 FROM flota WHERE tracto=?", (clean_c,))
    if exists:
        if chofer: run_query("UPDATE flota SET operador=? WHERE tracto=?", (chofer.upper(), clean_c))
        if placas: run_query("UPDATE flota SET placas=? WHERE tracto=?", (placas.upper(), clean_c))
    else:
        run_query("INSERT INTO flota (tracto, operador, placas) VALUES (?, ?, ?)", (clean_c, chofer.upper(), placas.upper()))
    return clean_c

def get_flota_list():
    data = run_query("SELECT tracto FROM flota ORDER BY tracto ASC")
    return [row[0] for row in data]

def get_flota_map_placas():
    data = run_query("SELECT placas, tracto FROM flota WHERE placas IS NOT NULL AND placas != ''")
    return {row[0]: row[1] for row in data}

def get_notepad_content():
    data = run_query("SELECT contenido FROM notepad WHERE id=1")
    return data[0][0] if data else ""

def save_notepad_content(content):
    run_query("UPDATE notepad SET contenido = ? WHERE id=1", (content,))

def get_flota_dict():
    data = run_query("SELECT tracto, operador FROM flota ORDER BY tracto ASC")
    return {row[0]: row[1] for row in data}

def generar_excel_perfecto(fecha_filtro):
    output = io.BytesIO()
    if not fecha_filtro: fecha_filtro = datetime.now().strftime("%Y-%m-%d")
    
    df_panel = cargar_dataframe("panel", fecha_filtro).drop(columns=['rowid', 'ip_log', 'status_dia'], errors='ignore')
    if 'fecha' in df_panel.columns: df_panel['fecha'] = df_panel['fecha'].dt.strftime('%Y-%m-%d')
        
    df_gastos = cargar_dataframe("gastos", fecha_filtro).drop(columns=['rowid'], errors='ignore')
    if 'fecha' in df_gastos.columns: df_gastos['fecha'] = df_gastos['fecha'].dt.strftime('%Y-%m-%d')

    df_boletas = cargar_dataframe("boletas", fecha_filtro).drop(columns=['rowid'], errors='ignore')
    if 'fecha' in df_boletas.columns: df_boletas['fecha'] = df_boletas['fecha'].dt.strftime('%Y-%m-%d')
    
    with pd.ExcelWriter(output, engine='xlsxwriter') as writer:
        df_panel.to_excel(writer, sheet_name='PANEL', index=False)
        df_gastos.to_excel(writer, sheet_name='GASTOS', index=False)
        df_boletas.to_excel(writer, sheet_name='BOLETAS', index=False)
    return output.getvalue()

# --- NAVBAR ---
logo_b64 = get_image_base64(LOGO_FILE); logo_html = f'<img src="{logo_b64}" style="height:35px;">' if logo_b64 else "🚛 "
st.markdown(f'<div class="top-nav"><div>{logo_html} OTD FREIGHT</div><div>{APP_VERSION}</div></div>', unsafe_allow_html=True)

# --- NAVEGACION ---
c1, c2, c3 = st.columns(3)
if c1.button("🚛 OPERACIONES", use_container_width=True): st.session_state.menu_actual = "OPERACIONES"; st.rerun()
if c2.button("🚨 VENCIMIENTOS", use_container_width=True): st.session_state.menu_actual = "VENCIMIENTOS"; st.rerun()
if c3.button("🔧 MANTENIMIENTO", use_container_width=True): st.session_state.menu_actual = "MANTENIMIENTO"; st.rerun()

# ==============================================================================
# 6. MÓDULO OPERACIONES
# ==============================================================================
if st.session_state.menu_actual == "OPERACIONES":
    with st.expander("📝 Bloc de Notas", expanded=False):
        note_content = st.text_area("...", value=get_notepad_content(), height=80, key="notepad_area")
        if st.button("💾 Guardar Nota"): save_notepad_content(note_content); st.toast("Guardado")

    col_stats, col_actions = st.columns([3, 1])
    with col_stats:
        c1, c2, c3 = st.columns(3)
        with c1: 
            fecha_dt = st.date_input("📅 Fecha", datetime.now())
            fecha_str = fecha_dt.strftime("%Y-%m-%d")
        with c2:
            tc_val = st.number_input("💲 TC (MXN)", value=get_tc(), step=0.1)
            if tc_val != get_tc(): set_tc(tc_val)
        
        df_dia = cargar_dataframe("panel", fecha_str)
        with c3: st.metric("Viajes (Fecha)", len(df_dia))
    
    with col_actions:
        st.write("") 
        excel_data = generar_excel_perfecto(fecha_str)
        st.download_button("📥 BAJAR EXCEL", data=excel_data, file_name=f"OTD_{fecha_str}.xlsx", mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet", use_container_width=True, type="primary")

    tab1, tab_xml, tab2, tab3, tab4 = st.tabs(["📝 MANUAL", "📂 CARGA XML", "📊 DATA DEL DÍA (EDITABLE)", "📑 BOLETAS", "🚛 CAMIONES Y CHOFERES"])
    
    # ------------------ REGISTRO MANUAL ------------------
    with tab1:
        flota_dict = get_flota_dict()
        def aplicar_carga_rapida():
            sel = st.session_state.quick_op
            if sel and sel in flota_dict:
                st.session_state.k_camion = sel
                st.session_state.k_chofer = flota_dict[sel]
        
        st.selectbox("⚡ Carga Rápida", options=[""] + list(flota_dict.keys()), key="quick_op", on_change=aplicar_carga_rapida)
        c_a, c_b = st.columns(2)
        with c_a: st.selectbox("Movimiento", ["EXPORTACION", "IMPORTACION", "RECOLECCION TARIMAS"], key="k_mov")
        with c_b: st.selectbox("Cliente", ["VDO", "Kwalu"], key="k_cli")
        st.radio("Estado", ["CARGADO", "VACIO", "MOSCO"], horizontal=True, key="k_est")
        
        c1, c2, c3 = st.columns(3)
        op = c1.text_input("Chofer", key="k_chofer")
        tr = c2.text_input("Camión", key="k_camion")
        caj = c3.text_input("Caja", key="k_caja", disabled=(st.session_state.k_est == "MOSCO"))
        
        c4, c5, c6 = st.columns(3)
        fac = c4.text_input("Factura", key="k_factura")
        fol = c5.text_input("Carta Porte", key="k_folio")
        with c6: st.write(""); basc = st.checkbox("Báscula", key="k_bascula")

        if st.button("💾 REGISTRAR MANUAL", type="primary", use_container_width=True):
            caj_final = "N/A" if st.session_state.k_est == "MOSCO" else caj.upper()
            base = 55 if st.session_state.k_mov == "RECOLECCION TARIMAS" else (135 if st.session_state.k_cli=="VDO" else 100)
            moneda = "USD" if st.session_state.k_cli == "Kwalu" or st.session_state.k_mov == "RECOLECCION TARIMAS" else "MXN"
            if moneda == "MXN": total = (base * tc_val + (15*tc_val if basc else 0)) * 1.12
            else: total = base + (15 if basc else 0)
            
            run_query("INSERT INTO panel VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)", (fecha_str, st.session_state.k_mov, st.session_state.k_cli, op.upper(), tr.upper(), caj_final, fac.upper(), fol.upper(), "SI" if basc else "NO", total, moneda, "MANUAL", "CONFIRMADO", "NO", "NO"))
            
            mon_g = "USD" if st.session_state.k_mov == "IMPORTACION" else "MXN"
            c_g = (19.25 if st.session_state.k_est=="CARGADO" else 13) if st.session_state.k_mov=="IMPORTACION" else (196 if st.session_state.k_est=="CARGADO" else 95)
            run_query("INSERT INTO gastos VALUES (?,?,?,?,?,?,?,?)", (fecha_str, fac.upper(), tr.upper(), caj_final, st.session_state.k_est, op.upper(), c_g, mon_g))
            
            mc = "TARIMAS" if st.session_state.k_mov=="RECOLECCION TARIMAS" else ("EXPO" if st.session_state.k_mov=="EXPORTACION" else ("IMPO" if st.session_state.k_mov=="IMPORTACION" else "VACIA"))
            run_query("INSERT INTO boletas VALUES (?,?,?,?,?,?,?,?,?,?,?,?)", (fecha_str, mc, f"{mc} {fac.upper()}", tr.upper(), caj_final, "", "", op.upper(), "", fol.upper(), "", ""))
            smart_save_camion(tr, op)
            st.toast("✅ Registrado Correctamente"); st.rerun()

    # ------------------ CARGA XML ------------------
    with tab_xml:
        st.info("Arrastra los XMLs.")
        uploaded_files = st.file_uploader("Subir CFDI Carta Porte", type=["xml"], accept_multiple_files=True)
        
        if uploaded_files:
            if "xml_cache" not in st.session_state: st.session_state.xml_cache = []
            
            if st.button(f"⚡ PROCESAR {len(uploaded_files)} ARCHIVOS"):
                temp_data = []
                flota_map = get_flota_map_placas() 
                for f in uploaded_files:
                    data = parse_cfdi_xml(f, flota_map)
                    if data: temp_data.append(data)
                st.session_state.xml_cache = temp_data

            if st.session_state.get("xml_cache"):
                st.markdown("##### 📝 Revisión y Edición antes de Guardar")
                df_xml = pd.DataFrame(st.session_state.xml_cache)
                all_tractos = [""] + get_flota_list()
                
                edited_xml = st.data_editor(
                    df_xml,
                    column_config={
                        "Camión": st.column_config.SelectboxColumn("Camión (Link)", options=all_tractos, required=True),
                        "Movimiento": st.column_config.SelectboxColumn("Movimiento", options=["IMPORTACION", "EXPORTACION", "RECOLECCION TARIMAS", "TRANSFER"]),
                        "Báscula": st.column_config.CheckboxColumn("⚖️ Báscula", default=False),
                        "UPS": st.column_config.CheckboxColumn("📦 UPS (Info)", default=False),
                        "Tarimas": st.column_config.CheckboxColumn("🪵 Tarimas", default=False),
                        "Profepa": st.column_config.CheckboxColumn("🌲 PROFEPA", default=False),
                        "Folio CP": st.column_config.TextColumn("Folio (XML)", disabled=True),
                        "Factura": st.column_config.TextColumn("Factura (Manual)", required=True),
                        "Es Gasto": st.column_config.CheckboxColumn("Es Gasto", disabled=True),
                        "Fecha": st.column_config.TextColumn("Fecha XML", disabled=True),
                    },
                    hide_index=True, num_rows="fixed", use_container_width=True
                )
                
                col_save, col_clear = st.columns([1,4])
                
                if col_save.button("💾 GUARDAR OPERACIONES", type="primary"):
                    c_ops, c_gas = 0, 0
                    fechas_afectadas = set()
                    
                    for idx, row in edited_xml.iterrows():
                        fechas_afectadas.add(row['Fecha'])
                        if row['Es Gasto']:
                            run_query("INSERT INTO gastos VALUES (?,?,?,?,?,?,?,?)", 
                                     (row['Fecha'], row['Factura'], row['Camión'], "N/A", "N/A", "PROVEEDOR", row['Total XML'], row['Moneda']))
                            c_gas += 1
                        else:
                            mov_final = "RECOLECCION TARIMAS" if row['Tarimas'] else row['Movimiento']
                            costo_op = 0
                            if row['Cliente'] == "VDO":
                                sub_mxn = 135 * tc_val
                                costo_op = sub_mxn * 1.12 if row['Movimiento'] == "IMPORTACION" else sub_mxn
                            elif row['Cliente'] == "Kwalu":
                                costo_op = 55 if row['Tarimas'] else 100
                            
                            moneda_db = "USD" if row['Cliente'] == "Kwalu" else "MXN"
                            
                            run_query("INSERT INTO panel VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)", 
                                      (row['Fecha'], mov_final, row['Cliente'], row['Chofer'], 
                                       row['Camión'], row['Caja'], row['Factura'], row['Folio CP'], 
                                       "SI" if row['Báscula'] else "NO", costo_op, moneda_db, "XML-AUTO", "CONFIRMADO", 
                                       "SI" if row['UPS'] else "NO",
                                       "SI" if row['Profepa'] else "NO")) 
                            c_ops += 1
                            
                            mon_g = "USD" if row['Movimiento'] == "IMPORTACION" else "MXN"
                            c_g = (19.25 if row['Movimiento']=="IMPORTACION" else 196)
                            run_query("INSERT INTO gastos VALUES (?,?,?,?,?,?,?,?)", 
                                      (row['Fecha'], row['Factura'], row['Camión'], row['Caja'], "CARGADO", row['Chofer'], c_g, mon_g))

                        if row['Camión'] and row['Placas Detectadas']:
                            smart_save_camion(row['Camión'], row['Chofer'], row['Placas Detectadas'])

                    st.session_state.xml_cache = []
                    st.balloons()
                    msg_fechas = ", ".join(list(fechas_afectadas))
                    st.success(f"✅ Guardado. Fechas: {msg_fechas}.")
                    time.sleep(3); st.rerun()

                if col_clear.button("❌ Limpiar"):
                    st.session_state.xml_cache = []
                    st.rerun()

    # ------------------ DATA DEL DIA (EDITABLE) ------------------
    with tab2:
        c_filter, c_void = st.columns([1,3])
        show_all = c_filter.checkbox("🔄 Ver Todo el Historial (Últimos 50)", value=False)
        
        if show_all:
            df_full = cargar_dataframe("panel", None).rename(columns={'operador': 'chofer', 'tracto': 'camion'})
            st.caption("Mostrando últimos 50 registros (Cualquier fecha)")
        else:
            df_full = cargar_dataframe("panel", fecha_str).rename(columns={'operador': 'chofer', 'tracto': 'camion'})
            st.caption(f"Mostrando registros del {fecha_str}")

        if not df_full.empty:
            df_editor = df_full.drop(columns=['ip_log', 'status_dia'], errors='ignore')
            
            edited_df = st.data_editor(
                df_editor,
                column_config={
                    "rowid": None, 
                    "fecha": st.column_config.DateColumn("Fecha"),
                    "movimiento": st.column_config.SelectboxColumn("Movimiento", options=["IMPORTACION", "EXPORTACION", "RECOLECCION TARIMAS", "TRANSFER"]),
                    "costo_final": st.column_config.NumberColumn("Costo Final", format="$%.2f"),
                    "bascula": st.column_config.SelectboxColumn("Báscula", options=["SI", "NO"]),
                    "ups": st.column_config.SelectboxColumn("UPS", options=["SI", "NO"]),
                    "profepa": st.column_config.SelectboxColumn("PROFEPA", options=["SI", "NO"]),
                    "chofer": st.column_config.TextColumn("Chofer"),
                    "camion": st.column_config.TextColumn("Camión"),
                },
                use_container_width=True,
                num_rows="dynamic",
                hide_index=True, 
                key="data_editor_main"
            )
            
            if st.button("💾 GUARDAR CAMBIOS TABLA", type="primary"):
                conn = sqlite3.connect(DB_NAME)
                c = conn.cursor()
                try:
                    for idx, row in edited_df.iterrows():
                        rid = row['rowid']
                        f_val = row['fecha']
                        if isinstance(f_val, pd.Timestamp) or isinstance(f_val, date): f_val = str(f_val)
                        
                        c.execute("""
                            UPDATE panel SET 
                            fecha=?, movimiento=?, cliente=?, operador=?, tracto=?, caja=?, 
                            factura=?, folio_cp=?, bascula=?, costo_final=?, moneda=?, ups=?, profepa=?
                            WHERE rowid=?
                        """, (
                            f_val, row['movimiento'], row['cliente'], row['chofer'], 
                            row['camion'], row['caja'], row['factura'], row['folio_cp'], 
                            row['bascula'], row['costo_final'], row['moneda'], row.get('ups','NO'), row.get('profepa', 'NO'),
                            rid
                        ))
                    conn.commit()
                    st.success("✅ Datos actualizados correctamente.")
                    time.sleep(1); st.rerun()
                except Exception as e:
                    st.error(f"Error al guardar: {e}")
                finally:
                    conn.close()
            
            st.markdown("---")
            if st.checkbox("🗑️ Habilitar Borrado"):
                ids_disponibles = df_full['rowid'].tolist()
                id_borrar = st.selectbox("Seleccionar ID para eliminar definitivamente:", ids_disponibles)
                
                if st.button(f"CONFIRMAR BORRADO DEL ID {id_borrar}", type="secondary"):
                    try:
                        rec = run_query(f"SELECT factura, fecha FROM panel WHERE rowid={id_borrar}")
                        if rec:
                            factura_del, fecha_del = rec[0]
                            run_query(f"DELETE FROM panel WHERE rowid={id_borrar}")
                            if factura_del:
                                run_query("DELETE FROM gastos WHERE factura=? AND fecha=?", (factura_del, fecha_del))
                                run_query("DELETE FROM boletas WHERE descripcion LIKE ? AND fecha=?", (f"%{factura_del}%", fecha_del))
                            st.toast(f"🗑️ Registro {id_borrar} eliminado.")
                            time.sleep(1); st.rerun()
                    except Exception as e:
                        st.error(f"Error al borrar: {e}")

        else: st.info("No hay registros con el filtro actual.")

    # ------------------ BOLETAS ------------------
    with tab3:
        edited_df = st.data_editor(cargar_dataframe("boletas", fecha_str), key="edit_bol", num_rows="dynamic", use_container_width=True)
        if st.button("💾 ACTUALIZAR BOLETAS", use_container_width=True):
            run_query("DELETE FROM boletas WHERE fecha=?", (fecha_str,))
            conn = sqlite3.connect(DB_NAME); c=conn.cursor()
            for row in edited_df.itertuples(index=False): 
                vals = row[1:] 
                f_val = vals[0]
                if isinstance(f_val, pd.Timestamp) or isinstance(f_val, date): f_val = str(f_val.date())
                final_vals = (f_val,) + vals[1:]
                c.execute("INSERT INTO boletas VALUES (?,?,?,?,?,?,?,?,?,?,?,?)", final_vals)
            conn.commit(); conn.close(); st.success("Boletas Actualizadas"); st.rerun()

    # ------------------ CAMIONES Y CHOFERES ------------------
    with tab4:
        st.markdown("##### 🚛 Gestión de Camiones y Choferes")
        c_add, c_del = st.columns([1, 1])
        with c_add:
            val_t = st.text_input("Camión (ID)", key="f_new_tracto")
            val_o = st.text_input("Chofer", key="f_new_oper")
            val_p = st.text_input("Placas (Para XML)", key="f_new_placas")
            if st.button("💾 AGREGAR A FLOTA"):
                if val_t:
                    smart_save_camion(val_t, val_o, val_p)
                    st.success(f"Unidad guardada.")
        with c_del:
            to_del = st.selectbox("Seleccionar unidad:", [""] + get_flota_list())
            if st.button("🗑️ ELIMINAR UNIDAD"):
                if to_del:
                    run_query("DELETE FROM flota WHERE tracto=?", (to_del,))
                    st.success(f"Eliminado: {to_del}"); st.rerun()
        
        st.dataframe(pd.read_sql_query("SELECT * FROM flota", sqlite3.connect(DB_NAME)), use_container_width=True)

# ==============================================================================
# 7. MÓDULO VENCIMIENTOS
# ==============================================================================
if st.session_state.menu_actual == "VENCIMIENTOS":
    st.markdown("### 🚨 Gestión de Vencimientos")
    
    tab_reg, tab_cat = st.tabs(["1. REGISTROS", "2. EDITAR CATEGORÍAS"])
    
    with tab_reg:
        with st.container():
            st.markdown("#### 🔍 Filtros")
            c_f1, c_f2, c_f3 = st.columns(3)
            
            all_units = [""] + get_flota_list()
            f_uni = c_f1.selectbox("Unidad", all_units, key="venc_filter_uni")
            f_cat = c_f2.multiselect("Documento", [r[0] for r in run_query("SELECT tipo FROM cat_vencimientos")], key="venc_filter_doc")
            
            meses_filter = ["TODOS", "ENERO", "FEBRERO", "MARZO", "ABRIL", "MAYO", "JUNIO", "JULIO", "AGOSTO", "SEPTIEMBRE", "OCTUBRE", "NOVIEMBRE", "DICIEMBRE"]
            f_mes = c_f3.selectbox("Mes", meses_filter, key="venc_filter_mes")
        
        st.markdown("---")
        col_reg, col_view = st.columns([1, 2])
        
        with col_reg:
            st.markdown("#### ➕ Nuevo Registro")
            v_uni = st.selectbox("Unidad", [""] + get_flota_list(), key="venc_new_uni")
            v_tipo = st.selectbox("Documento", [r[0] for r in run_query("SELECT tipo FROM cat_vencimientos ORDER BY tipo")], key="venc_new_doc")
            
            c_mes, c_anio = st.columns(2)
            meses_input = ["ENERO", "FEBRERO", "MARZO", "ABRIL", "MAYO", "JUNIO", "JULIO", "AGOSTO", "SEPTIEMBRE", "OCTUBRE", "NOVIEMBRE", "DICIEMBRE"]
            mes_sel = c_mes.selectbox("Mes Vencimiento", meses_input, key="venc_new_mes")
            anio_sel = c_anio.number_input("Año", value=datetime.now().year, step=1, key="venc_new_anio")
            
            if st.button("💾 GUARDAR", key="btn_save_venc"):
                if v_uni:
                    mes_idx = meses_input.index(mes_sel) + 1
                    last_day = calendar.monthrange(anio_sel, mes_idx)[1]
                    fecha_final = f"{anio_sel}-{mes_idx:02d}-{last_day}"
                    
                    check_q = "SELECT fecha_venc FROM vencimientos WHERE unidad=? AND tipo=?"
                    existing_record = run_query(check_q, (v_uni, v_tipo))
                    if existing_record:
                        old_date = existing_record[0][0]
                        run_query("UPDATE vencimientos SET fecha_venc=? WHERE unidad=? AND tipo=?", (fecha_final, v_uni, v_tipo))
                        st.toast(f"🔄 Actualizado {v_uni} ({v_tipo}): {old_date} ➝ {fecha_final}", icon="🔄")
                        time.sleep(1.5)
                    else:
                        run_query("INSERT INTO vencimientos (unidad, tipo, fecha_venc) VALUES (?,?,?)", (v_uni, v_tipo, fecha_final))
                        st.toast(f"✅ Nuevo documento registrado: {v_uni} - {v_tipo}", icon="✅")
                        time.sleep(1)
                    st.rerun()
                else: st.warning("Selecciona una unidad")
            
            st.markdown("---")
            st.markdown("#### 🗑️ Borrar Registro")
            del_list = run_query("SELECT id, unidad, tipo FROM vencimientos")
            if del_list:
                sel_del = st.selectbox("Eliminar por ID:", [""] + [f"{r[0]} | {r[1]} - {r[2]}" for r in del_list])
                if st.button("🗑️ ELIMINAR") and sel_del:
                    id_to_del = sel_del.split(" | ")[0]
                    run_query("DELETE FROM vencimientos WHERE id=?", (id_to_del,))
                    st.rerun()

        with col_view:
            query = "SELECT id, unidad as 'UNIDAD', tipo as 'DOCUMENTO', fecha_venc as 'FECHA VENC' FROM vencimientos WHERE 1=1"
            params = []
            
            if f_uni and f_uni.strip() != "":
                query += " AND UPPER(TRIM(unidad)) = ?"
                params.append(f_uni.strip().upper())
            
            if f_cat:
                placeholders = ",".join(["?"] * len(f_cat))
                query += f" AND tipo IN ({placeholders})"
                params.extend(f_cat)
            
            if f_mes != "TODOS":
                mes_num = f"{meses_filter.index(f_mes):02d}"
                query += " AND strftime('%m', fecha_venc) = ?"
                params.append(mes_num)
            
            query += " ORDER BY fecha_venc ASC"
            
            conn = sqlite3.connect(DB_NAME)
            df_v = pd.read_sql_query(query, conn, params=params)
            conn.close()
            
            if not df_v.empty:
                df_v['FECHA VENC'] = pd.to_datetime(df_v['FECHA VENC'])
                
                def get_color(row):
                    venc = row['FECHA VENC']
                    hoy = datetime.now()
                    meses_venc = venc.year * 12 + venc.month
                    meses_hoy = hoy.year * 12 + hoy.month
                    diff = meses_venc - meses_hoy
                    
                    if diff < 0: return 'background-color: #ffcccc; color: #8B0000; font-weight: bold'
                    if diff == 0: return 'background-color: #ffcccc; color: #8B0000; font-weight: bold'
                    if diff == 1: return 'background-color: #fff3cd; color: #856404; font-weight: bold'
                    return 'background-color: #d4edda; color: #155724'
                
                meses_es = {1:"ENERO", 2:"FEBRERO", 3:"MARZO", 4:"ABRIL", 5:"MAYO", 6:"JUNIO", 7:"JULIO", 8:"AGOSTO", 9:"SEPTIEMBRE", 10:"OCTUBRE", 11:"NOVIEMBRE", 12:"DICIEMBRE"}
                df_v['MES'] = df_v['FECHA VENC'].apply(lambda x: f"{meses_es[x.month]} {x.year}")
                
                df_display = df_v[['UNIDAD', 'DOCUMENTO', 'MES', 'FECHA VENC']]
                
                st.dataframe(
                    df_display.style.apply(lambda x: [get_color(row) for row in [df_v.loc[x.name]] for _ in x], axis=1),
                    use_container_width=True,
                    hide_index=True,
                    column_config={"FECHA VENC": None}
                )
            else:
                st.info("No se encontraron registros.")

    with tab_cat:
        st.markdown("### ⚙️ Administración de Categorías")
        c1, c2, c3 = st.columns(3)
        with c1:
            st.markdown("#### ➕ Agregar")
            new_cat = st.text_input("Nueva Categoría").upper()
            if st.button("Guardar Nueva"):
                if new_cat:
                    run_query("INSERT OR IGNORE INTO cat_vencimientos VALUES (?)", (new_cat,))
                    st.success(f"Creada: {new_cat}"); time.sleep(1); st.rerun()
        with c2:
            st.markdown("#### ✏️ Editar")
            cats = [r[0] for r in run_query("SELECT tipo FROM cat_vencimientos ORDER BY tipo")]
            cat_old = st.selectbox("Categoría a Editar", [""] + cats)
            cat_new_name = st.text_input("Nuevo Nombre").upper()
            if st.button("Actualizar Nombre"):
                if cat_old and cat_new_name:
                    run_query("UPDATE cat_vencimientos SET tipo=? WHERE tipo=?", (cat_new_name, cat_old))
                    run_query("UPDATE vencimientos SET tipo=? WHERE tipo=?", (cat_new_name, cat_old))
                    st.success(f"Actualizado: {cat_old} -> {cat_new_name}"); time.sleep(1); st.rerun()
        with c3:
            st.markdown("#### 🗑️ Eliminar")
            cat_del = st.selectbox("Categoría a Borrar", [""] + cats, key="del_cat_sel")
            if st.button("Borrar Definitivamente"):
                if cat_del:
                    run_query("DELETE FROM cat_vencimientos WHERE tipo=?", (cat_del,))
                    st.warning(f"Eliminada: {cat_del}"); time.sleep(1); st.rerun()

# ==============================================================================
# 8. MÓDULO MANTENIMIENTO
# ==============================================================================
if st.session_state.menu_actual == "MANTENIMIENTO":
    st.markdown("### 🔧 Mantenimiento Preventivo")
    c1, c2 = st.columns([1, 2])
    with c1:
        st.markdown("##### Configurar Unidad")
        m_unidad = st.text_input("Unidad (Ej. F10)", key="maint_uni_input").upper()
        m_millas_last = st.number_input("Millas Último Servicio", min_value=0, step=100)
        m_intervalo = st.number_input("Intervalo Servicio", value=15000, step=1000)
        if st.button("💾 Guardar Configuración", use_container_width=True):
            if m_unidad:
                smart_save_tracto(m_unidad)
                run_query("INSERT OR REPLACE INTO mantenimiento VALUES (?,?,?,?)", (m_unidad, m_millas_last, m_intervalo, datetime.now().strftime("%Y-%m-%d")))
                st.success(f"Configurado para {m_unidad}"); st.rerun()

    with c2:
        st.markdown("##### 📊 Estado de la Flota")
        df_m = pd.read_sql_query("SELECT * FROM mantenimiento", sqlite3.connect(DB_NAME))
        if not df_m.empty:
            for index, row in df_m.iterrows():
                with st.container():
                    col_info, col_input = st.columns([2, 1])
                    with col_input:
                        millas_actuales = st.number_input(f"Millas Actuales {row['unidad']}", min_value=float(row['ultimo_servicio_millas']), step=100.0, key=f"millas_{row['unidad']}")
                    with col_info:
                        limite = row['ultimo_servicio_millas'] + row['intervalo_millas']
                        restante = limite - millas_actuales
                        porcentaje = max(0.0, min(1.0, 1 - (restante / row['intervalo_millas'])))
                        st.markdown(f"**{row['unidad']}** (Servicio: {row['fecha_servicio']})")
                        st.progress(porcentaje)
                        if restante <= 0:
                            st.error(f"🚨 VENCIDO")
                            if st.button(f"🛠️ REGISTRAR SERVICIO {row['unidad']}", key=f"btn_{row['unidad']}", type="primary"): popup_mantenimiento(row['unidad'], millas_actuales)
                        else: st.success(f"✅ OK ({restante:,.0f} millas restantes)")

# ==============================================================================
# 9. BLOQUE ADMIN & DEV
# ==============================================================================
st.markdown("<br><br>", unsafe_allow_html=True)

if not st.session_state.admin_unlocked:
    with st.expander("🔐 ACCESO ADMINISTRATIVO"):
        pwd = st.text_input("Ingrese Clave de Soporte", type="password")
        if st.button("DESBLOQUEAR SISTEMA"):
            if pwd == ADMIN_PASSWORD:
                st.session_state.admin_unlocked = True
                st.rerun()
            else:
                st.error("Clave Incorrecta")
else:
    st.markdown('<div class="admin-box">', unsafe_allow_html=True)
    c_head, c_exit = st.columns([3, 1])
    c_head.markdown("### 🔧 MODO DESARROLLADOR / SOPORTE")
    if c_exit.button("🔒 BLOQUEAR / SALIR"):
        st.session_state.admin_unlocked = False
        st.rerun()

    mode = st.radio("Herramienta:", ["EDITOR DE CÓDIGO", "RESTAURAR BACKUP", "🧪 ENTORNO SANDBOX"], horizontal=True)
    
    if mode == "EDITOR DE CÓDIGO":
        st.warning("⚠️ Editar este código afecta al sistema en vivo.")
        this_file = __file__
        try:
            with open(this_file, "r", encoding="utf-8") as f: code = f.read()
            new_code = st.text_area("Código Fuente", value=code, height=500)
            
            if st.button("🔴 GUARDAR CAMBIOS Y REINICIAR"):
                shutil.copy(this_file, f"{BACKUP_DIR}/code_backup_{int(time.time())}.py")
                with open(this_file, "w", encoding="utf-8") as f: f.write(new_code)
                st.success("Actualizado. Reiniciando...")
                time.sleep(1)
                st.rerun()
        except Exception as e:
            st.error(f"Error leyendo archivo: {e}")

    elif mode == "RESTAURAR BACKUP":
        st.info("Restaura la base de datos a un punto anterior.")
        backups = sorted([f for f in os.listdir(BACKUP_DIR) if f.endswith(".db")], reverse=True)
        if backups:
            bs = st.selectbox("Seleccionar Backup:", backups)
            if st.button("⚠️ RESTAURAR BD"):
                shutil.copy(f"{BACKUP_DIR}/{bs}", DB_NAME)
                st.success("Base de datos restaurada.")
                time.sleep(1)
                st.rerun()
        else:
            st.write("No hay backups disponibles.")
            
    elif mode == "🧪 ENTORNO SANDBOX":
        st.info("Lanza una versión de prueba aislada en el puerto 9000 sin afectar tu base de datos real.")
        
        is_running = os.path.exists("sandbox.pid")
        
        if is_running:
            st.success("🟢 El Sandbox está actualmente en ejecución (Puerto 9000).")
            # --- AQUÍ ESTÁ EL CAMBIO DE LA IP ---
            st.markdown("### [👉 CLIC AQUÍ PARA ABRIR EL SANDBOX](http://100.75.64.13:9000)")
            st.markdown("*Nota: Usando la IP de red especificada.*")
            
            if st.button("🛑 DETENER SANDBOX", type="primary"):
                try:
                    with open("sandbox.pid", "r") as f: pid = int(f.read().strip())
                    if os.name == 'nt':
                        subprocess.call(['taskkill', '/F', '/T', '/PID', str(pid)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                    else:
                        os.kill(pid, signal.SIGTERM)
                except Exception as e:
                    pass
                
                if os.path.exists("sandbox.pid"): os.remove("sandbox.pid")
                st.toast("Sandbox detenido correctamente.")
                time.sleep(1)
                st.rerun()
        else:
            try:
                with open(__file__, "r", encoding="utf-8") as f: default_code = f.read()
                
                default_code = default_code.replace('DB_NAME = "hydra_v1.db"', 'DB_NAME = "hydra_sandbox.db"')
                default_code = default_code.replace('APP_VERSION = "', 'APP_VERSION = "[SANDBOX] ')
                
                sandbox_code = st.text_area("Código a Testear (Modifícalo libremente. La Base de Datos ya fue protegida):", value=default_code, height=400)
                
                if st.button("🚀 LANZAR SANDBOX (PUERTO 9000)"):
                    with open("otd_sandbox_temp.py", "w", encoding="utf-8") as f:
                        f.write(sandbox_code)
                    
                    proc = subprocess.Popen(
                        [sys.executable, "-m", "streamlit", "run", "otd_sandbox_temp.py", "--server.port", "9000", "--server.headless", "true"],
                        stdout=subprocess.DEVNULL, 
                        stderr=subprocess.DEVNULL
                    )
                    
                    with open("sandbox.pid", "w") as f: 
                        f.write(str(proc.pid))
                    
                    st.toast("Lanzando Sandbox...")
                    time.sleep(2) 
                    st.rerun()
            except Exception as e:
                st.error(f"Error preparando el Sandbox: {e}")
            
    st.markdown('</div>', unsafe_allow_html=True)
from datetime import datetime

# Al momento de guardar la boleta
fecha_publicacion = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

# Ejemplo de inserción en SQLite
run_query(
    "INSERT INTO boletas (fecha, movimiento, descripcion, tracto, operador, fecha_publicacion) VALUES (?, ?, ?, ?, ?, ?)",
    (fecha, movimiento, descripcion, tracto, operador, fecha_publicacion)
)

