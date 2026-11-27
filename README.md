# IoT Motion Analysis

An end-to-end IoT platform for collecting, storing, visualizing, and analyzing motion data using a Raspberry Pi, MQTT, Python, and machine learning.

The project focuses on building a modular, containerized IoT architecture that connects edge devices with a backend infrastructure and provides a foundation for intelligent sensor data analysis.

## Features

- Three-axis motion data simulation on a Raspberry Pi
- MQTT-based communication between edge devices and backend
- Persistent sensor data storage using PostgreSQL
- Database operations using SQLAlchemy
- Batch database operations
- REST API built with FastAPI
- Interactive data visualization using Streamlit and Plotly
- Containerized services using Docker and Docker Compose
- Automated software testing using pytest
- Environment-based configuration
- Modular architecture with separation of responsibilities
- Planned machine learning-based motion classification

## System Architecture

```mermaid
flowchart TD
    A[Raspberry Pi 4] --> B[MQTT Broker]
    B --> C[MQTT Subscriber]
    C --> D[(PostgreSQL)]
    E[FastAPI Backend] <--> D
    F[Streamlit Dashboard] <--> E
    D -.-> G[Machine Learning]
    G -.-> E
```

The system consists of five main layers:

| Layer | Responsibility |
|---|---|
| Edge | Motion data generation and transmission |
| Communication | MQTT-based message distribution |
| Backend | Data ingestion, storage, and API access |
| Frontend | Interactive sensor data visualization |
| Machine Learning | Motion classification and analysis (planned) |

The individual components are designed to operate independently, allowing future extensions without major architectural changes.

## Technology Stack

| Component | Technology |
|---|---|
| Edge Device | Raspberry Pi 4 Model B |
| Programming Language | Python |
| Communication Protocol | MQTT |
| MQTT Broker | Eclipse Mosquitto |
| MQTT Client | Paho MQTT |
| Backend Framework | FastAPI |
| Database | PostgreSQL |
| ORM | SQLAlchemy |
| Frontend | Streamlit |
| Visualization | Plotly |
| Data Processing | NumPy, Pandas |
| Containerization | Docker, Docker Compose |
| Testing | pytest |
| Configuration | Environment Variables |
| Version Control | Git & GitHub |
| Target Deployment | Linux VM |

## Edge Device

The Raspberry Pi acts as the data source of the IoT system.

Until a physical motion sensor is integrated, motion data is generated using a Python-based simulation.

The simulation generates three-axis motion signals with configurable noise and randomness to represent different motion states.

### Example Sensor Message

```json
{
    "device_id": "raspberry01",
    "timestamp": "2026-11-20T13:11:21.035327+00:00",
    "x": 2.4495,
    "y": -0.1633,
    "z": 3.8451,
    "mode": "shaking"
}
```

| Field | Description |
|---|---|
| `device_id` | Unique identifier of the edge device |
| `timestamp` | UTC measurement timestamp |
| `x` | Motion value along the X-axis |
| `y` | Motion value along the Y-axis |
| `z` | Motion value along the Z-axis |
| `mode` | Ground-truth motion label |

The motion labels provide a foundation for supervised machine learning.

## MQTT Communication

Communication between the edge device and the backend is handled through MQTT using a publish-subscribe architecture.

Eclipse Mosquitto acts as the central message broker.

The backend subscribes to device topics, receives incoming JSON messages, and forwards sensor measurements to the database layer.

This architecture decouples data producers from data consumers and allows additional devices or processing services to be integrated.

## Backend

The backend is responsible for receiving, storing, and providing access to sensor measurements.

### Database

PostgreSQL is used for persistent storage of time-series sensor data.

Database access is implemented using SQLAlchemy and separated from the application logic.

The database layer supports:

- Reading sensor measurements
- Writing individual measurements
- Batch operations
- Database session management
- Reusable database access functions

Batch operations provide a foundation for processing larger amounts of sensor data efficiently.

### REST API

FastAPI provides a standardized interface between the backend and external applications.

#### Available Endpoints

| Method | Endpoint | Description |
|---|---|---|
| GET | `/health` | API health status |
| GET | `/readings` | Retrieve sensor measurements |
| GET | `/readings/latest` | Retrieve recent sensor measurements |

Interactive API documentation is provided automatically by FastAPI:

- Swagger UI: `/docs`
- ReDoc: `/redoc`

Additional endpoints for statistical analysis, data quality monitoring, and machine learning predictions are planned.

## Frontend

The frontend is based on Streamlit and Plotly and communicates with the backend through the REST API.

It is designed to provide an interactive overview of incoming and historical sensor measurements.

The frontend architecture separates:

- API communication
- Data management
- Data preprocessing
- Visualization components
- Dashboard layout
- Application configuration

This separation allows individual components to be maintained, extended, and tested independently.

### Visualization

The dashboard focuses on:

- Three-axis motion signals
- Historical sensor measurements
- Recent sensor measurements
- Device-specific data
- Motion pattern visualization

Future extensions include statistical analysis, frequency-domain visualization, data quality indicators, and machine learning predictions.

## Machine Learning

The next major development phase focuses on automated motion classification using sensor time-series data.

The planned machine learning pipeline consists of:

1. Data collection
2. Data preprocessing
3. Sliding-window segmentation
4. Feature extraction
5. Model training
6. Model evaluation
7. Backend inference integration
8. Prediction visualization

Traditional machine learning models, such as Random Forests and Support Vector Machines, will be evaluated as baseline approaches.

A one-dimensional Convolutional Neural Network (1D CNN) is considered as a more advanced approach for learning temporal motion patterns directly from sensor data.

The long-term goal is to classify motion states based on incoming measurements rather than relying on simulation labels.

## Repository Structure

The following overview illustrates the logical organization of the project.

```text
iot-motion-analysis/
├── edge/
│   ├── data_simulation.py
│   └── sensor_reading.py
│
├── backend/
│   └── ...
│
├── frontend/
│   ├── app.py
│   ├── api_client.py
│   ├── config.py
│   ├── data_manager.py
│   ├── data_processing.py
│   ├── components/
│   │   ├── charts.py
│   │   └── dashboard.py
│   ├── tests/
│   ├── requirements.txt
│   └── Dockerfile
│
├── .env
├── .gitignore
├── docker-compose.yml
└── README.md
```

## Getting Started

### Prerequisites

- Docker
- Docker Compose
- Python 3
- Git
- Raspberry Pi or another compatible edge device

### 1. Clone the Repository

```bash
git clone <repository-url>
cd <repository-name>
```

### 2. Configure Environment Variables

Create a `.env` file in the project root and configure the required MQTT and database connection settings.

Example edge-device configuration:

```dotenv
MQTT_HOST=<broker-ip-address>
MQTT_PORT=1883
DEVICE_ID=raspberry01
```

Database credentials and internal service addresses must match the Docker Compose configuration.

Environment files containing credentials should not be committed to version control.

### 3. Start the Services

Start the configured infrastructure using Docker Compose:

```bash
docker compose up --build -d
```

Check the status of the services:

```bash
docker compose ps
```

View service logs:

```bash
docker compose logs -f
```

Stop the infrastructure:

```bash
docker compose down
```

### 4. Start the Edge Device

Install the required Python dependencies on the Raspberry Pi, configure the MQTT connection, and start the edge publisher.

The device will continuously generate and publish simulated motion measurements.

The backend receives the measurements and stores them in PostgreSQL.

### 5. Access the Applications

When using the default application ports:

| Application | URL |
|---|---|
| FastAPI | http://localhost:8000 |
| Swagger UI | http://localhost:8000/docs |
| ReDoc | http://localhost:8000/redoc |
| Streamlit Dashboard | http://localhost:8501 |

## Testing

Automated testing is used to verify individual software components and their interactions.

The project uses pytest as its primary testing framework.

The testing approach includes:

- Unit testing
- Integration testing
- Backend functionality testing
- API testing
- Frontend data processing tests
- Streamlit application testing using AppTest

Tests can be executed locally using:

```bash
python -m pytest
```

The frontend Docker configuration separates testing and production environments using a multi-stage Dockerfile.

A dedicated Docker Compose profile, `frontend-tests`, is provided for containerized frontend testing.

CI/CD integration is currently deferred.

## Deployment

Docker Compose is used to manage the individual infrastructure services.

The containerized architecture provides:

- Reproducible development environments
- Independent service management
- Internal service communication
- Simplified dependency management
- Persistent database storage
- Portability between development and deployment environments

The current infrastructure is intended for local development, with deployment to a remote Linux VM planned as a future step.

## Development Roadmap

### Phase 1 – Edge Device & Communication

- [x] Raspberry Pi headless setup
- [x] Simulated motion data generation
- [x] MQTT broker setup
- [x] MQTT publisher
- [x] MQTT subscriber
- [x] Environment-based configuration

### Phase 2 – Backend Infrastructure

- [x] PostgreSQL integration
- [x] SQLAlchemy integration
- [x] Database access functions
- [x] Batch database operations
- [x] FastAPI REST API
- [x] Docker integration
- [x] Automated backend tests

### Phase 3 – Frontend & Visualization

- [x] Streamlit frontend structure
- [x] FastAPI client
- [x] Data management and processing structure
- [x] Plotly visualization components
- [x] Modular dashboard structure
- [x] Frontend test implementation
- [x] Frontend Docker configuration
- [ ] Frontend integration and test verification
- [ ] Extended statistical visualization
- [ ] Data quality monitoring

### Phase 4 – Machine Learning

- [ ] Labeled dataset generation
- [ ] Data preprocessing
- [ ] Sliding-window segmentation
- [ ] Feature extraction
- [ ] Baseline classification models
- [ ] Neural network implementation
- [ ] Model evaluation
- [ ] Backend inference integration
- [ ] Prediction visualization

### Phase 5 – Cloud Deployment

- [ ] Remote Linux VM setup
- [ ] Secure MQTT communication
- [ ] Authentication and authorization
- [ ] Production deployment
- [ ] Logging and monitoring
- [ ] CI/CD pipeline

### Phase 6 – Physical Sensor Integration

- [ ] Physical IMU integration
- [ ] Sensor calibration
- [ ] Real-world motion data collection
- [ ] Model evaluation using real sensor data

## Project Objectives

This project serves as a practical engineering and learning project covering:

- Distributed IoT architectures
- Edge-to-server communication
- Python backend development
- REST API design
- Relational database integration
- Time-series data processing
- Interactive data visualization
- Automated software testing
- Containerized applications
- Machine learning integration
- Cloud infrastructure and deployment

The focus is on building a maintainable and extensible end-to-end system rather than an isolated machine learning application.

## Project Status

**Work in Progress**

The core IoT backend infrastructure is operational, including MQTT communication, PostgreSQL storage, FastAPI, Docker integration, and automated backend testing.

The frontend architecture and visualization components have been developed and are undergoing integration and verification.

The next major development phase will focus on sensor data analysis and machine learning-based motion classification.