from flask import Flask, render_template, request, redirect, url_for, flash, session
import sqlite3

from werkzeug.security import generate_password_hash, check_password_hash

app = Flask(__name__)

app.secret_key = "campuseats-development-key"


def get_db_connection():
    connection = sqlite3.connect("campuseats.db")
    connection.row_factory = sqlite3.Row
    return connection


@app.route('/')
@app.route('/')
def home():

    return '''
    <h1>Welcome to CampusEats!</h1>

    <a href="/register">Create an Account</a>
    <br><br>
    <a href="/login">Login</a>
    '''


@app.route('/register', methods=['GET', 'POST'])
def register():

    if request.method == 'POST':

        full_name = request.form['full_name']
        email = request.form['email']
        password = request.form['password']
        role = request.form['role']

        hashed_password = generate_password_hash(password)

        connection = get_db_connection()

        try:
            connection.execute(
                """
                INSERT INTO users (full_name, email, password, role)
                VALUES (?, ?, ?, ?)
                """,
                (full_name, email, hashed_password, role)
            )

            connection.commit()

            flash("Registration successful!")

            return redirect(url_for('home'))

        except sqlite3.IntegrityError:

            flash("This email address is already registered.")

        finally:
            connection.close()

    return render_template('register.html')

@app.route('/login', methods=['GET', 'POST'])
def login():

    if request.method == 'POST':

        email = request.form['email']
        password = request.form['password']

        connection = get_db_connection()

        user = connection.execute(
            'SELECT * FROM users WHERE email = ?',
            (email,)
        ).fetchone()

        connection.close()

        if user and check_password_hash(user['password'], password):

            session['user_id'] = user['id']
            session['role'] = user['role']
            session['full_name'] = user['full_name']

            if user['role'] == 'admin':
                return redirect(url_for('admin_dashboard'))

            elif user['role'] == 'vendor':
                return redirect(url_for('vendor_dashboard'))

            else:
                return redirect(url_for('dashboard'))

        flash("Invalid email or password.")

    return render_template('login.html')
@app.route('/logout')
def logout():

    session.clear()

    return redirect(url_for('home'))
@app.route('/dashboard')
def dashboard():
    if 'user_id' not in session:
        return redirect(url_for('login'))

    if session['role'] == 'student':
        return redirect(url_for('student_dashboard'))

    elif session['role'] == 'vendor':
        connection = get_db_connection()

        vendor = connection.execute(
            'SELECT * FROM vendors WHERE user_id = ?',
            (session['user_id'],)
        ).fetchone()

        connection.close()

        if vendor is None:
            return redirect(url_for('vendor_setup'))

        return redirect(url_for('vendor_dashboard'))

    return redirect(url_for('home'))


@app.route('/student-dashboard')
def student_dashboard():

    if 'user_id' not in session or session['role'] != 'student':
        return redirect(url_for('login'))

    return render_template('student_dashboard.html')


@app.route('/vendor-dashboard')
def vendor_dashboard():

    if 'user_id' not in session or session['role'] != 'vendor':
        return redirect(url_for('login'))

    return render_template('vendor_dashboard.html')
@app.route('/vendor-setup', methods=['GET', 'POST'])
def vendor_setup():
    if 'user_id' not in session or session['role'] != 'vendor':
        return redirect(url_for('login'))

    if request.method == 'POST':
        business_name = request.form['business_name']
        location = request.form['location']

        connection = get_db_connection()

        connection.execute(
            """
            INSERT INTO vendors (user_id, business_name, location)
            VALUES (?, ?, ?)
            """,
            (session['user_id'], business_name, location)
        )

        connection.commit()
        print("Vendor profile saved successfully!")
        connection.close()

        flash("Vendor profile created successfully!")
        return redirect(url_for('vendor_dashboard'))

    return render_template('vendor_setup.html') 
@app.route('/admin-dashboard')
def admin_dashboard():
    if 'user_id' not in session or session.get('role') != 'admin':
        return redirect(url_for('login'))

    conn = get_db_connection()

    total_students = conn.execute(
        "SELECT COUNT(*) FROM users WHERE role = 'student'"
    ).fetchone()[0]

    total_vendors = conn.execute(
        "SELECT COUNT(*) FROM users WHERE role = 'vendor'"
    ).fetchone()[0]

    total_orders = conn.execute(
        "SELECT COUNT(*) FROM orders"
    ).fetchone()[0]

    conn.close()

    return render_template(
        'admin_dashboard.html',
        total_students=total_students,
        total_vendors=total_vendors,
        total_orders=total_orders
    )
@app.route('/admin-users')
def admin_users():
    if 'user_id' not in session or session.get('role') != 'admin':
        return redirect(url_for('login'))

    conn = get_db_connection()

    users = conn.execute(
        'SELECT id, full_name, email, role, created_at FROM users ORDER BY created_at DESC'
    ).fetchall()

    conn.close()

    return render_template('admin_users.html', users=users)
@app.route('/admin-vendors')
def admin_vendors():
    if 'user_id' not in session or session.get('role') != 'admin':
        return redirect(url_for('login'))

    conn = get_db_connection()

    vendors = conn.execute('''
        SELECT
            vendors.user_id,
            vendors.business_name,
            vendors.location,
            users.full_name,
            users.email
        FROM vendors
        JOIN users ON vendors.user_id = users.id
        ORDER BY vendors.business_name
    ''').fetchall()

    conn.close()

    return render_template('admin_vendors.html', vendors=vendors)
@app.route('/add-menu-item', methods=['GET', 'POST'])
def add_menu_item():
    if 'user_id' not in session or session['role'] != 'vendor':
        return redirect(url_for('login'))

    connection = get_db_connection()

    vendor = connection.execute(
        'SELECT * FROM vendors WHERE user_id = ?',
        (session['user_id'],)
    ).fetchone()

    if vendor is None:
        connection.close()
        return redirect(url_for('vendor_setup'))

    if request.method == 'POST':
        name = request.form['name']
        description = request.form['description']
        price = request.form['price']

        connection.execute(
            """
            INSERT INTO menu_items
            (vendor_id, name, description, price, available)
            VALUES (?, ?, ?, ?, ?)
            """,
            (vendor['id'], name, description, price, 1)
        )

        connection.commit()
        connection.close()

        flash("Meal added successfully!")
        return redirect(url_for('vendor_dashboard'))

    connection.close()
    return render_template('add_menu_item.html')   
@app.route('/manage-menu')
def manage_menu():
    if 'user_id' not in session or session['role'] != 'vendor':
        return redirect(url_for('login'))

    connection = get_db_connection()

    vendor = connection.execute(
        'SELECT * FROM vendors WHERE user_id = ?',
        (session['user_id'],)
    ).fetchone()

    if vendor is None:
        connection.close()
        return redirect(url_for('vendor_setup'))

    menu_items = connection.execute(
        'SELECT * FROM menu_items WHERE vendor_id = ?',
        (vendor['id'],)
    ).fetchall()

    connection.close()

    return render_template(
        'manage_menu.html',
        menu_items=menu_items
    )
@app.route('/vendor-orders')
def vendor_orders():
    if 'user_id' not in session or session['role'] != 'vendor':
        return redirect(url_for('login'))

    connection = get_db_connection()

    vendor = connection.execute(
        'SELECT * FROM vendors WHERE user_id = ?',
        (session['user_id'],)
    ).fetchone()

    if vendor is None:
        connection.close()
        return redirect(url_for('vendor_setup'))

    orders = connection.execute(
        '''SELECT
               orders.id,
               vendor_orders.status,
               orders.created_at,
               SUM(order_items.price * order_items.quantity) AS vendor_total
           FROM vendor_orders
           JOIN orders ON vendor_orders.order_id = orders.id
           JOIN order_items ON orders.id = order_items.order_id
           JOIN menu_items ON order_items.menu_item_id = menu_items.id
           WHERE vendor_orders.vendor_id = ?
           GROUP BY orders.id
           ORDER BY orders.created_at DESC''',
        (vendor['id'],)
    ).fetchall()
    orders = [dict(order) for order in orders]

    for order in orders:

        order['items'] = connection.execute(
            '''SELECT
                   menu_items.name,
                   order_items.price,
                   order_items.quantity
               FROM order_items
               JOIN menu_items ON order_items.menu_item_id = menu_items.id
               WHERE order_items.order_id = ?
               AND menu_items.vendor_id = ?''',
            (order['id'], vendor['id'])
        ).fetchall()

    connection.close()

    return render_template(
        'vendor_orders.html',
        orders=orders
    )
@app.route('/update-order-status/<int:order_id>', methods=['POST'])
def update_order_status(order_id):
    if 'user_id' not in session or session['role'] != 'vendor':
        return redirect(url_for('login'))

    connection = get_db_connection()

    vendor = connection.execute(
        'SELECT * FROM vendors WHERE user_id = ?',
        (session['user_id'],)
    ).fetchone()

    if vendor is None:
        connection.close()
        return redirect(url_for('vendor_setup'))

    new_status = request.form.get('status')

    allowed_statuses = ['Pending', 'Preparing', 'Ready', 'Completed']

    if new_status not in allowed_statuses:
        connection.close()
        return redirect(url_for('vendor_orders'))

    connection.execute(
        '''UPDATE vendor_orders
           SET status = ?
           WHERE order_id = ? AND vendor_id = ?''',
        (new_status, order_id, vendor['id'])
    )

    connection.commit()
    connection.close()

    flash('Order status updated successfully!')

    return redirect(url_for('vendor_orders'))
@app.route('/my-orders')
def my_orders():
    if 'user_id' not in session:
        return redirect(url_for('login'))

    conn = get_db_connection()

    orders = conn.execute(
        'SELECT * FROM orders WHERE user_id = ? ORDER BY id DESC',
        (session['user_id'],)
    ).fetchall()

    order_items = {}

    for order in orders:
        items = conn.execute(
            'SELECT * FROM order_items WHERE order_id = ?',
            (order['id'],)
        ).fetchall()

        order_items[order['id']] = items

    conn.close()

    return render_template(
        'my_orders.html',
        orders=orders,
        order_items=order_items
    )
@app.route('/edit-menu-item/<int:item_id>', methods=['GET', 'POST'])
def edit_menu_item(item_id):
    if 'user_id' not in session or session['role'] != 'vendor':
        return redirect(url_for('login'))

    connection = get_db_connection()

    vendor = connection.execute(
        'SELECT * FROM vendors WHERE user_id = ?',
        (session['user_id'],)
    ).fetchone()

    if vendor is None:
        connection.close()
        return redirect(url_for('vendor_setup'))

    item = connection.execute(
        'SELECT * FROM menu_items WHERE id = ? AND vendor_id = ?',
        (item_id, vendor['id'])
    ).fetchone()

    if item is None:
        connection.close()
        return "Meal not found.", 404

    if request.method == 'POST':
        name = request.form['name']
        description = request.form['description']
        price = request.form['price']

        connection.execute(
            """
            UPDATE menu_items
            SET name = ?, description = ?, price = ?
            WHERE id = ? AND vendor_id = ?
            """,
            (name, description, price, item_id, vendor['id'])
        )

        connection.commit()
        connection.close()

        flash("Meal updated successfully!")
        return redirect(url_for('manage_menu'))

    connection.close()

    return render_template('edit_menu_item.html', item=item)
@app.route('/toggle-availability/<int:item_id>', methods=['POST'])
def toggle_availability(item_id):
    if 'user_id' not in session or session['role'] != 'vendor':
        return redirect(url_for('login'))

    connection = get_db_connection()

    vendor = connection.execute(
        'SELECT * FROM vendors WHERE user_id = ?',
        (session['user_id'],)
    ).fetchone()

    if vendor is None:
        connection.close()
        return redirect(url_for('vendor_setup'))

    item = connection.execute(
        'SELECT * FROM menu_items WHERE id = ? AND vendor_id = ?',
        (item_id, vendor['id'])
    ).fetchone()

    if item is None:
        connection.close()
        return "Meal not found.", 404

    new_status = 0 if item['available'] == 1 else 1

    connection.execute(
        'UPDATE menu_items SET available = ? WHERE id = ? AND vendor_id = ?',
        (new_status, item_id, vendor['id'])
    )

    connection.commit()
    connection.close()

    flash("Meal availability updated!")
    return redirect(url_for('manage_menu'))
@app.route('/delete-menu-item/<int:item_id>', methods=['POST'])
def delete_menu_item(item_id):
    if 'user_id' not in session or session['role'] != 'vendor':
        return redirect(url_for('login'))

    connection = get_db_connection()

    vendor = connection.execute(
        'SELECT * FROM vendors WHERE user_id = ?',
        (session['user_id'],)
    ).fetchone()

    if vendor is None:
        connection.close()
        return redirect(url_for('vendor_setup'))

    item = connection.execute(
        'SELECT * FROM menu_items WHERE id = ? AND vendor_id = ?',
        (item_id, vendor['id'])
    ).fetchone()

    if item is None:
        connection.close()
        return "Meal not found.", 404

    connection.execute(
        'DELETE FROM menu_items WHERE id = ? AND vendor_id = ?',
        (item_id, vendor['id'])
    )

    connection.commit()
    connection.close()

    flash("Meal deleted successfully!")
    return redirect(url_for('manage_menu'))
@app.route('/browse-vendors')
def browse_vendors():
    if 'user_id' not in session or session['role'] != 'student':
        return redirect(url_for('login'))

    connection = get_db_connection()

    vendors = connection.execute(
        'SELECT * FROM vendors'
    ).fetchall()

    connection.close()

    return render_template(
        'browse_vendors.html',
        vendors=vendors
    )
@app.route('/vendor-menu/<int:vendor_id>')
def vendor_menu(vendor_id):
    if 'user_id' not in session or session['role'] != 'student':
        return redirect(url_for('login'))

    connection = get_db_connection()

    vendor = connection.execute(
        'SELECT * FROM vendors WHERE id = ?',
        (vendor_id,)
    ).fetchone()

    if vendor is None:
        connection.close()
        return redirect(url_for('browse_vendors'))

    menu_items = connection.execute(
        'SELECT * FROM menu_items WHERE vendor_id = ? AND available = 1',
        (vendor_id,)
    ).fetchall()

    connection.close()

    return render_template(
        'vendor_menu.html',
        vendor=vendor,
        menu_items=menu_items
    )
@app.route('/add-to-cart/<int:item_id>', methods=['POST'])
def add_to_cart(item_id):
    if 'user_id' not in session or session['role'] != 'student':
        return redirect(url_for('login'))

    connection = get_db_connection()

    item = connection.execute(
        'SELECT * FROM menu_items WHERE id = ? AND available = 1',
        (item_id,)
    ).fetchone()

    connection.close()

    if item is None:
        flash('This meal is currently unavailable.')
        return redirect(url_for('browse_vendors'))

    cart = session.get('cart', {})

    item_id = str(item_id)

    cart[item_id] = cart.get(item_id, 0) + 1

    session['cart'] = cart

    flash('Meal added to your cart!')

    return redirect(url_for('vendor_menu', vendor_id=item['vendor_id']))


@app.route('/cart')
def view_cart():
    if 'user_id' not in session or session['role'] != 'student':
        return redirect(url_for('login'))

    cart = session.get('cart', {})

    connection = get_db_connection()

    cart_items = []
    total = 0

    for item_id, quantity in cart.items():

        item = connection.execute(
            'SELECT * FROM menu_items WHERE id = ?',
            (item_id,)
        ).fetchone()

        if item is not None:
            item = dict(item)
            item['quantity'] = quantity

            cart_items.append(item)

            total += item['price'] * quantity

    connection.close()

    return render_template(
        'cart.html',
        cart_items=cart_items,
        total=total
    )
@app.route('/update-cart/<int:item_id>', methods=['POST'])
def update_cart(item_id):
    if 'user_id' not in session or session['role'] != 'student':
        return redirect(url_for('login'))

    cart = session.get('cart', {})

    item_id = str(item_id)

    if item_id in cart:

        action = request.form.get('action')

        if action == 'increase':
            cart[item_id] += 1

        elif action == 'decrease':
            cart[item_id] -= 1

            if cart[item_id] <= 0:
                del cart[item_id]

    session['cart'] = cart

    flash('Cart updated successfully!')

    return redirect(url_for('view_cart'))
@app.route('/remove-from-cart/<int:item_id>', methods=['POST'])
def remove_from_cart(item_id):
    if 'user_id' not in session or session['role'] != 'student':
        return redirect(url_for('login'))

    cart = session.get('cart', {})

    item_id = str(item_id)

    if item_id in cart:
        del cart[item_id]

    session['cart'] = cart

    flash('Meal removed from your cart.')

    return redirect(url_for('view_cart'))
@app.route('/checkout')
def checkout():
    if 'user_id' not in session or session['role'] != 'student':
        return redirect(url_for('login'))

    cart = session.get('cart', {})

    if not cart:
        flash('Your cart is empty.')
        return redirect(url_for('view_cart'))

    connection = get_db_connection()

    cart_items = []
    total = 0

    for item_id, quantity in cart.items():

        item = connection.execute(
            'SELECT * FROM menu_items WHERE id = ? AND available = 1',
            (item_id,)
        ).fetchone()

        if item is not None:
            item = dict(item)
            item['quantity'] = quantity

            cart_items.append(item)

            total += item['price'] * quantity

    connection.close()

    return render_template(
        'checkout.html',
        cart_items=cart_items,
        total=total
    )
@app.route('/place-order', methods=['POST'])
def place_order():
    if 'user_id' not in session or session['role'] != 'student':
        return redirect(url_for('login'))

    cart = session.get('cart', {})

    if not cart:
        flash('Your cart is empty.')
        return redirect(url_for('view_cart'))

    connection = get_db_connection()

    try:
        cart_items = []
        total = 0

        for item_id, quantity in cart.items():

            item = connection.execute(
                'SELECT * FROM menu_items WHERE id = ? AND available = 1',
                (item_id,)
            ).fetchone()

            if item is None or quantity < 1:
                flash('One or more meals are unavailable.')
                connection.close()
                return redirect(url_for('view_cart'))

            item = dict(item)
            cart_items.append((item, quantity))

            total += item['price'] * quantity

        connection.execute('BEGIN')

        cursor = connection.execute(
            '''INSERT INTO orders (user_id, total_amount, status, created_at)
               VALUES (?, ?, ?, datetime('now', 'localtime'))''',
            (session['user_id'], total, 'Pending')
        )

        order_id = cursor.lastrowid
        vendor_ids = set()

        for item, quantity in cart_items:
            vendor_ids.add(item['vendor_id'])

        for vendor_id in vendor_ids:

            connection.execute(
                '''INSERT INTO vendor_orders
                   (order_id, vendor_id, status)
                   VALUES (?, ?, ?)''',
                (order_id, vendor_id, 'Pending')
            )

        for item, quantity in cart_items:

            connection.execute(
                '''INSERT INTO order_items
                   (order_id, menu_item_id, quantity, price)
                   VALUES (?, ?, ?, ?)''',
                (order_id, item['id'], quantity, item['price'])
            )

        connection.commit()

        session.pop('cart', None)

        return redirect(url_for('order_confirmation', order_id=order_id))

    except Exception as error:
        connection.rollback()
        print('Order error:', error)
        flash('Something went wrong. Please try again.')

    finally:
        connection.close()

    return redirect(url_for('view_cart'))
@app.route('/order-confirmation/<int:order_id>')
def order_confirmation(order_id):
    if 'user_id' not in session or session['role'] != 'student':
        return redirect(url_for('login'))

    connection = get_db_connection()

    order = connection.execute(
        'SELECT * FROM orders WHERE id = ? AND user_id = ?',
        (order_id, session['user_id'])
    ).fetchone()

    if order is None:
        connection.close()
        return redirect(url_for('student_dashboard'))

    order_items = connection.execute(
        '''SELECT menu_items.name, order_items.price, order_items.quantity
           FROM order_items
           JOIN menu_items ON order_items.menu_item_id = menu_items.id
           WHERE order_items.order_id = ?''',
        (order_id,)
    ).fetchall()

    connection.close()

    order_reference = f"CE-{order['id']:06d}"

    return render_template(
        'order_confirmation.html',
        order=order,
        order_items=order_items,
        total=order['total_amount'],
        order_reference=order_reference
    )
if __name__ == '__main__':
    app.run(debug=True)
