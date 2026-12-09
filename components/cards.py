from PySide6.QtWidgets import QFrame, QVBoxLayout, QLabel

#function to create a statistics card
#parameters: title, value, description and color
#return: the created card
def create_stat_card(title, value, description, color):
    #create the card and set its style
    card = QFrame()#create a frame to hold the card contents
    card.setStyleSheet("""
        QFrame {
            background-color: white;
            border: 1px solid #E5E9F0;
            border-radius: 10px;
        }
    """)#set the style sheet of the card frame

    #arrange the card elements vertically
    layout = QVBoxLayout(card)#arrange the card contents vertically
    layout.setContentsMargins(18, 15, 18, 15)#set the inner margins around the card contents
    layout.setSpacing(8)#set the space between the card labels

    title_label = QLabel(title)#display the card title
    #set the style sheet of the title label
    title_label.setStyleSheet("""
        color: #7A8699;
        font-size: 12px;
        font-weight: bold;
        border: none;
    """)

    value_label = QLabel(str(value))#display the main statistic as text
    value_label.setStyleSheet(f"""
        color: {color};
        font-size: 30px;
        font-weight: bold;
        border: none;
    """)#set the style sheet of the value label

    #display the card description
    description_label = QLabel(description)
    description_label.setStyleSheet("""
        color: #7A8699;
        font-size: 12px;
        border: none;
    """)#set the style sheet of the description label

    #add the title, value and description labels to the card
    layout.addWidget(title_label)
    layout.addWidget(value_label)
    layout.addWidget(description_label)
    return card
