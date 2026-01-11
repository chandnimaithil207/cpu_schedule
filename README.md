# 🖥️ CPU Scheduling Simulator (Python)

A **GUI-based CPU Scheduling Simulator** built using **Python**, **Tkinter (ttkbootstrap)**, and **Matplotlib**.  
This project visualizes and compares popular **CPU scheduling algorithms** using **Gantt charts**, **step-by-step simulation**, and **performance metrics**.

---

## 📌 Features

- ✅ Interactive **Graphical User Interface**
- ✅ Add, remove, import, and export tasks (CSV)
- ✅ Supports **multiple CPU scheduling algorithms**
- ✅ **Real-time animation** of CPU execution
- ✅ **Step-by-step (manual + auto) execution mode**
- ✅ Visual **Gantt Chart**
- ✅ Per-task & average **performance metrics**
- ✅ Modular, clean, and extensible architecture

---

## 🧠 Supported Scheduling Algorithms

- **FCFS** – First Come First Serve  
- **SJF (NP)** – Shortest Job First (Non-Preemptive)  
- **SRTF** – Shortest Remaining Time First (Preemptive)  
- **Priority (NP)** – Priority Scheduling (Non-Preemptive)  
- **Priority (P)** – Priority Scheduling (Preemptive)  
- **Round Robin** – with configurable quantum  

---

## 📊 Metrics Calculated

- Completion Time  
- Waiting Time  
- Turnaround Time  
- Average Waiting Time  
- Average Turnaround Time  
- CPU Utilization  
- Throughput  
- Makespan  

---

## 🗂️ Project Structure

├── main.py # Entry point
├── app.py # GUI application (CPUSchedulerApp)
├── scheduler_algorithms.py # All scheduling algorithms
├── scheduler_models.py # Task data model
├── scheduler_metrics.py # Performance metrics calculation
├── scheduler_utils.py # Helper utilities
├── requirements.txt # (Optional) dependencies
└── README.md


---

## 🧩 Module Description

### `main.py`
- Launches the CPU Scheduling Simulator application.

### `app.py`
- Implements the full GUI using `ttkbootstrap`
- Handles:
  - Task management
  - Scheduler selection
  - Realtime & step execution
  - Visualization and metrics display

### `scheduler_models.py`
- Defines the `Task` data class:
  - Task ID, name, arrival time, burst time, priority, deadline

### `scheduler_algorithms.py`
- Contains implementations of all CPU scheduling algorithms
- Returns execution timelines for visualization

### `scheduler_metrics.py`
- Computes:
  - Waiting time
  - Turnaround time
  - CPU utilization
  - Throughput, makespan

### `scheduler_utils.py`
- Utility helpers:
  - Task copying
  - Timeline segment merging

---

## 🚀 How to Run the Project

### 1️⃣ Install Dependencies
```bash
pip install ttkbootstrap matplotlib
2️⃣ Run the Application
python main.py

📁 CSV File Format
Import / Export Task CSV Structure
tid,name,arrival,burst,priority,deadline
1,T1,0,5,2,10
2,T2,1,3,1,

🖱️ How to Use

Add tasks manually or import from CSV

Select a scheduling algorithm

Set:

Quantum (for Round Robin)

Time scale (for animation speed)

Choose:

Run (Realtime) for animated execution

Step Mode for step-by-step execution

Analyze:

Gantt Chart

Metrics panel

🎓 Academic Use

This project is ideal for:

Operating Systems Lab

CPU Scheduling Visualization

Mini Project / PBL

Teaching & Demonstration Tool

🔧 Future Enhancements

🔹 Deadline miss detection

🔹 Multicore scheduling

🔹 Export charts as images

🔹 Algorithm comparison mode

🔹 Dark/light theme toggle

👩‍💻 Author

Chandni Maithil
CPU Scheduling Simulator – Python Project

📜 License

This project is intended for educational use.
You are free to modify and extend it for learning purposes.
