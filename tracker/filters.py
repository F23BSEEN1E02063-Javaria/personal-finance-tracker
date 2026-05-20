import django_filters
from tracker.models import Transaction


class TransactionFilter(django_filters.FilterSet):
    # Dynamic range sliders filter bounds settings
    min_amount = django_filters.NumberFilter(field_name="amount", lookup_expr='gte')  # Greater than or equal check
    max_amount = django_filters.NumberFilter(field_name="amount", lookup_expr='lte')  # Less than or equal check

    # Custom dates time windows checks helper
    start_date = django_filters.DateFilter(field_name="date", lookup_expr='gte')
    end_date = django_filters.DateFilter(field_name="date", lookup_expr='lte')

    # Filter search on category names matching text parameters containing case insensitive checks:
    category_name = django_filters.CharFilter(field_name="category__name", lookup_expr='icontains')

    class Meta:
        model = Transaction
        fields = ['type', 'currency', 'category']  # Strict equal parameters matching filters
