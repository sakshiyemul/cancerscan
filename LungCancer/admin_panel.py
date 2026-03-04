import tkinter as tk
from tkinter import ttk, messagebox
import database

# ── Design System ─────────────────────────────────────────────────────────────
_BG_DARK       = "#070B1A"
_BG_MID        = "#0F172A"
_CARD_BG       = "#111827"
_CARD_BORDER   = "#1E293B"
_FIELD_BG      = "#1E293B"
_FIELD_BORDER  = "#334155"
_CYAN          = "#06B6D4"
_CYAN_GLOW     = "#22D3EE"
_RED           = "#EF4444"
_GREEN         = "#10B981"
_MUTED_BG      = "#374151"
_WHITE         = "#FFFFFF"
_OFF_WHITE     = "#E2E8F0"
_MUTED         = "#94A3B8"
_FONT          = "Segoe UI"

class AdminPanel:
    def __init__(self, root):
        self.root = root
        self.root.title("CancerScan – Admin Panel")
        self.root.geometry("1300x700")
        self.root.configure(bg=_BG_DARK)
        
        # ── Style ─────────────────────────────────────────────────────────────
        style = ttk.Style()
        style.theme_use("clam")
        
        # Treeview styling
        style.configure("Dark.Treeview",
                        background=_CARD_BG,
                        foreground=_OFF_WHITE,
                        fieldbackground=_CARD_BG,
                        bordercolor=_CARD_BORDER,
                        rowheight=30,
                        font=(_FONT, 10))
        style.configure("Dark.Treeview.Heading",
                        background=_BG_MID,
                        foreground=_CYAN,
                        bordercolor=_CARD_BORDER,
                        font=(_FONT, 10, "bold"),
                        relief="flat")
        style.map("Dark.Treeview.Heading",
                  background=[("active", _FIELD_BG)])
        style.map("Dark.Treeview",
                  background=[("selected", _CYAN)],
                  foreground=[("selected", _BG_DARK)])
        
        # Scrollbar
        style.configure("Dark.Vertical.TScrollbar",
                        background=_FIELD_BG, troughcolor=_CARD_BG,
                        bordercolor=_CARD_BORDER, arrowcolor=_MUTED)
        style.configure("Dark.Horizontal.TScrollbar",
                        background=_FIELD_BG, troughcolor=_CARD_BG,
                        bordercolor=_CARD_BORDER, arrowcolor=_MUTED)
        
        # ── Header ────────────────────────────────────────────────────────────
        header_frame = tk.Frame(self.root, bg=_BG_MID, height=60)
        header_frame.pack(fill=tk.X)
        header_frame.pack_propagate(False)
        
        header_inner = tk.Frame(header_frame, bg=_BG_MID, padx=24)
        header_inner.pack(fill=tk.BOTH, expand=True)
        
        tk.Label(header_inner, text="🧬", font=(_FONT, 20),
                 bg=_BG_MID, fg=_CYAN).pack(side=tk.LEFT, pady=10, padx=(0, 8))
        brand = tk.Frame(header_inner, bg=_BG_MID)
        brand.pack(side=tk.LEFT, pady=10)
        tk.Label(brand, text="CancerScan Admin", font=(_FONT, 18, "bold"),
                 bg=_BG_MID, fg=_WHITE).pack(anchor="w")
        tk.Label(brand, text="Patient Records Management", font=(_FONT, 8),
                 bg=_BG_MID, fg=_MUTED).pack(anchor="w")
        
        # Cyan accent line
        tk.Frame(self.root, bg=_CYAN, height=2).pack(fill=tk.X)
        
        # ── Toolbar ───────────────────────────────────────────────────────────
        toolbar_frame = tk.Frame(self.root, bg=_BG_DARK, padx=20, pady=10)
        toolbar_frame.pack(fill=tk.X)
        
        def _tool_btn(parent, text, command, bg_color, side=tk.LEFT):
            btn = tk.Button(parent, text=text, command=command,
                           bg=bg_color, fg=_WHITE, font=(_FONT, 10, "bold"),
                           relief="flat", padx=14, pady=4, bd=0, cursor="hand2",
                           activebackground=_CYAN_GLOW, activeforeground=_BG_DARK)
            btn.pack(side=side, padx=4)
            btn.bind("<Enter>", lambda e: btn.config(bg=_CYAN_GLOW, fg=_BG_DARK))
            btn.bind("<Leave>", lambda e: btn.config(bg=bg_color, fg=_WHITE))
            return btn
        
        _tool_btn(toolbar_frame, "🔄 Refresh", self.load_data, _CYAN)
        _tool_btn(toolbar_frame, "🗑️ Delete Selected", self.delete_record, _RED)
        _tool_btn(toolbar_frame, "🚪 Logout", self.logout, _MUTED_BG)
        
        # Search Bar
        search_frame = tk.Frame(toolbar_frame, bg=_BG_DARK)
        search_frame.pack(side=tk.RIGHT)
        
        tk.Label(search_frame, text="🔍", font=(_FONT, 12),
                 bg=_BG_DARK, fg=_MUTED).pack(side=tk.LEFT, padx=(0, 4))
        
        self.search_entry = tk.Entry(search_frame, width=28, bg=_FIELD_BG,
                                     fg=_WHITE, insertbackground=_WHITE,
                                     font=(_FONT, 10), relief="flat", bd=6,
                                     highlightbackground=_FIELD_BORDER,
                                     highlightthickness=1, highlightcolor=_CYAN)
        self.search_entry.pack(side=tk.LEFT, padx=4)
        self.search_entry.bind("<Return>", lambda e: self.search_data())
        
        _tool_btn(search_frame, "Search", self.search_data, _GREEN, side=tk.LEFT)
        
        # ── Treeview Frame ────────────────────────────────────────────────────
        tree_border = tk.Frame(self.root, bg=_CARD_BORDER, padx=1, pady=1)
        tree_border.pack(fill=tk.BOTH, expand=True, padx=20, pady=(0, 20))
        
        tree_frame = tk.Frame(tree_border, bg=_CARD_BG)
        tree_frame.pack(fill=tk.BOTH, expand=True)
        
        # Scrollbars
        scroll_y = ttk.Scrollbar(tree_frame, style="Dark.Vertical.TScrollbar")
        scroll_y.pack(side=tk.RIGHT, fill=tk.Y)
        
        scroll_x = ttk.Scrollbar(tree_frame, orient=tk.HORIZONTAL,
                                 style="Dark.Horizontal.TScrollbar")
        scroll_x.pack(side=tk.BOTTOM, fill=tk.X)
        
        # Treeview
        columns = ("ID", "Patient ID", "Name", "Age", "Gender", "Smoking", "Diagnosis Date", "Hospital", "Pathologist", "Prediction", "Subtype", "Survival", "Created At")
        self.tree = ttk.Treeview(tree_frame, columns=columns, show="headings",
                                 yscrollcommand=scroll_y.set,
                                 xscrollcommand=scroll_x.set,
                                 style="Dark.Treeview")
        
        scroll_y.config(command=self.tree.yview)
        scroll_x.config(command=self.tree.xview)
        
        # Headings and Column Config
        col_width = {
            "ID": 40, "Patient ID": 80, "Name": 120, "Age": 50, "Gender": 60, 
            "Smoking": 60, "Diagnosis Date": 100, "Hospital": 120, "Pathologist": 100,
            "Prediction": 120, "Subtype": 150, "Survival": 80, "Created At": 150
        }
        
        for col in columns:
            self.tree.heading(col, text=col)
            self.tree.column(col, width=col_width.get(col, 100), anchor="center")
            
        # Alternating row colors
        self.tree.tag_configure("oddrow", background=_CARD_BG)
        self.tree.tag_configure("evenrow", background=_FIELD_BG)
        
        self.tree.pack(fill=tk.BOTH, expand=True)
        
        # ── Status Bar ────────────────────────────────────────────────────────
        self.status_bar = tk.Label(self.root, text="Ready", font=(_FONT, 9),
                                   bg=_BG_MID, fg=_MUTED, anchor="w", padx=20, pady=4)
        self.status_bar.pack(fill=tk.X, side=tk.BOTTOM)
        
        # Load Data
        self.load_data()

    def load_data(self):
        # Clear existing data
        for item in self.tree.get_children():
            self.tree.delete(item)
            
        # Fetch from DB (Default: All)
        records = database.get_all_patients()
        self.populate_tree(records)
        self.status_bar.config(text=f"Loaded {len(records)} records")

    def search_data(self):
        query = self.search_entry.get().strip()
        if not query:
            self.load_data()
            return
            
        # Clear & Fetch Searched
        for item in self.tree.get_children():
            self.tree.delete(item)
            
        records = database.search_patients(query)
        self.populate_tree(records)
        self.status_bar.config(text=f"Found {len(records)} records for '{query}'")

    def populate_tree(self, records):
        for i, row in enumerate(records):
            display_values = (
                row[0], row[1], row[2], row[3], row[4], row[5], 
                row[6], row[7], row[8], row[10], row[11], row[12], row[13]
            )
            tag = "evenrow" if i % 2 == 0 else "oddrow"
            self.tree.insert("", tk.END, values=display_values, tags=(tag,))

    def delete_record(self):
        selected_item = self.tree.selection()
        if not selected_item:
            messagebox.showwarning("Warning", "Please select a record to delete.")
            return
        
        confirm = messagebox.askyesno("Confirm Delete", "Are you sure you want to delete this record?")
        if confirm:
            try:
                # Get ID from selected item
                item_values = self.tree.item(selected_item, "values")
                record_id = item_values[0] # ID is first column
                
                if database.delete_patient(record_id):
                    messagebox.showinfo("Success", "Record deleted successfully.")
                    self.load_data()
                else:
                    messagebox.showerror("Error", "Failed to delete from database.")
            except Exception as e:
                messagebox.showerror("Error", f"An error occurred: {e}")

    def logout(self):
        import os
        self.root.destroy()
        os.system("python main.py")

if __name__ == "__main__":
    database.init_db() # Ensure DB exists
    root = tk.Tk()
    app = AdminPanel(root)
    root.mainloop()
