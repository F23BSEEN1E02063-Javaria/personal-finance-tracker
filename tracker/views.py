from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from django_filters.rest_framework import DjangoFilterBackend
from django.db.models import Window, F, Sum, Avg, Q, Value, DecimalField
from django.db.models.functions import Coalesce
from django.http import FileResponse

from tracker.models import Category, Transaction, Budget, RecurringTransaction
from tracker.serializers import (CategorySerializer, TransactionSerializer,
                                 BudgetSerializer, RecurringTransactionSerializer, CSVUploadSerializer)
from tracker.filters import TransactionFilter
from tracker.tasks import process_csv_import_async
from tracker.utils import generate_pdf_report


class CategoryViewSet(viewsets.ModelViewSet):
    """
    Category model ke CRUD operations ko handle karne ke liye ViewSet.
    Sirf wahi categories return karega jo logged-in user ne banayi hain.
    """
    serializer_class = CategorySerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return Category.objects.filter(user=self.request.user)

    def perform_create(self, serializer):
        serializer.save(user=self.request.user)  # User relation ko automatically inject karta hai


class TransactionViewSet(viewsets.ModelViewSet):
    """
    Transaction model ke CRUD operations ke liye ViewSet.
    Isme CSV import, PDF report download, aur advanced analytics ke endpoints shamil hain.
    """
    serializer_class = TransactionSerializer
    permission_classes = [IsAuthenticated]
    filter_backends = [DjangoFilterBackend]
    filterset_class = TransactionFilter

    def get_queryset(self):
        """
        ORM Window Partition Analytic Function: SQL layer ke andar dynamically running total 
        calculate karta hai taake performance scale ho sake.
        $$\text{Running Total} = \sum_{i=1}^{n} \text{Amount}_i$$
        """
        user = self.request.user
        return Transaction.objects.filter(user=user).annotate(
            running_total=Window(
                expression=Sum('amount'),  # Cumulative sum values aggregate karta hai
                partition_by=F('user_id'),  # User context ranges ko split karta hai
                order_by=F('date').asc()  # Date timeline ke hisab se order karta hai
            )
        ).order_by('-date')  # Latest transactions list me sabse upar show karta hai

    def perform_create(self, serializer):
        serializer.save(user=self.request.user)

    @action(detail=False, methods=['post'], url_path='import-csv')
    def import_csv(self, request):
        """
        POST /api/transactions/import-csv/
        Dynamic bulk CSV statements ko upload karke Celery task queue me process karta hai.
        Isme multiple encoding fallbacks hain taake Windows/Excel ki files par UnicodeDecodeError na aaye.
        """
        serializer = CSVUploadSerializer(data=request.data)
        if serializer.is_valid():
            uploaded_file = serializer.validated_data['file']

            # File ko binary bytes me read karein
            file_bytes = uploaded_file.read()

            # Multiple encodings fallback mechanism taake crash na ho
            try:
                # 1. Standard UTF-8 check
                csv_raw_text = file_bytes.decode('utf-8')
            except UnicodeDecodeError:
                try:
                    # 2. Microsoft Excel UTF-8 with BOM (Byte Order Mark) check
                    csv_raw_text = file_bytes.decode('utf-8-sig')
                except UnicodeDecodeError:
                    # 3. Latin-1 (Windows-1252) fallbacks, jo special characters ko handle karta hai
                    csv_raw_text = file_bytes.decode('latin-1')

            # Celery trigger background tasks queue delay processing execution logic:
            process_csv_import_async.delay(request.user.id, csv_raw_text)

            return Response(
                {
                    "detail": "Statement uploaded successfully. Machine learning categorization processing on worker queue."
                },
                status=status.HTTP_202_ACCEPTED  # 202 Accepted status for async jobs compliance
            )
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    @action(detail=False, methods=['get'], url_path='download-report')
    def download_report(self, request):
        """
        GET /api/transactions/download-report/?start_date=YYYY-MM-DD&end_date=YYYY-MM-DD
        Platypus PDF report generate karke directly download attachment response bhejta hai.
        """
        start_date = request.query_params.get('start_date')
        end_date = request.query_params.get('end_date')

        if not start_date or not end_date:
            return Response(
                {"error": "Validation failed: 'start_date' and 'end_date' query parameters are required."},
                status=status.HTTP_400_BAD_REQUEST
            )

        # Transactons filter karke compiler/report builder ko data bhejta hai
        transactions = self.get_queryset().filter(date__range=[start_date, end_date]).order_by('date')

        # Platypus Dynamic PDF Layout build karein
        pdf_stream = generate_pdf_report(request.user, transactions, start_date, end_date)

        # Dynamic PDF file ko browser ke response stream me attach karein
        return FileResponse(
            pdf_stream,
            as_attachment=True,
            filename=f"Portfolio_Report_{start_date}_to_{end_date}.pdf",
            content_type='application/pdf'
        )

    @action(detail=False, methods=['get'], url_path='analytics')
    def analytics(self, request):
        """
        GET /api/transactions/analytics/
        Database levels par quick aggregate queries chala kar bina delay ke metrics return karta hai.
        """
        user = self.request.user

        # Agar database me values Null hon, to Coalesce use karke safe fallback default (0.00) return karta hai
        aggregated_metrics = Transaction.objects.filter(user=user).aggregate(
            total_income=Coalesce(
                Sum('amount', filter=Q(type='INCOME')),
                Value(0, output_field=DecimalField())
            ),
            total_expense=Coalesce(
                Sum('amount', filter=Q(type='EXPENSE')),
                Value(0, output_field=DecimalField())
            ),
            average_transaction=Coalesce(
                Avg('amount'),
                Value(0, output_field=DecimalField())
            )
        )
        return Response(aggregated_metrics, status=status.HTTP_200_OK)


class BudgetViewSet(viewsets.ModelViewSet):
    """
    Budget model ke CRUD operations ke liye ViewSet.
    """
    serializer_class = BudgetSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return Budget.objects.filter(user=self.request.user)

    def perform_create(self, serializer):
        serializer.save(user=self.request.user)


class RecurringTransactionViewSet(viewsets.ModelViewSet):
    """
    RecurringTransaction model ke CRUD operations ke liye ViewSet.
    """
    serializer_class = RecurringTransactionSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return RecurringTransaction.objects.filter(user=self.request.user)

    def perform_create(self, serializer):
        serializer.save(user=self.request.user)