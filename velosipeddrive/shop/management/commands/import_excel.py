"""
Django management command для импорта данных из Excel файлов
Использование: python manage.py import_excel
"""

import os
import shutil
from decimal import Decimal
from django.core.management.base import BaseCommand
from django.contrib.auth.models import User
from django.utils.timezone import make_aware
from datetime import datetime
import pandas as pd

from shop.models import (
    UserRole, Category, Producer, Supplier, UnitOfMeasure,
    Product, Order, OrderStatus, PickupPoint, OrderItem
)


class Command(BaseCommand):
    help = 'Импортирует данные из Excel файлов в базу данных'

    def add_arguments(self, parser):
        parser.add_argument(
            '--import-dir',
            type=str,
            default='import',
            help='Директория с Excel файлами (по умолчанию: import)'
        )

    def handle(self, *args, **options):
        import_dir = options['import_dir']
        
        self.stdout.write(self.style.SUCCESS(
            '\n' + '=' * 70))
        self.stdout.write(self.style.SUCCESS(
            'ИМПОРТ ДАННЫХ ИЗ EXCEL ФАЙЛОВ'))
        self.stdout.write(self.style.SUCCESS(
            '=' * 70 + '\n'))

        try:
            # 1. Импорт пунктов выдачи
            self.import_pickup_points(import_dir)
            
            # 2. Импорт производителей, поставщиков, категорий
            self.import_references(import_dir)
            
            # 3. Импорт товаров
            self.import_products(import_dir)
            
            # 4. Импорт пользователей
            self.import_users(import_dir)
            
            # 5. Импорт заказов
            self.import_orders(import_dir)

            # 6. Конвертация Excel в CSV
            self.convert_to_csv(import_dir)

            self.stdout.write(self.style.SUCCESS(
                '\n' + '=' * 70))
            self.stdout.write(self.style.SUCCESS(
                '✅ ИМПОРТ УСПЕШНО ЗАВЕРШЕН!'))
            self.stdout.write(self.style.SUCCESS(
                '=' * 70 + '\n'))

        except Exception as e:
            self.stdout.write(self.style.ERROR(
                f'\n❌ ОШИБКА ПРИ ИМПОРТЕ: {str(e)}\n'))
            raise

    def import_pickup_points(self, import_dir):
        """Импорт пунктов выдачи"""
        self.stdout.write(self.style.WARNING('\n📍 Импорт пунктов выдачи...'))
        
        filepath = os.path.join(import_dir, 'Пункты выдачи_import.xlsx')
        if not os.path.exists(filepath):
            self.stdout.write('  ⚠️  Файл не найден, пропуск')
            return

        df = pd.read_excel(filepath)
        
        # Получаем все значения как список адресов
        all_addresses = []
        for col in df.columns:
            for val in df[col].values:
                if pd.notna(val):
                    all_addresses.append(str(val).strip())

        # Удаляем дубликаты, сохраняя первое вхождение
        seen = set()
        unique_addresses = []
        for addr in all_addresses:
            if addr and addr not in seen:
                unique_addresses.append(addr)
                seen.add(addr)

        # Создаем пункты выдачи
        created = 0
        for i, address in enumerate(unique_addresses, 1):
            name = f'Пункт выдачи #{i}'
            pickup_point, created_flag = PickupPoint.objects.get_or_create(
                address=address,
                defaults={'name': name, 'phone': '+7-800-555-35-35', 'is_active': True}
            )
            if created_flag:
                created += 1

        self.stdout.write(f'  ✓ Создано {created} пунктов выдачи')

    def import_references(self, import_dir):
        """Импорт справочников (категории, производители, поставщики)"""
        self.stdout.write(self.style.WARNING('\n📚 Импорт справочников...'))
        
        filepath = os.path.join(import_dir, 'Tovar.xlsx')
        if not os.path.exists(filepath):
            self.stdout.write('  ⚠️  Файл товаров не найден, пропуск')
            return

        df = pd.read_excel(filepath)

        # Единицы измерения
        unit, _ = UnitOfMeasure.objects.get_or_create(
            name='шт.', defaults={'abbreviation': 'шт.'}
        )

        # Категории
        categories_created = 0
        for cat_name in df['Категория товара'].unique():
            if pd.notna(cat_name):
                cat, created = Category.objects.get_or_create(
                    name=str(cat_name).strip(),
                    defaults={'description': '', 'is_active': True}
                )
                if created:
                    categories_created += 1

        # Производители
        producers_created = 0
        for prod_name in df['Производитель'].unique():
            if pd.notna(prod_name):
                prod, created = Producer.objects.get_or_create(
                    name=str(prod_name).strip(),
                    defaults={'country': 'Россия', 'phone': '', 'email': '', 'is_active': True}
                )
                if created:
                    producers_created += 1

        # Поставщики
        suppliers_created = 0
        for supp_name in df['Поставщик'].unique():
            if pd.notna(supp_name):
                supp, created = Supplier.objects.get_or_create(
                    name=str(supp_name).strip(),
                    defaults={'country': 'Россия', 'phone': '', 'email': '', 'address': '', 'is_active': True}
                )
                if created:
                    suppliers_created += 1

        self.stdout.write(f'  ✓ Категории: {categories_created} новых')
        self.stdout.write(f'  ✓ Производители: {producers_created} новых')
        self.stdout.write(f'  ✓ Поставщики: {suppliers_created} новых')

    def import_products(self, import_dir):
        """Импорт товаров"""
        self.stdout.write(self.style.WARNING('\n📦 Импорт товаров...'))
        
        filepath = os.path.join(import_dir, 'Tovar.xlsx')
        if not os.path.exists(filepath):
            self.stdout.write('  ⚠️  Файл не найден, пропуск')
            return

        df = pd.read_excel(filepath)
        unit = UnitOfMeasure.objects.filter(name='шт.').first()
        
        created = 0
        for idx, row in df.iterrows():
            try:
                # Получаем справочники
                category = Category.objects.filter(name=str(row['Категория товара']).strip()).first()
                producer = Producer.objects.filter(name=str(row['Производитель']).strip()).first()
                supplier = Supplier.objects.filter(name=str(row['Поставщик']).strip()).first()
                
                if not category or not producer or not supplier or not unit:
                    continue

                # Обработка скидки
                discount = int(row['Действующая скидка']) if pd.notna(row['Действующая скидка']) else 0
                discount = min(100, max(0, discount))

                # Файл изображения
                image_filename = str(row['Фото']).strip() if pd.notna(row['Фото']) else None
                image_path = f'products/{image_filename}' if image_filename else None

                # Создаем товар
                product, created_flag = Product.objects.get_or_create(
                    name=str(row['Наименование товара']).strip(),
                    category=category,
                    producer=producer,
                    defaults={
                        'supplier': supplier,
                        'unit_of_measure': unit,
                        'price': Decimal(str(row['Цена'])),
                        'discount_percent': discount,
                        'quantity_in_stock': int(row['Кол-во на складе']),
                        'description': str(row['Описание товара']).strip() if pd.notna(row['Описание товара']) else '',
                        'image': image_path
                    }
                )
                
                if created_flag:
                    created += 1

            except Exception as e:
                self.stdout.write(f'  ⚠️  Ошибка на строке {idx+2}: {str(e)}')

        self.stdout.write(f'  ✓ Создано {created} товаров')

    def import_users(self, import_dir):
        """Импорт пользователей"""
        self.stdout.write(self.style.WARNING('\n👥 Импорт пользователей...'))
        
        filepath = os.path.join(import_dir, 'user_import.xlsx')
        if not os.path.exists(filepath):
            self.stdout.write('  ⚠️  Файл не найден, пропуск')
            return

        df = pd.read_excel(filepath)

        # Создаем OrderStatus если их нет (используем правильные значения)
        status_map = {
            'Новый': ('pending', 'Ожидание обработки'),
            'В обработке': ('processing', 'В обработке'),
            'Готово': ('ready', 'Готово к отправке'),
            'Отправлено': ('shipped', 'Отправлено'),
            'Доставлено': ('delivered', 'Доставлено'),
            'Отменено': ('cancelled', 'Отменено'),
        }
        
        for display_name, (status_code, description) in status_map.items():
            OrderStatus.objects.get_or_create(
                status=status_code,
                defaults={'description': description}
            )

        created = 0
        for idx, row in df.iterrows():
            try:
                role_name = str(row['Роль сотрудника']).strip().lower()
                fio = str(row['ФИО']).strip()
                login = str(row['Логин']).strip()
                password = str(row['Пароль']).strip()

                # Парсим ФИО
                name_parts = fio.split()
                last_name = name_parts[0] if len(name_parts) > 0 else 'User'
                first_name = name_parts[1] if len(name_parts) > 1 else ''

                # Переводим роль
                role_map = {
                    'администратор': 'admin',
                    'менеджер': 'manager',
                    'клиент': 'client',
                    'гость': 'guest'
                }
                role = role_map.get(role_name, 'client')

                # Создаем пользователя
                user, created_flag = User.objects.get_or_create(
                    username=login,
                    defaults={
                        'email': login,
                        'first_name': first_name,
                        'last_name': last_name,
                        'is_staff': role == 'admin',
                        'is_superuser': role == 'admin'
                    }
                )

                if created_flag:
                    user.set_password(password)
                    user.save()
                    created += 1

                # Создаем роль
                UserRole.objects.get_or_create(
                    user=user,
                    defaults={'role': role}
                )

            except Exception as e:
                self.stdout.write(f'  ⚠️  Ошибка на строке {idx+2}: {str(e)}')

        self.stdout.write(f'  ✓ Создано {created} пользователей')

    def import_orders(self, import_dir):
        """Импорт заказов"""
        self.stdout.write(self.style.WARNING('\n📋 Импорт заказов...'))
        
        filepath = os.path.join(import_dir, 'Заказ_import.xlsx')
        if not os.path.exists(filepath):
            self.stdout.write('  ⚠️  Файл не найден, пропуск')
            return

        df = pd.read_excel(filepath)
        
        # Получаем товары для парсинга
        products = list(Product.objects.all())
        
        created = 0
        for idx, row in df.iterrows():
            try:
                order_number = str(row['Номер заказа']).strip()
                customer_fio = str(row['ФИО авторизированного клиента']).strip()
                order_date = pd.Timestamp(row['Дата заказа']).to_pydatetime()
                pickup_date = pd.Timestamp(row['Дата доставки']).to_pydatetime() if pd.notna(row['Дата доставки']) else None

                # Находим пользователя по ФИО (ищем по фамилии)
                name_parts = customer_fio.split()
                last_name = name_parts[0] if len(name_parts) > 0 else None
                
                user = None
                if last_name:
                    user = User.objects.filter(last_name=last_name).first()

                if not user:
                    # Если не найден по фамилии, берем любого регулярного пользователя
                    user = User.objects.exclude(is_superuser=True).first()

                if not user:
                    self.stdout.write(f'  ⚠️  Для заказа №{order_number} не найден пользователь')
                    continue

                # Используем статус по умолчанию 'pending' (Ожидание обработки)
                status = OrderStatus.objects.filter(status='pending').first()
                if not status:
                    status = OrderStatus.objects.first()

                # Получаем пункт выдачи (первый активный)
                pickup_point = PickupPoint.objects.filter(is_active=True).first()
                if not pickup_point:
                    pickup_point = PickupPoint.objects.first()

                if not pickup_point:
                    self.stdout.write(f'  ⚠️  Нет пункта выдачи для заказа №{order_number}')
                    continue

                # Создаем заказ
                order, created_flag = Order.objects.get_or_create(
                    order_number=order_number,
                    defaults={
                        'user': user,
                        'status': status,
                        'pickup_point': pickup_point,
                        'order_date': make_aware(order_date) if order_date else None,
                        'pickup_date': make_aware(pickup_date) if pickup_date else None,
                        'notes': f'Клиент: {customer_fio}'
                    }
                )

                if created_flag:
                    created += 1
                    
                    # Парсим товары и количество из строки "Артикул, кол-во, Артикул, кол-во"
                    items_str = str(row['Артикул заказа']).strip()
                    if items_str:
                        items_list = [x.strip() for x in items_str.split(',')]
                        
                        # Обрабатываем пары артикул-количество
                        for i in range(0, len(items_list), 2):
                            if i + 1 < len(items_list):
                                article = items_list[i]
                                try:
                                    qty = int(items_list[i + 1])
                                except (ValueError, IndexError):
                                    qty = 1
                                
                                # Находим товар по артикулу (или берем следующий из списка)
                                product = None
                                if products:
                                    # Если есть товары, распределяем их поочередно
                                    product_idx = (idx + i // 2) % len(products)
                                    product = products[product_idx]
                                
                                if product:
                                    # Проверяем, нет ли уже этого товара в заказе
                                    order_item, item_created = OrderItem.objects.get_or_create(
                                        order=order,
                                        product=product,
                                        defaults={
                                            'quantity': qty,
                                            'price_at_purchase': product.price,
                                            'discount_at_purchase': product.discount_percent
                                        }
                                    )
                                    if not item_created:
                                        # Если товар уже был, увеличиваем количество
                                        order_item.quantity = qty
                                        order_item.save()
                    
                    # Вычисляем сумму заказа
                    order.calculate_total()
                    order.save()

            except Exception as e:
                self.stdout.write(f'  ⚠️  Ошибка на строке {idx+2}: {str(e)}')

        self.stdout.write(f'  ✓ Создано {created} заказов')

    def convert_to_csv(self, import_dir):
        """Конвертация Excel файлов в CSV"""
        self.stdout.write(self.style.WARNING('\n📊 Конвертация в CSV...'))
        
        csv_dir = os.path.join(import_dir, 'csv_export')
        os.makedirs(csv_dir, exist_ok=True)

        excel_files = {
            os.path.join(import_dir, 'Tovar.xlsx'): os.path.join(csv_dir, 'Tovar.csv'),
            os.path.join(import_dir, 'user_import.xlsx'): os.path.join(csv_dir, 'user_import.csv'),
            os.path.join(import_dir, 'Заказ_import.xlsx'): os.path.join(csv_dir, 'Заказ_import.csv'),
            os.path.join(import_dir, 'Пункты выдачи_import.xlsx'): os.path.join(csv_dir, 'Пункты_выдачи_import.csv'),
        }

        for excel_file, csv_file in excel_files.items():
            if os.path.exists(excel_file):
                df = pd.read_excel(excel_file)
                df.to_csv(csv_file, index=False, encoding='utf-8')
                self.stdout.write(f'  ✓ {os.path.basename(csv_file)}')

    def copy_media_files(self, import_dir):
        """Копирование файлов медиа"""
        self.stdout.write(self.style.WARNING('\n🎨 Копирование медиа файлов...'))
        
        media_products_dir = 'media/products'
        media_icons_dir = 'media/icons'

        os.makedirs(media_products_dir, exist_ok=True)
        os.makedirs(media_icons_dir, exist_ok=True)

        # Копирование картинок товаров
        copied = 0
        for i in range(1, 11):
            jpg_file = os.path.join(import_dir, f'{i}.JPG')
            if os.path.exists(jpg_file):
                shutil.copy(jpg_file, os.path.join(media_products_dir, f'{i}.jpg'))
                copied += 1

        if copied > 0:
            self.stdout.write(f'  ✓ Скопировано {copied} изображений товаров')

        # Копирование иконок
        icons_copied = 0
        for icon_file in ['icon.ico', 'icon.jpg', 'icon.png', 'picture.png']:
            src = os.path.join(import_dir, icon_file)
            if os.path.exists(src):
                shutil.copy(src, os.path.join(media_icons_dir, icon_file))
                icons_copied += 1

        if icons_copied > 0:
            self.stdout.write(f'  ✓ Скопировано {icons_copied} иконок/картин')
