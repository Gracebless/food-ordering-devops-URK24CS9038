
import os
from flask import Flask, render_template, request, redirect, url_for, session, flash
import sqlite3
from werkzeug.security import generate_password_hash, check_password_hash
from functools import wraps

app = Flask(__name__)
app.secret_key = "food_ordering_secret_key"

DATABASE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "food_ordering.db")


# DATABASE CONNECTION
def get_db():
    conn = sqlite3.connect(DATABASE)
    conn.row_factory = sqlite3.Row
    return conn

    


# CREATE DATABASE TABLES AND SAMPLE DATA
def init_db():
    conn = get_db()
    cur = conn.cursor()

    cur.executescript("""
    CREATE TABLE IF NOT EXISTS users (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL,
        email TEXT UNIQUE NOT NULL,
        password TEXT NOT NULL,
        role TEXT DEFAULT 'customer'
    );

    CREATE TABLE IF NOT EXISTS restaurants (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL,
        location TEXT,
        cuisine TEXT,
        rating REAL DEFAULT 0
    );

    CREATE TABLE IF NOT EXISTS menu_items (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        restaurant_id INTEGER,
        name TEXT NOT NULL,
        description TEXT,
        price REAL NOT NULL,
        available INTEGER DEFAULT 1
    );

    CREATE TABLE IF NOT EXISTS cart (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER,
        item_id INTEGER,
        quantity INTEGER DEFAULT 1
    );

    CREATE TABLE IF NOT EXISTS orders (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER,
        total REAL,
        address TEXT,
        status TEXT DEFAULT 'Received'
    );

    CREATE TABLE IF NOT EXISTS order_items (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        order_id INTEGER,
        item_id INTEGER,
        quantity INTEGER,
        price REAL
    );

    CREATE TABLE IF NOT EXISTS payments (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        order_id INTEGER,
        method TEXT,
        status TEXT
    );

    CREATE TABLE IF NOT EXISTS deliveries (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        order_id INTEGER,
        partner_name TEXT,
        status TEXT DEFAULT 'Pending'
    );

    CREATE TABLE IF NOT EXISTS reviews (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER,
        restaurant_id INTEGER,
        rating INTEGER,
        comment TEXT
    );
    """)

    count = cur.execute("SELECT COUNT(*) FROM restaurants").fetchone()[0]

    if count == 0:
        restaurants = [
            ("Spice Garden", "Coimbatore", "Indian", 4.5),
            ("Pizza Corner", "Coimbatore", "Italian", 4.2),
            ("Burger House", "Coimbatore", "Fast Food", 4.0)
        ]
        cur.executemany(
            "INSERT INTO restaurants (name, location, cuisine, rating) VALUES (?, ?, ?, ?)",
            restaurants
        )

        menu = [
            (1, "Chicken Biryani", "Delicious Indian biryani", 180),
            (1, "Paneer Butter Masala", "Creamy paneer curry", 150),
            (2, "Margherita Pizza", "Classic cheese pizza", 200),
            (2, "Farmhouse Pizza", "Vegetable loaded pizza", 250),
            (3, "Veg Burger", "Fresh vegetable burger", 100),
            (3, "Chicken Burger", "Grilled chicken burger", 140)
        ]
        cur.executemany(
            "INSERT INTO menu_items (restaurant_id, name, description, price) VALUES (?, ?, ?, ?)",
            menu
        )

    conn.commit()
    conn.close()


# LOGIN REQUIRED
def login_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if "user_id" not in session:
            flash("Please log in first.")
            return redirect(url_for("login"))
        return f(*args, **kwargs)
    return decorated


# HOME PAGE
@app.route("/")
def home():
    return render_template("index.html")


# FEATURE 1: REGISTER
@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        name = request.form["name"]
        email = request.form["email"]
        password = generate_password_hash(request.form["password"])

        conn = get_db()
        try:
            conn.execute(
                "INSERT INTO users (name, email, password) VALUES (?, ?, ?)",
                (name, email, password)
            )
            conn.commit()
            flash("Registration successful. Please log in.")
            return redirect(url_for("login"))
        except sqlite3.IntegrityError:
            flash("Email already registered.")
        finally:
            conn.close()

    return render_template("register.html")


# FEATURE 1: LOGIN
@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = request.form["email"]
        password = request.form["password"]

        conn = get_db()
        user = conn.execute(
            "SELECT * FROM users WHERE email = ?", (email,)
        ).fetchone()
        conn.close()

        if user and check_password_hash(user["password"], password):
            session["user_id"] = user["id"]
            session["name"] = user["name"]
            session["role"] = user["role"]
            return redirect(url_for("home"))

        flash("Invalid email or password.")

    return render_template("login.html")


@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("home"))


# FEATURE 2: RESTAURANT SEARCH
@app.route("/restaurants")
def restaurants():
    search = request.args.get("search", "")
    conn = get_db()
    data = conn.execute(
        "SELECT * FROM restaurants WHERE name LIKE ? OR cuisine LIKE ? OR location LIKE ?",
        (f"%{search}%", f"%{search}%", f"%{search}%")
    ).fetchall()
    conn.close()
    return render_template("restaurants.html", restaurants=data)


# FEATURE 3: FOOD MENU
@app.route("/menu/<int:restaurant_id>")
def menu(restaurant_id):
    conn = get_db()
    restaurant = conn.execute(
        "SELECT * FROM restaurants WHERE id = ?", (restaurant_id,)
    ).fetchone()
    items = conn.execute(
        "SELECT * FROM menu_items WHERE restaurant_id = ? AND available = 1",
        (restaurant_id,)
    ).fetchall()
    conn.close()
    return render_template("menu.html", restaurant=restaurant, items=items)


# FEATURE 4: ADD TO CART
@app.route("/add-to-cart/<int:item_id>")
@login_required
def add_to_cart(item_id):
    conn = get_db()
    existing = conn.execute(
        "SELECT * FROM cart WHERE user_id = ? AND item_id = ?",
        (session["user_id"], item_id)
    ).fetchone()

    if existing:
        conn.execute(
            "UPDATE cart SET quantity = quantity + 1 WHERE id = ?",
            (existing["id"],)
        )
    else:
        conn.execute(
            "INSERT INTO cart (user_id, item_id) VALUES (?, ?)",
            (session["user_id"], item_id)
        )

    conn.commit()
    conn.close()
    return redirect(url_for("view_cart"))


@app.route("/cart")
@login_required
def view_cart():
    conn = get_db()
    items = conn.execute("""
        SELECT cart.id, cart.quantity, menu_items.name,
        menu_items.price, (cart.quantity * menu_items.price) AS subtotal
        FROM cart JOIN menu_items ON cart.item_id = menu_items.id
        WHERE cart.user_id = ?
    """, (session["user_id"],)).fetchall()

    total = sum(item["subtotal"] for item in items)
    conn.close()
    return render_template("cart.html", items=items, total=total)


@app.route("/remove-cart/<int:cart_id>")
@login_required
def remove_cart(cart_id):
    conn = get_db()
    conn.execute(
        "DELETE FROM cart WHERE id = ? AND user_id = ?",
        (cart_id, session["user_id"])
    )
    conn.commit()
    conn.close()
    return redirect(url_for("view_cart"))


# FEATURE 5: PLACE ORDER
@app.route("/place-order", methods=["POST"])
@login_required
def place_order():
    address = request.form["address"]

    conn = get_db()
    items = conn.execute("""
        SELECT cart.item_id, cart.quantity, menu_items.price
        FROM cart JOIN menu_items ON cart.item_id = menu_items.id
        WHERE cart.user_id = ?
    """, (session["user_id"],)).fetchall()

    if not items:
        conn.close()
        flash("Your cart is empty.")
        return redirect(url_for("view_cart"))

    total = sum(item["quantity"] * item["price"] for item in items)

    cur = conn.execute(
        "INSERT INTO orders (user_id, total, address) VALUES (?, ?, ?)",
        (session["user_id"], total, address)
    )
    order_id = cur.lastrowid

    for item in items:
        conn.execute(
            "INSERT INTO order_items (order_id, item_id, quantity, price) VALUES (?, ?, ?, ?)",
            (order_id, item["item_id"], item["quantity"], item["price"])
        )

    conn.execute("DELETE FROM cart WHERE user_id = ?", (session["user_id"],))
    conn.execute(
        "INSERT INTO deliveries (order_id) VALUES (?)", (order_id,)
    )

    conn.commit()
    conn.close()
    return redirect(url_for("payment", order_id=order_id))


# FEATURE 6: DEMO PAYMENT
@app.route("/payment/<int:order_id>", methods=["GET", "POST"])
@login_required
def payment(order_id):
    conn = get_db()
    order = conn.execute(
        "SELECT * FROM orders WHERE id = ? AND user_id = ?",
        (order_id, session["user_id"])
    ).fetchone()

    if not order:
        conn.close()
        return "Order not found", 404

    if request.method == "POST":
        method = request.form["method"]
        status = "Paid (Demo)" if method == "Online" else "Cash on Delivery"

        conn.execute(
            "INSERT INTO payments (order_id, method, status) VALUES (?, ?, ?)",
            (order_id, method, status)
        )
        conn.commit()
        conn.close()
        return redirect(url_for("tracking", order_id=order_id))

    conn.close()
    return render_template("payment.html", order=order)


# FEATURE 7: ORDER TRACKING
@app.route("/tracking/<int:order_id>")
@login_required
def tracking(order_id):
    conn = get_db()
    order = conn.execute(
        "SELECT * FROM orders WHERE id = ? AND user_id = ?",
        (order_id, session["user_id"])
    ).fetchone()
    conn.close()

    if not order:
        return "Order not found", 404

    return render_template("tracking.html", order=order)


@app.route("/orders")
@login_required
def orders():
    conn = get_db()
    data = conn.execute(
        "SELECT * FROM orders WHERE user_id = ? ORDER BY id DESC",
        (session["user_id"],)
    ).fetchall()
    conn.close()
    return render_template("orders.html", orders=data)


# FEATURE 8: RATINGS
@app.route("/review/<int:restaurant_id>", methods=["POST"])
@login_required
def review(restaurant_id):
    rating = int(request.form["rating"])
    comment = request.form["comment"]

    if not 1 <= rating <= 5:
        return "Rating must be between 1 and 5", 400

    conn = get_db()
    conn.execute(
        "INSERT INTO reviews (user_id, restaurant_id, rating, comment) VALUES (?, ?, ?, ?)",
        (session["user_id"], restaurant_id, rating, comment)
    )
    conn.commit()
    conn.close()
    flash("Review submitted.")
    return redirect(url_for("restaurants"))


# FEATURE 8: ADMIN DASHBOARD
@app.route("/admin")
@login_required
def admin():
    if session.get("role") != "admin":
        return "Access denied", 403

    conn = get_db()
    users = conn.execute("SELECT COUNT(*) FROM users").fetchone()[0]
    restaurant_count = conn.execute("SELECT COUNT(*) FROM restaurants").fetchone()[0]
    order_count = conn.execute("SELECT COUNT(*) FROM orders").fetchone()[0]
    reviews = conn.execute("SELECT * FROM reviews ORDER BY id DESC").fetchall()
    conn.close()

    return render_template(
        "admin.html",
        users=users,
        restaurants=restaurant_count,
        orders=order_count,
        reviews=reviews
    )


# RUN APPLICATION

init_db()

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=True)
