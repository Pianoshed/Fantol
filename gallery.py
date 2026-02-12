# database.py
import sqlite3

conn = sqlite3.connect("gallery.db")
c = conn.cursor()

c.execute("""
CREATE TABLE IF NOT EXISTS designs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    title TEXT NOT NULL,
    image_url TEXT NOT NULL,
    category TEXT NOT NULL
)
""")

# Example insert (you can do this in Python shell or admin panel)
c.execute("INSERT INTO designs (title, image_url, category) VALUES (?,?,?)",
          ("Elegant Evening Gown",
           "https://images.unsplash.com/photo-1612817150315-16923cce52f5",
           "Women"))

conn.commit()
conn.close()
