#!/bin/bash
# Prepara la base de datos dentro de Docker: crea o actualiza las tablas y carga los datos de prueba
# (o solo los roles si DATOS_DE_PRUEBA=0, para un servidor real).
# Los dos scripts se pueden correr varias veces: solo agregan lo que falta.
set -e
export SQLCMDPASSWORD="$DB_CLAVE"   # sqlcmd toma la contraseña de aquí
SQLCMD="/opt/mssql-tools18/bin/sqlcmd -S db -U sa -C -b -f 65001"

for intento in $(seq 1 60); do
  if $SQLCMD -Q "SELECT 1" -o /dev/null 2>/dev/null; then break; fi
  echo "Esperando a SQL Server ($intento)..."
  sleep 2
done

echo "Creando o actualizando las tablas..."
$SQLCMD -i /scripts/01_create_schema.sql
if [ "${DATOS_DE_PRUEBA:-1}" = "0" ]; then
  # Servidor real: sin usuarios ni datos de ejemplo (así no queda ninguna cuenta con contraseña conocida)
  echo "Creando solo los roles (DATOS_DE_PRUEBA=0)..."
  $SQLCMD -i /scripts/02_roles.sql
  echo "Base de datos lista. Cree el primer administrador con: docker compose exec backend python -m app.crear_admin"
else
  echo "Cargando los datos iniciales y de prueba..."
  $SQLCMD -i /scripts/02_seed_data.sql
  echo "Base de datos lista."
fi
