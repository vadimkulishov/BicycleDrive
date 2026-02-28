from django.db import models
from django.contrib.auth.models import User
from django.core.validators import MinValueValidator, MaxValueValidator
from django.utils.translation import gettext_lazy as _
from decimal import Decimal


class UserRole(models.Model):
    """Модель для определения ролей пользователей"""
    ROLE_CHOICES = [
        ('guest', 'Гость'),
        ('client', 'Авторизованный клиент'),
        ('manager', 'Менеджер'),
        ('admin', 'Администратор'),
    ]
    
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='user_role')
    role = models.CharField(
        max_length=20,
        choices=ROLE_CHOICES,
        default='guest',
        verbose_name='Роль'
    )
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='Дата создания')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='Дата обновления')
    
    class Meta:
        verbose_name = 'Роль пользователя'
        verbose_name_plural = 'Роли пользователей'
        ordering = ['role']
    
    def __str__(self):
        return f"{self.user.get_full_name() or self.user.username} - {self.get_role_display()}"


class Category(models.Model):
    """Модель категорий товаров (велосипедов)"""
    name = models.CharField(
        max_length=255,
        unique=True,
        verbose_name='Наименование категории'
    )
    description = models.TextField(
        blank=True,
        null=True,
        verbose_name='Описание'
    )
    is_active = models.BooleanField(
        default=True,
        verbose_name='Активна'
    )
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='Дата создания')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='Дата обновления')
    
    class Meta:
        verbose_name = 'Категория товара'
        verbose_name_plural = 'Категории товаров'
        ordering = ['name']
        indexes = [
            models.Index(fields=['name']),
        ]
    
    def __str__(self):
        return self.name


class Producer(models.Model):
    """Модель производителей велосипедов"""
    name = models.CharField(
        max_length=255,
        unique=True,
        verbose_name='Наименование производителя'
    )
    country = models.CharField(
        max_length=100,
        blank=True,
        null=True,
        verbose_name='Страна'
    )
    phone = models.CharField(
        max_length=20,
        blank=True,
        null=True,
        verbose_name='Телефон'
    )
    email = models.EmailField(
        blank=True,
        null=True,
        verbose_name='Email'
    )
    is_active = models.BooleanField(
        default=True,
        verbose_name='Активен'
    )
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='Дата создания')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='Дата обновления')
    
    class Meta:
        verbose_name = 'Производитель'
        verbose_name_plural = 'Производители'
        ordering = ['name']
        indexes = [
            models.Index(fields=['name']),
        ]
    
    def __str__(self):
        return self.name


class Supplier(models.Model):
    """Модель поставщиков товаров"""
    name = models.CharField(
        max_length=255,
        unique=True,
        verbose_name='Наименование поставщика'
    )
    country = models.CharField(
        max_length=100,
        blank=True,
        null=True,
        verbose_name='Страна'
    )
    phone = models.CharField(
        max_length=20,
        blank=True,
        null=True,
        verbose_name='Телефон'
    )
    email = models.EmailField(
        blank=True,
        null=True,
        verbose_name='Email'
    )
    address = models.TextField(
        blank=True,
        null=True,
        verbose_name='Адрес'
    )
    is_active = models.BooleanField(
        default=True,
        verbose_name='Активен'
    )
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='Дата создания')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='Дата обновления')
    
    class Meta:
        verbose_name = 'Поставщик'
        verbose_name_plural = 'Поставщики'
        ordering = ['name']
        indexes = [
            models.Index(fields=['name']),
        ]
    
    def __str__(self):
        return self.name


class UnitOfMeasure(models.Model):
    """Модель единиц измерения"""
    name = models.CharField(
        max_length=50,
        unique=True,
        verbose_name='Единица измерения'
    )
    abbreviation = models.CharField(
        max_length=10,
        verbose_name='Сокращение'
    )
    
    class Meta:
        verbose_name = 'Единица измерения'
        verbose_name_plural = 'Единицы измерения'
        ordering = ['name']
    
    def __str__(self):
        return self.name


class Product(models.Model):
    """Модель товара (велосипеда)"""
    name = models.CharField(
        max_length=255,
        verbose_name='Наименование товара'
    )
    category = models.ForeignKey(
        Category,
        on_delete=models.PROTECT,
        related_name='products',
        verbose_name='Категория'
    )
    producer = models.ForeignKey(
        Producer,
        on_delete=models.PROTECT,
        related_name='products',
        verbose_name='Производитель'
    )
    supplier = models.ForeignKey(
        Supplier,
        on_delete=models.PROTECT,
        related_name='products',
        verbose_name='Поставщик'
    )
    unit_of_measure = models.ForeignKey(
        UnitOfMeasure,
        on_delete=models.PROTECT,
        default=1,
        verbose_name='Единица измерения'
    )
    description = models.TextField(
        blank=True,
        null=True,
        verbose_name='Описание'
    )
    price = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        validators=[MinValueValidator(Decimal('0.00'))],
        verbose_name='Цена'
    )
    discount_percent = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        default=0,
        validators=[
            MinValueValidator(Decimal('0.00')),
            MaxValueValidator(Decimal('100.00'))
        ],
        verbose_name='Скидка (%)'
    )
    quantity_in_stock = models.IntegerField(
        default=0,
        validators=[MinValueValidator(0)],
        verbose_name='Количество на складе'
    )
    image = models.ImageField(
        upload_to='products/',
        blank=True,
        null=True,
        verbose_name='Изображение товара'
    )
    is_active = models.BooleanField(
        default=True,
        verbose_name='Активен'
    )
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='Дата создания')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='Дата обновления')
    
    class Meta:
        verbose_name = 'Товар'
        verbose_name_plural = 'Товары'
        ordering = ['name']
        indexes = [
            models.Index(fields=['name']),
            models.Index(fields=['category']),
            models.Index(fields=['producer']),
        ]
        constraints = [
            models.UniqueConstraint(
                fields=['name', 'category', 'producer'],
                name='unique_product'
            ),
        ]
    
    def __str__(self):
        return self.name
    
    @property
    def final_price(self):
        """Вычислить финальную цену с учетом скидки"""
        if self.discount_percent > 0:
            discount_amount = self.price * (self.discount_percent / Decimal('100'))
            return self.price - discount_amount
        return self.price


class OrderStatus(models.Model):
    """Модель статусов заказов"""
    STATUS_CHOICES = [
        ('pending', 'Ожидание обработки'),
        ('processing', 'В обработке'),
        ('ready', 'Готово к отправке'),
        ('shipped', 'Отправлено'),
        ('delivered', 'Доставлено'),
        ('cancelled', 'Отменено'),
    ]
    
    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        unique=True,
        verbose_name='Статус'
    )
    description = models.TextField(
        blank=True,
        null=True,
        verbose_name='Описание'
    )
    
    class Meta:
        verbose_name = 'Статус заказа'
        verbose_name_plural = 'Статусы заказов'
        ordering = ['status']
    
    def __str__(self):
        return self.get_status_display()


class PickupPoint(models.Model):
    """Модель пункта выдачи"""
    name = models.CharField(
        max_length=255,
        verbose_name='Наименование пункта'
    )
    address = models.TextField(
        verbose_name='Адрес'
    )
    phone = models.CharField(
        max_length=20,
        blank=True,
        null=True,
        verbose_name='Телефон'
    )
    is_active = models.BooleanField(
        default=True,
        verbose_name='Активен'
    )
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='Дата создания')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='Дата обновления')
    
    class Meta:
        verbose_name = 'Пункт выдачи'
        verbose_name_plural = 'Пункты выдачи'
        ordering = ['name']
    
    def __str__(self):
        return self.name


class Order(models.Model):
    """Модель заказа"""
    order_number = models.CharField(
        max_length=50,
        unique=True,
        verbose_name='Номер заказа'
    )
    user = models.ForeignKey(
        User,
        on_delete=models.PROTECT,
        related_name='orders',
        verbose_name='Пользователь'
    )
    status = models.ForeignKey(
        OrderStatus,
        on_delete=models.PROTECT,
        blank=True,
        null=True,
        verbose_name='Статус'
    )
    pickup_point = models.ForeignKey(
        PickupPoint,
        on_delete=models.PROTECT,
        related_name='orders',
        verbose_name='Пункт выдачи'
    )
    order_date = models.DateTimeField(
        auto_now_add=True,
        verbose_name='Дата заказа'
    )
    pickup_date = models.DateTimeField(
        blank=True,
        null=True,
        verbose_name='Дата выдачи'
    )
    total_amount = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=0,
        verbose_name='Сумма заказа'
    )
    notes = models.TextField(
        blank=True,
        null=True,
        verbose_name='Примечания'
    )
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='Дата создания')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='Дата обновления')
    
    class Meta:
        verbose_name = 'Заказ'
        verbose_name_plural = 'Заказы'
        ordering = ['-order_date']
        indexes = [
            models.Index(fields=['order_number']),
            models.Index(fields=['user']),
            models.Index(fields=['status']),
        ]
    
    def __str__(self):
        return f"Заказ №{self.order_number}"
    
    def calculate_total(self):
        """Вычислить общую сумму заказа"""
        total = sum(
            item.product.final_price * item.quantity 
            for item in self.order_items.all()
        )
        self.total_amount = total
        return total


class OrderItem(models.Model):
    """Модель элемента заказа"""
    order = models.ForeignKey(
        Order,
        on_delete=models.CASCADE,
        related_name='order_items',
        verbose_name='Заказ'
    )
    product = models.ForeignKey(
        Product,
        on_delete=models.PROTECT,
        verbose_name='Товар'
    )
    quantity = models.IntegerField(
        default=1,
        validators=[MinValueValidator(1)],
        verbose_name='Количество'
    )
    price_at_purchase = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        verbose_name='Цена при покупке'
    )
    discount_at_purchase = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        default=0,
        verbose_name='Скидка при покупке (%)'
    )
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='Дата создания')
    
    class Meta:
        verbose_name = 'Элемент заказа'
        verbose_name_plural = 'Элементы заказа'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['order']),
        ]
        constraints = [
            models.UniqueConstraint(
                fields=['order', 'product'],
                name='unique_order_product'
            ),
        ]
    
    def __str__(self):
        return f"{self.product.name} (x{self.quantity})"
    
    @property
    def item_total_price(self):
        """Вычислить стоимость этого элемента с учетом скидки"""
        discount_amount = self.price_at_purchase * (self.discount_at_purchase / Decimal('100'))
        final_price = self.price_at_purchase - discount_amount
        return final_price * self.quantity


class Cart(models.Model):
    """Корзина пользователя"""
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='cart')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        verbose_name = 'Корзина'
        verbose_name_plural = 'Корзины'
    
    def __str__(self):
        return f"Корзина {self.user.username}"
    
    def get_total(self):
        return sum(item.get_total() for item in self.items.all())


class CartItem(models.Model):
    """Товар в корзине"""
    cart = models.ForeignKey(Cart, on_delete=models.CASCADE, related_name='items')
    product = models.ForeignKey(Product, on_delete=models.CASCADE)
    quantity = models.IntegerField(default=1, validators=[MinValueValidator(1)])
    
    class Meta:
        verbose_name = 'Товар в корзине'
        verbose_name_plural = 'Товары в корзине'
        unique_together = ('cart', 'product')
    
    def __str__(self):
        return f"{self.product.name} (x{self.quantity})"
    
    def get_total(self):
        return self.product.final_price * self.quantity
