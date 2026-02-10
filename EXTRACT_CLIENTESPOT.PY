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
    "DATABASE=serauto;"
    "Trusted_Connection=yes;"
)
conn = pyodbc.connect(conn_str)

# ==============================
# Calcular fecha límite para últimos 2 años
# ==============================
hoy = datetime.today()
fecha_limite = hoy - timedelta(days=365*2)  # últimos 2 años

# ==============================
# Consulta SQL
# ==============================
query = f"""
SELECT
    IdClientesPot,
    FechaAlta,
    Online,
    Marca,
    Modelo,
    IdClientesProv,
    EstadoCivil,
    NumHijos,
    NivelFormacion,
    Ocupacion,
    UsoVehiculo,
    FechaBaja,
    FechaMod,
    Email
FROM clientespot
WHERE FechaAlta >= '{fecha_limite.strftime('%Y-%m-%d')}'
"""

df = pd.read_sql(query, conn)

# ==============================
# Transformaciones útiles
# ==============================
df = df.rename(columns={
    'IdClientesPot': 'lead_id',
    'FechaAlta': 'fecha_lead',
    'Online': 'online',
    'Marca': 'marca',
    'Modelo': 'modelo',
    'IdClientesProv': 'cliente_final_id',
    'EstadoCivil': 'estado_civil',
    'NumHijos': 'num_hijos',
    'NivelFormacion': 'nivel_formacion',
    'Ocupacion': 'ocupacion',
    'UsoVehiculo': 'uso_vehiculo',
    'FechaBaja': 'fecha_baja',
    'FechaMod': 'fecha_mod',
    'Email': 'email'
})

df['es_cliente'] = df['cliente_final_id'].notnull()

# Tipos y limpieza
df['fecha_lead'] = pd.to_datetime(df['fecha_lead'])
df['fecha_baja'] = pd.to_datetime(df['fecha_baja'], errors='coerce')
df['fecha_mod'] = pd.to_datetime(df['fecha_mod'], errors='coerce')
df['online'] = df['online'].fillna(0).astype(bool)
df['num_hijos'] = df['num_hijos'].fillna(0).astype(int)

# ==============================
# Guardar en parquet local con particiones año/mes
# ==============================
output_folder = './data/crm/leads/'
os.makedirs(output_folder, exist_ok=True)

df['year'] = df['fecha_lead'].dt.year
df['month'] = df['fecha_lead'].dt.month

for (y, m), group in df.groupby(['year', 'month']):
    path = os.path.join(output_folder, f'year={y}/month={m}/leads.parquet')
    os.makedirs(os.path.dirname(path), exist_ok=True)
    group.drop(columns=['year', 'month'], inplace=True)
    group.to_parquet(path, index=False)
    print(f"Guardado: {path}")

print("ETL clientespot últimos 2 años completado ✅")
