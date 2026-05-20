from django.db import models
from django.contrib.auth.models import User
from django.utils import timezone

class Category(models.Model):
    CATEGORY_TYPES = [
        ('INCOME', 'Income'),                                  # Kamai ka standard label
        ('EXPENSE', 'Expense'),                                # Kharche ka standard tag
    ]
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='categories') # User connection
    name = models.CharField(max_length=100)                    # Category name (Petrol, Food, salary)
    type = models.CharField(max_length=10, choices=CATEGORY_TYPES)
    created_at = models.DateTimeField(auto_now_add=True)       # Entry timestamp database record

    class Meta:
        unique_together = ('user', 'name', 'type')             # Ek user ek hi category type double nahi bana sakega
        verbose_name_plural = "Categories"

    def __str__(self):
        return f"{self.name} ({self.type})"


class Transaction(models.Model):
    CURRENCY_CHOICES = [
        ('PKR', 'Pakistani Rupee'),
        ('USD', 'US Dollar'),
        ('EUR', 'Euro'),
        ('GBP', 'British Pound'),
    ]
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='transactions')
    category = models.ForeignKey(Category, on_delete=models.SET_NULL, null=True, blank=True) # Category delete ho to transaction delete na ho
    amount = models.DecimalField(max_digits=12, decimal_places=2)                            # Dynamic floating calculation errors avoid karne ke liye Decimal
    currency = models.CharField(max_length=3, choices=CURRENCY_CHOICES, default='PKR')
    type = models.CharField(max_length=10, choices=Category.CATEGORY_TYPES)
    description = models.TextField(blank=True, null=True)                                    # Notes or logs details
    date = models.DateField(default=timezone.now)                                            # Execution date
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.type}: {self.amount} {self.currency} - {self.description[:15] if self.description else ''}"


class Budget(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='budgets')
    category = models.ForeignKey(Category, on_delete=models.CASCADE)                         # Kis category par budget limit lagani hai
    limit_amount = models.DecimalField(max_digits=12, decimal_places=2)                      # Target budget value limit
    spent_amount = models.DecimalField(max_digits=12, decimal_places=2, default=0.00)        # Running calculated sum helper
    start_date = models.DateField()                                                          # Limit timeframe starting date
    end_date = models.DateField()                                                            # Limit target deadline
    is_alert_sent = models.BooleanField(default=False)                                       # Continuous email alert spamming block filter helper

    def __str__(self):
        return f"{self.category.name} Budget: {self.spent_amount}/{self.limit_amount}"


class RecurringTransaction(models.Model):
    INTERVAL_CHOICES = [
        ('DAILY', 'Daily'),                                    # Rozana billing auto trigger
        ('WEEKLY', 'Weekly'),                                  # Weekly intervals
        ('MONTHLY', 'Monthly'),                                # Monthly subscriptions (like Netflix, Gym, Utilities)
        ('YEARLY', 'Yearly'),                                  # Yearly deductions
    ]
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='recurring_transactions')
    category = models.ForeignKey(Category, on_delete=models.SET_NULL, null=True)
    amount = models.DecimalField(max_digits=12, decimal_places=2)
    currency = models.CharField(max_length=3, choices=Transaction.CURRENCY_CHOICES, default='PKR')
    type = models.CharField(max_length=10, choices=Category.CATEGORY_TYPES)
    description = models.TextField(blank=True, null=True)
    interval = models.CharField(max_length=10, choices=INTERVAL_CHOICES, default='MONTHLY')
    next_run_date = models.DateField()                                                       # Target date block jahan celery database task register karega
    is_active = models.BooleanField(default=True)                                            # Automated subscriptions active or inactive status flag

    def __str__(self):
        return f"Recurring {self.type} ({self.interval}) - Amount: {self.amount}"

