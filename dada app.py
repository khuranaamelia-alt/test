from flask import Flask, render_template, request, redirect, url_for, session, flash
import json

app = Flask(__name__)
app.secret_key = 'your-secret-key-change-in-production'

# Restaurant data with menus
RESTAURANTS = {
    'italian': {
        'name': 'Bella Italia',
        'cuisine': 'Italian',
        'description': 'Authentic Italian cuisine with fresh ingredients',
        'menu': [
            {'id': 1, 'name': 'Margherita Pizza', 'description': 'Classic tomato, mozzarella, and basil', 'price': 12.99},
            {'id': 2, 'name': 'Spaghetti Carbonara', 'description': 'Creamy pasta with bacon and parmesan', 'price': 15.99},
            {'id': 3, 'name': 'Lasagna', 'description': 'Layered pasta with meat sauce and cheese', 'price': 16.99},
            {'id': 4, 'name': 'Chicken Parmesan', 'description': 'Breaded chicken with marinara and mozzarella', 'price': 18.99},
            {'id': 5, 'name': 'Tiramisu', 'description': 'Classic Italian dessert', 'price': 7.99},
            {'id': 6, 'name': 'Caesar Salad', 'description': 'Fresh romaine with caesar dressing', 'price': 10.99},
        ]
    },
    'mexican': {
        'name': 'El Fiesta',
        'cuisine': 'Mexican',
        'description': 'Spicy and flavorful Mexican dishes',
        'menu': [
            {'id': 1, 'name': 'Beef Tacos', 'description': 'Three soft tacos with seasoned beef', 'price': 11.99},
            {'id': 2, 'name': 'Chicken Burrito', 'description': 'Large burrito with rice, beans, and chicken', 'price': 13.99},
            {'id': 3, 'name': 'Enchiladas', 'description': 'Three cheese enchiladas with sauce', 'price': 14.99},
            {'id': 4, 'name': 'Nachos Supreme', 'description': 'Loaded nachos with beef, cheese, and jalapeños', 'price': 12.99},
            {'id': 5, 'name': 'Quesadilla', 'description': 'Grilled flour tortilla with cheese and chicken', 'price': 10.99},
            {'id': 6, 'name': 'Churros', 'description': 'Fried dough with cinnamon sugar', 'price': 6.99},
        ]
    },
    'japanese': {
        'name': 'Sakura Sushi',
        'cuisine': 'Japanese',
        'description': 'Fresh sushi and traditional Japanese cuisine',
        'menu': [
            {'id': 1, 'name': 'Salmon Roll', 'description': 'Fresh salmon with rice and nori', 'price': 8.99},
            {'id': 2, 'name': 'California Roll', 'description': 'Crab, avocado, and cucumber', 'price': 7.99},
            {'id': 3, 'name': 'Dragon Roll', 'description': 'Eel and avocado topped with eel sauce', 'price': 14.99},
            {'id': 4, 'name': 'Chicken Teriyaki', 'description': 'Grilled chicken with teriyaki sauce and rice', 'price': 16.99},
            {'id': 5, 'name': 'Miso Soup', 'description': 'Traditional Japanese soup', 'price': 4.99},
            {'id': 6, 'name': 'Edamame', 'description': 'Steamed soybeans with salt', 'price': 5.99},
        ]
    }
}

@app.route('/')
def home():
    return render_template('home.html', restaurants=RESTAURANTS)

@app.route('/restaurant/<restaurant_id>')
def restaurant(restaurant_id):
    if restaurant_id not in RESTAURANTS:
        flash('Restaurant not found', 'error')
        return redirect(url_for('home'))
    
    restaurant = RESTAURANTS[restaurant_id]
    cart = session.get('cart', {})
    restaurant_cart = cart.get(restaurant_id, {})
    
    # Calculate cart total
    cart_total = sum(item['price'] * item['quantity'] for item in restaurant_cart.values())
    
    return render_template('restaurant.html', 
                         restaurant_id=restaurant_id,
                         restaurant=restaurant,
                         cart=restaurant_cart,
                         cart_total=cart_total)

@app.route('/add_to_cart/<restaurant_id>', methods=['POST'])
def add_to_cart(restaurant_id):
    if restaurant_id not in RESTAURANTS:
        flash('Restaurant not found', 'error')
        return redirect(url_for('home'))
    
    item_id = int(request.form.get('item_id'))
    quantity = int(request.form.get('quantity', 1))
    
    # Find the menu item
    menu_item = None
    for item in RESTAURANTS[restaurant_id]['menu']:
        if item['id'] == item_id:
            menu_item = item
            break
    
    if not menu_item:
        flash('Item not found', 'error')
        return redirect(url_for('restaurant', restaurant_id=restaurant_id))
    
    # Initialize cart if it doesn't exist
    if 'cart' not in session:
        session['cart'] = {}
    
    if restaurant_id not in session['cart']:
        session['cart'][restaurant_id] = {}
    
    # Add item to cart
    cart_item_key = str(item_id)
    if cart_item_key in session['cart'][restaurant_id]:
        session['cart'][restaurant_id][cart_item_key]['quantity'] += quantity
    else:
        session['cart'][restaurant_id][cart_item_key] = {
            'name': menu_item['name'],
            'price': menu_item['price'],
            'quantity': quantity
        }
    
    session.modified = True
    flash(f'{menu_item["name"]} added to cart!', 'success')
    return redirect(url_for('restaurant', restaurant_id=restaurant_id))

@app.route('/remove_from_cart/<restaurant_id>/<int:item_id>', methods=['POST'])
def remove_from_cart(restaurant_id, item_id):
    if 'cart' in session and restaurant_id in session['cart']:
        cart_item_key = str(item_id)
        if cart_item_key in session['cart'][restaurant_id]:
            del session['cart'][restaurant_id][cart_item_key]
            session.modified = True
            flash('Item removed from cart', 'success')
    
    return redirect(url_for('restaurant', restaurant_id=restaurant_id))

@app.route('/view_cart/<restaurant_id>')
def view_cart(restaurant_id):
    if restaurant_id not in RESTAURANTS:
        flash('Restaurant not found', 'error')
        return redirect(url_for('home'))
    
    restaurant = RESTAURANTS[restaurant_id]
    cart = session.get('cart', {}).get(restaurant_id, {})
    
    # Calculate total
    total = sum(item['price'] * item['quantity'] for item in cart.values())
    
    return render_template('cart.html', 
                         restaurant_id=restaurant_id,
                         restaurant=restaurant,
                         cart=cart,
                         total=total)

@app.route('/checkout/<restaurant_id>', methods=['GET', 'POST'])
def checkout(restaurant_id):
    if restaurant_id not in RESTAURANTS:
        flash('Restaurant not found', 'error')
        return redirect(url_for('home'))
    
    cart = session.get('cart', {}).get(restaurant_id, {})
    
    if not cart:
        flash('Your cart is empty', 'error')
        return redirect(url_for('restaurant', restaurant_id=restaurant_id))
    
    if request.method == 'POST':
        # Get customer info
        name = request.form.get('name')
        phone = request.form.get('phone')
        address = request.form.get('address')
        
        if not all([name, phone, address]):
            flash('Please fill in all fields', 'error')
            return render_template('checkout.html', 
                                 restaurant_id=restaurant_id,
                                 restaurant=RESTAURANTS[restaurant_id],
                                 cart=cart,
                                 total=sum(item['price'] * item['quantity'] for item in cart.values()))
        
        # Clear cart
        if 'cart' in session and restaurant_id in session['cart']:
            del session['cart'][restaurant_id]
            session.modified = True
        
        # Store order info for confirmation
        order_total = sum(item['price'] * item['quantity'] for item in cart.values())
        order_info = {
            'name': name,
            'phone': phone,
            'address': address,
            'items': cart,
            'total': order_total
        }
        
        return render_template('order_confirmation.html',
                             restaurant_id=restaurant_id,
                             restaurant=RESTAURANTS[restaurant_id],
                             order_info=order_info)
    
    # GET request - show checkout form
    total = sum(item['price'] * item['quantity'] for item in cart.values())
    return render_template('checkout.html',
                         restaurant_id=restaurant_id,
                         restaurant=RESTAURANTS[restaurant_id],
                         cart=cart,
                         total=total)

if __name__ == '__main__':
    app.run(debug=True)

