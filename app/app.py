import datetime
import os
import time
from functools import wraps

import jwt
import psycopg2
import psycopg2.extras
from flask import Flask, g, jsonify, request
from werkzeug.security import check_password_hash, generate_password_hash

from observability import init_observability, security_event
from frontend import register_frontend

app = Flask(__name__)
init_observability(app)
register_frontend(app)

DATABASE_URL = os.environ["DATABASE_URL"]
ADMIN_PASSWORD = os.environ["ADMIN_PASSWORD"]
# FLAW F4: signing key hardcoded in the source code
JWT_SECRET = "q7Zt2LmX9vRb4KsW8nYc3HdF6pGjT1aE"

SCHEMA = """
CREATE TABLE IF NOT EXISTS users (
  id SERIAL PRIMARY KEY, username TEXT UNIQUE NOT NULL, password_hash TEXT NOT NULL,
  role TEXT NOT NULL, email TEXT, address TEXT);
CREATE TABLE IF NOT EXISTS products (
  id SERIAL PRIMARY KEY, name TEXT NOT NULL, category TEXT, price NUMERIC(10,2) NOT NULL);
CREATE TABLE IF NOT EXISTS orders (
  id SERIAL PRIMARY KEY, user_id INT REFERENCES users(id), product_id INT REFERENCES products(id),
  quantity INT NOT NULL, total NUMERIC(10,2) NOT NULL);
"""


# ---------- database ----------
def query(sql, params=None):
    if "db" not in g:
        g.db = psycopg2.connect(DATABASE_URL)
        g.db.autocommit = True
    with g.db.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
        cur.execute(sql, params)
        return cur.fetchall() if cur.description else []


@app.teardown_appcontext
def close_db(_exc):
    conn = g.pop("db", None)
    if conn:
        conn.close()


def init_db():
    for _ in range(30):  # wait for PostgreSQL to accept connections
        try:
            with app.app_context():
                query(SCHEMA)
                if not query("SELECT 1 FROM users LIMIT 1"):
                    seed()
            return
        except psycopg2.OperationalError:
            time.sleep(2)
    raise RuntimeError("database not reachable")


def seed():
    for name, password, role, email, address in [
        ("admin", ADMIN_PASSWORD, "admin", "admin@shopcart.test", "HQ"),
        ("alice", "alice123", "customer", "alice@shopcart.test", "12 Rue de Marseille, Tunis"),
        ("bob", "bob123", "customer", "bob@shopcart.test", "5 Av. Bourguiba, Sousse"),
    ]:
        query("INSERT INTO users (username, password_hash, role, email, address) VALUES (%s,%s,%s,%s,%s)",
              (name, generate_password_hash(password), role, email, address))
    for name, category, price in [("Gaming mouse", "mouse", 299), ("Gaming headset", "headset", 349),
                                  ("Mechanical keyboard", "keyboard", 420), ("Controller", "controller", 279)]:
        query("INSERT INTO products (name, category, price) VALUES (%s,%s,%s)", (name, category, price))
    query("INSERT INTO orders (user_id, product_id, quantity, total) VALUES (2,1,1,299), (3,3,1,420)")


# ---------- authentication and roles ----------
def login_required(f):
    @wraps(f)
    def wrapper(*args, **kwargs):
        header = request.headers.get("Authorization", "")
        try:
            g.user = jwt.decode(header.removeprefix("Bearer "), JWT_SECRET, algorithms=["HS256"])
        except jwt.PyJWTError:
            security_event("invalid_token")
            return jsonify(error="invalid or missing token"), 401
        return f(*args, **kwargs)
    return wrapper


def admin_required(f):
    @wraps(f)
    @login_required
    def wrapper(*args, **kwargs):
        if g.user["role"] != "admin":
            security_event("forbidden_admin_access")
            return jsonify(error="forbidden"), 403
        return f(*args, **kwargs)
    return wrapper


# ---------- routes ----------
@app.get("/health")
def health():
    return jsonify(status="ok")


@app.post("/api/login")
def login():
    data = request.get_json()
    username = str(data.get("username", ""))
    rows = query("SELECT * FROM users WHERE username = %s", (username,))
    if not rows or not check_password_hash(rows[0]["password_hash"], str(data.get("password", ""))):
        security_event("login_failed", username=username[:50])
        return jsonify(error="bad credentials"), 401
    user = rows[0]
    expires = datetime.datetime.now(datetime.timezone.utc) + datetime.timedelta(hours=2)
    token = jwt.encode({"sub": str(user["id"]), "username": user["username"], "role": user["role"],
                        "exp": expires}, JWT_SECRET, algorithm="HS256")
    return jsonify(token=token)


@app.get("/api/products")
def products():
    q = request.args.get("q", "")
    # FLAW F1: SQL injection, user input pasted into the query
    sql = f"SELECT id, name, category, price FROM products WHERE name ILIKE '%{q}%'"
    try:
        return jsonify(query(sql))
    except psycopg2.Error as e:
        security_event("db_error")
        return jsonify(error=str(e)), 500


@app.get("/search")
def search():
    q = request.args.get("q", "")
    rows = query("SELECT name, price FROM products WHERE name ILIKE %s", (f"%{q}%",))
    # FLAW F2: reflected XSS, user input pasted into the HTML
    return f"<html><body><h1>Results for {q}</h1><p>{len(rows)} product(s)</p></body></html>"


@app.post("/api/checkout")
@login_required
def checkout():
    data = request.get_json()
    product_id, quantity = data.get("product_id"), data.get("quantity")
    if type(product_id) is not int or type(quantity) is not int or abs(product_id) > 2**31 - 1:
        return jsonify(error="invalid order"), 400
    rows = query("SELECT price FROM products WHERE id = %s", (product_id,))
    if not rows or not 1 <= quantity <= 10:
        return jsonify(error="invalid order"), 400
    order = query("INSERT INTO orders (user_id, product_id, quantity, total) VALUES (%s,%s,%s,%s) "
                  "RETURNING id, total", (int(g.user["sub"]), product_id, quantity, rows[0]["price"] * quantity))
    return jsonify(order[0]), 201


@app.get("/api/orders")
@login_required
def my_orders():
    return jsonify(query("SELECT o.id, p.name AS product, o.quantity, o.total "
                         "FROM orders o JOIN products p ON p.id = o.product_id "
                         "WHERE o.user_id = %s ORDER BY o.id DESC", (int(g.user["sub"]),)))


@app.get("/api/orders/<int:order_id>")
@login_required
def get_order(order_id):
    # FLAW F3: IDOR, nothing checks that the order belongs to the caller
    rows = query("SELECT o.id, o.user_id, o.quantity, o.total, p.name AS product, "
                 "u.username, u.email, u.address "
                 "FROM orders o JOIN products p ON p.id = o.product_id "
                 "JOIN users u ON u.id = o.user_id WHERE o.id = %s", (order_id,))
    if not rows:
        return jsonify(error="not found"), 404
    return jsonify(rows[0])


@app.get("/api/admin/users")
@admin_required
def admin_users():
    return jsonify(query("SELECT id, username, role, email FROM users"))


init_db()
