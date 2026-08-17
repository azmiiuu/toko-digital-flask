
from flask import Flask, render_template, request, redirect, url_for, session, flash
import sqlite3
from werkzeug.security import generate_password_hash, check_password_hash

app = Flask(__name__)

app.secret_key = "rahasia_toko_digital"

from database import db

app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///toko.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

db.init_app(app)

with app.app_context():
    db.create_all()

# Ganti dengan teks acak yang panjang sebelum website dipakai online
app.secret_key = "GANTI_DENGAN_SECRET_KEY_RAHASIA"


DATABASE = "database.db"


def get_db():
    conn = sqlite3.connect(DATABASE)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = get_db()

    conn.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            username TEXT UNIQUE NOT NULL,
            email TEXT UNIQUE NOT NULL,
            password TEXT NOT NULL
        )
    """)

    conn.execute("""
        CREATE TABLE IF NOT EXISTS products (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            category TEXT NOT NULL,
            price INTEGER NOT NULL,
            description TEXT,
            image TEXT
        )
    """)

    conn.execute("""
        CREATE TABLE IF NOT EXISTS orders (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            product_id INTEGER NOT NULL,
            price INTEGER NOT NULL,
            status TEXT DEFAULT 'pending',
            FOREIGN KEY(user_id) REFERENCES users(id),
            FOREIGN KEY(product_id) REFERENCES products(id)
        )
    """)

    # Produk contoh
    jumlah_produk = conn.execute(
        "SELECT COUNT(*) FROM products"
    ).fetchone()[0]

    if jumlah_produk == 0:
        conn.execute(
            """
            INSERT INTO products
            (name, category, price, description, image)
            VALUES (?, ?, ?, ?, ?)
            """,
            (
                "Produk Basic",
                "Digital",
                10000,
                "Produk contoh pertama.",
                "basic.jpg"
            )
        )

        conn.execute(
            """
            INSERT INTO products
            (name, category, price, description, image)
            VALUES (?, ?, ?, ?, ?)
            """,
            (
                "Produk Pro",
                "Digital",
                25000,
                "Produk contoh kedua.",
                "pro.jpg"
            )
        )

    conn.commit()
    conn.close()


@app.route("/")
def index():

    conn = get_db()

    products = conn.execute(
        "SELECT * FROM products ORDER BY id DESC"
    ).fetchall()

    conn.close()

    return render_template(
        "index.html",
        products=products
    )


@app.route("/product/<int:product_id>")
def product_detail(product_id):

    conn = get_db()

    product = conn.execute(
        """
        SELECT *
        FROM products
        WHERE id = ?
        """,
        (product_id,)
    ).fetchone()

    conn.close()

    return render_template(
        "detail.html",
        product=product
    )

@app.route('/cart/add/<int:product_id>')
def add_cart(product_id):

    if 'cart' not in session:
        session['cart'] = []


    cart = session['cart']


    cart.append(product_id)


    session['cart'] = cart


    return redirect(url_for('cart')
   )

@app.route('/cart')
def cart():

    if 'cart' not in session:
        session['cart'] = []

    cart_ids = session['cart']

    products = []

    conn = get_db()

    for product_id in cart_ids:
        product = conn.execute(
            """
            SELECT *
            FROM products
            WHERE id = ?
            """,
            (product_id,)
        ).fetchone()

        if product:
            products.append(product)

    conn.close()

    return render_template(
        "cart.html",
        products=products
    )

@app.route('/checkout')
def checkout():

    if 'cart' not in session:
        session['cart'] = []

    cart_ids = session['cart']

    products = []

    conn = get_db()

    total = 0

    for product_id in cart_ids:

        product = conn.execute(
            """
            SELECT *
            FROM products
            WHERE id = ?
            """,
            (product_id,)
        ).fetchone()

        if product:
            products.append(product)
            total += product['price']


    conn.close()


    return render_template(
        "checkout.html",
        products=products,
        total=total
    )

@app.route("/pay", methods=["POST"])
def pay():

    cart = session.get("cart", [])

    conn = get_db()

    for product_id in cart:

        product = conn.execute(
            """
            SELECT *
            FROM products
            WHERE id = ?
            """,
            (product_id,)
        ).fetchone()


        conn.execute(
            """
            INSERT INTO orders
            (user_id, product_id, price, status)
            VALUES (?, ?, ?, ?)
            """,
            (
                session["user_id"],
                product["id"],
                product["price"],
                "paid"
            )
        )


    conn.commit()
    conn.close()

    session["cart"] = []

    return "Pembayaran Berhasil"

@app.route("/orders")
def orders():

    user_id = session["user_id"]

    conn = get_db()

    orders = conn.execute(
        """
        SELECT 
            orders.id,
            products.name,
            products.price,
            orders.status
        FROM orders
        JOIN products 
        ON orders.product_id = products.id
        WHERE orders.user_id = ?
        """,
        (user_id,)
    ).fetchall()

    conn.close()

    return render_template(
        "orders.html",
        orders=orders
    )

@app.route("/admin/products")
def admin_products():

    conn = get_db()

    products = conn.execute(
        """
        SELECT *
        FROM products
        ORDER BY id DESC
        """
    ).fetchall()

    conn.close()

    return render_template(
        "admin_products.html",
        products=products
    )

@app.route("/admin/products/add", methods=["GET","POST"])
def add_product():

    if request.method == "POST":

        name = request.form["name"]
        category = request.form["category"]
        price = request.form["price"]
        description = request.form["description"]
        image_file = request.files["image"]

        image = image_file.filename

        image_file.save(
        "static/images/" + image
    )


        conn = get_db()

        conn.execute(
            """
            INSERT INTO products
            (name, category, price, description, image)
            VALUES (?, ?, ?, ?, ?)
            """,
            (
                name,
                category,
                price,
                description,
                image
            )
        )

        conn.commit()
        conn.close()


        return redirect(
            url_for("admin_products")
        )


    return render_template(
        "add_product.html"
    )

@app.route("/admin/products/edit/<int:id>", methods=["GET","POST"])
def edit_product(id):

    conn = get_db()

    product = conn.execute(
        """
        SELECT *
        FROM products
        WHERE id = ?
        """,
        (id,)
    ).fetchone()


    if request.method == "POST":

        name = request.form["name"]
        category = request.form["category"]
        price = request.form["price"]
        description = request.form["description"]


        conn.execute(
            """
            UPDATE products
            SET name = ?,
                category = ?,
                price = ?,
                description = ?
            WHERE id = ?
            """,
            (
                name,
                category,
                price,
                description,
                id
            )
        )


        conn.commit()
        conn.close()


        return redirect(
            url_for("admin_products")
        )


    conn.close()


    return render_template(
        "edit_product.html",
        product=product
    )

@app.route("/admin/products/delete/<int:id>")
def delete_product(id):

    conn = get_db()

    conn.execute(
        """
        DELETE FROM products
        WHERE id = ?
        """,
        (id,)
    )

    conn.commit()
    conn.close()


    return redirect(
        url_for("admin_products")
    )

@app.route("/dashboard")
def dashboard():

    if "user_id" not in session:

        return redirect(
            url_for("login")
        )

    conn = get_db()

    user = conn.execute(
        """
        SELECT *
        FROM users
        WHERE id = ?
        """,
        (session["user_id"],)
    ).fetchone()

    orders = conn.execute(
        """
        SELECT
            orders.id,
            products.name,
            products.image,
            orders.price,
            orders.status
        FROM orders

        JOIN products
        ON products.id = orders.product_id

        WHERE orders.user_id = ?

        ORDER BY orders.id DESC
        """,
        (session["user_id"],)
    ).fetchall()

    conn.close()

    return render_template(
        "dashboard.html",
        user=user,
        orders=orders
    )


@app.route("/buy/<int:product_id>", methods=["POST"])
def buy(product_id):

    if "user_id" not in session:

        return redirect(
            url_for("login")
        )

    conn = get_db()

    product = conn.execute(
        """
        SELECT *
        FROM products
        WHERE id = ?
        """,
        (product_id,)
    ).fetchone()

    if product:

        conn.execute(
            """
            INSERT INTO orders
            (user_id, product_id, price, status)
            VALUES (?, ?, ?, ?)
            """,
            (
                session["user_id"],
                product["id"],
                product["price"],
                "pending"
            )
        )

        conn.commit()

    conn.close()

    flash("Pesanan berhasil dibuat.")

    return redirect(
        url_for("dashboard")
    )

@app.route("/register", methods=["GET","POST"])
def register():

    if request.method == "POST":

        name = request.form["name"]
        username = request.form["username"]
        email = request.form["email"]
        password = request.form["password"]

        conn = get_db()

        conn.execute(
            """
            INSERT INTO users
            (name, username, email, password)
            VALUES (?, ?, ?, ?)
            """,
            (
                name,
                username,
                email,
                password
            )
        )

        conn.commit()
        conn.close()

        return redirect(url_for("login"))


    return render_template("register.html")

@app.route("/login", methods=["GET","POST"])
def login():

    if request.method == "POST":

        username = request.form["username"]
        password = request.form["password"]

        conn = get_db()

        user = conn.execute(
            """
            SELECT * FROM users
            WHERE username=? AND password=?
            """,
            (
                username,
                password
            )
        ).fetchone()

        conn.close()


        if user:

            session["user_id"] = user["id"]
            session["username"] = user["username"]

            return redirect(url_for("index"))

        else:

            return "Username atau password salah"


    return render_template("login.html")

@app.route("/logout")
def logout():

    session.clear()

    return redirect(url_for("index"))


if __name__ == "__main__":

    init_db()

    print("==============================")
    print("TOKO DIGITAL")
    print("==============================")
    print("Website:")
    print("http://127.0.0.1:5000")
    print("==============================")


    app.run(
        host="0.0.0.0",
        port=5000,
        debug=True
    )