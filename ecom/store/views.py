from django.shortcuts import render, redirect, get_object_or_404
from .models import Product, Category, UserProfile, Order, OrderItem, Customer
from django.contrib.auth import authenticate, login, logout
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import User
from .forms import SignUpForm, UserProfileForm, UserForm, CheckoutForm
from cart.cart import Cart
from django.urls import reverse

def home(request):
    products = Product.objects.all()
    return render(request, 'home.html', {'products': products})

def about(request):
    return render(request, 'about.html')

def login_user(request):
    if request.method == 'POST':
        username = request.POST['username']
        password = request.POST['password']
        user = authenticate(request, username=username, password=password)
        if user is not None:
            login(request, user)
            messages.success(request, "You have logged in successfully.")
            return redirect('home')
        else:
            messages.error(request, "Invalid username or password.")
            return redirect('login')
    else:
        return render(request, 'login.html')

def logout_user(request):
    logout(request)
    messages.success(request, "You have been logged out successfully.")
    return redirect('home')

def register_user(request):
    form = SignUpForm()
    if request.method == 'POST':
        form = SignUpForm(request.POST)
        if form.is_valid():
            user = form.save()
            username = form.cleaned_data.get('username')
            password = form.cleaned_data.get('password1')
            # Automatically log in the user after registration
            user = authenticate(username=username, password=password)
            login(request, user)
            messages.success(request, "Registration successful.")
            return redirect('home')
        else:
            messages.success(request, "Registration failed. Please correct the errors below.")
            return redirect('register')
    else:
        return render(request, 'register.html', {'form': form})

def product(request, pk):
    product = Product.objects.get(id=pk)
    return render(request, 'product.html', {'product': product})

def category(request, foo):
    #replace hyphens with spaces in the category name
    foo = foo.replace('-', ' ')
    #grabbing category from url
    try:
        category = Category.objects.get(name=foo)
        products = Product.objects.filter(category=category)
        return render(request, 'category.html', {'products': products, 'category': category})
    except:
        messages.error(request, "Category not found.")
        return redirect('home')

@login_required
def profile(request):
    """Display user profile"""
    try:
        profile = UserProfile.objects.get(user=request.user)
    except UserProfile.DoesNotExist:
        profile = UserProfile.objects.create(user=request.user)
    
    return render(request, 'profile.html', {'profile': profile})

@login_required
def profile_update(request):
    """Update user profile"""
    try:
        profile = UserProfile.objects.get(user=request.user)
    except UserProfile.DoesNotExist:
        profile = UserProfile.objects.create(user=request.user)
    
    if request.method == 'POST':
        user_form = UserForm(request.POST, instance=request.user)
        profile_form = UserProfileForm(request.POST, request.FILES, instance=profile)
        
        if user_form.is_valid() and profile_form.is_valid():
            user_form.save()
            profile_form.save()
            messages.success(request, "Profile updated successfully!")
            return redirect('profile')
        else:
            messages.error(request, "Please correct the errors below.")
    else:
        user_form = UserForm(instance=request.user)
        profile_form = UserProfileForm(instance=profile)
    
    return render(request, 'profile_update.html', {
        'user_form': user_form,
        'profile_form': profile_form
    })

@login_required
def order_history(request):
    """Display user's order history"""
    # For now, we'll show orders for the current user
    # You might need to create a Customer object for the user first
    try:
        customer = Customer.objects.get(email=request.user.email)
        orders = Order.objects.filter(customer=customer).order_by('-date')
    except Customer.DoesNotExist:
        orders = []
        messages.info(request, "No orders found. Create a customer profile first.")
    
    return render(request, 'order_history.html', {'orders': orders})

@login_required
def order_detail(request, order_id):
    """Display detailed view of a specific order"""
    try:
        customer = Customer.objects.get(email=request.user.email)
        order = get_object_or_404(Order, id=order_id, customer=customer)
        order_items = OrderItem.objects.filter(order=order)
    except Customer.DoesNotExist:
        messages.error(request, "Customer profile not found.")
        return redirect('order_history')
    
    return render(request, 'order_detail.html', {
        'order': order,
        'order_items': order_items
    })

@login_required
def checkout(request):
    """Handle checkout process"""
    cart = Cart(request)
    
    if not cart.cart:
        messages.error(request, "Your cart is empty.")
        return redirect('cart_summary')
    
    if request.method == 'POST':
        form = CheckoutForm(request.POST)
        if form.is_valid():
            # Create or get customer
            customer, created = Customer.objects.get_or_create(
                email=request.user.email,
                defaults={
                    'first_name': request.user.first_name or request.user.username,
                    'last_name': request.user.last_name or '',
                    'phone': form.cleaned_data['phone'],
                    'password': 'dummy'  # You might want to handle this differently
                }
            )
            
            # Create order
            order = Order.objects.create(
                customer=customer,
                total_amount=cart.get_total(),
                address=form.cleaned_data['address'],
                phone=form.cleaned_data['phone'],
                notes=form.cleaned_data['notes']
            )
            
            # Create order items
            for item in cart:
                OrderItem.objects.create(
                    order=order,
                    product=item['product'],
                    quantity=item['quantity'],
                    price=float(item['price'])
                )
            
            # Clear cart
            cart.cart.clear()
            cart.session.modified = True
            
            messages.success(request, f"Order placed successfully! Order number: {order.order_number}")
            return redirect('order_detail', order_id=order.id)
    else:
        # Pre-fill form with user profile data if available
        try:
            profile = UserProfile.objects.get(user=request.user)
            initial_data = {
                'phone': profile.phone,
                'address': profile.address
            }
            form = CheckoutForm(initial=initial_data)
        except UserProfile.DoesNotExist:
            form = CheckoutForm()
    
    return render(request, 'checkout.html', {
        'form': form,
        'cart': cart,
        'total': cart.get_total()
    })

@login_required
def payment(request):
    """Handle payment process"""
    cart = Cart(request)
    
    if not cart.cart:
        messages.error(request, "Your cart is empty.")
        return redirect('cart_summary')
    
    if request.method == 'POST':
        # Process payment (simulated)
        try:
            # Get shipping info from checkout
            shipping_address = request.POST.get('address', '')
            shipping_phone = request.POST.get('phone', '')
            shipping_notes = request.POST.get('notes', '')
            
            # Create or get customer
            customer, created = Customer.objects.get_or_create(
                email=request.user.email,
                defaults={
                    'first_name': request.user.first_name or request.user.username,
                    'last_name': request.user.last_name or '',
                    'phone': shipping_phone,
                    'password': 'dummy'
                }
            )
            
            # Update customer phone if provided
            if shipping_phone and customer.phone != shipping_phone:
                customer.phone = shipping_phone
                customer.save()
            
            # Create order
            order = Order.objects.create(
                customer=customer,
                total_amount=cart.get_total(),
                address=shipping_address,
                phone=shipping_phone,
                notes=shipping_notes,
                status='processing'  # Mark as processing since payment is complete
            )
            
            # Create order items
            for item in cart:
                OrderItem.objects.create(
                    order=order,
                    product=item['product'],
                    quantity=item['quantity'],
                    price=float(item['price'])
                )
            
            # Clear cart
            cart.cart.clear()
            cart.session.modified = True
            
            messages.success(request, f"Payment successful! Order number: {order.order_number}")
            return redirect('home')
            
        except Exception as e:
            messages.error(request, "Payment failed. Please try again.")
            return redirect('payment')
    
    return render(request, 'payment.html', {
        'cart': cart,
        'total': cart.get_total()
    })
        
        
    
   