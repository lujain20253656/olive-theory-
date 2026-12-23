"""Cart and atomic order operations. Each operation scopes private data by user."""
from .database import get_db
from .rules import quantity, shipping, payment

def cart_for(user_id):
    return get_db().execute('SELECT p.*, c.quantity FROM cart_items c JOIN products p ON p.id=c.product_id WHERE c.user_id=? ORDER BY p.id',(user_id,)).fetchall()

def set_cart(user_id, product_id, value, add=False):
    db = get_db()
    n = quantity(value)
    try:
        db.execute('BEGIN IMMEDIATE')
        p = db.execute('SELECT stock FROM products WHERE id=?',(product_id,)).fetchone()
        if p is None:
            raise ValueError('Product not found.')
        old = db.execute('SELECT quantity FROM cart_items WHERE user_id=? AND product_id=?',(user_id,product_id)).fetchone()
        if add and old:
            n += old['quantity']
        if n > p['stock']:
            raise ValueError(f'Only {p["stock"]} in stock.')
        db.execute('INSERT INTO cart_items VALUES(?,?,?) ON CONFLICT(user_id,product_id) DO UPDATE SET quantity=excluded.quantity',(user_id,product_id,n))
        db.commit()
    except Exception:
        db.rollback()
        raise

def place_order(user_id, data):
    address, last4 = shipping(data), payment(data)
    db = get_db()
    try:
        # A write lock covers validation, stock decrement, snapshots and cart removal.
        db.execute('BEGIN IMMEDIATE')
        items = cart_for(user_id)
        if not items:
            raise ValueError('Your cart is empty.')
        if any(i['stock'] < i['quantity'] for i in items):
            raise ValueError('Not enough stock. Please update your cart.')
        total = sum(i['price_cents'] * i['quantity'] for i in items)
        cursor = db.execute('INSERT INTO orders(user_id,total_cents,full_name,address,city,phone,payment_last4) VALUES(?,?,?,?,?,?,?)',
                            (user_id,total,address['full_name'],address['address'],address['city'],address['phone'],last4))
        order_id = cursor.lastrowid
        for i in items:
            db.execute('INSERT INTO order_items(order_id,product_name,unit_price_cents,quantity) VALUES(?,?,?,?)',(order_id,i['name'],i['price_cents'],i['quantity']))
            db.execute('UPDATE products SET stock=stock-? WHERE id=?',(i['quantity'],i['id']))
        db.execute('DELETE FROM cart_items WHERE user_id=?',(user_id,))
        db.commit()
        return order_id
    except Exception:
        db.rollback()
        raise
