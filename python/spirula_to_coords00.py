import json
import os
import tkinter as tk
from tkinter import filedialog, messagebox, ttk
from pyproj import CRS, Transformer

class SpirulaCoordsConverterApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Spirula scene-transform.json → coords00.txt")
        self.root.geometry("620x440")
        self.root.resizable(False, False)

        # Variables
        self.json_path = tk.StringVar()
        self.epsg_code = tk.StringVar(value="2193")  # Default NZTM2000; auto-suggests UTM on load
        self.include_alt = tk.BooleanVar(value=False)
        self.lat_val = tk.StringVar(value="—")
        self.lon_val = tk.StringVar(value="—")
        self.alt_val = tk.StringVar(value="—")
        self.crs_name = tk.StringVar(value="NZGD2000 / New Zealand Transverse Mercator 2000")
        self.preview_text = tk.StringVar(value="Load a scene-transform.json file to preview output...")

        self.georef_data = None
        self._build_ui()

    def _build_ui(self):
        pad = {"padx": 12, "pady": 6}

        # 1. File Selection Frame
        file_frame = ttk.LabelFrame(self.root, text="1. Input Spirula Transform JSON", padding=10)
        file_frame.pack(fill="x", **pad)

        ttk.Entry(file_frame, textvariable=self.json_path, width=58).pack(side="left", padx=(0, 6))
        ttk.Button(file_frame, text="Browse...", command=self.browse_json).pack(side="left")

        # 2. Extracted Georeference Info
        info_frame = ttk.LabelFrame(self.root, text="2. Extracted WGS-84 Georeference", padding=10)
        info_frame.pack(fill="x", **pad)

        grid_opts = {"sticky": "w", "padx": 6, "pady": 2}
        ttk.Label(info_frame, text="Origin Latitude:").grid(row=0, column=0, **grid_opts)
        ttk.Label(info_frame, textvariable=self.lat_val, font=("Consolas", 10, "bold")).grid(row=0, column=1, **grid_opts)

        ttk.Label(info_frame, text="Origin Longitude:").grid(row=1, column=0, **grid_opts)
        ttk.Label(info_frame, textvariable=self.lon_val, font=("Consolas", 10, "bold")).grid(row=1, column=1, **grid_opts)

        ttk.Label(info_frame, text="Origin Altitude (m):").grid(row=2, column=0, **grid_opts)
        ttk.Label(info_frame, textvariable=self.alt_val, font=("Consolas", 10)).grid(row=2, column=1, **grid_opts)

        # 3. Target EPSG Selection
        epsg_frame = ttk.LabelFrame(self.root, text="3. Target Coordinate Reference System (EPSG)", padding=10)
        epsg_frame.pack(fill="x", **pad)

        row1 = ttk.Frame(epsg_frame)
        row1.pack(fill="x", pady=(0, 4))

        ttk.Label(row1, text="EPSG Code:").pack(side="left")
        epsg_entry = ttk.Entry(row1, textvariable=self.epsg_code, width=12)
        epsg_entry.pack(side="left", padx=6)
        epsg_entry.bind("<KeyRelease>", lambda e: self.update_preview())

        # Quick preset buttons
        ttk.Button(row1, text="NZTM (2193)", command=lambda: self.set_epsg("2193")).pack(side="left", padx=2)
        ttk.Button(row1, text="Auto UTM", command=self.auto_utm).pack(side="left", padx=2)
        ttk.Button(row1, text="Web Mercator (3857)", command=lambda: self.set_epsg("3857")).pack(side="left", padx=2)

        ttk.Label(epsg_frame, textvariable=self.crs_name, foreground="#2b579a").pack(anchor="w")

        ttk.Checkbutton(
            epsg_frame,
            text="Include Altitude (m RL) at end of line",
            variable=self.include_alt,
            command=self.update_preview
        ).pack(anchor="w", pady=(6, 0))

        # 4. Output Preview & Export
        out_frame = ttk.LabelFrame(self.root, text="4. coords00.txt Preview & Export", padding=10)
        out_frame.pack(fill="x", **pad)

        preview_lbl = ttk.Label(
            out_frame,
            textvariable=self.preview_text,
            font=("Consolas", 10),
            background="#f4f4f4",
            relief="sunken",
            padding=8
        )
        preview_lbl.pack(fill="x", pady=(0, 10))

        btn_row = ttk.Frame(out_frame)
        btn_row.pack(fill="x")
        ttk.Button(btn_row, text="Save as coords00.txt...", command=self.save_coords).pack(side="right")

    def set_epsg(self, code):
        self.epsg_code.set(code)
        self.update_preview()

    def auto_utm(self):
        if not self.georef_data:
            messagebox.showinfo("Info", "Load a JSON file first to detect the local UTM zone.")
            return
        lat = self.georef_data["origin_lat"]
        lon = self.georef_data["origin_lon"]
        zone = int((lon + 180) // 6) + 1
        epsg = (32600 if lat >= 0 else 32700) + zone
        self.set_epsg(str(epsg))

    def browse_json(self):
        filepath = filedialog.askopenfilename(
            title="Select Spirula scene-transform.json",
            filetypes=[("JSON files", "*.json"), ("All files", "*.*")]
        )
        if not filepath:
            return

        self.json_path.set(filepath)
        try:
            with open(filepath, "r", encoding="utf-8") as f:
                data = json.load(f)

            if "georeference" not in data:
                self.georef_data = None
                self.lat_val.set("Not found")
                self.lon_val.set("Not found")
                self.alt_val.set("Not found")
                self.preview_text.set("Error: 'georeference' key is missing in this JSON.")
                messagebox.showwarning(
                    "Missing Georeference",
                    "This scene-transform.json file does not contain a 'georeference' block."
                )
                return

            georef = data["georeference"]
            self.georef_data = {
                "origin_lat": float(georef["origin_lat"]),
                "origin_lon": float(georef["origin_lon"]),
                "origin_alt": float(georef["origin_alt"]) if "origin_alt" in georef else None
            }

            self.lat_val.set(f"{self.georef_data['origin_lat']:.12f}")
            self.lon_val.set(f"{self.georef_data['origin_lon']:.12f}")
            alt = self.georef_data["origin_alt"]
            self.alt_val.set(f"{alt:.3f}" if alt is not None else "None")

            self.update_preview()

        except Exception as e:
            messagebox.showerror("Error Reading JSON", f"Failed to parse JSON file:\n{e}")

    def compute_output_string(self):
        code_str = self.epsg_code.get().strip()
        if not code_str.isdigit():
            self.crs_name.set("Invalid EPSG code (must be numeric)")
            return None

        epsg_int = int(code_str)
        try:
            target_crs = CRS.from_epsg(epsg_int)
            self.crs_name.set(target_crs.name)
        except Exception:
            self.crs_name.set(f"Unknown EPSG:{epsg_int}")
            return None

        if not self.georef_data:
            return None

        # always_xy=True ensures (lon, lat) input and (Easting, Northing) output
        transformer = Transformer.from_crs("EPSG:4326", target_crs, always_xy=True)
        easting, northing = transformer.transform(
            self.georef_data["origin_lon"],
            self.georef_data["origin_lat"]
        )

        # Matches format: <EPSG> <Easting> m E <Northing> m N
        out_line = f"{epsg_int} {easting:.10f} m E {northing:.10f} m N"

        if self.include_alt.get() and self.georef_data["origin_alt"] is not None:
            out_line += f" {self.georef_data['origin_alt']:.3f} m RL"

        return out_line

    def update_preview(self):
        result = self.compute_output_string()
        if result:
            self.preview_text.set(result)
        elif self.georef_data:
            self.preview_text.set("Enter a valid numeric EPSG code...")

    def save_coords(self):
        output_line = self.compute_output_string()
        if not output_line:
            messagebox.showwarning("Cannot Save", "Please load a valid georeferenced JSON and enter a valid EPSG code.")
            return

        initial_dir = os.path.dirname(self.json_path.get()) if self.json_path.get() else os.getcwd()
        save_path = filedialog.asksaveasfilename(
            title="Save coords00.txt",
            initialdir=initial_dir,
            initialfile="coords00.txt",
            defaultextension=".txt",
            filetypes=[("Text files", "*.txt"), ("All files", "*.*")]
        )
        if not save_path:
            return

        try:
            with open(save_path, "w", encoding="utf-8") as f:
                f.write(output_line + "\n")
            messagebox.showinfo("Saved", f"Successfully saved:\n{save_path}\n\nContent:\n{output_line}")
        except Exception as e:
            messagebox.showerror("Save Error", f"Could not write file:\n{e}")

if __name__ == "__main__":
    root = tk.Tk()
    app = SpirulaCoordsConverterApp(root)
    root.mainloop()
