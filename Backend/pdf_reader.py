
from pathlib import Path
import re
from datetime import datetime


def extract_pdf_text(pdf_path):
    """
    Extract selectable text from a PDF.
    Scanned image-only PDFs require OCR.
    """

    pdf_path = Path(pdf_path)

    if not pdf_path.is_file():
        raise FileNotFoundError(
            "The selected PDF file does not exist."
        )

    try:
        import fitz
    except ImportError as error:
        raise RuntimeError(
            "PyMuPDF is not installed. Run: pip install PyMuPDF"
        ) from error

    text_parts = []

    with fitz.open(str(pdf_path)) as document:

        for page in document:
            text_parts.append(page.get_text("text"))

    return "\n".join(text_parts).strip()


def _clean_lines(text):
    return [
        line.strip()
        for line in text.replace("\r", "\n").split("\n")
        if line.strip()
    ]


def _find_label_value(lines, labels):
    """
    Find a value written either on the same line as a label
    or on the next line.
    """

    for index, line in enumerate(lines):

        for label in labels:

            pattern = (
                r"^\s*" + re.escape(label) +
                r"\s*[:#-]?\s*(.*)$"
            )

            match = re.match(
                pattern,
                line,
                flags=re.IGNORECASE
            )

            if match:
                value = match.group(1).strip()

                if value:
                    return value

                if index + 1 < len(lines):
                    return lines[index + 1].strip()

    return ""


def _normalize_date(value):
    if not value:
        return ""

    value = value.strip()

    formats = (
        "%Y-%m-%d",
        "%d/%m/%Y",
        "%d-%m-%Y",
        "%d.%m.%Y",
        "%d %B %Y",
        "%d %b %Y",
    )

    for date_format in formats:

        try:
            return datetime.strptime(
                value,
                date_format
            ).date().isoformat()

        except ValueError:
            continue

    return ""


def _extract_invoice_number(lines):
    value = _find_label_value(
        lines,
        [
            "Invoice number",
            "Invoice No.",
            "Invoice No",
            "Invoice Number",
            "Invoice #",
            "NUMBER",
        ]
    )

    if value.upper() in (
        "INVOICE",
        "DATE",
        "NUMBER",
        "NO"
    ):
        return ""

    return value


def _extract_supplier(lines):
    """
    Identify the supplier without mistaking disclaimers
    or document titles for the supplier name.
    """

    ignored = (
        "SUPPLIER INVOICE",
        "INVOICE",
        "FICTIONAL TEST DOCUMENT",
        "BIZPILOT AI",
        "INVOICE ITEMS",
        "INVOICE LINE",
    )

    # Prefer an explicitly labelled supplier name.
    for index, line in enumerate(lines):

        if re.match(
            r"^\s*Supplier\s+name\s*:",
            line,
            re.IGNORECASE
        ):

            value = line.split(":", 1)[1].strip()

            if value:
                return value

            if index + 1 < len(lines):
                return lines[index + 1].strip()

    # Check for a supplier name near the top.
    for line in lines[:12]:

        upper = line.upper()

        if any(
            upper.startswith(item)
            for item in ignored
        ):
            continue

        if re.match(
            r"^(PHONE|EMAIL|TEL|SUPPLIER REF|INVOICE NO|"
            r"INVOICE DATE|CURRENCY|PAYMENT)\s*:",
            line,
            re.IGNORECASE
        ):
            continue

        if "@" in line:
            continue

        if not re.search(r"\d", line) and len(line) > 2:
            return line

    # Fallback: explicitly labelled supplier.
    value = _find_label_value(
        lines,
        [
            "Supplier name",
            "Supplier",
        ]
    )

    if value and value.upper() not in (
        "CODE",
        "INVOICE",
        "INVOICE ITEMS",
    ):
        return value

    return ""


def _parse_invoice_number(value):
    """
    Convert a numeric string into a float.

    Supports:
    12.500
    12,500
    1,250.500
    1.250,500
    12.500 TND
    """

    value = value.strip().replace(" ", "")

    value = re.sub(
        r"[^0-9,.\-]",
        "",
        value
    )

    if not value:
        raise ValueError("Invalid numeric value")

    if "," in value and "." in value:

        if value.rfind(",") > value.rfind("."):
            value = value.replace(".", "")
            value = value.replace(",", ".")

        else:
            value = value.replace(",", "")

    elif "," in value:
        value = value.replace(",", ".")

    return float(value)


def _extract_manual_review_item(lines):
    """
    Read the clearly labelled manual-review section used by
    some invoice templates.
    """

    for index, line in enumerate(lines):

        if "DATA FOR MANUAL REVIEW" not in line.upper():
            continue

        section = lines[index + 1:]

        def get_value(label):

            for position, current in enumerate(section):

                if current.strip().lower() == label.lower():

                    if position + 1 < len(section):
                        return section[position + 1].strip()

            return ""

        name = get_value("Product name")
        quantity = get_value("Quantity")
        price = get_value("Unit price")

        if name and quantity and price:

            try:
                return [{
                    "product_name": name,
                    "quantity": int(
                        _parse_invoice_number(quantity)
                    ),
                    "unit_price": _parse_invoice_number(price)
                }]

            except ValueError:
                return []

    return []


def _extract_table_items(lines):
    """
    Extract product rows from a text-based invoice table.

    Supported formats include:

    Product Code / Description / Qty / Unit Price / Line Total

    Product Name / Product Code / Quantity / Unit /
    Unit Price / Line Total

    Product Code / Product Name / Quantity / Unit /
    Unit Price / Line Total

    The parser processes the first invoice table found.
    """

    header_start = -1
    header_end = -1
    header_lines = []

    for index, line in enumerate(lines):

        upper = line.upper().strip()

        if upper in (
            "INVOICE ITEMS",
            "INVOICE LINE"
        ):
            header_start = index
            continue

        if header_start >= 0:

            header_lines.append(upper)

            if "LINE TOTAL" in upper:
                header_end = index
                break

            if len(header_lines) > 12:
                break

    if header_start < 0 or header_end < 0:
        return []

    header_text = " ".join(header_lines)

    has_code = "PRODUCT CODE" in header_text
    has_description = "DESCRIPTION" in header_text
    has_name = "PRODUCT NAME" in header_text

    # Determine the column order.
    code_first = (
        has_code
        and has_name
        and header_text.find("PRODUCT CODE")
        < header_text.find("PRODUCT NAME")
    )

    values = []

    for line in lines[header_end + 1:]:

        line = line.strip()

        # Stop at the end of the invoice.
        if re.match(
            r"^(SUBTOTAL|TAX|TOTAL|TOTAL DUE|TOTAL AMOUNT)\b",
            line,
            flags=re.IGNORECASE
        ):
            break

        if line:
            values.append(line)

    items = []

    # Format used by our generated test PDF:
    # Product Code, Description, Qty, Unit Price, Line Total.
    if has_code and has_description:

        position = 0

        while position + 4 < len(values):

            product_name = values[position + 1]
            quantity_text = values[position + 2]
            price_text = values[position + 3]

            try:
                quantity = int(
                    _parse_invoice_number(quantity_text)
                )

                unit_price = _parse_invoice_number(
                    price_text
                )

                if not product_name or quantity <= 0 or unit_price < 0:
                    raise ValueError

                items.append({
                    "product_name": product_name,
                    "quantity": quantity,
                    "unit_price": unit_price
                })

                # Five extracted values per row.
                position += 5

            except (ValueError, IndexError):
                position += 1

        if items:
            return items

    # Fallback for the older six-column invoice layout.
    position = 0

    while position + 5 < len(values):

        first = values[position]
        second = values[position + 1]

        if code_first:
            product_name = second
        else:
            product_name = first

        if re.fullmatch(
            r"\d+(?:[.,]\d+)?",
            product_name
        ):
            position += 1
            continue

        try:
            quantity = int(
                _parse_invoice_number(
                    values[position + 2]
                )
            )

            unit_price = _parse_invoice_number(
                values[position + 4]
            )

            if quantity <= 0 or unit_price < 0:
                raise ValueError

            items.append({
                "product_name": product_name,
                "quantity": quantity,
                "unit_price": unit_price
            })

            position += 6

        except (ValueError, IndexError):
            position += 1

    return items


def parse_invoice_text(text):
    """
    Parse common supplier invoice fields.

    Returns:
        {
            "supplier_name": str,
            "invoice_number": str,
            "invoice_date": str,
            "items": list,
            "currency": str
        }

    Parsed values are suggestions and must be reviewed
    by the user before saving.
    """

    lines = _clean_lines(text)

    supplier_name = _extract_supplier(lines)

    invoice_number = _extract_invoice_number(lines)

    raw_date = _find_label_value(
        lines,
        [
            "Invoice date",
            "Invoice Date",
            "DATE",
        ]
    )

    invoice_date = _normalize_date(raw_date)

    # Try the manual-review format first.
    items = _extract_manual_review_item(lines)

    # If no manual-review item exists, parse the invoice table.
    if not items:
        items = _extract_table_items(lines)

    currency_match = re.search(
        r"\b(TND|EUR|USD|GBP)\b",
        text,
        flags=re.IGNORECASE
    )

    currency = (
        currency_match.group(1).upper()
        if currency_match
        else ""
    )

    return {
        "supplier_name": supplier_name,
        "invoice_number": invoice_number,
        "invoice_date": invoice_date,
        "items": items,
        "currency": currency
    }
