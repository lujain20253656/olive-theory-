"""SQLite persistence. Money is stored as integer cents, not floating point."""
import sqlite3
from flask import current_app, g

SCHEMA = '''
CREATE TABLE IF NOT EXISTS users (
 id INTEGER PRIMARY KEY, name TEXT NOT NULL, email TEXT UNIQUE NOT NULL,
 password_hash TEXT NOT NULL, role TEXT NOT NULL DEFAULT 'customer'
 CHECK(role IN ('customer','admin')));
CREATE TABLE IF NOT EXISTS products (
 id INTEGER PRIMARY KEY, name TEXT NOT NULL, description TEXT NOT NULL,
 type TEXT NOT NULL CHECK(type IN ('book','toy')), category TEXT NOT NULL,
 price_cents INTEGER NOT NULL CHECK(price_cents>=0),
 stock INTEGER NOT NULL CHECK(stock>=0));
CREATE TABLE IF NOT EXISTS cart_items (
 user_id INTEGER REFERENCES users(id), product_id INTEGER REFERENCES products(id) ON DELETE CASCADE,
 quantity INTEGER NOT NULL CHECK(quantity>0), PRIMARY KEY(user_id,product_id));
CREATE TABLE IF NOT EXISTS orders (
 id INTEGER PRIMARY KEY, user_id INTEGER NOT NULL REFERENCES users(id),
 status TEXT NOT NULL DEFAULT 'Placed' CHECK(status IN ('Placed','Packed','Shipped','Delivered')),
 total_cents INTEGER NOT NULL, full_name TEXT NOT NULL, address TEXT NOT NULL,
 city TEXT NOT NULL, phone TEXT NOT NULL, payment_last4 TEXT NOT NULL,
 created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP);
CREATE TABLE IF NOT EXISTS order_items (
 id INTEGER PRIMARY KEY, order_id INTEGER REFERENCES orders(id),
 product_name TEXT NOT NULL, unit_price_cents INTEGER NOT NULL, quantity INTEGER NOT NULL);
'''
# Source migration seed; these are demonstration records, not a live-data export.
SEED = [
 ('The Little Prince','A timeless journey through the universe.','book',"Children’s Books",999,25),
 ('Harry Potter and the Philosopher’s Stone','The first adventure of the boy who lived.','book','Fiction',1450,18),
 ('Charlotte’s Web','A classic story about friendship on the farm.','book',"Children’s Books",875,12),
 ('A Brief History of Time','Explore the cosmos with Stephen Hawking.','book','Science',1600,10),
 ('The Hobbit','Bilbo Baggins’ unexpected journey.','book','Fiction',1299,0),
 ('Where the Wild Things Are','A beloved illustrated adventure.','book',"Children’s Books",750,30),
 ('Cosmos','Carl Sagan’s journey through space and time.','book','Science',1525,6),
 ('Classic Teddy Bear','A soft, huggable teddy bear.','toy','Plush',1999,15),
 ('Wooden Building Blocks (50 pcs)','Bright wooden blocks for little builders.','toy','Building',2400,20),
 ('Rubik’s Cube 3x3','The classic colour-matching puzzle.','toy','Puzzles & Games',1150,40),
 ('Jigsaw Puzzle 1000 pcs','A relaxing landscape puzzle.','toy','Puzzles & Games',1799,3),
 ('Toy Race Car','Die-cast metal car with rolling wheels.','toy','Building',925,0),
 ('Plush Bunny','A floppy-eared washable bunny.','toy','Plush',1375,22)]

def get_db():
    if 'db' not in g:
        g.db = sqlite3.connect(current_app.config['DATABASE'], timeout=10)
        g.db.row_factory = sqlite3.Row
        g.db.execute('PRAGMA foreign_keys=ON')
    return g.db

def close_db(error=None):
    db = g.pop('db', None)
    if db is not None:
        db.close()

def init_db():
    db = get_db()
    db.executescript(SCHEMA)
    if not db.execute('SELECT 1 FROM products LIMIT 1').fetchone():
        db.executemany('INSERT INTO products(name,description,type,category,price_cents,stock) VALUES(?,?,?,?,?,?)', SEED)
    db.commit()
