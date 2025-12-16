from flask import Flask, redirect, render_template, request, session
from flask_session import Session
from werkzeug.security import check_password_hash, generate_password_hash
from helpers import apology, login_required, usd
import os
import sqlite3


# Configure application
app = Flask(__name__)

# Configure session to use filesystem (instead of signed cookies)
app.config["SESSION_PERMANENT"] = False
app.config["SESSION_TYPE"] = "filesystem"
Session(app)


# Custom filter
app.jinja_env.filters["usd"] = usd


@app.after_request
def after_request(response):
    """Ensure responses aren't cached"""
    response.headers["Cache-Control"] = "no-cache, no-store, must-revalidate"
    response.headers["Expires"] = 0
    response.headers["Pragma"] = "no-cache"
    return response


@app.route("/")
@login_required
def index():

    with sqlite3.connect("makhzoon.db") as db:
        cr = db.cursor()

        cr.execute("SELECT username FROM users WHERE id = ?", (session["user_id"],))
        name = cr.fetchall()
        cr.execute(
            """ SELECT p.name, p.price,
                IFNULL(SUM(CASE WHEN m.type = 'in' THEN m.quantity ELSE -m.quantity END), 0) AS quantity
                FROM products p
                LEFT JOIN movement m
                ON p.id = m.product_id AND m.user_id = ?
                WHERE p.user_id = ?
                GROUP BY p.id, p.name, p.price
                LIMIT 4
                """,
            (session["user_id"], session["user_id"]),
        )

        products = cr.fetchall()

    return render_template("index.html", products=products, name=name[0][0])


@app.route("/login", methods=["GET", "POST"])
def login():
    """Log The User In"""

    # Clear the session
    session.clear()

    if request.method == "POST":

        email = request.form.get("email").lower().strip()
        password = request.form.get("password")

        # Confirm input
        if not email or not password:
            return apology("missing information", 403)

        # Ensure email and password existance
        with sqlite3.connect("makhzoon.db") as db:
            cr = db.cursor()

            cr.execute("SELECT * FROM users WHERE email = ?", (email,))
            rows = cr.fetchone()

            # Confirm email is exist
            if rows == None:
                return apology("Email does not exist")

            # Check password
            if not check_password_hash(rows[3], request.form.get("password")):
                return apology("Incorrect password")
            # Remember which user has loged in
            session["user_id"] = rows[0]

        return redirect("/")
    return render_template("login.html")


@app.route("/register", methods=["GET", "POST"])
def register():
    """Register New User"""

    # Clear session
    session.clear()

    if request.method == "POST":

        username = request.form.get("username").strip().capitalize()
        email = request.form.get("email").strip().lower()
        password = request.form.get("password")
        confirm = request.form.get("confirmation")

        # Confirm input
        if not username or not email or not password or not confirm:
            return apology("missing information")
        # Confirm password matching
        if password != confirm:
            return apology("password not match")

        # Ensure user not taken
        try:
            # Connecting the data base and create cursor
            with sqlite3.connect("makhzoon.db") as db:
                cr = db.cursor()

                # Insert the new User to data base
                cr.execute(
                    "INSERT INTO users (username, email, hash) VALUES(?, ?, ?)",
                    (username, email, generate_password_hash(password)),
                )

                # Store the userID in session
                session["user_id"] = cr.lastrowid

        except sqlite3.IntegrityError:
            return apology("user taken", 403)

        return redirect("/")

    return render_template("register.html")


@app.route("/logout")
def logout():
    """Log user out"""

    # Forget any user
    session.clear()

    # redirect user to log in form
    return redirect("/")


@app.route("/add", methods=["GET", "POST"])
@login_required
def add():
    """Allow usre to add new product"""

    # If user using post method
    if request.method == "POST":
        # Get product name
        product_name = request.form.get("name").strip().capitalize()
        # Get quantity
        try:
            quantity = int(request.form.get("quantity"))
            if quantity <= 0:
                return apology("quantity must be positive number")
        except:
            return apology("Invalid quantity")
        # Get price
        try:
            price = float(request.form.get("price"))
            if price <= 0:
                return apology("Price must be positive number")
        except:
            return apology("Invalid price input")
        # Minimum quntity to remiend the user
        try:
            minimum = int(request.form.get("minimum"))
        except:
            minimum = 0
        # Name and phone number of supplier
        supplier = request.form.get("supplier").strip().capitalize()
        phone = request.form.get("phone").strip()

        # Ensure product name does not exist
        try:
            with sqlite3.connect("makhzoon.db") as db:
                cr = db.cursor()

                # Insert product to the products table in database
                cr.execute(
                    "INSERT INTO products (user_id, name, price, minimum) VALUES(?, ?, ?, ?)",
                    (session["user_id"], product_name, price, minimum),
                )

                # Get the ID of last inserted product
                product_id = cr.lastrowid

                # Insert the supplier to database
                cr.execute(
                    "INSERT INTO parties (user_id, product_id,  name, phone) VALUES(?, ?, ?, ?)",
                    (session["user_id"], product_id, supplier, phone),
                )

                client_id = cr.lastrowid

                # Insert quantity to the movement table in database
                cr.execute(
                    "INSERT INTO movement (product_id, user_id, type, quantity, client_id) VALUES(?, ?, ?, ?, ?)",
                    (product_id, session["user_id"], "in", quantity, client_id),
                )

        except sqlite3.IntegrityError:
            return apology("Product is already exist")

        # Redirect user to adding page
        return redirect("/")

    return render_template("add.html")


@app.route("/stockin", methods=["GET", "POST"])
@login_required
def stockin():
    """Let user to add more stock of product"""
    products = []

    # If method == post
    if request.method == "POST":

        product_id = request.form.get("product_id")
        try:
            quantity = int(request.form.get("quantity"))
            if quantity <= 0:
                return apology("quantity must be positive number")
        except:
            return apology("Invalid quantity")

        if not product_id:
            return apology("Product missing")
        try:
            client = request.form.get("client")
        except:
            return apology("Missing supplier name")
        phone = request.form.get("phone")
        # Insert the stock to the movement table
        with sqlite3.connect("makhzoon.db") as db:
            cr = db.cursor()

            cr.execute(
                "SELECT id FROM products WHERE id = ? AND user_id = ?",
                (product_id, session["user_id"]),
            )
            product = cr.fetchone()
            if not product:
                return apology("Invalid product")

            cr.execute(
                "INSERT INTO parties (user_id, product_id, name, phone) VALUES (?, ?, ?, ?)",
                (session["user_id"], product_id, client, phone),
            )

            client_id = cr.lastrowid

            cr.execute(
                "INSERT INTO movement (product_id, user_id, type, quantity, client_id) VALUES(?, ?, ?, ?, ?)",
                (product_id, session["user_id"], "in", quantity, client_id),
            )
        return redirect("/")

    # If method == get
    # connect to the database
    with sqlite3.connect("makhzoon.db") as db:
        cr = db.cursor()
        cr.execute(
            "SELECT id, name FROM products WHERE user_id = ?", (session["user_id"],)
        )
        products = cr.fetchall()

    # Send user's existing products to the page
    return render_template("stockin.html", products=products)


@app.route("/stockout", methods=["GET", "POST"])
@login_required
def stockout():

    if request.method == "POST":

        # stay safe from dublication
        if request.form.get("token") != session.get("stockout_token"):
            return apology("Duplicate submission")

        session.pop("stockout_token", None)

        # Input validation
        product_id = request.form.get("product_id")
        if not product_id:
            return apology("Product missing")
        try:
            quantity = int(request.form.get("quantity"))
            if quantity <= 0:
                return apology("quantity must be positive number")
        except:
            return apology("Invalid quantity")
        try:
            price = float(request.form.get("price"))
            if price <= 0:
                return apology("Price must be positive number")
        except:
            return apology("Invalid pirce")

        client = request.form.get("client").strip().capitalize()
        phone = request.form.get("phone").strip()

        # Insert into movement table
        with sqlite3.connect("makhzoon.db") as db:
            cr = db.cursor()

            cr.execute(
                "SELECT id FROM products WHERE id = ? AND user_id = ?",
                (product_id, session["user_id"]),
            )
            product = cr.fetchone()
            if not product:
                return apology("Invalid product")

            cr.execute(
                "INSERT  INTO parties (user_id, product_id, name, phone) VALUES (?, ?, ?, ?)",
                (session["user_id"], product_id, client, phone),
            )
            client_id = cr.lastrowid

            cr.execute(
                "INSERT INTO movement (product_id, user_id, type, quantity, price, client_id) VALUES(?, ?, ?, ?, ?, ?)",
                (product_id, session["user_id"], "out", quantity, price, client_id),
            )

        return redirect("/")

    # If method == get
    # connect to the database
    with sqlite3.connect("makhzoon.db") as db:
        cr = db.cursor()
        cr.execute(
            "SELECT id, name FROM products WHERE user_id = ?", (session["user_id"],)
        )
        products = cr.fetchall()

    # stay safe from dublication
    session["stockout_token"] = os.urandom(16).hex()

    # Send user's existing products to the page
    return render_template("stockout.html", products=products)


@app.route("/products")
@login_required
def products():
    """Show the user all of his products and other data"""

    # Show all the products, prices, quantity, total value
    with sqlite3.connect("makhzoon.db") as db:
        cr = db.cursor()

        cr.execute(
            """ SELECT p.name, p.price,
                IFNULL(SUM(CASE WHEN m.type = 'in' THEN m.quantity ELSE -m.quantity END), 0) AS quantity,
                p.price * IFNULL(SUM(CASE WHEN m.type = 'in' THEN m.quantity ELSE -m.quantity END), 0) AS total_price
                FROM products p
                LEFT JOIN movement m
                ON p.id = m.product_id AND m.user_id = ?
                WHERE p.user_id = ?
                GROUP BY p.id, p.name, p.price
                """,
            (session["user_id"], session["user_id"]),
        )

        products = cr.fetchall()

    entire_value = 0
    for product in products:
        entire_value += product[1] * product[2]

    return render_template(
        "products.html", products=products, entire_value=entire_value
    )
    # The ability to delete products from the database


@app.route("/reports")
@login_required
def reports():

    with sqlite3.connect("makhzoon.db") as db:
        cr = db.cursor()

        cr.execute(
            """
        SELECT
            p.name,     
            p.price,    
            m.quantity, 
            m.type,     
            m.timestamp,
            m.price,    
            pa.name     
        FROM movement m
        JOIN products p
            ON p.id = m.product_id
        LEFT JOIN parties pa
            ON pa.id = m.client_id
        WHERE p.user_id = ?
        ORDER BY m.timestamp DESC
        """,
            (session["user_id"],),
        )
        products = cr.fetchall()

    return render_template("reports.html", products=products)
