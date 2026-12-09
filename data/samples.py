
# ============================================================
# SAMPLE DATA
# Temporary data until SQLite is implemented.
# ============================================================

products = [
    ["P001", "USB Cable", "Accessories", "4", "10", "5.00", "8.00"],
    ["P002", "Wireless Mouse", "Electronics", "2", "8", "18.00", "25.00"],
    ["P003", "Keyboard", "Electronics", "25", "12", "30.00", "42.00"],
    ["P004", "HDMI Cable", "Accessories", "35", "10", "7.00", "12.00"],
    ["P005", "Laptop Stand", "Accessories", "8", "10", "22.00", "35.00"],
    ["P006", "Headphones", "Electronics", "16", "5", "40.00", "60.00"],
]#list of sample products

suppliers = [
    ["S001", "Tech Distribution", "71234567", "contact@techdist.tn", "Tunis"],
    ["S002", "Electro Plus", "98765432", "sales@electroplus.tn", "Sfax"],
    ["S003", "Computer World", "22334455", "info@computerworld.tn", "Sousse"],
]#list of sample suppliers

invoices = [
    ["INV001", "Tech Distribution", "2026-11-10", "450.00", "Confirmed"],
    ["INV002", "Electro Plus", "2026-11-12", "280.00", "Pending Review"],
    ["INV003", "Computer World", "2026-11-15", "620.00", "Rejected"],
]#list of sample invoices

movements = [
    ["M001", "USB Cable", "Incoming", "20", "2026-11-10", "INV001"],
    ["M002", "Wireless Mouse", "Outgoing", "2", "2026-11-11", "Manual Sale"],
    ["M003", "Keyboard", "Incoming", "10", "2026-11-12", "INV002"],
    ["M004", "HDMI Cable", "Outgoing", "3", "2026-11-14", "Manual Sale"],
]#list of sample stock movements

settings_values = {
    "business": "My Retail Store",
    "email": "",
    "phone": "",
    "threshold": 10,
    "currency": "TND",
    "notifications": True
}
#dictionary of sample settings
