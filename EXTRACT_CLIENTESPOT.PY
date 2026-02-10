import os
import glob
import pyodbc
import pandas as pd
import pyarrow.parquet as pq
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
# Función para obtener la última fecha de los Parquet existentes
# ==============================
def get_max_fecha_from_parquet(folder='./data/crm/leads/'):
    files = glob.glob(f'{folder}/**/*.parquet', recursive=True)
    
    if not files:
        # Si no hay parquet previos, usamos 2 años atrás
        return datetime.today() - timedelta(days=365*2)
    
    max_fecha = datetime.min
    for f in files:
        table = pq.read_table(f, columns=['fecha_lead'])
        df = table.to_pandas()
        file_max = df['fecha_lead'].max()
        if file_max > max_fecha:
            max_fecha = file_max
    return max_fecha

# ==============================
# Última fecha procesada
# ==============================
ultima_fecha = get_max_fecha_from_parquet()
print(f"Última fecha encontrada en Parquet: {ultima_fecha}")

# Redondeamos a segundos para SQL Server
ultima_fecha_sql = ultima_fecha.replace(microsecond=0)

# ==============================
# Consulta SQL incremental usando parámetro
# ==============================
query = """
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
WHERE FechaAlta > ?
"""

df = pd.read_sql(query, conn, params=[ultima_fecha_sql])

if df.empty:
    print("No hay registros nuevos desde la última ejecución ✅")
else:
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

    df['fecha_lead'] = pd.to_datetime(df['fecha_lead'])
    df['fecha_baja'] = pd.to_datetime(df['fecha_baja'], errors='coerce')
    df['fecha_mod'] = pd.to_datetime(df['fecha_mod'], errors='coerce')
    df['online'] = df['online'].fillna(0).astype(bool)
    df['num_hijos'] = df['num_hijos'].fillna(0).astype(int)

    # ==============================
    # Mostrar resumen de filas extraídas
    # ==============================
    print(f"Filas extraídas desde SQL: {len(df)}")
    print(f"Filas a guardar en Parquet: {len(df)}")
    print(df[['fecha_lead', 'lead_id', 'cliente_final_id']].head())  # preview de primeras filas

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

    # ==============================
    # Mensaje final con la última fecha procesada
    # ==============================
    max_fecha = df['fecha_lead'].max()
    print(f"Última fecha procesada: {max_fecha}")

print("ETL clientespot incremental completado ✅")
