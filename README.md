# IoT Step Tracker

An offline-first IoT step tracking system for collecting, synchronizing, and analyzing accelerometer data using Python, MQTT, and digital signal processing.

## Project Overview

The goal of this project is to develop a compact, portable step tracker that can be attached to a keychain or carried throughout the day.

The device collects acceleration measurements and stores them locally without requiring a permanent network connection. Once a connection becomes available, the recorded data is automatically synchronized with a backend for storage, analysis, and visualization.

The project currently uses a Raspberry Pi 4 and simulated accelerometer data for development. A compact, battery-powered microcontroller with an accelerometer is planned for the final device.

## Key Features

- Offline-first sensor data collection and local storage
- Realistic three-axis accelerometer simulation
- MQTT-based batch synchronization
- Application-level acknowledgments and retry handling
- Idempotent backend data ingestion
- PostgreSQL database and FastAPI REST API
- Digital signal processing and frequency analysis
- Interactive data visualization using Streamlit
- Docker-based infrastructure
- Automated unit and integration testing

Step detection, activity recognition, and physical sensor integration are planned or under development.

## System Architecture

```mermaid
flowchart TD
    subgraph Edge Device
        A[Accelerometer / Simulation]
        B[Batch Collection]
        C[(Local Storage)]
        D[Sync Manager]

        A --> B --> C --> D
    end

    D -->|Batch Upload| E[MQTT Broker]
    E --> F[MQTT Subscriber]
    F --> G[Batch Repository]
    G --> H[(PostgreSQL)]
    G -->|ACK| E
    E -->|ACK| D

    H --> I[Signal Processing]
    I -.-> J[Step Detection]
    H --> K[FastAPI]
    J -.-> K
    K --> L[Streamlit Dashboard]
```

The modular architecture separates sensor acquisition, synchronization, backend services, data analysis, and visualization. This allows individual components to be extended or replaced independently.

## Technology Stack

| Component | Technology |
|---|---|
| Development Hardware | Raspberry Pi 4 |
| Target Hardware | Microcontroller with IMU |
| Programming Language | Python |
| Communication | MQTT, Paho MQTT |
| Message Broker | Eclipse Mosquitto |
| Local Storage | JSON |
| Backend | FastAPI |
| Database | PostgreSQL, SQLAlchemy |
| Data Analysis | NumPy, Pandas |
| Signal Processing | SciPy |
| Frontend | Streamlit, Plotly |
| Containerization | Docker, Docker Compose |
| Testing | pytest |
| Version Control | Git & GitHub |

## Edge Device

The edge device is responsible for sensor data acquisition, local storage, and synchronization with the backend.

### Sensor Simulation

A Python-based accelerometer simulation enables development and algorithm evaluation independently of physical hardware.

The simulation includes:

- Stationary, walking, and irregular motion patterns
- Gravitational acceleration and sensor noise
- Variable step frequencies and sensor orientations
- Configurable sampling frequency
- Ground-truth activity labels and step events

### Offline Storage and Synchronization

Measurements are grouped into batches and persisted locally before transmission.

The Sync Manager handles pending batches, MQTT communication, acknowledgment timeouts, and retries.

```mermaid
sequenceDiagram
    participant E as Edge Device
    participant M as MQTT Broker
    participant B as Backend
    participant D as PostgreSQL

    E->>E: Store batch locally
    E->>M: Publish batch
    M->>B: Forward batch
    B->>D: Validate and store batch
    D-->>B: Transaction committed
    B->>M: Application ACK
    M-->>E: Forward ACK
    E->>E: Remove acknowledged batch
```

Batches are only removed from local storage after receiving an application-level acknowledgment. Unique batch identifiers prevent duplicate database entries during retransmission.

## Backend

The backend receives, validates, stores, and provides access to sensor measurements.

Its main components include:

- MQTT subscriber for incoming sensor batches
- Payload validation
- SQLAlchemy database models and repositories
- Transactional batch storage and duplicate detection
- Application-level acknowledgment handling
- FastAPI REST interface

### REST API

| Method | Endpoint | Description |
|---|---|---|
| GET | `/health` | Backend health status |
| GET | `/readings` | Retrieve sensor measurements |
| GET | `/readings/latest` | Retrieve recent measurements |

Interactive API documentation is available at `/docs` and `/redoc`.

Dedicated endpoints for step counts and activity summaries are planned.

## Sensor Data Analysis

The initial step detection approach focuses on classical digital signal processing, providing an interpretable baseline for future machine learning approaches.

### Processing Pipeline

```mermaid
flowchart LR
    A[Raw Acceleration] --> B[Magnitude]
    B --> C[DC Removal]
    C --> D[Bandpass Filter]
    D -.-> E[Peak Detection]
    E -.-> F[Step Count]
```

The current analysis components include:

- Dataset loading and exploratory data analysis
- Acceleration magnitude calculation
- DC offset removal
- FFT-based frequency analysis
- Butterworth bandpass filtering

The current reference filter configuration uses a fourth-order Butterworth filter with a frequency range of 0.5–4 Hz and a sampling frequency of 50 Hz.

### Step Detection and Machine Learning

The planned baseline algorithm uses peak detection on the filtered acceleration magnitude. Detection results will be evaluated against simulated ground-truth step events.

Machine learning is considered a future extension for activity classification, false positive reduction, and improved robustness across different sensor placements.

## Frontend

The Streamlit dashboard communicates with the backend through the REST API.

Existing visualization capabilities include historical acceleration measurements, individual sensor axes, device selection, and time-based filtering.

Planned step tracking features include:

- Daily step counts
- Hourly and weekly activity statistics
- Raw and filtered acceleration signals
- Detected step events
- Device synchronization status

## Project Structure

The logical repository structure separates the main system components:

```text
iot-step-tracker/
├── edge/                  # Sensor acquisition and synchronization
├── backend/               # MQTT subscriber, database and REST API
├── frontend/              # Streamlit dashboard
├── Data analysis          # Simulation evaluation, EDA and DSP
├── tests/                 # Unit and integration tests
├── docker-compose.yml
├── pytest.ini
└── README.md
```

## Getting Started

### Prerequisites

- Python 3
- Docker and Docker Compose
- Git

Physical sensor hardware is not required when using simulated data.

### 1. Clone the Repository

```bash
git clone <repository-url>
cd <repository-name>
```

### 2. Configure Environment Variables

Create a `.env` file in the project root and configure the MQTT and database connection settings.

Example MQTT configuration:

```dotenv
MQTT_HOST=localhost
MQTT_PORT=1883
MQTT_DEVICE_ID=raspberry01
```

When running the edge application on a separate device, use the IP address or hostname of the MQTT broker.

### 3. Start the Infrastructure

```bash
docker compose up --build -d
```

### 4. Start the Edge Application

Install the required Python dependencies and start the edge application using its entry point.

The application generates simulated sensor data, stores it locally, and synchronizes pending batches with the backend.

### 5. Access the Applications

| Application | URL |
|---|---|
| FastAPI | http://localhost:8000 |
| Swagger UI | http://localhost:8000/docs |
| Streamlit | http://localhost:8501 |

Stop the infrastructure using:

```bash
docker compose down
```

## Testing

The project uses pytest for automated unit and integration testing, covering data models, local storage, synchronization, database operations, API functionality, and frontend components.

Run the test suite:

```bash
python -m pytest -v
```

Backend batch tests have been successfully executed. Further synchronization, signal processing, and end-to-end testing is pending.

## Development Roadmap

### Core Infrastructure

- [x] MQTT communication
- [x] PostgreSQL and SQLAlchemy integration
- [x] FastAPI backend
- [x] Streamlit frontend infrastructure
- [x] Docker integration
- [x] Automated backend testing

### Offline-First Architecture

- [x] Local batch storage
- [x] Batch transmission and acknowledgments
- [x] Duplicate batch handling
- [x] Sync Manager implementation
- [ ] Complete end-to-end synchronization testing

### Data Analysis

- [x] Realistic accelerometer simulation
- [x] Exploratory data analysis
- [x] Digital signal processing
- [ ] Step detection and evaluation
- [ ] Activity classification
- [ ] Machine learning-based improvements

### Application Integration

- [ ] Backend analytics integration
- [ ] Step tracking API endpoints
- [ ] Dedicated step tracking dashboard

### Hardware and Deployment

- [ ] Microcontroller and accelerometer integration
- [ ] Battery and power management
- [ ] Compact enclosure design
- [ ] Real-world algorithm validation
- [ ] Secure communication and authentication
- [ ] Remote deployment and CI/CD

## Project Status

**Active Development – December 2026**

The core IoT infrastructure, offline-first batch synchronization components, and initial signal processing pipeline have been developed.

The current focus is on implementing and evaluating step detection algorithms before integrating them into the backend and dashboard.

This project serves as a practical engineering and learning project combining IoT, embedded systems, backend development, digital signal processing, and machine learning.