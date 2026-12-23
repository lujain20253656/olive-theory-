"""HTTP pages: catalog, accounts, cart, checkout, order history and admin."""
import re
import sqlite3
from decimal import Decimal, InvalidOperation
from functools import wraps
from flask import Blueprint, abort, flash, g, redirect, render_template, request, session, url_for
from werkzeug.security import check_password_hash, generate_password_hash
from .database import get_db
from .store import cart_for, set_cart, place_order
from .rules import STATUSES
bp = Blueprint('shop', __name__)

def protected(admin=False):
    def decorator(fn):
        @wraps(fn)
        def wrapped(*args, **kwargs):
            if not g.user:
                return redirect(url_for('shop.auth'))
            if admin and g.user['role'] != 'admin':
                abort(403)
            return fn(*args, **kwargs)
        return wrapped
    return decorator

@bp.route('/')
def catalog():
    kind = request.args.get('type','all')
    q = request.args.get('q','').strip()[:80]
    products = get_db().execute('SELECT * FROM products ORDER BY id').fetchall()
    products = [p for p in products if (kind == 'all' or p['type'] == kind) and (not q or q.lower() in (p['name']+' '+p['description']).lower())]
    return render_template('catalog.html', products=products, kind=kind, q=q)

@bp.route('/product/<int:product_id>')
def product(product_id):
    p = get_db().execute('SELECT * FROM products WHERE id=?',(product_id,)).fetchone()
    if not p:
        abort(404)
    return render_template('product.html',p=p)

@bp.route('/auth',methods=['GET','POST'])
def auth():
    if request.method == 'POST':
        db = get_db()
        email = request.form.get('email','').strip().lower()
        password = request.form.get('password','')
        try:
            if request.form.get('mode') == 'register':
                name = request.form.get('name','').strip()
                if not re.fullmatch(r'[^\s@]+@[^\s@]+\.[^\s@]+',email) or len(email)>254 or not 2<=len(name)<=100 or not 8<=len(password)<=128:
                    raise ValueError('Enter a name, valid email and password of 8–128 characters.')
                db.execute('INSERT INTO users(name,email,password_hash) VALUES(?,?,?)',(name,email,generate_password_hash(password)))
                db.commit()
            user = db.execute('SELECT * FROM users WHERE email=?',(email,)).fetchone()
            if not user or not check_password_hash(user['password_hash'],password):
                raise ValueError('Invalid email or password.')
            session.clear()
            session['user_id'] = user['id']
            flash('You are signed in.')
            return redirect(url_for('shop.catalog'))
        except sqlite3.IntegrityError:
            db.rollback()
            flash('An account already exists with that email.')
        except ValueError as error:
            flash(str(error))
    return render_template('auth.html')

@bp.post('/logout')
def logout():
    session.clear()
    return redirect(url_for('shop.catalog'))

@bp.route('/cart',methods=['GET','POST'])
@protected()
def cart():
    if request.method == 'POST':
        try:
            pid = int(request.form.get('product_id','0'))
            if request.form.get('action') == 'remove':
                db = get_db()
                db.execute('DELETE FROM cart_items WHERE user_id=? AND product_id=?',(g.user['id'],pid))
                db.commit()
            else:
                set_cart(g.user['id'],pid,request.form.get('quantity','1'),add=request.form.get('action')=='add')
                flash('Cart updated.')
        except ValueError as error:
            flash(str(error))
        return redirect(url_for('shop.cart'))
    items = cart_for(g.user['id'])
    return render_template('cart.html',items=items,total=sum(i['price_cents']*i['quantity'] for i in items))

@bp.route('/checkout',methods=['GET','POST'])
@protected()
def checkout():
    if request.method == 'POST':
        try:
            place_order(g.user['id'], request.form)
            flash('Demo order placed. No real payment was charged.')
            return redirect(url_for('shop.orders'))
        except ValueError as error:
            flash(str(error))
    items = cart_for(g.user['id'])
    return render_template('checkout.html',items=items,total=sum(i['price_cents']*i['quantity'] for i in items))

@bp.get('/orders')
@protected()
def orders():
    rows = get_db().execute('SELECT * FROM orders WHERE user_id=? ORDER BY id DESC',(g.user['id'],)).fetchall()
    return render_template('orders.html',orders=rows,admin=False, statuses=STATUSES)

@bp.route('/admin',methods=['GET','POST'])
@protected(admin=True)
def admin():
    db = get_db()
    if request.method == 'POST':
        try:
            action = request.form.get('action')
            if action == 'status':
                status = request.form.get('status')
                if status not in STATUSES:
                    raise ValueError('Invalid order status.')
                db.execute('UPDATE orders SET status=? WHERE id=?',(status,int(request.form['id'])))
            elif action == 'delete':
                db.execute('DELETE FROM products WHERE id=?',(int(request.form['id']),))
            elif action == 'save':
                name, description = request.form.get('name','').strip(), request.form.get('description','').strip()
                kind, category = request.form.get('type'), request.form.get('category','').strip()
                price = Decimal(request.form.get('price','')).quantize(Decimal('.01'))
                stock = int(request.form.get('stock',''))
                if not 1<=len(name)<=150 or len(description)>1000 or kind not in ('book','toy') or not 0<=price<=100000 or not 0<=stock<=2147483647 or len(category)>100:
                    raise ValueError('Invalid product values.')
                values = (name,description,kind,category,int(price*100),stock)
                if request.form.get('id'):
                    db.execute('UPDATE products SET name=?,description=?,type=?,category=?,price_cents=?,stock=? WHERE id=?',values+(int(request.form['id']),))
                else:
                    db.execute('INSERT INTO products(name,description,type,category,price_cents,stock) VALUES(?,?,?,?,?,?)',values)
            else:
                raise ValueError('Unknown action.')
            db.commit()
            flash('Store updated.')
        except (ValueError,InvalidOperation,sqlite3.IntegrityError):
            db.rollback()
            flash('Invalid values; nothing was saved.')
        return redirect(url_for('shop.admin'))
    return render_template('admin.html',products=db.execute('SELECT * FROM products ORDER BY id').fetchall(),orders=db.execute('SELECT * FROM orders ORDER BY id DESC').fetchall(),statuses=STATUSES,admin=True)
