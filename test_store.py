"""Run from project root: python -m unittest discover -s tests -v."""
import os
import tempfile
import unittest
from werkzeug.security import generate_password_hash
from olive_theory import create_app
from olive_theory.database import get_db
from olive_theory.store import set_cart, place_order, cart_for
from olive_theory.rules import quantity
DATA = dict(full_name='Test Customer',address='10 Olive Street',city='Amman',phone='+962 777777777',card='4242 4242 4242 4242',expiry='12/30',cvc='123')

class StoreTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.app = create_app({'TESTING':True,'DATABASE':os.path.join(self.tmp.name,'test.db'),'SECRET_KEY':'test-only-key'})
        self.ctx = self.app.app_context(); self.ctx.push()
        db=get_db()
        db.execute("INSERT INTO users VALUES(1,'Test Customer','test@example.com',?,'customer')",(generate_password_hash('testpass123'),))
        db.execute("INSERT INTO users VALUES(2,'Other Customer','other@example.com',?,'customer')",(generate_password_hash('testpass123'),))
        db.commit()
        self.client=self.app.test_client()
    def tearDown(self):
        self.ctx.pop(); self.tmp.cleanup()
    def login_session(self,uid=1):
        with self.client.session_transaction() as s:
            s['user_id']=uid;s['csrf']='token'
    def test_whole_positive_quantity(self):
        for value in ['0','-1','1.5','abc']:
            with self.assertRaises(ValueError): quantity(value)
        self.assertEqual(quantity('2'),2)
    def test_stock_limit(self):
        with self.assertRaises(ValueError): set_cart(1,1,26)
    def test_add_accumulates(self):
        set_cart(1,1,2);set_cart(1,1,3,True)
        self.assertEqual(cart_for(1)[0]['quantity'],5)
    def test_order_atomic_total_snapshot_stock_cart(self):
        set_cart(1,1,2);set_cart(1,3,1)
        oid=place_order(1,DATA)
        db=get_db();o=db.execute('SELECT * FROM orders WHERE id=?',(oid,)).fetchone()
        self.assertEqual(o['total_cents'],2873)
        self.assertEqual(o['payment_last4'],'4242')
        self.assertEqual(db.execute('SELECT stock FROM products WHERE id=1').fetchone()[0],23)
        self.assertEqual(len(cart_for(1)),0)
        self.assertEqual(db.execute('SELECT count(*) FROM order_items').fetchone()[0],2)
    def test_decline_no_changes(self):
        set_cart(1,1,1)
        with self.assertRaises(ValueError):place_order(1,{**DATA,'card':'0000000000000000'})
        self.assertEqual(len(cart_for(1)),1)
        self.assertEqual(get_db().execute('SELECT count(*) FROM orders').fetchone()[0],0)
    def test_stock_rechecked_at_checkout(self):
        set_cart(1,1,2)
        get_db().execute('UPDATE products SET stock=1 WHERE id=1');get_db().commit()
        with self.assertRaises(ValueError):place_order(1,DATA)
        self.assertEqual(len(cart_for(1)),1)
    def test_empty_cart_rejected(self):
        with self.assertRaises(ValueError):place_order(1,DATA)
    def test_validation(self):
        for key,value in [('full_name','A'),('address','abc'),('city','A'),('phone','bad'),('card','123'),('expiry','13/30'),('cvc','12')]:
            with self.assertRaises(ValueError):place_order(1,{**DATA,key:value})
    def test_user_isolation(self):
        set_cart(1,1,1);place_order(1,DATA)
        self.assertEqual(len(cart_for(2)),0)
        self.login_session(2)
        self.assertNotIn(b'Order #1',self.client.get('/orders').data)
    def test_customer_cannot_admin(self):
        self.login_session()
        self.assertEqual(self.client.get('/admin').status_code,403)
        self.assertEqual(self.client.post('/admin',data={'csrf':'token','action':'delete','id':'1'}).status_code,403)
    def test_csrf_required(self):
        self.login_session()
        self.assertEqual(self.client.post('/cart',data={'product_id':1,'quantity':1}).status_code,400)
    def test_auth_protection(self):
        for path in ['/cart','checkout','orders','admin']:
            self.assertEqual(self.client.get('/'+path.lstrip('/')).status_code,302)
    def test_search_and_missing_product(self):
        self.assertIn(b'The Little Prince',self.client.get('/?q=prince&type=book').data)
        self.assertNotIn(b'Classic Teddy Bear',self.client.get('/?q=prince&type=book').data)
        self.assertEqual(self.client.get('/product/999').status_code,404)
    def test_registration_never_grants_admin(self):
        self.client.get('/auth')
        with self.client.session_transaction() as s:token=s['csrf']
        self.client.post('/auth',data={'csrf':token,'mode':'register','name':'New Customer','email':'admin@olivetheory.com','password':'testpass123'})
        role=get_db().execute("SELECT role FROM users WHERE email='admin@olivetheory.com'").fetchone()[0]
        self.assertEqual(role,'customer')
    def test_admin_crud_and_status_validation(self):
        db=get_db();db.execute("UPDATE users SET role='admin' WHERE id=1");db.commit();self.login_session()
        data=dict(csrf='token',action='save',name='Test Book',description='Test',type='book',category='Fiction',price='10.50',stock='3')
        self.client.post('/admin',data=data)
        p=db.execute("SELECT * FROM products WHERE name='Test Book'").fetchone()
        self.assertEqual(p['price_cents'],1050)
        self.client.post('/admin',data={**data,'id':p['id'],'stock':'4'})
        self.assertEqual(db.execute('SELECT stock FROM products WHERE id=?',(p['id'],)).fetchone()[0],4)
        self.client.post('/admin',data={'csrf':'token','action':'delete','id':p['id']})
        self.assertIsNone(db.execute('SELECT id FROM products WHERE id=?',(p['id'],)).fetchone())
        set_cart(1,1,1);oid=place_order(1,DATA)
        self.client.post('/admin',data={'csrf':'token','action':'status','id':oid,'status':'Shipped'})
        self.assertEqual(db.execute('SELECT status FROM orders WHERE id=?',(oid,)).fetchone()[0],'Shipped')
        self.client.post('/admin',data={'csrf':'token','action':'status','id':oid,'status':'Invalid'})
        self.assertEqual(db.execute('SELECT status FROM orders WHERE id=?',(oid,)).fetchone()[0],'Shipped')

if __name__=='__main__':unittest.main()
