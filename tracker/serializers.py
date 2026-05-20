from rest_framework import serializers
from tracker.models import Category, Transaction, Budget, RecurringTransaction

class CategorySerializer(serializers.ModelSerializer):
    class Meta:
        model = Category
        fields = '__all__'
        read_only_fields = ('user',)                               # Automatically links with current session User payload context


class TransactionSerializer(serializers.ModelSerializer):
    category_name = serializers.CharField(source='category.name', read_only=True) # UI lookup optimized values rendering
    running_total = serializers.DecimalField(max_digits=12, decimal_places=2, read_only=True) # Direct field placeholder calculated dynamically inside database

    class Meta:
        model = Transaction
        fields = '__all__'
        read_only_fields = ('user',)


class BudgetSerializer(serializers.ModelSerializer):
    category_name = serializers.CharField(source='category.name', read_only=True)

    class Meta:
        model = Budget
        fields = '__all__'
        read_only_fields = ('user',)


class RecurringTransactionSerializer(serializers.ModelSerializer):
    category_name = serializers.CharField(source='category.name', read_only=True)

    class Meta:
        model = RecurringTransaction
        fields = '__all__'
        read_only_fields = ('user',)


class CSVUploadSerializer(serializers.Serializer):
    file = serializers.FileField() 