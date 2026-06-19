# Invoice App

A desktop invoice management application built with Python and Tkinter. It stores data in Excel workbooks and generates invoice PDFs.

## Features

- Manage customers, vendors, products, and inventory
- Create and edit invoices
- Track shipping details and billing settings
- Generate professional invoice PDFs
- Search/filter customer and product dropdowns while typing
- Keep the Excel workbook outside the application folder if needed

## Project Structure

- `app.py` - main application entry point
- `database.py` - Excel database access and schema handling
- `invoice.py` - invoice rules and calculations
- `inventory.py` - stock and ledger logic
- `pdf_generator.py` - PDF invoice generation
- `seed_data.py` - optional script to fill sample data
- `ui/` - Tkinter tab-based UI files
- `assets/` - logo and other static files

## Requirements

Install the dependencies with:

```bash
pip install openpyxl reportlab pyinstaller
```

Python 3.9+ is recommended.

## Running the App

From the project folder:

```bash
python app.py
```

## Data Storage

The application uses an Excel file named `data.xlsx` by default.

You can also point it to another file by setting an environment variable:

```bash
set INVOICE_DATA_FILE=C:\path\to\your\data.xlsx
```

The PDF output folder defaults to `pdfs/invoices`, and the logo can be overridden with:

```bash
set INVOICE_PDF_DIR=C:\path\to\output
set INVOICE_LOGO_PATH=C:\path\to\logo.png
```

## Building an EXE

Install PyInstaller if you have not already:

```bash
pip install pyinstaller
```

Build the application:

```bash
pyinstaller --onefile --noconsole --add-data "assets;assets" app.py
```

This ensures the logo file is bundled with the EXE so the invoice PDF can use it by default.

### Output

The generated executable will be placed in the `dist` folder.

## Recommended Folder Layout for Distribution

Keep these items together with the EXE:

- `app.exe`
- `data.xlsx`
- `assets/`
- `pdfs/` (optional; created automatically)

This lets you edit `data.xlsx` manually if needed.

## Notes

- The app expects Excel sheets to exist with the required columns.
- If the workbook is missing, the app will create a new one automatically.
- If you want the EXE to use a specific external workbook, set `INVOICE_DATA_FILE` before running it.
