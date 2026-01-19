import tkinter as tk
from tkinter import simpledialog, messagebox, colorchooser
from pymongo import MongoClient
import random
from bson import ObjectId  # Import ObjectId for MongoDB handling things.
from datetime import datetime

# MongoDB setup
MONGO_URI = "mongodb://localhost:27017/" 
client = MongoClient(MONGO_URI)
db = client["StickyNotesDB"]
notes_collection = db["notes"]

# Colour options for notes
COLORS = ["#FFEB3B", "#FF9800", "#4CAF50", "#03A9F4", "#E91E63", "#9C27B0", "#607D8B"]

class StickyNote:
    def __init__(self, master, note_id=None, content="", color=None, x=100, y=100, width=250, height=200, always_on_top=False):
        self.master = master
        self.note_id = note_id
        self.color = color if color else random.choice(COLORS)
        self.x, self.y, self.width, self.height = x, y, width, height
        self.always_on_top = always_on_top

        self.window = tk.Toplevel(master)
        self.window.geometry(f"{self.width}x{self.height}+{self.x}+{self.y}")
        self.window.configure(bg=self.color)
        self.window.overrideredirect(True)  # Remove title bar
        self.window.attributes('-topmost', self.always_on_top)  # Keep on top

        # Make window draggable and resizable
        self.window.bind("<ButtonPress-1>", self.start_move)
        self.window.bind("<B1-Motion>", self.on_move)
        self.window.bind("<Configure>", self.resize_note)

        self.text_area = tk.Text(self.window, wrap="word", bg=self.color, fg="black", font=("Arial", 12))
        self.text_area.insert("1.0", content)
        self.text_area.pack(expand=True, fill="both")

        self.text_area.bind("<KeyRelease>", self.auto_save)

        # Buttons
        self.pin_button = tk.Button(self.window, text="📌", command=self.toggle_pin, bg="gray", fg="white")
        self.pin_button.place(x=5, y=5)

        self.color_button = tk.Button(self.window, text="🎨", command=self.change_color, bg="gray", fg="white")
        self.color_button.place(x=30, y=5)

        self.save_button = tk.Button(self.window, text="💾 Save", command=self.save_note, bg="green", fg="white")
        self.save_button.place(x=60, y=5)

        self.close_button = tk.Button(self.window, text="X", command=self.delete_note, bg="red", fg="white")
        self.close_button.place(x=220, y=5)

        if note_id is None:
            self.save_note()

    def start_move(self, event):
        self.window.x = event.x
        self.window.y = event.y

    def on_move(self, event):
        x = self.window.winfo_x() + (event.x - self.window.x)
        y = self.window.winfo_y() + (event.y - self.window.y)
        self.window.geometry(f"+{x}+{y}")
        self.x, self.y = x, y
        self.update_position()

    def resize_note(self, event):
        self.width, self.height = self.window.winfo_width(), self.window.winfo_height()
        self.update_size()

    def toggle_pin(self):
        self.always_on_top = not self.always_on_top  # Toggle True/False
        self.window.attributes('-topmost', self.always_on_top)
        self.update_pin_status()

    def change_color(self):
        new_color = colorchooser.askcolor(title="Choose a color")[1]
        if new_color:
            self.color = new_color
            self.window.configure(bg=self.color)
            self.text_area.configure(bg=self.color)
            self.update_color()

    def save_note(self):
        content = self.text_area.get("1.0", tk.END).strip()
        if not content:
            return  # Prevent saving empty notes

        # Save note with current date and time as part of the filename
        current_time = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
        note = {
            "content": content,
            "color": self.color,
            "x": self.x,
            "y": self.y,
            "width": self.width,
            "height": self.height,
            "always_on_top": self.always_on_top,
            "timestamp": current_time  # Save the timestamp
        }

        if self.note_id is None:  # If new note, insert into DB
            result = notes_collection.insert_one(note)
            self.note_id = str(result.inserted_id)  # Convert to string for future reference
        else:  # If already exists, update it
            notes_collection.update_one({"_id": ObjectId(self.note_id)}, {"$set": note})

    def update_position(self):
        if self.note_id:
            notes_collection.update_one({"_id": ObjectId(self.note_id)}, {"$set": {"x": self.x, "y": self.y}})

    def update_size(self):
        if self.note_id:
            notes_collection.update_one({"_id": ObjectId(self.note_id)}, {"$set": {"width": self.width, "height": self.height}})

    def update_color(self):
        if self.note_id:
            notes_collection.update_one({"_id": ObjectId(self.note_id)}, {"$set": {"color": self.color}})

    def update_pin_status(self):
        if self.note_id:
            notes_collection.update_one({"_id": ObjectId(self.note_id)}, {"$set": {"always_on_top": self.always_on_top}})

    def auto_save(self, event=None):
        if self.note_id:
            content = self.text_area.get("1.0", tk.END).strip()
            notes_collection.update_one({"_id": ObjectId(self.note_id)}, {"$set": {"content": content}})

    def delete_note(self):
        if self.note_id:
            notes_collection.delete_one({"_id": ObjectId(self.note_id)}) 
        self.window.destroy()

def load_notes():
    for note in notes_collection.find():
        StickyNote(
            root, 
            note_id=str(note["_id"]), 
            content=note["content"], 
            color=note["color"], 
            x=note["x"], 
            y=note["y"], 
            width=note["width"], 
            height=note["height"], 
            always_on_top=note["always_on_top"]
        )

def new_note():
    StickyNote(root)

def view_saved_notes():
    saved_notes_window = tk.Toplevel(root)
    saved_notes_window.geometry("300x300")
    saved_notes_window.title("Saved Notes")

    def open_note(note_id):
        note = notes_collection.find_one({"_id": ObjectId(note_id)})
        if note:
            StickyNote(
                saved_notes_window, 
                note_id=str(note["_id"]), 
                content=note["content"], 
                color=note["color"], 
                x=note["x"], 
                y=note["y"], 
                width=note["width"], 
                height=note["height"], 
                always_on_top=note["always_on_top"]
            )

    def delete_note(note_id):
        notes_collection.delete_one({"_id": ObjectId(note_id)})
        for widget in saved_notes_window.winfo_children():
            widget.destroy()
        load_saved_notes()

    def load_saved_notes():
        for widget in saved_notes_window.winfo_children():
            widget.destroy()  # Remove previous widgets

        notes = notes_collection.find().sort("timestamp", -1)  # Sort by timestamp (latest first)
        for note in notes:
            note_button = tk.Button(saved_notes_window, text=note["timestamp"], command=lambda note_id=str(note["_id"]): open_note(note_id))
            note_button.pack(fill="x", pady=5)
            delete_button = tk.Button(saved_notes_window, text="Delete", command=lambda note_id=str(note["_id"]): delete_note(note_id))
            delete_button.pack(fill="x", pady=5)

    load_saved_notes()

root = tk.Tk()
root.withdraw()  # Hide main window

# Show menu to create new notes
menu = tk.Toplevel(root)
menu.geometry("200x150+50+50")
menu.title("Sticky Notes")

new_note_button = tk.Button(menu, text="New Sticky Note", command=new_note, font=("Arial", 12), bg="yellow", fg="black")
new_note_button.pack(expand=True, fill="both")

view_saved_notes_button = tk.Button(menu, text="View Saved Notes", command=view_saved_notes, font=("Arial", 12), bg="lightblue", fg="black")
view_saved_notes_button.pack(expand=True, fill="both")

load_notes()
root.mainloop()
