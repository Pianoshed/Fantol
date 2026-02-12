from flask import Flask, render_template, request, redirect, flash, url_for, session
from flask_mail import Mail, Message
from flask import jsonify
from werkzeug.utils import secure_filename
from flask import send_from_directory
import sqlite3
import os

UPLOAD_FOLDER = 'static/images'
ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'gif'}

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

app = Flask(__name__)
app.secret_key = "fantol_secret_key"
app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER

# Hardcoded admin credentials (for simplicity)
ADMIN_USERNAME = "admin"
ADMIN_PASSWORD = "Fantol123"

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.',1)[1].lower() in ALLOWED_EXTENSIONS

# Email config (Gmail example)
app.config['MAIL_SERVER'] = 'smtp.gmail.com'
app.config['MAIL_PORT'] = 587
app.config['MAIL_USE_TLS'] = True
app.config['MAIL_USERNAME'] = 'your_email@gmail.com'
app.config['MAIL_PASSWORD'] = 'your_app_password'

mail = Mail(app)

def save_message(name, email, message):
    conn = sqlite3.connect("messages.db")
    c = conn.cursor()
    c.execute("""
        CREATE TABLE IF NOT EXISTS messages (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT,
            email TEXT,
            message TEXT
        )
    """)
    c.execute("INSERT INTO messages (name, email, message) VALUES (?,?,?)",
              (name, email, message))
    conn.commit()
    conn.close()

# Login page
@app.route("/login", methods=["GET","POST"])
def login():
    if request.method == "POST":
        username = request.form["username"]
        password = request.form["password"]

        if username == ADMIN_USERNAME and password == ADMIN_PASSWORD:
            session["admin_logged_in"] = True
            return redirect(url_for("admin_upload"))
        else:
            flash("Invalid username or password", "error")
            return redirect(url_for("login"))

    return render_template("login.html")


@app.route("/admin/delete/<int:design_id>", methods=["POST"])
def delete_design(design_id):
    if not session.get("admin_logged_in"):
        flash("Please log in first")
        return redirect(url_for("login"))

    # Connect to DB
    conn = sqlite3.connect("gallery.db")
    c = conn.cursor()

    # Get the image path first
    c.execute("SELECT image_url FROM designs WHERE id=?", (design_id,))
    row = c.fetchone()

    if row:
        image_url = row[0]  # e.g., /static/images/filename.png
        # Convert URL to file path
        image_path = image_url.lstrip("/")  # removes leading slash
        if os.path.exists(image_path):
            os.remove(image_path)  # delete file
        # Delete DB entry
        c.execute("DELETE FROM designs WHERE id=?", (design_id,))
        conn.commit()
        flash("Design deleted successfully!")
    else:
        flash("Design not found!")

    conn.close()
    return redirect(url_for("admin_upload"))

# Logout route
@app.route("/logout")
def logout():
    session.pop("admin_logged_in", None)
    flash("Logged out successfully", "success")
    return redirect(url_for("login"))


# Protect admin page
@app.route("/admin/upload", methods=["GET", "POST"])
def admin_upload():
    if not session.get("admin_logged_in"):
        flash("Please log in first", "error")
        return redirect(url_for("login"))

    if request.method == "POST":
        title = request.form.get('title')
        category = request.form.get('category')
        file = request.files.get('image')

        if file and allowed_file(file.filename):
            filename = secure_filename(file.filename)
            os.makedirs('static/images', exist_ok=True)

            # Optional: rename file if it already exists to avoid overwrite
            filepath = os.path.join('static/images', filename)
            counter = 1
            base, ext = os.path.splitext(filename)
            while os.path.exists(filepath):
                filename = f"{base}_{counter}{ext}"
                filepath = os.path.join('static/images', filename)
                counter += 1

            file.save(filepath)

            # Insert into gallery database
            conn = sqlite3.connect("gallery.db")
            c = conn.cursor()
            c.execute(
                "INSERT INTO designs (title, image_url, category) VALUES (?,?,?)",
                (title, f"/static/images/{filename}", category)
            )
            conn.commit()
            conn.close()

            flash("Design uploaded successfully!", "success")
            return redirect(url_for('admin_upload'))
        else:
            flash("Invalid file type!", "error")
            return redirect(url_for('admin_upload'))

    # GET request: fetch messages
    conn = sqlite3.connect("messages.db")
    c = conn.cursor()
    c.execute("SELECT * FROM messages ORDER BY id DESC")
    messages = c.fetchall()
    conn.close()

    # Fetch uploaded designs
    conn = sqlite3.connect("gallery.db")
    c = conn.cursor()
    c.execute("SELECT * FROM designs ORDER BY id DESC")
    designs = c.fetchall()
    conn.close()

    return render_template("admin.html", messages=messages, designs=designs)

@app.route("/", methods=["GET", "POST"])
def index():
    # Handle contact form submission
    if request.method == "POST":
        name = request.form['name']
        email = request.form['email']
        message = request.form['message']

        save_message(name, email, message)

        msg = Message(
            subject="New Contact Message - Fantol Stitches",
            sender=email,
            recipients=["your_email@gmail.com"],
            body=f"Name: {name}\nEmail: {email}\n\nMessage:\n{message}"
        )
        mail.send(msg)

        flash("Message sent successfully!", "success")
        return redirect(url_for("index"))

    # GET request: fetch uploaded designs
    conn = sqlite3.connect("gallery.db")
    c = conn.cursor()
    c.execute("SELECT * FROM designs ORDER BY id DESC LIMIT 10")  # Limit 10
    designs = c.fetchall()
    conn.close()

    return render_template("index.html", designs=designs)


@app.route("/admin")
def admin():
    if not session.get("admin_logged_in"):
        flash("Please log in first", "error")
        return redirect(url_for("login"))

    # Fetch contact messages
    conn = sqlite3.connect("messages.db")
    c = conn.cursor()
    c.execute("SELECT * FROM messages ORDER BY id DESC")
    messages = c.fetchall()
    conn.close()

    # Fetch uploaded designs
    conn = sqlite3.connect("gallery.db")
    c = conn.cursor()
    c.execute("SELECT * FROM designs ORDER BY id DESC")
    designs = c.fetchall()
    conn.close()

    return render_template("admin.html", messages=messages, designs=designs)


@app.route("/book", methods=["POST"])
def book():
    name = request.form['name']
    date = request.form['date']
    time = request.form['time']

    conn = sqlite3.connect("messages.db")
    c = conn.cursor()
    c.execute("""
        CREATE TABLE IF NOT EXISTS bookings (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT,
            date TEXT,
            time TEXT
        )
    """)
    c.execute("INSERT INTO bookings (name,date,time) VALUES (?,?,?)",
              (name, date, time))
    conn.commit()
    conn.close()

    flash("Booking successful! We will contact you.", "success")
    return redirect(url_for("index"))

def get_designs(category=None, offset=0, limit=8):
    conn = sqlite3.connect("gallery.db")
    c = conn.cursor()
    if category and category.lower() != "all":
        c.execute("SELECT * FROM designs WHERE category=? LIMIT ? OFFSET ?", (category, limit, offset))
    else:
        c.execute("SELECT * FROM designs LIMIT ? OFFSET ?", (limit, offset))
    designs = c.fetchall()
    conn.close()
    return designs


@app.route("/designs")
def designs():
    # Get category from query string, default to "All"
    category = request.args.get("category", "All")

    conn = sqlite3.connect("gallery.db")
    c = conn.cursor()

    if category == "All":
        c.execute("SELECT * FROM designs ORDER BY id DESC")
    else:
        c.execute("SELECT * FROM designs WHERE category=? ORDER BY id DESC", (category,))

    designs = c.fetchall()
    conn.close()

    return render_template("designs.html", designs=designs, selected_category=category)

@app.route("/load_more")
@app.route("/load_more")
def load_more():
    try:
        offset = int(request.args.get("offset", 0))
        category = request.args.get("category", "All")

        conn = sqlite3.connect("gallery.db")
        c = conn.cursor()

        if category == "All":
            c.execute("SELECT title, image_url, category FROM designs LIMIT 6 OFFSET ?", (offset,))
        else:
            c.execute("SELECT title, image_url, category FROM designs WHERE category=? LIMIT 6 OFFSET ?", (category, offset))

        rows = c.fetchall()
        conn.close()

        # Convert to list of dicts for JSON
        designs = [{"title": r[0], "image_url": r[1], "category": r[2]} for r in rows]
        return jsonify(designs)

    except Exception as e:
        print("Error in /load_more:", e)
        return jsonify({"error": str(e)}), 500


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=True)
