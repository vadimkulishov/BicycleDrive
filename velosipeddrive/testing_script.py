#!/usr/bin/env python
"""
Скрипт для тестирования основных функций приложения BicycleDrive
Запуск: python manage.py shell < testing_script.py
или через Django shell: exec(open('testing_script.py').read())
"""

import os
import sys
import django
from decimal import Decimal
from datetime import datetime, timedelta

# Инициализация Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'velosipeddrive.settings')
django.setup()

from django.contrib.auth.models import User
from django.db.models import Count, Sum, Avg, Q
from django.utils import timezone
from shop.models import (
    Product, Category, Producer, Supplier, Order, OrderItem, 
    OrderStatus, Cart, CartItem, UserRole, UnitOfMeasure, PickupPoint
)

def print_section(title):
    """Вывести заголовок секции"""
    print("\n" + "=" * 70)
    print(f"  {title}")
    print("=" * 70 + "\n")

def test_database_connection():
    """Тест 1: Проверка подключения к БД"""
    print_section("ТЕСТ 1: ПРОВЕРКА ПОДКЛЮЧЕНИЯ К БД")
    try:
        product_count = Product.objects.count()
        print(f"✓ Подключение к БД успешно")
        print(f"  Всего товаров в системе: {product_count}")
        return True
    except Exception as e:
        print(f"✗ Ошибка подключения: {str(e)}")
        return False

def test_product_queries():
    """Тест 2: Запросы к товарам"""
    print_section("ТЕСТ 2: ЗАПРОСЫ К ТОВАРАМ")
    
    # Активные товары
    active_products = Product.objects.filter(is_active=True)
    print(f"✓ Активные товары: {active_products.count()}")
    
    # Товары со скидкой
    discounted = Product.objects.filter(discount_percent__gt=0)
    print(f"✓ Товары со скидкой: {discounted.count()}")
    
    # Товары по категориям
    categories = Category.objects.filter(is_active=True)
    print(f"✓ Активные категории: {categories.count()}")
    for cat in categories[:3]:
        count = cat.products.filter(is_active=True).count()
        print(f"  - {cat.name}: {count} товаров")
    
    # Анализ цен
    if active_products.exists():
        stats = active_products.aggregate(
            min_price=Sum('price'),  # Упрощенный пример
            avg_price=Avg('price'),
            max_price=Sum('price')
        )
        print(f"✓ Статистика по ценам:")
        print(f"  Средняя цена: {stats['avg_price']:.2f} руб.")

def test_product_details():
    """Тест 3: Детальная информация о товарах"""
    print_section("ТЕСТ 3: ДЕТАЛЬНАЯ ИНФОРМАЦИЯ О ТОВАРАХ")
    
    products = Product.objects.select_related(
        'category', 'producer', 'supplier'
    ).filter(is_active=True)[:3]
    
    for product in products:
        print(f"\nТовар: {product.name}")
        print(f"  ID: {product.id}")
        print(f"  Категория: {product.category.name if product.category else 'N/A'}")
        print(f"  Производитель: {product.producer.name if product.producer else 'N/A'}")
        print(f"  Поставщик: {product.supplier.name if product.supplier else 'N/A'}")
        print(f"  Оригинальная цена: {product.price} руб.")
        print(f"  Скидка: {product.discount_percent}%")
        print(f"  Финальная цена: {product.final_price} руб.")
        print(f"  На складе: {product.quantity_in_stock} шт.")
        print(f"  Активен: {'Да' if product.is_active else 'Нет'}")

def test_inventory_analysis():
    """Тест 4: Анализ остатков товара"""
    print_section("ТЕСТ 4: АНАЛИЗ ОСТАТКОВ ТОВАРА")
    
    # Товары на исходе
    low_stock = Product.objects.filter(
        quantity_in_stock__lt=5, 
        is_active=True
    ).order_by('quantity_in_stock')
    
    print(f"Товары с низким остатком (< 5): {low_stock.count()}")
    for product in low_stock[:5]:
        status = "КРИТИЧНО!" if product.quantity_in_stock == 0 else "Мало"
        print(f"  - {product.name}: {product.quantity_in_stock} шт. [{status}]")
    
    # Статистика остатков
    total_stock = Product.objects.filter(is_active=True).aggregate(
        Sum('quantity_in_stock')
    )['quantity_in_stock__sum'] or 0
    avg_stock = Product.objects.filter(is_active=True).aggregate(
        Avg('quantity_in_stock')
    )['quantity_in_stock__avg'] or 0
    
    print(f"\n✓ Статистика остатков:")
    print(f"  Всего на складе: {total_stock} шт.")
    print(f"  Средний остаток на товар: {avg_stock:.1f} шт.")

def test_orders_queries():
    """Тест 5: Запросы к заказам"""
    print_section("ТЕСТ 5: ЗАПРОСЫ К ЗАКАЗАМ")
    
    # Всего заказов
    total_orders = Order.objects.count()
    print(f"✓ Всего заказов: {total_orders}")
    
    # Заказы по статусам
    try:
        statuses = OrderStatus.objects.all()
        print(f"✓ Статусы заказов ({statuses.count()}):")
        for status in statuses:
            count = Order.objects.filter(status=status).count()
            amount = Order.objects.filter(status=status).aggregate(
                Sum('total_amount')
            )['total_amount__sum'] or 0
            print(f"  - {status.name}: {count} заказов, сумма {amount} руб.")
    except Exception as e:
        print(f"  (Статусы недоступны: {str(e)})")
    
    # Активные пользователи
    active_users = User.objects.filter(is_active=True)
    print(f"\n✓ Активные пользователи: {active_users.count()}")
    
    # Пользователи с заказами
    users_with_orders = User.objects.filter(
        orders__isnull=False
    ).distinct().count()
    print(f"✓ Пользователи со сделанными заказами: {users_with_orders}")

def test_order_details():
    """Тест 6: Детали заказов"""
    print_section("ТЕСТ 6: ДЕТАЛИ ЗАКАЗОВ")
    
    orders = Order.objects.select_related(
        'user', 'status', 'pickup_point'
    ).prefetch_related('order_items__product')[:3]
    
    for order in orders:
        print(f"\nЗаказ: {order.order_number}")
        print(f"  ID: {order.id}")
        print(f"  Клиент: {order.user.username if order.user else 'N/A'}")
        print(f"  Статус: {order.status.name if order.status else 'N/A'}")
        print(f"  Сумма: {order.total_amount} руб.")
        print(f"  Дата: {order.order_date.strftime('%d.%m.%Y %H:%M')if order.order_date else 'N/A'}")
        print(f"  Позиций в заказе: {order.order_items.count()}")
        
        # Позиции в заказе
        for item in order.order_items.all()[:2]:
            print(f"    - {item.product.name if item.product else 'N/A'}: {item.quantity} шт.")

def test_cart_system():
    """Тест 7: Система корзин"""
    print_section("ТЕСТ 7: СИСТЕМА КОРЗИН")
    
    carts = Cart.objects.prefetch_related('items__product')
    print(f"✓ Всего корзин: {carts.count()}")
    
    non_empty_carts = 0
    total_items = 0
    
    for cart in carts[:5]:
        items_count = cart.items.count()
        if items_count > 0:
            non_empty_carts += 1
            total_items += items_count
            total_sum = cart.get_total()
            print(f"\nКорзина пользователя {cart.user.username if cart.user else 'N/A'}:")
            print(f"  Товаров: {items_count}")
            print(f"  Сумма: {total_sum} руб.")
            
            for item in cart.items.all()[:2]:
                print(f"    - {item.product.name if item.product else 'N/A'}: {item.quantity} шт.")
    
    print(f"\n✓ Непустых корзин: {non_empty_carts}")
    if non_empty_carts > 0:
        print(f"✓ Среднее товаров в корзине: {total_items / non_empty_carts:.1f}")

def test_user_roles():
    """Тест 8: Роли пользователей"""
    print_section("ТЕСТ 8: РОЛИ ПОЛЬЗОВАТЕЛЕЙ")
    
    try:
        roles = UserRole.objects.select_related('user').all()
        print(f"✓ Всего пользователей с ролями: {roles.count()}\n")
        
        role_distribution = roles.values('role').annotate(count=Count('id'))
        for role in role_distribution:
            print(f"  {role['role']}: {role['count']} пользователей")
    except Exception as e:
        print(f"  (Роли недоступны: {str(e)})")

def test_analytics():
    """Тест 9: Аналитические запросы"""
    print_section("ТЕСТ 9: АНАЛИТИЧЕСКИЕ ЗАПРОСЫ")
    
    # Популярные товары
    print("Топ 5 товаров по продажам:")
    popular = OrderItem.objects.values(
        'product__name'
    ).annotate(
        count=Count('id'),
        total_qty=Sum('quantity')
    ).order_by('-count')[:5]
    
    for i, item in enumerate(popular, 1):
        print(f"  {i}. {item['product__name']}: {item['count']} продаж ({item['total_qty']} шт.)")
    
    # Выручка по категориям
    print("\nВыручка по категориям:")
    category_revenue = OrderItem.objects.select_related('product__category').values(
        'product__category__name'
    ).annotate(
        revenue=Sum('quantity')
    ).order_by('-revenue')[:5]
    
    for cat in category_revenue:
        print(f"  - {cat['product__category__name']}: {cat['revenue']} единиц")

def test_dates_and_timestamps():
    """Тест 10: Работа с датами и временем"""
    print_section("ТЕСТ 10: РАБОТА С ДАТАМИ И ВРЕМЕНЕМ")
    
    now = timezone.now()
    week_ago = now - timedelta(days=7)
    month_ago = now - timedelta(days=30)
    
    # Заказы за неделю
    week_orders = Order.objects.filter(order_date__gte=week_ago)
    print(f"✓ Заказов за последнюю неделю: {week_orders.count()}")
    
    # Заказы за месяц
    month_orders = Order.objects.filter(order_date__gte=month_ago)
    print(f"✓ Заказов за последний месяц: {month_orders.count()}")
    
    # Средний объем заказа за месяц
    if month_orders.exists():
        avg_order = month_orders.aggregate(Avg('total_amount'))
        print(f"✓ Средний заказ за месяц: {avg_order['total_amount__avg']:.2f} руб.")

def run_all_tests():
    """Запустить все тесты"""
    print("\n" + "╔" + "═" * 68 + "╗")
    print("║" + " " * 15 + "ТЕСТИРОВАНИЕ ПРИЛОЖЕНИЯ BICYLEDRIVE" + " " * 17 + "║")
    print("╚" + "═" * 68 + "╝")
    
    tests = [
        ("Подключение к БД", test_database_connection),
        ("Запросы к товарам", test_product_queries),
        ("Детальная информация", test_product_details),
        ("Анализ остатков", test_inventory_analysis),
        ("Запросы к заказам", test_orders_queries),
        ("Детали заказов", test_order_details),
        ("Система корзин", test_cart_system),
        ("Роли пользователей", test_user_roles),
        ("Аналитические запросы", test_analytics),
        ("Работа с датами", test_dates_and_timestamps),
    ]
    
    results = []
    for test_name, test_func in tests:
        try:
            result = test_func()
            if result is not None:
                results.append((test_name, result))
        except Exception as e:
            print(f"\n✗ ОШИБКА в {test_name}: {str(e)}")
            results.append((test_name, False))
    
    # Итоги
    print_section("ИТОГИ ТЕСТИРОВАНИЯ")
    passed = sum(1 for _, result in results if result if isinstance(result, bool))
    total = len([r for r in results if isinstance(r[1], bool)])
    
    print(f"Всего тестов: {total}")
    print(f"✓ Пройдено: {passed}")
    print(f"✗ Не пройдено: {total - passed}")
    
    print("\n" + "╔" + "═" * 68 + "╗")
    print("║" + " " * 20 + "ТЕСТИРОВАНИЕ ЗАВЕРШЕНО" + " " * 24 + "║")
    print("╚" + "═" * 68 + "╝\n")

if __name__ == '__main__':
    run_all_tests()
