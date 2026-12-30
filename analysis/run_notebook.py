"""Execute the Python notebook in a fresh in-process namespace."""
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
import nbformat

path = Path("customer_segmentation.ipynb")
book = nbformat.read(path, as_version=4)
scope = {}
for number, cell in enumerate((c for c in book.cells if c.cell_type == "code"), 1):
    stream = StringIO()
    with redirect_stdout(stream):
        exec(compile(cell.source, cell.id, "exec"), scope)
    cell.execution_count = number
    cell.outputs = [nbformat.v4.new_output("stream", name="stdout", text=stream.getvalue())]
    print(stream.getvalue())
nbformat.validate(book)
nbformat.write(book, path)
