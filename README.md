# 🔍 Dark Eye Core

Pipeline ETL para inteligencia de amenazas que recopila, normaliza y visualiza indicadores de compromiso (IoCs) de múltiples fuentes.

## 📋 Descripción

Dark Eye Core extrae datos de tres fuentes de inteligencia de amenazas:

- **AbuseIPDB**: IPs maliciosas reportadas
- **URLhaus**: URLs utilizadas para distribución de malware
- **AlienVault OTX**: Indicadores de compromiso diversos

Los datos son normalizados, almacenados en PostgreSQL y visualizados en Grafana.

## 🏗️ Arquitectura

```
Extract → Transform → Load → Visualize
   ↓          ↓         ↓        ↓
  APIs    Normalizers  PostgreSQL  Grafana
```

## 📁 Estructura del Proyecto

```
dark_eye_core/
├── extract/                 # Módulo de extracción
│   ├── common/              # Clase base y utilidades
│   ├── abuseipdb/           # Extractor AbuseIPDB
│   ├── urlhaus/             # Extractor URLhaus
│   └── otx/                 # Extractor OTX
├── transform/               # Módulo de transformación
│   ├── models.py            # Dataclasses
│   ├── normalizers.py       # Funciones de normalización
│   └── pipeline.py          # Orquestación
├── load/                    # Módulo de carga
│   └── postgres_loader.py   # Cargador PostgreSQL
├── pipelines/               # Pipeline principal
│   └── full_pipeline.py     # Orquestación ETL
├── output/                  # Archivos JSON generados
├── task_executor/airflow/   # Automatización con Airflow
├── Dockerfile               # Imagen Docker
├── docker-compose.yml       # Orquestación de servicios
└── requirements.txt         # Dependencias Python
```

## 🚀 Instalación y Uso

### Prerrequisitos

- Docker y Docker Compose
- Git

### 1. Clonar el repositorio

```bash
git clone https://gitlab.com/tu_usuario/dark_eye_core.git
cd dark_eye_core
```

### 2. Configurar variables de entorno

Crear archivo `.env` en la raíz:

```env
# PostgreSQL
POSTGRES_DB=dark_eye
POSTGRES_USER=dark_eye_user
POSTGRES_PASSWORD=tu_password_seguro

# APIs
ABUSEIPDB_API_KEY=tu_api_key
ABUSEIPDB_API_URL=https://api.abuseipdb.com/api/v2/blacklist
ABUSEIPDB_LIMIT=100
ABUSEIPDB_CONFIDENCE_MIN=90

URLHAUS_API_URL=https://urlhaus-api.abuse.ch/v1/urls/recent/

OTX_API_KEY=tu_api_key
OTX_API_URL=https://otx.alienvault.com/api/v1/pulses/subscribed

# Grafana
GRAFANA_USER=admin
GRAFANA_PASSWORD=admin
```

### 3. Construir y ejecutar

```bash
# Construir imagen
docker build -t dark-eye-pipeline:latest .

# Iniciar servicios
docker compose up -d

# Ver logs
docker compose logs -f pipeline
```

### 4. Acceder a Grafana

- URL: http://localhost:3000
- Usuario: admin
- Password: admin (o el configurado en .env)

## 🔧 Servicios

| Servicio | Puerto | Descripción |
|----------|--------|-------------|
| PostgreSQL | 5433 | Base de datos |
| Pipeline | - | ETL Python |
| Grafana | 3000 | Visualización |

## ⏰ Automatización con Airflow

```bash
cd task_executor/airflow
docker compose up -d
```

- URL Airflow: http://localhost:8080
- DAG: `dark_eye_daily` (ejecución diaria 03:00 UTC)

## 📊 Tablas en PostgreSQL

| Tabla | Descripción |
|-------|-------------|
| `abuseipdb_reports` | IPs maliciosas |
| `urlhaus_urls` | URLs de malware |
| `otx_indicators` | Indicadores OTX |
| `cross_indicators` | Indicadores correlacionados |

## 🛠️ Tecnologías

- Python 3.11
- Docker & Docker Compose
- PostgreSQL 15
- Grafana
- Apache Airflow
- psycopg3

## 👤 Autora

Paulina Peralta - Máster en Ciencia de Datos, La Salle BCN

