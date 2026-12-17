# tabby
tabby: open a CSV or TSV file, click a column to sort it, type to filter rows, and export what is left.

```
python3 app.py
```

Release builds: download `tabby.pyz` from the Releases page, then `python3 tabby.pyz`.

## Requirements

| Need | Detail |
| --- | --- |
| Python | 3.8 or newer |
| Tk | The `tkinter` module; on Debian or Ubuntu, `sudo apt install python3-tk` |
| Packages | None |

## Features

- Delimiter sniffing for comma, semicolon, tab and pipe
- Header row becomes column titles; ragged rows are padded with blanks
- Click a header to sort; click again to reverse
- Numeric-aware sort, so 4 comes before 30
- Live filter box: any cell containing the text keeps the row
- Statistics line for the column you last sorted, when it is numeric
- Export exactly the rows currently shown, in the file's own delimiter
- Byte-order marks from spreadsheet exports are ignored

## Shortcuts

| Key | Action |
| --- | --- |
| Ctrl+O | Open file |
| Ctrl+F | Focus the filter box |
| Ctrl+E | Export shown rows |
| Esc | Clear the filter |

## Walkthrough

1. Press Ctrl+O and pick a `.csv`, `.tsv` or `.txt` file.
2. The status bar reports the file name, row count, column count and the delimiter it chose.
3. Type `oslo` into Filter. The table narrows immediately and the status bar shows, for example, `12 of 480 rows`.
4. Click the `age` header. Rows sort ascending, and the status line gains something like `n=12 min=19 max=64 mean=38.4 median=36 sum=461`.
5. Click `age` again for descending order.
6. Press Ctrl+E, choose a name, and the 12 visible rows are written out, header first.

## Sorting rules

A column counts as numeric when every non-empty cell parses as a number. Then it sorts by value. Otherwise it sorts as text, ignoring case. Empty cells always go to the end, in either direction.

Numbers may include thousands commas, so `1,234` reads as 1234. That makes European decimals ambiguous: `1,5` is read as fifteen. If your file uses decimal commas, the numeric sort and statistics will be wrong for it; the semicolon-delimited ones are the usual case.

The tokens `nan` and `inf` are not treated as numbers.

## Statistics

Shown for the sorted column only, calculated over the rows that pass the current filter.

| Value | Meaning |
| --- | --- |
| n | Non-empty cells |
| min, max | Smallest and largest |
| mean | Arithmetic average |
| median | Middle value, or the average of the middle two |
| sum | Total |

Non-numeric columns print `not a numeric column` instead. Blank cells are skipped, not counted as zero.

## Recipes

**Find the biggest items.** Sort the amount column, click it once more for descending, and the top rows are the largest. Add a filter first to restrict the search to one region or month.

**Clean a subset for a colleague.** Filter on the customer name, check the row count in the status bar, then export. They receive a file with the same header and the same delimiter, containing only the matching rows.

**Check a suspicious file.** Open it and look at the column count in the status bar. If it reports one column, the delimiter was likely misjudged, and the whole line sits in a single cell. A column count higher than expected often means unquoted commas inside a text field.

**Convert comma to tab.** Not possible here, because the export always keeps the delimiter the file came with.

## Files

- **Input encoding.** UTF-8, with or without a byte-order mark. Undecodable bytes show up as replacement characters rather than failing the load.
- **Output.** UTF-8, quoted by the standard `csv` module wherever a cell contains the delimiter, a quote or a newline.
- **Settings folder.** `~/.config/tabby/` on Linux and macOS, `%APPDATA%\tabby` on Windows. Version 0.1.0 does not store anything there yet.

## Limits

- Read-only. Cells cannot be edited in the table.
- At most 200,000 data rows are loaded; the rest are dropped without warning beyond the row count shown.
- The first line is always the header. There is no "no header" mode.
- Stats are for one column at a time; there are no group-by or pivot features.
- Filtering is a plain substring match across all columns. No regular expressions, no per-column filters.
- Sorting resets when you open a new file.
- Wide tables scroll sideways; there is no column hiding or reordering.
- A delimiter the sniffer misjudges cannot be overridden from the window.
- Very large files take a moment to load since the table fills in one go.
- Excel `.xlsx` files are not supported. Save them as CSV first.

## FAQ

**How does it choose the delimiter?** It asks Python's `csv.Sniffer` about the first 8 KB. If that fails, it counts which of the four candidates appears most on the first line.

**My file has quoted multi-line cells.** The CSV reader parses them correctly, though the table has a single line per row, so long cells appear cut off.

**Does the export keep the sort order?** Yes; what you see is what you save.

**Does the export change my original?** Not unless you choose the same name in the save dialog, in which case your system asks before overwriting. tabby never writes to the opened file by itself.

## To do

- Editable cells
- A header toggle
- Per-column filters
- Remember the last folder

## License

MIT; the licence text is distributed apart from this file.
