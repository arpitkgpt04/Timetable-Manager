import tkinter as tk
from tkinter import ttk, messagebox, filedialog
import sqlite3
import datetime
import webbrowser
import os
import json
import random

DB_FILE = "school_timetable.db"

class TimetableApp:
    def __init__(self, root):
        self.root = root
        self.root.title("School Timetable & Daily Arrangement Manager")
        self.root.geometry("1220x760")
        self.root.configure(bg="#f4f6f9")

        self.init_db()
        self.setup_styles()
        self.build_ui()
        self.refresh_all_data()

    # -------------------- DATABASE SETUP --------------------
    def init_db(self):
        self.conn = sqlite3.connect(DB_FILE)
        self.cur = self.conn.cursor()

        # Master Lists
        self.cur.execute("CREATE TABLE IF NOT EXISTS teachers (id INTEGER PRIMARY KEY, name TEXT UNIQUE)")
        self.cur.execute("CREATE TABLE IF NOT EXISTS classes (id INTEGER PRIMARY KEY, name TEXT UNIQUE)")
        self.cur.execute("CREATE TABLE IF NOT EXISTS subjects (id INTEGER PRIMARY KEY, name TEXT UNIQUE)")

        # Time & Break Settings
        self.cur.execute("""
            CREATE TABLE IF NOT EXISTS periods (
                period_num INTEGER PRIMARY KEY,
                label TEXT,
                start_time TEXT,
                end_time TEXT,
                is_break INTEGER DEFAULT 0
            )
        """)

        # Base Timetable: (day, class_name, period_num) -> (teacher_name, subject_name)
        self.cur.execute("""
            CREATE TABLE IF NOT EXISTS base_timetable (
                day TEXT,
                class_name TEXT,
                period_num INTEGER,
                teacher_name TEXT,
                subject_name TEXT,
                PRIMARY KEY (day, class_name, period_num)
            )
        """)

        # Daily Arrangements Log
        self.cur.execute("""
            CREATE TABLE IF NOT EXISTS arrangements (
                date_str TEXT,
                period_num INTEGER,
                class_name TEXT,
                subject_name TEXT,
                absent_teacher TEXT,
                assigned_teacher TEXT,
                is_manual INTEGER DEFAULT 0,
                PRIMARY KEY (date_str, period_num, class_name)
            )
        """)

        # Seed default periods if empty
        self.cur.execute("SELECT COUNT(*) FROM periods")
        if self.cur.fetchone()[0] == 0:
            default_periods = [
                (1, "Period 1", "08:00", "08:40", 0),
                (2, "Period 2", "08:40", "09:20", 0),
                (3, "Period 3", "09:20", "10:00", 0),
                (4, "Short Break", "10:00", "10:20", 1),
                (5, "Period 4", "10:20", "11:00", 0),
                (6, "Period 5", "11:00", "11:40", 0),
                (7, "Lunch Break", "11:40", "12:10", 1),
                (8, "Period 6", "12:10", "12:50", 0),
                (9, "Period 7", "12:50", "01:30", 0),
            ]
            self.cur.executemany("INSERT INTO periods VALUES (?, ?, ?, ?, ?)", default_periods)

        # Seed sample master data if completely fresh
        self.cur.execute("SELECT COUNT(*) FROM teachers")
        if self.cur.fetchone()[0] == 0:
            for t in ["Mr. Sharma", "Ms. Verma", "Mrs. Gupta", "Mr. Singh", "Ms. Nair", "Mr. Das"]:
                self.cur.execute("INSERT OR IGNORE INTO teachers (name) VALUES (?)", (t,))
            for c in ["IX-A", "IX-B", "X-A", "X-B"]:
                self.cur.execute("INSERT OR IGNORE INTO classes (name) VALUES (?)", (c,))
            for s in ["English", "Mathematics", "Science", "Social Science", "AI / Computer", "Hindi"]:
                self.cur.execute("INSERT OR IGNORE INTO subjects (name) VALUES (?)", (s,))

        self.conn.commit()

    # -------------------- UI STYLING --------------------
    def setup_styles(self):
        style = ttk.Style()
        style.theme_use("clam")
        style.configure("TNotebook", background="#f4f6f9", borderwidth=0)
        style.configure("TNotebook.Tab", font=("Segoe UI", 10, "bold"), padding=[14, 8])
        style.configure("Treeview", font=("Segoe UI", 10), rowheight=28)
        style.configure("Treeview.Heading", font=("Segoe UI", 10, "bold"), background="#1e3a5f", foreground="white")
        style.configure("Action.TButton", font=("Segoe UI", 10, "bold"), padding=6)

    # -------------------- MAIN UI LAYOUT --------------------
    def build_ui(self):
        header = tk.Frame(self.root, bg="#1e3a5f", height=55)
        header.pack(fill="x")
        tk.Label(
            header,
            text="SCHOOL TIMETABLE & SUBSTITUTION MANAGEMENT SYSTEM",
            bg="#1e3a5f",
            fg="white",
            font=("Segoe UI", 14, "bold")
        ).pack(side="left", padx=20, pady=12)

        self.notebook = ttk.Notebook(self.root)
        self.notebook.pack(fill="both", expand=True, padx=10, pady=10)

        self.tab_arrangements = tk.Frame(self.notebook, bg="#f4f6f9")
        self.tab_timetable = tk.Frame(self.notebook, bg="#f4f6f9")
        self.tab_timings = tk.Frame(self.notebook, bg="#f4f6f9")
        self.tab_masters = tk.Frame(self.notebook, bg="#f4f6f9")

        self.notebook.add(self.tab_arrangements, text="  1. Daily Arrangements & Print  ")
        self.notebook.add(self.tab_timetable, text="  2. Base Timetable (Dropdown Grid)  ")
        self.notebook.add(self.tab_timings, text="  3. Time & Break Settings  ")
        self.notebook.add(self.tab_masters, text="  4. Teachers, Classes & Subjects  ")

        self.build_arrangements_tab()
        self.build_timetable_tab()
        self.build_timings_tab()
        self.build_masters_tab()

    # ==================== TAB 1: DAILY ARRANGEMENTS ====================
    def build_arrangements_tab(self):
        top_bar = tk.Frame(self.tab_arrangements, bg="#ffffff", bd=1, relief="solid")
        top_bar.pack(fill="x", padx=10, pady=8)

        tk.Label(top_bar, text="Date (YYYY-MM-DD):", bg="white", font=("Segoe UI", 10, "bold")).pack(side="left", padx=(10, 5), pady=10)
        self.arr_date_var = tk.StringVar(value=datetime.date.today().strftime("%Y-%m-%d"))
        tk.Entry(top_bar, textvariable=self.arr_date_var, width=13, font=("Segoe UI", 10)).pack(side="left", padx=5)

        tk.Label(top_bar, text="Day:", bg="white", font=("Segoe UI", 10, "bold")).pack(side="left", padx=(15, 5))
        self.arr_day_var = tk.StringVar(value=datetime.date.today().strftime("%A"))
        days = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday"]
        if self.arr_day_var.get() not in days:
            self.arr_day_var.set("Monday")
        ttk.Combobox(top_bar, textvariable=self.arr_day_var, values=days, width=12, state="readonly").pack(side="left", padx=5)

        ttk.Button(top_bar, text="Auto-Generate Arrangements", style="Action.TButton", command=self.generate_arrangements).pack(side="left", padx=15)
        ttk.Button(top_bar, text="Print / Export Arrangement Sheet", style="Action.TButton", command=self.print_arrangements).pack(side="right", padx=10)
        ttk.Button(top_bar, text="Load Saved Date", command=self.load_saved_arrangements).pack(side="right", padx=5)

        # Split Panel: Left (Absent & No-Arrangement Checklists) | Right (Arrangement Table + Manual Entry)
        main_pane = tk.Frame(self.tab_arrangements, bg="#f4f6f9")
        main_pane.pack(fill="both", expand=True, padx=10, pady=5)

        left_panel = tk.Frame(main_pane, bg="#f4f6f9", width=330)
        left_panel.pack(side="left", fill="y", padx=(0, 10))
        left_panel.pack_propagate(False)

        # Absent Teachers Listbox
        tk.Label(left_panel, text="Step A: Select Absent Teachers", bg="#d9534f", fg="white", font=("Segoe UI", 10, "bold"), pady=5).pack(fill="x")
        self.absent_listbox = tk.Listbox(left_panel, selectmode="multiple", exportselection=False, font=("Segoe UI", 10), height=11)
        self.absent_listbox.pack(fill="x", pady=(0, 10))

        # No-Arrangement Teachers Listbox (Daily changeable)
        tk.Label(left_panel, text="Step B: 'No-Arrangement' Teachers Today", bg="#f0ad4e", fg="black", font=("Segoe UI", 10, "bold"), pady=5).pack(fill="x")
        tk.Label(left_panel, text="(Hold Ctrl/Click to select duty-exempt staff)", bg="#f4f6f9", font=("Segoe UI", 8, "italic")).pack(fill="x")
        self.no_arr_listbox = tk.Listbox(left_panel, selectmode="multiple", exportselection=False, font=("Segoe UI", 10), height=11)
        self.no_arr_listbox.pack(fill="both", expand=True)

        # Right Panel: Arrangement Output & Manual Override
        right_panel = tk.Frame(main_pane, bg="white", bd=1, relief="solid")
        right_panel.pack(side="right", fill="both", expand=True)

        # Manual Entry / Override Bar
        manual_bar = tk.LabelFrame(right_panel, text="Manual Entry / Override Arrangement", bg="white", font=("Segoe UI", 9, "bold"), padx=8, pady=6)
        manual_bar.pack(fill="x", padx=8, pady=8)

        tk.Label(manual_bar, text="Period:", bg="white").grid(row=0, column=0, padx=3)
        self.man_period_cb = ttk.Combobox(manual_bar, width=14, state="readonly")
        self.man_period_cb.grid(row=0, column=1, padx=3)

        tk.Label(manual_bar, text="Class:", bg="white").grid(row=0, column=2, padx=3)
        self.man_class_cb = ttk.Combobox(manual_bar, width=10, state="readonly")
        self.man_class_cb.grid(row=0, column=3, padx=3)

        tk.Label(manual_bar, text="Absent Teacher:", bg="white").grid(row=0, column=4, padx=3)
        self.man_absent_cb = ttk.Combobox(manual_bar, width=15, state="readonly")
        self.man_absent_cb.grid(row=0, column=5, padx=3)

        tk.Label(manual_bar, text="Assign To:", bg="white").grid(row=1, column=0, padx=3, pady=5)
        self.man_assign_cb = ttk.Combobox(manual_bar, width=15, state="readonly")
        self.man_assign_cb.grid(row=1, column=1, padx=3, pady=5)

        tk.Label(manual_bar, text="Subject:", bg="white").grid(row=1, column=2, padx=3)
        self.man_subj_cb = ttk.Combobox(manual_bar, width=14, state="readonly")
        self.man_subj_cb.grid(row=1, column=3, padx=3)

        ttk.Button(manual_bar, text="Save / Update Entry", command=self.save_manual_arrangement).grid(row=1, column=4, columnspan=2, padx=8, sticky="ew")

        # Arrangements Treeview
        cols = ("Period", "Time", "Class", "Subject", "Absent Teacher", "Assigned Substitute", "Mode")
        self.arr_tree = ttk.Treeview(right_panel, columns=cols, show="headings")
        for col in cols:
            self.arr_tree.heading(col, text=col)
            self.arr_tree.column(col, width=115, anchor="center")
        self.arr_tree.pack(fill="both", expand=True, padx=8, pady=5)
        self.arr_tree.bind("<<TreeviewSelect>>", self.on_arr_row_select)

        ttk.Button(right_panel, text="Delete Selected Arrangement Row", command=self.delete_arrangement_row).pack(pady=6)

    # ==================== TAB 2: BASE TIMETABLE (DROPDOWN ENTRY) ====================
    def build_timetable_tab(self):
        ctrl_frame = tk.Frame(self.tab_timetable, bg="white", bd=1, relief="solid")
        ctrl_frame.pack(fill="x", padx=10, pady=8)

        tk.Label(ctrl_frame, text="Select Day:", bg="white", font=("Segoe UI", 10, "bold")).pack(side="left", padx=(10, 5), pady=10)
        self.tt_day_var = tk.StringVar(value="Monday")
        days = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday"]
        day_cb = ttk.Combobox(ctrl_frame, textvariable=self.tt_day_var, values=days, width=13, state="readonly")
        day_cb.pack(side="left", padx=5)
        day_cb.bind("<<ComboboxSelected>>", lambda e: self.load_base_timetable_grid())

        ttk.Button(ctrl_frame, text="Save Base Timetable", style="Action.TButton", command=self.save_base_timetable_grid).pack(side="left", padx=15)
        ttk.Button(ctrl_frame, text="Print Day Master Timetable", style="Action.TButton", command=self.print_master_timetable).pack(side="right", padx=10)

        tk.Label(
            self.tab_timetable,
            text="Use the dropdown menus inside the table below to assign Teacher & Subject for each Class and Period. Click 'Save Base Timetable' when done.",
            bg="#f4f6f9",
            font=("Segoe UI", 9, "italic")
        ).pack(anchor="w", padx=12)

        # Scrollable Canvas for Dynamic Dropdown Grid
        canvas_container = tk.Frame(self.tab_timetable, bg="white", bd=1, relief="solid")
        canvas_container.pack(fill="both", expand=True, padx=10, pady=6)

        self.tt_canvas = tk.Canvas(canvas_container, bg="white")
        v_scroll = ttk.Scrollbar(canvas_container, orient="vertical", command=self.tt_canvas.yview)
        h_scroll = ttk.Scrollbar(canvas_container, orient="horizontal", command=self.tt_canvas.xview)
        self.tt_grid_frame = tk.Frame(self.tt_canvas, bg="white")

        self.tt_grid_frame.bind("<Configure>", lambda e: self.tt_canvas.configure(scrollregion=self.tt_canvas.bbox("all")))
        self.tt_canvas.create_window((0, 0), window=self.tt_grid_frame, anchor="nw")
        self.tt_canvas.configure(yscrollcommand=v_scroll.set, xscrollcommand=h_scroll.set)

        v_scroll.pack(side="right", fill="y")
        h_scroll.pack(side="bottom", fill="x")
        self.tt_canvas.pack(side="left", fill="both", expand=True)

        self.grid_widgets = {}  # (class_name, period_num) -> (teacher_cb, subject_cb)

    # ==================== TAB 3: TIME & BREAK SETTINGS ====================
    def build_timings_tab(self):
        form = tk.LabelFrame(self.tab_timings, text="Add / Update Period or Break Slot", bg="white", font=("Segoe UI", 10, "bold"), padx=15, pady=12)
        form.pack(fill="x", padx=15, pady=10)

        tk.Label(form, text="Slot Order #:", bg="white").grid(row=0, column=0, padx=5)
        self.p_num_var = tk.StringVar()
        tk.Entry(form, textvariable=self.p_num_var, width=8).grid(row=0, column=1, padx=5)

        tk.Label(form, text="Label (e.g. Period 1 / Lunch):", bg="white").grid(row=0, column=2, padx=5)
        self.p_label_var = tk.StringVar()
        tk.Entry(form, textvariable=self.p_label_var, width=20).grid(row=0, column=3, padx=5)

        tk.Label(form, text="Start Time:", bg="white").grid(row=0, column=4, padx=5)
        self.p_start_var = tk.StringVar(value="08:00")
        tk.Entry(form, textvariable=self.p_start_var, width=10).grid(row=0, column=5, padx=5)

        tk.Label(form, text="End Time:", bg="white").grid(row=0, column=6, padx=5)
        self.p_end_var = tk.StringVar(value="08:40")
        tk.Entry(form, textvariable=self.p_end_var, width=10).grid(row=0, column=7, padx=5)

        self.p_is_break_var = tk.IntVar()
        tk.Checkbutton(form, text="Is Break / Recess?", variable=self.p_is_break_var, bg="white").grid(row=0, column=8, padx=10)

        ttk.Button(form, text="Save Slot", style="Action.TButton", command=self.save_period_slot).grid(row=0, column=9, padx=8)
        ttk.Button(form, text="Delete Selected", command=self.delete_period_slot).grid(row=0, column=10, padx=5)

        cols = ("Order #", "Label", "Start Time", "End Time", "Type")
        self.period_tree = ttk.Treeview(self.tab_timings, columns=cols, show="headings")
        for col in cols:
            self.period_tree.heading(col, text=col)
            self.period_tree.column(col, width=150, anchor="center")
        self.period_tree.pack(fill="both", expand=True, padx=15, pady=10)
        self.period_tree.bind("<<TreeviewSelect>>", self.on_period_select)

    # ==================== TAB 4: MASTER DATA (TEACHERS, CLASSES, SUBJECTS) ====================
    def build_masters_tab(self):
        container = tk.Frame(self.tab_masters, bg="#f4f6f9")
        container.pack(fill="both", expand=True, padx=15, pady=15)

        self.teacher_list = self.create_master_column(container, "Teachers", "teachers", 0)
        self.class_list = self.create_master_column(container, "Classes / Sections", "classes", 1)
        self.subject_list = self.create_master_column(container, "Subjects", "subjects", 2)

    def create_master_column(self, parent, title, table_name, col_idx):
        frame = tk.LabelFrame(parent, text=title, bg="white", font=("Segoe UI", 11, "bold"), padx=10, pady=10)
        frame.grid(row=0, column=col_idx, sticky="nsew", padx=10)
        parent.columnconfigure(col_idx, weight=1)
        parent.rowconfigure(0, weight=1)

        entry_var = tk.StringVar()
        entry = tk.Entry(frame, textvariable=entry_var, font=("Segoe UI", 10))
        entry.pack(fill="x", pady=(0, 5))

        btn_row = tk.Frame(frame, bg="white")
        btn_row.pack(fill="x", pady=(0, 8))

        lb = tk.Listbox(frame, font=("Segoe UI", 10))
        lb.pack(fill="both", expand=True)

        def add_item():
            val = entry_var.get().strip()
            if not val:
                return
            try:
                self.cur.execute(f"INSERT INTO {table_name} (name) VALUES (?)", (val,))
                self.conn.commit()
                entry_var.set("")
                self.refresh_all_data()
            except sqlite3.IntegrityError:
                messagebox.showwarning("Duplicate", f"'{val}' already exists in {title}.")

        def del_item():
            sel = lb.curselection()
            if not sel:
                return
            val = lb.get(sel[0])
            self.cur.execute(f"DELETE FROM {table_name} WHERE name = ?", (val,))
            self.conn.commit()
            self.refresh_all_data()

        ttk.Button(btn_row, text="Add", command=add_item).pack(side="left", expand=True, fill="x", padx=(0, 3))
        ttk.Button(btn_row, text="Remove", command=del_item).pack(side="right", expand=True, fill="x", padx=(3, 0))
        return lb

    # ==================== DATA LOADING & REFRESH ====================
    def get_list(self, table_name):
        self.cur.execute(f"SELECT name FROM {table_name} ORDER BY name")
        return [r[0] for r in self.cur.fetchall()]

    def get_periods(self):
        self.cur.execute("SELECT period_num, label, start_time, end_time, is_break FROM periods ORDER BY period_num")
        return self.cur.fetchall()

    def refresh_all_data(self):
        teachers = self.get_list("teachers")
        classes = self.get_list("classes")
        subjects = self.get_list("subjects")
        periods = self.get_periods()

        # Update Master Listboxes
        for lb, items in [(self.teacher_list, teachers), (self.class_list, classes), (self.subject_list, subjects)]:
            lb.delete(0, tk.END)
            for item in items:
                lb.insert(tk.END, item)

        # Update Arrangement Tab Listboxes & Comboboxes
        self.absent_listbox.delete(0, tk.END)
        self.no_arr_listbox.delete(0, tk.END)
        for t in teachers:
            self.absent_listbox.insert(tk.END, t)
            self.no_arr_listbox.insert(tk.END, t)

        teaching_periods = [f"{p[0]} - {p[1]}" for p in periods if p[4] == 0]
        self.man_period_cb["values"] = teaching_periods
        self.man_class_cb["values"] = classes
        self.man_absent_cb["values"] = teachers
        self.man_assign_cb["values"] = teachers
        self.man_subj_cb["values"] = subjects

        # Update Period Treeview
        for item in self.period_tree.get_children():
            self.period_tree.delete(item)
        for p in periods:
            ptype = "BREAK / RECESS" if p[4] == 1 else "Teaching Period"
            self.period_tree.insert("", tk.END, values=(p[0], p[1], p[2], p[3], ptype))

        # Rebuild Dropdown Grid & Load Saved Arrangements
        self.build_base_timetable_grid()
        self.load_saved_arrangements()

    # ==================== BASE TIMETABLE GRID LOGIC ====================
    def build_base_timetable_grid(self):
        for widget in self.tt_grid_frame.winfo_children():
            widget.destroy()
        self.grid_widgets.clear()

        classes = self.get_list("classes")
        periods = self.get_periods()
        teachers = [""] + self.get_list("teachers")
        subjects = [""] + self.get_list("subjects")

        # Header Row
        tk.Label(self.tt_grid_frame, text="Class \\ Slot", bg="#1e3a5f", fg="white", font=("Segoe UI", 10, "bold"), width=14, pady=8, relief="ridge").grid(row=0, column=0, sticky="nsew")

        for col_idx, p in enumerate(periods, start=1):
            p_num, label, start, end, is_break = p
            bg_color = "#d9534f" if is_break else "#1e3a5f"
            header_txt = f"{label}\n({start}-{end})"
            tk.Label(self.tt_grid_frame, text=header_txt, bg=bg_color, fg="white", font=("Segoe UI", 9, "bold"), width=18, pady=6, relief="ridge").grid(row=0, column=col_idx, sticky="nsew")

        # Class Rows
        for row_idx, cls in enumerate(classes, start=1):
            tk.Label(self.tt_grid_frame, text=cls, bg="#e9ecef", font=("Segoe UI", 10, "bold"), width=14, relief="ridge").grid(row=row_idx, column=0, sticky="nsew")

            for col_idx, p in enumerate(periods, start=1):
                p_num, label, start, end, is_break = p
                if is_break:
                    tk.Label(self.tt_grid_frame, text="BREAK", bg="#f8d7da", fg="#721c24", font=("Segoe UI", 9, "bold"), relief="ridge").grid(row=row_idx, column=col_idx, sticky="nsew")
                else:
                    cell = tk.Frame(self.tt_grid_frame, bg="white", relief="ridge", bd=1, padx=3, pady=3)
                    cell.grid(row=row_idx, column=col_idx, sticky="nsew")

                    t_cb = ttk.Combobox(cell, values=teachers, width=15, state="readonly", font=("Segoe UI", 8))
                    t_cb.pack(fill="x", pady=(0, 2))
                    s_cb = ttk.Combobox(cell, values=subjects, width=15, state="readonly", font=("Segoe UI", 8))
                    s_cb.pack(fill="x")

                    self.grid_widgets[(cls, p_num)] = (t_cb, s_cb)

        self.load_base_timetable_grid()

    def load_base_timetable_grid(self):
        day = self.tt_day_var.get()
        for (t_cb, s_cb) in self.grid_widgets.values():
            t_cb.set("")
            s_cb.set("")

        self.cur.execute("SELECT class_name, period_num, teacher_name, subject_name FROM base_timetable WHERE day = ?", (day,))
        for cls, p_num, teacher, subject in self.cur.fetchall():
            if (cls, p_num) in self.grid_widgets:
                t_cb, s_cb = self.grid_widgets[(cls, p_num)]
                t_cb.set(teacher or "")
                s_cb.set(subject or "")

    def save_base_timetable_grid(self):
        day = self.tt_day_var.get()
        # Check for teacher double-booking in the same period
        period_teacher_map = {}
        conflicts = []

        for (cls, p_num), (t_cb, s_cb) in self.grid_widgets.items():
            teacher = t_cb.get().strip()
            if teacher:
                if (p_num, teacher) in period_teacher_map:
                    other_cls = period_teacher_map[(p_num, teacher)]
                    conflicts.append(f"Period {p_num}: {teacher} is assigned to both {other_cls} and {cls}")
                else:
                    period_teacher_map[(p_num, teacher)] = cls

        if conflicts:
            proceed = messagebox.askyesno(
                "Teacher Clash Detected",
                "Warning: The following clashes were found:\n\n" + "\n".join(conflicts) + "\n\nDo you still want to save?"
            )
            if not proceed:
                return

        self.cur.execute("DELETE FROM base_timetable WHERE day = ?", (day,))
        for (cls, p_num), (t_cb, s_cb) in self.grid_widgets.items():
            teacher = t_cb.get().strip()
            subject = s_cb.get().strip()
            if teacher or subject:
                self.cur.execute(
                    "INSERT INTO base_timetable (day, class_name, period_num, teacher_name, subject_name) VALUES (?, ?, ?, ?, ?)",
                    (day, cls, p_num, teacher, subject)
                )
        self.conn.commit()
        messagebox.showinfo("Saved", f"Base timetable for {day} has been saved successfully!")

    # ==================== TIME & BREAK SLOTS LOGIC ====================
    def save_period_slot(self):
        try:
            p_num = int(self.p_num_var.get().strip())
        except ValueError:
            messagebox.showerror("Invalid Input", "Slot Order # must be a number (e.g., 1, 2, 3).")
            return

        label = self.p_label_var.get().strip()
        start = self.p_start_var.get().strip()
        end = self.p_end_var.get().strip()
        is_break = self.p_is_break_var.get()

        if not label:
            messagebox.showerror("Invalid Input", "Please enter a slot label.")
            return

        self.cur.execute(
            "INSERT OR REPLACE INTO periods (period_num, label, start_time, end_time, is_break) VALUES (?, ?, ?, ?, ?)",
            (p_num, label, start, end, is_break)
        )
        self.conn.commit()
        self.refresh_all_data()

    def delete_period_slot(self):
        sel = self.period_tree.selection()
        if not sel:
            return
        p_num = self.period_tree.item(sel[0])["values"][0]
        self.cur.execute("DELETE FROM periods WHERE period_num = ?", (p_num,))
        self.conn.commit()
        self.refresh_all_data()

    def on_period_select(self, event):
        sel = self.period_tree.selection()
        if not sel:
            return
        vals = self.period_tree.item(sel[0])["values"]
        self.p_num_var.set(vals[0])
        self.p_label_var.set(vals[1])
        self.p_start_var.set(vals[2])
        self.p_end_var.set(vals[3])
        self.p_is_break_var.set(1 if "BREAK" in str(vals[4]) else 0)

    # ==================== DAILY ARRANGEMENT ENGINE ====================
    def generate_arrangements(self):
        date_str = self.arr_date_var.get().strip()
        day = self.arr_day_var.get().strip()

        absent_indices = self.absent_listbox.curselection()
        absent_teachers = {self.absent_listbox.get(i) for i in absent_indices}

        no_arr_indices = self.no_arr_listbox.curselection()
        no_arr_teachers = {self.no_arr_listbox.get(i) for i in no_arr_indices}

        if not absent_teachers:
            messagebox.showinfo("No Absentees", "Please select at least one absent teacher from Step A.")
            return

        # Keep existing manual overrides for this date
        self.cur.execute("DELETE FROM arrangements WHERE date_str = ? AND is_manual = 0", (date_str,))
        self.cur.execute("SELECT period_num, class_name, assigned_teacher FROM arrangements WHERE date_str = ? AND is_manual = 1", (date_str,))
        manual_entries = {(r[0], r[1]): r[2] for r in self.cur.fetchall()}

        # Fetch all base timetable entries for the day
        self.cur.execute("SELECT class_name, period_num, teacher_name, subject_name FROM base_timetable WHERE day = ?", (day,))
        day_schedule = self.cur.fetchall()

        all_teachers = set(self.get_list("teachers"))
        periods = {p[0]: p for p in self.get_periods() if p[4] == 0}

        # Track busy teachers per period and daily workload count
        busy_in_period = {p_num: set() for p_num in periods}
        daily_load = {t: 0 for t in all_teachers}

        for cls, p_num, teacher, subj in day_schedule:
            if p_num in busy_in_period and teacher:
                busy_in_period[p_num].add(teacher)
                if teacher in daily_load:
                    daily_load[teacher] += 1

        # Add manual override teachers to busy set
        for (p_num, cls), assigned_t in manual_entries.items():
            if p_num in busy_in_period and assigned_t:
                busy_in_period[p_num].add(assigned_t)
                if assigned_t in daily_load:
                    daily_load[assigned_t] += 1

        # Find classes needing arrangement
        needed = [
            (p_num, cls, teacher, subj)
            for (cls, p_num, teacher, subj) in day_schedule
            if teacher in absent_teachers and p_num in periods and (p_num, cls) not in manual_entries
        ]
        needed.sort(key=lambda x: x[0])

        for p_num, cls, absent_t, subj in needed:
            # Eligible teachers: present, not in no-arrangement list, not busy in this period
            candidates = [
                t for t in all_teachers
                if t not in absent_teachers
                and t not in no_arr_teachers
                and t not in busy_in_period[p_num]
            ]

            if candidates:
                # Pick teacher with lowest total periods today (fair distribution)
                candidates.sort(key=lambda t: (daily_load[t], random.random()))
                chosen = candidates[0]
                busy_in_period[p_num].add(chosen)
                daily_load[chosen] += 1
            else:
                chosen = "UNASSIGNED (No Free Teacher)"

            self.cur.execute(
                """INSERT OR REPLACE INTO arrangements
                   (date_str, period_num, class_name, subject_name, absent_teacher, assigned_teacher, is_manual)
                   VALUES (?, ?, ?, ?, ?, ?, 0)""",
                (date_str, p_num, cls, subj, absent_t, chosen)
            )

        self.conn.commit()
        self.load_saved_arrangements()
        messagebox.showinfo("Done", f"Generated {len(needed)} arrangements for {date_str} ({day}).")

    def save_manual_arrangement(self):
        date_str = self.arr_date_var.get().strip()
        p_str = self.man_period_cb.get()
        cls = self.man_class_cb.get()
        absent_t = self.man_absent_cb.get()
        assigned_t = self.man_assign_cb.get()
        subj = self.man_subj_cb.get()

        if not (date_str and p_str and cls and assigned_t):
            messagebox.showwarning("Missing Fields", "Please select Period, Class, and Assigned Teacher.")
            return

        p_num = int(p_str.split(" - ")[0])
        self.cur.execute(
            """INSERT OR REPLACE INTO arrangements
               (date_str, period_num, class_name, subject_name, absent_teacher, assigned_teacher, is_manual)
               VALUES (?, ?, ?, ?, ?, ?, 1)""",
            (date_str, p_num, cls, subj, absent_t, assigned_t)
        )
        self.conn.commit()
        self.load_saved_arrangements()

    def load_saved_arrangements(self):
        date_str = self.arr_date_var.get().strip()
        for item in self.arr_tree.get_children():
            self.arr_tree.delete(item)

        periods = {p[0]: p for p in self.get_periods()}
        self.cur.execute(
            """SELECT period_num, class_name, subject_name, absent_teacher, assigned_teacher, is_manual
               FROM arrangements WHERE date_str = ? ORDER BY period_num, class_name""",
            (date_str,)
        )
        for p_num, cls, subj, absent_t, assigned_t, is_manual in self.cur.fetchall():
            p_info = periods.get(p_num, (p_num, f"Period {p_num}", "", "", 0))
            time_str = f"{p_info[2]} - {p_info[3]}"
            mode_str = "Manual" if is_manual else "Auto"
            self.arr_tree.insert("", tk.END, values=(p_info[1], time_str, cls, subj, absent_t, assigned_t, mode_str))

    def on_arr_row_select(self, event):
        sel = self.arr_tree.selection()
        if not sel:
            return
        vals = self.arr_tree.item(sel[0])["values"]
        # Pre-fill manual override bar for easy editing
        for item in self.man_period_cb["values"]:
            if item.endswith(str(vals[0])):
                self.man_period_cb.set(item)
                break
        self.man_class_cb.set(vals[2])
        self.man_subj_cb.set(vals[3])
        self.man_absent_cb.set(vals[4])
        if vals[5] in self.man_assign_cb["values"]:
            self.man_assign_cb.set(vals[5])

    def delete_arrangement_row(self):
        sel = self.arr_tree.selection()
        if not sel:
            return
        vals = self.arr_tree.item(sel[0])["values"]
        date_str = self.arr_date_var.get().strip()
        p_label = vals[0]
        cls = vals[2]

        self.cur.execute("SELECT period_num FROM periods WHERE label = ?", (p_label,))
        row = self.cur.fetchone()
        if row:
            self.cur.execute("DELETE FROM arrangements WHERE date_str = ? AND period_num = ? AND class_name = ?", (date_str, row[0], cls))
            self.conn.commit()
            self.load_saved_arrangements()

    # ==================== PRINTING / HTML EXPORT ====================
    def print_arrangements(self):
        date_str = self.arr_date_var.get().strip()
        day = self.arr_day_var.get().strip()
        rows = [self.arr_tree.item(i)["values"] for i in self.arr_tree.get_children()]

        if not rows:
            messagebox.showinfo("Nothing to Print", "No arrangements found for this date.")
            return

        html_rows = ""
        for r in rows:
            html_rows += f"<tr><td>{r[0]}</td><td>{r[1]}</td><td><b>{r[2]}</b></td><td>{r[3]}</td><td>{r[4]}</td><td><b>{r[5]}</b></td></tr>"

        html = f"""
        <html>
        <head>
            <title>Daily Arrangement Sheet - {date_str}</title>
            <style>
                body {{ font-family: Arial, sans-serif; margin: 30px; }}
                h2 {{ text-align: center; margin-bottom: 5px; }}
                p {{ text-align: center; margin-top: 0; color: #444; }}
                table {{ width: 100%; border-collapse: collapse; margin-top: 20px; }}
                th, td {{ border: 1px solid #000; padding: 8px 10px; text-align: center; font-size: 13px; }}
                th {{ background-color: #eaeaea; }}
                .sig {{ margin-top: 50px; display: flex; justify-content: space-between; font-weight: bold; }}
            </style>
        </head>
        <body onload="window.print()">
            <h2>DAILY TEACHER ARRANGEMENT / SUBSTITUTION SHEET</h2>
            <p>Date: <b>{date_str}</b>  |  Day: <b>{day}</b></p>
            <table>
                <tr>
                    <th>Period</th>
                    <th>Timing</th>
                    <th>Class</th>
                    <th>Subject</th>
                    <th>Absent Teacher</th>
                    <th>Substitute Teacher</th>
                </tr>
                {html_rows}
            </table>
            <div class="sig">
                <span>Timetable In-Charge Signature</span>
                <span>Principal Signature</span>
            </div>
        </body>
        </html>
        """
        out_path = os.path.abspath("print_arrangements.html")
        with open(out_path, "w", encoding="utf-8") as f:
            f.write(html)
        webbrowser.open(f"file://{out_path}")

    def print_master_timetable(self):
        day = self.tt_day_var.get()
        classes = self.get_list("classes")
        periods = self.get_periods()

        self.cur.execute("SELECT class_name, period_num, teacher_name, subject_name FROM base_timetable WHERE day = ?", (day,))
        tt_map = {(r[0], r[1]): (r[2], r[3]) for r in self.cur.fetchall()}

        header_cells = "<th>Class</th>" + "".join(
            f"<th>{p[1]}<br><small>{p[2]}-{p[3]}</small></th>" for p in periods
        )

        body_rows = ""
        for cls in classes:
            row_html = f"<td><b>{cls}</b></td>"
            for p in periods:
                if p[4] == 1:
                    row_html += "<td style='background:#f2f2f2;'>BREAK</td>"
                else:
                    t, s = tt_map.get((cls, p[0]), ("", ""))
                    cell_txt = f"<b>{s}</b><br><small>{t}</small>" if (t or s) else "-"
                    row_html += f"<td>{cell_txt}</td>"
            body_rows += f"<tr>{row_html}</tr>"

        html = f"""
        <html>
        <head>
            <title>Master Timetable - {day}</title>
            <style>
                body {{ font-family: Arial, sans-serif; margin: 20px; }}
                h2 {{ text-align: center; }}
                table {{ width: 100%; border-collapse: collapse; }}
                th, td {{ border: 1px solid #000; padding: 6px; text-align: center; font-size: 12px; }}
                th {{ background-color: #eaeaea; }}
            </style>
        </head>
        <body onload="window.print()">
            <h2>MASTER CLASS TIMETABLE — {day.upper()}</h2>
            <table>
                <tr>{header_cells}</tr>
                {body_rows}
            </table>
        </body>
        </html>
        """
        out_path = os.path.abspath("print_master_timetable.html")
        with open(out_path, "w", encoding="utf-8") as f:
            f.write(html)
        webbrowser.open(f"file://{out_path}")


if __name__ == "__main__":
    root = tk.Tk()
    app = TimetableApp(root)
    root.mainloop()
