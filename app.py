import threading
import time
import csv
from typing import List, Tuple, Dict, Optional # Added Optional

import ttkbootstrap as tb
from ttkbootstrap.constants import *
from tkinter import messagebox, filedialog

from matplotlib.figure import Figure
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg

from scheduler_models import Task
from scheduler_algorithms import SCHEDULERS
from scheduler_metrics import compute_metrics
import matplotlib.patches as mpatches
import matplotlib.colors as mcolors
import random # Added for plotting utility

Timeline = List[Tuple[int,int,int]]

class CPUSchedulerApp:
    def __init__(self):
        self.style = tb.Style("superhero")
        self.root = self.style.master
        self.root.title("CPU Scheduling Simulator")
        w,h = 1200,760
        sw,sh = self.root.winfo_screenwidth(), self.root.winfo_screenheight()
        self.root.geometry(f"{w}x{h}+{(sw-w)//2}+{(sh-h)//2}")

        self.tasks: List[Task] = []
        self.next_tid = 1

        # for realtime animation
        self.current_thread = None
        self.stop_flag = threading.Event()
        self.pause_flag = threading.Event()
        
        # for step mode
        self.step_timeline = None
        self.step_index = 0
        self.step_algo = ""

        self.build_ui()

    def build_ui(self):
        # --- Header ---
        header = tb.Frame(self.root, padding=8)
        header.pack(fill="x")
        tb.Label(header, text="CPU Scheduling Simulator", font=("Segoe UI", 18, "bold")).pack(side="left")
        tb.Frame(header).pack(side="left", expand=True)
        # Added Import Tasks button to match the new 'app.py' functionality
        tb.Button(header, text="Import Tasks (CSV)", bootstyle="outline-info", command=self.import_tasks).pack(side="right", padx=6) 
        tb.Button(header, text="Export Tasks (CSV)", bootstyle="outline-secondary", command=self.export_tasks).pack(side="right", padx=6)
        tb.Button(header, text="Clear All", bootstyle="outline-danger", command=self.clear_all).pack(side="right", padx=6)

        # --- Main Frame (Left/Right) ---
        main = tb.Frame(self.root, padding=8)
        main.pack(fill="both", expand=True)

        # --- Left Panel: Controls ---
        left = tb.Frame(main); left.pack(side="left", fill="y", padx=(0,10))

        # 1. Add Task Form
        form = tb.Labelframe(left, text="Add Task", padding=10)
        form.pack(fill="x")
        labels = ["Name","Arrival","Burst","Priority","Deadline"]
        self.entries = {}
        # Used a simple loop with default values for replication
        for i,lab in enumerate(labels):
            tb.Label(form, text=lab).grid(row=i, column=0, sticky="w", padx=6, pady=4)
            e = tb.Entry(form, width=18)
            e.grid(row=i, column=1, padx=6, pady=4)
            self.entries[lab.lower()] = e
            # Set default values for convenience
            # if lab == "Arrival": e.insert(0,"0")
            # if lab == "Burst": e.insert(0,"10")
            # if lab == "Priority": e.insert(0,"0")
        
        tb.Button(form, text="Add Task", bootstyle="success", command=self.add_task).grid(row=len(labels), column=0, padx=6, pady=8)
        tb.Button(form, text="Remove Selected", bootstyle="danger", command=self.remove_selected).grid(row=len(labels), column=1, padx=6, pady=8)

        # 2. Scheduler Controls
        controls = tb.Labelframe(left, text="Scheduler Controls", padding=8)
        controls.pack(fill="x", pady=(8,0))
        self.algo_var = tb.StringVar(value="FCFS")
        self.algo_cb = tb.Combobox(controls, values=list(SCHEDULERS.keys()), textvariable=self.algo_var, state="readonly", width=20)
        self.algo_cb.grid(row=0, column=0, columnspan=2, padx=6, pady=4)
        
        tb.Label(controls, text="RR quantum / Param").grid(row=1,column=0, sticky="w", padx=6)
        self.param_entry = tb.Entry(controls, width=8); self.param_entry.grid(row=1,column=1, padx=6); self.param_entry.insert(0,"2")
        
        tb.Label(controls, text="Time scale (sec/unit)").grid(row=2,column=0, sticky="w", padx=6)
        self.scale_entry = tb.Entry(controls, width=8); self.scale_entry.grid(row=2,column=1, padx=6); self.scale_entry.insert(0,"0.12")

        tb.Button(controls, text="Run (Realtime)", bootstyle="primary", command=self.run_realtime).grid(row=3,column=0, padx=6, pady=8)
        tb.Button(controls, text="Step Mode", bootstyle="info", command=self.start_step_mode).grid(row=3,column=1, padx=6, pady=8)

        # 3. Metrics Text Area
        metrics_frame = tb.Labelframe(left, text="Metrics", padding=6)
        metrics_frame.pack(fill="x", pady=(8,0))
        self.metrics_text = tb.Text(metrics_frame, height=14, width=36, state="disabled")
        self.metrics_text.pack(padx=4, pady=4)

        # --- Right Panel: Table + Plots ---
        right = tb.Frame(main); right.pack(side="left", fill="both", expand=True)

        # 1. Tasks Table
        tframe = tb.Labelframe(right, text="Tasks", padding=6)
        tframe.pack(fill="x")
        cols = ("tid","name","arrival","burst","priority","deadline")
        self.tree = tb.Treeview(tframe, columns=cols, show="headings", height=6)
        for c,w in zip(cols,(60,220,80,80,80,80)):
            self.tree.heading(c, text=c.capitalize()); self.tree.column(c,width=w,anchor="center")
        self.tree.pack(fill="x")
        tb.Button(tframe, text="Refresh", bootstyle="outline-info", command=self.refresh_table).pack(side="left", padx=6, pady=6)

        # 2. Visualizations
        viz = tb.Labelframe(right, text="Visualizations", padding=6)
        viz.pack(fill="both", expand=True)
        
        # Matplotlib setup
        self.fig = Figure(figsize=(8,6), tight_layout=True)
        # Replicated the two subplots
        self.ax_gantt = self.fig.add_subplot(211)
        self.ax_comp = self.fig.add_subplot(212)
        self.canvas = FigureCanvasTkAgg(self.fig, master=viz)
        self.canvas.get_tk_widget().pack(fill="both", expand=True)

        # --- Footer ---
        footer = tb.Frame(self.root, padding=6)
        footer.pack(fill="x", side="bottom")
        self.status_label = tb.Label(footer, text="Ready", bootstyle="secondary")
        self.status_label.pack(side="left")
        
        # Initial draw
        self.ax_gantt.set_title("Gantt Chart")
        self.ax_comp.set_title("Per-Task Metrics")
        self.canvas.draw()


    # -----------------------------
    # Task operations (Updated from simplified app.py)
    # -----------------------------
    def add_task(self):
        # Replicated logic from cpu_scheduler_app.py
        try:
            name = self.entries["name"].get().strip()
            arrival = int(self.entries["arrival"].get().strip())
            burst = int(self.entries["burst"].get().strip())
            priority = int(self.entries["priority"].get().strip() or 0)
            dl_raw = self.entries["deadline"].get().strip()
            deadline = int(dl_raw) if dl_raw else None
            
            if not name:
                # Default name if none provided
                name = f"T{self.next_tid}" 

            # Check for non-negative values
            if arrival < 0 or burst <= 0 or priority < 0:
                messagebox.showwarning("Input", "Arrival/Priority must be >= 0. Burst must be > 0.")
                return

            t = Task(self.next_tid, name, arrival, burst, priority, deadline)
            self.next_tid += 1
            self.tasks.append(t)
            self.refresh_table()
            
            # --- CORRECTED: Clear ALL input fields after successful task addition ---
            self.entries["name"].delete(0,"end")
            self.entries["arrival"].delete(0,"end")   # FIX: Clear Arrival
            self.entries["burst"].delete(0,"end")     # FIX: Clear Burst
            self.entries["priority"].delete(0,"end")  # FIX: Clear Priority
            self.entries["deadline"].delete(0,"end") 

        except ValueError:
            messagebox.showerror("Input Error", "Arrival/Burst/Priority/Deadline must be valid integers")

    def remove_selected(self):
        sel = self.tree.selection()
        if not sel:
            messagebox.showinfo("Remove", "Select a task")
            return
        # tid is the first value in the selected item's 'values' tuple
        tid = int(self.tree.item(sel[0])["values"][0]) 
        self.tasks = [t for t in self.tasks if t.tid != tid]
        self.refresh_table()

    def refresh_table(self):
        for r in self.tree.get_children(): self.tree.delete(r)
        # Columns in tree are: ("tid","name","arrival","burst","priority","deadline")
        for t in self.tasks:
            self.tree.insert("", "end", values=(t.tid,t.name,t.arrival,t.burst,t.priority,t.deadline or ""))

    def clear_all(self):
        if messagebox.askyesno("Confirm", "Clear all tasks?"):
            self.tasks = []; self.next_tid = 1
            self.refresh_table()
            # Clear plots and metrics
            self.ax_gantt.clear(); self.ax_comp.clear(); self.canvas.draw()
            self.metrics_text.config(state="normal"); self.metrics_text.delete("1.0","end"); self.metrics_text.config(state="disabled")
            self.status_label.config(text="Cleared")
            
    # --- Import/Export (fixed for modular Task structure) ---
    def import_tasks(self):
        file_path = filedialog.askopenfilename(filetypes=[("CSV Files", "*.csv")])
        if not file_path:
            return
        new_tasks = []
        try:
            with open(file_path, newline="", encoding="utf-8") as f:
                reader = csv.DictReader(f)
                for row in reader:
                    # Column names from export_tasks: "tid","name","arrival","burst","priority","deadline"
                    tid_raw = row.get("tid")
                    name = row.get("name", f"T{self.next_tid}")
                    arrival = int(row["arrival"])
                    burst = int(row["burst"])
                    priority = int(row.get("priority", 0))
                    deadline = int(row["deadline"]) if row.get("deadline") else None

                    # Use existing tid if present, otherwise use next_tid
                    tid = int(tid_raw) if tid_raw and tid_raw.isdigit() else self.next_tid
                    
                    t = Task(tid, name, arrival, burst, priority, deadline)
                    new_tasks.append(t)
                    self.next_tid = max(self.next_tid, tid + 1)
            
            self.tasks.extend(new_tasks)
            self.refresh_table()
            messagebox.showinfo("Imported", f"Successfully imported {len(new_tasks)} tasks.")

        except Exception as e:
            messagebox.showerror("Import Error", f"Failed to import tasks: {e}")

    def export_tasks(self):
        if not self.tasks:
            messagebox.showinfo("Export", "No tasks to export"); return
        fname = filedialog.asksaveasfilename(defaultextension=".csv", filetypes=[("CSV","*.csv")])
        if not fname: return
        # Ensure column names match Task attributes
        rows = [(t.tid,t.name,t.arrival,t.burst,t.priority,t.deadline or "") for t in self.tasks]
        with open(fname, "w", newline="", encoding="utf-8") as fh:
            w = csv.writer(fh); 
            w.writerow(["tid","name","arrival","burst","priority","deadline"]); 
            w.writerows(rows)
        messagebox.showinfo("Export", f"Wrote {len(rows)} rows to {fname}")

    # -----------------------------
    # Run realtime (Replicated)
    # -----------------------------
    def run_realtime(self):
        if not self.tasks:
            messagebox.showinfo("Run", "Add tasks first")
            return
        if self.current_thread and self.current_thread.is_alive():
            messagebox.showinfo("Run", "Simulation already running")
            return
        
        algo = self.algo_var.get()
        try:
            timescale = float(self.scale_entry.get() or 0.12)
            param = int(self.param_entry.get() or 2)
        except ValueError:
            messagebox.showerror("Input Error", "Time scale and RR quantum/Param must be valid numbers.")
            return

        # compute timeline
        try:
            if algo == "Round Robin":
                timeline = SCHEDULERS[algo](self.tasks, param)
            else:
                timeline = SCHEDULERS[algo](self.tasks)
        except Exception as e:
            messagebox.showerror("Scheduler Error", str(e)); return
        
        metrics = compute_metrics(self.tasks, timeline)
        self.show_metrics(metrics, algo)
        
        # animate segments in a background thread
        self.stop_flag.clear(); self.pause_flag.clear()
        
        def animator():
            self.root.after(0, lambda: self.status_label.config(text=f"Animating {algo} ..."))
            accum = []
            for seg in timeline:
                if self.stop_flag.is_set():
                    break
                # Check for pause
                while self.pause_flag.is_set():
                    time.sleep(0.05)
                    if self.stop_flag.is_set(): break
                    
                accum.append(seg)
                # update plot on main thread
                self.root.after(0, lambda tl=accum.copy(): self.plot_gantt(tl))
                
                seg_dur = seg[2] - seg[1]
                time.sleep(max(0.01, timescale * seg_dur))
                
            self.root.after(0, lambda: self.status_label.config(text=f"Finished {algo}"))
            self.current_thread = None # Mark as finished
            
        t = threading.Thread(target=animator, daemon=True); t.start()
        self.current_thread = t

    # Placeholder methods for Realtime Controls (not in UI but useful for extension)
    def pause(self): self.pause_flag.set(); self.status_label.config(text="Paused")
    def resume(self): self.pause_flag.clear(); self.status_label.config(text="Resumed")
    def stop(self): self.stop_flag.set(); self.status_label.config(text="Stopped")

    # -----------------------------
    # Step mode (Replicated)
    # -----------------------------
    def start_step_mode(self):
        if not self.tasks:
            messagebox.showinfo("Step", "Add tasks first"); return
        # Stop flag logic check
        if self.current_thread and self.current_thread.is_alive():
            messagebox.showinfo("Step", "Stop current run first"); return
        
        algo = self.algo_var.get()
        try:
            param = int(self.param_entry.get() or 2)
        except ValueError:
            messagebox.showerror("Input Error", "RR quantum/Param must be a valid integer.")
            return

        try:
            if algo == "Round Robin":
                timeline = SCHEDULERS[algo](self.tasks, param)
            else:
                timeline = SCHEDULERS[algo](self.tasks)
        except Exception as e:
            messagebox.showerror("Scheduler Error", str(e)); return

        if not timeline:
            messagebox.showinfo("Step", "No timeline generated"); return
            
        # Initialize step mode state
        self.step_timeline = timeline; self.step_index = 0; self.step_algo = algo
        
        # Create small control window (Toplevel)
        win = tb.Toplevel(self.root); win.title("Step Mode"); win.geometry("320x140")
        # Ensure Toplevel is modal (blocks main window)
        win.grab_set() 
        win.transient(self.root) 

        tb.Label(win, text=f"Step Mode: {algo}", font=("Segoe UI", 12, "bold")).pack(pady=6)
        btns = tb.Frame(win); btns.pack()
        self.step_next_btn = tb.Button(btns, text="Next", bootstyle="primary", command=lambda: self.step_next(win))
        self.step_next_btn.pack(side="left", padx=6)
        
        self.step_auto_btn = tb.Button(btns, text="Auto Play", bootstyle="info", command=lambda: self.step_auto(win))
        self.step_auto_btn.pack(side="left", padx=6)
        
        tb.Button(btns, text="Close", bootstyle="danger", command=lambda: win.destroy()).pack(side="left", padx=6)
        
        # Initial display
        self.plot_gantt([self.step_timeline[0]]); 
        self.show_metrics(compute_metrics(self.tasks, [self.step_timeline[0]]), algo)
        self.status_label.config(text=f"Step 1/{len(self.step_timeline)}")

    def step_next(self, win=None):
        self.step_index += 1
        if self.step_index >= len(self.step_timeline):
            messagebox.showinfo("Step", "Finished simulation"); self.step_index = len(self.step_timeline)-1
            # Disable next button
            if win: self.step_next_btn.config(state="disabled") 
            return
            
        cur = self.step_timeline[:self.step_index+1]
        self.plot_gantt(cur)
        self.show_metrics(compute_metrics(self.tasks, cur), self.step_algo)
        self.status_label.config(text=f"Step {self.step_index+1}/{len(self.step_timeline)}")

    def step_auto(self, win=None):
        # Disable buttons during auto-play
        self.step_next_btn.config(state="disabled")
        self.step_auto_btn.config(text="Running...", state="disabled")
        
        def auto():
            # Start from the current index (which is 0 after initialization)
            for i in range(self.step_index + 1, len(self.step_timeline)): 
                time.sleep(0.6)
                # Check for stop/close
                if not self.root.winfo_exists(): break 
                
                # Update on main thread
                self.root.after(0, lambda cur=self.step_timeline[:i+1], idx=i: (
                    self.plot_gantt(cur), 
                    self.show_metrics(compute_metrics(self.tasks, cur), self.step_algo),
                    self.status_label.config(text=f"Step {idx+1}/{len(self.step_timeline)}")
                ))
                self.step_index = i # Update index
            
            # Re-enable buttons on finish/stop
            self.root.after(0, lambda: (
                self.step_next_btn.config(state="disabled"), # Finished, so Next is disabled
                self.step_auto_btn.config(text="Finished", state="disabled")
            ))
            
        threading.Thread(target=auto, daemon=True).start()

    # -----------------------------
    # Plotting + metrics UI (Replicated and placed here)
    # -----------------------------
    def plot_gantt(self, timeline: Timeline):
        # Clear both axes
        self.ax_gantt.clear()
        self.ax_comp.clear()

        if not timeline:
            self.ax_gantt.text(0.5, 0.5, "No timeline", ha="center", va="center")
            self.ax_comp.text(0.5, 0.5, "No data", ha="center", va="center")
            self.canvas.draw()
            return

        # Map task IDs to names
        name_map = {t.tid: t.name for t in self.tasks}
        tids = sorted({seg[0] for seg in timeline})
        ymap = {tid: i for i, tid in enumerate(tids)}

        # Generate distinct colors
        colors = {}
        available_colors = list(mcolors.CSS4_COLORS.keys())
        random.seed(42) # Consistent colors for tasks
        random.shuffle(available_colors)
        for i, tid in enumerate(tids):
            # Select from a subset of colors that are generally good for backgrounds
            colors[tid] = available_colors[i % len(available_colors)]

        # Plot Gantt bars
        last_end = 0
        max_time = 0
        for seg in sorted(timeline, key=lambda x: x[1]):
            tid, s, e = seg
            y = ymap[tid]
            width = e - s
            max_time = max(max_time, e)

            # Idle period (only if tasks are present, i.e., len(tids) > 0)
            if s > last_end and len(tids) > 0:
                self.ax_gantt.barh(len(tids)-1, s - last_end, left=last_end, height=0.6, color="lightgrey", alpha=0.3, edgecolor="black")
                self.ax_gantt.text((last_end+s)/2, len(tids)-1, "IDLE", 
                                ha='center', va='center', fontsize=8, color='black', fontweight='bold')
            last_end = max(last_end, e)

            # Task bar
            self.ax_gantt.barh(
                y, width, left=s, height=0.6, color=colors[tid], edgecolor="black", linewidth=0.8
            )
            text_color = 'white' if sum(mcolors.to_rgb(colors[tid])) < 1.5 else 'black'
            self.ax_gantt.text(s + width/2, y, f"{name_map.get(tid)} ({width})",
                            va='center', ha='center', color=text_color, fontsize=8, fontweight='bold')

        # Deadlines
        for t in self.tasks:
            if t.deadline is not None:
                self.ax_gantt.axvline(t.deadline, color='red', linestyle='--', alpha=0.7)
                # Place deadline text at a slightly offset y to avoid bar conflict
                self.ax_gantt.text(t.deadline, -0.5, f"D{t.tid}", color='red', fontsize=8, ha='center', va='bottom')
                max_time = max(max_time, t.deadline)

        # Gantt axes formatting
        self.ax_gantt.set_yticks(list(ymap.values()))
        self.ax_gantt.set_yticklabels([f"T{tid} ({name_map.get(tid)})" for tid in ymap.keys()])
        self.ax_gantt.set_xlabel("Time Units")
        self.ax_gantt.set_title("CPU Scheduling Gantt Chart")
        self.ax_gantt.invert_yaxis()
        self.ax_gantt.grid(axis='x', linestyle='--', alpha=0.5)
        self.ax_gantt.set_xlim(left=0, right=max_time * 1.05 if max_time > 0 else 1) # Ensure x-axis starts at 0

        # Legend
        handles = [mpatches.Patch(color=colors[tid], label=f"T{tid}: {name_map[tid]}") for tid in tids]
        # Added an "Idle" patch to the legend if idle time was plotted
        if last_end > max_time:
             handles.append(mpatches.Patch(color="lightgrey", alpha=0.3, label="IDLE"))

        self.ax_gantt.legend(handles=handles, loc="upper right", bbox_to_anchor=(1.05, 1), fontsize='small', ncol=1)

        # ------------------------------
        # Bottom: waiting time and turnaround time
        metrics = compute_metrics(self.tasks, timeline)
        per_task = metrics.get("per_task", {})
        
        # Only include tasks that have been completed in the current timeline
        completed_tids = [tid for tid in tids if per_task.get(tid) and per_task[tid]["completion"] is not None]

        # Use the original task order for a consistent look
        tasks_ordered = [t.tid for t in self.tasks if t.tid in completed_tids]

        if tasks_ordered:
            wt_vals = [per_task[tid]["waiting"] for tid in tasks_ordered]
            tat_vals = [per_task[tid]["turnaround"] for tid in tasks_ordered]
            x = range(len(tasks_ordered))

            self.ax_comp.bar([i-0.15 for i in x], wt_vals, width=0.3, color='skyblue', label='Waiting Time')
            self.ax_comp.bar([i+0.15 for i in x], tat_vals, width=0.3, color='lightgreen', label='Turnaround Time')
            
            # Add text labels on top of bars
            for i, (wt, tat) in enumerate(zip(wt_vals, tat_vals)):
                self.ax_comp.text(i - 0.15, wt, f'{wt:.1f}', ha='center', va='bottom', fontsize=7)
                self.ax_comp.text(i + 0.15, tat, f'{tat:.1f}', ha='center', va='bottom', fontsize=7)

            self.ax_comp.set_xticks(list(x))
            self.ax_comp.set_xticklabels([f"T{tid}" for tid in tasks_ordered])
            self.ax_comp.set_ylabel("Time Units")
            self.ax_comp.set_title("Per-Task Metrics")
            self.ax_comp.legend(loc='upper left')
            self.ax_comp.grid(axis='y', linestyle='--', alpha=0.5)
            self.ax_comp.set_ylim(bottom=0)
        else:
            self.ax_comp.text(0.5, 0.5, "No completed tasks yet", ha="center", va="center")
        
        self.canvas.draw()


    def show_metrics(self, metrics: Dict, algo_name: str):
        txt=[]
        txt.append(f"Algorithm: {algo_name}")
        txt.append(f"Makespan: {metrics.get('makespan',0)}")
        txt.append(f"CPU Utilization: {metrics.get('cpu_util',0.0):.2f}%")
        # Handle Inf throughput case
        throughput_val = metrics.get('throughput', 0.0)
        if throughput_val == float('inf'):
            txt.append("Throughput: Inf")
        else:
            txt.append(f"Throughput: {throughput_val:.4f}")

        txt.append(f"Avg Waiting Time: {metrics.get('avg_wait',0.0):.2f}")
        txt.append(f"Avg Turnaround Time: {metrics.get('avg_tat',0.0):.2f}")
        txt.append("\nPer-task (C/W/T):")
        
        # Sort by tid for clean display
        per_task_items = sorted(metrics.get("per_task",{}).items(), key=lambda x: x[0]) 

        for tid, info in per_task_items:
            # Use T{tid} and clean up 'None' display
            completion = info.get('completion')
            waiting = info.get('waiting')
            turnaround = info.get('turnaround')
            
            c_str = f"{completion:.1f}" if completion is not None else "N/A"
            w_str = f"{waiting:.1f}" if waiting is not None else "N/A"
            t_str = f"{turnaround:.1f}" if turnaround is not None else "N/A"
            
            txt.append(f" T{tid}: C={c_str}, W={w_str}, T={t_str}")
            
        self.metrics_text.config(state="normal"); 
        self.metrics_text.delete("1.0","end"); 
        self.metrics_text.insert("1.0","\n".join(txt)); 
        self.metrics_text.config(state="disabled")

# End of CPUSchedulerApp class

if __name__ == "__main__":
    app = CPUSchedulerApp()
    app.root.mainloop()


    # import threading
# import time
# import csv
# from typing import List, Tuple, Dict


# import ttkbootstrap as tb
# from ttkbootstrap.constants import *
# from tkinter import messagebox, filedialog


# from matplotlib.figure import Figure
# from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg


# from scheduler_models import Task
# from scheduler_algorithms import SCHEDULERS
# from scheduler_metrics import compute_metrics


# Timeline = List[Tuple[int,int,int]]


# class CPUSchedulerApp:
#     def __init__(self):
#         self.style = tb.Style("superhero")
#         self.root = self.style.master
#         self.root.title("CPU Scheduling Simulator")
#         w,h = 1200,760
#         sw,sh = self.root.winfo_screenwidth(), self.root.winfo_screenheight()
#         self.root.geometry(f"{w}x{h}+{(sw-w)//2}+{(sh-h)//2}")


#         self.tasks: List[Task] = []
#         self.next_tid = 1


#         # for realtime animation
#         self.current_thread = None
#         self.stop_flag = threading.Event()
#         self.pause_flag = threading.Event()


#         self.build_ui()


#     def build_ui(self):
#         header = tb.Frame(self.root, padding=8)
#         header.pack(fill="x")
#         tb.Label(header, text="CPU Scheduling Simulator", font=("Segoe UI", 18, "bold")).pack(side="left")
#         tb.Frame(header).pack(side="left", expand=True)
#         tb.Button(header, text="Export Tasks (CSV)", bootstyle="outline-secondary", command=self.export_tasks).pack(side="right", padx=6)
#         tb.Button(header, text="Clear All", bootstyle="outline-danger", command=self.clear_all).pack(side="right", padx=6)
#         tb.Button(header, text="Import Tasks (CSV)", bootstyle="outline-info", command=self.import_tasks).pack(side="right", padx=6)

#         # Frame for task input
#         frame_input = tb.Labelframe(self.root, text="Add Task", padding=10)
#         frame_input.pack(fill="x", padx=10, pady=6)

#         tb.Label(frame_input, text="Arrival Time:").grid(row=0, column=0, padx=6, pady=4)
#         self.entry_arrival = tb.Entry(frame_input, width=8)
#         self.entry_arrival.grid(row=0, column=1, padx=4)

#         tb.Label(frame_input, text="Burst Time:").grid(row=0, column=2, padx=6)
#         self.entry_burst = tb.Entry(frame_input, width=8)
#         self.entry_burst.grid(row=0, column=3, padx=4)

#         tb.Label(frame_input, text="Priority:").grid(row=0, column=4, padx=6)
#         self.entry_priority = tb.Entry(frame_input, width=8)
#         self.entry_priority.grid(row=0, column=5, padx=4)

#         tb.Button(frame_input, text="Add Task", bootstyle="success", command=self.add_task).grid(row=0, column=6, padx=10)

#         # Scheduler selection
#         frame_algo = tb.Labelframe(self.root, text="Select Algorithm", padding=10)
#         frame_algo.pack(fill="x", padx=10, pady=6)

#         tb.Label(frame_algo, text="Algorithm:").pack(side="left", padx=6)
#         self.combo_algo = tb.Combobox(frame_algo, values=list(SCHEDULERS.keys()), state="readonly", width=20)
#         self.combo_algo.pack(side="left", padx=4)
#         self.combo_algo.current(0)

#         tb.Label(frame_algo, text="Quantum (for RR):").pack(side="left", padx=6)
#         self.entry_quantum = tb.Entry(frame_algo, width=8)
#         self.entry_quantum.pack(side="left", padx=4)
#         self.entry_quantum.insert(0, "2")

#         tb.Button(frame_algo, text="Simulate", bootstyle="primary", command=self.simulate).pack(side="right", padx=6)

#         # Table for displaying tasks
#         frame_table = tb.Frame(self.root)
#         frame_table.pack(fill="both", expand=True, padx=10, pady=6)

#         self.tree = tb.Treeview(frame_table, columns=("id", "arrival", "burst", "priority"), show="headings", height=10)
#         self.tree.heading("id", text="Task ID")
#         self.tree.heading("arrival", text="Arrival")
#         self.tree.heading("burst", text="Burst")
#         self.tree.heading("priority", text="Priority")
#         self.tree.pack(fill="both", expand=True, side="left")

#         scrollbar = tb.Scrollbar(frame_table, orient="vertical", command=self.tree.yview)
#         self.tree.configure(yscroll=scrollbar.set)
#         scrollbar.pack(side="right", fill="y")

#         # Frame for chart
#         self.frame_chart = tb.Labelframe(self.root, text="Gantt Chart", padding=10)
#         self.frame_chart.pack(fill="both", expand=True, padx=10, pady=6)

#         # Metrics
#         self.label_metrics = tb.Label(self.root, text="", font=("Segoe UI", 11))
#         self.label_metrics.pack(pady=6)

#     # ---- Functional Methods ----
#     def add_task(self):
#         try:
#             arrival = int(self.entry_arrival.get())
#             burst = int(self.entry_burst.get())
#             priority = int(self.entry_priority.get() or 0)
#         except ValueError:
#             messagebox.showerror("Invalid Input", "Enter valid numeric values.")
#             return

#         # Correction 1: Added a placeholder name string "P{id}"
#         task = Task(self.next_tid, f"P{self.next_tid}", arrival, burst, priority)
#         self.tasks.append(task)
        
#         # Correction 2: Changed non-existent 'task.pid' to correct 'task.tid'
#         self.tree.insert("", "end", values=(task.tid, task.arrival, task.burst, task.priority))
        
#         self.next_tid += 1

#         self.entry_arrival.delete(0, "end")
#         self.entry_burst.delete(0, "end")
#         self.entry_priority.delete(0, "end")

#     def clear_all(self):
#         self.tasks.clear()
#         self.next_tid = 1
#         for item in self.tree.get_children():
#             self.tree.delete(item)
#         for widget in self.frame_chart.winfo_children():
#             widget.destroy()
#         self.label_metrics.config(text="")

#     def import_tasks(self):
#         file_path = filedialog.askopenfilename(filetypes=[("CSV Files", "*.csv")])
#         if not file_path:
#             return
#         with open(file_path, newline="") as f:
#             reader = csv.DictReader(f)
#             for row in reader:
#                 try:
#                     arrival = int(row["Arrival"])
#                     burst = int(row["Burst"])
#                     priority = int(row.get("Priority", 0))
#                 except:
#                     continue
#                 task = Task(self.next_tid, arrival, burst, priority)
#                 self.tasks.append(task)
#                 self.tree.insert("", "end", values=(task.pid, task.arrival, task.burst, task.priority))
#                 self.next_tid += 1

#     def export_tasks(self):
#         if not self.tasks:
#             messagebox.showinfo("No Tasks", "No tasks to export.")
#             return
#         file_path = filedialog.asksaveasfilename(defaultextension=".csv", filetypes=[("CSV Files", "*.csv")])
#         if not file_path:
#             return
#         with open(file_path, "w", newline="") as f:
#             writer = csv.writer(f)
#             writer.writerow(["PID", "Arrival", "Burst", "Priority"])
#             for t in self.tasks:
#                 writer.writerow([t.pid, t.arrival, t.burst, t.priority])
#         messagebox.showinfo("Exported", f"Tasks exported to {file_path}")

#     def simulate(self):
#         if not self.tasks:
#             messagebox.showwarning("No Tasks", "Add some tasks first!")
#             return

#         algo_name = self.combo_algo.get()
#         if algo_name == "Round Robin":
#             try:
#                 quantum = int(self.entry_quantum.get())
#             except ValueError:
#                 messagebox.showerror("Invalid Quantum", "Enter valid integer quantum.")
#                 return
#             timeline = SCHEDULERS[algo_name](self.tasks, quantum)
#         else:
#             timeline = SCHEDULERS[algo_name](self.tasks)

#         metrics = compute_metrics(self.tasks, timeline)
#         self.display_chart(timeline)
#         self.label_metrics.config(
#             text=f"Avg Waiting Time: {metrics['avg_wait']:.2f} | Avg Turnaround Time: {metrics['avg_turnaround']:.2f}"
#         )

#     def display_chart(self, timeline: Timeline):
#         for widget in self.frame_chart.winfo_children():
#             widget.destroy()

#         fig = Figure(figsize=(10, 2), dpi=100)
#         ax = fig.add_subplot(111)

#         for (pid, start, end) in timeline:
#             ax.barh(1, end - start, left=start, height=0.3, label=f"P{pid}")
#             ax.text(start + (end - start) / 2, 1, f"P{pid}", ha="center", va="center", color="white")

#         ax.set_xlabel("Time")
#         ax.set_yticks([])
#         ax.set_title("Gantt Chart")
#         ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.15), ncol=5)

#         canvas = FigureCanvasTkAgg(fig, master=self.frame_chart)
#         canvas.draw()
#         canvas.get_tk_widget().pack(fill="both", expand=True)


# if __name__ == "__main__":
#     app = CPUSchedulerApp()
#     app.root.mainloop()