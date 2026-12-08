# CloudSentry — Cloud Resource Utilization Monitoring & Cost Optimization Platform

CloudSentry is an enterprise-grade cloud resource monitoring, waste detection, machine learning forecasting, and cost governance dashboard designed for modern multi-tenant cloud operations.

Built as an advanced engineering product, CloudSentry bridges real-time infrastructure telemetry with automated rightsizing heuristics and autoregressive machine learning models to eliminate cloud compute waste and optimize infrastructure spending.

---

## 🎨 Enterprise Design System (Warm Ivory Palette)

CloudSentry implements a customized enterprise SaaS aesthetic rather than generic AI templates:
- **Background**: Warm Ivory (`#F7F5EF`)
- **Sidebar Navigation**: Forest Green (`#244B3C`)
- **Primary Accent**: Sage Green (`#83A68B`)
- **Card Surfaces**: Pure White (`#FFFFFF`) with subtle border lines (`#E2DED4`)
- **Secondary Accent**: Terracotta (`#C77B62`)
- **Warning Indicator**: Muted Amber (`#E9A15A`)
- **Critical / Danger**: Soft Coral Red (`#D97770`)
- **Body Typography**: Deep Charcoal (`#303A34`)

---

## 🚀 Key Features

1. **Role-Based Access Control (RBAC)**:
   - **Administrator**: Full cluster management, add/edit/delete VMs, telemetry ingestion, user management, and rightsizing actions.
   - **Cloud Manager**: Cluster-wide waste detection, ML predictions, cost analytics, and report exports. Cannot delete instances or modify user credentials.
   - **Developer**: Strictly isolated views scoped to assigned virtual machines, personal hardware usage metrics, and direct alerts. Cannot access cluster costs or administrative controls.

2. **Telemetry & Fleet Monitoring**:
   - Live inventory tracking vCPU, RAM, storage, status, and running costs.
   - Real-time search, multi-field filtering, and sorting.

3. **Rule-Based Waste Detection**:
   - Detects sustained idle instances (`Avg CPU < 5%`, `Avg RAM < 15%`) and over-provisioned underutilized instances.
   - Evaluates multi-period time windows to prevent false positives from temporary dips.

4. **Machine Learning Predictive Engine**:
   - Scikit-learn autoregressive time-series model (Ridge regression with lag-1, cyclical hour, rolling window features).
   - Real holdout validation with authentic Mean Absolute Error (MAE) and Root Mean Squared Error (RMSE) scores.

5. **Financial Rightsizing & Cost Optimization**:
   - Calculates baseline cloud spend vs. potential rightsized spend.
   - Computes savings percentage and annualized cost reduction.

6. **Auditable Reports**:
   - Instant export of CSV datasets for VM inventory, telemetry history, waste detection logs, and cost savings.

7. **Security & Data Integrity**:
   - Secure PBKDF2:SHA256 password hashing.
   - SQLite relational schema with foreign key cascades and activity audit logging.

---

## 🔑 Demonstration Credentials

| Role | Username | Password | Scope & Permissions |
| :--- | :--- | :--- | :--- |
| **Administrator** | `admin` | `Admin@123` | Full Cluster & User Management |
| **Cloud Manager** | `manager` | `Manager@123` | Read Analytics, ML, & Cost Reports |
| **Developer** | `developer` | `Developer@123` | Assigned VMs & Personal Telemetry |

*Note: All passwords are demonstrative and securely hashed using PBKDF2:SHA256 in the local SQLite database.*

---

## 💻 Tech Stack

- **Backend & Core Logic**: Python 3.10+
- **Frontend / Dashboard**: Streamlit
- **Data Engineering**: Pandas, NumPy
- **Machine Learning**: Scikit-learn (Ridge Regression)
- **Data Visualization**: Plotly Express & Plotly Graph Objects
- **Database Engine**: SQLite 3 with strict foreign key constraints
- **Security / Hashing**: Werkzeug Security / Bcrypt

---

## ⚙️ Installation & Running the Application

### 1. Navigate to Project Directory
```powershell
cd C:\Users\ASUS\.gemini\antigravity\scratch\CloudSentry
```

### 2. Install Required Dependencies
```powershell
pip install -r requirements.txt
```

### 3. Launch the Application
```powershell
python -m streamlit run app.py
```

The application will open automatically in your browser at `http://localhost:8501`.

---

## 🗄️ Database Architecture

The SQLite database (`cloudsentry.db`) contains 6 core relational tables:
1. `users`: Identity directory, salted hashes, roles, and activation status.
2. `virtual_machines`: Instance inventory, hardware specifications, hourly tariffs, and developer assignment.
3. `vm_metrics`: Historical time-series telemetry (timestamp, CPU usage, RAM usage).
4. `recommendations`: Algorithmic remediation tickets with priority levels and lifecycle state (Pending, Reviewed, Applied).
5. `alerts`: Active infrastructure notifications categorized by severity (`INFO`, `WARNING`, `CRITICAL`).
6. `activity_logs`: Audit trail recording administrative actions, logins, and downloads.

---

## 🧠 Prediction & Cost Calculation Methodology

### Machine Learning Forecasting
The prediction engine extracts historical telemetry for each virtual machine and generates:
- Linear trend features (`step`)
- Cyclical temporal features (`hour`)
- Autoregressive lag features (`cpu_lag1`, `ram_lag1`)
- Rolling moving averages (`cpu_roll3`, `ram_roll3`)

The model is evaluated using an 80/20 train/test split. Authentic **MAE** and **RMSE** values are computed against holdout data and displayed on the interface.

### Cost Calculation Engine
- **Current Monthly Spend**: $\sum (\text{hourly\_cost} \times 730\text{ hrs})$
- **Potential Savings**: Computed per-instance based on sustained idle (100% reclaimable) or underutilization downscaling (50% over-provisioning reduction).
- **Savings (%)**:
$$\text{Savings (\%)} = \frac{\text{Current Cost} - \text{Optimized Cost}}{\text{Current Cost}} \times 100$$
