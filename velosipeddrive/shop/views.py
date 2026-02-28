from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required, user_passes_test
from django.contrib import messages
from django.db.models import Q
from functools import wraps
from PIL import Image
import os

from .models import Product, Cart, CartItem, Category, User, UserRole, Order, OrderItem
from .forms import UserRegistrationForm


def process_image(image_file, max_width=300, max_height=200):
    """Обработать изображение: изменить размер до 300x200px"""
    if not image_file:
        return None
    
    try:
        img = Image.open(image_file)
        img.thumbnail((max_width, max_height), Image.Resampling.LANCZOS)
        
        # Создать новое изображение с нужным размером
        new_img = Image.new('RGB', (max_width, max_height), (255, 255, 255))
        offset = ((max_width - img.width) // 2, (max_height - img.height) // 2)
        new_img.paste(img, offset)
        
        # Сохранить обратно в файл
        new_img.save(image_file.file, 'JPEG', quality=85)
        image_file.file.seek(0)
        return image_file
    except Exception as e:
        messages.error(None, f'Ошибка обработки изображения: {str(e)}')
        return image_file


def get_user_role(user):
    """Получить роль пользователя"""
    try:
        return user.user_role.role
    except (UserRole.DoesNotExist, AttributeError):
        return 'guest'


def is_admin(user):
    """Проверить администратор ли"""
    return get_user_role(user) == 'admin'


def is_manager_or_admin(user):
    """Проверить менеджер или администратор"""
    return get_user_role(user) in ['manager', 'admin']


def admin_required(view_func):
    """Декоратор для проверки админа"""
    @wraps(view_func)
    def wrapper(request, *args, **kwargs):
        if not is_admin(request.user):
            messages.error(request, 'Доступ запрещен')
            return redirect('products')
        return view_func(request, *args, **kwargs)
    return login_required(login_url='login')(wrapper)


def manager_or_admin_required(view_func):
    """Декоратор для проверки менеджера или админа"""
    @wraps(view_func)
    def wrapper(request, *args, **kwargs):
        if not is_manager_or_admin(request.user):
            messages.error(request, 'Доступ запрещен')
            return redirect('products')
        return view_func(request, *args, **kwargs)
    return login_required(login_url='login')(wrapper)


def login_view(request):
    """Вход в систему"""
    if request.user.is_authenticated:
        return redirect('products')
    
    if request.method == 'POST':
        email = request.POST.get('email')
        password = request.POST.get('password')
        user = authenticate(request, username=email, password=password)
        
        if user:
            login(request, user)
            messages.success(request, f'Добро пожаловать!')
            return redirect('products')
        else:
            messages.error(request, 'Неверные данные')
    
    return render(request, 'shop/login.html')


def logout_view(request):
    """Выход из системы"""
    logout(request)
    messages.success(request, 'Вы вышли из системы')
    return redirect('login')


def register_view(request):
    """Регистрация нового пользователя"""
    if request.user.is_authenticated:
        return redirect('products')
    
    if request.method == 'POST':
        form = UserRegistrationForm(request.POST)
        if form.is_valid():
            user = form.save()
            Cart.objects.get_or_create(user=user)
            login(request, user)
            messages.success(request, 'Регистрация успешна!')
            return redirect('products')
    else:
        form = UserRegistrationForm()
    
    return render(request, 'shop/register.html', {'form': form})


def products_view(request):
    """Список товаров с учетом ролей"""
    products = Product.objects.filter(is_active=True)
    user_role = get_user_role(request.user) if request.user.is_authenticated else 'guest'
    
    # Параметры поиска, сортировки, фильтрации
    query = request.GET.get('q', '').strip()
    sort_by = request.GET.get('sort', 'name')
    discount_filter = request.GET.get('discount_range', 'all')
    category_id = request.GET.get('category', '')
    
    # Только менеджеры и админы могут использовать фильтр и поиск
    if user_role in ['manager', 'admin']:
        # Поиск по текстовым полям
        if query:
            products = products.filter(
                Q(name__icontains=query) |
                Q(description__icontains=query) |
                Q(category__name__icontains=query) |
                Q(producer__name__icontains=query) |
                Q(supplier__name__icontains=query)
            )
        
        # Фильтр по скидкам
        if discount_filter != 'all':
            if discount_filter == '0-11':
                products = products.filter(discount_percent__lt=12)
            elif discount_filter == '12-18':
                products = products.filter(discount_percent__gte=12, discount_percent__lt=19)
            elif discount_filter == '19+':
                products = products.filter(discount_percent__gte=19)
        
        # Фильтр по категории
        if category_id:
            products = products.filter(category_id=category_id)
        
        # Сортировка
        if sort_by == 'quantity_asc':
            products = products.order_by('quantity_in_stock')
        elif sort_by == 'quantity_desc':
            products = products.order_by('-quantity_in_stock')
        elif sort_by == 'price_asc':
            products = products.order_by('price')
        elif sort_by == 'price_desc':
            products = products.order_by('-price')
        elif sort_by == 'discount_asc':
            products = products.order_by('discount_percent')
        elif sort_by == 'discount_desc':
            products = products.order_by('-discount_percent')
        else:
            products = products.order_by('name')
    else:
        query = ''
        # Гость и клиент видят только товары в наличии
        products = products.filter(quantity_in_stock__gt=0)
    
    categories = Category.objects.filter(is_active=True)
    
    context = {
        'products': products,
        'categories': categories,
        'query': query,
        'user_role': user_role,
        'can_filter': user_role in ['manager', 'admin'],
        'sort_by': sort_by,
        'discount_filter': discount_filter,
        'category_id': category_id,
    }
    
    return render(request, 'shop/products.html', context)


@login_required(login_url='login')
def cart_view(request):
    """Корзина"""
    cart, _ = Cart.objects.get_or_create(user=request.user)
    
    context = {
        'cart': cart,
        'total': cart.get_total(),
    }
    
    return render(request, 'shop/cart.html', context)


@login_required(login_url='login')
def add_to_cart(request, product_id):
    """Добавить товар в корзину"""
    product = get_object_or_404(Product, id=product_id)
    cart, _ = Cart.objects.get_or_create(user=request.user)
    
    quantity = int(request.POST.get('quantity', 1))
    item, created = CartItem.objects.get_or_create(cart=cart, product=product)
    
    if not created:
        item.quantity += quantity
    else:
        item.quantity = quantity
    
    item.save()
    messages.success(request, f'{product.name} добавлен в корзину')
    
    return redirect('products')


@login_required(login_url='login')
def remove_from_cart(request, item_id):
    """Удалить товар из корзины"""
    item = get_object_or_404(CartItem, id=item_id, cart__user=request.user)
    item.delete()
    messages.success(request, 'Товар удален из корзины')
    
    return redirect('cart')


@login_required(login_url='login')
def checkout(request):
    """Оформление заказа"""
    cart = get_object_or_404(Cart, user=request.user)
    
    if not cart.items.exists():
        messages.error(request, 'Корзина пуста')
        return redirect('cart')
    
    if request.method == 'POST':
        # Здесь будет логика оформления заказа
        messages.success(request, 'Спасибо за покупку!')
        cart.items.all().delete()
        return redirect('products')
    
    context = {
        'cart': cart,
        'total': cart.get_total(),
    }
    
    return render(request, 'shop/checkout.html', context)


@manager_or_admin_required
def orders_view(request):
    """Просмотр заказов (видны только менеджерам и админам)"""
    orders = Order.objects.all().order_by('-order_date')
    
    context = {
        'orders': orders,
    }
    
    return render(request, 'shop/orders.html', context)


@admin_required
def product_add(request):
    """Добавить товар (только админ)"""
    if request.method == 'POST':
        name = request.POST.get('name')
        category_id = request.POST.get('category')
        producer_id = request.POST.get('producer')
        price = request.POST.get('price')
        discount_percent = request.POST.get('discount_percent', 0)
        quantity_in_stock = request.POST.get('quantity_in_stock')
        description = request.POST.get('description')
        image = request.FILES.get('image')
        
        # Обработать изображение (отресайзить до 300x200)
        if image:
            image = process_image(image)
        
        try:
            product = Product.objects.create(
                name=name,
                category_id=category_id,
                producer_id=producer_id,
                price=price,
                discount_percent=discount_percent,
                quantity_in_stock=quantity_in_stock,
                description=description,
                image=image,
                supplier_id=1,  # Дефаулт поставщик
                unit_of_measure_id=1,
            )
            messages.success(request, 'Товар добавлен!')
            return redirect('products')
        except Exception as e:
            messages.error(request, f'Ошибка: {str(e)}')
    
    from .models import Producer
    context = {
        'categories': Category.objects.filter(is_active=True),
        'producers': Producer.objects.filter(is_active=True),
    }
    
    return render(request, 'shop/product_form.html', context)


@admin_required
def product_edit(request, product_id):
    """Редактировать товар (только админ)"""
    product = get_object_or_404(Product, id=product_id)
    
    if request.method == 'POST':
        product.name = request.POST.get('name', product.name)
        product.category_id = request.POST.get('category', product.category_id)
        product.producer_id = request.POST.get('producer', product.producer_id)
        product.price = request.POST.get('price', product.price)
        product.discount_percent = request.POST.get('discount_percent', product.discount_percent)
        product.quantity_in_stock = request.POST.get('quantity_in_stock', product.quantity_in_stock)
        product.description = request.POST.get('description', product.description)
        
        # Обработать изображение при замене
        if request.FILES.get('image'):
            # Удалить старое изображение если оно есть
            if product.image:
                old_image_path = product.image.path
                if os.path.exists(old_image_path):
                    os.remove(old_image_path)
            
            # Обработать новое изображение (отресайзить до 300x200)
            new_image = process_image(request.FILES['image'])
            product.image = new_image
        
        product.save()
        messages.success(request, 'Товар обновлен!')
        return redirect('products')
    
    from .models import Producer
    context = {
        'product': product,
        'categories': Category.objects.filter(is_active=True),
        'producers': Producer.objects.filter(is_active=True),
    }
    
    return render(request, 'shop/product_form.html', context)


@admin_required
def product_delete(request, product_id):
    """Удалить товар (только админ)"""
    product = get_object_or_404(Product, id=product_id)
    
    # Проверяем, есть ли товар в заказах
    from .models import OrderItem
    orders_with_product = OrderItem.objects.filter(product=product).exists()
    
    if request.method == 'POST':
        if orders_with_product:
            messages.error(request, 'Невозможно удалить товар, который присутствует в заказах!')
            return redirect('products')
        
        product.delete()
        messages.success(request, 'Товар удален!')
        return redirect('products')
    
    context = {
        'product': product,
        'has_orders': orders_with_product,
    }
    return render(request, 'shop/product_confirm_delete.html', context)


@admin_required
def order_edit(request, order_id):
    """Редактировать заказ (только админ)"""
    order = get_object_or_404(Order, id=order_id)
    
    if request.method == 'POST':
        status_id = request.POST.get('status')
        order.status_id = status_id
        order.save()
        messages.success(request, 'Заказ обновлен!')
        return redirect('orders')
    
    from .models import OrderStatus
    context = {
        'order': order,
        'statuses': OrderStatus.objects.all(),
    }
    
    return render(request, 'shop/order_form.html', context)


@admin_required
def order_delete(request, order_id):
    """Удалить заказ (только админ)"""
    order = get_object_or_404(Order, id=order_id)
    
    if request.method == 'POST':
        order.delete()
        messages.success(request, 'Заказ удален!')
        return redirect('orders')
    
    return render(request, 'shop/order_confirm_delete.html', {'order': order})


@admin_required
def order_add(request):
    """Добавить новый заказ (только админ)"""
    from .models import OrderStatus, PickupPoint
    
    if request.method == 'POST':
        user_id = request.POST.get('user')
        status_id = request.POST.get('status')
        pickup_point_id = request.POST.get('pickup_point')
        
        try:
            order = Order.objects.create(
                user_id=user_id,
                status_id=status_id,
                final_cost=0,
                pickup_point_id=pickup_point_id or 1,
            )
            messages.success(request, 'Заказ создан!')
            return redirect('orders')
        except Exception as e:
            messages.error(request, f'Ошибка: {str(e)}')
    
    context = {
        'users': User.objects.filter(is_active=True),
        'statuses': OrderStatus.objects.all(),
        'pickup_points': PickupPoint.objects.filter(is_active=True),
    }
    
    return render(request, 'shop/order_add_form.html', context)
