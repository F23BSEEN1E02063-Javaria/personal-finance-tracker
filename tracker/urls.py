from django.urls import path, include
from rest_framework.routers import DefaultRouter
from tracker.views import CategoryViewSet, TransactionViewSet, BudgetViewSet, RecurringTransactionViewSet

# Automated Default Routers tracking path maps declarations for Viewsets CRUD
router = DefaultRouter()
router.register(r'categories', CategoryViewSet, basename='category')
router.register(r'transactions', TransactionViewSet, basename='transaction')
router.register(r'budgets', BudgetViewSet, basename='budget')
router.register(r'recurring', RecurringTransactionViewSet, basename='recurring')

urlpatterns = [
    path('', include(router.urls)),                               # Load router endpoints maps cleanly
]
