import os
import pyodbc
import pandas as pd
from datetime import datetime, timedelta

# ==============================
# Conexión SQL Server con Windows Auth
# ==============================
conn_str = (
    "DRIVER={ODBC Driver 17 for SQL Server};"
    "SERVER=localhost;"   # Cambia si tu servidor no es localhost
    "DATABASE=Serauto;"
    "Trusted_Connection=yes;"
)
conn = pyodbc.connect(conn_str)

# ==============================
# Fecha límite últimos 2 años
# ==============================
hoy = datetime.today()
fecha_limite = hoy - timedelta(days=365*2)

# ==============================
# Consulta SQL con columnas esenciales
# ==============================
query = f"""
SELECT
    IdClientesPot,
    NumOferta,
    FechaAlta,
    FechaPedido,
    OfertaAceptada,
    PrecioOferta,
    FechaValidez,
    IdVNOMarcasModelos,
    IdVNOMarcasColores,
    ImporteCampaña,
    DtoPorc,
    PrecioTransporte,
    PrecioPintura,
    FechaAutorizacion,
    AutorizadoPor
FROM ClientesPotOfertas
WHERE FechaAlta >= '{fecha_limite.strftime('%Y-%m-%d')}'
"""

df = pd.read_sql(query, conn)

# ==============================
# Renombrar columnas para analítica
# ==============================
df = df.rename(columns={
    'NumOferta': 'oferta_id',           # identificador único de la oferta
    'IdClientesPot': 'lead_id',         # referencia al lead
    'FechaAlta': 'fecha_oferta',
    'FechaPedido': 'fecha_pedido',
    'OfertaAceptada': 'oferta_aceptada',
    'PrecioOferta': 'precio_oferta',
    'FechaValidez': 'fecha_validez',
    'IdVNOMarcasModelos': 'id_modelo',
    'IdVNOMarcasColores': 'id_color',
    'ImporteCampaña': 'importe_campana',
    'DtoPorc': 'dto_porcentaje',
    'PrecioTransporte': 'precio_transporte',
    'PrecioPintura': 'precio_pintura',
    'FechaAutorizacion': 'fecha_autorizacion',
    'AutorizadoPor': 'autorizado_por'
})

# ==============================
# Transformaciones y flags
# ==============================
df['oferta_aceptada'] = df['oferta_aceptada'].fillna(0).astype(bool)

# Fechas
df['fecha_oferta'] = pd.to_datetime(df['fecha_oferta'])
df['fecha_pedido'] = pd.to_datetime(df['fecha_pedido'], errors='coerce')
df['fecha_validez'] = pd.to_datetime(df['fecha_validez'], errors='coerce')
df['fecha_autorizacion'] = pd.to_datetime(df['fecha_autorizacion'], errors='coerce')

# Valores numéricos
df['precio_oferta'] = df['precio_oferta'].fillna(0)
df['importe_campana'] = df['importe_campana'].fillna(0)
df['dto_porcentaje'] = df['dto_porcentaje'].fillna(0)
df['precio_transporte'] = df['precio_transporte'].fillna(0)
df['precio_pintura'] = df['precio_pintura'].fillna(0)

# ==============================
# Guardar en Parquet particionado por año/mes
# ==============================
script_dir = os.path.dirname(os.path.abspath(__file__))
output_folder = os.path.join(script_dir, '..', 'data', 'crm', 'ofertas')
os.makedirs(output_folder, exist_ok=True)

df['year'] = df['fecha_oferta'].dt.year
df['month'] = df['fecha_oferta'].dt.month

for (y, m), group in df.groupby(['year', 'month']):
    path = os.path.join(output_folder, f'year={y}/month={m}/ofertas.parquet')
    os.makedirs(os.path.dirname(path), exist_ok=True)
    group.drop(columns=['year', 'month'], inplace=True)
    group.to_parquet(path, index=False)
    print(f"Guardado: {path}")

print("ETL clientespotofertas últimos 2 años completado ✅")