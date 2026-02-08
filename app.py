import os
from datetime import datetime, timedelta
from flask import Flask, render_template, request, redirect, url_for, flash, jsonify, send_from_directory
from flask_login import login_user, logout_user, login_required, current_user
from werkzeug.utils import secure_filename
import secrets
from PIL import Image

from config import Config
from models import db, login_manager, bcrypt, init_extensions
from models.user import User
from models.menu import MenuCategory, MenuItem
from models.order import Order, OrderItem

# Initialize Flask app
app = Flask(__name__)
app.config.from_object(Config)

# Initialize extensions
init_extensions(app)

# Create admin user if it doesn't exist
with app.app_context():
    if not User.query.filter_by(email='admin@myfoodbyhilda.com').first():
        admin = User(
            email='admin@myfoodbyhilda.com',
            username='admin',
            first_name='Hilda',
            last_name='Baci',
            phone='+2348123456789',
            address='Victoria Island, Lagos',
            is_admin=True
        )
        admin.password = 'Admin123!'  # Change in production!
        db.session.add(admin)
        db.session.commit()

# Helper functions
def save_image(image_file, folder='menu_items'):
    """Save uploaded image and return filename"""
    if image_file and image_file.filename:
        random_hex = secrets.token_hex(8)
        _, f_ext = os.path.splitext(image_file.filename)
        filename = random_hex + f_ext
        filepath = os.path.join(app.config['UPLOAD_FOLDER'], folder, filename)
        
        # Create directory if it doesn't exist
        os.makedirs(os.path.dirname(filepath), exist_ok=True)
        
        # Resize image
        output_size = (800, 600)
        try:
            i = Image.open(image_file)
            i.thumbnail(output_size)
            i.save(filepath)
            return filename
        except Exception as e:
            print(f"Error saving image: {e}")
            return None
    return None

def generate_order_number():
    """Generate unique order number"""
    timestamp = datetime.now().strftime('%Y%m%d')
    random_part = secrets.token_hex(3).upper()
    return f"ORD{timestamp}{random_part}"

def get_order_stats(user_id=None):
    """Get order statistics"""
    query = Order.query
    if user_id:
        query = query.filter_by(user_id=user_id)
    
    orders = query.all()
    
    return {
        'total': len(orders),
        'pending': len([o for o in orders if o.status == 'pending']),
        'confirmed': len([o for o in orders if o.status == 'confirmed']),
        'preparing': len([o for o in orders if o.status == 'preparing']),
        'ready': len([o for o in orders if o.status == 'ready']),
        'delivered': len([o for o in orders if o.status == 'delivered']),
        'cancelled': len([o for o in orders if o.status == 'cancelled']),
        'paid': len([o for o in orders if o.payment_status == 'paid']),
        'revenue': sum(o.total_amount for o in orders if o.payment_status == 'paid')
    }

# Routes
@app.route('/')
def index():
    """Home page"""
    featured_items = MenuItem.query.filter_by(is_featured=True, is_available=True).limit(6).all()
    categories = MenuCategory.query.filter_by(is_active=True).order_by(MenuCategory.display_order).all()
    return render_template('index.html', featured_items=featured_items, categories=categories)

@app.route('/about')
def about():
    """About page"""
    return render_template('about.html')

@app.route('/menu')
def menu():
    """Menu page"""
    category_id = request.args.get('category', type=int)
    categories = MenuCategory.query.filter_by(is_active=True).order_by(MenuCategory.display_order).all()
    
    # Get items for each category
    for category in categories:
        category.items = MenuItem.query.filter_by(
            category_id=category.id, 
            is_available=True
        ).all()
    
    return render_template('menu.html', categories=categories, active_category=category_id)

@app.route('/contact', methods=['GET', 'POST'])
def contact():
    """Contact page"""
    if request.method == 'POST':
        name = request.form.get('name')
        email = request.form.get('email')
        subject = request.form.get('subject')
        message = request.form.get('message')
        
        # Simple contact form handling
        flash('Thank you for your message! We will get back to you soon.', 'success')
        return redirect(url_for('contact'))
    
    return render_template('contact.html')

@app.route('/search')
def search():
    """Search page"""
    query = request.args.get('q', '').strip()
    results = []
    
    if query and len(query) >= 2:
        # Search in menu items
        results = MenuItem.query.filter(
            (MenuItem.name.ilike(f'%{query}%')) |
            (MenuItem.description.ilike(f'%{query}%')) |
            (MenuItem.ingredients.ilike(f'%{query}%'))
        ).filter_by(is_available=True).all()
    
    return render_template('search.html', query=query, results=results)

@app.route('/uploads/<path:folder>/<filename>')
def uploaded_file(folder, filename):
    """Serve uploaded files"""
    return send_from_directory(os.path.join(app.config['UPLOAD_FOLDER'], folder), filename)

# Auth routes
@app.route('/login', methods=['GET', 'POST'])
def login():
    """Login page"""
    if current_user.is_authenticated:
        return redirect(url_for('dashboard'))
    
    if request.method == 'POST':
        email = request.form.get('email')
        password = request.form.get('password')
        remember = True if request.form.get('remember') else False
        
        user = User.query.filter_by(email=email).first()
        
        if user and user.verify_password(password):
            if user.is_active:
                login_user(user, remember=remember)
                next_page = request.args.get('next')
                flash('Login successful!', 'success')
                return redirect(next_page) if next_page else redirect(url_for('dashboard'))
            else:
                flash('Your account has been deactivated', 'danger')
        else:
            flash('Invalid email or password', 'danger')
    
    return render_template('login.html')

@app.route('/signup', methods=['GET', 'POST'])
def signup():
    """Signup page"""
    if current_user.is_authenticated:
        return redirect(url_for('dashboard'))
    
    if request.method == 'POST':
        email = request.form.get('email')
        username = request.form.get('username')
        password = request.form.get('password')
        confirm_password = request.form.get('confirm_password')
        first_name = request.form.get('first_name')
        last_name = request.form.get('last_name')
        phone = request.form.get('phone')
        
        # Validation
        errors = []
        if password != confirm_password:
            errors.append('Passwords do not match')
        
        if User.query.filter_by(email=email).first():
            errors.append('Email already registered')
        
        if User.query.filter_by(username=username).first():
            errors.append('Username already taken')
        
        if len(password) < 8:
            errors.append('Password must be at least 8 characters long')
        
        if errors:
            for error in errors:
                flash(error, 'danger')
            return redirect(url_for('signup'))
        
        # Create user
        user = User(
            email=email,
            username=username,
            first_name=first_name,
            last_name=last_name,
            phone=phone
        )
        user.password = password
        
        # Check if it's an admin email
        if email in app.config['ADMIN_EMAILS']:
            user.is_admin = True
        
        db.session.add(user)
        db.session.commit()
        
        flash('Account created successfully! Please login.', 'success')
        return redirect(url_for('login'))
    
    return render_template('signup.html')

@app.route('/logout')
@login_required
def logout():
    """Logout user"""
    logout_user()
    flash('You have been logged out', 'info')
    return redirect(url_for('index'))

# Dashboard routes
@app.route('/dashboard')
@login_required
def dashboard():
    """Dashboard based on user role"""
    if current_user.is_admin:
        return redirect(url_for('admin_dashboard'))
    else:
        return redirect(url_for('customer_dashboard'))

@app.route('/customer/dashboard')
@login_required
def customer_dashboard():
    """Customer dashboard"""
    if current_user.is_admin:
        return redirect(url_for('admin_dashboard'))
    
    # Get recent orders
    recent_orders = Order.query.filter_by(user_id=current_user.id).order_by(Order.created_at.desc()).limit(5).all()
    
    # Get order statistics
    stats = get_order_stats(current_user.id)
    
    return render_template('customer/dashboard.html', 
                         orders=recent_orders,
                         stats=stats)

@app.route('/customer/orders')
@login_required
def customer_orders():
    """Customer orders page"""
    if current_user.is_admin:
        return redirect(url_for('admin_dashboard'))
    
    orders = Order.query.filter_by(user_id=current_user.id).order_by(Order.created_at.desc()).all()
    
    return render_template('customer/orders.html', orders=orders)

@app.route('/customer/profile', methods=['GET', 'POST'])
@login_required
def customer_profile():
    """Customer profile page"""
    if current_user.is_admin:
        return redirect(url_for('admin_dashboard'))
    
    if request.method == 'POST':
        current_user.first_name = request.form.get('first_name')
        current_user.last_name = request.form.get('last_name')
        current_user.phone = request.form.get('phone')
        current_user.address = request.form.get('address')
        
        db.session.commit()
        flash('Profile updated successfully!', 'success')
        return redirect(url_for('customer_profile'))
    
    # Get order statistics for the customer
    stats = get_order_stats(current_user.id)
    
    return render_template('customer/profile.html',
                         total_orders=stats['total'],
                         pending_orders=stats['pending'],
                         delivered_orders=stats['delivered'],
                         cancelled_orders=stats['cancelled'])

# Admin routes
@app.route('/admin/dashboard')
@login_required
def admin_dashboard():
    """Admin dashboard"""
    if not current_user.is_admin:
        flash('Access denied', 'danger')
        return redirect(url_for('customer_dashboard'))
    
    # Statistics
    stats = get_order_stats()
    
    # Recent orders with customer info
    recent_orders = Order.query.order_by(Order.created_at.desc()).limit(10).all()
    
    # Get categories for quick actions
    categories = MenuCategory.query.all()
    
    # Today's stats
    today = datetime.now().date()
    today_start = datetime.combine(today, datetime.min.time())
    today_end = datetime.combine(today, datetime.max.time())
    
    orders_today = Order.query.filter(
        Order.created_at.between(today_start, today_end)
    ).count()
    
    revenue_today = db.session.query(db.func.sum(Order.total_amount)).filter(
        Order.created_at.between(today_start, today_end),
        Order.payment_status == 'paid'
    ).scalar() or 0
    
    new_customers_today = User.query.filter(
        User.created_at.between(today_start, today_end),
        User.is_admin == False
    ).count()
    
    return render_template('admin/dashboard.html',
                         total_orders=stats['total'],
                         pending_orders=stats['pending'],
                         total_customers=User.query.filter_by(is_admin=False).count(),
                         total_revenue=stats['revenue'],
                         recent_orders=recent_orders,
                         categories=categories,
                         orders_today=orders_today,
                         revenue_today=revenue_today,
                         new_customers_today=new_customers_today)

@app.route('/admin/menu', methods=['GET', 'POST'])
@login_required
def admin_menu():
    """Menu management"""
    if not current_user.is_admin:
        flash('Access denied', 'danger')
        return redirect(url_for('customer_dashboard'))
    
    if request.method == 'POST':
        action = request.form.get('action')
        
        if action == 'add_category':
            category = MenuCategory(
                name=request.form.get('name'),
                description=request.form.get('description'),
                display_order=request.form.get('display_order', 0, type=int),
                is_active=True
            )
            db.session.add(category)
            flash('Category added successfully!', 'success')
        
        elif action == 'add_item':
            item = MenuItem(
                name=request.form.get('name'),
                description=request.form.get('description'),
                price=request.form.get('price', type=float),
                category_id=request.form.get('category_id', type=int),
                ingredients=request.form.get('ingredients'),
                cooking_time=request.form.get('cooking_time', type=int),
                calories=request.form.get('calories', type=int),
                is_featured=True if request.form.get('is_featured') else False,
                is_available=True
            )
            
            # Handle image upload
            if 'image' in request.files:
                image_file = request.files['image']
                if image_file and image_file.filename:
                    filename = save_image(image_file)
                    if filename:
                        item.image_url = filename
            
            db.session.add(item)
            flash('Menu item added successfully!', 'success')
        
        elif action == 'edit_category':
            category_id = request.form.get('category_id', type=int)
            category = MenuCategory.query.get_or_404(category_id)
            category.name = request.form.get('name')
            category.description = request.form.get('description')
            category.display_order = request.form.get('display_order', 0, type=int)
            category.is_active = True if request.form.get('is_active') else False
            flash('Category updated successfully!', 'success')
        
        elif action == 'edit_item':
            item_id = request.form.get('item_id', type=int)
            item = MenuItem.query.get_or_404(item_id)
            item.name = request.form.get('name')
            item.description = request.form.get('description')
            item.price = request.form.get('price', type=float)
            item.category_id = request.form.get('category_id', type=int)
            item.ingredients = request.form.get('ingredients')
            item.cooking_time = request.form.get('cooking_time', type=int)
            item.calories = request.form.get('calories', type=int)
            item.is_featured = True if request.form.get('is_featured') else False
            item.is_available = True if request.form.get('is_available') else False
            
            # Handle image upload
            if 'image' in request.files:
                image_file = request.files['image']
                if image_file and image_file.filename:
                    filename = save_image(image_file)
                    if filename:
                        item.image_url = filename
            
            flash('Menu item updated successfully!', 'success')
        
        db.session.commit()
        return redirect(url_for('admin_menu'))
    
    categories = MenuCategory.query.order_by(MenuCategory.display_order).all()
    menu_items = MenuItem.query.all()
    
    return render_template('admin/menu_management.html',
                         categories=categories,
                         menu_items=menu_items)

@app.route('/admin/orders')
@login_required
def admin_orders():
    """Order management"""
    if not current_user.is_admin:
        flash('Access denied', 'danger')
        return redirect(url_for('customer_dashboard'))
    
    status_filter = request.args.get('status')
    if status_filter:
        orders = Order.query.filter_by(status=status_filter).order_by(Order.created_at.desc()).all()
    else:
        orders = Order.query.order_by(Order.created_at.desc()).all()
    
    return render_template('admin/orders.html', orders=orders)

@app.route('/admin/order/<int:order_id>/update', methods=['POST'])
@login_required
def update_order_status(order_id):
    """Update order status"""
    if not current_user.is_admin:
        return jsonify({'error': 'Access denied'}), 403
    
    order = Order.query.get_or_404(order_id)
    new_status = request.json.get('status')
    
    if new_status in ['pending', 'confirmed', 'preparing', 'ready', 'delivered', 'cancelled']:
        order.status = new_status
        order.updated_at = datetime.utcnow()
        db.session.commit()
        return jsonify({'success': True, 'new_status': new_status})
    
    return jsonify({'error': 'Invalid status'}), 400

@app.route('/admin/order/<int:order_id>/details')
@login_required
def admin_order_details(order_id):
    """Get order details for admin"""
    if not current_user.is_admin:
        return jsonify({'error': 'Access denied'}), 403
    
    order = Order.query.get_or_404(order_id)
    
    return jsonify({
        'id': order.id,
        'order_number': order.order_number,
        'customer_name': order.customer.get_full_name() if order.customer else 'Guest',
        'customer_email': order.customer.email if order.customer else '',
        'customer_phone': order.customer.phone if order.customer else '',
        'status': order.status,
        'payment_status': order.payment_status,
        'total_amount': order.total_amount,
        'delivery_address': order.delivery_address,
        'special_instructions': order.special_instructions,
        'created_at': order.created_at.isoformat(),
        'items': [{
            'name': item.menu_item.name if item.menu_item else 'Unknown Item',
            'quantity': item.quantity,
            'price': item.price,
            'special_requests': item.special_requests
        } for item in order.items]
    })

# API endpoints
@app.route('/api/menu/categories', methods=['GET'])
def get_categories():
    """Get all menu categories"""
    categories = MenuCategory.query.filter_by(is_active=True).all()
    return jsonify([{
        'id': c.id,
        'name': c.name,
        'description': c.description,
        'image_url': c.image_url
    } for c in categories])

@app.route('/api/menu/items', methods=['GET'])
def get_menu_items():
    """Get all menu items"""
    category_id = request.args.get('category_id')
    if category_id:
        items = MenuItem.query.filter_by(category_id=category_id, is_available=True).all()
    else:
        items = MenuItem.query.filter_by(is_available=True).all()
    
    return jsonify([{
        'id': i.id,
        'name': i.name,
        'description': i.description,
        'price': i.price,
        'image_url': i.image_url,
        'category_id': i.category_id,
        'ingredients': i.ingredients,
        'cooking_time': i.cooking_time,
        'calories': i.calories
    } for i in items])

@app.route('/api/order/create', methods=['POST'])
@login_required
def create_order():
    """Create a new order"""
    try:
        data = request.json
        cart_items = data.get('cart_items', [])
        delivery_address = data.get('delivery_address')
        special_instructions = data.get('special_instructions', '')
        
        if not cart_items:
            return jsonify({'error': 'Cart is empty'}), 400
        
        # Generate order number
        order_number = generate_order_number()
        
        # Create order
        order = Order(
            order_number=order_number,
            user_id=current_user.id,
            total_amount=0,
            delivery_address=delivery_address or current_user.address,
            special_instructions=special_instructions,
            status='pending',
            payment_status='pending'
        )
        
        # Calculate total and add items
        total = 0
        for item in cart_items:
            menu_item = MenuItem.query.get(item['id'])
            if menu_item and menu_item.is_available:
                order_item = OrderItem(
                    menu_item_id=menu_item.id,
                    quantity=item['quantity'],
                    price=menu_item.price,
                    special_requests=item.get('special_requests', '')
                )
                order.items.append(order_item)
                total += menu_item.price * item['quantity']
        
        order.total_amount = total
        
        db.session.add(order)
        db.session.commit()
        
        return jsonify({
            'success': True,
            'order_id': order.id,
            'order_number': order.order_number,
            'total_amount': order.total_amount
        })
    
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500

@app.route('/api/order/<int:order_id>/details')
@login_required
def get_order_details(order_id):
    """Get order details"""
    order = Order.query.get_or_404(order_id)
    
    # Check if user has permission to view this order
    if not current_user.is_admin and order.user_id != current_user.id:
        return jsonify({'error': 'Access denied'}), 403
    
    return jsonify({
        'id': order.id,
        'order_number': order.order_number,
        'status': order.status,
        'payment_status': order.payment_status,
        'total_amount': order.total_amount,
        'delivery_address': order.delivery_address,
        'special_instructions': order.special_instructions,
        'created_at': order.created_at.isoformat(),
        'items': [{
            'name': item.menu_item.name if item.menu_item else 'Unknown Item',
            'quantity': item.quantity,
            'price': item.price,
            'special_requests': item.special_requests
        } for item in order.items]
    })

@app.route('/api/category/<int:category_id>', methods=['GET', 'DELETE'])
@login_required
def category_api(category_id):
    """Get or delete category"""
    if not current_user.is_admin:
        return jsonify({'error': 'Access denied'}), 403
    
    category = MenuCategory.query.get_or_404(category_id)
    
    if request.method == 'GET':
        return jsonify({
            'id': category.id,
            'name': category.name,
            'description': category.description,
            'display_order': category.display_order,
            'is_active': category.is_active
        })
    
    elif request.method == 'DELETE':
        try:
            # Delete all items in category first
            MenuItem.query.filter_by(category_id=category_id).delete()
            db.session.delete(category)
            db.session.commit()
            return jsonify({'success': True})
        except Exception as e:
            db.session.rollback()
            return jsonify({'error': str(e)}), 500

@app.route('/api/menu-item/<int:item_id>', methods=['GET', 'DELETE'])
@login_required
def menu_item_api(item_id):
    """Get or delete menu item"""
    if not current_user.is_admin:
        return jsonify({'error': 'Access denied'}), 403
    
    item = MenuItem.query.get_or_404(item_id)
    
    if request.method == 'GET':
        return jsonify({
            'id': item.id,
            'name': item.name,
            'description': item.description,
            'price': item.price,
            'category_id': item.category_id,
            'ingredients': item.ingredients,
            'cooking_time': item.cooking_time,
            'calories': item.calories,
            'is_featured': item.is_featured,
            'is_available': item.is_available,
            'image_url': item.image_url
        })
    
    elif request.method == 'DELETE':
        try:
            # Delete order items referencing this menu item
            OrderItem.query.filter_by(menu_item_id=item_id).delete()
            db.session.delete(item)
            db.session.commit()
            return jsonify({'success': True})
        except Exception as e:
            db.session.rollback()
            return jsonify({'error': str(e)}), 500

@app.route('/api/user/profile', methods=['PUT'])
@login_required
def update_user_profile():
    """Update user profile via API"""
    try:
        data = request.json
        
        if 'first_name' in data:
            current_user.first_name = data['first_name']
        if 'last_name' in data:
            current_user.last_name = data['last_name']
        if 'phone' in data:
            current_user.phone = data['phone']
        if 'address' in data:
            current_user.address = data['address']
        
        db.session.commit()
        
        return jsonify({
            'success': True,
            'message': 'Profile updated successfully',
            'user': {
                'first_name': current_user.first_name,
                'last_name': current_user.last_name,
                'email': current_user.email,
                'phone': current_user.phone
            }
        })
    
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500

@app.route('/api/user/change-password', methods=['POST'])
@login_required
def change_password():
    """Change user password"""
    try:
        data = request.json
        current_password = data.get('current_password')
        new_password = data.get('new_password')
        confirm_password = data.get('confirm_password')
        
        # Validation
        if not all([current_password, new_password, confirm_password]):
            return jsonify({'error': 'All fields are required'}), 400
        
        if new_password != confirm_password:
            return jsonify({'error': 'New passwords do not match'}), 400
        
        if len(new_password) < 8:
            return jsonify({'error': 'New password must be at least 8 characters'}), 400
        
        # Verify current password
        if not current_user.verify_password(current_password):
            return jsonify({'error': 'Current password is incorrect'}), 400
        
        # Update password
        current_user.password = new_password
        db.session.commit()
        
        return jsonify({'success': True, 'message': 'Password updated successfully'})
    
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500

@app.route('/api/order/<int:order_id>/cancel', methods=['POST'])
@login_required
def cancel_order(order_id):
    """Cancel an order"""
    order = Order.query.get_or_404(order_id)
    
    # Check if user has permission to cancel this order
    if not current_user.is_admin and order.user_id != current_user.id:
        return jsonify({'error': 'Access denied'}), 403
    
    # Only allow cancellation for pending or confirmed orders
    if order.status not in ['pending', 'confirmed']:
        return jsonify({'error': 'Order cannot be cancelled at this stage'}), 400
    
    order.status = 'cancelled'
    order.updated_at = datetime.utcnow()
    db.session.commit()
    
    return jsonify({'success': True, 'message': 'Order cancelled successfully'})

@app.route('/api/category/<int:category_id>/items')
def get_category_items(category_id):
    """Get all items in a category"""
    items = MenuItem.query.filter_by(category_id=category_id, is_available=True).all()
    return jsonify([{
        'id': item.id,
        'name': item.name,
        'description': item.description,
        'price': item.price,
        'image_url': item.image_url
    } for item in items])

@app.route('/api/orders/today')
@login_required
def get_today_orders():
    """Get today's orders"""
    if not current_user.is_admin:
        return jsonify({'error': 'Access denied'}), 403
    
    today = datetime.now().date()
    today_start = datetime.combine(today, datetime.min.time())
    today_end = datetime.combine(today, datetime.max.time())
    
    orders = Order.query.filter(
        Order.created_at.between(today_start, today_end)
    ).order_by(Order.created_at.desc()).all()
    
    return jsonify([{
        'id': order.id,
        'order_number': order.order_number,
        'customer_name': order.customer.get_full_name() if order.customer else 'Guest',
        'total_amount': order.total_amount,
        'status': order.status,
        'created_at': order.created_at.isoformat()
    } for order in orders])

@app.route('/api/stats/dashboard')
@login_required
def get_dashboard_stats():
    """Get dashboard statistics"""
    if not current_user.is_admin:
        return jsonify({'error': 'Access denied'}), 403
    
    stats = get_order_stats()
    today = datetime.now().date()
    today_start = datetime.combine(today, datetime.min.time())
    today_end = datetime.combine(today, datetime.max.time())
    
    # Today's orders
    today_orders = Order.query.filter(
        Order.created_at.between(today_start, today_end)
    ).count()
    
    # Today's revenue
    today_revenue = db.session.query(db.func.sum(Order.total_amount)).filter(
        Order.created_at.between(today_start, today_end),
        Order.payment_status == 'paid'
    ).scalar() or 0
    
    # New customers today
    new_customers_today = User.query.filter(
        User.created_at.between(today_start, today_end),
        User.is_admin == False
    ).count()
    
    return jsonify({
        'total_orders': stats['total'],
        'pending_orders': stats['pending'],
        'today_orders': today_orders,
        'today_revenue': today_revenue,
        'total_customers': User.query.filter_by(is_admin=False).count(),
        'new_customers_today': new_customers_today,
        'total_revenue': stats['revenue']
    })

@app.route('/api/search/menu')
def search_menu():
    """Search menu items"""
    query = request.args.get('q', '')
    if not query or len(query) < 2:
        return jsonify([])
    
    items = MenuItem.query.filter(
        MenuItem.name.ilike(f'%{query}%') |
        MenuItem.description.ilike(f'%{query}%') |
        MenuItem.ingredients.ilike(f'%{query}%')
    ).filter_by(is_available=True).limit(10).all()
    
    return jsonify([{
        'id': item.id,
        'name': item.name,
        'description': item.description[:100] + '...' if len(item.description) > 100 else item.description,
        'price': item.price,
        'image_url': item.image_url,
        'category': item.category.name if item.category else 'Uncategorized'
    } for item in items])

@app.route('/api/user/current')
@login_required
def get_current_user():
    """Get current user data"""
    return jsonify({
        'id': current_user.id,
        'email': current_user.email,
        'username': current_user.username,
        'first_name': current_user.first_name,
        'last_name': current_user.last_name,
        'phone': current_user.phone,
        'address': current_user.address,
        'is_admin': current_user.is_admin,
        'created_at': current_user.created_at.isoformat() if current_user.created_at else None
    })

# Error handlers
@app.errorhandler(404)
def not_found_error(error):
    return render_template('404.html'), 404

@app.errorhandler(500)
def internal_error(error):
    db.session.rollback()
    return render_template('500.html'), 500

@app.errorhandler(413)
def request_entity_too_large(error):
    flash('File too large! Maximum file size is 16MB.', 'danger')
    return redirect(request.referrer or url_for('index'))

if __name__ == '__main__':
    # Create upload directories if they don't exist
    upload_dir = os.path.join(app.config['UPLOAD_FOLDER'], 'menu_items')
    os.makedirs(upload_dir, exist_ok=True)
    
    print("Starting Hilda Baci Restaurant Website...")
    print(f"Admin login: admin@myfoodbyhilda.com / Admin123!")
    app.run(debug=True, port=5000)