"""tabby - view CSV and TSV files as a sortable, filterable table."""
import csv
import io
import math
import os
import statistics
import tkinter as tk
from tkinter import ttk, filedialog

DELIMS = ",;\t|"
MAX_ROWS = 200000


def config_dir(name="tabby"):
    """Return (and create) the per-user settings directory for this app."""
    if os.name == "nt":
        base = os.environ.get("APPDATA") or os.path.expanduser("~")
    else:
        base = os.path.join(os.path.expanduser("~"), ".config")
    path = os.path.join(base, name)
    os.makedirs(path, exist_ok=True)
    return path


def sniff_delimiter(sample):
    """Guess the delimiter; fall back to comma, or tab for .tsv-looking text."""
    try:
        return csv.Sniffer().sniff(sample, delimiters=DELIMS).delimiter
    except csv.Error:
        first = sample.splitlines()[0] if sample.strip() else ""
        return max(DELIMS, key=first.count) if any(d in first for d in DELIMS) else ","


def parse_table(text, delimiter=None):
    """Return (delimiter, header, rows). Short rows are padded to header width."""
    delimiter = delimiter or sniff_delimiter(text[:8192])
    rows = [r for r in csv.reader(io.StringIO(text), delimiter=delimiter) if r]
    if not rows:
        return delimiter, [], []
    header, body = rows[0], rows[1:MAX_ROWS + 1]
    width = max([len(header)] + [len(r) for r in body])
    header = header + ["col%d" % (i + 1) for i in range(len(header), width)]
    return delimiter, header, [r + [""] * (width - len(r)) for r in body]


def to_number(cell):
    try:
        value = float(cell.replace(",", "")) if cell.strip() else None
    except ValueError:
        return None
    return value if value is None or math.isfinite(value) else None


def filter_rows(rows, needle):
    needle = needle.lower()
    if not needle:
        return list(rows)
    return [r for r in rows if any(needle in c.lower() for c in r)]


def sort_rows(rows, col, descending=False):
    """Sort numerically when every non-empty cell in the column is a number."""
    cells = [r[col] for r in rows if r[col].strip()]
    if cells and all(to_number(c) is not None for c in cells):
        key = lambda r: (to_number(r[col]) is None, to_number(r[col]) or 0.0)
    else:
        key = lambda r: (r[col] == "", r[col].lower())
    return sorted(rows, key=key, reverse=descending)


def column_stats(rows, col):
    """Dict of count/min/max/mean/median/sum, or None if the column is not numeric."""
    cells = [r[col] for r in rows if r[col].strip()]
    nums = [to_number(c) for c in cells]
    if not nums or any(n is None for n in nums):
        return None
    return {"count": len(nums), "min": min(nums), "max": max(nums), "sum": sum(nums),
            "mean": statistics.mean(nums), "median": statistics.median(nums)}


def format_stats(name, stats):
    if stats is None:
        return "%s: not a numeric column" % name
    fmt = lambda v: ("%d" % v) if float(v).is_integer() else ("%.4g" % v)
    return "%s: n=%d  min=%s  max=%s  mean=%s  median=%s  sum=%s" % (
        name, stats["count"], fmt(stats["min"]), fmt(stats["max"]),
        fmt(stats["mean"]), fmt(stats["median"]), fmt(stats["sum"]))


class Tabby:
    def __init__(self, root):
        self.root = root
        root.title("tabby")
        root.geometry("860x520")
        self.header, self.rows, self.shown = [], [], []
        self.delim, self.path = ",", ""
        self.sort_col, self.descending = None, False
        self.filter_var = tk.StringVar()
        self.status = tk.StringVar(value="Open a CSV or TSV file (Ctrl+O).")
        self._build()

    def _build(self):
        bar = ttk.Frame(self.root, padding=4)
        bar.pack(fill="x")
        ttk.Button(bar, text="Open...", command=self.open_file).pack(side="left")
        ttk.Button(bar, text="Export shown rows...", command=self.export).pack(side="left", padx=4)
        ent = ttk.Entry(bar, textvariable=self.filter_var, width=28)
        ent.pack(side="right")
        ttk.Label(bar, text="Filter").pack(side="right", padx=4)
        self.filter_var.trace_add("write", lambda *a: self.refresh())
        body = ttk.Frame(self.root)
        body.pack(fill="both", expand=True)
        self.tree = ttk.Treeview(body, show="headings")
        ys = ttk.Scrollbar(body, command=self.tree.yview)
        xs = ttk.Scrollbar(body, orient="horizontal", command=self.tree.xview)
        self.tree.configure(yscrollcommand=ys.set, xscrollcommand=xs.set)
        ys.pack(side="right", fill="y")
        xs.pack(side="bottom", fill="x")
        self.tree.pack(fill="both", expand=True)
        ttk.Label(self.root, textvariable=self.status, relief="sunken", anchor="w",
                  padding=3).pack(fill="x")
        self.root.bind("<Control-o>", lambda e: self.open_file())
        self.root.bind("<Control-f>", lambda e: ent.focus_set())
        self.root.bind("<Control-e>", lambda e: self.export())
        self.root.bind("<Escape>", lambda e: self.filter_var.set(""))

    def open_file(self):
        name = filedialog.askopenfilename(filetypes=[("Tables", "*.csv *.tsv *.txt"), ("All files", "*.*")])
        if name:
            self.load(name)

    def load(self, name):
        try:
            with open(name, encoding="utf-8-sig", errors="replace", newline="") as fh:
                text = fh.read()
        except OSError as exc:
            self.status.set("Cannot read file: %s" % exc)
            return
        self.delim, self.header, self.rows = parse_table(text)
        self.path, self.sort_col = name, None
        self.tree.configure(columns=list(range(len(self.header))))
        for i, title in enumerate(self.header):
            self.tree.heading(i, text=title, command=lambda c=i: self.sort_by(c))
            self.tree.column(i, width=max(70, min(240, 9 * len(title) + 30)), stretch=False)
        self.refresh()

    def refresh(self):
        self.shown = filter_rows(self.rows, self.filter_var.get())
        if self.sort_col is not None:
            self.shown = sort_rows(self.shown, self.sort_col, self.descending)
        self.tree.delete(*self.tree.get_children())
        for row in self.shown:
            self.tree.insert("", "end", values=row)
        label = {",": "comma", ";": "semicolon", "\t": "tab", "|": "pipe"}.get(self.delim, "?")
        if self.path:
            self.status.set("%s  |  %d of %d rows  |  %d columns  |  %s-separated" % (
                os.path.basename(self.path), len(self.shown), len(self.rows), len(self.header), label))

    def sort_by(self, col):
        self.descending = (not self.descending) if col == self.sort_col else False
        self.sort_col = col
        self.refresh()
        arrow = " (desc)" if self.descending else " (asc)"
        stats = format_stats(self.header[col], column_stats(self.shown, col))
        self.status.set("Sorted by %s%s  |  %s" % (self.header[col], arrow, stats))

    def export(self):
        if not self.shown:
            self.status.set("Nothing to export.")
            return
        ext = ".tsv" if self.delim == "\t" else ".csv"
        name = filedialog.asksaveasfilename(defaultextension=ext, initialfile="filtered" + ext)
        if not name:
            return
        try:
            with open(name, "w", encoding="utf-8", newline="") as fh:
                writer = csv.writer(fh, delimiter=self.delim)
                writer.writerow(self.header)
                writer.writerows(self.shown)
            self.status.set("Wrote %d rows to %s" % (len(self.shown), name))
        except OSError as exc:
            self.status.set("Export failed: %s" % exc)


def main():
    root = tk.Tk()
    Tabby(root)
    root.mainloop()


if __name__ == "__main__":
    main()
