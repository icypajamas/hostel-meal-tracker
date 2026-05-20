import tkinter as tk
from tkinter import ttk, messagebox
import oracledb

# CREDENTIALS
DB_USER = "hostel_db"
DB_PASS = "hostel_123"
DB_DSN  = "localhost:1521/orclpdb"   
# 

def get_conn():
    try:
        return oracledb.connect(user=DB_USER, password=DB_PASS, dsn=DB_DSN)
    except Exception as e:
        messagebox.showerror("Connection Failed", str(e))
        return None


# BASE FRAME

class CRUDFrame(ttk.Frame):
    """Subclass this. Define cols, pk_col, select_q, insert_q, update_q, delete_q."""
    cols      = []
    pk_col    = ""
    select_q  = ""
    insert_q  = ""
    update_q  = ""
    delete_q  = ""

    def __init__(self, parent):
        super().__init__(parent, padding=10)
        self._build()
        self.refresh()

    def _build(self):
        # Treeview 
        tv_frame = ttk.Frame(self)
        tv_frame.pack(fill=tk.BOTH, expand=True)

        self.tv = ttk.Treeview(
            tv_frame, columns=self.cols, show="headings", height=13,
            selectmode="browse"
        )
        for c in self.cols:
            self.tv.heading(c, text=c, anchor=tk.W)
            self.tv.column(c, width=130, anchor=tk.W)

        vsb = ttk.Scrollbar(tv_frame, orient="vertical", command=self.tv.yview)
        hsb = ttk.Scrollbar(self, orient="horizontal", command=self.tv.xview)
        self.tv.configure(yscrollcommand=vsb.set, xscrollcommand=hsb.set)

        self.tv.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        vsb.pack(side=tk.RIGHT, fill=tk.Y)
        hsb.pack(fill=tk.X)

        self.tv.bind("<<TreeviewSelect>>", self._on_select)

        # Form 
        form = ttk.LabelFrame(self, text="  Record  ")
        form.pack(fill=tk.X, pady=(8, 0))

        self.ents = {}
        for i, c in enumerate(self.cols):
            row, pair = divmod(i, 3)
            ttk.Label(form, text=c + ":").grid(
                row=row, column=pair * 2, sticky=tk.W, padx=(10, 4), pady=4
            )
            e = ttk.Entry(form, width=24)
            e.grid(row=row, column=pair * 2 + 1, padx=(0, 14), pady=4)
            self.ents[c] = e

        # Buttons 
        bf = ttk.Frame(self)
        bf.pack(fill=tk.X, pady=(10, 0))
        actions = [
            ("Refresh", self.refresh,  "green"),
            ("Add",     self._add,     "blue"),
            ("Update",  self._update,  "orange"),
            ("Delete",  self._delete,  "red"),
            ("Clear",   self._clear,   "gray"),
        ]
        for label, cmd, _ in actions:
            ttk.Button(bf, text=label, command=cmd, width=10).pack(
                side=tk.LEFT, padx=5
            )

    # 

    def refresh(self):
        self.tv.delete(*self.tv.get_children())
        conn = get_conn()
        if not conn:
            return
        try:
            cur = conn.cursor()
            cur.execute(self.select_q)
            for row in cur.fetchall():
                self.tv.insert(
                    "", tk.END,
                    values=[str(v) if v is not None else "" for v in row]
                )
        except Exception as e:
            messagebox.showerror("Query Error", str(e))
        finally:
            conn.close()

    def _on_select(self, _event):
        sel = self.tv.selection()
        if not sel:
            return
        vals = self.tv.item(sel[0])["values"]
        for col, val in zip(self.cols, vals):
            self.ents[col].delete(0, tk.END)
            self.ents[col].insert(0, val)

    def _vals(self):
        return [self.ents[c].get().strip() or None for c in self.cols]

    def _clear(self):
        for e in self.ents.values():
            e.delete(0, tk.END)

    def _exec(self, sql, params, msg):
        conn = get_conn()
        if not conn:
            return
        try:
            cur = conn.cursor()
            cur.execute(sql, params)
            conn.commit()
            messagebox.showinfo("Success", msg)
            self.refresh()
            self._clear()
        except Exception as e:
            messagebox.showerror("Error", str(e))
        finally:
            conn.close()

    def _add(self):
        self._exec(self.insert_q, self._vals(), "Record added.")

    def _update(self):
        if not self.tv.selection():
            messagebox.showwarning("Select row", "Click a row first.")
            return
        v = self._vals()
        pk_i = self.cols.index(self.pk_col)
        pk   = v.pop(pk_i)
        v.append(pk)          # PK goes to end -> WHERE :last
        self._exec(self.update_q, v, "Record updated.")

    def _delete(self):
        if not self.tv.selection():
            messagebox.showwarning("Select row", "Click a row first.")
            return
        pk_i = self.cols.index(self.pk_col)
        pk   = self.tv.item(self.tv.selection()[0])["values"][pk_i]
        if messagebox.askyesno("Confirm Delete", f"Delete record where {self.pk_col} = {pk}?"):
            self._exec(self.delete_q, [pk], "Record deleted.")


# TABS

class PersonTab(CRUDFrame):
    cols     = ["PERSON_ID", "FULL_NAME", "EMAIL", "PHONE", "CITY"]
    pk_col   = "PERSON_ID"
    select_q = "SELECT PERSON_ID, FULL_NAME, EMAIL, PHONE, CITY FROM Person ORDER BY PERSON_ID"
    insert_q = "INSERT INTO Person(PERSON_ID,FULL_NAME,EMAIL,PHONE,CITY) VALUES(:1,:2,:3,:4,:5)"
    update_q = "UPDATE Person SET FULL_NAME=:1, EMAIL=:2, PHONE=:3, CITY=:4 WHERE PERSON_ID=:5"
    delete_q = "DELETE FROM Person WHERE PERSON_ID=:1"


class StudentTab(CRUDFrame):
    cols     = ["PERSON_ID", "ROLL_NO", "DEPARTMENT", "SEMESTER"]
    pk_col   = "PERSON_ID"
    select_q = """
        SELECT s.PERSON_ID, s.ROLL_NO, s.DEPARTMENT, s.SEMESTER
        FROM Student s
        JOIN Person p ON s.PERSON_ID = p.PERSON_ID
        ORDER BY s.PERSON_ID
    """
    insert_q = "INSERT INTO Student(PERSON_ID,ROLL_NO,DEPARTMENT,SEMESTER) VALUES(:1,:2,:3,:4)"
    update_q = "UPDATE Student SET ROLL_NO=:1, DEPARTMENT=:2, SEMESTER=:3 WHERE PERSON_ID=:4"
    delete_q = "DELETE FROM Student WHERE PERSON_ID=:1"


class EmployeeTab(CRUDFrame):
    cols     = ["PERSON_ID", "EMP_CODE", "SALARY", "HIRE_DATE"]
    pk_col   = "PERSON_ID"
    select_q = """
        SELECT e.PERSON_ID, e.EMP_CODE, e.SALARY, TO_CHAR(e.HIRE_DATE,'YYYY-MM-DD')
        FROM Employee e
        JOIN Person p ON e.PERSON_ID = p.PERSON_ID
        ORDER BY e.PERSON_ID
    """
    insert_q = "INSERT INTO Employee(PERSON_ID,EMP_CODE,SALARY,HIRE_DATE) VALUES(:1,:2,:3,TO_DATE(:4,'YYYY-MM-DD'))"
    update_q = "UPDATE Employee SET EMP_CODE=:1, SALARY=:2, HIRE_DATE=TO_DATE(:3,'YYYY-MM-DD') WHERE PERSON_ID=:4"
    delete_q = "DELETE FROM Employee WHERE PERSON_ID=:1"


class MealTab(CRUDFrame):
    cols     = ["MEAL_ID", "MEAL_TYPE", "MEAL_DATE", "SERVED_BY"]
    pk_col   = "MEAL_ID"
    select_q = "SELECT MEAL_ID, MEAL_TYPE, TO_CHAR(MEAL_DATE,'YYYY-MM-DD'), SERVED_BY FROM Meal ORDER BY MEAL_ID"
    insert_q = "INSERT INTO Meal(MEAL_ID,MEAL_TYPE,MEAL_DATE,SERVED_BY) VALUES(:1,:2,TO_DATE(:3,'YYYY-MM-DD'),:4)"
    update_q = "UPDATE Meal SET MEAL_TYPE=:1, MEAL_DATE=TO_DATE(:2,'YYYY-MM-DD'), SERVED_BY=:3 WHERE MEAL_ID=:4"
    delete_q = "DELETE FROM Meal WHERE MEAL_ID=:1"


class AttendanceTab(CRUDFrame):
    """CHECK_IN_TIME uses DB DEFAULT on insert — leave it blank when adding."""
    cols     = ["ATTENDANCE_ID", "STUDENT_ID", "MEAL_ID", "CHECK_IN_TIME"]
    pk_col   = "ATTENDANCE_ID"
    select_q = """
        SELECT a.ATTENDANCE_ID, a.STUDENT_ID, a.MEAL_ID,
               TO_CHAR(a.CHECK_IN_TIME,'YYYY-MM-DD HH24:MI')
        FROM MealAttendance a
        ORDER BY a.ATTENDANCE_ID
    """
    # INSERT only takes first 3 cols — CHECK_IN_TIME defaults to CURRENT_TIMESTAMP
    insert_q = "INSERT INTO MealAttendance(ATTENDANCE_ID,STUDENT_ID,MEAL_ID) VALUES(:1,:2,:3)"
    update_q = "UPDATE MealAttendance SET STUDENT_ID=:1, MEAL_ID=:2 WHERE ATTENDANCE_ID=:3"
    delete_q = "DELETE FROM MealAttendance WHERE ATTENDANCE_ID=:1"

    def _add(self):
        # Use only first 3 values; ignore CHECK_IN_TIME entry
        v = self._vals()[:3]
        self._exec(self.insert_q, v, "Attendance recorded.")


class ComplaintTab(CRUDFrame):
    """
    PERSON_ID column = either STUDENT_ID or EMPLOYEE_ID depending on COMPLAINANT_TYPE.
    Enter 'Student' or 'Employee' in COMPLAINANT_TYPE when adding.
    """
    cols     = ["COMPLAINT_ID", "PERSON_ID", "COMPLAINANT_TYPE", "DESCRIPTION", "SEVERITY"]
    pk_col   = "COMPLAINT_ID"
    select_q = """
        SELECT COMPLAINT_ID,
               NVL(TO_CHAR(STUDENT_ID), TO_CHAR(EMPLOYEE_ID)),
               COMPLAINANT_TYPE,
               DESCRIPTION,
               SEVERITY
        FROM Complaint
        ORDER BY COMPLAINT_ID
    """
    update_q = "UPDATE Complaint SET DESCRIPTION=:1, SEVERITY=:2 WHERE COMPLAINT_ID=:3"
    delete_q = "DELETE FROM Complaint WHERE COMPLAINT_ID=:1"

    def _add(self):
        v = self._vals()
        complaint_id, person_id, ctype, desc, severity = v
        if ctype == "Student":
            sql = """INSERT INTO Complaint(COMPLAINT_ID,COMPLAINANT_TYPE,STUDENT_ID,DESCRIPTION,COMPLAINT_DATE,SEVERITY)
                     VALUES(:1,:2,:3,:4,SYSDATE,:5)"""
        elif ctype == "Employee":
            sql = """INSERT INTO Complaint(COMPLAINT_ID,COMPLAINANT_TYPE,EMPLOYEE_ID,DESCRIPTION,COMPLAINT_DATE,SEVERITY)
                     VALUES(:1,:2,:3,:4,SYSDATE,:5)"""
        else:
            messagebox.showerror("Input Error", "COMPLAINANT_TYPE must be 'Student' or 'Employee'")
            return
        self._exec(sql, [complaint_id, ctype, person_id, desc, severity], "Complaint filed.")

    def _update(self):
        if not self.tv.selection():
            messagebox.showwarning("Select row", "Click a row first.")
            return
        v = self._vals()
        # Only DESCRIPTION and SEVERITY are updated
        self._exec(self.update_q, [v[3], v[4], v[0]], "Complaint updated.")


# MAIN WINDOW 

class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Hostel Meal Tracker — Oracle CRUD")
        self.geometry("1020x660")
        self.resizable(True, True)

        header = ttk.Label(
            self,
            text="Hostel Meal Tracker",
            font=("TkDefaultFont", 15, "bold")
        )
        header.pack(pady=(12, 0))

        sub = ttk.Label(
            self,
            text=f"Connected to  {DB_DSN}  as  {DB_USER}",
            foreground="#555555"
        )
        sub.pack(pady=(2, 6))

        nb = ttk.Notebook(self)
        nb.pack(fill=tk.BOTH, expand=True, padx=12, pady=(0, 12))

        nb.add(PersonTab(nb),     text="  Persons  ")
        nb.add(StudentTab(nb),    text="  Students  ")
        nb.add(EmployeeTab(nb),   text="  Employees  ")
        nb.add(MealTab(nb),       text="  Meals  ")
        nb.add(AttendanceTab(nb), text="  Attendance  ")
        nb.add(ComplaintTab(nb),  text="  Complaints  ")


if __name__ == "__main__":
    App().mainloop()
