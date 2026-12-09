from PySide6.QtWidgets import (
    QWidget,
    QFrame,
    QVBoxLayout,
    QLabel,
    QTableWidget,
    QTableWidgetItem,
    QHeaderView
)
#function to create and fill a data table
#parameters: columns contains the table headers and rows contains the table data
#return: the created table
def create_data_table(columns, rows):
    table = QTableWidget()#create a table widget to display the data
    table.setColumnCount(len(columns))#set the number of columns from the headers list
    table.setHorizontalHeaderLabels(columns)#set the text displayed in the column headers
    table.setRowCount(len(rows))#reserve one row for each record
    table.setAlternatingRowColors(True)#use different colors for alternating rows
    table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)#select the whole row when the user clicks it
    table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)#prevent users from editing cells directly
    table.verticalHeader().setVisible(False)#hide the row-number header on the left
    table.horizontalHeader().setSectionResizeMode(
        QHeaderView.ResizeMode.Stretch
    )#make the columns stretch to use the available table width
#loop through the rows and columns to fill the table
    for row_index, row_data in enumerate(rows):
        for column_index, value in enumerate(row_data):
            table.setItem(
                row_index, column_index,
                QTableWidgetItem(str(value))#create the cell item and convert its value to text
            )

    table.setStyleSheet("""
        QTableWidget {
            border: 1px solid #E5E9F0;
            gridline-color: #E5E9F0;
            color: #344054;
            font-size: 12px;
            alternate-background-color: #F8FAFC;
        }
        QHeaderView::section {
            background-color: #F1F4F8;
            color: #596579;
            padding: 8px;
            border: none;
            font-weight: bold;
        }
        QTableWidget::item {
            padding: 8px;
        }
    """)#set the style sheet of the data table
    return table #return the completed table widget
#function to create a section containing a table
#parameters: title, table columns and table rows
#return: the section containing the table
def create_table_section(title, columns, rows):
    section = QFrame()#create a frame to group the section title and table
    #set the style sheet of the frame containing the section title and table
    section.setStyleSheet("""
        QFrame {
            background-color: white;
            border: 1px solid #E5E9F0;
            border-radius: 10px;
        }
    """)

    layout = QVBoxLayout(section)#place the section title above the table
    layout.setContentsMargins(15, 15, 15, 15)#set the inner margins of the table section
    layout.setSpacing(12)#set the space between the title and table

    section_title = QLabel(title)#display the title above the table
    section_title.setStyleSheet("""
        font-size: 17px;
        font-weight: bold;
        color: #17243A;
        border: none;
    """)
    layout.addWidget(section_title)#add the section title above the table

    table = create_data_table(columns, rows)#create the table using the shared table function
    table.setMinimumHeight(190)#keep the table from becoming too short
    layout.addWidget(table)#place the table under the section title
    return section
#function to create the page title and description
#parameters: title and description of the page
#return: the page container and its layout
def create_page_title(title, description):
    container = QWidget()#create a container for the page heading and subtitle
    layout = QVBoxLayout(container)#arrange the heading and subtitle vertically
    layout.setContentsMargins(30, 25, 30, 25)#set the outer margins of the page title area
    layout.setSpacing(18)#set the space between the title and description

    heading = QLabel(title)#display the main page title
    heading.setStyleSheet("""
        font-size: 28px;
        font-weight: bold;
        color: #17243A;
    """)#set the style sheet of the page heading

    subtitle = QLabel(description)#display a short description under the title
    subtitle.setStyleSheet("font-size: 13px; color: #718096;")#set the style sheet of the page description

    layout.addWidget(heading)
    layout.addWidget(subtitle)
    return container, layout
