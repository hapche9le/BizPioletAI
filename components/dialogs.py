from PySide6.QtWidgets import (
    QDialog,
    QFormLayout,
    QLineEdit,
    QDialogButtonBox
)#imports
#function to create a form dialog
#parameters: title is the dialog title and fields contains the input names and default values
#return: a dictionary with the entered values, or None if cancelled
def create_form_dialog(title, fields):
    dialog = QDialog()#create a separate dialog window for the form
    dialog.setWindowTitle(title)#set the title displayed on the dialog window
    dialog.setMinimumWidth(400)#set the minimum width of the dialog

    layout = QFormLayout(dialog)#arrange each field with its label in a form row
    inputs = {}

    #create one input field for each item in the fields dictionary
    for field_name, default_value in fields.items():
        field = QLineEdit()#create a single-line text input for this field
        field.setText(str(default_value))#put the default value inside the input
        layout.addRow(field_name, field)#add the field name and its input to the form
        inputs[field_name] = field

    #create standard Save and Cancel buttons for the dialog
    buttons = QDialogButtonBox(
        QDialogButtonBox.StandardButton.Save |
        QDialogButtonBox.StandardButton.Cancel
    )
    buttons.accepted.connect(dialog.accept)#close the dialog with an accepted result when Save is clicked
    buttons.rejected.connect(dialog.reject)#close the dialog with a rejected result when Cancel is clicked
    layout.addRow(buttons)#add the Save and Cancel buttons at the bottom of the form

    #return the entered values if the user clicks Save
    if dialog.exec():#show the dialog and check whether the user accepted it
        return {
            name: field.text().strip()#read the input and remove spaces at the beginning and end
            for name, field in inputs.items()
        }
    return None
#function to generate the next numeric ID for a record
#parameters: records is the list of records and prefix is the ID letter
#return: the next available ID
def next_numeric_id(records, prefix):
    """Return the next ID without reusing an ID after a deletion."""
    #store the numeric parts of IDs that use the same prefix
    numbers = []
    for record in records:
        record_id = str(record[0])
        if record_id.startswith(prefix):
            try:
                numbers.append(int(record_id[len(prefix):]))
            except ValueError:
                pass
    #generate the next ID using three digits
    return f"{prefix}{max(numbers, default=0) + 1:03d}"
